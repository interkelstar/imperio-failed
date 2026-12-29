"""One continuous rendition per sentence and a shared-boundary diagnostic."""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import direction as d
ROOT = d.roles.ROOT
SEED = 580829
PIN = '1e4e2a1e63c890398ca3a1a3cb29c1f4a59933911e01a3060fbc1ab125d288e7'


def offline(event,args):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):
        raise OSError('Offline experiment')


def stimuli():
    blob = (HERE/'held.jsonl').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(blob).hexdigest()==PIN
    lines = [json.loads(v) for v in blob.splitlines()]
    assert len(lines)==48 and Counter(r['kind'] for r in lines)==dict.fromkeys(d.OPS,3)|dict(
        other=8,deny=8,repair=8)
    rng = random.Random(SEED)
    familiar = {text for author in ('a','b') for text,*_ in d.samples(author)}
    assert len({d.roles.normalize(r['words'].replace('|',' ')) for r in lines})==48
    plan = []
    for i,r in enumerate(lines):
        assert r['key']==i+1
        raw = r['words']
        assert d.roles.normalize(raw.replace('|',' ')) not in familiar
        if r['kind'] in (*d.OPS,'repair'):
            left,right = raw.split('|')
            assert left.strip() and right.strip()
        else:
            assert '|' not in raw
        plan.append(r)
    for mode in ('whole','split'):
        subset = [r for r in plan if mode=='whole' or '|' in r['words']]
        order = []
        for kinds in (d.OPS,('repair',),('deny','other')):
            rows = [r for r in subset if r['kind'] in kinds]
            rng.shuffle(rows)
            for i,r in enumerate(rows):
                if not i%4:
                    speeds = rng.sample([.87,.94,1.04,1.12],4)
                    pauses = rng.sample([0,100,200,300],4)
                order.append((mode,r['key'],r['kind'],r['words'],speeds[i%4],
                              None if mode=='whole' else pauses[i%4]))
        rng.shuffle(order)
        yield from order


def render():
    import audioop
    import onnxruntime as rt
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    rt.set_seed(SEED)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    def clip(text,speed):
        config = SynthesisConfig(length_scale=speed)
        raw = b''.join(c.audio_int16_bytes for c in voice.synthesize(text.strip(),config))
        pcm = audioop.ratecv(raw,2,1,voice.config.sample_rate,16000,None)[0]
        active = [p for p in range(0,len(pcm),320) if audioop.rms(pcm[p:p+320],2)>100]
        return pcm[active[0]:active[-1]+320]
    for mode,key,_,words,speed,gap in stimuli():
        edge = None
        if mode=='whole':
            pcm = clip(words.replace('|',' '),speed)
        else:
            before,after = words.split('|')
            a = clip(before,speed)
            edge = len(a)/32
            pcm = a+bytes(gap*32)+clip(after,speed)
        print(json.dumps([mode,key,edge,sha256(pcm).hexdigest(),b64encode(pcm).decode()]),flush=True)


if __name__=='__main__':
    sys.addaudithook(offline)
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    render()
