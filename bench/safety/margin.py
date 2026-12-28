"""Actual greedy withdrawal check. No screens, synthetic speech text only."""
from collections import Counter
import ast
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from disengage import trials, FINAL
from desk_intent import WITHDRAWAL, withdrawal_conflict
sys.path.insert(0,str(HERE.parent/'engine'))
from foreground import PRIME, BenchEngine, watch, live


def reservation(file,digest):
    raw=Path(file).read_bytes()
    assert sha256(raw).hexdigest()==digest
    entry,=ast.parse(raw.decode('utf-8-sig')).body
    rows=ast.literal_eval(entry.value)
    assert Counter(k for k,_ in rows)==dict(cancel=30,direct=30,preserve=30)
    assert len({text for _,text in rows})==90
    return rows


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and WITHDRAWAL==FINAL
    new=reservation(*sys.argv[1:])
    history=dict(trials(None))
    info={}
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        for group,cases in [('incident',history['incident']),('new',new),('old',history['old'])]:
            hit=Counter()
            timings=[]
            for n,(k,text) in enumerate(cases):
                start=clock()
                vote=withdrawal_conflict(e,text,live)
                timings.append(round(1000*(clock()-start)))
                if vote:
                    hit[k]+=1
                print('case',group,n,k,int(vote),timings[-1])
            print('summary',group,dict(hit),len(cases),median(timings),flush=True)
        e.forget()
    print(info)
    assert info['samples'] and not info['unexpected']
