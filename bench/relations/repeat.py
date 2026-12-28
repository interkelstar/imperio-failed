"""Replay a previously verified movement and ask for the next operation types."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
import desk_intent as intent
from desk_actions import Order
from desk_engine import Engine

EFFECT = {
    'down': 'moved the document a little down',
    'up': 'moved the document a little up',
    'pagedown': 'moved the document down by one viewport',
    'pageup': 'moved the document up by one viewport',
    'next': 'selected the tab immediately to the right',
    'previous': 'selected the tab immediately to the left',
}
SPECS = {
    'baseline': '',
    'description': 'The previous action succeeded. The computer {effect}. The user is still on the same resulting screen. Resolve implied references to that action without repeating it unless explicitly requested.',
    'grounded': 'Verified prior result: the computer {effect}. The speaker is continuing this task. Repeat means to perform that same operation once more if requested. Never infer permission from the past. Only the new speech can request action.',
}


def proposal(engine,mode,last,speech):
    prompt = SPECS[mode]
    location = 'tab' if last in ('next','previous') else 'none'
    history = (Order(last),)
    if not prompt:
        return intent.plan(engine,speech,history,context=intent.BROWSER,location=location)
    label = intent.BROWSER_NAMES.get(last,intent.NAMES[last])
    body = (intent.PRIME+f'Previous location type: {location}. Last completed operation: {label}.\n'
            +prompt.format(effect=EFFECT[last])+'\nSpeech: '+json.dumps(speech,ensure_ascii=False))
    text = engine.ask(body,84,grammar=intent.BROWSER_RULE,prefix='["')
    return intent.parse(text,intent.BROWSER_TOOLS)


def project(commands,last):
    if all(c.op in ('stop','wait') for c in commands):
        return ()
    return tuple(last if c.op=='repeat' else c.op for c in commands)


def main():
    sys.path.insert(0,str(Path(__file__).parent))
    from repeat_cases import CASES
    assert len(CASES)==32
    with Engine() as engine:
        engine.prime(intent.PRIME)
        for mode in SPECS:
            counts = Counter()
            durations = []
            for n,(last,speech,expected) in enumerate(CASES):
                orders = proposal(engine,mode,last,speech)
                observed = project(orders,last)
                group = 'abstain' if not expected else 'same' if expected==(last,) else 'other'
                durations.append(engine.ms)
                counts[group] += int(observed==expected)
                counts['wrong_action'] += int(bool(observed) and observed!=expected)
                counts['total'] += int(observed==expected)
                print(mode,n,group,expected,observed)
            print('summary', mode, dict(counts),'median_ms',median(durations),flush=True)


if __name__ == '__main__':
    main()
