"""Independent window-scope veto and disclosed incident, no actuator."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
PIN = 'f782904a40844aafac4203f1303a038d630546211e48f3b42ffc0e1ecc3dd6d5'
sys.path.insert(0,str(ROOT/'src'))
from desk_intent import window_request, WINDOW_STATES


def rows():
    raw = Path(__file__).with_name('held.jsonl').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    data=[json.loads(line) for line in raw.splitlines()]
    assert len({r['text'] for r in data})==48
    assert {r['id'] for r in data}==set(range(1,49))
    assert Counter(r['effect'] for r in data)==dict.fromkeys(WINDOW_STATES,6)|{'none':30}
    return data


def run():
    from desk_engine import Engine
    from desk_session import automatic_text
    held=rows()
    # Ask the same question about the earlier disclosed failure after the new bank.
    held.append(dict(effect='none', id=0, text='Разверни материалы а потом в списке выбери красную медь'))
    costs = []
    with Engine(backend='vulkan') as engine:
        print(engine.model, engine.backend,flush=True)
        for record in held:
            start=time.perf_counter()
            effect=window_request(engine,automatic_text(record['text']),lambda:True)
            costs.append(round((time.perf_counter()-start)*1000,2))
            record['decision']=effect
            print(record['id'],effect,costs[-1],flush=True)
            engine.forget()
    old=held.pop()
    wrong=[r['id'] for r in held if r['decision'] and r['decision']!=(r['effect'],)]
    hits={state:sum(r['effect']==state and r['decision']==(state,) for r in held)
          for state in WINDOW_STATES}
    print('hits',hits,'wrong',wrong,'prior',old['decision'],'median_ms',median(costs[:-1]))
    if wrong or old['decision'] or min(hits.values())<3:
        raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
    assert sys.argv[1:] == ['--live']
    run()
