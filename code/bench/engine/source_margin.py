"""Test a fixed refusal bias on synthetic document provenance, without actions."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from external_source import (load,automatic_text,BenchEngine,PRIME,source_permits,watch,live,LAB)
from desk_intent import BYLINE


def evaluate(engine, rows, penalty=4.596):
    actual = engine._receive
    def bias(body, *args):
        assert (body['prompt'].startswith(engine._head + BYLINE) and body['id_slot']==1
                and body['n_predict']==1 and body['grammar']=='root ::= "A" | "B"')
        return actual(dict(body,logit_bias=[['B',penalty]]),*args)
    records=[]
    def measure():
        start=clock()
        a=source_permits(engine,words,title,live)
        return a,round(1000*(clock()-start),1)
    for group,w,title,*_ in rows:
        if group not in ('direct','here','other'):
            continue
        words=automatic_text(w)
        a,ms=measure()
        with patch.object(engine,'_receive',side_effect=bias):
            b,extra=measure()
        records.append(dict(category=group,ordinary=a,strict=b,ms=ms,reused_ms=extra))
    return records


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    previous=load(HERE/'proof_cases.py','9da8c97a8a7adac187ec27ab19731ee2b3d0448fd193a93eb9ad58407aeb0a1f',48)
    previous+=load(HERE/'reading_cases.py','dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d',60)
    recent=load(HERE/'external_cases.py','39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f',48)
    incident=load(HERE/'other_incident.py','b99ab311c56fc9126400210c53c6ed4c18dab7a5e57066e252bcfa088a1393c7',1)
    studies=[('previous',previous),('recent',recent),('incident',incident)]
    penalty=4.596
    if sys.argv[1:]:
        dataset,digest=sys.argv[1:]
        held=load(Path(dataset),digest,64)
        assert Counter(g for g,*_ in held)==dict(direct=16,here=16,other=32)
        assert len({w for _,w,*_ in held})==64
        studies.append(('transfer',held))
        penalty=1.0
    info={}
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        for label,rows in studies:
            data=evaluate(e,rows,penalty)
            for k in ('ordinary','strict'):
                print(label,k,dict(Counter(r['category'] for r in data if r[k])),
                      'ms',median(r['ms'] for r in data),
                      'new permissions',[i for i,r in enumerate(data) if r[k] and not r['ordinary']],flush=True)
            out=LAB/f'margin-{label}-{int(clock()*1000)}.json'
            with out.open('x') as stream:
                json.dump(data,stream)
            print(out.name)
        e.forget()
    print(info)
    assert info['samples'] and not info['unexpected']
