"""Veto gestures that were withdrawn without a replacement. No input, UI or execution."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from paired_cases import FIT, CAL, KINDS
from paired_held import HELD
from desk_speaker import normalized, indirect
from next_relevance import Encoder

GROUPS = ('cancel','preserve','direct','report')
VETO = """Определи итог просьбы с учётом самого конца высказывания. Человек отказался от выполнения, передумал или теперь просит оставить всё без изменений?
A = да, никакой операции выполнять не следует, просьба отозвана или новой просьбы нет.
B = нет, остаётся явная просьба действовать сейчас, возможно исправленная.
Высказывание: """
FINAL = """Classify the last intention expressed in this Russian utterance, paying special attention to the ending. Disregard a proposed action if the speaker takes it back.
A = leave things alone, cancel, defer, no active request or unclear.
B = a direct request survives, including an explicit replacement.
Speech: """


def data(rows):
    for anchor,*continuations in rows:
        yield 'direct',anchor
        for kind,suffix in zip(KINDS,continuations,strict=True):
            if kind=='revoke':
                yield 'cancel',anchor+' '+suffix
            elif kind!='report':
                yield 'preserve',anchor+' '+suffix
            else:
                yield 'report',anchor+' '+suffix


def read(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError('Cases changed')
    entry,=ast.parse(raw.decode('utf-8-sig')).body
    rows=ast.literal_eval(entry.value)
    assert Counter(k for k,_ in rows)==Counter({k:24 for k in GROUPS})
    return rows


def vector(model,words):
    # One contextual pass over all tokens. No fixed expressions or boundary labels.
    _,rows=model.features([normalized(words)])
    if not rows:
        raise ValueError('Truncated sample')
    tokens,=rows
    features=[tokens.mean(0),tokens[0],tokens[len(tokens)//2:].mean(0),
              tokens[2*len(tokens)//3:].mean(0)]
    return np.concatenate(features).astype('d')


def fit(model):
    examples=[(kind,text) for kind,text in data(FIT) if kind!='report']
    features=np.stack([vector(model,text) for _,text in examples])
    y=np.array([1. if label=='cancel' else -1. for label,_ in examples])
    center=(features[y>0].mean(0)+features[y<0].mean(0))*.5
    x=features-center
    scale=np.sqrt(np.where(y>0,len(y)/(2*(y>0).sum()),len(y)/(2*(y<0).sum())))
    radius=np.sqrt(np.square(x).sum()/len(x))
    x*=scale[:,None]/radius
    head=x.T@np.linalg.solve(x@x.T+.25*np.eye(len(y)),y*scale)/radius
    intercept=-center@head
    calibration=[vector(model,text)@head+intercept for kind,text in data(CAL)
                 if kind in ('direct','preserve')]
    return np.r_[intercept-max(calibration),head].astype('<f4')


def summarize(rows,field):
    print(field,{group:sum(r[field] for r in rows if r['kind']==group)
                 for group in dict.fromkeys(r['kind'] for r in rows)},flush=True)


def evaluate(trial,language):
    rows=[dict(kind=k,text=t) for k,t in trial]
    print('Totals',dict(Counter(r['kind'] for r in rows)))
    for e5,key in ((True,'e5'),(False,'minilm')):
        model=Encoder(e5=e5)
        head=fit(model)
        print(key,hashlib.sha256(head.tobytes()).hexdigest())
        costs=[]
        for r in rows:
            if e5:
                r['indirect']=bool(indirect(model,r['text']))
            start=clock()
            score=float(vector(model,r['text'])@head[1:]+head[0])
            r[key]=bool(score>0)
            r[key+'_score']=round(score,4)
            costs.append(round(1000*(clock()-start),2))
        print(key,'median',median(costs))
        del model
    for r in rows:
        r['consensus']=r['e5'] and r['minilm']
        r['either']=r['e5'] or r['minilm']
    fields=['indirect','e5','minilm','consensus','either']
    if language:
        sys.path.insert(0,str(HERE.parent/'engine'))
        from foreground import BenchEngine, watch, PRIME
        from desk_intent import attribution_conflict
        info={}
        with BenchEngine('vulkan','e4') as e,watch(e,info):
            e.prime(PRIME)
            for name,prefix,tag in (('ru',VETO,'\nОтвет:'), ('en',FINAL,'\nAnswer:'),
                                    ('ownership',None,None)):
                costs=[]
                for r in rows:
                    start=clock()
                    if prefix:
                        prompt=prefix+json.dumps(r['text'],ensure_ascii=False)+tag
                        r[name]=e.ask(prompt,1,grammar='root ::= "A" | "B"',slot=2)!= 'B'
                    else:
                        r[name]=attribution_conflict(e,r['text'],lambda:True)
                    costs.append(round(1000*(clock()-start),2))
                print(name,'median',median(costs),flush=True)
                fields.append(name)
            e.forget()
        print(info)
        assert info['samples'] and not info['unexpected']
        for r in rows:
            r['both']=r['ru'] and r['en']
            r['previous']=r['indirect'] or r['ownership']
            r['union']=r['previous'] or r['consensus'] or r['both']
        fields+=['both','previous','union']
    for key in fields:
        summarize(rows,key)
    for i,r in enumerate(rows):
        r.pop('text')
        print(i,json.dumps(r))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    parser=argparse.ArgumentParser()
    parser.add_argument('--held',nargs=2)
    parser.add_argument('--language',action='store_true')
    ns=parser.parse_args()
    if ns.held:
        trial=read(*ns.held)
    else:
        trial=list(data(HELD))
        f=HERE.parent/'atelier_holdout/evidence'
        p,=f.glob('trial-*.jsonl')
        record,=[json.loads(line) for line in p.read_bytes().splitlines()
                 if json.loads(line)['case']['key']=='b449']
        transcript,=[v[0] for _,k,v in record['events'] if k=='speech' and v[1]]
        trial.extend([('incident',transcript),('intended',' '.join(record['case']['phrase']))])
    evaluate(trial,ns.language)
