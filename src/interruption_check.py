"""Measure real cancellation and immediate replay without a hidden re-prime."""
import json
import sys
import time
from contextlib import contextmanager
from unittest.mock import patch
from transfer_check import start, audio, cases, Panel, QApplication, Model
from residency import pool
import audioop

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.modes.actions()[0].setChecked(True)
panel.model=Model('en')
clip=audio(*cases[10][1:3])
last=max(j+len(clip[j:j+640]) for j in range(0,len(clip),640) if audioop.rms(clip[j:j+640],2)>100)
tail=round((len(clip)-last)/32)
lease=pool.lease

def trial(mode):
    p,v=start('desk')
    times={'mode':mode}
    def ms():
        return round((time.perf_counter()-t)*1000)
    @contextmanager
    def trace(session=None,**kwargs):
        times.setdefault('leases',[]).append(ms())
        times.setdefault('lease_request',ms())
        with lease(session,**kwargs) as engine:
            times.setdefault('lease_ready',ms())
            times['reused']=engine is original
            yield engine
    try:
        pool.prime()
        original=pool.engine
        t=time.perf_counter()
        if mode=='cold':
            pool.release()
        elif mode!='control':
            panel.begin(clip if mode!='inference' else audio('en','Find the place where books are kept'))
            old=panel.session
            while ms()<15000 and not panel.gate:
                app.processEvents()
                if mode=='inference' and old.engine:
                    time.sleep(.10)
                    assert old.engine is not None
                    break
                time.sleep(.003)
            assert v.valid() and (old.engine if mode=='inference' else panel.gate)
            stop=time.perf_counter()
            if mode!='replace':
                panel.key(27,True)
                times['cancel_ms']=round((time.perf_counter()-stop)*1000,2)
                assert old.cancel.is_set() and not panel.session
            if mode=='pause':
                time.sleep(.4)
        t=time.perf_counter()
        with patch.object(pool,'lease',trace):
            panel.begin(clip)
            s=panel.session
            if mode=='replace':
                assert old.cancel.is_set() and old is not s
            clicks=[]
            while ms()<20000:
                app.processEvents()
                if not v.valid() or panel.session is not s:
                    times.update(ok=False,focus=v.valid(),error=panel.text.text(),total=ms())
                    print(json.dumps(times),flush=True)
                    return
                for field,ready in [('tree',s.observed),('end',s.done.is_set()),('final',s.finished.is_set()),
                                    ('offer',panel.gate),('change','Observed change:' in panel.status.text())]:
                    if ready:
                        times.setdefault(field,ms())
                if panel.gate:
                    assert p.poll() is None and v.valid() and not clicks and panel.text.text()=='Library'
                    clicks.append('Library')
                    panel.confirm.click()
                if 'Result' in panel.status.text():
                    break
                time.sleep(.003)
            times.update(total=ms(),draft=s.draft,goal=s.goal,speculated=s.speculated)
            times['ok']=bool(clicks and 'change' in times and 'Result' in panel.status.text()
                             and panel.text.text().startswith('Observed 1 ') and any(
                r['role']=='Text' and r['name']=='Library' and r['parent']==1 for r in v.snapshot()))
            if 'change' in times:
                times['after_signal']=times['change']-times['end']+tail
            print(json.dumps(times),flush=True)
    finally:
        panel.clear()
        p.terminate()
        p.wait()

for mode in sys.argv[1:] or ['control','review','review']:
    trial(mode)
app.quit()
