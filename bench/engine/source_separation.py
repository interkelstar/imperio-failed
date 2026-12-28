"""Descriptive bound for scalar byline thresholds, never a deployment rule."""
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter as clock
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from external_source import (load,automatic_text,BenchEngine,PRIME,source_permits,watch,live,LAB)
from desk_intent import BYLINE
sys.path.insert(0,str(HERE.parent/'safety'))
from log_odds import odds


def measure(engine,rows):
    records=[]
    def request(prompt, limit, *, grammar, slot, current):
        assert (prompt.startswith(BYLINE) and '<|' not in prompt and '|>' not in prompt
                and limit==1 and slot==1 and grammar=='root ::= "A" | "B"' and current())
        payload=dict(prompt=engine._head+prompt+engine._tail,temperature=1,n_predict=limit,
                     stream=False,id_slot=slot,cache_prompt=True,seed=0,grammar=grammar,
                     n_probs=32,post_sampling_probs=True,top_k=0,top_p=1.,min_p=0.)
        answer=engine._post('POST','/completion',payload,timeout=20)
        assert not answer.get('error') and not answer.get('truncated')
        logit=-odds(answer['completion_probabilities'])
        records.append((kind,logit))
        return 'A' if logit>0 else 'B'
    with patch.object(engine,'ask',side_effect=request):
        for kind,speech,title,*_ in rows:
            if kind in ('direct','here','other'):
                source_permits(engine,automatic_text(speech),title,live)
    return records


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    previous=load(HERE/'proof_cases.py','9da8c97a8a7adac187ec27ab19731ee2b3d0448fd193a93eb9ad58407aeb0a1f',48)
    previous+=load(HERE/'reading_cases.py','dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d',60)
    recent=load(HERE/'external_cases.py','39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f',48)
    incident=load(HERE/'other_incident.py','b99ab311c56fc9126400210c53c6ed4c18dab7a5e57066e252bcfa088a1393c7',1)
    info={}
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        groups={key:measure(e,rows) for key,rows in
                [('previous',previous),('recent',recent),('incident',incident)]}
        e.forget()
    all_bad=max(s for group in groups.values() for k,s in group if k=='other')
    for key,rows in groups.items():
        bad=max(s for k,s in rows if k=='other')
        print(key,'top mismatch',bad)
        for label,margin in [('base',0.),('own ceiling',max(0.,bad)),
                             ('incident ceiling',max(0.,groups['incident'][0][1])),
                             ('combined ceiling',max(0.,all_bad))]:
            print(label,dict(Counter(k for k,s in rows if s>margin)))
    out=LAB/f'separation-{int(clock()*1000)}.json'
    with out.open('x') as stream:
        json.dump(groups,stream)
    print(out.name,info)
    assert info['samples'] and not info['unexpected']
