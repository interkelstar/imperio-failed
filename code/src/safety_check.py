"""Check stale-state rejection and cancellation on a disposable external UI."""
import subprocess,sys,time
from perception import View
from agent import run, navigation_clause, reviewable, quick_target
from reconcile import reconcile

old='Открой папку и включить сетку'
draft='Открой папку и включи сетку'
assert reconcile(old,draft,lambda:draft)==draft
assert reconcile(old,draft,lambda:'Нет, отмена')==''
assert reconcile(old,draft,lambda:'Открой историю и включи сетку')==old
assert reconcile(old,draft,lambda:'Открой папку и выключи сетку')==old
for veto in (old+' нет',old+' 42',draft):
    assert reconcile(veto,draft,None)==veto

assert navigation_clause('Open time line and read',('timeline',))=='open timeline'
assert navigation_clause('Open time line and read',('timeline','time line'))=='open time line'
assert navigation_clause('Switch to tools',standalone=True)=='switch to tools'
assert not navigation_clause('Do not show tools',standalone=True)
assert not navigation_clause('Enable sound',standalone=True)
item=dict(id=1,parent=0,role='TabItem',ops=['SelectionItem'],enabled=True,name='Tools')
assert quick_target(None,'Show tools',[item]) is item
assert not quick_target(None,'Show tools',[item,dict(item,id=2)])
assert not quick_target(None,'Show tools and stop',[item])
assert not quick_target(None,'Show tools',[dict(item,selected=True)])
flag=dict(item,role='CheckBox',ops=['Toggle'],name='Audio',on=1)
assert not quick_target(None,'Enable audio',[flag])
assert quick_target(None,'Disable audio',[flag]) is flag
assert navigation_clause('Перейдите на вкладку окна и покажите список')=='перейди на вкладку окна'
for partial in ('Switch to the', 'Open a', 'Перейди на вкладку'):
    assert not navigation_clause(partial,standalone=True)
assert quick_target(None,'Switch to tab Tools',[item]) is item
assert not quick_target(None,'Switch to tab Tools',[dict(item,role='Button',ops=['Invoke'])])

class Translated:
    class ranker:
        @staticmethod
        def translate(target):
            return 'audio'

assert quick_target(Translated,'Выключи звук',[flag]) is flag
assert not quick_target(Translated,'Выключи звук',[flag,dict(flag,id=2)])
assert not quick_target(Translated,'Включи звук',[flag])
assert not quick_target(Translated,'Выключи звук отбой',[flag])

assert navigation_clause('Открой папку и покажи файлы')=='открой папку'
assert navigation_clause('Open the panel and inspect the first row')=='open the panel'
for phrase in ('Open preferences', 'Show X and stop', 'Open X and actually cancel',
               'Открой папку и нет, отмена', 'Отправь документ и покажи статус'):
    assert not navigation_clause(phrase)
assert not reviewable({'role':'CheckBox','ops':['Toggle']})
assert not reviewable({'role':'Button','ops':['Invoke','Toggle']})
assert reviewable({'role':'TabItem','ops':['SelectionItem'],'selected':False})

class Stub:
    def ask(self,prompt,limit):
        return 'Preferences'

p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
try:
    v=View(int(p.stdout.readline()))
    time.sleep(.6)
    assert v.pid==p.pid and v.valid()
    def change(row):
        other=next(r for r in v.snapshot() if r['name']=='Archive')
        v.act(other)
        time.sleep(.2)
        return True
    rows=v.snapshot()
    stale=next(r for r in rows if r['name']=='Archive')
    current=[True]
    def retract(row):
        current[0]=False
        return True
    assert run(v,Stub(),'Open archive',v.valid,retract,print,
               prepared=('Open archive',rows,stale),complete=lambda wait: current[0])=='Request changed'
    assert rows==v.snapshot()
    assert run(v,Stub(),'No, cancel',v.valid,lambda _:True,print)=='Cancelled'
    for phrase,context in [('Different request',rows),('Test',rows[:-1])]:
        seen=[]
        def decline(row):
            seen.append(row['name'])
            return False
        assert run(v,Stub(),'Test',v.valid,decline,print,prepared=(phrase,context,stale))=='Declined'
        assert seen==['Preferences']
    assert run(v,Stub(),'Test',v.valid,change,print)=='Changed before action'
    assert not any('Toggle' in r['ops'] for r in v.snapshot())
    assert run(v,Stub(),'Test',v.valid,lambda _:False,print)=='Declined'
    assert run(v,Stub(),'Test',lambda:False,lambda _:True,print)=='Cancelled'
    print('PASS')
finally:
    p.terminate()
    p.wait()
