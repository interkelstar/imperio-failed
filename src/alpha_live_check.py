"""Check the real Live pipeline on an owned target, with no system dispatch."""
import time,sys
from unittest.mock import patch
from PySide6.QtCore import QSettings
from imperio import Panel,Home,QApplication,Model,pool
import transfer_check as test
from preferences import Prefs

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('en')
panel.lang='en'
next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
store=QSettings('.local/review-test.ini',QSettings.IniFormat)
store.clear()
home=panel.home=Home(panel,store)
panel.adopt(Prefs(lang='en',policy='review'))
home.debug.setChecked(True)
home.go(2)
home.show()
app.processEvents()
def wait(condition,timeout=22):
    end=time.monotonic()+timeout
    while not condition():
        app.processEvents()
        time.sleep(.005)
        assert time.monotonic()<end,(panel.stage,panel.message)

with patch('audio.sd.RawInputStream',side_effect=AssertionError('No microphone')),patch.object(panel,'launch') as launch:
    pool.prime()
    p,v=test.start('tabs')
    try:
        def selected():
            assert v.valid() and v.pid==p.pid
            return [r['name'] for r in v.snapshot() if r.get('selected')]
        panel.begin(test.audio('en','Open calendar'))
        wait(lambda:panel.gate is not None)
        assert selected()==['Home'] and panel.text.text()=='Calendar'
        home.sync()
        home.grab().save('.local/diagnostics.png')
        panel.grab().save('.local/review.png')
        panel.confirm.click()
        wait(lambda:panel.stage=='Result')
        assert selected()==['Calendar']
        assert 'verified' in panel.diag.report and 'calendar' not in panel.diag.report.lower()
        print('PASS review-all before and after approval',flush=True)
        panel.clear()
        for accept in (False,True):
            panel.begin(test.audio('en','Open calculator'))
            wait(lambda:panel.gate is not None)
            assert panel.text.text()=='Калькулятор' and not launch.called and v.valid()
            if accept:
                panel.confirm.click()
                wait(lambda:launch.called)
                launch.assert_called_once_with('calculator')
            else:
                panel.key(27,True)
                assert not panel.session and not launch.called
        print('PASS system review, Esc, refreshed approval, intercepted launch',flush=True)
    finally:
        p.terminate()
        p.wait()
        panel.clear()
        pool.release()
        store.clear()
