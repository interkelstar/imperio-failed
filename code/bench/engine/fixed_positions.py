"""Replay disclosed single-visit proposals with physical tab numbering, no OS access."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).parent))
from first_report import collect
from foreground import (BenchEngine, watch, PRIME, Refused, Memory, Order, live,
                        automatic_text, freeze, ground, load, Encoder)
from desk_session import Session, Speech
from next_relevance import Retrieval


def compare(engine, retrieval, name, rows):
    results = []
    for i, (phrase, labels, expected) in enumerate(rows):
        words = automatic_text(phrase)
        tabs = [SimpleNamespace(name=s, uid=j+1, selected=j==0, complete_name=True)
                for j,s in enumerate(labels)]
        win = SimpleNamespace(browser=True)
        scene = SimpleNamespace(window=win, tabs=tabs, selected=tabs[0], private=False,
                                title=labels[0], items=tabs, incomplete=False)
        session = Session(win,None,lambda:(engine,retrieval))
        cmd = Order('tab')
        proposed = accepted = elapsed = None
        try:
            target = ground(engine,retrieval,live,words,cmd,scene,Memory(),commands=(cmd,)).item
            proposed = target.uid - 1
            start = clock()
            try:
                session._confirm_visit(Speech(words=words),scene,target,live)
                accepted = proposed
            finally:
                elapsed = round(1000*(clock()-start),1)
        except Refused:
            pass
        results.append((freeze(words),expected,proposed,accepted,elapsed))
        print(name,i,results[-1],flush=True)
    for group, data in [('all',results), ('caution',[r for r in results if r[0]])]:
        if not data:
            continue
        def count(k):
            return dict(visits=sum(r[k] is not None and r[k]==r[1] for r in data),
                        wrong=sum(r[k] is not None and r[k]!=r[1] for r in data),
                        negative=sum(r[k] is None and r[1] is None for r in data))
        times = [r[4] for r in data if r[4] is not None]
        print('summary',name,group,len(data),count(2),count(3),median(times) if times else None)


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    examples = load(Path(__file__).with_name('referent_cases.py'),
                    '8432581677136adbc502c095f3250de179a1d019ae7cbee67edd7a1c9ebc8ade',32)
    _, variations = collect()
    retrieval = Retrieval()
    retrieval.comparison = Encoder()
    info = {}
    with BenchEngine('vulkan','e4') as engine, watch(engine,info):
        engine.prime(PRIME)
        compare(engine,retrieval,'prior',examples)
        compare(engine,retrieval,'incident',variations)
        engine.forget()
    print(info)
    assert info['samples'] and not info['unexpected']
