"""Independent UIA observation of a synthetic browser form. No input, no models."""
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock, sleep
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def main():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in ([], ['--installed'])
    package = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if sys.argv[1:] else ROOT
    assert Path(sys.executable).resolve() == package/'.local/py/python.exe'
    import desk_access
    from desk_access import Access, U
    assert Path(desk_access.__file__).resolve() == package/'src/desk_access.py'
    spec = spec_from_file_location('fixture', ROOT/'src/check_desktop_browser.py')
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    nonce = uuid4().hex[:12]
    outside = 'Public'+nonce
    inside = 'Draft'+nonce
    content = f"""<p>{outside}</p>
    <div contenteditable="true" role="textbox" aria-label="Synthetic">
        <p><span>{inside}</span></p><button>{inside}Nested</button>
    </div>
    <textarea>{inside}Area</textarea>
    <input value="{inside}Input">""" + ''.join(f'<p>Row {i}</p>' for i in range(32))
    with fixture.Browser(('Isolation '+nonce,), body=[content]) as browser:
        a = Access()
        w = browser.window
        assert w.valid() and (w.hwnd,w.pid)==(browser.hwnd,browser.pid)
        # Compare with the actual flat exclusion. Only this test reads its
        # own synthetic control names using the unfiltered observations.
        root = a.api.ElementFromHandle(w.hwnd)
        deadline = clock()+3
        while clock()<deadline:
            assert w.valid()
            raw = root.FindAllBuildCache(U.TreeScope_Descendants, a.filter, a.cache)
            if any(el.CachedName == outside for el in map(raw.GetElement,range(raw.Length))):
                break
            sleep(.06)
        else:
            raise RuntimeError('No public observation')
        assert w.valid()
        sensitive = {tuple(el.GetCachedPropertyValue(desk_access.PROPS['RuntimeId']))
                     for el in map(raw.GetElement,range(raw.Length))
                     if inside in (el.CachedName or '')}
        print('Flat filter exposed',len(sensitive),'rows')
        assert sensitive, 'The fixture did not expose a draft to the flat query'
        for nav in (False, True):
            times = []
            for _ in range(8):
                started = clock()
                scene = a.snapshot(w,navigation=nav)
                times.append(1000*(clock()-started))
                assert scene.documents and scene.tabs and scene.scrollable
                assert not any(inside in i.name for i in scene.items)
                assert sensitive.isdisjoint(a.refs)
                if not nav:
                    assert outside in {i.name for i in scene.body}
            print('navigation',nav,'median',round(median(times),1),'max',round(max(times),1))
    assert browser.process.poll() is not None and not browser.root.exists()


if __name__ == '__main__':
    main()
