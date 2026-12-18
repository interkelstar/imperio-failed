"""Report only aggregate data from synthetic vision probes."""
import json,csv
from collections import Counter
from pathlib import Path
from statistics import median

root=Path('.local/rai')
def write(file,rows):
    with (Path('docs')/file).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def profiles():
    rows=[]
    for backend in ('stock','explicit','gemma'):
        for part in ('vision','embedding','decoder'):
            profile=sorted(root.glob(f'{backend}-{part}_*.json'))[-1]
            data=json.loads(profile.read_text(encoding='utf8'))
            nodes=Counter(e['args']['provider'] for e in data if e['cat']=='Node' and e.get('args',{}).get('provider'))
            runs=[e['dur'] for e in data if e['name']=='model_run']
            row=dict(backend=backend,graph=part,nodes=dict(nodes),runs=len(runs),
                     first_ms=round(runs[0]/1000,2) if runs else None,
                     next_median_ms=round(median(runs[1:])/1000,2) if len(runs)>1 else None)
            print(row)
            rows.append(row)
    write('rai-profiles.csv',rows)

def pairs():
    rows=[]
    for backend in ('stock','explicit','gemma','flm'):
        log=(root/(backend+'.out')).read_text(encoding='utf8')
        batch=[json.loads(line) for line in log.splitlines() if line.startswith('{')]
        assert len(batch)==3
        counters=root/(backend+'.counters')
        peak=None
        if counters.exists():
            with counters.open(encoding='utf-8-sig') as f:
                peak=round(max((float(r['Util']) for r in csv.DictReader(f)),default=0),2)
        for r in batch:
            if 'usage' in r:
                usage=r.pop('usage')
                r.update(ttft_ms=round(1000*usage['prefill_duration_ttft'],1),
                         tokens=usage['completion_tokens'],decode_tps=round(usage['decoding_speed_tps'],2))
            r.update(series_peak=peak,correct='meadow' in r['answer'].lower() and '18' in r['answer'])
        rows.extend(batch)
    write('rai-pairs.csv',rows)

if __name__=='__main__':
    pairs()
    profiles()
