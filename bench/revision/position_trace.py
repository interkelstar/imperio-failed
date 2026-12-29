"""Reproduce the early positional visit in isolated Chrome without a speech model.

Supply two growing agreeing tool proposals, then seal with the same
destination and a movement. Observe the actual selected UID, document,
caption, all candidate labels, and the independent final page position.
No test-owned permission to leave this fixture or use other operations.
"""
from pathlib import Path
from dataclasses import fields
import sys
import traceback
from threading import Thread
from time import sleep
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'acceptance'))
import controller
import desk_session as d
from desk_actions import Order
sys.path.append(str(Path(__file__).resolve().parent))
from operand_drift import Direct, wait

signature = d.strip_signature
apply = d.Session._apply
execute = d.execute


def describe_rejection(access, before, action, *args, **kwargs):
    """Keep the original call site before the apartment drops its traceback."""
    try:
        return execute(access, before, action, *args, **kwargs)
    except d.Refused as exc:
        print('Provider rejected', action.op, type(exc).__name__,
              traceback.extract_tb(exc.__traceback__)[-1], flush=True)
        # Inspect only the immutable fixture scene the executor actually
        # used. A fresh call here could miss a transient disagreement.
        tb = exc.__traceback__
        while tb and tb.tb_frame.f_code is not execute.__code__:
            tb = tb.tb_next
        frame = tb.tb_frame.f_locals.get('now') if tb else None
        while tb:
            data = tb.tb_frame.f_locals
            if tb.tb_frame.f_code.co_name == 'recheck_scroll' and 'latest' in data:
                before, frame = data['now'], data['latest']
            tb = tb.tb_next
        if frame is not None and frame.window == before.window:
            def differences(a,b):
                if a is None or b is None:
                    return ['absent']
                return [f.name for f in fields(a) if getattr(a,f.name) != getattr(b,f.name)]
            print('Observed disagreement', dict(
                check=action.value, bodies=before.body == frame.body,
                docs=(len(before.document_ids),len(frame.document_ids)),
                duplicate=before.duplicates == frame.duplicates,
                title=before.title != frame.title, private=before.private != frame.private,
                incomplete=before.incomplete != frame.incomplete,
                tabs=[differences(a,b) for a,b in zip(before.tabs,frame.tabs)],
                counts=[len(before.tabs),len(frame.tabs)],
                document=differences(before.scrollable,frame.scrollable),
                annotation=d.annotation_changed(before,frame)),flush=True)
        raise


def show(label, scene):
    print(label, scene.surface, scene.private, scene.incomplete, flush=True)


def trace(scene):
    show('strip', scene)
    return signature(scene)


class Diagnostic(d.Changed):
    def __init__(self):
        print('Changed', traceback.extract_stack(limit=3)[-2], flush=True)
        super().__init__()


def run(seed, initial, motion):
    with controller.fixture('b', seed) as site:
        win = d.Window.active()
        assert site.focused() and (win.hwnd, win.pid) == (site.hwnd, site.pid)
        def local(session, action, scene, valid):
            assert scene.window == win and site.focused() and action.op in ('tab', motion)
            if action.op == motion:
                evidence = d.evidence_set(scene)
                print('Basis', action.value, dict(
                    receipt=bool(session.arrival), rows=len(evidence),
                    incomplete=sum(not e[3] for e in evidence),
                    anchor=session.anchor == (win,scene.selected.uid,action.item.uid),
                    exact=scene.selected.name == action.item.name,
                    stable=bool(session.arrival and session.arrival[0] == evidence)), flush=True)
            result = apply(session, action, scene, lambda: valid() and site.focused())
            show(action.op, result.scene)
            return result
        s = d.Session(win, None, lambda: (Direct(), None))
        worker = Thread(target=s._observe)
        planner = Thread(target=s._decide)
        worker.start()
        try:
            wait(lambda: s.scene and len(s.scene.tabs)==5 and s.scene.selected and s.scene.scrollable)
            origin = s.scene
            show('start', origin)
            target = site.order[1] if initial=='next' else site.order[-1]
            first = (Order(initial),)
            s._publish('Покажи страницу',False,0)
            prior = d.Proposal(s.speech,first)
            s._publish('Покажи страницу справа',False,0)
            s.draft = d.Proposal(s.speech,first,prior)
            with patch.object(d.Session,'_apply',local), patch.object(d,'strip_signature',trace), \
                    patch.object(d,'execute',describe_rejection), \
                    patch.object(d,'Changed',Diagnostic), patch.object(d,'visit_goal',return_value=d.TRAVEL[motion]), \
                    patch.object(d,'visit_position',return_value=motion,create=True):
                planner.start()
                wait(lambda: s.count==1 and site.caption() and site.caption()[0]==target
                     and s.scene.scrollable and s.scene.documents
                     and s.scene.documents[0].uid!=origin.documents[0].uid)
                sleep(.47)
                assert site.focused() and site.caption()[:2] == (target,0)
                show('settled',s.scene)
                s._publish('Покажи страницу справа и листай вниз.',True,0)
                s.draft = d.Proposal(s.speech, first+(Order(motion),))
                s.release()
                s.flushed.set()
                s.wake.set()
                wait(s.done.is_set)
                sleep(.12)
                key, pos, end = site.caption()
                print(initial,motion,key,pos,end,s.sent,s.count,s.outcome,s.message,flush=True)
                return (s.sent==s.count==2 and key==target and s.outcome=='done'
                        and (pos==end if motion=='bottom' else 0<pos<end))
        finally:
            s.cancel()
            if planner.ident:
                planner.join(4)
                assert not planner.is_alive()
            worker.join(6)
            assert not worker.is_alive()


if __name__ == '__main__':
    with controller.trial_owner():
        checks = [run(524181,'next','bottom'),run(657213,'last','down')]
        raise SystemExit(0 if all(checks) else 1)
