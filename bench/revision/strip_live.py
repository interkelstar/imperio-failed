"""Quick successive selections on an owned Chrome strip. No speech or system keys."""
from dataclasses import fields
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'acceptance'))
import controller
from desk_actions import execute, Action
from desk_access import Access, Window, Changed


class Trace(Access):
    def snapshot(self,*args,**kwargs):
        scene=super().snapshot(*args,**kwargs)
        self.trace.append(scene)
        return scene


def run():
    passed = 0
    with controller.trial_owner(),controller.fixture('b', 16549) as target:
        assert target.focused()
        win=Window.active()
        assert (win.pid,win.hwnd)==(target.pid,target.hwnd) and win.browser
        scope=Trace()
        scope.trace=[]
        time.sleep(.65)
        scene=scope.snapshot(win)
        assert len(scene.tabs)==len(target.order)
        for n in range(32):
            assert target.focused() and scene.window == win
            index = -1 if scene.selected==scene.tabs[0] else 0
            dest = scene.tabs[index]
            scope.trace=[]
            start=time.perf_counter()
            try:
                result=execute(scope,scene,Action('tab',dest),target.focused,target.focused)
                elapsed=round(1000*(time.perf_counter()-start))
                assert result.verified and result.scene.selected.uid==dest.uid
                caption=target.caption()
                matched=bool(caption and caption[0]==target.order[index])
                print(n,'ok',elapsed,result.scene.surface[-1]==scene.surface[-1],len(scope.trace),matched)
                passed+=matched
                scene=result.scene
            except Changed:
                print(n,'refused',len(scope.trace))
                for a,b in zip([scene,*scope.trace],scope.trace):
                    print('delta',[i for i in range(4) if a.surface[i]!=b.surface[i]],
                          [[f.name for f in fields(left) if getattr(left,f.name)!=getattr(right,f.name)]
                           for left,right in zip(a.tabs,b.tabs)])
                time.sleep(.12)
                scene=scope.snapshot(win)
    print('Independent captions',passed,'of 32')
    return passed==32


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    raise SystemExit(0 if run() else 1)
