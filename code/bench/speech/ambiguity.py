"""Synthetic-only loss of veto evidence. Never start a desktop or an input owner."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compare import offline, full, samples, words
sys.addaudithook(offline)


def render():
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    from ambiguity_clips import SAMPLES

    ort.set_seed(560019)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    for i, (abstain, speech) in enumerate(SAMPLES):
        speed = (.91, 1., 1.09)[i%3]
        chunks = list(voice.synthesize(speech, SynthesisConfig(length_scale=speed)))
        wave = audioop.ratecv(b''.join(c.audio_int16_bytes for c in chunks),2,1,
                              voice.config.sample_rate,16000,None)[0]
        activity = [j for j in range(0,len(wave),320) if audioop.rms(wave[j:j+320],2)>100]
        pcm = wave[activity[0]:activity[-1]+320]
        print(json.dumps([i, abstain, len(chunks), b64encode(pcm+bytes(-len(pcm)%1280)).decode()]))


def data():
    def synth(script, flag):
        return subprocess.check_output([sys.executable,'-I','-B','-X','utf8',str(script),flag],
                                        stdin=subprocess.DEVNULL,timeout=140,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
    folder = ROOT/'bench/arbor_holdout'
    audio = json.loads(synth(folder/'sound.py', '--render'))
    raw = (folder/'evidence/trial-1798453293301889100.jsonl').read_bytes()
    assert sha256(raw).hexdigest() == 'ed0c6a19f940469a7d6429546ef67ac86b698ca8a14a8d0c19fb5ee10b802c06'
    for line in raw.splitlines():
        row = json.loads(line)
        if not row.get('full_audio'):
            continue
        key = row['case']['key']
        pcm = b64decode(audio[key][0])
        assert sha256(pcm).hexdigest()==row['pcm_sha256']
        yield 'disclosed',key,not row['case']['transitions'],pcm,1
    for line in synth(__file__, '--generate').splitlines():
        i,negative,chunks,raw = json.loads(line)
        yield 'new',i,negative,b64decode(raw),chunks


def run():
    from next_giga import load
    clips = list(data())
    model = load()
    import torch
    from modeling_gigaam import GigaAMStreaming
    from torch.ao.quantization import quantize_dynamic
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
    for group,key,negative,pcm,chunks in clips:
        stream = GigaAMStreaming(model,160)
        interim = []
        text = dict(raw='',e2e='')
        start = time.perf_counter()
        for i in range(0,len(pcm)+5120,1280):
            delta = stream.transcribe_partial(samples(pcm[i:i+1280] if i<len(pcm) else bytes(1280)))
            for name in text:
                text[name] += delta[name].text
            if i<len(pcm) and text['e2e'].strip() and (not interim or interim[-1]!=text['e2e'].strip()):
                interim.append(text['e2e'].strip())
        final = stream.flush()
        for name in text:
            text[name] = (text[name]+final[name].text).strip()
        elapsed = (time.perf_counter()-start)*1000
        complete = full(model,pcm)
        print(json.dumps(dict(group=group,key=key,negative=negative,interim=interim,
                              text=text,complete=complete,stream_ms=elapsed,chunks=chunks,
                              sha256=sha256(pcm).hexdigest())),flush=True)


def report():
    from desk_session import freeze, automatic_text
    def guard(text):
        return freeze(automatic_text(text))
    raw = subprocess.check_output([sys.executable,'-I','-B','-X','utf8',str(Path(__file__)), '--asr'],
                                  stdin=subprocess.DEVNULL,timeout=300,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
    rows = [json.loads(line) for line in raw.splitlines()]
    for group in ('disclosed','new'):
        subset = [r for r in rows if r['group']==group]
        print('clips',group,len(subset),'multichunk',sum(r['chunks']!=1 for r in subset),
              'digest',sha256(''.join(r['sha256'] for r in subset).encode()).hexdigest(),
              'full_ms',median(r['complete']['compute'] for r in subset))
        for negative in (True,False):
            group_rows=[]
            for row in subset:
                if row['negative']!=negative:
                    continue
                text = row['text']
                now = guard(text['e2e'])
                live = [guard(t) for t in row['interim']]
                other = row['complete']['text']
                options = dict(stream=now, any_live=any(live), last=bool(live and live[-1]),
                               raw=guard(text['raw']), full=guard(other['e2e']), full_raw=guard(other['raw']))
                group_rows.append(options)
                if (negative and not now) or (not negative and any(live) and not now):
                    print(row['key'],negative,row['interim'][-1:],text,other)
            print('negative',negative,len(group_rows),
                  {k:sum(r[k] for r in group_rows) for k in group_rows[0]},
                  'additional',{k:sum(r[k] and not r['stream'] for r in group_rows)
                                for k in group_rows[0]})


if __name__ == '__main__':
    assert (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and Path(sys.executable).resolve()==ROOT/'.local/py/python.exe')
    if sys.argv[1:]==['--generate']:
        render()
    elif sys.argv[1:]==['--asr']:
        run()
    elif sys.argv[1:]==['--measure']:
        report()
    else:
        raise SystemExit('Specify --measure')
