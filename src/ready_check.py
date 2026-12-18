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
    home.close()
    tick()
    assert not home.isVisible() and panel.tray.isVisible()
    panel.reveal()
    tick()
    home.unload.click()
    home.sync()
    assert not pool.engine and home.engine.text()=='Выгружен'
finally:
    panel.unload()
    panel.tray.hide()
    settings.clear()

