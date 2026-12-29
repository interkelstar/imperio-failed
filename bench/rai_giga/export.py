"""Supervised FP32 export and independent CPU ORT replay after the CPU gate."""
import ast
from base64 import urlsafe_b64encode
import gc
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from time import perf_counter_ns
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import graph
import replay
import run
from run import LOCAL, PY, ROOT, digest, middle


WHEELS = LOCAL/'actors-graph'
PORTABLE = HERE.parent/'actors/portable.py'
MASK = HERE.parent/'rai_motion/mask.py'
VERIFIED = LOCAL/'giga-load-ocla8wkk/verified.json'
LAYOUT = LOCAL/'giga-load-ymdrqlpo/layout.json'
PINS = {
    HERE/'run.py': 'a50ac9e2f806c096038710e5da82a5591b5bdb902fd7561eaa9df53ffe84d457',
    HERE/'middle.py': '1798c6d42d88637e20ec8c1778aafdb1a0acdf9c8752cf94a627c98b990439ea',
    HERE/'profile_cpu.py': 'd7788349d64dd3700da9dfe73a42593a58f647bef4cb30ec733557c01ee7eb58',
    PORTABLE: '87ac54bd9f93bb7348bbe1b68a06c056c81e6c5bdd1fbe7d6700ec9951f32d82',
    MASK: 'cb8d5380e6f4b04cb9b3bcb80cdf154d103b4924be7f0feb4d701981996fb7a4',
    VERIFIED: '048a54db40680698ac94bcccd0b6bf36c65de6d370880e352d54edc147683367',
    LAYOUT: '22b2505c40632eb17d190951cd557e3c422ba35e8bd92c24c4e7cb733a703400',
}
FILES = ('fp32.onnx', 'fp32.bin', 'cases.npz')


def validate(full):
    assert (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
            and Path(sys.executable).resolve(strict=True) == PY)
    for package in (graph, replay, run, middle, run.profile_cpu):
        assert Path(package.__file__).resolve() == HERE/(package.__name__+'.py')
    for path, expected in PINS.items():
        assert digest(path) == expected, path.name
    # Reuse the sealed native wheel hashes without importing the device probe.
    node, = [s for s in ast.parse(MASK.read_bytes()).body if isinstance(s, ast.Assign)
             and isinstance(s.targets[0], ast.Name) and s.targets[0].id == 'BINARIES']
    native = ast.literal_eval(node.value)
    assert len(native) == 8
    for name, expected in native.items():
        path = LOCAL/name
        assert path.resolve(strict=True) == path and path.is_file()
        if full:
            assert urlsafe_b64encode(bytes.fromhex(digest(path))).decode().rstrip('=') == expected

    middle.check()
    assert list(middle.INPUTS.items()) == list(replay.INPUTS.items())
    assert list(middle.OUTPUTS.items()) == list(replay.OUTPUTS.items())
    assert (replay.CASES, replay.ATOL, replay.RTOL) == (44, 1e-3, 1e-4)
    verified = json.loads(VERIFIED.read_bytes())
    assert verified['matched_packets'] == 3526 and verified['reference'] == run.STOCK
    if full:
        assert digest(VERIFIED.with_name('profile.json')) == verified['profile']
        assert digest(VERIFIED.with_name('ipc.json')) == verified['transport']
    layout = json.loads(LAYOUT.read_bytes())
    assert layout['source'] == run.SOURCE and layout['mode'] == 'layout'
    assert [(r['position'], r['valid']) for r in layout['rows']] == [
        (i // 4 * 4, i % 4 + 1) for i in range(replay.CASES)]
    return run.setup()[0]


def references(encoder, out):
    """Observe the original fixed calls inside the native vs fixed comparison."""
    import numpy as np

    arrays = {k: np.empty((replay.CASES, *shape), dtype=np.float32)
              for k, shape in (middle.INPUTS | middle.OUTPUTS).items()}
    factory, index = middle.fixed, 0

    def observe(enc):
        module = factory(enc)

        def capture(*args):
            nonlocal index
            values = module(*args)
            for dest, tensor in zip(arrays.values(), (*args, *values), strict=True):
                np.copyto(dest[index], tensor.numpy(), casting='no')
            index += 1
            return values

        return capture

    with patch.object(middle, 'fixed', observe):
        rows = middle.validate_layout(encoder)
    assert index == replay.CASES and rows == json.loads(LAYOUT.read_bytes())['rows']
    with (out/'cases.npz').open('xb') as f:
        np.savez(f, allow_pickle=False, **arrays,
                 position=np.array([r['position'] for r in rows], dtype=np.int64),
                 valid=np.array([r['valid'] for r in rows], dtype=np.int64))


def package(module, root, version):
    assert Path(module.__file__).resolve().parent.parent == root and module.__version__ == version


def onnx_module():
    sys.path.append(str(WHEELS))
    import onnx
    import ml_dtypes
    package(onnx, WHEELS, '1.20.1')
    assert Path(ml_dtypes.__file__).resolve().parent.parent == WHEELS
    return onnx


def write(study, out):
    import next_giga as g
    assert Path(g.__file__).resolve() == ROOT/'src/next_giga.py' and g.ASSETS == study.LAB
    assert g.SOURCE == digest(study.LAB/'modeling_gigaam.py')
    assert not any((out/name).exists() for name in FILES)
    original = sys.path.copy()
    encoder = g.load().encoder
    import torch
    torch.set_num_threads(2)
    assert Path(sys.modules['modeling_gigaam'].__file__).resolve() == study.LAB/'modeling_gigaam.py'
    references(encoder, out)
    stack = encoder.encoder.encoders[1]
    del encoder
    gc.collect()
    sys.path[:] = original
    onnx = onnx_module()
    spec = importlib.util.spec_from_file_location('portable', PORTABLE)
    portable = importlib.util.module_from_spec(spec)
    assert digest(PORTABLE) == PINS[PORTABLE]
    spec.loader.exec_module(portable)
    with (out/'fp32.bin').open('xb') as stream:
        model = graph.build(onnx, portable._Builder(stream, False), stack, middle.INPUTS, middle.OUTPUTS)
    with (out/'fp32.onnx').open('xb') as stream:
        stream.write(model.SerializeToString())
    return dict(torch=torch.__version__, onnx=onnx.__version__, files=files(out))


def files(out):
    return {name: dict(sha256=digest(out/name), bytes=(out/name).stat().st_size) for name in FILES}


def compare(out, hashes):
    import numpy as np

    assert [v['sha256'] for v in files(out).values()] == hashes
    onnx = onnx_module()
    path = out/'fp32.onnx'
    structure = graph.validate(onnx, path, middle.INPUTS, middle.OUTPUTS)
    cases = replay.load(out/'cases.npz')
    import onnxruntime as ort
    package(ort, PY.parent, '1.32.0')
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    options.add_session_config_entry('session.inter_op.allow_spinning', '0')
    start = perf_counter_ns()
    runtime = ort.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])
    load_ns = perf_counter_ns() - start
    runtime.disable_fallback()
    assert runtime.get_providers() == ['CPUExecutionProvider']
    checks = replay.verify(runtime, cases)
    controls = {}
    # Outside measured series, prove that a stale cache or exposed padding
    # is observable in the encoded result on a known input.
    for i, field in ((0, 'mask'), (43, 'history')):
        feed = {k: cases[k][i] for k in middle.INPUTS}
        feed[field] = np.zeros_like(feed[field])
        encoded, _ = runtime.run(None, feed)
        controls[field] = replay.compare(encoded, cases['encoded'][i])
    assert runtime.get_providers() == ['CPUExecutionProvider']
    return dict(pass_cpu=checks['passed'] and all(row['failed'] > 0 for row in controls.values()),
                checks=checks, controls=controls, load_ns=load_ns, structure=structure,
                ort=ort.__version__, numpy=np.__version__, onnx=onnx.__version__)


