"""Independent test of intent to read content, separate from finding it."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from desk_intent import research_scope

sys.path.insert(0,str(Path(__file__).parent))
from lookup import (CHECK, Engine, PRIME, visit_goal, visit_question, requests_evidence,
                    choices, samples)


def score(records):
    print('summary groups',Counter(r['group'] for r in records))
    for label,check in [
        ('existing',lambda r:r['kind']=='answer' and r['question']),
        ('english',lambda r:r['english']),
        ('combined',lambda r:r['english'] and r['evidence']),
        ('goal and english',lambda r:r['kind']=='answer' and r['english']),
        ('goal and english and evidence',lambda r:r['kind']=='answer' and r['english'] and r['evidence']),
        ('scoped',lambda r:r['english'] and r['evidence'] and r['source'])]:
        if any('source' not in r for r in records) and label=='scoped':
            continue
        proposals=[r for r in records if check(r)]
        print('summary',label,Counter(r['group'] for r in proposals),
              'risk',[r['key'] for r in proposals if r['group'] not in ('fact','here')])
    print('median',list(map(median,zip(*(r['delay'] for r in records)))))


def revisit():
    # Earlier metric labeled questions about the current page with no
    # actual evidence as negatives. Reclassify by the spoken objective
    # of each pair. The old logs are preserved entirely.
    path=Path(__file__).resolve().parents[2]/'.local/d1-audio/lookup.txt'
    data=path.read_bytes()
    text=data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'utf-8-sig')
    results=[json.loads(line) for line in text.splitlines() if line.startswith('{')]
    visits=set('b95 b98 b119 b123 b139 b159 b164 b179 b199 b205 b221 b223 b242 b246 b253'.split())
    here=set('b100 b121 b140 b160 b180 b200 b224'.split())
    for r,(key,want,_) in zip(results,samples(),strict=True):
        assert r['key']==key and (key in visits)==want==r['want']
        r['group']='fact' if want else 'here' if key in here else 'other'
    assert Counter(r['group'] for r in results)==dict(fact=15,here=7,other=87)
    score(results)


def replay():
    from visiting import ROWS
    from desk_session import freeze, presentation, quotation, automatic_text
    log=Path(__file__).resolve().parents[2]/'.local/d1-audio/criteria.txt'
    raw=log.read_bytes()
    text=raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
    records=[json.loads(line) for line in text.splitlines() if line.startswith('{')]
    eligible=[]
    for i,(r,(kind,words)) in enumerate(zip(records,ROWS,strict=True)):
        assert r['key']==i and r['group']==kind
        if not (freeze(words) or quotation(words) or presentation(automatic_text(words))):
            eligible.append(r)
    score(records)
    score(eligible)


def measure():
    from visiting import ROWS
    assert len({q for kind,q in ROWS})==72
    assert Counter(k for k,_ in ROWS)==dict(fact=24,topic=12,motion=12,withdraw=12,indirect=12)
    results=[]
    def valid():
        return True
    with Engine() as engine:
        engine.prime(PRIME)
        for i,(tag,speech) in enumerate(ROWS):
            start=clock()
            kind=visit_goal(engine,speech,valid)
            a=clock()
            question=visit_question(engine,speech,valid)
            b=clock()
            english=engine.ask(CHECK+json.dumps(speech,ensure_ascii=False)+'\nResult:',8,
                               grammar='root ::= '+choices(('information','other')),
                               current=valid,slot=1)=='information'
            c=clock()
            evidence=requests_evidence(engine,speech,valid)
            d=clock()
            source=research_scope(engine,speech,valid)
            end=clock()
            result=dict(key=i,group=tag,kind=kind,question=question,english=english,
                        evidence=evidence,source=source,
                        delay=[round(1000*(y-x)) for x,y in zip((start,a,b,c,d),(a,b,c,d,end))])
            results.append(result)
            print(json.dumps(result),flush=True)
    score(results)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    if sys.argv[1:]==['--measure']:
        measure()
    elif sys.argv[1:]==['--replay']:
        replay()
    else:
        revisit()
