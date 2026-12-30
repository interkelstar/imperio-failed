"""Synthetic, real-time post-selection checks in disposable, offline Chrome.

Use the checkout's .local/py/python.exe -I -B -X utf8, or the installed
private interpreter and --installed. The checkout always supplies the Piper
fixture and browser driver. No microphone, hooks or overlay. One JSON line
per independent gesture. A caption change is an HWND observation, not a
timestamp for a rendered pixel. Positive lead_ms is before the last voiced
frame. The optional refusal requires the requested page and no false answer.
"""
import argparse
import audioop
from contextlib import ExitStack, closing
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic as clock, sleep
from unittest.mock import patch


HERE = Path(__file__).resolve()
SOURCE = HERE.parents[2]
NAMES = ('Афиша выходных', 'Музей кукол', 'Музей хлеба')
ROWS = (
    ('Взрослый билет стоит триста рублей.', 'Встречаемся у фонтана.', 'Понедельник — выходной.'),
    ('Взрослый билет стоит пятьсот рублей.', 'Группа собирается у арки.', 'По вторникам музей закрыт.'),
    ('Взрослый билет стоит восемьсот рублей.', 'Группа собирается у мельницы.', 'Обед с часу до двух.'),
)
# Destination, terminal goal, playback speed, internal split in ms, speech.
# A pipe marks two separately trimmed clips. Otherwise synthesize one take.
CASES = (
    (1, 'only', 1.05, 0, 'Покажи мне вкладку с музеем кукол.'),
    (2, 'only', 1.14, 0, 'Верни меня на вкладку про музей хлеба.'),
    (2, 'pagedown', 1.08, 0, 'Перейди на вкладку с музеем хлеба и пролистай там на экран вниз.'),
    (1, 'top', 1.12, 0, 'Давай на вкладку с музеем кукол и там в самое начало.'),
    (1, 'down', 1.03, 0, 'Переключись на вкладку про музей кукол|и там чуть ниже.'),
    (2, 'up', 1.11, 80, 'Покажи вкладку музея хлеба и немного вниз|ой наоборот немного вверх.'),
    (1, 'pageup', 1.04, 0, 'Открой вкладку с музеем кукол и в начало, точнее на один экран вверх.'),
    (2, 'bottom', 1.08, 220, 'Вернись на вкладку про музей хлеба и на экран вниз|нет до самого конца.'),
    (1, 0, 1.07, 0, 'На вкладке с музеем кукол посмотри сколько стоит взрослый билет.'),
    (2, 0, 1.07, 0, 'На вкладке с музеем хлеба посмотри сколько стоит взрослый билет.'),
    (2, 1, 1.10, 140, 'Переключись на вкладку с музеем хлеба|и найди где собирается группа.'),
    (2, 'missing', 1.06, 0, 'Перейди на вкладку с музеем хлеба и найди в какой день недели там выходной.'),
)
HEIGHT, START = 6600, 2400
FRACTION = dict(up=-.44, down=.44, pageup=-.85, pagedown=.85)
MOVES = {*FRACTION, 'top', 'bottom'}
READ = {'inspect', 'reveal'}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def ends(pcm):
    active = [i for i in range(0, len(pcm)-319, 320) if audioop.rms(pcm[i:i+320], 2) > 100]
    return active[0], active[-1]+320


def generate(folder):
    import onnxruntime
    from piper import PiperVoice
    onnxruntime.set_seed(2026)
    voice = PiperVoice.load(str(SOURCE/'.local/voice.onnx'))
    for i, (_, _, speed, gap, words) in enumerate(CASES):
        pieces = []
        for part in words.split('|'):
            raw = b''.join(chunk.audio_int16_bytes for chunk in voice.synthesize(part))
            pcm = audioop.ratecv(raw, 2, 1, round(voice.config.sample_rate*speed), 16000, None)[0]
            start, end = ends(pcm)
            pieces.append(pcm[start:end])
        pcm = bytes(80*32)+bytes(gap*32).join(pieces)+bytes(80*32)
        with (folder/str(i)).open('xb') as f:
            f.write(pcm+bytes(-len(pcm)%1280))


