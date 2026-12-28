"""Frozen scoring of synthetic complete input, oracle prefixes and causal cuts."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from runner import ROOT, serve, psutil, NetworkCheck, asset
sys.path.insert(0,str(ROOT/'bench/acoustic'))
import render
from next_accel_probe import counters

QUESTIONS = {
    'first': dict(type='choice',instructions='What does the Russian speaker want now?',criteria={
        'tab':'Switch to a particular already open browser tab identified by its topic.',
        'local':'Stay on the current page to read, scroll or interact.',
        'other':'Use an app, a window or open a website.',
        'wait':'Unclear or incomplete, a correction, negation, quotation or mention.'}),
    'clear': dict(type='noul',instructions='Есть однозначная прямая просьба перейти на уже открытую вкладку по теме, без исправлений и отмен?'),
    'veto': dict(type='noul',instructions='Is this a correction, cancellation, quotation or instruction not to act?')
}


def clips(name):
    result = subprocess.check_output([sys.executable,'-I','-B','-X','utf8',str(ROOT/'bench/acoustic/render.py'),
                                      '--'+name],stdin=subprocess.DEVNULL,timeout=240,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
    all_rows = []
    for line in result.splitlines():
        row = json.loads(line)
        pcm = base64.b64decode(row.pop('pcm'),validate=True)
        assert hashlib.sha256(pcm).hexdigest()==row['sha256']
        assert len(pcm)/32==row['end_ms'] and len(all_rows)==row['index']
        all_rows.append((row,pcm))
    return all_rows


def score(query,source):
    begin = time.perf_counter()
    req = dict(questions=QUESTIONS)
    if isinstance(source,bytes):
        req['media'] = [asset(source)]
    else:
        req['state'] = source
    answer = query(req)
    elapsed = 1000*(time.perf_counter()-begin)
    result = answer['answers']
    p = float(result['first']['probabilities']['tab'])
    clear = float(result['clear']['noul'])
    veto = float(result['veto']['noul'])
    assert all(0<=v<=1 for v in (p,clear,veto))
    top = result['first']['choice']=='tab'
    return dict(p=p,clear=clear,veto=veto,top=top,
                joint=top and p>=.5 and clear>=.5 and veto<.5,
                ms=round(elapsed,3),tokens=answer['usage']['input_tokens'])


def test():
    prefix, singles, texts = clips('held'),clips('single'),render.data('held')
    assert len(prefix)==len(singles)==len(texts)==72
    with NetworkCheck(psutil.Process()), serve() as (child,query):
        start = time.perf_counter()
        score(query,bytes(32000))
        print('warmup_ms',round((time.perf_counter()-start)*1000),flush=True)
        times = child.cpu_times()
        start = time.perf_counter()
        rows = []
        memory = 0
        with counters(child.pid) as sample:
            for i,((cut,joined),(single,pcm),(kind,a,b)) in enumerate(zip(prefix,singles,texts)):
                assert cut['kind']==kind==single['kind']
                segments = []
                expires = 0.
                for t in range(960,int(single['end_ms']),320):
                    if t < expires:
                        continue
                    response = score(query,pcm[:32*t])
                    expires = t+response['ms']
                    segments.append(dict(start=t,live=expires<min(t+320,single['end_ms']),**response))
                    sample()
                row = dict(index=i,kind=kind,waveform=single['sha256'],end=single['end_ms'],
                           changes=segments,oracle=score(query,joined[:round(32*cut['prefix_ms'])]),
                           audio=score(query,pcm),text=score(query,a+' '+b))
                memory = max(memory,child.memory_info().rss)
                print(json.dumps(row),flush=True)
                rows.append(row)
                sample()
        used = child.cpu_times()
        print('elapsed_s',round(time.perf_counter()-start,2),'cpu_s',
              round(used.user+used.system-times.user-times.system,2),'peak_mib',memory//1048576)
    summarize(rows)


def summarize(rows):
    for group in ('audio','oracle','text','changes'):
        lat = [e['ms'] for row in rows for e in (row[group] if group=='changes' else (row[group],))]
        print('summary',group,len(lat),'median',round(statistics.median(lat),2),'p95',
              round(statistics.quantiles(lat,n=100)[94],2),'max',round(max(lat),2))
    for vote in ('top','joint'):
        accepted = Counter()
        for row in rows:
            kind = row['kind']
            for group in ('oracle','audio','text'):
                if row[group][vote]:
                    accepted[group,kind]+=1
            live = [e['start'] for e in row['changes'] if e['live'] and e[vote]]
            if live:
                accepted['any',kind]+=1
            if any(b-a==320 for a,b in zip(live,live[1:])):
                accepted['pair',kind]+=1
        print('summary',vote,render.KINDS)
        for group in ('oracle','audio','text','any','pair'):
            print('summary',group,[accepted[group,k] for k in render.KINDS])


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    if sys.argv[1:]!=['--held']:
        raise SystemExit('Specify --held for the synthetic decision benchmark')
    test()
