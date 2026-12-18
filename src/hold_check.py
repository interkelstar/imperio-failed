"""Reject ungrounded, stale or released direct actions without ever opening a gate."""
from types import SimpleNamespace
from unittest.mock import patch
from audio import Session
from live import live
from semantic import review
import threading

for case in ('exact','released','ambiguous','changed','negated','mismatch','cancel'):
    s=Session(None,None,b'')
    s.direct=s.early_review=True
    s.model=SimpleNamespace(lang='en')
    s.prefix_audio=b'audio'
    s.quiet=7
    s.draft='click export' if case!='negated' else 'do not click export'
    s.physical_hold=lambda:case!='released'
    row=dict(id=1,parent=0,role='Button',name='Export',runtime=(1,),ops=['Invoke'],enabled=True)
    rows=[row]
    if case=='ambiguous':
        rows.append(dict(row,id=2,runtime=(2,)))
    stopped=threading.Event()
    def snapshot():
        if case=='cancel':
            s.abort()
        return [dict(row,name='Replacement')] if case=='changed' else list(rows)
    view=SimpleNamespace(private=False,valid=lambda:True)
    watch=SimpleNamespace(state=[1,rows,None],snapshot=snapshot,alive=lambda:not stopped.is_set() and not s.cancel.is_set())
    def report(status,message,gate=None):
        assert gate is None
    def dispatch(v,w,e,valid,mark):
        assert valid() and e.kind=='invoke' and e.row==row
        stopped.set()
        return 'ok'
    def decode(*args,**kwargs):
        return 'click archive' if case=='mismatch' else 'click export'
    timer=threading.Timer(.35,stopped.set)
    timer.start()
    try:
        with patch('live.Watch') as observer,patch('live.perform',side_effect=dispatch) as action,patch('live.pool.speech') as speech:
            observer.return_value.__enter__.return_value=watch
            speech.return_value.decode=decode
            live(s,view,None,report)
            assert action.call_count==int(case=='exact'),case
            assert not review(s,lambda:True,report,'OPEN','Export')
    finally:
        timer.cancel()
print('PASS held control, key-up, duplicates, stale target, veto, disagreement, Esc and no gate')
