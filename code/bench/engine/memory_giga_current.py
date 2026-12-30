"""Check the real desktop speech loader against the archived stock CPU result."""
from base64 import b64decode
from hashlib import file_digest, sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEECH = 'src/next_giga.py'
PYTHON = '.local/py/python.exe'
SOURCE = 'ef9c569983834c8364dc515e18ddc3220e1dfdcd8d05dfba704ba31b0bca541a'
STOCK = '0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a'


def study():
    # Keep even the experiment's directory off the subject's import path.
    helper = HERE/'memory_giga.py'
    assert helper.resolve(strict=True) == helper
    with helper.open('rb') as f:
        assert file_digest(f, 'sha256').hexdigest() == (
            '0f948c060f05dfc22b198ee20ad0b06754913145b923959ac4d07fa5239ffe0a')
    spec = importlib.util.spec_from_file_location('stock_study', helper)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def receipts(m):
    assert m.digest(m.RECEIPTS) == '2df33d01136cbad3200f41051a9d99025c021abe83148482732f415f05b9547d'
    ref = {r['case']['key']:r for r in map(json.loads, m.RECEIPTS.read_bytes().splitlines())}
    assert len(ref) == 24
    return ref


def traversal(result, keys):
    assert [list(row) for row in result['rows']] == [list(keys), list(reversed(keys))]
    assert sum(len(v['packets']) for row in result['rows'] for v in row.values()) == 3526


def inputs(m):
    assert Path(sys.executable).resolve() == m.PY
    assert m.digest(ROOT/SPEECH) == SOURCE, 'Review and pin the new desktop source first'
    assert m.digest(m.ACOUSTIC/'recover.py') == '6ae394a64c2a940be900ce08308795be37eb6539d47fb647327ba8847f91ce8e'
    assert m.digest(m.ACOUSTIC/'render.py') == '800210ceaa97ebc54407840c1e132df41417f6352caddc9a591292cd19f0a2a3'
    manifest = ROOT/'packaging/weights.json'
    assert m.digest(manifest) == 'b14aa2981e6c7b830f47564e6b1baae34f06a9071c267adb1054528470a4e52f'
    weights = {'.local/'+k:v for k,v in json.loads(manifest.read_bytes()).items()
               if k.startswith('next-giga/')}
    assert len(weights) == 5
    ref = receipts(m)
    previous = m.LOCAL/'giga-load-tlidrm59/0-stock.json'
    assert m.digest(previous) == STOCK
    base = json.loads(previous.read_bytes())
    assert base['mode'] == 'stock'
    traversal(base, ref)
    m.verify([base])
    sys.path[:0] = [str(HERE), str(m.ACOUSTIC)]
    import recover
    original, _ = recover.verify_selection()
    assert list(original) == list(ref)
    return ref, weights, base


def target(m, weights, installed):
    if not installed:
        assert all(m.digest(ROOT/k) == v for k,v in weights.items())
        return ROOT, {'mode':'development'}
    name, expected = installed
    path = Path(name).resolve(strict=True)
    assert path.is_relative_to(m.LOCAL/'delivery') and path.name == 'installed.json'
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected.lower()
    data = json.loads(raw)
    files = data['files']
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    assert root.resolve(strict=True) == root and root != ROOT
    assert {PYTHON, SPEECH, 'bin/Imperio.exe', '.local/py/python312._pth',
            '.local/lab/torch/__init__.py', '.local/lab/safetensors/torch.py',
            '.local/support/psutil/__init__.py'} <= files.keys()
    assert files[SPEECH] == SOURCE and weights.items() <= files.items()
    for k,v in files.items():
        file = root/k
        assert file.resolve(strict=True).is_relative_to(root) and m.digest(file) == v, k
    return root, dict(mode='installed', inventory=expected.lower(), version=data['version'],
                      product=data['product'], verified_files=len(files))


