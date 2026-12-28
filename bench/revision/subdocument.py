"""Check live UIA evidence boundaries on an owned page with a nested document."""
from pathlib import Path
import json
import sys
import time
from uuid import uuid4

import pywin32_bootstrap
import win32api
import win32event
from desk_access import Access, Refused
from desk_actions import Action, execute


ROOT = Path(sys.executable).resolve().parents[2]
for name in ('desk_access', 'desk_actions'):
    if Path(sys.modules[name].__file__).resolve().parent != ROOT/'src':
        raise RuntimeError('Check must load the subject from its own interpreter')
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def trial():
    token = uuid4().hex[:6]
    source, nearby, distant = ['Field '+part+token for part in ('owner', 'other', 'below')]
    frame = ('<html><title>Inner</title><body><p>'+nearby+'</p>'
             '<div style="height:3000px"></div><p>'+distant+'</p></body></html>')
    body = ('<p>'+source+'</p><iframe style="width:430px;height:210px" srcdoc=\''+frame+'\'>'
            '</iframe><div style="height:3000px"></div>')
    with Browser(['Source '+token], body=[body], force=True) as host:
        access = Access()
        def valid():
            return host.window.pid == host.pid and host.window.valid()

        def read():
            assert valid()
            page = access.snapshot(host.window)
            observations = {item.name:item for item in page.items if item.role=='Text'}
            return page, observations
        until = time.monotonic()+6
        while True:
            page, items = read()
            if all(key in items for key in (source,nearby,distant)) and page.selected:
                break
            if time.monotonic() >= until:
                raise RuntimeError('The fixture did not expose all three passages')
            time.sleep(.075)
        initial = host.title()
        assert initial.startswith('Source '+token) and items[source].visible
        assert items[nearby].visible and not items[distant].visible
        assert 'ScrollItem' in items[distant].ops and len(page.documents) >= 2
        data = dict(root=str(ROOT), documents=len(page.documents))
        for key, name, op in (('inner_visible',nearby,'inspect'),('inner_offscreen',distant,'reveal'),
                              ('outer',source,'inspect')):
            page, items = read()
            expected = items[name]
            assert expected in page.body
            calls = []
            try:
                result = execute(access, page, Action(op,expected), valid, valid,
                                 attempting=lambda: calls.append(op))
            except Refused:
                data[key] = 'refused'
                assert name != source
            else:
                data[key] = 'visible'
                assert name == source and result.verified and not result.changed and result.detail == source
            assert not calls and valid()
            time.sleep(.12)
            after, rows = read()
            assert host.title() == initial and rows[nearby].visible and not rows[distant].visible
            assert page.surface == after.surface
        print(json.dumps(data),flush=True)


if __name__ == '__main__':
    owner = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another input owner')
        trial()
    finally:
        owner.Close()
