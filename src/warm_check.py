"""Check the real tray warm-up path and eviction without capturing audio or a screen."""
from imperio import Panel,QApplication,Model,pool
import psutil,time
app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('ru')
pool.seconds=12
def spin(until,timeout=45):
    start=time.monotonic()
    while not until():
        app.processEvents()
        if time.monotonic()-start>timeout:
            raise TimeoutError()
        time.sleep(.01)
try:
    host=psutil.Process()
    mib=1048576
    print('before',host.memory_info().rss//mib)
    t=time.monotonic()
    panel.warm_action.trigger()
    spin(lambda:panel.warm_action.isEnabled())
    print('ready ms',round(1000*(time.monotonic()-t)))
    proc=psutil.Process(pool.engine.proc.pid)
    assert not panel.session and pool.revision is not None
    t=time.monotonic()
    def usage():
        return sum(sum(p.cpu_times()[:2]) for p in (host,proc))
    cpu=usage()
    spin(lambda:time.monotonic()-t>=10)
    print('warm host and FLM MiB',host.memory_info().rss//mib,proc.memory_info().rss//mib,'CPU seconds',usage()-cpu)
    spin(lambda:pool.engine is None and not proc.is_running(),6)
    assert pool.revision is None and panel.session is None
    print('unloaded',round(time.monotonic()-t,1),'host MiB',host.memory_info().rss//mib)
finally:
    panel.unload()
