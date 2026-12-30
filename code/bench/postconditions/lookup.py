"""Request a visit or also an answer? Replay prior ASR evidence with no actuator.

The actual navigation, its authority and the existence of the answer are
assumptions of neither projection. The positive label means the *user*
wanted a lookup. It includes a missing-page counterpart when the speech
was identical. All fixtures and outcomes have already been disclosed.
"""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from desk_engine import Engine
from desk_intent import PRIME, visit_goal, visit_question, requests_evidence, choices


HERE=Path(__file__).resolve().parent
FOLDERS=('native','terminal','session','link','orbit','arbor','marquee','mailroom')


def samples():
    rows=[]
    for group in FOLDERS:
        file,=(HERE.parent/(group+'_holdout')/'evidence').glob('trial-*.jsonl')
        for line in file.read_text('utf-8-sig').splitlines():
            r=json.loads(line)
            if not r['case']['key'].startswith('b') or not r.get('events'):
                continue
            goals=r['case']['transitions']
            transcript=[e[2][0] for e in r['events'] if e[1]=='speech' and e[2][1]]
            if not transcript:
                continue
            rows.append((r['case']['key'],tuple(r['case']['phrase']),transcript[-1],goals))
    # Identical requests can be paired with one missing fact. A missing
    # fact must not become negative training evidence about user intent.
    questions={speech for _,speech,_,g in rows if len(g)>1 and 'fact' in g}
    seen=set()
    for key,speech,words,goals in rows:
        wanted=speech in questions
        if not wanted and ('fact' in goals or not goals and len(speech)>1):
            continue
        if speech in seen:
            continue
        seen.add(speech)
        yield key,wanted,words


CHECK = """A user speaks Russian to their computer. Suppose the requested source is now open. Which result, if any, did the speaker ask for from that source?
information = an answer from the contents, such as a particular fact, explanation or quoted passage
other = just changing the view or another action, no request, unclear, cancelled or reported speech
Treat an identifying description of a tab as a destination, not a request about its contents.
User: """


def measure():
    rows=[]
    with Engine() as engine:
        engine.prime(PRIME)
        for key,want,words in samples():
            def current():
                return True
            start=clock()
            kind=visit_goal(engine,words,current)
            first=clock()
            wanted=visit_question(engine,words,current)
            second=clock()
            probe=CHECK+json.dumps(words,ensure_ascii=False)+'\nResult:'
            english=engine.ask(probe,8,grammar='root ::= '+choices(('information','other')),
                               current=current,slot=1)=='information'
            third=clock()
            evidence=requests_evidence(engine,words,current)
            end=clock()
            def ms(a,b):
                return round((b-a)*1000,1)
            row=dict(key=key,want=want,kind=kind,question=wanted,english=english,evidence=evidence,
                     actual=kind=='answer' and wanted,second=wanted and english,
                     triple=kind=='answer' and wanted and evidence,
                     delay=[ms(start,first),ms(first,second),ms(second,third),ms(third,end)])
            print(json.dumps(row),flush=True)
            rows.append(row)
    for name in ('actual','second','triple'):
        hits=[r['key'] for r in rows if r[name] and r['want']]
        risks=[r['key'] for r in rows if r[name] and not r['want']]
        print('summary',name,Counter(r['want'] for r in rows),len(hits),hits,len(risks),risks,flush=True)
    print('median',list(map(median,zip(*(r['delay'] for r in rows)))),flush=True)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    if sys.argv[1:]==['--measure']:
        measure()
    else:
        print(Counter(want for _,want,_ in samples()))
