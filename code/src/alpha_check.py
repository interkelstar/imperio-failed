"""Inert release checks. No actual microphone or target application effects."""
import time,threading,sys,json
from dataclasses import replace
from unittest.mock import patch
from PySide6.QtCore import QSettings
from imperio import Panel,QApplication,Home,Session,Model,pool
from preferences import Prefs,read,save,COPILOT,F8
from activation import Keyboard
from health import summary
from commands import system_target
from audio import inputs
import transfer_check as test

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
store=QSettings('.local/qa.ini',QSettings.IniFormat)
store.clear()
store.setValue('mode','vision')
store.setValue('visual',True)
store.setValue('standby',900)
p,note=read(store)
assert not note and p.pixels and p.standby==900
save(store,p)
assert read(QSettings('.local/qa.ini',QSettings.IniFormat))[0]==p
store.setValue('alpha','{"policy":"review"}')
migrated,note=read(store)
assert migrated.policy=='balanced' and note
for invalid in ('{"policy":"direct","toggle":true}','{"policy":"direct","early":false}','{','{"timeout":0}','{"planner":"absent"}','{"continuous":false,"pixels":true}','{"key":27}'):
    store.setValue('alpha',invalid)
    recovered,note=read(store)
    assert note and recovered==Prefs()
store.clear()
print('PASS migration, persistence and invalid policy recovery')
assert system_target('открой калькулятор')[0]=='calculator'
assert not system_target('открой настройки') and not system_target('не открой калькулятор')
k=Keyboard()
p=Prefs()
assert [k.feed(p,F8,x) for x in (True,True,False)]==['press','repeat','release']
assert k.feed(p,27,True)=='cancel'
p=replace(p,key=75,mods=3)
assert [k.feed(p,key,True) for key in (17,18,75)]==['modifier','modifier','press']
assert k.feed(p,75,False)=='release'
k.reset()
k.probe='check'
assert [k.feed(p,x,True) for x in (91,16,COPILOT)]==['modifier','modifier','down']
assert k.feed(p,COPILOT,False)=='up' and k.confirmed
assert k.feed(p,27,True)=='cancel'
print('PASS press, repeat, release, combinations, Copilot sequence and Esc')
panel=Panel(app,True)
panel.model=Model('ru')
panel.lang='ru'
next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
home=panel.home=Home(panel,store)
home.show()
def wait(condition,limit=90):
    end=time.monotonic()+limit
    while not condition():
        app.processEvents()
        time.sleep(.01)
        assert time.monotonic()<end,home.note_label.text()
    app.processEvents()
def apply(p):
    home.populate(p)
    home.commit()
    wait(lambda:not panel.changing)
    assert panel.prefs==p,(panel.prefs,p,home.note_label.text())
    assert read(store)[0]==p
    print('PASS applied',p.planner,p.context,p.final,p.vision,home.note_label.text(),flush=True)

with patch('audio.sd.RawInputStream',side_effect=AssertionError('No real input')):
    apply(replace(Prefs(),key=75,mods=3,toggle=True,cancel=120,early=False,top=True,timeout=45))
    with patch.object(Session,'start'),patch('controller.drive'):
        for code in (17,18,75,75):
            panel.key(code,True)
        s=panel.session
        assert s and not s.stop.is_set() and not s.direct and not s.early_review
        panel.key(75,False)
        assert not s.stop.is_set()
        panel.key(75,True)
        assert s.stop.is_set()
        panel.key(120,True)
        assert s.cancel.is_set()
        panel.reset_input()
        apply(replace(Prefs(),policy='direct'))
        panel.key(F8,True)
        s=panel.session
        assert s and s.early_review and s.direct
        panel.key(F8,False)
        assert s.stop.is_set()
        panel.reset_input()
        assert s.cancel.is_set()
        panel.pause(True)
        panel.key(F8,True)
        assert not panel.session
        panel.pause(False)
    apply(Prefs())
    print('PASS toggle, custom cancellation, hold, suspend reset, pause')
    s=Session(None,None,b'')
    s.mark('partial',words='private content')
    s.mark('secret filename')
    s.goal='secret token'
    raw=summary(s,Prefs(),'private content')
    assert all(x not in raw for x in ('secret','private','token'))
    panel.diag.enable(True)
    panel.diag.report=raw
    panel.diag.enable(False)
    assert not panel.diag.report
    print('PASS sanitized export and reset')
    print('WASAPI inputs',len(inputs()),'default',sum(d for _,_,d in inputs()))
    home.go(1,1)
    with patch('controller.drive',side_effect=AssertionError('No actions')) as drive:
        panel.test_audio(test.audio('ru','Открой калькулятор'))
        wait(lambda:not panel.session)
        assert not drive.called and 'Whisper' in home.test_result.text(),home.test_result.text()
        home.sync()
        home.grab().save('.local/audio-result.png')
        print('PASS inert audio test',home.test_result.text(),flush=True)
    with patch('product.sample',side_effect=RuntimeError('load failure')):
        panel.apply_settings(replace(Prefs(),planner='qwen3.5:0.8b'))
        wait(lambda:not panel.changing)
        wait(lambda:not panel.warming)
        assert panel.prefs==read(store)[0]==Prefs() and pool.model==Prefs().planner and pool.engine
    print('PASS failed load rollback',flush=True)
    if '--models' in sys.argv:
        for p in (replace(Prefs(),planner='qwen3.5:0.8b',context=2048,final='small'),
                  Prefs(),replace(Prefs(),vision='rai'),replace(Prefs(),vision='qwen-vl'),Prefs()):
            apply(p)
    panel.unload()
    assert pool.engine is pool.revision is None
store.clear()
home.close()
print('PASS unload')
