"""Independent prompt decomposition for passive attribution. No screen data or actions."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from screen import queries

SOURCE = """Из ответа на вопрос человеку нужна конкретная информация. Можно ли взять её с любой открытой перед ним страницы или требуется определённый источник? Решай только по речи. Не придумывай названий. Тема самого вопроса не обязательно указывает на источник.
A = годится ответ с того, что уже перед глазами. Конкретный источник не назван или есть лишь ссылка на текущий экран.
B = важен конкретный названный документ, раздел, публикация или автор, надо убедиться в совпадении.
C = просят выполнить действие, перейти, а не просто ответить, или неясно.
Речь: """


def scope(engine, words, current):
    if not current():
        raise InterruptedError
    result = engine.ask(SOURCE+json.dumps(words,ensure_ascii=False)+'\nОтвет:', 1,
                        grammar='root ::= "A" | "B" | "C"', current=current, slot=1)
    if not current():
        raise InterruptedError
    return {'A':'here', 'B':'source'}.get(result, 'decline')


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
            t = time.perf_counter()
            veto = quotation(r['text']) or embedded_text(text) or indirect(encoder,text)
            owns = not veto and not inquiry_conflict(engine,text,current)
            result = scope(engine,text,current) if owns else 'decline'
            elapsed = time.perf_counter()-t
            engine.forget()
            record = dict(id=r['id'], group=r['group'], owns=bool(owns), result=result,
                          ms=round(1000*elapsed,2))
            records.append(record)
            print(json.dumps(record),flush=True)
    for group in dict.fromkeys(r['group'] for r in records):
        print(group,dict(Counter(r['result'] for r in records if r['group']==group)))
    print('median ms',median(r['ms'] for r in records))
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
