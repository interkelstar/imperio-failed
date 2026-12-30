"""Check both vetoes in order on all reclassified final proposals. No UI, audio or input."""
from collections import Counter
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from reported import samples, DOMAIN
from desk_engine import Engine
from desk_intent import BROWSER, PRIME, plan, resolve_scope, reported, corroborate
from desk_actions import Order


def trial(engine, case):
    words = case.text
    if not case.browser:
        return
    if case.plan is None:
        raw = plan(engine, words, context=BROWSER, location='none')
    else:
        raw = tuple(Order(op) for op in case.plan)
    if not any(o.op in DOMAIN for o in raw):
        return
    def current():
        return True
    narrowed = resolve_scope(engine,words,(),'none',raw,current)
    if not narrowed or narrowed==raw:
        return
    start = time.monotonic()
    if reported(engine,words,current):
        status = 'reported'
    elif not corroborate(engine,words,narrowed,current):
        status = 'scope'
    else:
        status = 'no veto'
    print(json.dumps(dict(key=case.key, class_name=case.label, confirmed=case.confirmed,
                          steps=[o.op for o in narrowed], result=status,
                          additional_ms=round(1000*(time.monotonic()-start)))),flush=True)
    return status


if __name__ == '__main__':
    with Engine('vulkan','e4') as engine:
        engine.prime(PRIME)
        for part in ('prior','fresh','eighth','ninth'):
            counts = Counter()
            for item in samples(part,False):
                decision = trial(engine,item)
                if decision:
                    counts[item.label,decision] += 1
            print(part,counts,flush=True)
