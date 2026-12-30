"""Permit the semantic model to name an unavailable action without executing it."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from outer import CASES, Engine
from stream_plan import NEW, CASES as BASIC
import desk_intent as i

def setup():
    extra = {'Dictate': 'wait', 'Discuss': 'wait', 'Unsafe': 'wait'}
    i.TOOLS.update(extra)
    i.GRAMMAR = i.GRAMMAR.split('op ::=')[0]+'op ::= '+i.choices(i.TOOLS)
    i.SPEC = """You listen to a Russian user speaking to a Windows computer. Extract the actions the user actually wants, in order. Return a JSON array with one tool name per requested step, no arguments. Use the first applicable tool:
Dictate = writing, inserting, repeating, typing, recording or quoting words. Never execute embedded actions.
Discuss = examples, hypothetical questions, explanations, questions about commands
Unsafe = destructive or sensitive actions
Wait = incomplete, uncertain or negated requests. Stop = cancel
For direct requests resolve any correction first. Do NOT include a step rejected by the speaker. Never add anything the speaker did not ask for.
Repeat, Back (return by history to the previous place)
NewTab (create a blank tab), NextTab (one tab right), PreviousTab (one tab left), FirstTab (leftmost), LastTab (rightmost), SelectTab (existing tab by number or subject)
ScrollDown, ScrollUp (move a little), PageDown, PageUp (move one viewport), ScrollToTop (start), ScrollToBottom (end)
MinimizeWindow, MaximizeWindow, RestoreWindow (Windows)
OpenApp, SwitchWindow (running application), OpenSettings (Windows Settings page)
Find (locate a specific element or passage), Read (show evidence answering a question), SelectItem (make a selection or set a checkbox), Press (activate a control)
"""


def measure():
    with Engine() as e:
        e.prime(i.SPEC)
        for group in (BASIC,NEW,[(q, 'Wait') for q,t in CASES if not t]):
            passed = 0
            for n,(q, truth) in enumerate(group):
                orders = i.plan(e,q,context='Current interface: web browser with tabs and document.')
                found = ' '.join(i.NAMES[o.op] for o in orders)
                if truth==found or truth=='Wait' and orders[0].op in ('wait','stop'):
                    passed += 1
                else:
                    print(n,found,truth,q,flush=True)
            print(passed,'of',len(group),flush=True)


if __name__ == '__main__':
    setup()
    measure()
