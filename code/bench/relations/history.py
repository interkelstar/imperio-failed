"""Only verified movement in the active scope can influence the continuation."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).parents[1]/'revision'))
from threats import page
from desk_actions import Action, Order, Result
from desk_intent import plan, BROWSER, MOVEMENT
from desk_session import Session


def update(s, op, changed=True, verified=True):
    before = page(0)
    tab = op in ('next','previous')
    after = page(1) if tab and changed else before
    action = Action('tab',after.selected) if tab else Action(op,before.documents[0])
    s._remember(before,Order(op),Result(after,changed=changed,verified=verified),action)
    return after


def propose(memory):
    engine = Mock()
    engine.ask.return_value = '["Wait"]'
    history = (Order(memory.last),) if memory.last else ()
    commands = plan(engine,'Synthetic',history,context=BROWSER,location='tab' if memory.tabs else 'none')
    if commands != (Order('wait'),):
        raise AssertionError('Prior interaction supplied permission')
    return engine.ask.call_args.args[0]


class History(unittest.TestCase):
    def setUp(self):
        self.win = page(0).window

    def test_only_a_verified_change_supplies_direction(self):
        for op,description in MOVEMENT.items():
            for changed,verified in ((True,True),(True,False),(False,True)):
                s = Session(self.win,None,None)
                current = update(s,op,changed,verified)
                fresh = Session(self.win,None,None,memory=s.memory)
                fresh._begin_scope(current)
                prompt = propose(fresh.memory)
                self.assertEqual(description in prompt,changed and verified)
                self.assertNotIn(current.title,prompt)

    def test_an_external_navigation_cannot_supply_history(self):
        for op in MOVEMENT:
            s = Session(self.win,None,None)
            update(s,op)
            fresh = Session(self.win,None,None,memory=s.memory)
            fresh._begin_scope(page(2))
            self.assertNotIn('Verified prior result',propose(fresh.memory))

    def test_repeated_noop_loses_its_reference(self):
        s = Session(self.win,None,None)
        update(s,'down')
        s._remember(page(0),Order('repeat'),Result(page(0),changed=False),Action('down'))
        self.assertNotIn('Verified prior result',propose(s.memory))

    def test_expired_history_is_ineligible(self):
        s = Session(self.win,None,None)
        current = update(s,'down')
        s.memory.when -= 60
        fresh = Session(self.win,None,None,memory=s.memory)
        fresh._begin_scope(current)
        self.assertNotIn('Verified prior result',propose(fresh.memory))


if __name__ == '__main__':
    unittest.main()
