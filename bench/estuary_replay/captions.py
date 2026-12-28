"""Observe visible title projection on disposable, already disclosed synthetic pages."""
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
from time import perf_counter as clock, sleep
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
try:
    from replay import controller, measured, schedule
finally:
    del sys.path[0]


def check():
    h,suite,_ = controller.load()
    from desk_access import Access, Window
    from desk_actions import Action, execute, caption_frame
    from desk_session import Session
    Browser,_ = measured.observer(h,suite)
    reference,_ = schedule(None)
    cases = [key for key, task in suite.TASKS.items() if task.get('rename')]
    with h.c.trial_owner(), tempfile.TemporaryDirectory(prefix='ImperioTitles-') as name, \
            patch.object(h, 'HERE', Path(name)):
        for key in cases:
            emit, hashes = controller.generated(h,suite,key)
            with h.temporary_profile() as root, patch.object(h,'pages',emit), ExitStack() as stack:
                target = Browser(Path(root),'Chrome',suite.seed(key),suite.fixture(key)['site'],
                                 suite.FACT_KEY.get(key))
                stack.callback(target.close)
                assert hashes == reference[key]['html']
                win = Window.active()
                assert win.browser and target.focused() and (win.pid,win.hwnd)==(target.pid,target.hwnd)
                reader = Access()
                dest = suite.TASKS[key]['route'][0]
                pos = target.order.index(dest)
                first,second = h.labels[dest]
                sleep(.8)
                before = reader.snapshot(win)
                assert len(before.tabs) == len(target.order)
                chosen = before.tabs[pos]
                assert not chosen.selected and caption_frame(chosen.name,first)
                result = execute(reader, before, Action('tab',chosen),target.focused,target.focused)
                assert result.verified and result.changed
                origin = result.scene
                seen = set()
                until = clock()+1.45
                scene = origin
                while True:
                    assert target.focused() and scene.window == win and scene.selected.uid == chosen.uid
                    if scene.documents and scene.documents[0].name in (first,second):
                        doc = scene.documents[0]
                        shell = scene.title
                        tab = scene.selected.name
                        # Only lengths, presence of the exact generated title and relationships.
                        frame = caption_frame(tab,doc.name)
                        panes = tuple((n, i.visible, bool(i.ops), i.complete_name, i.name == doc.name,
                                       i.name == shell, i.name == tab, i.name.count(doc.name),
                                       i.contains(doc.center), i.contains(scene.selected.center),
                                       scene.items.index(doc)>n)
                                      for n,i in enumerate(scene.items)
                                      if i.role == 'Pane' and (doc.name in i.name or origin.by_id(i.uid)!=i))
                        value = (doc.name==second, bool(frame), tuple(map(len,frame or ())),
                                 shell.count(doc.name), panes)
                        if value not in seen:
                            print(key, value,flush=True)
                            seen.add(value)
                    if clock() >= until:
                        break
                    sleep(.04)
                    scene = reader.snapshot(win)
                current = target.observe()
                assert current['key']==dest and current['versions'][pos]==1 and current['y']==0
                a,b = Session._named_source(origin),Session._named_source(scene)
                print(key,'first and final',a[0]==first,b[0]==second,'equal',a[1]==b[1],flush=True)


if __name__ == '__main__':
    check()
