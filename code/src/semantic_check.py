"""Policy and scheduling regressions with no Windows dispatch."""
import threading,time
from types import SimpleNamespace
from unittest.mock import patch
from audio import Session
from live import revision_request
from semantic import Speculation,confirmed,operation

s=Session(None,None,b'')
def change(text):
    s.stream_final=s.beam_final=s.goal=text
    return bool(revision_request(s))

assert change('Зайди в параметры хотя нет лучше покажи сведения')
for text in ['нет выключи звук','open control actually do not open it','wait actually enable it',
             'включи свет хотя нет лучше не надо','открой меню хотя нет стоп']:
    assert not change(text)
s.stream_final='открой меню хотя нет лучше открой почту'
assert not revision_request(s)
el=dict(id=2,name='Folder',role='ListItem',selected=False,ops=['Invoke','SelectionItem','Toggle'])
assert operation('SELECT',el)=='SelectionItem'
assert not operation('OPEN',el)
assert not confirmed([el],[dict(el,selected=False,on=1)],el,'SelectionItem')
assert confirmed([el],[dict(el,selected=True)],el,'SelectionItem')
assert not confirmed([el],[dict(el,box=[0,0,9,9])],el,'Invoke')
# Equal draft/final can share a result. A new UI version never consumes it.
entered=threading.Event()
release=threading.Event()
def slow(*args):
    entered.set()
    release.wait(2)
    return 'NONE',None
with patch('semantic.decide',slow):
    plan=Speculation(s,None)
    slot=plan.request('find my choice',1,[],[],True)
    assert entered.wait(1)
    assert plan.request('Find my choice!',1,[],[]) is slot
    assert not plan.request('something else',2,[],[])
    release.set()
    assert slot[1].wait(1)
    next_slot=plan.request('find my choice',2,[],[])
    assert next_slot!=slot and next_slot[1].wait(1)
    assert any(e['event']=='stale_plan' for e in s.trace)
    release.clear()
    late=plan.request('open a thing',2,[],[])
    s.abort()
    release.set()
    assert late[1].wait(1) and not late[2]
print('PASS proposed operation boundaries, revisions, inference reuse, backpressure and late cancellation')

from focus import transition
import time,psutil
s=Session(None,None,b'')
s.bridge=(1,100,{1,2},time.monotonic()+2)
s.bridge_started=time.time()
with patch('focus.owner',side_effect=lambda h:100 if h in (1,2,3) else 200), \
        patch('win32gui.GetWindow',return_value=1),patch('psutil.Process') as proc:
    assert not transition(s,2)
    assert transition(s,3)
    proc.return_value.ppid.return_value=999
    proc.return_value.create_time.return_value=time.time()
    assert not transition(s,4)
    proc.return_value.ppid.return_value=100
    proc.return_value.create_time.return_value=s.bridge_started-1
    assert not transition(s,4)
    proc.return_value.create_time.return_value=time.time()
    assert transition(s,4)
    s.abort()
    assert not transition(s,3)
print('PASS pre-existing, owned, unrelated, pre-existing child and cancelled windows')
