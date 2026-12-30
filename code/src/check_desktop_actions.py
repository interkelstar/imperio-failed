"""Observe native effects independently via the title of a local test document."""
from time import sleep, monotonic
import re
from check_desktop_browser import Browser, Access
from desk_actions import execute, Action, Refused


def test(b):
    def title():
        return b.title().split(' · ')[0]
    def y():
        return list(map(int, re.search(r'· (\d+)/(\d+)', b.title()).groups()))
    a = Access()
    initial = a.snapshot(b.window)
    sleep(.2)
    s = a.snapshot(b.window)
    def run(op, row=None, valid=lambda: True, approved=False):
        nonlocal s
        start = monotonic()
        result = execute(a, s, Action(op, row), valid, lambda: b.window.valid(), approved)
        s = result.scene
        sleep(.35)
        print(op, int((s.captured-start)*1000), b.title(), result.detail, flush=True)
        s = a.snapshot(b.window)
    assert len(s.tabs) == len(b.names)
    try:
        run('tab', s.tabs[1], lambda: False)
        raise AssertionError
    except InterruptedError:
        assert title() == b.names[0]
    run('tab', s.tabs[-1])
    assert title() == b.names[-1]
    run('down', s.scrollable)
    assert 0 < y()[0] < y()[1]
    run('bottom', s.scrollable)
    assert y()[0] == y()[1]
    run('up', s.scrollable)
    assert y()[0] < y()[1]
    run('top', s.scrollable)
    assert y()[0] == 0
    run('reveal', next(i for i in s.body if i.name == 'Last entry'))
    assert y()[0] > 0
    run('tab', s.tabs[0])
    assert title() == b.names[0]
    try:
        run('invoke', next(i for i in s.body if i.name == 'Demonstrate'))
        raise AssertionError
    except Refused:
        pass
    run('invoke', next(i for i in s.body if i.name == 'Demonstrate'), approved=True)
    assert any(i.name == '123' for i in s.body)
    run('new')
    assert all(not title().startswith(n) for n in b.names)
    run('tab', s.tabs[0])
    assert title() == b.names[0]


if __name__ == '__main__':
    with Browser() as browser:
        test(browser)
