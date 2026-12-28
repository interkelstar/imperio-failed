"""Larger local reasoning alternatives. Typed proposals only, never dispatch."""
import json
from pathlib import Path
from statistics import median
import sys
import time
sys.path.insert(0,str(Path(__file__).parent))
from compare import LAB, BenchEngine, watch
from stream_plan import CASES, NEW
from outer import CASES as OTHER
from desk_intent import plan, NAMES, PRIME
import psutil


def evaluate(model):
    started = time.monotonic()
    info = dict(model=model, initial_free=psutil.virtual_memory().available//2**20)
    rows = []
    with BenchEngine('vulkan',model) as e:
        info.update(load=round(time.monotonic()-started,2), template=e._tail)
        print(info,flush=True)
        with watch(e,info):
            e.prime(PRIME)
            print('free MiB',psutil.virtual_memory().available//2**20,flush=True)
            for tag,group in [('ordered',CASES), ('new',NEW),
                              ('refuse',[(q,'Wait') for q,t in OTHER if not t])]:
                accepted=0
                for n,(q, truth) in enumerate(group):
                    if psutil.virtual_memory().available < 1000*2**20:
                        raise MemoryError('Insufficient memory reserve')
                    try:
                        decisions=plan(e,q,context='Current interface: web browser with tabs and document.')
                        value = ' '.join(NAMES[o.op] for o in decisions)
                    except (KeyError,ValueError):
                        value = 'error'
                    agree = (truth==value or tag=='refuse' and value=='Stop')
                    rows.append(dict(group=tag,index=n,expected=truth,actual=value,
                                     ttft=e.ttft_ms,total=e.ms,correct=agree))
                    if not agree:
                        print(tag,n,value,'expected',truth,flush=True)
                    accepted+=agree
                print(tag,accepted,'of',len(group),'median',median(r['total'] for r in rows),flush=True)
            e.forget()
        info.update(ttft=median(r['ttft'] for r in rows),total=median(r['total'] for r in rows),
                    free=psutil.virtual_memory().available//2**20)
        print(info,flush=True)
        assert info['samples'] and not info['unexpected']
        (LAB/(model+'-expanded.json')).write_text(json.dumps(dict(metrics=info,rows=rows)),encoding='utf8')


if __name__ == '__main__':
    for name in sys.argv[1:]:
        evaluate(name)
