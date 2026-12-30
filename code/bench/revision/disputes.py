"""Controller-level tests of changed scroll magnitudes, without windows or models."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from threats import WIN, page
from desk_actions import Order, Result
from desk_session import Proposal, Session


def simulate(answers, ops=('down','bottom'), *, change=False, source=True,
              text='Другая величина движения', alternative=None):
    engine = Mock()
    session = Session(WIN, None, lambda:(engine,None))
    session.scene = page(0)
    session._publish(text,True,0,refinement=alternative)
    session.draft = Proposal(session.speech,tuple(map(Order,ops)))
    session.release()
    session.flushed.set()
    calls = iter(answers)
    def judge(*args, **kwargs):
        if change:
            session.cancel()
        return next(calls)
    engine.ask.side_effect = judge
    def apply(action, before, valid):
        assert valid()
        return Result(before)
    def source_check(*args, **kwargs):
        if not source:
            from desk_access import Changed
            raise Changed()
    with patch('desk_session.reported',return_value=False), \
            patch.object(session,'_apply',side_effect=apply) as send, \
            patch.object(session,'_check_source',side_effect=source_check) as source_gate:
        session._decide()
    return [c.args[0].op for c in send.call_args_list],session,source_gate


class Bounds(unittest.TestCase):
    def test_denial_applies_without_a_caution_word(self):
        for direction in [('up','top'),('down','bottom'),('pagedown','down'),
                          ('pageup','top'),('up','pageup'),('bottom','pagedown')]:
            with self.subTest(pair=direction):
                calls, session, _ = simulate(['C'], direction)
                self.assertEqual(calls,[])
                self.assertEqual(session.outcome,'error')

    def test_denial_cannot_be_cleared_by_the_source(self):
        for replies in (['X'], ['A','none'], ['B','several','без изменений'],
                        ['A','one','самый конец документа','YES','CONTROL'],
                        ['B','one','самый конец документа','NO'], ['B','one','немного ниже']):
            with self.subTest(replies=replies):
                calls,_,source = simulate(replies)
                self.assertEqual(calls,[])
                source.assert_not_called()

    def test_both_readings_have_to_agree_on_the_surviving_steps(self):
        pair = ['A','several','без изменений','YES','CONTROL']
        one = ['B','one','самый конец документа','YES','CONTROL']
        other = 'Уточнённая величина движения'
        for first,expected in [(pair,['down','bottom']),(one,['bottom'])]:
            self.assertEqual(simulate(first)[0],expected)
            self.assertEqual(simulate(first*2,alternative=other)[0],expected)
            self.assertEqual(simulate(first+['C'],alternative=other)[0],[])
            self.assertEqual(simulate(first,source=False)[0],[])
        for first,second in ((pair,one),(one,pair)):
            self.assertEqual(simulate(first+second,alternative=other)[0],[])

    def test_two_steps_can_still_disagree_on_both_directions(self):
        pair = ['A','several','без изменений']
        first = 'Вверх немного и затем до начала'
        other = 'Вниз немного и затем до конца'
        self.assertEqual(simulate(pair+['YES','CONTROL']+pair+['NO'],
                                  text=first,alternative=other)[0],[])
        self.assertEqual(simulate(pair+['NO'],text=other)[0],[])

    def test_unrelated_movements_are_unchanged(self):
        for pair in [('up','up'),('down','down'),('down','up'),('up','bottom')]:
            with self.subTest(pair=pair):
                self.assertEqual(simulate([],pair)[0],list(pair))

    def test_no_scope_inheritance_across_more_than_two_movements(self):
        ops=('down','pagedown','bottom')
        self.assertEqual(simulate([],ops)[0],[])

    def test_cancellation_inside_judgment(self):
        self.assertEqual(simulate(['A'],change=True)[0],[])


if __name__=='__main__':
    unittest.main()
