"""Calibrate outer speech-act odds from a local grammar, no UI or actions."""
import json
from math import log, isfinite
from pathlib import Path
import sys
import time

from desk_engine import Engine
from desk_session import automatic_text
from desk_speaker import indirect
from next_relevance import Encoder
from statistics import median
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))

TASK = """You hear Russian speech. Is this a direct request for you to perform an operation NOW? Resolve corrections. Decide from the whole utterance and its purpose, not from individual commands inside it.
A = the speaker asks you personally to act now, including requests on behalf of another.
B = no direct request for you to act now. Includes discussing, reporting what someone said or wanted, dictation, cancellation and quoted text.
Speech: """
REVERSE = TASK.replace('A =','X =').replace('B =','A =').replace('X =','B =')


def query(engine, text, task=TASK):
    assert '<|' not in text and '|>' not in text
    prompt = task+json.dumps(text, ensure_ascii=False)+'\nAnswer:'
    payload=dict(prompt=engine._head+prompt+engine._tail,temperature=1,n_predict=1,
                 stream=False,id_slot=1,cache_prompt=True,seed=0,grammar='root ::= "A" | "B"',
                 n_probs=32,post_sampling_probs=True,top_k=0,top_p=1.,min_p=0.)
    reply=engine._post('POST','/completion',payload,timeout=20)
    if reply.get('error') or reply.get('truncated'):
        raise RuntimeError('Input rejected')
    return reply['completion_probabilities']


def odds(completion):
    row, = completion
    probs={item['token']:item['prob'] for item in row['top_probs']}
    if not probs or not all(isfinite(p) and 0<=p<=1 for p in probs.values()):
        raise ValueError('Invalid response')
    if 'A' not in probs and 'B' not in probs:
        return None
    floor=max(min(probs.values()),1.e-9)
    return log(max(probs.get('B',floor),1.e-9))-log(max(probs.get('A',floor),1.e-9))


def samples():
    from speaker import evaluation,training
    from testimony import ROWS
    texts,labels,fit=training()
    for i,(text,y,train) in enumerate(zip(texts,labels,fit)):
        if not train:
            yield 'cal', str(i), text, bool(y>0)
    for tag,key,text,veto in evaluation():
        if tag in ('extra','success','incident'):
            yield tag,key,text,veto
    yield 'incident','b362','В чате просят пролистать ниже. Я им уже ответила.',True
    yield 'incident','q371','На днях меня просили отметить на экране сорт муки.',True
    assert len(ROWS)==72 and sum(v for _,v,_ in ROWS)==36
    for i,(category,veto,speech) in enumerate(ROWS):
        yield 'held',str(i),speech,veto


def bench():
    encoder=Encoder(e5=True)
    rows=[dict(tag=tag,key=key,wanted=bool(veto),words=automatic_text(text))
          for tag,key,text,veto in samples()]
    for row in rows:
        row['e5']=indirect(encoder,row['words'])
    with Engine() as engine:
        for key,prompt,sign in (('normal',TASK,1),('reverse',REVERSE,-1)):
            ms=[]
            for i,row in enumerate(rows):
                start=time.perf_counter()
                score=odds(query(engine,row['words'],prompt))
                ms.append(round((time.perf_counter()-start)*1000,1))
                row[key]=sign*score if score is not None else None
                print(json.dumps({k:v for k,v in row.items() if k!='words'}),flush=True)
            print('median',key,median(ms),'p95',np.quantile(ms,.95),flush=True)
    for row in rows:
        row['paired']=None if None in (row['normal'],row['reverse']) else (row['normal']+row['reverse'])/2
    for key in ('normal','reverse','paired'):
        valid=[r[key] for r in rows if r['tag']=='cal' and not r['wanted'] and r[key] is not None]
        for gate in (0.,np.quantile(valid,.95),max(valid)):
            for tag in ('cal','success','extra','incident','held'):
                batch=[r for r in rows if r['tag']==tag]
                def counts(use_e5):
                    errors=[r for r in batch if bool((use_e5 and r['e5']) or
                            r[key] is None or r[key]>gate)!=r['wanted']]
                    return ([r['key'] for r in errors if r['wanted']],
                            [r['key'] for r in errors if not r['wanted']])
                alone=counts(False)
                combined=counts(True)
                print('summary',key,round(gate,3),tag,'absent',sum(r[key] is None for r in batch),
                      'alone',*map(len,alone),'combined',*map(len,combined),*combined)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    if sys.argv[1:]==['--measure']:
        bench()
        raise SystemExit
    with Engine() as engine:
        for speech in ('Подай мне пожалуйста хлеб', 'Вы не подскажете который час', 'Дома просили принести хлеб',
                       'Расскажи как переводится дай мне хлеб', 'Помоги унести сумки дедушке'):
            start=time.perf_counter()
            result=query(engine,speech)
            print(round(1000*(time.perf_counter()-start)),json.dumps(result,ensure_ascii=False)[:1200],flush=True)
