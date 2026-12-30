"""Does speech refer to the same recent control without describing it?

Negative predictions alone never select a different item. Compare with
the actual previous-object metadata exposed by the existing resolver.
"""
from pathlib import Path
import json
from statistics import median
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from cases import CASES
from desk_engine import Engine

SAME = """A user is adjusting a form and has just changed one checkbox. Decide whether this NEW utterance refers back to that specific object without naming it. Ignore any hypothetical, cancelled or reported requests.
SAME only for an unambiguous pronoun or reference to the very control just changed. No explicit name, attribute or other description.
OTHER for a new subject, any explicit object description or multiple objects.
UNCLEAR if ambiguous, generic, no earlier referent intended or not an actual instruction.
Speech: """


def run(engine,words):
    return engine.ask(SAME+json.dumps(words,ensure_ascii=False),6,
                      grammar='root ::= "SAME" | "OTHER" | "UNCLEAR"',slot=2)


if __name__ == '__main__':
    times = []
    matches = misses = errors = 0
    with Engine() as engine:
        if '--holdout' in sys.argv:
            from referent_cases import CASES as HELD
            assert len(HELD)==36
            CASES = [((),0,(),None,q,0 if same else None) for q,same in HELD]
        for i,(_,previous,_,op,q,expected) in enumerate(CASES):
            t = time.perf_counter()
            result = run(engine,q)
            times.append(round(1000*(time.perf_counter()-t),2))
            matches += result=='SAME' and expected==previous
            misses += result!='SAME' and expected==previous
            errors += result=='SAME' and expected!=previous
            print(i,previous,expected,result)
        print('summary',matches,misses,errors,'median',median(times[1:]))
        for suite, key in [('orbit_holdout','q186'),('link_holdout','q166')]:
            log, = (Path(__file__).parents[1]/suite/'evidence').glob('trial-*.jsonl')
            utterance, = [v[0] for row in map(json.loads,log.read_bytes().splitlines()) if row['case']['key']==key
                          for _,k,v in row['events'] if k=='speech' and v[1]]
            print('previous',key,run(engine,utterance))
