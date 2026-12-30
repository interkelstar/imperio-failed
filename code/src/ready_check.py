"""Check real local startup, native tray wiring and readiness without microphone input."""
import time
start=time.perf_counter()
from imperio import Panel,QApplication,pool
from PySide6.QtCore import QSettings
from unittest.mock import patch
settings=QSettings('.local/startup-test.ini',QSettings.IniFormat)
settings.clear()
settings.setValue('mode','live')
app=QApplication([])
app.setQuitOnLastWindowClosed(False)
with patch('surface.QSettings',return_value=settings) as factory:
    factory.IniFormat=QSettings.IniFormat
    panel=Panel(app)
home=panel.home
def tick():
    app.processEvents()
    assert not panel.session
    assert time.perf_counter()-start<70
    time.sleep(.01)
try:
    while not panel.model:
        tick()
    print('speech_ms',round((time.perf_counter()-start)*1000))
    while panel.warming or not pool.engine:
        tick()
    home.sync()
    print('ready_ms',round((time.perf_counter()-start)*1000),home.head.text(),home.mic.text(),home.size(),app.primaryScreen().availableGeometry())
    assert home.head.text()=='Готов к работе' and home.mic.text()=='Выключен'
    assert home.grab().save('.local/ready.png')
    import psutil
    from health import memory
    print('lock',pool.engine.npu_lock,'memory_MiB',memory(),'dpi',home.devicePixelRatioF(),flush=True)
    t=time.perf_counter()
    panel.prime()
    while panel.warming:
        tick()
    print('warm_ms',round((time.perf_counter()-t)*1000),flush=True)
    home.close()
    tick()
    assert not home.isVisible() and panel.tray.isVisible()
    procs=[psutil.Process(),psutil.Process(pool.engine.proc.pid)]
    for proc in procs:
        proc.cpu_percent()
    idle=time.monotonic()
    while time.monotonic()-idle<10:
        tick()
    print('idle_cpu_one_core', [proc.cpu_percent() for proc in procs],
          'rss_MiB',[round(proc.memory_info().rss/2**20) for proc in procs],
          'external_connections',sum(bool(x.raddr) and x.raddr.ip not in ('127.0.0.1','::1')
                                     for x in procs[-1].net_connections('tcp')),flush=True)
    panel.reveal()
    tick()
    home.unload.click()
    home.sync()
    assert not pool.engine and home.engine.text()=='Выгружен'
finally:
    panel.unload()
    panel.tray.hide()
    settings.clear()
