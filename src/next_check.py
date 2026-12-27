"""Windows acceptance check. No microphone, injected keys, approvals or planner inputs."""
import sys
import time
from threading import Thread, Event

from next_clips import clip, voiced_end, phrase, CHAIN
from next_browser import Browser
from next_core import Models, Session

DEFAULT = ['linked', 'paused', 'alternate', 'negative', 'replace', 'vague', 'quoted',
           'cancel', 'focus', 'release', 'restart', 'brake']


def check(models, name):
    from perception import View
    case = ('cancel' if name in ('focus', 'restart') else
            'release' if name == 'brake' else name)
    pcm = clip(case)
    # Silence keeps the key down long enough to finish the last word. Speech
    # timing below excludes both this padding and the silence in the recording.
    speech_end = voiced_end(pcm)
    first_end = voiced_end(phrase(CHAIN[0])) if name == 'paused' else None
    pcm += bytes(32 * (2100 if name == 'brake' else
                       1600 if name in ('release', 'cancel', 'focus', 'restart') else 420))
    browser = Browser()
    finished = Event()
    observations = []
    effects = []
    errors = []
    ticks = []

    def sample():
        import comtypes
        comtypes.CoInitializeEx(0)
        try:
            while not finished.is_set():
                try:
                    state = browser.oracle()
                    if not observations or state != observations[-1][1]:
                        observations.append((now(), state))
                except Exception as exc:
                    if '--verbose' in sys.argv and not observations:
                        print('Observer unavailable', type(exc).__name__, str(exc), flush=True)
                        finished.wait(.15)
                finished.wait(.035)
        finally:
            comtypes.CoUninitialize()

    def report(event, detail):
        if event == 'tick':
            ticks.append(now())
        else:
            effects.append((now(), event, detail))
        if event == 'error':
            errors.append(detail)

    def now():
        return round((time.monotonic() - started)*1000)

    session = Session(browser, models, report)
    other = None
    observer = Thread(target=sample, daemon=True)
    try:
        for attempt in range(25):
            try:
                initial = browser.oracle()
                if (initial.selected, initial.count, initial.y) == (0, 2, 0):
                    break
            except RuntimeError:
                if attempt == 24:
                    raise
            time.sleep(.1)
        assert (initial.selected, initial.count, initial.y) == (0, 2, 0), initial
        started = time.monotonic()
        observations.append((now(), initial))
        observer.start()
        session.begin()
        interrupted = None
        for offset in range(0, len(pcm), 1280):
            time.sleep(max(0, (offset+1280)/32000 + started - time.monotonic()))
            session.feed(pcm[offset:offset+1280])
            if name == 'brake' and len(ticks) >= 5:
                interrupted = now()
                session.cancel()
                break
            if name in ('cancel', 'restart', 'focus') and models.busy.is_set():
                interrupted = now()
                if name == 'focus':
                    # Focus moves to a second inert window. Never restore it.
                    from PySide6.QtWidgets import QWidget
                    other = QWidget()
                    other.setWindowTitle('Interruption check')
                    other.show()
                    other.activateWindow()
                    app.processEvents()
                    View(int(other.winId())).api.ElementFromHandle(int(other.winId())).SetFocus()
                    assert not browser.focused()
                else:
                    session.cancel()
                    if name == 'restart':
                        replacement = Session(browser, models, report)
                        replacement.begin()
                        replacement.feed(bytes(1280))
                        replacement.release()
                        assert replacement.done.wait(2)
                break
        release_ms = now()
        if interrupted is None:
            session.release()
        assert session.done.wait(6), 'Session timeout'
        ended = now()
        if interrupted and name in ('cancel', 'restart', 'focus'):
            deadline = time.monotonic() + 8
            while models.busy.is_set() and time.monotonic() < deadline:
                time.sleep(.025)
            assert not models.busy.is_set(), 'Cancelled inference did not return'
            assert any(event == 'decision' and detail['status'] == 'stale'
                       for _, event, detail in effects), 'No late decision observed'
        time.sleep(.8)
        finished.set()
        observer.join(3)
        if name != 'focus':
            observations.append((now(), browser.oracle()))
        else:
            assert not browser.focused()
        tabs = []
        ys = []
        for t, obs in observations:
            pair = obs.selected, obs.count
            if not tabs or tabs[-1][1:] != pair:
                tabs.append((t, *pair))
            if obs.y is not None and (not ys or ys[-1][1] != obs.y):
                ys.append((t, obs.y))
        ops = [(t, action) for t, event, action in effects if event == 'effect']
        print(name, dict(speech=speech_end, first=first_end, release=release_ms, end=ended,
              interrupted=interrupted, tabs=tabs, positions=ys, ops=ops, errors=errors), flush=True)
        if '--verbose' in sys.argv:
            print(effects, flush=True)
        if name == 'focus':
            assert interrupted and not ops and ended - interrupted < 500
            assert session.cancelled.is_set()
            return
        assert not errors, errors
        switches = [(i, n) for _, i, n in tabs]
        assert switches and switches[0] == (0, 2)
        assert ys
        if name in ('linked', 'paused', 'alternate'):
            assert switches == [(0, 2), (2, 3), (0, 3)] and tabs[1][0] < speech_end, tabs
            assert [op for _, op in ops] == (['new','previous','down'] +
                    ([] if name == 'alternate' else ['more']) + ['stop','nudge-up']), ops
            peak = max(y for _, y in ys)
            assert peak >= 144 and 0 <= ys[-1][1] < peak
            assert abs(peak - ys[-1][1] - 112) <= 2
            assert all(y == peak or y == ys[-1][1] for t, y in ys if t > ops[-2][0]+120)
            assert observations[-1][1].y == ys[-1][1]
            assert any(o.percent and o.percent > 0 for _, o in observations)
        else:
            assert switches == [(0, 2)], tabs
            if name in ('cancel', 'restart'):
                assert interrupted and ended - interrupted < 500
            if name in ('release', 'replace', 'brake'):
                if name == 'brake':
                    assert interrupted and session.cancelled.is_set()
                assert [op for _, op in ops] == (['down', 'stop'] if name == 'replace' else ['down']), ops
                # Chrome can coalesce title changes for a quarter-second.
                # Check the final movement against both the UIA position
                # and the page's independent pixel counter after it settles.
                assert ys[-1][1] > 0 and not any(t > release_ms+350 for t, _ in ys)
                assert ticks and max(ticks) <= release_ms+80
                assert len({o.percent for t,o in observations if t > release_ms+180}) == 1
            else:
                assert not ops and ys == [(ys[0][0], 0)], (ops, ys)
    finally:
        session.cancel()
        finished.set()
        if observer.is_alive():
            observer.join(2)
        browser.close()
        if other:
            other.close()
            app.processEvents()


