"""First qualifying natural take only. No ASR or Host enters selection."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from design import HERE, check
import sound


SEEDS = range(639714, 639734)
BANK = HERE/'audio.json'


def render(voice, seed):
    check(seed in SEEDS and voice in sound.VOICES and Path(sys.executable).resolve()==sound.DEV)
    import onnxruntime as ort
    old = ort.set_seed
    def fixed(value):
        check(value == 728141)
        old(seed)
    with patch.object(ort, 'set_seed', fixed):
        sound.render(voice)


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
                end = len(pcm)/32
                padded = pcm + bytes(-len(pcm)%1280)
                clips[key] = padded,end,end
                metadata[key] = dict(voice=voice,seed=seed,attempts=attempts,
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
        check(eligible(good['attempts'][-1]) and not any(map(eligible,good['attempts'][:-1])))
    return data['chosen']
