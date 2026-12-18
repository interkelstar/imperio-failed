"""Offscreen rendering, settings and tray-control checks using synthetic status."""
import sys
from pathlib import Path
from PySide6.QtCore import QSettings
from imperio import Panel,QApplication,Home

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
settings=QSettings('.local/design.ini',QSettings.IniFormat)
settings.clear()
panel.model=object()
panel.lang='ru'
home=panel.home=Home(panel,settings)
home.show()
def capture(w,name):
    for _ in range(5): app.processEvents()
    assert w.grab().save('.local/'+name+'.png')
capture(home,'dashboard')
for i,name in ((1,'options'),(2,'guide')):
    home.group.button(i).click()
    capture(home,name)
home.switches[-1].click()
assert panel.top.isChecked()
panel.top.setChecked(False)
assert not home.switches[-1].isChecked()
home.pause.click()
assert panel.paused and not panel.warm_action.isEnabled()
home.pause.click()
assert not panel.paused
home.close()
assert not home.isVisible()
panel.reveal()
assert home.isVisible()
panel.render('Listening','Перейди на вкладку Музыка и покажи список','F8  ·  Отпустите для завершения         Esc  ·  Отмена')
panel.wave.level=.7
capture(panel,'overlay')
assert panel.grab().toImage().pixelColor(0,0).alpha()==0
panel.clear()
assert not panel.wave.timer.isActive()
settings.clear()
print('PASS')
