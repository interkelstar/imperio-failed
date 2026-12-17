"""Check stale-state rejection and cancellation on a disposable external UI."""
import subprocess,sys,time
from perception import View
from agent import run, navigation_clause, reviewable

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
