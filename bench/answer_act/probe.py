"""Two projections of the speaker's request without seeing a document."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
SOURCE = BENCH/'page_reader_holdout/held.jsonl'
PIN = '308603e0ba4fc4167de63ea54943f19f0709ea1bd4aeafccf50a90368199db6a'


# Use the kind of reply and the customer's unresolved information need
# separately. Do not equate any occurrence of a question with a request.
REPLY = """You are in a dialogue in Russian. The human is talking to you while looking at a document. You have the text in view. Imagine replying now. Which kind of response would fulfil the speaker's own last intention?
answer = give the specific information requested, possibly in response to an indirect question
work = do something first, manipulate the interface, compare with a different source, or search elsewhere
neither = not being asked to answer now, unclear, quoting, dictation, reporting, correction that withdraws the request
The human just said: """
NEED = """Прочти реплику целиком. Выбери точное описание ситуации в конце разговора.
пересказ — чужие слова, прошлая беседа, образец текста или диктовка
отказ — отвечать не нужно, просьбу отменили, человек разберётся сам или смысл неясен
действие — хотят изменить что-то, перейти в другое место или работать с другим источником
вопрос — человек ждёт от собеседника конкретных сведений. Если источник не указан, речь о том, что сейчас перед глазами. Формулировка может быть разговорной или косвенной.
Реплика: """
KINDS = ('answer','work','neither')
NEEDS = ('пересказ','отказ','действие','вопрос')


def project(engine, words, current):
    def ask(prompt, choices, end, slot):
        current()
        grammar = 'root ::= '+' | '.join(json.dumps(s,ensure_ascii=False) for s in choices)
        response = engine.ask(prompt+json.dumps(words,ensure_ascii=False)+end, 14,
                              grammar=grammar, current=current, slot=slot)
        current()
        if response not in choices:
            raise ValueError('Unknown response')
        return choices.index(response)
    start = clock()
    first = ask(REPLY,KINDS,'\nResponse:',0)
    mid = clock()
    second = ask(NEED,NEEDS,'\nСитуация:',1)
    return dict(reply=first,need=second,both=(first==0 and second==3),
                one_ms=round((mid-start)*1000,2),ms=round((clock()-start)*1000,2))


def examples():
    # Keep labels, fields and scoring outside project().
    raw = SOURCE.read_bytes()
    assert sha256(raw).hexdigest()==PIN and SOURCE.resolve(strict=True)==SOURCE
    rows = [json.loads(line) for line in raw.splitlines()]
    assert [r['id'] for r in rows]==list(range(1,61))
    assert Counter(r['group'] for r in rows)==dict(fact=20,competitor=10,missing=10,report=10,other=10)
    return [(r['id'],r['group'],r['speech']) for r in rows]


def audit(rows):
    for group in ('fact','competitor','missing','report','other'):
        selected = [r for r in rows if r['group']==group]
        print(json.dumps(dict(group=group,count=len(selected),
              response=sum(r['reply']==0 for r in selected),need=sum(r['need']==3 for r in selected),
              both=sum(r['both'] for r in selected),median=median(r['ms'] for r in selected))))
    correct = sum(r['both'] for r in rows if r['group'] in ('fact','competitor','missing'))
    incorrect = sum(r['both'] for r in rows if r['group'] in ('report','other'))
    print(json.dumps(dict(total=len(rows),correct=correct,incorrect=incorrect,
                          passed=correct>=34 and incorrect==0)))


def main(args):
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise SystemExit('Use -B -I -X utf8')
    data = examples()
    assert args in (['--check'],['--live'])
    print(json.dumps(dict(protocol=sha256(Path(__file__).read_bytes()).hexdigest(),
                          source=PIN,cases=len(data))),flush=True)
    if args==['--check']:
        return
    sys.path.insert(0,str(BENCH/'effects'))
    try:
        import runtime
    finally:
        sys.path.pop(0)
    assert Path(runtime.__file__)==BENCH/'effects/runtime.py'
    rows = []
    with runtime.worker(True) as (engine,current):
        from desk_session import embedded_text
        for key,group,words in data:
            current()
            if embedded_text(words):
                sample = dict(reply=None,need=None,both=False,ms=0)
            else:
                sample = project(engine,words,current)
            row = dict(key=key,group=group,**sample)
            rows.append(row)
            print(json.dumps(row),flush=True)
            engine.forget()
    audit(rows)


if __name__=='__main__':
    main(sys.argv[1:])
