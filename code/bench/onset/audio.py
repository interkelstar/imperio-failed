"""One local voice. A changed branch reuses the actual original PCM prefix."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = 'b27b2254383c93cae27029250f062336d47d4e58f551cc8a0c18ad457e8b76a6'
KINDS = ('yes', 'no', 'reported', 'local', 'other')
SEED = 53921


def offline(event, args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


def read(name, n):
    raw = (HERE / (name+'.jsonl')).read_bytes().replace(b'\r\n', b'\n')
    if name == 'held':
        assert sha256(raw).hexdigest() == PIN
    rows = [json.loads(line) for line in raw.splitlines()]
    assert len(rows) == n
    for row in rows:
        assert set(row) == {*KINDS, 'titles', 'target', 'first'}
        assert len(row['titles']) == len(set(row['titles'])) == 6 and 1 <= row['target'] <= 5
        for k in KINDS[2:]:
            assert isinstance(row[k], list) and len(row[k]) == 2
        parts = [row['first'], row['yes'], row['no'], *(v for k in KINDS[2:] for v in row[k])]
        assert all(isinstance(s, str) and len(s.split()) >= 4 for s in parts)
    return rows


def scenes(test):
    if test:
        return read('held', 16)
    return read('train_a', 24)+read('train_b', 24)


def conditions(mode):
    rows = scenes(mode != 'train')
    single = mode == 'single'
    rng = random.Random(SEED+int(mode != 'train'))
    for i, row in enumerate(rows):
        if not i%4:
            gap, speed = [], []
            for group in range(4):
                gap.append(rng.sample([0,100,200,300],4))
                speed.append(rng.sample([.90,.96,1.03,1.10],4))
        for j, kind in enumerate(KINDS):
            group = max(0, j-1)
            a,b = (row['first'],row[kind]) if j < 2 else row[kind]
            yield (i, kind, a, b, None if single else gap[group][i%4], speed[group][i%4])


def render(mode):
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    ort.set_seed(SEED)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))

    def say(text, rate):
        config = SynthesisConfig(length_scale=rate)
        chunks = voice.synthesize(text, config)
        pcm = b''.join(c.audio_int16_bytes for c in chunks)
        pcm = audioop.ratecv(pcm, 2, 1, voice.config.sample_rate, 16000, None)[0]
        active = [p for p in range(0,len(pcm),320) if audioop.rms(pcm[p:p+320],2) > 100]
        return pcm[active[0]:active[-1]+320]

    for i, kind, a, b, gap, rate in conditions(mode):
        if gap is None:
            prefix = None
            pcm = say(a+' '+b,rate)
        else:
            if kind != 'no':
                initial = say(a,rate)
            prefix = len(initial)/32
            pcm = initial + bytes(gap*32) + say(b,rate)
        print(json.dumps([i,kind,prefix,sha256(pcm).hexdigest(),b64encode(pcm).decode('ascii')]),
              flush=True)


if __name__ == '__main__':
    sys.addaudithook(offline)
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'
    assert sys.argv[1:] in (['train'], ['held'], ['single'])
    render(sys.argv[1])
