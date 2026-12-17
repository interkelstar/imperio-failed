"""Check paired recordings and summarize signal, capture, offer and effect timing."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
from transfer_report import read,score
from stability_report import write

def fast(r):
    return r['ok'] and r['after_signal']<=500

def summary(label,rows):
    offsets=sorted(r['after_signal'] for r in rows if r['ok'])
    if not offsets:
        print(label,'no successful tasks')
        return
    print(label,'complete',len(offsets),'fast',sum(map(fast,rows)),'median',median(offsets),
          'p95',offsets[math.ceil(.95*len(offsets))-1],'max',offsets[-1],
          'from release',sum(r['ok'] and r['after_capture']<=500 for r in rows))

def stages(r):
    if 'change' in r and 'end' in r:
        r['after_capture']=r['change']-r['end']
        r['quiet_tail']=r['after_signal']-r['after_capture']
        r['offer_after_signal']=r['offer']-r['end']+r['quiet_tail']
        r['offer_to_change']=r['change']-r['offer']
        r['finish_after_signal']=r['total']-r['end']+r['quiet_tail']
    return r

def report(out,files,veto,release,final_count):
    if not 1<=final_count<=len(files):
        raise ValueError('Specify the number of matching final runs')
    with Path('docs/transfer-samples.csv').open(encoding='utf8') as f:
        ref={int(r['id']):r for r in csv.DictReader(f) if r['run']=='final'}
    rows=[]
    for n,f in enumerate(files):
        series=read(f)
        assert sorted(series)==list(range(16)),f
        for i,r in series.items():
            assert all(ref[i][k]==r[k] for k in ('app','lang','phrase','sha'))
            assert str(r['expected'])==ref[i]['expected']
            if r['ok']:
                assert r['approved']==r['expected'] and r['page'] and r['after_signal'] is not None
            rows.append(dict(run=n,**stages(r)))
        print(n,score(series,series))
        summary(n,series.values())
    write(out/'latency-samples.csv',rows)
    final=rows[-16*final_count:]
    summary('final',final)
    print('early',sum(r['ok'] and r['after_signal']<0 for r in final))
    print('consistently fast',[i for i in range(16) if all(fast(r) for r in final if r['id']==i)])
    for i in range(16):
        hits=[r for r in final if r['id']==i and r['ok']]
        print(i,[(r['after_signal'],r['offer_after_signal'],r['offer_to_change'],r['after_capture']) for r in hits])
    negative=[]
    for n,f in enumerate(veto):
        batch=read(f)
        assert sorted(batch)==list(range(8))
        for i,r in sorted(batch.items()):
            if n:
                assert negative[i]['sha']==r['sha']
            negative.append(dict(run=n,**r))
    write(out/'negation-samples.csv',negative)
    print('negative',sum(r['ok'] for r in negative),len(negative))
    if release:
        subset=[stages(json.loads(line)) for line in release.read_text(encoding='utf-8-sig').splitlines()
                if line.startswith('{')]
        assert [r['id'] for r in subset]==[2,7,7,2]
        assert all(r['phrase']==ref[r['id']]['phrase'] and r['sha']!=ref[r['id']]['sha'] for r in subset)
        write(out/'release-samples.csv',subset)
        summary('shorter trailing silence',subset)
    assert all(r['ok'] and not r['on'] and not r['word_review'] for r in negative)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('files',nargs='+')
    parser.add_argument('--veto',nargs='+',required=True)
    parser.add_argument('--release',type=Path)
    parser.add_argument('--final-count',type=int,default=2)
    report(**vars(parser.parse_args()))
