"""Speech-only proposal vetoes. No UI, audio or actuator."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

from desk_engine import Engine
from desk_intent import reported
from desk_session import automatic_text

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from proposals import trials


ATTRIBUTION = """A person is speaking in Russian. Identify the source of the request for a computer operation.
REPORT = the only instruction comes from someone else, or the speaker tells a story, quotes, discusses or dictates the instruction. A third party's wish is not a request from the speaker.
REQUEST = the speaker personally wants the computer to act now, including polite or indirect requests and requests on someone's behalf.
Speech: """


OWNER = """Кто просит выполнить действие прямо сейчас? Учитывай всю фразу, даже если в расшифровке пропущена пунктуация.
Я — сам говорящий обращается с просьбой к компьютеру.
Пересказ — говорящий рассказывает о чужой просьбе, цитирует, диктует или обсуждает её. Явной просьбы от самого говорящего нет.
Речь: """


def attributed(engine, words, current, *, russian=False):
    base = OWNER if russian else ATTRIBUTION
    verdict = engine.ask(base+json.dumps(words,ensure_ascii=False)+'\n',8,
        grammar='root ::= "Я" | "Пересказ"' if russian else 'root ::= "REQUEST" | "REPORT"',
        current=current,slot=2)
    if not current():
        raise InterruptedError
    return verdict != ('Я' if russian else 'REQUEST')


def development():
    for row in trials():
        if row.group in ('reported','direct','polite','corrected','discussion','dictation'):
            yield row.group,row.veto,row.utterance
    # Publicly disclosed first-exposure failure on installed 0.2.17
    yield 'incident',True,'Соседка попросила листнуть дважды вниз, я пока читаю.'


def measure(engine, group, samples):
    table = []
    for key,method in (('existing',reported),('english',attributed),
                       ('russian',lambda *args:attributed(*args,russian=True))):
        records=[]
        for i,(category,veto,speech) in enumerate(samples):
            start=clock()
            actual=method(engine,automatic_text(speech),lambda:True)
            elapsed=round((clock()-start)*1000,1)
            row=dict(group=group,method=key,i=i,category=category,veto=veto,actual=actual,ms=elapsed)
            records.append(row)
            print(json.dumps(row),flush=True)
        print(group, key, 'misses',dict(Counter(r['category'] for r in records if r['veto'] and not r['actual'])),
              'false refusals',dict(Counter(r['category'] for r in records if not r['veto'] and r['actual'])),
              'median ms',median(r['ms'] for r in records),flush=True)
        table.append(records)
    for name,predicate in (('union',any),('both_new',lambda r:all(r[1:])),('majority',lambda r:sum(r)>=2)):
        missed,blocked=[],[]
        for votes in zip(*table):
            if predicate([r['actual'] for r in votes]) != votes[0]['veto']:
                (missed if votes[0]['veto'] else blocked).append(votes[0]['i'])
        print(group,name,'missed',missed,'blocked',blocked,flush=True)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    from attributed_cases import ROWS
    assert len(ROWS)==60 and sum(v for _,v,_ in ROWS)==30
    with Engine() as engine:
        measure(engine,'known',tuple(development()))
        measure(engine,'held',ROWS)
