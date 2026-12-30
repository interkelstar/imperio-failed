"""Optimistic service cost for exact-plan and screen binding in separate contexts.

The read-only candidate query uses the exact transcript and one fixed
SelectTab operation with no history, as if a speculative request guessed
that tool. All other operations would have to reject this cache. Synthetic
data only. No UI, action, settings, microphone or other model server.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from pathlib import Path
from statistics import median
import json
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
import slots
from desk_actions import Order
from desk_engine import Engine
from desk_ground import Memory, ground
from desk_intent import plan, BROWSER, PRIME
from desk_access import Refused
from desk_match import prefix


def ms(t):
    return round(1000*(time.monotonic()-t))


def sample(case, engine, catalog, pool, concurrent):
    memory = Memory()
    engine.prime(PRIME)
    catalog._screen = False
    if not engine.prepare(prefix(case.scene, memory)):
        raise ValueError('Missing warm catalog')
    start = time.monotonic()
    head = []
    def on_tool(ops):
        if not head:
            head.append(ms(start))

    def speech():
        proposal = plan(engine,case.words,progress=on_tool,context=BROWSER,location='none')
        return [op.op for op in proposal], ms(start)

    def bind():
        try:
            choice = ground(catalog,None,lambda:True,case.words,Order('tab'),case.scene,memory)
            return choice.item.uid,ms(start)
        except Refused:
            return None,ms(start)

    if concurrent:
        a, b = pool.submit(speech), pool.submit(bind)
        orders, decision = a.result()
        uid, selection = b.result()
    else:
        orders, decision = speech()
        uid, selection = bind()
    assert catalog._screen
    return dict(case=case.key,parallel=concurrent,proposal=orders,choice=uid,ok=uid==case.expected,
                hit=orders==['tab'],first=head[0],decision=decision,selection=selection,total=ms(start))


def main():
    cases = list(slots.fixtures())
    with Engine('vulkan','e4') as e:
        # Share only the local server, authentication and cancellation.
        # Each transport has private reader state and an independent lease.
        import threading
        catalog = copy(e)
        catalog._lease = threading.Lock()
        results = []
        with ThreadPoolExecutor(2) as pool:
            for n, case in enumerate(cases):
                for parallel in ((True,False) if n%2 else (False,True)):
                    row = sample(case,e,catalog,pool,parallel)
                    results.append(row)
                    print(json.dumps(row),flush=True)
        e.forget()
    for flag in (False,True):
        group = [r for r in results if r['parallel'] == flag]
        print('summary',flag, {k:median(r[k] for r in group)
                               for k in ('first','decision','selection','total')},
              'choice correct',sum(r['ok'] for r in group),
              'eligible',sum(r['hit'] for r in group),flush=True)
    print('summary changed', [a['case'] for a,b in zip(results[::2],results[1::2])
                              if a['proposal']!=b['proposal'] or a['choice']!=b['choice']])


if __name__ == '__main__':
    main()
