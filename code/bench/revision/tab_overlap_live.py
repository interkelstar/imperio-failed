"""Conditional cost of an overlapping full UIA read. No speech or user profile."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from strip_live import Trace, Window, execute, Action, controller, Changed


def main():
    records=[]
    with controller.trial_owner(),controller.fixture('b', 91046) as target:
        assert target.focused()
        win=Window.active()
        assert (win.pid,win.hwnd)==(target.pid,target.hwnd) and win.browser
        reader=Trace()
        reader.trace=[]
        scene=reader.snapshot(win)
        assert len(scene.tabs)==len(target.order)
        for i in range(32):
            assert target.focused() and scene.window==win
            index=-1 if scene.selected==scene.tabs[0] else 0
            dest=scene.tabs[index]
            assert not dest.selected
            ticket=(i%4 in (1,2))
            reader.trace=[]
            start=time.perf_counter()
            # Simulate one normal concurrent observation, in both arms.
            candidate=reader.snapshot(win)
            checkpoint=time.perf_counter()
            stamps=[]
            def attempt():
                stamps.append(time.perf_counter())
            rec=dict(i=i,ticket=ticket,read=round(1000*(checkpoint-start),1))
            try:
                result=execute(reader,scene,Action('tab',dest),target.focused,target.focused,
                               attempting=attempt,prepared=candidate if ticket else None)
                end=time.perf_counter()
                assert len(stamps)==1 and result.verified and result.scene.selected.uid==dest.uid
                caption=target.caption()
                matched=bool(caption and caption[0]==target.order[index])
                rec.update(match=matched,reads=len(reader.trace),
                           to_attempt=round(1000*(stamps[0]-checkpoint),1),
                           to_post=round(1000*(end-checkpoint),1),total=round(1000*(end-start),1))
                scene=result.scene
            except Changed:
                assert not stamps
                rec.update(match=False,reads=len(reader.trace),refused=True)
                scene=reader.snapshot(win)
            records.append(rec)
            print(json.dumps(rec),flush=True)
    for mode in (False,True):
        accepted=[r for r in records if r['match'] and r['ticket']==mode]
        print(mode,len(accepted),Counter(r['reads'] for r in accepted),
              [median(r[k] for r in accepted) for k in ('read','to_attempt','to_post','total')]
              if accepted else [])
    return all(r['match'] for r in records)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    raise SystemExit(0 if main() else 1)
