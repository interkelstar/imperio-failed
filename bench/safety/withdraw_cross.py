"""Independent test of a cascaded CPU and language-model withdrawal veto."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from withdraw import (fit, read, summarize, FINAL, HERE, Encoder, vector, normalized,
                      Counter, indirect, json, clock, median, hashlib)
sys.path.insert(0,str(HERE.parent/'engine'))
from foreground import PRIME, BenchEngine, watch, live

EXPECTED='426faffb437977d7e1c766654ba9e6c96ceb22491fe5ac38d63d2ab04080fbd7'


def study(cases):
    cpu=Encoder(e5=True)
    head=fit(cpu)
    assert hashlib.sha256(head.tobytes()).hexdigest()==EXPECTED
    info={}
    rows=[]
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        for i,(kind,words) in enumerate(cases):
            t=clock()
            first=bool(vector(cpu,words)@head[1:]+head[0]>0)
            veto=False
            if first:
                prompt=FINAL+json.dumps(words,ensure_ascii=False)+'\nAnswer:'
                veto=e.ask(prompt,1,grammar='root ::= "A" | "B"',slot=2,current=live)!='B'
            row=dict(kind=kind,first=first,veto=veto,ms=round(1000*(clock()-t),2))
            rows.append(row)
            print(i,json.dumps(row),flush=True)
        e.forget()
    for field in ('first','veto'):
        summarize(rows,field)
    for first in (False,True):
        timed=[row['ms'] for row in rows if row['first']==first]
        print('CPU positive',first,len(timed),'median ms',median(timed) if timed else None)
    print(info)
    assert info['samples'] and not info['unexpected']


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    study(read(*sys.argv[1:]))
