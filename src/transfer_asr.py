"""Offline recognition experiment on the same cached transfer clips, no UI."""
import csv
import time
import statistics
import sys
from pathlib import Path
from open_speech import Revision
from transfer_check import cases, audio
from transfer_report import normalize

def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a):
        row=[i+1]
        for j,y in enumerate(b):
            row.append(min(row[-1]+1,prev[j+1]+1,prev[j]+(x!=y)))
        prev=row
    return prev[-1]

def main():
    clips=[audio(lang,phrase) for _,lang,phrase,_ in cases]
    rows=[]
    for model in ['asr','small']:
        decoder=Revision(path=Path('.local')/model)
        decoder.decode(clips[0],'en')
        for i,(_,lang,phrase,_) in enumerate(cases):
            t=time.perf_counter()
            text=decoder.decode(clips[i],lang)
            ms=round(1000*(time.perf_counter()-t))
            ref=normalize(phrase)
            rows.append(dict(model=model,id=i,language=lang,phrase=phrase,hypothesis=text,ms=ms,
                             errors=distance(ref,normalize(text)),words=len(ref)))
        del decoder
    with Path(sys.argv[1]).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for model in ['asr','small']:
        for lang in ['ru','en']:
            subset=[r for r in rows if r['model']==model and r['language']==lang]
            print(model,lang,statistics.median(r['ms'] for r in subset),sum(r['errors']==0 for r in subset),
                  sum(r['errors'] for r in subset),sum(r['words'] for r in subset))

if __name__=='__main__':
    main()