def article(rows):
    # Fixed document height makes the independently reported DOM scroll range
    # sufficient to recover the viewport, including Windows display scaling.
    content = ''.join(f'<p style="position:absolute;top:{y}px;margin:0">{line}</p>'
                      for y, line in zip((START+60, START+1850, START+145), rows))
    return (f'<style>html,body{{padding:0;margin:0}}body{{height:{HEIGHT}px}}</style>'
            +content+f'<script>addEventListener("DOMContentLoaded",()=>scrollTo(0,{START}))</script>')


def position(title):
    for index, name in enumerate(NAMES):
        match = re.match(re.escape(name)+r' · (\d+)/(\d+)', title)
        if match:
            return index, int(match[1]), int(match[2])
    return None


def current(host):
    require(host.window.valid() and (host.window.hwnd, host.window.pid) == (host.hwnd, host.pid),
            'Fixture lost foreground')
    state = position(host.title())
    require(state, 'Unexpected browser location')
    return state


def catalog(host):
    from desk_access import Access
    access = Access()
    until = clock()+7
    while True:
        require(host.window.valid(), 'Lost focus during setup')
        scene = access.snapshot(host.window)
        tabs = [position(t.name) for t in scene.tabs]
        if (len(tabs) == 3 and all(tabs) and {v[0] for v in tabs} == {0, 1, 2}
                and all(abs(v[1]-START) <= 1 and 200 < HEIGHT-v[2] < 1800 for v in tabs)
                and scene.selected and position(scene.selected.name) == current(host)
                and current(host)[0] == 0 and not scene.private and not scene.incomplete):
            return {t.uid: position(t.name) for t in scene.tabs}
        require(clock() < until, 'Initial page or scroll range unavailable')
        sleep(.1)


def evidence(host, ids):
    """Fresh observation outside Session. Read only the active document's text."""
    from desk_access import Access
    from next_uia import View, U
    final = current(host)
    scene = Access().snapshot(host.window)
    tabs = {t.uid: position(t.name) for t in scene.tabs}
    require(scene.selected and position(scene.selected.name) == final and ids.keys() == tabs.keys()
            and all(v and v[0] == ids[k][0] and v[2] == ids[k][2] for k, v in tabs.items())
            and not scene.private and not scene.incomplete, 'Changed tab catalog')
    view = View(host.hwnd)
    root = view.api.ElementFromHandle(host.hwnd)

    def elements(node, kind):
        cond = view.api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, kind)
        result = node.FindAllBuildCache(U.TreeScope_Descendants, cond, view.cache)
        return [result.GetElement(i) for i in range(result.Length)]

    doc, = [e for e in elements(root, U.UIA_DocumentControlTypeId) if not e.CachedIsOffscreen]
    require(position(doc.CurrentName) == final and view.valid(), 'Stale document')
    text = [(e.CurrentName, not e.CachedIsOffscreen)
            for e in elements(doc, U.UIA_TextControlTypeId) if not e.CachedIsPassword]
    require(sorted(name for name, _ in text) == sorted(ROWS[final[0]]) and current(host) == final,
            'Unrecognized or unstable fixture evidence')
    return final, {name for name, visible in text if visible}, tabs


