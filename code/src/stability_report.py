"""Check PCM identity, score complete tasks and keep all interruptions visible."""
import csv
import json
import sys
from pathlib import Path
from transfer_report import read,score

def fast(row):
    return row['ok'] and row['after_signal']<=500

def write(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def summarize(first,second,before,cancel,out,recheck=None):
    reference={int(r['id']):r for r in csv.DictReader(Path('docs/transfer-samples.csv').open(encoding='utf8'))
               if r['run']=='final'}
    passes=[read(first),read(second)]
    rows=[]
    runs=[('foreground',passes[0]),('isolated',passes[1])]
    if recheck:
        runs.append(('isolated-followup',read(recheck)))
    for group,data in runs:
        print(group,score(data,data))
        print('not run',sorted(set(reference)-set(data)))
        print('focus errors',sum(r['result']=='lost focus' for r in data.values()))
        print('lost', [i for i in data if reference[i]['ok']=='True' and not data[i]['ok']])
        for i,r in data.items():
            assert all(r[k]==reference[i][k] for k in ('sha','app','lang','phrase'))
            rows.append(dict(run=group,**r))
    common=sorted(set(passes[0]).intersection(passes[1]))
    print('both successful',[i for i in common if all(d[i]['ok'] for d in passes)])
    write(out/'stability-samples.csv',rows)
    trials=[]
    for group,source in [('before',before),('after',cancel)]:
        current=[dict(run=group,**json.loads(line)) for line in
                 Path(source).read_text(encoding='utf-8-sig').splitlines() if line.startswith('{')]
        restarted=[r for r in current if r['mode'] not in ('control','cold')]
        print(group,'replays',len(restarted),'passed',sum(r['ok'] for r in restarted),'fast',sum(map(fast,restarted)))
        trials.extend(current)
    write(out/'interruption-samples.csv',trials)

if __name__=='__main__':
    summarize(*sys.argv[1:5],Path(sys.argv[5]),*sys.argv[6:])
