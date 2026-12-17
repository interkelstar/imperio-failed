"""Check alignment and summarize locally generated transfer_check JSONL runs."""
import csv
import json
import re
import statistics
import sys
from pathlib import Path

def read(*names):
    rows={}
    for name in names:
        for line in Path(name).read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('{'):
                r=json.loads(line)
                if r['id'] in rows:
                    raise ValueError('Duplicate case in one pass')
                rows[r['id']]=r
    return rows

def normalize(text):
    return re.findall(r'\w+',text.casefold().replace('ё','е'))

def score(data,ids):
    rows=[data[i] for i in ids]
    complete=[r for r in rows if r['ok']]
    times=[r['after_signal'] for r in complete]
    if any(t is None for t in times):
        raise ValueError('Missing timing for successful task')
    return dict(n=len(rows),completed=len(complete),fast=sum(t<=500 for t in times),
                median_ms=statistics.median(times) if times else None,
                exact_final=sum(normalize(r['phrase'])==normalize(r['goal']) for r in rows),
                missing_final=sum(not r['goal'] for r in rows))

def report(before,after,repeat,destination,final=None):
    result=[]
    runs=[('baseline',before,range(16)),('frozen',after,range(16)),('repeat',repeat,range(8,16))]
    if final is not None:
        runs.append(('final',final,range(16)))
    for group,data,ids in runs:
        for i in ids:
            row=data[i]
            if any(row[k]!=before[i][k] for k in ('phrase','sha','expected','app','lang')):
                raise ValueError('Unpaired input '+str(i))
            result.append(dict(run=group,**row))
        print(group,score(data,ids))
        if group!='repeat':
            print('development',score(data,range(8)))
            print('held out',score(data,range(8,16)))
    print('lost completions',[i for i in before if before[i]['ok'] and not after[i]['ok']])
    print('both fast',[i for i in range(8,16) if all(d[i]['ok'] and d[i]['after_signal']<=500 for d in (after,repeat))])
    with Path(destination).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in result for k in row)),lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)

if __name__=='__main__':
    first,held,current,again,out,*final=sys.argv[1:]
    report(read(first,held),read(current),read(again),out,read(*final) if final else None)