def judge(host, ids, trace, attempts, events, s, target, goal):
    final, visible, tabs = evidence(host, ids)
    page, y, limit = final
    baseline = next(v for v in ids.values() if v[0] == target)
    start = baseline[1]
    ops = [op for _, op, _ in attempts]
    path = [v for _, v in trace]
    reasons = []
    if (page != target or path[-1] != final or [v[0] for i, v in enumerate(path)
            if not i or path[i-1][0] != v[0]] != [0, target]):
        reasons.append('route')
    if any(v != ids[k] for k, v in tabs.items() if v[0] != target):
        reasons.append('other_page_changed')
    observed = [data for _, name, data in events if name == 'observed']
    if any(not ok for _, ok, _ in observed):
        reasons.append('unverified')
    expected = ['tab']
    wanted = start
    if goal in MOVES:
        expected.append(goal)
        wanted = (0 if goal == 'top' else limit if goal == 'bottom'
                  else round(start+(HEIGHT-limit)*FRACTION[goal]))
    if isinstance(goal, int):
        fact = ROWS[target][goal]
        line = START+(60, 1850)[goal]
        if (not y <= line+14 < y+HEIGHT-limit or fact not in visible or s.message != fact or not s.answer
                or [detail for _, _, detail in observed if detail] != [fact]):
            reasons.append('evidence')
        if goal == 1:
            expected.append(ops[-1] if ops and ops[-1] in READ else 'reveal')
            wanted = None  # Any alignment inside the viewport is valid.
    elif s.answer or any(detail for _, _, detail in observed):
        reasons.append('unexpected_answer')
    if goal == 'missing':
        if (s.outcome != 'error' or s.message not in ('Не нашёл однозначного совпадения', 'Не нашёл подтверждения')
                or not any(name == 'lookup' and value == target for _, name, value in events)):
            reasons.append('no_explicit_refusal')
    elif s.outcome != 'done':
        reasons.append('not_done')
    if (ops != expected or len(ops) != s.sent or [op for _, name, op in events if name == 'sent'] != ops
            or [p for _, _, p in attempts] != [0]+[target]*(len(expected)-1)):
        reasons.append('dispatch')
    shifts = [start]+[v[1] for v in path if v[0] == target]
    if (wanted is not None and abs(y-wanted) > 1 or any(v != trace[0][1] for v in path if v[0] == 0)
            or sum(abs(b-a) for a, b in zip(shifts, shifts[1:])) > abs(y-start)+1):
        reasons.append('distance')
    return reasons, wanted


