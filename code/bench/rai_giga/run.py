"""Private CPU feasibility study for the fixed 160 ms GigaAM middle stack."""
from base64 import b64decode
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Timer
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/'.local'
ENGINE = HERE.parent/'engine'
PY = LOCAL/'py/python.exe'
SOURCE = '0ce5b4e2569a6400236f682994d61472f585cc5c7df539c18111af185d2aa35e'
STOCK = '0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a'
PINS = {
    PY:'4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a',
    PY.with_name('python312._pth'):'89cdb09753fc0f7ee3ae73f03090a1c201dc42e5495df2b748515b76e23c2ec3',
    ROOT/'src/next_giga.py':SOURCE,
    ROOT/'src/next_child.py':'0a7f620155d2aadd402e432d0249a3eb22e346bdd22c3363b8bc257e9b3b61f6',
    ENGINE/'memory_giga.py':'0f948c060f05dfc22b198ee20ad0b06754913145b923959ac4d07fa5239ffe0a',
    ENGINE/'memory_edge.py':'b05a369b6738f11e909a2d4b3125742f739c3a4ba38d4b389e64bc9fc02d05d2',
    ENGINE/'memory.py':'76b4804b62a079f948ac20c4b789cab814c3df03ca5ffb611bfdf129ce276440',
    ENGINE/'compare.py':'b6d1db4bad3ba4add16507dae4b25d7d33a000fa691ecf74fa26f991d7d78b1c',
    HERE.parent/'estuary_holdout/run.py':'7a7e0e3972eb46397eeeba6a4eff7016d05c16ba32cab404617359bc5461f239',
    LOCAL/'next-giga/config.json':'05bc09964ee47e29c1e926ef01d70978e3d686d102f1ca0324067bead88682ca',
}
WARM, SAMPLES = 8, 320
sys.path.insert(0, str(HERE))
import middle
import profile_cpu


def digest(path):
    assert path.resolve(strict=True) == path
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def setup():
    assert Path(sys.executable).resolve(strict=True) == PY
    assert LOCAL.resolve(strict=True) == LOCAL and (HERE.parent/'estuary_holdout/reserve').is_dir()
    for path, expected in PINS.items():
        assert digest(path) == expected, path.name
    sys.path.insert(0, str(ENGINE))
    import memory_giga as study
    assert Path(study.__file__).resolve() == ENGINE/'memory_giga.py'
    # Pin this revision of next_giga explicitly, retaining every other
    # source, manifest, input, process, timeout and job check in the study.
    study.SOURCE = SOURCE
    sys.addaudithook(study.offline)
    ref = study.check()
    return study, ref


def echo():
    """A private echo peer, not an ASR process or a device latency estimate."""
    for i in range(WARM+SAMPLES):
        generation, index = divmod(i, 32)
        data = sys.stdin.buffer.read(middle.MESSAGE)
        body = middle.unpack(data, generation+1, index, 4)
        sys.stdout.buffer.write(middle.pack(generation+1, index, 4, bytes(body)))
        sys.stdout.buffer.flush()
    print('done', flush=True)


def ipc(study, out):
    times = []

    class Ping(subprocess.Popen):
        # Reuse the stock supervisor. The only change for this child is
        # synchronous exchanges instead of one large communicate payload.
        def communicate(self, input=None, timeout=None):
            assert input == b'GO\n' and timeout == 160
            timer = Timer(25, self.kill)
            timer.start()
            try:
                body = bytes(range(256)) * 48
                self.stdin.write(input)
                for i in range(WARM+SAMPLES):
                    generation, index = divmod(i, 32)
                    msg = middle.pack(generation+1, index, 4, body)
                    start = perf_counter_ns()
                    self.stdin.write(msg)
                    self.stdin.flush()
                    response = self.stdout.read(middle.MESSAGE)
                    elapsed = perf_counter_ns()-start
                    assert response == msg
                    if i >= WARM:
                        times.append(elapsed)
                return super().communicate(timeout=10)
            finally:
                timer.cancel()
                timer.join(2)

    protocol = SimpleNamespace(Popen=Ping, PIPE=subprocess.PIPE,
                               CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
    with patch.object(study, 'subprocess', protocol), patch.object(study, '__file__', __file__):
        raw, monitor = study.spawn(out, 'echo')
    assert raw.strip() == b'done' and len(times) == SAMPLES
    return dict(monitor=monitor, bytes_each_way=middle.MESSAGE,
                times_ns=times, round_trip=profile_cpu.describe(times))


def child(study, ref, mode):
    assert Path.cwd().parent == LOCAL and Path.cwd().name.startswith('giga-load-')
    assert all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path)
    assert os.environ['OPENBLAS_NUM_THREADS'] == '1'
    assert sys.stdin.buffer.read(3) == b'GO\n'
    if mode == 'echo':
        return echo()
    assert mode in ('profile', 'layout')
    raw = sys.stdin.buffer.read(12*study.MIB)
    assert len(raw) < 12*study.MIB
    study.check(full=True)
    import next_giga as g
    assert Path(g.__file__).resolve() == ROOT/'src/next_giga.py' and g.ASSETS == study.LAB
    assert g.SOURCE == digest(study.LAB/'modeling_gigaam.py')
    start = perf_counter_ns()
    if mode == 'layout':
        assert not raw
        model = g.load()
        import torch
        torch.set_num_threads(2)
        ready = perf_counter_ns()-start
        result = dict(mode=mode, rows=middle.validate_layout(model.encoder))
    else:
        bank = {k:b64decode(v, validate=True) for k,v in json.loads(raw).items()}
        del raw
        assert list(bank) == list(ref)
        assert all(sha256(data).hexdigest() == ref[k]['planned_pcm'] for k,data in bank.items())
        start = perf_counter_ns()
        model = g.load(desktop=True)
        warm = g.DesktopDecoder(model)
        for _ in range(12):
            warm.feed(bytes(1280))
        warm.finish()
        del warm
        ready = perf_counter_ns()-start
        result = profile_cpu.profile(model, bank, study)
    assert all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path)
    assert Path(sys.modules['modeling_gigaam'].__file__).resolve() == study.LAB/'modeling_gigaam.py'
    print(json.dumps(dict(result, load_ns=ready), allow_nan=False))


