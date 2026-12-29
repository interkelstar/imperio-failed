"""Use separate isolated interpreters for --live --baseline and --live --desktop.

Run the latter with --expect <baseline digest>. Verify the installation against
its release inventory separately before invoking its interpreter. No model or
application imports in --check. Only deterministic synthetic inputs are used.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import sys
from threading import Barrier
from time import perf_counter
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
APP = Path(sys.executable).resolve().parents[2]
CASES = (
    ('Я', 'Шёл дождь.', 'Пожалуйста, найди, когда начинается весенняя смена.'),
    ('', ' ', '\t\n', '\u00a0узкий\u202fпробел\u200b'),
    ('№17 — 1⅓ кг, €5.20', 'Ёж Е\u0308ж ёж еж', 'Café Cafe\u0301 КИР\r\nлица'),
    ('<pad> <mask> <unk>', '<s>мир</s>', '[CLS] [SEP] :: «А»', '▁два▁слова'),
    ('水車と森', 'السّلام 42', '🍃 👩🏽\u200d🔬 🏳️\u200d🌈', 'İstanbul Straße 𝟠'),
    ('query: Чем покрыть холст?', 'passage: Матовый лак', 'passage: Кисти и краски'),
    ('ветер ' * 60, 'вода ' * 64, 'пять'),
    ('мы ' * 126, 'мы ' * 127),
    ('ёжик за рекой ' * 72, 'начало', 'шестнадцатеричный' * 24),
)
PINS = {
    'next-e5/tokenizer.json': '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39',
    'labels/tokenizer.json': '2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8',
    'next-e5/model.onnx': 'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665',
    'labels/onnx/model_quint8_avx2.onnx': '98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f',
}
BLOCK = {'desk_actions', 'desk_access', 'next_uia', 'desk_keys', 'desk_ui', 'imperio_desktop',
         'comtypes', 'torch', 'win32gui', 'PySide6', 'sounddevice', 'pynput'}


def offline(name, args):
    if name == 'import' and args[0].partition('.')[0] in BLOCK:
        raise RuntimeError('No UI, devices or speech stack')
    # platform.system() used during ORT import also calls the local gethostname.
    if name in ('subprocess.Popen', 'os.system') or (name.startswith('socket.') and name != 'socket.gethostname'):
        raise RuntimeError('Local computation only')


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def assets():
    files = {}
    for name, pin in PINS.items():
        path = APP/'.local'/name
        assert path.resolve(strict=True) == path
        with path.open('rb') as src:
            files[name] = file_digest(src, 'sha256').hexdigest()
        if APP == ROOT or name.endswith('.json'):
            assert files[name] == pin, name
        if name.endswith('.onnx'):
            data = path.with_name('vocabulary.bin')
            if APP != ROOT and data.exists():
                assert data.resolve(strict=True) == data
                with data.open('rb') as src:
                    files[name+'/external'] = file_digest(src, 'sha256').hexdigest()
    return files


def tokens(item):
    return (item.ids, item.attention_mask, item.type_ids, item.special_tokens_mask,
            item.tokens, item.offsets, item.word_ids, item.sequence_ids,
            [tokens(t) for t in item.overflowing])


def vector(array):
    import numpy as np
    assert array.dtype.kind == 'f' and np.isfinite(array).all()
    return array.dtype.str, array.shape, sha256(array.tobytes(order='C')).hexdigest()


def row(pair, key):
    side, index = key
    encoder = pair[side]
    batch = list(CASES[index])
    items = encoder.tokens.encode_batch(batch)
    assert len(items) == len(batch)
    length = max(len(t.ids) for t in items)
    assert all(len(t.ids) == length for t in items)
    overflow = any(t.overflowing for t in items)
    if overflow:
        assert length == (128, 64)[side]
    units, hidden = encoder.features(batch)
    assert len(units) == len(batch) and (hidden is None) == overflow
    if hidden is not None:
        assert [len(v) for v in hidden] == [sum(t.attention_mask) for t in items]
    return dict(length=length, overflow=overflow, ids=digest(list(map(tokens, items))),
                pooled=vector(units), hidden=None if overflow else digest(list(map(vector, hidden))))


def schedule():
    return [(side, i) for i in range(len(CASES)) for side in (0, 1)]


def run(baseline, expected):
    import psutil
    host = psutil.Process()
    start = perf_counter()
    marks = []

    def mark(stage):
        memory = host.memory_info()
        marks.append(dict(stage=stage, elapsed_ms=round((perf_counter()-start)*1000, 2),
                          private_mib=round(memory.private/2**20, 2),
                          peak_commit_mib=round(memory.peak_pagefile/2**20, 2),
                          working_set_mib=round(memory.rss/2**20, 2)))

    mark('initial')
    # Only the unused PRIME constant would otherwise import the UIA stack.
    sys.modules['desk_intent'] = SimpleNamespace(PRIME=None)
    import desk_resident
    import next_relevance
    import onnxruntime as ort
    import tokenizers
    import numpy as np
    ort.disable_telemetry_events()
    for module in (desk_resident, next_relevance, ort, tokenizers, np, psutil):
        assert Path(module.__file__).resolve(strict=True).is_relative_to(APP)
    mark('imports')
    if baseline:
        a = next_relevance.Retrieval()
        b = next_relevance.Encoder()
    else:
        a = desk_resident.screen_models()
        b = a.comparison
    pair = a, b
    mark('loaded')
    assert a.tokens is not b.tokens
    assert all(e.model.get_providers() == ['CPUExecutionProvider'] for e in pair)
    keys = schedule()
    rows = {k: row(pair, k) for k in keys}
    for side in range(2):
        assert {r['overflow'] for k, r in rows.items() if k[0] == side} == {True, False}
    mark('sequential')
    barrier = Barrier(4, timeout=30)

    def reader(lane):
        for i in range(len(keys)):
            k = keys[(i + lane) % len(keys)]
            barrier.wait()
            try:
                assert row(pair, k) == rows[k], (lane, i, k)
            except BaseException:
                barrier.abort()
                raise

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(reader, range(4)))
    mark('parallel')
    for k in reversed(keys):
        assert row(pair, k) == rows[k], k
    mark('reverse')
    # Full core serialization allocates transient buffers. Keep it after timing.
    cores = [sha256(e.tokens.model.__getstate__()).hexdigest() for e in pair]
    result = dict(corpus=digest(CASES), cores=cores, rows=[(k, rows[k]) for k in keys])
    value = digest(result)
    assert BLOCK.isdisjoint(sys.modules)
    print(json.dumps(dict(mode='baseline' if baseline else 'desktop', installed=APP != ROOT,
                          digest=value, matched=None if not expected else value == expected,
                          marks=marks, ort=ort.__version__, tokenizers=tokenizers.__version__,
                          core_parity=cores[0] == cores[1], per_side=[
                              {field: digest([rows[k][field] for k in keys if k[0] == side])
                               for field in ('ids', 'pooled', 'hidden')} for side in range(2)])))
    assert cores[0] == cores[1], 'Unigram cores differ'
    if expected and value != expected:
        raise SystemExit('Encoder parity failed')


def main():
    cli = argparse.ArgumentParser()
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    side = cli.add_mutually_exclusive_group()
    side.add_argument('--baseline', action='store_true')
    side.add_argument('--desktop', action='store_true')
    cli.add_argument('--expect')
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error('Use the isolated interpreter with -I -B')
    assert APP == ROOT or APP == Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    assert Path(sys.executable).resolve() == APP/'.local/py/python.exe'
    assert all(Path(p).resolve().is_relative_to(APP) for p in sys.path)
    sys.addaudithook(offline)
    if args.check:
        assert not (args.baseline or args.desktop or args.expect)
        assert len(set(schedule())) == 18 and len(CASES) == 9
        assert set(PINS.items()) <= set(json.loads((ROOT/'packaging/weights.json').read_bytes()).items())
        assert not {'numpy', 'tokenizers', 'onnxruntime', 'desk_resident'} & sys.modules.keys()
        print('Inert check only', digest(CASES), len(schedule())*6, 'batch calls')
        return
    if not (args.baseline or args.desktop) or (args.baseline and APP != ROOT):
        cli.error('Use --baseline in development or --desktop in the target interpreter')
    if args.expect is not None:
        assert len(args.expect) == 64 and len(bytes.fromhex(args.expect)) == 32
    os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', OPENBLAS_NUM_THREADS='1')
    print(json.dumps(dict(assets=assets())), file=sys.stderr, flush=True)
    run(args.baseline, args.expect.lower() if args.expect else None)


if __name__ == '__main__':
    main()
