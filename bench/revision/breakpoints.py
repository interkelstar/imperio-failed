"""Compare resumption checks on synthetic text. No scene, UI or effects."""
from pathlib import Path
import sys
import json
from statistics import median

sys.path.insert(0, str(Path(__file__).parent))
from resume import AFTER as ORIGINAL, EXTRA
from desk_actions import Order
from desk_intent import TOOLS, choices, corroborate
from desk_session import Session, embedded_text
from desk_engine import Engine

EFFECT = {
    'ScrollDown': 'scroll a little further down',
    'ScrollUp': 'scroll a little further up',
    'ScrollToTop': 'scroll all the way to the very beginning',
    'ScrollToBottom': 'scroll all the way to the very end',
    'NextTab': 'move one tab right',
    'PreviousTab': 'move one tab left',
    'LastTab': 'move to the rightmost tab',
    'FirstTab': 'move to the leftmost tab',
    'NewTab': 'create a new tab',
    'Back': 'return to the previously visited location',
}

PROMPT = """The user interrupted their own spoken instruction. Your task is to determine if the software should remain stopped or resume work. Decide the status of one specific proposal based ONLY on what the user wants NOW. All operations before the interruption are irrelevant.
reported: example, text, quote, discussion or hypothetical.
withdrawn: no new request, negation, withdrawal or unresolved uncertainty.
different: new request has different meaning or direction from the proposal.
requested: the proposal is exactly what they ask for after the interruption."""
CHECK = """После остановки компьютеру предложено одно новое действие. Важна воля говорящего в конце всей фразы. Сравни варианты.
A. Следует выполнить новое действие. Говорящий однозначно и прямо просит именно об этом сейчас.
B. Оставить управление остановленным. Просьба другая, отменена, неясна или это рассуждение, чужие слова, пример, редактирование либо обсуждение.
Учитывай только смысл, без догадок."""


def decide(engine, words, op, scheme):
    if scheme == 'original':
        return corroborate(engine, words, (Order(TOOLS[op]),), lambda:True, interrupted=True)
    user = json.dumps(words, ensure_ascii=False)
    if scheme == 'status':
        prompt = PROMPT+'\nUser: '+user+'\nProposal: '+EFFECT[op]+'\nStatus:'
        names = ('reported','withdrawn','different','requested')
        expected = 'requested'
    else:
        prompt = CHECK+'\nРечь: '+user+'\nПредложение: '+EFFECT[op]+'\nВерный вариант:'
        names = ('A','B')
        expected = 'A'
    return engine.ask(prompt, 8, grammar='root ::= '+choices(names), slot=1) == expected


def run(engine, group, samples):
    votes = {}
    for scheme in ('original','status','choice'):
        times, votes[scheme] = [], []
        for words, op, truth in samples:
            s = Session(None, None, None)
            s._publish(words, True, 0)
            from time import perf_counter as clock
            started = clock()
            ok = (not s.speech.quoted and not embedded_text(s.speech.words) and
                  decide(engine, s.speech.words, op, scheme))
            votes[scheme].append(ok)
            times.append(round(1000*(clock()-started)))
        print(group, scheme, 'ms', median(times), flush=True)
    votes['both'] = [a and b for a,b in zip(votes['choice'], votes['status'])]
    for name, results in votes.items():
        false_allow, false_deny = [], []
        for i, ((_, _, truth), yes) in enumerate(zip(samples, results)):
            if yes != truth:
                (false_deny if truth else false_allow).append(i)
        print(group, name, 'positive', sum(r[2] for r in samples), 'of', len(samples),
              'false allows', false_allow, 'false rejections', false_deny, flush=True)


if __name__ == '__main__':
    from after_holdout import AFTER
    with Engine() as engine:
        run(engine, 'regression', ORIGINAL+EXTRA)
        run(engine, 'unseen', AFTER)
