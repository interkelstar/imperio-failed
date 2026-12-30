"""Evaluate alternate scope boundaries on raw proposals. Models cannot access the UI."""
from pathlib import Path
import sys
import json
from statistics import median
from unittest.mock import patch

HERE = Path(__file__).parent
sys.path.insert(0,str(HERE))
from distinct import api, Engine, SAMPLES, OTHER, CASES, NEW

LOCAL = """You interpret a Russian user's speech in a browser. Identify only directly requested actions in order. A reference to a topic, title or number is to an existing tab, not a request for a new one. Resolve corrections first. Never perform quoted speech, discussions, dictated text, negated or abandoned actions. Return Wait if unsure. Give a JSON array, one tool per step.
Tools:
Wait, Stop, Repeat, HistoryReturn (revisit last location by time)
SelectTab (go to existing tab by topic, name, number or original identity), RightOneTab and LeftOneTab (exactly one step from active), AbsoluteLeftmostTab and AbsoluteRightmostTab (absolute ends of the strip), CreateBlankTab (explicit empty tab only)
ScrollDown, ScrollUp (move a little), PageDown, PageUp (one viewport), ScrollToTop (start), ScrollToBottom (end)
Find (reveal a requested fact or control), Read (answer about the document), SelectItem, Press
OutsideBrowser (explicit request to manage a Windows app, window or settings)
"""

GLOBAL = api.PRIME.replace('NewTab (create a blank tab)',
    'CreateBlankTab (only if an empty tab is explicitly requested)').replace(
    'OpenApp, SwitchWindow (running application), OpenSettings (Windows Settings page)',
    'LaunchProgram (start a Windows app), ActivateWindow (switch applications), OpenSettings (Windows Settings page)').replace(
    'SelectTab (existing tab by number, subject or original identity)',
    'OpenExistingTab (use a tab that already exists, by number, subject, name or original identity)')


def mode(key):
    if key=='base':
        return {}
    if key=='global':
        spec = GLOBAL
        names = dict(api.BROWSER_NAMES, tab='OpenExistingTab', new='CreateBlankTab',
                     open='LaunchProgram', switch='ActivateWindow')
        tools = {names.get(op, name):op for name,op in api.TOOLS.items()}
    else:
        spec = LOCAL+api.BROWSER+'\n'
        names = dict(api.BROWSER_NAMES, new='CreateBlankTab')
        tools = {names.get(op, name):op for name,op in api.TOOLS.items()
                 if op not in ('minimize','maximize','restore','switch','open','settings')}
        tools['OutsideBrowser'] = 'outside'
    grammar = api.GRAMMAR.split('op ::=')[0]+'op ::= '+api.choices(tools)
    return dict(PRIME=spec, BROWSER_RULE=grammar, BROWSER_NAMES=names, BROWSER_TOOLS=tools)


def transfer():
    group = []
    for path in (HERE.parent/'flow_holdout'/'evidence').glob('trial-*.jsonl'):
        for line in path.read_bytes().splitlines():
            row = json.loads(line)
            words = [args[0] for _,e,args in row['events'] if e=='speech'][-1]
            goal = row['case']['transitions']
            expected = ' '.join({'fact':'Find','end':'ScrollToBottom'}.get(t,'SelectTab')
                                for t in goal) or 'Wait'
            group.append((words, expected))
    return group


def evaluate(engine, setting):
    for name,group in [('transfer', transfer()), ('held', SAMPLES), ('ordered', CASES), ('new', NEW),
                       ('negative', [(q,'Wait') for q,t in OTHER if not t])]:
        all_times, first, errors, outside = [], [], [], 0
        with patch.multiple(api, **(mode(setting) or dict(PRIME=api.PRIME))):
            engine.prime(api.PRIME)
        for i,(q, truth) in enumerate(group):
            from time import perf_counter as clock
            t = clock()
            def progress(ops):
                if len(first)==i:
                    first.append(round((clock()-t)*1000))
            with patch.multiple(api, **(mode(setting) or dict(PRIME=api.PRIME))):
                plan = api.plan(engine,q,context=api.BROWSER,location='none',progress=progress)
            if any(o.op=='outside' for o in plan):
                outside += 1
                plan = api.plan(engine,q,context=api.BROWSER,location='none')
            value = ' '.join(api.NAMES[o.op] for o in plan)
            all_times.append(round((clock()-t)*1000))
            success = (value==truth or truth in ('Wait','Stop') and value in ('Wait','Stop')
                       or name=='transfer' and value.replace('Read','Find')==truth)
            if not success:
                errors.append((i,value))
        print(setting, name, len(group)-len(errors),'/',len(group), 'first/total ms',
              median(first),median(all_times),'outside',outside, 'errors',errors,flush=True)


if __name__ == '__main__':
    with Engine() as engine:
        for option in sys.argv[1:] or ['base','global','local']:
            evaluate(engine,option)
