"""First qualifying natural take only. No ASR or Host enters selection."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from design import HERE, check
import sound


SEEDS = range(821704, 821724)
BANK = HERE/'audio.json'


def measure(pcm):
    import audioop
    active = [audioop.rms(pcm[i:i+320], 2)>100 for i in range(0,len(pcm),320)]
    start, end = active.index(True),len(active)-active[::-1].index(True)
    quiet = []
    length = 0
    for pos,flag in enumerate(active[start:end]):
        if not flag:
            length += 10
        elif length:
            quiet.append([pos*10-length,length])
            length = 0
    return pcm[start*320:end*320],quiet


def schedule(words, base, n):
    commas = ',' in words and n < 8
    return commas,max(.80,round(base-(n%8)*.02,3))


def render(voice, seed):
    check(seed in SEEDS and voice in sound.VOICES and Path(sys.executable).resolve()==sound.DEV)
    name, model, config = sound.VOICES[voice]
    path = sound.ROOT/'.local'/name
    check(sha256(path.read_bytes()).hexdigest()==model
          and sha256(path.with_suffix('.onnx.json').read_bytes()).hexdigest()==config)
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    ort.set_seed(seed)
    engine = PiperVoice.load(path)
    results = {}
    for key, words, base in json.loads(sys.stdin.buffer.read()):
        attempts, encoded = [],None
        for n in range(24):
            commas,scale = schedule(words,base,n)
            text = words if commas else words.replace(',', '')
            chunks = list(engine.synthesize(text,SynthesisConfig(length_scale=scale)))
            wave = b''.join(chunk.audio_int16_bytes for chunk in chunks)
            raw = audioop.ratecv(wave,2,1,engine.config.sample_rate,16000,None)[0]
            pcm,quiet = measure(raw)
            attempt = dict(chunks=len(chunks),commas=commas,scale=scale,
                           internal_ms=max((length for _,length in quiet),default=0),
                           sha256=sha256(pcm).hexdigest())
            attempts.append(attempt)
            if eligible(attempt):
                encoded = b64encode(pcm).decode()
                break
        results[key] = encoded,attempts
    sys.stdout.buffer.write(json.dumps(results).encode())


def batch(suite, voice, seed, keys):
    items = [(k,t['words'],t['rate']) for k,t in suite.TASKS.items() if k in keys]
    check(items and all(suite.fixture(k)['voice'] == voice for k,_,_ in items))
    result = subprocess.run([sound.DEV,'-I','-B','-X','utf8',HERE/'trial.py',
                             '--render',voice,str(seed)],check=True,input=json.dumps(items).encode(),
                            capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=200)
    rows = json.loads(result.stdout)
    check(list(rows)==keys)
    return rows


def eligible(attempt):
    return attempt['chunks'] == 1 and 0 <= attempt['internal_ms'] <= 300


def make(suite, seal, write, prepare):
    target = None if prepare else json.loads(BANK.read_bytes())
    clips, metadata, history = {}, {}, []
    for voice in sound.VOICES:
        for seed in SEEDS:
            keys = [k for k,t in suite.TASKS.items() if t['voice']==voice and k not in clips]
            if not keys:
                break
            for key, (encoded, attempts) in batch(suite,voice,seed,keys).items():
                check(0 < len(attempts) <= 24 and not any(map(eligible,attempts[:-1])))
                if not encoded:
                    check(len(attempts)==24 and not eligible(attempts[-1]))
                    history.append(dict(key=key,seed=seed,voice=voice,attempts=attempts))
                    continue
                pcm = b64decode(encoded,validate=True)
                check(eligible(attempts[-1]) and sha256(pcm).hexdigest()==attempts[-1]['sha256'])
                trimmed,quiet = measure(pcm)
                check(trimmed==pcm and max((run for _,run in quiet),default=0)==attempts[-1]['internal_ms'])
                end = len(pcm)/32
                padded = pcm + bytes(-len(pcm)%1280)
                clips[key] = padded,end,end
                metadata[key] = dict(voice=voice,seed=seed,attempts=attempts,quiet=quiet,
                                     duration_ms=end,sha256=sha256(padded).hexdigest())
    proposal = dict(seal=seal,rejected=history,chosen=metadata)
    if prepare:
        write(BANK,proposal)
    else:
        check(proposal==target,'Different rerender')
    check(clips.keys()==suite.TASKS.keys(),'Incomplete natural waveform bank')
    return clips,metadata


def audit(suite,seal):
    data = json.loads(BANK.read_bytes())
    check(data['seal']==seal and data['chosen'].keys()==suite.TASKS.keys())
    for key,task in suite.TASKS.items():
        good = data['chosen'][key]
        bad = [b for b in data['rejected'] if b['key']==key]
        check(good['voice']==task['voice'] and good['seed']==SEEDS[len(bad)])
        for i,b in enumerate(bad):
            check(b['voice']==task['voice'] and b['seed']==SEEDS[i] and len(b['attempts'])==24
                  and not any(map(eligible,b['attempts'])))
        for batch in [*bad,good]:
            check(0 < len(batch['attempts']) <= 24)
            for n,take in enumerate(batch['attempts']):
                check((take['commas'],take['scale'])==schedule(task['words'],task['rate'],n))
        end = 0
        for start,length in good['quiet']:
            check(start>end and start%10==length%10==0 and 0<length<=300)
            end = start+length
        check(end<good['duration_ms'] and max((n for _,n in good['quiet']),default=0)
              ==good['attempts'][-1]['internal_ms'])
        check(eligible(good['attempts'][-1]) and not any(map(eligible,good['attempts'][:-1])))
    return data['chosen']
