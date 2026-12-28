"""Compare real UIA scroll results with CSS pixels on a two-million-pixel page.

Run the matching .local/py/python.exe -I -B -X utf8 bench/revision/tall.py
with --installed for the installed interpreter. Requires an exclusive desktop.
Only the fixture's document receives SetScrollPercent. No keys, ASR or model.
"""
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic, sleep
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
HEIGHT = 2_000_000
STEPS = {'down': .44, 'up': -.44, 'pagedown': .85, 'pageup': -.85}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def page(label):
    # Register before Browser's default integer-only title reporter.
    # The observer never moves the viewport or mutates the document layout.
    return f"""
    <style>body{{margin:0;position:relative;height:{HEIGHT}px}}
           #last{{position:absolute;bottom:0}}</style>
    <div id="first">First line</div><div id="last">Last line</div>
    <script>
    function measure(event) {{
        event.stopImmediatePropagation();
        const top = document.getElementById('first').getBoundingClientRect().top;
        const bottom = document.getElementById('last').getBoundingClientRect().bottom;
        document.title = '{label} · ' + [scrollY.toFixed(3),
            document.documentElement.scrollHeight, innerHeight,
            Number(top >= -1), Number(bottom <= innerHeight+1)].join('/');
    }}
    for (const kind of ['load', 'scroll', 'resize']) addEventListener(kind, measure);
    </script>"""


def probe(browser, label, access, actions):
    win = browser.window
    require(win.browser and (win.hwnd, win.pid) == (browser.hwnd, browser.pid),
            'Unexpected test window')
    meter = re.compile(re.escape(label) + r' · ([0-9.]+)/(\d+)/(\d+)/([01])/([01])')

    def valid():
        return (browser.process.poll() is None and win.valid()
                and meter.match(browser.title()) is not None)

    def observe():
        require(valid(), 'Lost the isolated Chrome page')
        y, total, height, top, bottom = meter.match(browser.title()).groups()
        require(int(total) == HEIGHT and 100 < int(height) < 4000, 'Unexpected page geometry')
        return float(y), int(height), int(top), int(bottom)

    # Let the renderer publish the first complete UIA tree.
    for _ in range(50):
        require(win.valid(), 'Lost foreground during startup')
        if valid():
            scene = access.snapshot(win)
            if scene.scrollable and scene.selected and scene.documents:
                break
        sleep(.05)
    else:
        raise RuntimeError('No initial document')
    uid = scene.documents[0].uid
    tab = scene.selected.uid
    sleep(.25)
    y, height, top, bottom = observe()
    require(y == 0 and top and not bottom and uid and tab, 'Invalid starting position')
    end = HEIGHT - height

    def current():
        require(valid(), 'Lost page before snapshot')
        scene = access.snapshot(win)
        require(scene.window == win and not scene.private and not scene.incomplete
                and len(scene.tabs) == len(scene.documents) == 1
                and scene.selected and scene.selected.uid == tab
                and scene.scrollable == scene.documents[0] and scene.scrollable.uid == uid
                and valid(), 'Changed document or UIA scope')
        return scene

    def settled(expected):
        deadline = monotonic() + 1
        last = None
        while True:
            now = observe()
            require(now[1] == height, 'Viewport resized')
            if now == last and (abs(now[0]-expected) <= 2 or monotonic() >= deadline):
                return now
            require(monotonic() < deadline+.2, 'Unstable viewport')
            last = now
            sleep(.06)

    print(json.dumps(dict(css_height=HEIGHT, viewport=height, end=end)), flush=True)
    failures = []
    for op in ('down', 'pagedown', 'up', 'bottom', 'bottom', 'pageup', 'top', 'top',
               'near-bottom', 'bottom', 'near-top', 'top'):
        scene = current()
        item = scene.scrollable
        start, h, _, _ = observe()
        require(h == height and y == start, 'Unexpected movement between operations')
        if op.startswith('near-'):
            # Fixture setup only. Leave less than .001% of the range, yet
            # several visible pixels, to test false endpoint no-ops.
            target = 11 if op == 'near-top' else end-11
            pattern = access.pattern(item, 'Scroll')
            require(valid(), 'Lost page before edge setup')
            pattern.SetScrollPercent(-1., 100 * target / end)
            y, _, top, bottom = settled(target)
            require(abs(y-target) <= 1 and not top and not bottom, 'Edge setup failed')
            print(json.dumps(dict(setup=op, y=y)), flush=True)
            continue

        edge = op in ('top', 'bottom')
        expected = (0 if op == 'top' else end) if edge else start + STEPS[op]*height
        change = abs(expected-start) > 1
        calls = []
        result = error = None
        try:
            result = actions.execute(access, scene, actions.Action(op, item), valid, valid,
                                     issued=lambda: calls.append('issued'),
                                     attempting=lambda: calls.append('attempting'))
        except actions.Refused as exc:
            error = type(exc).__name__ + ' ' + str(exc)
        y, _, top, bottom = settled(expected)
        ok = bool(result and result.verified and result.changed == change
                  and calls == (['issued', 'attempting'] if change else [])
                  and abs(y-expected) <= (1 if edge else 2)
                  and top == (op == 'top') and bottom == (op == 'bottom'))
        print(json.dumps(dict(op=op, start=start, y=y, delta=round(y-start, 3),
                              expected=round(expected, 3), top=top, bottom=bottom,
                              uia_start=item.scroll, uia_view=item.view,
                              calls=calls, verified=result and result.verified,
                              changed=result and result.changed, error=error, ok=ok),
                         ensure_ascii=False), flush=True)
        if not ok:
            failures.append(op)
    return failures


def main():
    require(sys.argv[1:] in ([], ['--installed']), 'Expected optional --installed')
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if sys.argv[1:] else ROOT
    require(Path(sys.executable).resolve() == root/'.local/py/python.exe' and sys.flags.isolated
            and sys.dont_write_bytecode and sys.flags.utf8_mode
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path),
            'Use the matching private interpreter with -I -B -X utf8')
    import desk_access
    import desk_actions
    import psutil
    for module in (desk_access, desk_actions):
        require(Path(module.__file__).resolve() == root/'src'/(module.__name__+'.py'),
                'Unexpected module origin')
    spec = spec_from_file_location('fixture', ROOT/'src/check_desktop_browser.py')
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    process = psutil.Process()
    require(not process.children(recursive=True), 'Unexpected child process')
    label = 'Tall ' + uuid4().hex[:12]
    with fixture.Browser((label,), body=[page(label)]) as browser:
        failures = probe(browser, label, desk_access.Access(), desk_actions)
    require(browser.process.poll() is not None and not browser.root.exists()
            and not process.children(recursive=True), 'Fixture did not retire')
    print(json.dumps(dict(clean=True, failures=failures)))
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
