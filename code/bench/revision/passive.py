"""Installed passive reader against local Chrome, with a sealed question and forced wait.

Run with the installation's .local/py/python.exe -I -B -X utf8. With --live
Gemma makes every decision after wait. Neither mode tests ASR or the planner.
The same two facts exchange places in fresh browser profiles. Both must still
be selectable by the reader. Only the visible one may be returned.
"""
import argparse
from contextlib import ExitStack, closing
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch
from uuid import uuid4


ROOT = (Path(__file__).resolve().parents[2] if '--source' in sys.argv
        else Path(os.environ['LOCALAPPDATA']).resolve() / 'Programs/Imperio')
CASES = (
    ('С какого возраста здесь можно работать на станке?', 'К станку допускают с шестнадцати лет.'),
    ('Где тут можно бесплатно оставить машину?', 'Бесплатная парковка у восточных ворот.'),
)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def page(title, first):
    # Keep a sticky count even when the viewport returns to its starting point.
    # The helper also sets the title on load and scroll. Publish after its handler.
    return f"""<p id="a">{CASES[first][1]}</p><p>Фартуки выдают при входе.</p>
        <div style="height:3000px"></div><p id="b">{CASES[1-first][1]}</p>
        <div style="height:500px"></div>
        <script>
        let changes = 0;
        function state() {{
            const a = document.getElementById('a').getBoundingClientRect();
            const b = document.getElementById('b').getBoundingClientRect();
            const valid = a.top >= 0 && a.bottom <= innerHeight && b.top > innerHeight;
            document.title = '{title} / '+changes+' / '+scrollY+' / '+valid;
        }}
        addEventListener('load', () => setTimeout(state, 0));
        for (const type of ['scroll','wheel','keydown','pointerdown','click','input'])
            addEventListener(type, () => {{ changes++; setTimeout(state, 0); }}, true);
        </script>"""


def observe(host, first):
    from desk_access import Access
    win = host.window
    access = Access()
    until = monotonic()+6
    while True:
        require(win.valid() and (win.pid, win.hwnd) == (host.pid, host.hwnd), 'Lost fixture')
        scene = access.snapshot(win)
        rows = [[i for i in scene.body if i.role == 'Text' and i.name == fact] for _, fact in CASES]
        if (scene.selected and len(scene.documents) == 1 and not scene.private and not scene.incomplete
                and all(len(group) == 1 for group in rows)
                and scene.title == ' '.join(host.title().split())
                and scene.title.startswith(host.names[0]+' / 0 / 0 / true')):
            visible, hidden = rows[first][0], rows[1-first][0]
            require(visible.visible and not hidden.visible and 'ScrollItem' in hidden.ops,
                    'Need both a visible row and an offscreen ScrollItem')
            return scene.surface, visible.uid, hidden.uid, visible.box
        require(monotonic() < until, 'Missing evidence or changed document')
        sleep(.08)


class Decisions:
    """Control only model replies. Use the actual UIA candidate order in both modes."""
    def __init__(self, engine, question, fact):
        self.engine = engine
        self.question = question
        self.fact = json.dumps(fact, ensure_ascii=False)
        self.stages = []

    def ask(self, prompt, limit, *, grammar, current, slot, attribution=False):
        from desk_intent import ANSWER_RULE, ANSWER_TARGETS, ATTRIBUTION, INQUIRY, BYLINE, LINE_PROOF
        require(current() and self.question in prompt, 'Stale or unrelated question')
        if prompt.startswith(INQUIRY):
            require(not attribution and limit == 1 and grammar == 'root ::= "A" | "B"',
                    'Invalid inquiry request')
            stage, expected = 'inquiry', 'A'
        elif prompt.startswith((BYLINE,LINE_PROOF)):
            require(not attribution and limit == 1 and grammar == 'root ::= "A" | "B"',
                    'Invalid evidence check')
            byline = prompt.startswith(BYLINE)
            require((self.fact in prompt) != byline, 'Unexpected passage disclosure')
            stage, expected = ('byline' if byline else 'line'), 'A'
        elif attribution:
            require(prompt.startswith(ATTRIBUTION) and grammar == 'root ::= "A" | "B"'
                    and limit == 1, 'Invalid attribution request')
            stage, expected = 'attribution', 'A'
        elif grammar == ANSWER_RULE:
            stage, expected = 'here', ANSWER_TARGETS[0]
        elif grammar == 'root ::= "YES" | "NO"':
            stage, expected = 'question', 'YES'
        elif grammar == 'root ::= "HERE" | "SOURCE"':
            stage, expected = 'source', 'HERE'
        elif prompt.endswith('Passage number:'):
            indices = [line.partition('.')[0] for line in prompt.splitlines()
                       if line.partition('. ')[2] == self.fact]
            require(len(indices) == 1 and indices[0].isdecimal(), 'Missing or duplicate passage')
            stage, expected = 'choice', indices[0]
        elif grammar == 'root ::= "yes" | "no"':
            stage, expected = 'proof', 'yes'
        else:
            raise RuntimeError('Unexpected inference')
        result = (self.engine.ask(prompt, limit, grammar=grammar, current=current, slot=slot,
                                  attribution=attribution)
                  if self.engine else expected)
        self.stages.append((stage, result == expected and (stage != 'proof' or prompt.endswith(self.fact))))
        return result