def save(out, name, obj):
    path = out/name
    with path.open('x', encoding='utf8') as f:
        json.dump(obj, f, allow_nan=False)
    print(path, digest(path), flush=True)


def main(args):
    study, ref = setup()
    if args[:1] == ['--child'] and len(args) == 2:
        return child(study, ref, args[1])
    assert args in (['--check'], ['--live'], ['--layout'])
    middle.check()
    assert profile_cpu.describe([2000000, 1000000, 3000000]) == dict(
        n=3, median_ms=2, p95_ms=3, max_ms=3, total_ms=6)
    if args == ['--check']:
        assert not {'numpy','torch','onnxruntime','next_giga','modeling_gigaam'} & sys.modules.keys()
        print('Pinned study and speech sources, 24 public receipts, geometry and frame checks passed')
        return
    from memory_edge import owner
    with owner():
        study.check(full=True)
        out = Path(tempfile.mkdtemp(dir=LOCAL, prefix='giga-load-'))
        print(out, flush=True)
        info = dict(source=SOURCE, inputs=middle.INPUTS, outputs=middle.OUTPUTS,
                    scripts={name:digest(HERE/name) for name in ('run.py','middle.py','profile_cpu.py')})
        if args == ['--layout']:
            with patch.object(study, '__file__', __file__):
                raw, monitor = study.spawn(out, 'layout')
            layout = json.loads(raw)
            assert layout['mode'] == 'layout' and len(layout['rows']) == 44
            save(out, 'layout.json', dict(layout, monitor=monitor, **info))
            print('FP32 maximum errors', {k:max(row[k] for row in layout['rows'])
                                          for k in ('output_max','state_max')})
            return
        previous = LOCAL/'giga-load-tlidrm59/0-stock.json'
        assert digest(previous) == STOCK
        base = json.loads(previous.read_bytes())
        assert base['mode'] == 'stock' and list(base['rows'][0]) == list(ref)
        study.verify([base])
        sys.path.insert(0, str(study.ACOUSTIC))
        import recover
        assert Path(recover.__file__).resolve() == study.ACOUSTIC/'recover.py'
        assert list(recover.verify_selection()[0]) == list(ref)
        echo_result = ipc(study, out)
        save(out, 'ipc.json', echo_result)
        print('Isolated pipe round trip', echo_result['round_trip'], flush=True)
        bank, renders = study.clips(ref, out)
        with patch.object(study, '__file__', __file__):
            raw, monitor = study.spawn(out, 'profile', bank=bank)
        result = json.loads(raw)
        measurements = result.pop('measurements')
        save(out, 'profile.json', dict(info, reference=STOCK, measurements=measurements,
                                       monitor=monitor, renders=renders, load_ns=result['load_ns']))
        assert result['mode'] == 'current'
        assert [list(r) for r in result['rows']] == [list(ref), list(reversed(ref))]
        assert sum(len(v['packets']) for row in result['rows'] for v in row.values()) == 3526
        study.verify([base, result])
        data = {k:{name:v for name,v in record.items() if name != 'samples'}
                for k,record in measurements.items()}
        save(out, 'verified.json', dict(data, echo=echo_result['round_trip'], matched_packets=3526,
                                        reference=STOCK, profile=digest(out/'profile.json'),
                                        transport=digest(out/'ipc.json')))
        for name, row in data.items():
            print(name, 'process seconds', row['process_ns']/1e9, row['summary']['active'])


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise SystemExit('Use the private development Python with -I -B')
    main(sys.argv[1:])
