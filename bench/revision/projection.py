"""Simulate the browser speech producer without models, real UI or devices."""
import unittest
from unittest.mock import Mock, patch

from desk_access import Scene, Window
from desk_actions import Order
from desk_session import Session
from desk_intent import PRIME, SCOPE_PRIME


WIN = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')


class Projection(unittest.TestCase):
    def trial(self, phrases, responses):
        session = Session(WIN, None, lambda: (engine, None))
        session.scene = Scene(WIN, 'Inert', (), 0.)
        session.intent = Mock()
        snapshots, calls = [], []
        engine = Mock()
        def step(timeout):
            snapshots.append(session.draft)
            if len(snapshots)>len(phrases):
                session.cancel()
                return
            i = len(snapshots)-1
            session._publish(phrases[i], i == len(phrases)-1, 0)
        session.intent.wait.side_effect = step
        def ask(prompt, limit, *, prefix, grammar, current, on_token, slot=0):
            self.assertTrue(current())
            self.assertTrue(prompt.startswith(SCOPE_PRIME if slot == 2 else PRIME))
            name = responses[len(calls)]
            calls.append(slot)
            on_token(prefix+name)
            self.assertEqual(slot, 0, 'Scope projection must release inference on first tool')
            on_token('"]')
            return prefix+name+'"]'
        engine.ask.side_effect = ask
        with patch.object(session,'_apply') as execute:
            session._infer()
            execute.assert_not_called()
        return calls, snapshots[1:]

    def test_only_a_provisional_tab_then_force_primary_on_release(self):
        calls, states = self.trial(['Alpha','Alpha beta','Alpha beta gamma','Alpha beta gamma.'],
                                   ['OpenApp','OpenExistingTab','OpenExistingTab','Wait'])
        self.assertEqual(calls, [0,2,2,0])
        self.assertTrue(states[0].complete)
        self.assertEqual(states[1].orders, (Order('tab'),))
        self.assertFalse(states[2].complete)
        self.assertEqual(states[2].prior.source, states[1].source)
        self.assertEqual(states[3].orders, (Order('wait'),))
        self.assertTrue(states[3].complete and states[3].source.sealed)

    def test_no_projected_authority_on_unrelated_tool(self):
        for external in ('ScrollDown','LaunchProgram','Wait','CreateBlankTab'):
            calls, states = self.trial(['Alpha','Alpha beta','Alpha beta gamma'],
                                       ['NewTab',external,'Wait'])
            self.assertEqual(calls, [0,2,0])
            self.assertIs(states[0], states[1])
            self.assertIsNone(states[2].prior)

    def test_replacement_does_not_inherit_the_scope_schedule(self):
        for text in ('Beta two','Alpha нет','Alpha «word»'):
            calls, states = self.trial(['Alpha',text,'Replacement'],
                                       ['SwitchWindow','Wait','Wait'])
            self.assertEqual(calls, [0,0,0])
            self.assertTrue(all(s.complete for s in states))


if __name__ == '__main__':
    unittest.main()
