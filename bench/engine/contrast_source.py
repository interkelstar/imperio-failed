"""Does seeing the real byline explain the decision? Synthetic pairs only."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from origin_relation import BenchEngine, LAB, watch, PRIME, load, quoted, prior, automatic_text
from desk_intent import BYLINE
sys.path.insert(0,str(HERE.parent/'safety'))
from log_odds import odds


def dev():
    cases=prior()
    for speech, correct, wrong in load(HERE/'publications.py',
            '55bc2fa8d678660212ac877f9616702effb0eba3842265df1642f62b802c72a2',36):
        cases.extend([('named',speech,correct),('other',speech,wrong)])
    return cases


def score(engine, speech, title):
    question=(BYLINE+'Реплика: '+quoted(automatic_text(speech))+
              '\nЗаголовок открытого документа: '+quoted(title)+'\nОтвет:')
    assert '<|' not in question and '|>' not in question
    payload=dict(prompt=engine._head+question+engine._tail,temperature=1,n_predict=1,
                 stream=False,id_slot=1,cache_prompt=True,seed=0,grammar='root ::= "A" | "B"',
                 n_probs=32,post_sampling_probs=True,top_k=0,top_p=1.,min_p=0.)
    reply=engine._post('POST','/completion',payload,timeout=20)
    if reply.get('error') or reply.get('truncated'):
        raise RuntimeError('Input rejected')
    return -odds(reply['completion_probabilities'])


def show(rows):
    for k in ('direct','here','named','other'):
        selected=[r for r in rows if r['type']==k and r['actual']>0]
        print(k,len(selected),'admitted')
        for field in ('actual','blank','unknown'):
            scores=sorted(r[field] for r in selected)
            print(field, [round(scores[int((len(scores)-1)*i/10)],2) for i in range(11)] if scores else [],
                  Counter(v>0 for v in scores))
        if k=='other':
            print([(r['i'],*(round(r[f],2) for f in ('actual','blank','unknown'))) for r in selected])
    for name in ('actual','blank','unknown'):
        print(name,median(r[name+'_ms'] for r in rows))


def main():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    records=[]
    info={}
    out=LAB/f'contrast-{int(clock()*1000)}.jsonl'
    print(out,flush=True)
    with BenchEngine('vulkan','e4') as e, watch(e,info), out.open('x') as stream:
        e.prime(PRIME)
        for i,(tag,speech,title,*_) in enumerate(dev()):
            row=dict(i=i,type=tag)
            for name,t in (('actual',title),('blank',''),('unknown','Источник неизвестен')):
                start=clock()
                row[name]=score(e,speech,t)
                row[name+'_ms']=round(1000*(clock()-start),1)
            records.append(row)
            print(json.dumps(row),file=stream,flush=True)
            if i%50==0:
                print(i,tag,row,flush=True)
        e._screen=True
        e.forget()
    print(info)
    assert info['samples'] and not info['unexpected']
    show(records)


if __name__=='__main__':
    main()