def main():
    global app, Models, Session
    if sys.argv[1:] == ['launch']:
        from next_launch_check import launch
        launch()
        sys.exit()
    if sys.argv[1:] == ['startup']:
        from next_startup_check import smoke
        smoke()
        sys.exit()
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    if '--vosk' in sys.argv or 'controls' in sys.argv:
        # Explicit historical diagnostics only. Never imported by the host.
        from next_toggle_session import Models, Session
    models = Models(giga='--vosk' not in sys.argv)
    failures = []
    for case in [arg for arg in sys.argv[1:] if arg not in ('--verbose','--vosk')] or DEFAULT:
        try:
            if case == 'controls':
                from next_toggle_check import trial, Names
                names = Names(True)
                for i, example in enumerate(('sound','digest','duplicate','hidden','english')):
                    assert trial(models, names, example, 20261226+i)['passed']
                continue
            check(models, case)
        except Exception:
            import traceback
            traceback.print_exc()
            failures.append(case)
    models.close()
    print('Failed:', failures, flush=True)
    sys.exit(bool(failures))


if __name__ == '__main__':
    from contextlib import nullcontext
    from next_trial import trial_owner
    # Startup and launch exercise the mutex in the actual host.
    with nullcontext() if sys.argv[1:] in (['startup'], ['launch']) else trial_owner():
        main()