def child(study, mode, *args):
    import ctypes as ct
    out = Path.cwd()
    assert out.resolve() == out and out.parent == LOCAL and out.name.startswith('giga-load-')
    assert all(Path(path).resolve().is_relative_to(ROOT) for path in sys.path)
    assert all(Path(os.environ[k]) == out for k in ('USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP'))
    assert os.environ['OPENBLAS_NUM_THREADS'] == '1'
    job = ct.c_int()
    assert sys.stdin.buffer.read(4) == b'GO\n' and ct.windll.kernel32.IsProcessInJob(
        ct.c_void_p(-1), None, ct.byref(job)) and job.value
    study.check(full=True)
    import numpy as np
    package(np, PY.parent, '2.5.5')
    if mode == 'write':
        assert not args
        result = write(study, out)
    else:
        assert mode == 'compare' and len(args) == 3 and 'torch' not in sys.modules
        result = compare(out, list(args))
        assert 'torch' not in sys.modules
    assert all(Path(path).resolve().is_relative_to(ROOT) for path in sys.path)
    print(json.dumps(result, allow_nan=False))


def main(args):
    assert args in (['--check'], ['--live']) or args[:1] == ['--child']
    study = validate(args != ['--check'])
    if args == ['--check']:
        assert not {'numpy','torch','onnx','onnxruntime','next_giga','modeling_gigaam'} & sys.modules.keys()
        print('Pinned CPU reports, development sources, fixture ABI and mask geometry verified')
        return
    if args[:1] == ['--child']:
        return child(study, *args[1:])
    from memory_edge import owner
    with owner():
        study.check(full=True)
        assert shutil.disk_usage(LOCAL).free >= 4096 * study.MIB
        out = Path(tempfile.mkdtemp(dir=LOCAL, prefix='giga-load-'))
        print(out, flush=True)
        scripts = {name: digest(HERE/name) for name in ('export.py', 'graph.py', 'replay.py')}
        with patch.object(study, '__file__', __file__):
            raw, before = study.spawn(out, 'write')
            writer = json.loads(raw)
            assert writer['files'] == files(out)
            hashes = [writer['files'][name]['sha256'] for name in FILES]
            raw, after = study.spawn(out, 'compare', args=hashes)
        result = json.loads(raw)
        assert writer['files'] == files(out) and writer['onnx'] == result['onnx']
        assert all(digest(HERE/name) == value for name, value in scripts.items())
        run.save(out, 'comparison.json', result)
        for key in ('direct', 'rollout'):
            print(key, {k: v for k,v in result['checks'][key].items() if k != 'rows'}, flush=True)
        print('Negative controls', result['controls'], flush=True)
        if not result['pass_cpu']:
            raise RuntimeError('CPU gate failed. Do not use these artifacts for a device run.')
        run.save(out, 'result.json', dict(pass_cpu=True, files=writer['files'], torch=writer['torch'],
                 ort=result['ort'], numpy=result['numpy'], onnx=writer['onnx'], scripts=scripts,
                 pins={path.name: value for path, value in PINS.items()}, structure=result['structure'],
                 monitor=dict(write=before, compare=after), comparison=digest(out/'comparison.json'),
                 inputs=middle.INPUTS, outputs=middle.OUTPUTS, cases=replay.CASES))


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise SystemExit('Use the private development Python with -I -B')
    main(sys.argv[1:])
