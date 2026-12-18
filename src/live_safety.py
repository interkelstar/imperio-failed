"""Deterministic policy and concurrency checks. No target application or hardware needed."""
from types import SimpleNamespace

from unittest.mock import patch
from live import intent,live,target,native
from audio import Session

assert intent('Открой настройки Bluetooth, хотя нет, лучше настройки звука')==('открой настройки звука',True)
assert intent('Open settings, actually open sound')==('open sound',True)
for s in ('No, open payments','Open settings no cancel','Open file instead delete everything',
          'Не открывай меню','Открой меню нет не включай звук','Open settings actually open notes no cancel'):
    assert not intent(s)[0] or not target(intent(s)[0])
assert not target('delete all messages')
assert not target('do not open files')

class View:
    private=False
    def __init__(self):
        self.rows=[dict(id=1,parent=0,role='Button',name='Read',enabled=True,ops=['Invoke'])]
    def snapshot(self):
        return list(self.rows)
    def valid(self):
        return True
    def act(self,item):
        raise AssertionError('Disallowed dispatch')

def run(kind):
    view=View()
    assert not native(view,view.rows,'read')
    state=[1,view.rows,None]
    s=Session(None,None,b'')
    s.goal=s.beam_final=s.stream_final='Show Read'
    s.finished.set()
    watch=SimpleNamespace(state=state,snapshot=view.snapshot,alive=lambda:not s.cancel.is_set())
    gates=[]
    def report(status,message,gate=None):
        if gate:
            gates.append(message)
            if kind=='esc':
                s.abort()
            elif kind=='change':
                state[0]+=1
            elif kind=='new_speech':
                s.transcript_revision+=1
            elif kind=='snapshot':
                view.rows=[]
            gate.set()
    def lookup(engine,text,rows):
        if kind=='inference':
            state[0]+=1
            s.abort()
        return rows[0]
    with patch('live.Watch') as watcher,patch('live.first_step',lookup):
        watcher.return_value.__enter__.return_value=watch
        result=live(s,view,None,report)
    if kind=='inference':
        assert not gates and any(e['event']=='stale_plan' for e in s.trace)
    else:
        assert gates==['Read'] and result in ('Review expired','Changed before action')

for kind in ('inference','change','esc','new_speech','snapshot'):
    run(kind)
print('PASS vetoes, corrections, button policy, late inference, stale approvals and cancellation')
