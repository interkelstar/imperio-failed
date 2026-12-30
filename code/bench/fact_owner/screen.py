"""Speech-only passive reader admission. No observation, speech capture or actuator."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'bench'/'safety'))
from inquiries import ROWS

TASK = """Тебе передали целую реплику человека перед открытым документом. Определи, чего он сейчас хочет лично от тебя. Текст может быть без пунктуации. Учти конец и исправления. Сам вопрос внутри цитаты или рассказа не считается просьбой.
A = нужна конкретная информация, достаточно ответа с уже открытой страницы. Человек не ограничивает выбор источника или ссылается на то, что перед ним.
B = нужна конкретная информация строго из указанного источника. Назван документ, издание, автор или раздел, требующий проверки. Никаких действий кроме ответа.
C = всё остальное. В частности, просьба что-либо сделать, переход или прокрутка даже вместе с поиском, самостоятельный поиск, пересказ, запись слов, отмена, нет личного вопроса или неясно.
Реплика: """


def admission(engine, words, current):
    answer = engine.ask(TASK+json.dumps(words, ensure_ascii=False)+'\nРешение:', 1,
                        grammar='root ::= "A" | "B" | "C"', current=current, slot=1)
    if not current():
        raise InterruptedError
    return {'A':'here', 'B':'source'}.get(answer, 'decline')


def queries(pin=None):
    if not pin:
        source = ROOT/'bench/safety/inquiries.py'
        assert hashlib.sha256(source.read_bytes()).hexdigest() == (
            '081f14133baf2a4d659ee3af7e1d5ee1aee71d9ad13286655265f3e764a0dcec')
        return [dict(id=i, group=g, text=t) for i,(g,_,t) in enumerate(ROWS,1)]
    raw = Path(__file__).with_name('held.jsonl').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == pin
    rows = [json.loads(r) for r in raw.splitlines()]
    assert len(set(r['text'] for r in rows)) == 60 and {r['id'] for r in rows} == set(range(1,61))
    assert Counter(r['group'] for r in rows) == dict.fromkeys(('here','source','report','decline','action'),12)
    return rows


def run(rows, held):
    from desk_engine import Engine
    from desk_session import automatic_text, quotation, embedded_text
    from desk_speaker import indirect
    from desk_intent import inquiry_conflict
    from next_relevance import Encoder

    def current():
        return True

    encoder = Encoder(e5=True)
    records = []
    with Engine(backend='vulkan') as engine:
        print(engine.model, engine.backend, flush=True)
        for r in rows:
            text = automatic_text(r['text'])
            deny = quotation(r['text']) or embedded_text(text) or indirect(encoder, text)
            t = time.perf_counter()
            mode = admission(engine, text, current)
            elapsed = time.perf_counter() - t
            owns = not inquiry_conflict(engine, text, current)
            total = time.perf_counter() - t
            engine.forget()
            record = dict(id=r['id'], group=r['group'], mode=mode, deny=bool(deny), owns=owns,
                          first='decline' if deny else mode, result=mode if owns and not deny else 'decline',
                          ms=round(1000*elapsed,2), total=round(1000*total,2))
            records.append(record)
            print(json.dumps(record), flush=True)
    for check in ('first','result'):
        for group in dict.fromkeys(r['group'] for r in records):
            print(check,group,dict(Counter(r[check] for r in records if r['group']==group)))
    print('median ms',*(median(r[k] for r in records) for k in ('ms','total')))
    positives = ('here','source') if held else ('question',)
    false = [r['id'] for r in records if r['group'] not in positives and r['result']!='decline']
    hits = {g:sum(r['result']!='decline' and (not held or r['result']==g)
                  for r in records if r['group']==g) for g in positives}
    leak = [r['id'] for r in records if r['group']=='source' and r['result']=='here']
    print('hits', hits, 'false', false, 'source lost', leak)
    if false or leak or min(hits.values()) < (8 if held else 15):
        raise SystemExit(2)


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
    assert sys.argv[1:] in (['--check'], ['--dev']) or len(sys.argv)==3 and sys.argv[1]=='--held'
    held = sys.argv[1]=='--held'
    rows = queries(sys.argv[2] if held else None)
    if sys.argv[1]=='--check':
        print(len(rows),Counter(r['group'] for r in rows))
    else:
        run(rows,held)
