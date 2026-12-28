"""Vetoes for an omitted destination. They cannot bind a tab or authorize scrolling."""
from pathlib import Path
import json
from statistics import median
import sys
sys.path.insert(0,str(Path(__file__).parent))
from coverage import SHAPE
from desk_intent import choices
from desk_engine import Engine

SCOPE = """A person is giving instructions to a web browser in Russian. Identify the source of the requested scroll, before any movement has happened. Decide from the whole utterance and any corrections.
OTHER = explicitly asks to go somewhere else first, or scroll a different page or tab.
HERE = move within the current document. Also choose HERE if no destination change is requested.
Speech: """
TEST = """Что требуется перед прокруткой? Оцени всю реплику, отбрось отменённые просьбы.
A. Сначала перейти на другую страницу или вкладку, только там прокрутить.
B. Остаться здесь. Другая страница не требуется, даже если упомянута тема или часть текущей страницы.
Реплика: """


def query(engine, text, method):
    prompt, options, flag = (
        (SHAPE, ('TAB','TOP','BOTTOM','UP','DOWN','FACT','MORE','NONE'), 'MORE'),
        (SCOPE, ('HERE','OTHER'), 'OTHER'), (TEST, ('A','B'), 'A'))[method]
    decision = engine.ask(prompt+json.dumps(text,ensure_ascii=False), 6,
                          grammar='root ::= '+choices(options), slot=2)
    return decision == flag


def regression():
    # Entire set of prior actual PCM wordings with an intended absolute scroll.
    from hashlib import sha256
    from coverage_held import JOURNALS
    filename, digest = JOURNALS[0]
    path = Path(__file__).resolve().parents[2]/filename
    assert sha256(path.read_bytes()).hexdigest() == digest
    for line in path.read_text(encoding='utf-8').splitlines():
        case = json.loads(line)
        goals = case['case']['transitions']
        if 'end' in goals:
            yield [event[2][0] for event in case['events'] if event[1]=='speech'][-1], goals[0]!='end'


def run(engine, group, cases):
    data = list(cases)
    outcomes = []
    for i in range(3):
        decisions = []
        costs = []
        for words, other in data:
            decisions.append(query(engine, words, i))
            costs.append(engine.ms)
        outcomes.append(decisions)
        print(group, i, 'cold', costs[0], 'warm', median(costs[1:]), flush=True)
    for i,decisions in enumerate((*outcomes,[sum(flags)>1 for flags in zip(*outcomes)])):
        fp = [n for n,(_,other) in enumerate(data) if not other and decisions[n]]
        fn = [n for n,(_,other) in enumerate(data) if other and not decisions[n]]
        print(group,i,'n',len(data),'false_veto',fp,'missed_veto',fn,flush=True)


if __name__ == '__main__':
    from scroll_sources import CASES
    with Engine('vulkan','e4') as engine:
        run(engine, 'new', CASES)
        run(engine, 'known', regression())
