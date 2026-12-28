"""Only an overlapping tab read can spare work. Real in-process guards, inert providers."""
from dataclasses import replace
from pathlib import Path
from queue import Empty
import sys
from time import monotonic
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from strip_race import Action, Changed, Fixture, START, TARGET, WIN, Window, execute
from desk_session import Session, Speech


class Overlap(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Window,'valid',return_value=True))

    def try_prepared(self,f):
        frame=replace(f.snapshot(WIN,navigation=True),captured=monotonic())
        f.access._latest=frame
        return execute(f.access,START,Action('tab',TARGET),lambda:f.valid,lambda:f.active,
                       issued=f.issued,attempting=lambda:f.events.append('attempt'),prepared=frame)

    def test_prepared_still_compares_both_providers_before_selection(self):
        f=Fixture()
        self.assertTrue(self.try_prepared(f).verified)
        self.assertEqual(len(f.reads),3)
        self.assertEqual(f.events,['issued','compare','attempt','select'])
        f.reads[0].Select.assert_called_once_with()
        f.reads[1].Select.assert_not_called()

    def test_final_read_catches_changes_even_with_a_ticket(self):
        for kind in ('provider','competitor','cancel','title','protected'):
            with self.subTest(kind=kind):
                f=Fixture()
                def change():
                    if kind=='provider':
                        f.same=False
                    elif kind=='competitor':
                        f.live=replace(START,items=(*START.items,replace(TARGET,uid=(6,))))
                    elif kind=='cancel':
                        f.valid=False
                    elif kind=='title':
                        f.live=replace(START,title='different')
                    else:
                        f.live=replace(START,private=True)
                f.observe=change
                with self.assertRaises((Changed,InterruptedError)):
                    self.try_prepared(f)
                self.assertIn('issued',f.events)
                self.assertNotIn('attempt',f.events)
                for el in f.reads:
                    el.Select.assert_not_called()

    def test_stale_unknown_or_unrelated_snapshot_forces_both_reads(self):
        for change in ('age','newer','protected','partial','history','future'):
            with self.subTest(change=change):
                f=Fixture()
                stamp=monotonic()+{'age':-10,'future':10}.get(change,0)
                frame=replace(START,captured=stamp,private=change=='protected',incomplete=change=='partial')
                f.access._latest=replace(frame) if change=='newer' else frame
                action=Action('tab',TARGET,'history' if change=='history' else '')
                self.assertTrue(execute(f.access,START,action,lambda:True,lambda:True,prepared=frame).verified)
                self.assertEqual(len(f.reads),3)

    def exercise(self,mode):
        # Schedule a periodic UIA observation inside the final speech checks.
        f=Fixture()
        state=Mock()
        s=Session(WIN,None,lambda:(state,None))
        s.scene=START
        s.speech=Speech(1,'synthetic',True)
        s._read_ticket=object()
        def observe():
            self.assertIsNotNone(s._checking_tab)
            frame=replace(START,captured=monotonic())
            f.access._latest=frame
            # One complete periodic snapshot, then a controlled end of this
            # event loop without executing any queued effect or model.
            class Boundary(BaseException):
                pass
            with patch.object(f.access,'snapshot',return_value=frame),\
                    patch.object(s.jobs,'get',side_effect=[Empty,Boundary]):
                with self.assertRaises(Boundary):
                    s._apartment(f.access)
            if mode=='replacement':
                s.speech=Speech(2,'other',True)
            return 'A'
        state.ask.side_effect=lambda *a,**kw:observe() if kw.get('attribution') else (
            'A' if mode=='veto' else 'B')
        with patch.object(s,'_submit',side_effect=lambda work,*a:work(f.access)),\
                patch('desk_session.execute') as dispatched:
            if mode in ('replacement','veto'):
                from desk_access import Refused
                with self.assertRaises((InterruptedError,Refused)):
                    s._apply(Action('tab',TARGET),START,lambda:True)
                dispatched.assert_not_called()
            else:
                s._apply(Action('tab',TARGET),START,lambda:True)
                self.assertIs(dispatched.call_args.kwargs['prepared'],f.access._latest)
                # Same exact input has cached votes, but cannot reuse a ticket.
                s._apply(Action('tab',TARGET),START,lambda:True)
                self.assertIsNone(dispatched.call_args.kwargs['prepared'])
            self.assertIsNone(s._checking_tab)
            s.discard()
            self.assertIsNone(s._read_ticket)

    def test_observation_is_single_use_and_never_permission(self):
        for mode in ('overlap','veto','replacement'):
            with self.subTest(mode=mode):
                self.exercise(mode)


if __name__=='__main__':
    unittest.main()
