"""Test short tool serialization on identical utterances. No UI, no dispatch."""
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).parent))
from compare import BenchEngine, LAB
from stream_plan import CASES, NEW
from outer import CASES as OTHER
from desk_intent import NAMES, choices

SCHEMA = {
    'Wait': 'wait', 'Stop': 'stop', 'Repeat': 'repeat', 'Back': 'back',
    'New': 'new', 'Next': 'next', 'Previous': 'previous', 'First': 'first', 'Last': 'last',
    'Tab': 'tab', 'Down': 'down', 'Up': 'up', 'Lower': 'pagedown', 'Higher': 'pageup',
    'Top': 'top', 'Bottom': 'bottom', 'Min': 'minimize', 'Max': 'maximize',
    'Restore': 'restore', 'Open': 'open', 'Switch': 'switch', 'Settings': 'settings',
    'Find': 'find', 'Read': 'read', 'Select': 'select', 'Press': 'press'}
HEADER = """You listen to a Russian user speaking to a Windows computer. Extract the actions the user actually wants, in order. Never act on examples, incomplete commands, dictation, messages, destructive or hypothetical requests. Return Wait if unsure or no explicit request. Resolve corrections first. Do NOT include a step rejected by the speaker. Return only tool names separated by a space. Never add anything the speaker did not ask for.
Available tools:
Wait, Stop, Repeat, Back (return to the previous place)
Tabs: New (blank tab), Next (one right), Previous (one left), First (leftmost), Last (rightmost), Tab (existing tab by number or subject)
Scroll: Down, Up (move a little), Lower, Higher (move one viewport), Top (start), Bottom (end)
Window: Min, Max, Restore, Open (app), Switch (running application), Settings (Windows Settings page)
Find (locate a specific element or passage), Read (show evidence answering a question), Select (make a selection or set a checkbox), Press (activate a control)
Current interface: web browser with tabs and document.
Speech: """
RULE = 'root ::= op (" " op){0,7}\nop ::= '+choices(SCHEMA)


def benchmark():
    samples = []
    with BenchEngine('vulkan','e4') as e:
        e.prime(HEADER)
        for tag,group in [('ordered',CASES), ('new',NEW),
                          ('refuse',[(q,'Wait') for q,t in OTHER if not t])]:
            passes = 0
            rows = []
            for n,(q, truth) in enumerate(group):
                text = e.ask(HEADER+json.dumps(q,ensure_ascii=False), 42, grammar=RULE)
                value = ' '.join(NAMES[SCHEMA[op]] for op in text.split())
                agree = truth == value or tag=='refuse' and value=='Stop'
                rows.append(dict(group=tag,index=n,expected=truth,actual=value,
                                 ttft=e.ttft_ms,total=e.ms,correct=agree))
                if not agree:
                    print(tag,n,value,'expected',truth,flush=True)
                passes += agree
            samples.extend(rows)
            print(tag,passes,'of',len(group),'ms',median(r['total'] for r in rows),flush=True)
        print('median first/total',median(r['ttft'] for r in samples),
              median(r['total'] for r in samples),flush=True)
    (LAB/'compact.json').write_text(json.dumps(samples),encoding='utf8')


if __name__ == '__main__':
    benchmark()