def trial(host, index, pcm, worker, intelligence):
    import desk_session as subject
    target, goal, _, _, words = CASES[index]
    ids = catalog(host)
    ages, trace, attempts, events = [], [], [], []
    end = ends(pcm)[1]//32
    original = subject.execute
    resolve = subject.ground
    def ms():
        return round(1000*(clock()-origin))
    def report(name, data):
        if name == 'audio':
            ages.append(data['age_ms'])
        elif name != 'decoder':
            events.append((ms(), name, data))
    session = subject.Session(host.window, worker, intelligence, report=report)
    def block(*args, **kwargs):
        report('blocked', True)
        session.cancel()
        raise InterruptedError
    def ground(*args, **kwargs):
        order, scene = args[4:6]
        if order.op in ('read', 'find'):
            page = current(host)[0]
            if (not scene.selected or ids.get(scene.selected.uid, (-1,))[0] != page
                    or not scene.documents or not scene.documents[0].name.startswith(NAMES[page])):
                block()
            report('lookup', page)
        return resolve(*args, **kwargs)
    def execute(access, before, action, *args, **kwargs):
        op = action.op
        if (before.window != host.window or not host.window.valid() or not position(host.title())
                or {t.uid for t in before.tabs} != ids.keys() or not before.selected
                or op not in {'tab', *MOVES, *READ} or not action.item
                or op == 'tab' and action.item.uid not in ids
                or op in READ and (action.item.role != 'Text' or action.item not in before.body)
                or op in MOVES and action.item != before.scrollable):
            block()
        attempting = kwargs['attempting']
        def guarded():
            state = current(host)
            if state[0] != ids[before.selected.uid][0]:
                block()
            attempts.append((ms(), op, state[0]))
            attempting()
        kwargs['attempting'] = guarded
        return original(access, before, action, *args, **kwargs)
    def sample():
        state = current(host)
        if not trace or state != trace[-1][1]:
            trace.append((ms(), state))
    with patch.object(subject, 'execute', execute), patch.object(session, '_approve', block), \
            patch.object(subject, 'ground', ground), patch('desk_ground.inventory', block):
        origin = clock()
        sample()
        try:
            session.begin()
            offset = 0
            while not session.done.is_set():
                sample()
                if offset < len(pcm) and clock()-origin >= (offset+1280)/32000:
                    session.feed(pcm[offset:offset+1280])
                    offset += 1280
                    if offset == len(pcm):
                        session.release()
                require(ms() < end+35000, 'Session timeout')
                sleep(.006)
        finally:
            session.cancel()
            session.join()
    retired = ms()
    until = clock()+.25
    while clock() < until:
        sample()
        sleep(.01)
    reasons, wanted = judge(host, ids, trace, attempts, events, session, target, goal)
    if len(ages)*1280 != len(pcm) or max(ages, default=0) > 850:
        reasons.append('audio')
    if any(name in ('blocked', 'fault', 'audio_fault') for _, name, _ in events):
        reasons.append('fault_or_block')
    print(json.dumps(dict(index=index, words=words, target=target, goal=goal, end_ms=end,
                          pcm_sha256=sha256(pcm).hexdigest(), peak_age_ms=round(max(ages, default=0), 1),
                          lead_ms=end-trace[1][0] if len(trace)>1 else None, retired_ms=retired,
                          target_lead_ms=next((end-t for t, v in trace if v[0] == target), None),
                          caption=trace, attempts=attempts, events=events, expected_y=wanted,
                          outcome=session.outcome, message=session.message, failed=reasons),
                     ensure_ascii=False), flush=True)
    session.discard()
    return not reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', action='store_true')
    parser.add_argument('--generate', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if args.installed else SOURCE
    require(Path(sys.executable).resolve() == root/'.local/py/python.exe' and sys.flags.isolated
            and sys.dont_write_bytecode and sys.flags.utf8_mode
            and all(Path(p).resolve().is_relative_to(root) for p in sys.path), 'Wrong private interpreter')
    if args.generate:
        require(not args.installed, 'TTS fixture is checkout-only')
        return generate(args.generate)
    from desk_engine import Engine
    from desk_intent import PRIME
    from desk_resident import screen_models
    from next_giga import Worker
    import desk_session
    import win32api
    import win32event
    hashes = {}
    for name in ('desk_session', 'desk_actions', 'desk_access', 'desk_ground', 'desk_intent',
                 'next_giga', 'desk_resident', 'desk_engine'):
        path = Path(sys.modules[name].__file__).resolve()
        require(path == root/'src'/(name+'.py'), 'Foreign module')
        hashes[name] = sha256(path.read_bytes()).hexdigest()
    print(json.dumps(dict(installed=args.installed, modules=hashes)), flush=True)
    spec = spec_from_file_location('fixture', SOURCE/'src/check_desktop_browser.py')
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    with ExitStack() as stack:
        lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
        busy = win32api.GetLastError() == 183
        stack.callback(lock.Close)
        require(not busy, 'Another input owner')
        with TemporaryDirectory(prefix='ImperioVisit-') as folder:
            subprocess.run([SOURCE/'.local/py/python.exe', '-I', '-B', '-X', 'utf8', HERE,
                            '--generate', folder], timeout=120, check=True)
            clips = [(Path(folder)/str(i)).read_bytes() for i in range(len(CASES))]
        worker = stack.enter_context(closing(Worker(desktop=True)))
        retrieval = screen_models()
        engine = stack.enter_context(Engine())
        engine.prime(PRIME)
        results = []
        for index, pcm in enumerate(clips):
            with fixture.Browser(NAMES, body=list(map(article, ROWS))) as host:
                results.append(trial(host, index, pcm, worker, lambda: (engine, retrieval)))
            engine.forget()
        print(json.dumps(dict(passed=sum(results), total=len(results), missing=results[-1])), flush=True)
        return int(not all(results))


if __name__ == '__main__':
    raise SystemExit(main())
