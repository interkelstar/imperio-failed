"""Compare exact installed publications with offline full-context decoding.

Use only pinned synthetic studies, in-memory 16 kHz PCM and the current
desktop quantization policy. Do not mix with live acceptance or use this
module as a recognizer. The earlier trials and runtime builds differ.
"""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'bench/timeline'),str(ROOT/'bench/speech')]
from replay import RUNS
from compare import offline, full, words, edits
sys.addaudithook(offline)

PINS = (*RUNS,
        ('arbor','1798453293301889100','ed0c6a19f940469a7d6429546ef67ac86b698ca8a14a8d0c19fb5ee10b802c06'),
        ('transfer','1798438851416284900','31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'),
        ('flow','1798435722184183200','87b17b1f371ccb525281ed437caaadffcaf45ed3c501e26492c43794daf19b1d'))


def inputs():
    for suite,stamp,digest in PINS:
        folder = ROOT/'bench'/(suite+'_holdout')
        raw = (folder/'evidence'/('trial-'+stamp+'.jsonl')).read_bytes()
        assert sha256(raw).hexdigest()==digest
        audio = json.loads(subprocess.check_output(
            [sys.executable,'-I','-B','-X','utf8',str(folder/'sound.py'),'--render'],
            stdin=subprocess.DEVNULL,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW))
        for line in raw.splitlines():
            row = json.loads(line)
            if not row.get('full_audio'):
                continue
            key = row['case']['key']
            pcm = b64decode(audio[key][0])
            assert sha256(pcm).hexdigest()==row['pcm_sha256'],key
            final = [data[0] for _,e,data in row['events'] if e=='speech' and data[1]]
            if len(final)!=1:
                print('outside single-utterance path',key,file=sys.stderr)
                continue
            yield pcm,dict(key=key,suite=suite,reference=' '.join(row['case']['phrase']),
                           streaming=final[0],negative=not row['case']['transitions'])


def measure():
    from next_giga import load
    clips = list(inputs())
    model = load()
    import torch
    from torch.ao.quantization import quantize_dynamic
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
    full(model,clips[0][0])
    for pcm,row in clips:
        result = full(model,pcm)
        print(json.dumps(dict(**row,**result['text'],ms=result['compute'],
                              audio=len(pcm)/32,encoder=result['encoder'],heads=result['heads'])),flush=True)


def evaluate():
    from desk_session import freeze,automatic_text
    out = subprocess.check_output(
        [sys.executable,'-I','-B','-X','utf8',str(Path(__file__)), '--asr'],
        stdin=subprocess.DEVNULL,timeout=410,creationflags=subprocess.CREATE_NO_WINDOW)
    data = [json.loads(line) for line in out.splitlines()]
    def guarded(text):
        return freeze(automatic_text(text))
    def score(row,mode):
        ref = words(row['reference'])
        observed = words(row[mode])
        return edits(ref,observed)
    for row in data:
        if words(row['streaming'])!=words(row['e2e']):
            print('change',row['key'],score(row,'streaming'),score(row,'e2e'),
                  row['reference'],'|',row['streaming'],'|',row['e2e'],'|',row['raw'])
    for group in ('pooled','negative','positive'):
        rows = [r for r in data if group=='pooled' or r['negative']==(group=='negative')]
        count = len(rows)
        print('size',group,count,'words',sum(len(words(r['reference'])) for r in rows))
        for mode in ('streaming','e2e','raw'):
            errors=[score(r,mode) for r in rows]
            print(group,mode,'errors',sum(errors),'exact',errors.count(0),
                  'improved',sum(score(r,mode)<score(r,'streaming') for r in rows),
                  'worse',sum(score(r,mode)>score(r,'streaming') for r in rows),
                  'removed', [r['key'] for r in rows if guarded(r['streaming']) and not guarded(r[mode])],
                  'added', [r['key'] for r in rows if not guarded(r['streaming']) and guarded(r[mode])])
    print('latency', 'e2e median',round(median(r['encoder']+r['heads']['e2e'] for r in data),1),
          'dual median',median(r['ms'] for r in data),'dual peak',max(r['ms'] for r in data),
          'longest audio',max(r['audio'] for r in data))


if __name__ == '__main__':
    assert (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and Path(sys.executable).resolve()==ROOT/'.local/py/python.exe')
    if sys.argv[1:]==['--measure']:
        evaluate()
    elif sys.argv[1:]==['--asr']:
        measure()
    else:
        raise SystemExit('Specify --measure')