def child(m, mode, root):
    sys.addaudithook(m.offline)
    raw = sys.stdin.buffer.read(12*m.MIB)
    assert raw.startswith(b'GO\n') and len(raw) < 12*m.MIB
    assert mode in ('development','installed') and (root == ROOT) == (mode == 'development')
    assert Path(sys.executable).resolve() == root/PYTHON
    assert m.digest(root/SPEECH) == SOURCE
    assert all(Path(path).resolve().is_relative_to(root) for path in sys.path)
    ref = receipts(m)
    bank = {k:b64decode(v, validate=True) for k,v in json.loads(raw[3:]).items()}
    del raw
    assert list(bank) == list(ref)
    assert all(sha256(data).hexdigest() == ref[k]['planned_pcm'] for k,data in bank.items())
    import psutil
    proc = psutil.Process()
    marks = []
    start = clock()

    def mark(stage):
        x = proc.memory_info()
        marks.append(dict(stage=stage, ms=round((clock()-start)*1000), private=x.private//m.MIB,
                          rss=x.rss//m.MIB, peak=x.peak_pagefile//m.MIB, peak_rss=x.peak_wset//m.MIB))

    mark('initial')
    import next_giga as g
    assert Path(g.__file__).resolve() == root/SPEECH and g.ASSETS == root/'.local/next-giga'
    assert os.environ['OPENBLAS_NUM_THREADS'] == '1'
    model = g.load(desktop=True)
    mark('converted')
    warm = g.DesktopDecoder(model)
    for _ in range(12):
        warm.feed(bytes(1280))
    warm.finish()
    del warm
    mark('ready')
    rows = []
    for order in (list(bank), list(reversed(bank))):
        rows.append({k:m.transcribe(model,bank[k]) for k in order})
        mark('forward' if len(rows) == 1 else 'reverse')
    state = m.fingerprint(model)
    mark('fingerprint')
    assert all(Path(path).resolve().is_relative_to(root) for path in sys.path)
    modules = {}
    for name in ('next_giga','torch','safetensors.torch','modeling_gigaam','numpy','psutil'):
        path = Path(sys.modules[name].__file__).resolve(strict=True)
        modules[name] = path.relative_to(root).as_posix()
    assert modules['modeling_gigaam'] == '.local/next-giga/modeling_gigaam.py'
    print(json.dumps(dict(mode=mode, state=state, rows=rows, marks=marks, modules=modules)))


def main(m, args):
    assert args in (['--check'], ['--live']) or (
        len(args) == 4 and args[:2] == ['--live','--installed'])
    ref, weights, base = inputs(m)
    if args == ['--check']:
        assert not {'torch','onnxruntime','numpy','next_giga'} & sys.modules.keys()
        print('Pinned production source, original stock record and Estuary selection verified')
        return
    from memory_edge import owner
    with owner():
        root, identity = target(m, weights, args[2:])
        out = Path(tempfile.mkdtemp(dir=m.LOCAL, prefix='giga-load-'))
        print(out, identity, flush=True)
        bank, renders = m.clips(ref, out)
        (out/'renders.json').write_text(json.dumps(renders))
        # Only the ASR job changes interpreter and entry point. Both synthetic
        # render jobs above use the original development toolchain.
        with patch.object(m,'PY',root/PYTHON), patch.object(m,'__file__',__file__):
            raw, monitor = m.spawn(out, identity['mode'], args=[root], bank=bank)
        result = json.loads(raw)
        assert result['mode'] == identity['mode']
        result.update(monitor=monitor, identity=identity, source=SOURCE, reference=STOCK)
        path = out/'current.json'
        path.write_text(json.dumps(result), encoding='utf8')
        print(path, m.digest(path), result['marks'], result['modules'], flush=True)
        traversal(result, ref)
        m.verify([base, result])


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise RuntimeError('Use -I -B')
    helper = study()
    if sys.argv[1:2] == ['--child']:
        assert len(sys.argv) == 4 and Path.cwd().parent == helper.LOCAL
        assert Path.cwd().name.startswith('giga-load-')
        child(helper, sys.argv[2], Path(sys.argv[3]))
    else:
        main(helper, sys.argv[1:])
