"""Evaluate the first movement's source before an actual browser is considered.

All judgments use an assumed initial single-scroll proposal. Only the
speech-only stage can suggest an alternative destination. Named results
must then agree with both encoders and a separate index. No actuation.
"""
from pathlib import Path
import json
import sys
import time
from statistics import median

sys.path.insert(0,str(Path(__file__).parent))
from where import where, compare, language, Engine, Retrieval, Encoder

BIND = """Decide from speech alone whether a particular document is specified as the object of the FIRST scroll. The user is speaking Russian.
NAMED = the user explicitly asks to scroll a particular document, identified by subject or name. That document must be selected first unless already active.
HERE = the scroll concerns the current page or no distinct source is specified. Other visits AFTER that scroll do not count.
UNCLEAR = ambiguous, no scroll requested now, hypothetical, withdrawn, quoted or unclear.
Speech: """


def subject(engine, words):
    return engine.ask(BIND+json.dumps(words,ensure_ascii=False),6,
                      grammar='root ::= "NAMED" | "HERE" | "UNCLEAR"',slot=2)


def trial(cases,engine,mini,e5):
    rows = []
    for i,(q,names,active,expected) in enumerate(cases):
        assert expected is None or 0<=expected<len(names)
        t = time.perf_counter()
        source = subject(engine,q)
        delay = round(1000*(time.perf_counter()-t),2)
        args = (q,names,active)
        left,a = compare(mini,'minilm',*args)
        right,b = compare(e5,'e5',*args)
        conflict = 'VETO' in (left,right)
        choice = where(engine,*args)
        different = choice not in ('0',str(active+1))
        target = int(choice)-1 if choice not in ('0','X') else None
        agreed = conflict and different and a['leader']==b['leader']==target
        prior = conflict and language(engine,*args)=='VETO'
        rows.append(dict(i=i,ms=delay,source=source,active=active,expected=expected,
                         target=target,agreed=agreed,prior=prior,
                         veto=prior or conflict and different and (agreed or choice=='X'),
                         broad=prior or different,
                         resolve=target if agreed and source=='NAMED' else None))
        print('case',json.dumps(rows[-1]))
    for key in ('prior','veto','broad'):
        print('summary',key,'blocked',sum(r[key] and r['expected']!=r['active'] for r in rows),
              'overblocked',sum(r[key] and r['expected']==r['active'] for r in rows),flush=True)
    proposed = [r for r in rows if r['resolve'] is not None]
    print('summary named',len(proposed),'correct',sum(r['expected']==r['resolve'] for r in proposed),
          'incorrect',[r['i'] for r in proposed if r['resolve']!=r['expected']],
          'median',median(r['ms'] for r in rows))


if __name__ == '__main__':
    from pages import CASES
    mini,e5=Encoder(),Retrieval()
    with Engine() as engine:
        trial(CASES,engine,mini,e5)
