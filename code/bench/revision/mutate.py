"""Change an unselected passage on scroll without replacing the selected element."""
from pathlib import Path
import sys
import time
from desk_access import Access, Changed
from desk_actions import Action, execute
import win32api
import win32event

ROOT = Path(sys.executable).resolve().parents[2]
assert Path(sys.modules['desk_actions'].__file__).resolve() == ROOT/'src/desk_actions.py'
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def run(change):
    fact = 'Evening tour starts at six'
    before = 'The map is available at the door'
    corrected = 'Correction for today: evening tour starts at seven'
    content = ('<header id="notice">'+before+'</header><div style="height:3000px"></div><p>'+
               fact+'</p><div style="height:1500px"></div>')
    if change:
        content += """<script>window.addEventListener("scroll",function(){
            document.getElementById("notice").textContent='"""+corrected+"""';
        },{once:true})</script>"""
    with Browser(['Opening times'], body=[content]) as b:
        assert b.window.pid == b.pid and b.window.valid()
        access = Access()
        deadline = time.monotonic()+4
        while time.monotonic() < deadline:
            start = access.snapshot(b.window)
            matches = [i for i in start.body if i.name == fact]
            if len(matches) == 1 and start.selected and start.documents:
                target, = matches
                break
            time.sleep(.04)
        else:
            raise TimeoutError('No initial fixture')
        assert not target.visible and 'ScrollItem' in target.ops
        attempts = []
        refused = False
        try:
            result = execute(access, start, Action('reveal',target), b.window.valid, b.window.valid,
                             attempting=lambda:attempts.append(1))
            assert result.detail == fact
        except Changed:
            refused = True
        time.sleep(.15)
        end = access.snapshot(b.window)
        assert [1] == attempts and end.by_id(target.uid).visible and end.by_id(target.uid).name == fact
        assert (corrected if change else before) in {i.name for i in end.body}
        print('mutation', change, 'withheld', refused, 'target stayed visible', flush=True)
        return refused == change


if __name__ == '__main__':
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Another input owner')
    try:
        print('Runtime', ROOT, flush=True)
        results = [run(flag) for flag in (False,True,True,False)]
        assert all(results)
    finally:
        mutex.Close()
