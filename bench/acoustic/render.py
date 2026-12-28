"""Reproduce the acoustic study in an isolated Piper process, never on disk."""
import ast
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = '00eab7d6de725b244139a45a8a1a290630a4dd31312681fe06f9f85330739171'
KINDS = ('tab', 'repair', 'other', 'local', 'mention', 'unclear')
SEEDS = dict(fit=9461, cal=5219, held=2305, single=4173)


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline benchmark')


def data(name):
    if name not in SEEDS:
        raise ValueError('Unknown partition')
    local = name in ('fit', 'cal')
    text = (HERE / ('material.py' if local else 'held.py')).read_bytes()
    if not local and PIN not in (sha256(text).hexdigest(),
                                sha256(text.replace(b'\r\n', b'\n')).hexdigest()):
        raise ValueError('Unexpected independent data')
    key = name.upper() if local else 'HELD'
    tree = ast.parse(text)
    node, = [v for v in tree.body if isinstance(v, ast.Assign) and
             isinstance(v.targets[0], ast.Name) and v.targets[0].id == key]
    rows = ast.literal_eval(node.value)
    counts = dict.fromkeys(KINDS, 4 if name == 'cal' else 12)
    if name == 'fit':
        counts.update(tab=32, repair=16)
    if (type(rows) is not tuple or Counter(k for k, _, _ in rows) != counts or
            len({(a, b) for _, a, b in rows}) != len(rows) or
            not all(isinstance(s, str) and s.strip() for r in rows for s in r)):
        raise ValueError('Unexpected sample design')
    return rows


def conditions(name):
    rows = data(name)
    rng = random.Random(SEEDS[name])
    gaps, rates = {}, {}
    for kind in KINDS:
        n = sum(row[0] == kind for row in rows)
        gaps[kind] = [0, 100, 200, 300] * (n//4)
        rates[kind] = [.93, .98, 1.02, 1.07] * (n//4)
        rng.shuffle(gaps[kind])
        rng.shuffle(rates[kind])
    for i, (kind, first, rest) in enumerate(rows):
        yield i, kind, first, rest, gaps[kind].pop(), rates[kind].pop()


def render(name):
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig

    ort.set_seed(SEEDS[name])
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    def say(text, rate):
        chunks = voice.synthesize(text, SynthesisConfig(length_scale=rate))
        raw = b''.join(c.audio_int16_bytes for c in chunks)
        pcm = audioop.ratecv(raw, 2, 1, voice.config.sample_rate, 16000, None)[0]
        active = [j for j in range(0, len(pcm), 320) if audioop.rms(pcm[j:j+320], 2) > 100]
        if not active:
            raise RuntimeError('Empty synthetic audio')
        return pcm[active[0]:active[-1]+320]

    for index, kind, first, rest, gap, rate in conditions(name):
        if name == 'single':
            pcm = say(first + ' ' + rest, rate)
            prefix = tail = None
        else:
            a, b = say(first, rate), say(rest, rate)
            pcm = a + bytes(32*gap) + b
            prefix = len(a)/32
            tail = prefix+gap
        print(json.dumps(dict(index=index, kind=kind, prefix_ms=prefix, tail_ms=tail,
                              end_ms=len(pcm)/32, sha256=sha256(pcm).hexdigest(),
                              pcm=b64encode(pcm).decode('ascii'))))


if __name__ == '__main__':
    sys.addaudithook(offline)
    if (not sys.flags.isolated or not sys.flags.dont_write_bytecode or not sys.flags.utf8_mode
            or Path(sys.executable).resolve() != ROOT/'.local/py/python.exe'
            or len(sys.argv) != 2 or sys.argv[1] not in {'--'+k for k in SEEDS}):
        raise SystemExit('Use .local/py/python.exe -I -B -X utf8 with --fit, --cal, --held or --single')
    render(sys.argv[1][2:])
