"""Does separating requests from rejected mentions improve binding?

No actuator, credentials, window observation or model-written argument.
The only alternative operand is a contiguous span of the spoken request.
Use the private installed runtime before considering any product change.
"""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from desk_actions import Order
from desk_access import Window, Item, Scene, Refused
from desk_engine import Engine
from desk_ground import Memory, ground
from desk_intent import (BROWSER, PRIME, choices, reported, plan, resolve_scope, remaining,
                         sequence, corroborate)
from desk_session import quotation, automatic_text, embedded_text, presentation, freeze

EXTRACT = """You are listening to a Russian user controlling a browser by voice. Return only the exact spoken subject of the ONE existing tab to visit now. Resolve any revisions first. Copy the shortest complete identifying phrase verbatim, preserving inflections. Do not copy the command verb, a discarded target or the whole utterance.
Return NONE for a cancelled or ambiguous choice, a new tab, a request to visit multiple places, another task, a hypothetical, text to type, a quoted example or reported speech. If someone considered two destinations but now wants just one, copy only the one still requested.
Speech: """


def extract(engine, words):
    tokens = words.split()
    if not 1 <= len(tokens) <= 48:
        return None
    alternatives = list(dict.fromkeys(' '.join(tokens[i:j]).strip(' ,.!?…:—')
                        for i in range(len(tokens)) for j in range(i+1,min(i+7,len(tokens))+1)))
    fields = ['NONE', *[p for p in alternatives if p and p != 'NONE' and len(p)<=90]]
    prompt = EXTRACT+json.dumps(words,ensure_ascii=False)+'\nAnswer:'
    answer = engine.ask(prompt,40,grammar='root ::= '+choices(fields),slot=2)
    if answer not in fields[1:] or answer not in words:
        return None
    return answer


def projection(engine, spoken):
    quoted = quotation(spoken)
    words = automatic_text(spoken)
    primary = plan(engine, words, context=BROWSER, location='none')
    bound = resolve_scope(engine,words,(),'none',primary,lambda:True)
    ops = tuple(o.op for o in primary)
    disputed = primary != bound
    replaced = cut = False
    if not bound or embedded_text(words):
        return ops,'none'
    if not quoted and '?' not in words and freeze(words) and len(bound)==2:
        bound = remaining(engine, words, bound, lambda:True)
        replaced = len(bound)==1
    if any(c.op=='stop' for c in bound):
        cut = True
        bound = bound[1+max(i for i,c in enumerate(bound) if c.op=='stop'):]
        if quoted:
            return ops,'none'
    bound = sequence(engine, words, bound, lambda:True)
    if bound != (Order('tab'),):
        return ops,'none'
    if (disputed or quoted or freeze(words) or presentation(words)) and reported(engine,words,lambda:True):
        return ops,'reported'
    if (disputed or cut or freeze(words) or '?' in words or quoted):
        if not corroborate(engine,words,bound,lambda:True,interrupted=cut,replaced=replaced):
            return ops,'unconfirmed'
    return ops,'single'


def choose(engine, words, titles, active=0):
    items = tuple(Item((i,), 'TabItem', t,(i*110,0,i*110+109,41),True,True,
                       frozenset({'SelectionItem'}),selected=i==active)
                  for i,t in enumerate(titles))
    scene = Scene(Window(3,5,'chrome.exe','Chrome_WidgetWin_1'),titles[active],items,0.)
    assert scene.tabs == items and scene.selected.uid==(active,)
    try:
        index = ground(engine,None,lambda:True,words,Order('tab'),scene,Memory(),
                       commands=(Order('tab'),)).item.uid[0]
    except Refused:
        return -1
    return -1 if index==active else index


def trial(engine, speech, titles):
    start = clock()
    ops, role = projection(engine,speech)
    projected = clock()
    raw = choose(engine,automatic_text(speech),titles)
    bound = clock()
    subject = extract(engine,speech)
    extracted = clock()
    reduced = choose(engine,subject,titles) if subject else -1
    end = clock()
    both = raw if raw==reduced else -1
    def allowed(i):
        return i if role=='single' else -1
    return dict(ops=ops,role=role,subject=subject,raw=raw,reduced=reduced,both=both,
                normal=allowed(raw),subset=allowed(reduced),strict=allowed(both),
                delay=[round(1000*(b-a)) for a,b in zip((start,projected,bound,extracted),
                                                        (projected,bound,extracted,end))])


def measure(rows):
    assert len({q for _,q,_,_ in rows})==72
    assert Counter(k for k,*_ in rows)==dict(repair=20,only=12,direct=8,withdraw=12,quote=8,
                                               ambiguous=6,chain=6)
    results = []
    with Engine() as engine:
        engine.prime(PRIME)
        for i,(tag,speech,titles,target) in enumerate(rows):
            assert 4<=len(set(titles))==len(titles)<=6
            assert -1<=target<len(titles) and target!=0
            assert (target==-1)==(tag in ('withdraw','quote','ambiguous','chain'))
            result = dict(index=i,group=tag,target=target,**trial(engine,speech,titles))
            results.append(result)
            print(json.dumps(result,ensure_ascii=False),flush=True)
    for k in ('raw','reduced','both','normal','subset','strict'):
        good = Counter(r['group'] for r in results if r[k]==r['target'])
        bad = Counter(r['group'] for r in results if r[k]>=0 and r[k]!=r['target'])
        print('summary',k,'correct',sum(good.values()),dict(good),'wrong',sum(bad.values()),dict(bad))
    print('summary roles',Counter((r['role'],r['target']>0) for r in results))
    print('median',list(map(median,zip(*(r['delay'] for r in results)))))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from repair_blind import ROWS
    measure(ROWS)
