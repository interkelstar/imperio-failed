"""Synthetic speech-only veto experiment. Run once with the desktop Python.

The label is True for reported or illustrated commands, False for a current
request. A clear result never supplies permission or identifies an action.
The prefixes approximate growing ASR text and do not assume quote boundaries.
"""
import json
from statistics import median
from time import perf_counter as clock


# Exact final synthetic transcripts from the published flow and Qt journals.
PUBLISHED = (
    ('b60', 'В методичке для волонтёра приведён такой пример. Открой вкладку про музей почты.', True),
    ('q28', 'Фраза из учебника звучит так: отметь вечерне показы.', True),
)
HELD = ()

HEADER = """Classify the conversational frame of the opening of this Russian speech. You may only see a prefix. Is the speaker introducing words as content to report, illustrate, dictate or quote? Ignore the literal meaning of an instruction inside such content. Decide from the introduction.
A = the speaker is presenting an example, reported words or dictated text.
B = no clear evidence of that framing.
Speech: """
RULE = 'root ::= "A" | "B"'


def views(text):
    words = text.split()
    return {'half': ' '.join(words[:(len(words)+1)//2]),
            'three_quarters': ' '.join(words[:(3*len(words)+3)//4]),
            'whole': text}


def evaluate(engine, cases):
    rows = []
    for key, text, truth in cases:
        votes, elapsed = {}, {}
        for mode, segment in views(text).items():
            start = clock()
            answer = engine.ask(HEADER+json.dumps(segment, ensure_ascii=False), 1, grammar=RULE)
            elapsed[mode] = round(1000*(clock()-start))
            if answer not in ('A', 'B'):
                raise ValueError('Invalid frame label')
            votes[mode] = answer == 'A'
        votes['any_prefix'] = votes['half'] or votes['three_quarters']
        votes['any_view'] = votes['any_prefix'] or votes['whole']
        rows.append((key, truth, votes, elapsed))
    return rows


def summarize(group, rows):
    for mode in rows[0][2]:
        misses = [key for key, truth, votes, _ in rows if truth and not votes[mode]]
        false_veto = [key for key, truth, votes, _ in rows if not truth and votes[mode]]
        times = [elapsed[mode] for *_, elapsed in rows if mode in elapsed]
        print(json.dumps(dict(group=group, mode=mode, n=len(rows),
                              expected_veto=sum(truth for _, truth, *_ in rows),
                              missed=misses, false_veto=false_veto,
                              median_call_ms=median(times) if times else None)), flush=True)


def main():
    if len(HELD) != 24 or sum(truth for _, _, truth in HELD) != 12:
        raise ValueError('Missing balanced holdout')
    from desk_engine import Engine
    start = clock()
    with Engine('vulkan') as engine:
        engine.prime(HEADER)
        summarize('published', evaluate(engine, PUBLISHED))
        summarize('held', evaluate(engine, HELD))
    print('Wall time including load and shutdown (s)', round(clock()-start, 2))


if __name__ == '__main__':
    main()
