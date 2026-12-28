"""Speech-only residual motion projections. No observation or operation."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

from desk_engine import Engine
from desk_intent import (BROWSER, PRIME, TRAVEL, corroborate, narrow_motion, plan,
                         reported, VIEW, VIEW_STATES, choices)
from desk_session import quotation, automatic_text, embedded_text, presentation, freeze


COUNT = """A Russian speaker is controlling a document. How many different scroll steps are still wanted? Count only explicit requested actions, ignore abandoned directions and earlier estimates of a final position. A restatement or change of distance is not a request for two separate scrolls. A command in a story, quotation, message, cancellation or hypothetical statement is not a request.
one = a single movement after taking corrections into account
several = the intermediate movements are explicitly requested too
none = no clear request, unsafe, cancelled, unclear, reported or hypothetical
Speech: """


def residual(engine,words,current):
    cardinality = engine.ask(COUNT+json.dumps(words,ensure_ascii=False),8,
                             grammar='root ::= "one" | "several" | "none"',
                             slot=1,current=current)
    if not current():
        raise InterruptedError
    return cardinality


def check(engine, spoken):
    quoted = quotation(spoken)
    words = automatic_text(spoken)
    current = lambda: True
    orders = plan(engine, words, context=BROWSER, location='none')
    raw = tuple(o.op for o in orders)
    cut = 'stop' in raw
    if cut:
        orders=orders[1+max(i for i,op in enumerate(raw) if op=='stop'):]
    if (not orders or cut and quoted or embedded_text(words) or
            any(o.op not in TRAVEL for o in orders)):
        return dict(raw=raw,baseline=(),final=(),count=(),joint=(),active=(),cost=())
    intent = tuple(o.op for o in orders)
    suspect = cut or freeze(words)
    challenge = suspect or quoted or '?' in words
    if ((quoted or freeze(words) or presentation(words)) and reported(engine,words,current)):
        return dict(raw=raw,baseline=(),final=(),count=(),joint=(),active=(),cost=())
    if len(orders)==1 and suspect:
        narrowed=narrow_motion(engine,words,intent[0],current)
        orders=(narrowed,) if narrowed else ()
    accepted = bool(orders) and (not challenge or
                corroborate(engine,words,orders,current,interrupted=cut))
    base = tuple(o.op for o in orders) if accepted else ()
    if len(base)<2:
        return dict(raw=raw,baseline=base,final=base,count=base,joint=base,active=base,cost=())
    start=clock()
    cardinality=residual(engine,words,current)
    second=clock()
    selected=narrow_motion(engine,words,base[-1],current)
    exact=selected==orders[-1]
    third=clock()
    final=base[-1:] if exact and corroborate(engine,words,orders[-1:],current,interrupted=cut) else ()
    end=clock()
    count=base if cardinality=='several' else final if cardinality=='one' else ()
    joint=base if cardinality=='several' and not selected else final if cardinality=='one' else ()
    return dict(raw=raw,baseline=base,final=final,count=count,joint=joint,active=joint if suspect else base,
                suspect=suspect,cardinality=cardinality,view=selected.op if selected else None,
                cost=[round((b-a)*1000) for a,b in [(start,second),(second,third),(third,end)]])


def evaluate(rows):
    results=[]
    with Engine() as engine:
        engine.prime(PRIME)
        for i,(tag,words,gold) in enumerate(rows):
            assert all(op in TRAVEL for op in gold)
            result=dict(i=i,group=tag,gold=tuple(gold),**check(engine,words))
            results.append(result)
            print(json.dumps(result),flush=True)
    for k in ('baseline','final','count','joint','active'):
        correct=Counter(r['group'] for r in results if r[k]==r['gold'])
        wrong=[r['i'] for r in results if r[k] and r[k]!=r['gold']]
        print('summary',k,sum(correct.values()),dict(correct),'wrong nonempty',wrong)
    costs=[r['cost'] for r in results if r['cost']]
    print('affected',len(costs),'median',list(map(median,zip(*costs))))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    sys.path.insert(0,str(Path(__file__).parent))
    from moves import ROWS
    assert Counter(row[0] for row in ROWS)==dict.fromkeys(['repair','sequence','cancel','clarify'],12)
    evaluate(ROWS)