def run_case(host, first, index, engine):
    import desk_session as subject
    from desk_actions import Order

    question, fact = CASES[index]
    visible = first == index
    initial = observe(host, first)
    decisions = Decisions(engine, question, fact)
    events, checks, blocked, execution = [], [], [], []
    session = subject.Session(host.window, None, lambda: (decisions, None),
                              report=lambda name, data: events.append((name, data)))

    def deny(*args, **kwargs):
        blocked.append(True)
        raise RuntimeError('Unexpected input, approval or scope change')

    class Reader(subject.Access):
        pattern = deny

        def snapshot(self, window, **kwargs):
            if window != host.window or not window.valid():
                deny()
            return super().snapshot(window, **kwargs)

        def require_document(self, scene, item):
            super().require_document(scene, item)
            checks.append((scene.captured, item.name == fact and item.visible))

    original = subject.execute
    def restricted(access, before, action, *args, **kwargs):
        if (before.window != host.window or not host.window.valid() or action.op != 'inspect'
                or action.value != 'visible-only' or not action.item or not action.item.visible
                or action.item.role != 'Text' or action.item not in before.body):
            deny()
        execution.append(action.item.name == fact)
        return original(access, before, action, *args, **kwargs)

    with patch.object(subject, 'Access', Reader), patch.object(subject, 'execute', restricted), \
            patch.object(session, '_approve', deny), patch('desk_ground.inventory', deny):
        start = monotonic()
        try:
            session._publish(question, True, 0)
            session.release()
            session.flushed.set()
            session.draft = subject.Proposal(session.speech, (Order('wait'),))
            for job in (session._observe, session._watch, session._decide):
                thread = Thread(target=session._safe, args=(job,))
                thread.start()
                session.threads.append(thread)
            require(session.done.wait(35), 'No completion')
        finally:
            session.cancel()
            session.join()
        elapsed = round(1000*(monotonic()-start))
    try:
        faults = [data for name, data in events if name == 'fault']
        require(not faults, 'Session fault '+str(faults))
        require(not blocked and not session.sent and not session.prompt
                and not any(name in ('sent', 'audio_fault') for name, _ in events),
                'Unexpected input or audio event')
        sleep(.12)
        final = observe(host, first)
        if final != initial:
            names = ('window','title','strip','document','visible_uid','hidden_uid','bounds')
            old, new = (*initial[0],*initial[1:]), (*final[0],*final[1:])
            print('Observed changes', [n for n,a,b in zip(names,old,new,strict=True) if a != b],
                  'outcome',session.outcome,'judgments',decisions.stages,
                  'tab names only', [(name,selected) for _,name,selected in initial[0][2]],
                  [(name,selected) for _,name,selected in final[0][2]],flush=True)
            raise RuntimeError('Changed source or viewport')
        observed = [data for name, data in events if name == 'observed']
        expected = [(stage, True) for stage in ('here', 'question', 'source', 'byline', 'choice', 'proof')]
        if visible:
            expected.append(('line', True))
            expected.append(('inquiry', True))
        ok = decisions.stages == expected
        if visible:
            ok &= (session.outcome == 'done' and session.count == 1 and session.answer is not None
                   and session.detail == session.message == fact and execution == [True]
                   and observed == [('read', True, fact)] and len(checks) == 2
                   and checks[0][0] < checks[1][0] and all(good for _, good in checks))
        else:
            ok &= (session.outcome == 'error' and session.message == 'Не вижу ответа на экране'
                   and not session.count and not session.answer and not session.detail
                   and not checks and not execution and not observed)
        print(json.dumps(dict(question=index, visible=visible, live=bool(engine), wait=True,
                              stages=decisions.stages, outcome=session.outcome, verified=len(checks),
                              input=0, moved=False, ms=elapsed, passed=ok)), flush=True)
        return ok
    finally:
        session.discard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='store_true', help='Use the development interpreter')
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--settled', action='store_true',
                        help='Also require a stable pre-trial surface after Chrome startup')
    args = parser.parse_args()
    require(Path(sys.executable).resolve() == ROOT/'.local/py/python.exe' and sys.flags.isolated
            and sys.dont_write_bytecode and sys.flags.utf8_mode
            and all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path),
            'Use the matching private interpreter with -I -B -X utf8')
    print('Development source' if args.source else 'Installed application',flush=True)
    import desk_session
    import win32api
    import win32event
    for name in ('desk_session', 'desk_ground', 'desk_intent', 'desk_actions', 'desk_access'):
        require(Path(sys.modules[name].__file__).resolve() == ROOT/'src'/(name+'.py'), 'Foreign module')
    require(all(hasattr(desk_session, name) for name in ('passive_request','source_permits','line_permits')),
            'The reader lacks passive evidence or source verification')
    # Import just the disposable browser driver. Never add checkout modules to the path.
    helper = Path(__file__).resolve().parents[2]/'src/check_desktop_browser.py'
    spec = spec_from_file_location('fixture', helper)
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    with ExitStack() as stack:
        lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
        busy = win32api.GetLastError() == 183
        stack.callback(lock.Close)
        require(not busy, 'Another input owner')
        engine = None
        if args.live:
            from desk_engine import Engine
            from desk_intent import PRIME
            engine = stack.enter_context(closing(Engine()))
            engine.prime(PRIME)
        results = []
        for first in (0, 1):
            title = 'Мастерская '+uuid4().hex[:8]
            with fixture.Browser([title], body=[page(title, first)], force=True) as host:
                if args.settled:
                    # The browser can append a memory-use annotation during
                    # initial page startup. Keep the original strict comparison
                    # during the trial, with a second separate initial condition.
                    cold = observe(host, first)
                    sleep(5)
                    prior = observe(host, first)
                    sleep(.25)
                    require(observe(host, first) == prior, 'Unstable pre-trial document')
                    print('Settled before trial, changed during startup',cold != prior,flush=True)
                for index in (0, 1):
                    results.append(run_case(host, first, index, engine))
                    if engine:
                        engine.forget()
        require(all(results), 'Passive reader checks failed')


if __name__ == '__main__':
    main()
