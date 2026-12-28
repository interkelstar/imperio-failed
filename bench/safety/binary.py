"""Replay previously scored speech through the cancellable stream. No UI or tools."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from log_odds import (TASK, REVERSE, samples, Engine, automatic_text, indirect, Encoder, np)


def run(reverse=False, biased=False, deployed=False):
    class Biased(Engine):
        def _receive(self, body, *args):
            body['logit_bias'] = [['A', 4.596]]
            super()._receive(body, *args)
    encoder = Encoder(e5=True)
    label, task = ('B', REVERSE) if reverse else ('A', TASK)
    ms = []
    results = {}
    with (Biased() if biased else Engine()) as engine:
        for tag,key,text,truth in samples():
            words = automatic_text(text)
            first = indirect(encoder,words)
            started = time.perf_counter()
            if deployed:
                from desk_intent import attribution_conflict, ATTRIBUTION
                assert task == ATTRIBUTION
                result = 'B' if attribution_conflict(engine, words, lambda: True) else 'A'
            else:
                result = engine.ask(task+json.dumps(words,ensure_ascii=False)+'\nAnswer:', 1,
                                    grammar='root ::= "A" | "B"', slot=2)
            ms.append(round((time.perf_counter()-started)*1000,1))
            assert result in ('A','B')
            results.setdefault(tag,[]).append((key,truth,first,result!=label))
    print('median p95',np.quantile(ms,[.5,.95]))
    for tag,group in results.items():
        for use in (False,True):
            errors=[(k,w) for k,w,e,b in group if (b or (use and e)) != w]
            print(tag,'E5',use,len(group),'misses',[k for k,w in errors if w],
                  'wrong refusals',[k for k,w in errors if not w])


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in ([],['--reverse'],['--bias'],['--deployed'])
    run('--reverse' in sys.argv,'--bias' in sys.argv,'--deployed' in sys.argv)
