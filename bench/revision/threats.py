"""Inert interruption boundaries. No desktop, device, model or real actuator."""
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch

from desk_access import Item, Refused, Scene, Window
from desk_actions import Action, Order, Result, execute
from desk_session import Proposal, Session, Speech, embedded_text, freeze
from desk_windows import operate


WIN = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
LABELS = ('Лес', 'Город', 'Море')


def page(selected):
    tabs = tuple(Item((i,), 'TabItem', name, (90*i, 1, 90*i+85, 32),
                      True, True, frozenset({'SelectionItem'}), selected=i == selected)
                 for i, name in enumerate(LABELS))
    doc = Item((10+selected,), 'Document', LABELS[selected], (1, 40, 750, 680),
               True, True, frozenset({'Scroll'}), scroll=0., view=20.)
    return Scene(WIN, LABELS[selected], (*tabs, doc), 0.)


def followup(*, interrupted=False, drift=False, refined=False, disagreement=False, rival=False,
             confirmed=False, release_midway=False, restored=False):
    # Script only the approved plan, target score and observed browser effects.
    # Exercise the actual early preview, completion bookkeeping and final binding.
    engine = Mock()
    engine.ask.return_value = '3'
    s = Session(WIN, None, lambda: (engine, None))
    s.scene = page(0)
    s.tabs = Mock()
    s.tabs.match.return_value = s.scene.tabs[1]
    request = 'Покажи вкладку Город'
    prior = Proposal(Speech(1, request), (Order('tab'),))
    s.speech = Speech(2, request+' и')
    s.draft = Proposal(s.speech, prior.orders, prior)
    effects = []

    def apply(action, before, valid):
        if not valid():
            raise InterruptedError
        if action.op == 'tab':
            target = action.item.uid[0]
            effects.append(('tab', target))
            s.scene = page(target)
            return Result(s.scene)
        if action.op == 'down':
            effects.append(('down', before.selected.uid[0]))
            doc = replace(before.documents[0], scroll=10.)
            s.scene = replace(before, items=(*before.tabs, doc))
            return Result(s.scene)
        raise AssertionError('Unexpected effect')

    def report(event, data):
        if event != 'observed' or len(effects) != 1:
            return
        if drift:
            # A newly active tab in this same HWND arrives in the next UIA snapshot.
            s.scene = page(2)
        if rival:
            current = s.scene
            s.scene = replace(current, items=(replace(current.tabs[0],name='Другой город'), *current.items[1:]))
        correction = ' стоп, теперь вкладку Море и' if interrupted else ''
        alternative = 'Покажи вкладку Море и прокрути вниз' if refined else None
        if restored:
            s._publish('Something else', False, 0)
            s._publish(request+' и', True, 0)
            ops = ('tab',)
        else:
            s._publish(request+' и'+correction+' прокрути вниз', True, 0, refinement=alternative)
            ops = ('stop', 'tab', 'down') if interrupted else ('tab', 'down')
        s.draft = Proposal(s.speech, tuple(map(Order, ops)))
        # A non-correction still refers to the same initial destination.
        engine.ask.return_value = '3' if interrupted else '2'
        if release_midway:
            # The recognizer sealed a sentence before release. Losing the
            # handoff during the second binding must not forget the first.
            votes = iter(('3', '3', None, '1', '1', '1', '1'))
            def choose(*args, **kwargs):
                reply = next(votes)
                if reply is None:
                    s.release()
                    s.flushed.set()
                    raise InterruptedError
                return reply
            engine.ask.side_effect = choose
            return
        if disagreement:
            # The correction binds the third item on the original strip.
            # A second lookup on the new selection now proposes the first.
            # Each sees the same choice again in reverse order.
            engine.ask.side_effect = ['3', '3', '1', '1']
        elif confirmed:
            engine.ask.side_effect = ['3', '3', '3', '3', '3']
        s.release()
        s.flushed.set()

    s._apply, s.report = apply, report
    with patch('desk_session.corroborate', return_value=True), patch('desk_session.reported', return_value=False), \
            patch('desk_session.visit_goal', return_value='partial'):
        s.wake.set()
        s._decide()
    return effects, s.outcome


class Boundaries(unittest.TestCase):
    def test_veto_identity_survives_punctuation_and_reordering(self):
        self.assertTrue(embedded_text('Напиши: открой вторую вкладку'))
        self.assertTrue(freeze('Не-листай вниз'))
        s = Session(WIN,None,None)
        s._publish('Не листай вверх, листай вниз.',True,0,
                   refinement='Листай вверх, не листай вниз.')
        self.assertTrue(s.speech.lost_guard)

    def test_right_context_cannot_erase_a_veto(self):
        s = Session(WIN,None,None)
        s._publish('Прокрути ниже',True,0,padding=('Прокрути ниже нет','Прокрути ниже'))
        self.assertTrue(s.speech.lost_guard)

    def test_release_drain_cannot_erase_a_veto_before_sealing(self):
        s = Session(WIN,None,None)
        s._publish('Нет, открой не',False,0)
        s.release()
        s._publish('Нет, открой непрочитанное',False,0)
        self.assertTrue(s.speech.lost_guard)
        s._publish('Нет, открой непрочитанное.',True,0)
        self.assertTrue(s.speech.lost_guard)

    def test_revised_acoustics_cannot_repeat_an_effect(self):
        self.assertEqual(followup(refined=True),([('tab',1)],'error'))

    def test_second_reading_cannot_override_a_constraint(self):
        for primary, other in (('Хочу остаться','Не хочу остаться'),
                               ('Не трогай','Трогай'), ('Не сейчас нет','Сейчас нет'),
                               ('Можно открыть?', 'Можно открыть.'),('Только сюда', '')):
            with self.subTest(primary=primary):
                s = Session(WIN, None, lambda: (Mock(),None))
                s.scene = page(0)
                s._publish(primary,True,0,refinement=other)
                self.assertTrue(s.speech.lost_guard)
                s.release()
                s.flushed.set()
                with patch.object(s,'_apply') as act:
                    s._decide()
                act.assert_not_called()
                self.assertEqual(s.outcome,'error')

    def test_second_reading_rebinds_and_preserves_quote_evidence(self):
        s = Session(WIN,None,None)
        s._publish('Покажи «запись».',False,0)
        original = s.speech
        s._publish('Покажи «запись».',True,0,refinement='Покажи записку.')
        self.assertNotEqual(original.key,s.speech.key)
        self.assertTrue(s.speech.revised and s.speech.quoted and not s.speech.lost_guard)
        self.assertEqual(s.speech.words,'Покажи записку.')
        self.assertEqual(s.speech.formed,len(s.speech.words))
        s.discard()
        self.assertEqual(s.speech,Speech())

    def test_punctuation_alone_cannot_create_a_second_witness(self):
        s = Session(WIN,None,None)
        s._publish('Только здесь',False,0)
        original = s.speech
        s._publish('Только здесь.',True,0,refinement='только здесь')
        self.assertEqual(original.key,s.speech.key)
        self.assertFalse(s.speech.revised)

    def test_finalization_cannot_silently_remove_a_pending_veto(self):
        for lost, final in (('Подпись не','Подпись невидима.'),
                            ('В соседнее окно нет','В соседнее окно.'),
                            ('Подожди','Подождите здесь.')):
            with self.subTest(lost=lost):
                s = Session(WIN, None, lambda: (Mock(),None))
                s.scene = page(0)
                s.release()
                s._publish(lost,False,0)
                s._publish(final,True,0)
                orders = (Order('next'),)
                s.draft = Proposal(s.speech,orders,Proposal(Speech(1,'Earlier'),orders))
                s.flushed.set()
                with patch.object(s,'_apply',return_value=Result(page(1))) as apply:
                    s._preview(s.draft,s.speech,[])
                    s._decide()
                apply.assert_not_called()
                self.assertEqual(s.outcome,'error')

    def test_a_partial_word_can_settle_before_the_flush(self):
        s = Session(WIN, None, lambda: (None,None))
        s.scene = page(0)
        s._publish('Покажи не',False,0)
        s._publish('Покажи непрочитанное справа',False,0)
        s._publish('Покажи непрочитанное справа.',True,0)
        s.draft = Proposal(s.speech,(Order('next'),))
        s.release()
        s.flushed.set()
        with patch.object(s,'_apply',return_value=Result(page(1))) as apply:
            s._decide()
        apply.assert_called_once()

    def test_implicit_source_does_not_bypass_the_expanded_plan_check(self):
        s = Session(WIN, None, lambda: (Mock(),None))
        s.scene = page(0)
        s._publish('Сведения из указанного источника',True,0)
        s.draft = Proposal(s.speech,(Order('find'),))
        s.release()
        s.flushed.set()
        with patch('desk_session.research_scope',return_value=True), \
                patch('desk_session.corroborate',return_value=False), \
                patch('desk_session.ground',side_effect=Refused('Unexpected binding')) as bind:
            s._decide()
        bind.assert_not_called()
        self.assertEqual(s.outcome,'error')

    def test_returning_to_the_same_words_does_not_restore_an_early_operand(self):
        s = Session(WIN, None, lambda: (None, None))
        s.scene = page(1)
        steps = (Order('tab'), Order('down'))
        words = 'Show the requested page and move down'
        anchor = Speech(2, words)
        for renewed in (Speech(7,words), Speech(2,words,epoch=1)):
            s.speech = renewed
            s.epoch = renewed.epoch
            prior = replace(renewed,revision=1,words='Show the requested page')
            s.draft = Proposal(renewed,steps,Proposal(prior,steps))
            with patch.object(s,'_apply') as act:
                s._preview(s.draft,renewed,[steps[0]],(page(0),page(0).tabs[1],anchor))
                act.assert_not_called()

    def test_normal_continuation(self):
        self.assertEqual(followup(), ([('tab', 1), ('down', 1)], 'done'))

    def test_return_to_same_words_must_rebind_the_named_tab(self):
        with patch('desk_session.ground', side_effect=Refused('Unknown target')) as resolve:
            self.assertEqual(followup(restored=True), ([('tab', 1)], 'error'))
        resolve.assert_called_once()
        self.assertEqual(resolve.call_args.args[5], page(0))

    def test_stop_with_new_operand_never_scrolls_rejected_tab(self):
        effects, outcome = followup(interrupted=True)
        self.assertIn((effects, outcome), [
            ([('tab', 1), ('tab', 2), ('down', 2)], 'done'),
            ([('tab', 1)], 'error')])

    def test_unrelated_switch_in_same_hwnd_revokes_continuation(self):
        self.assertEqual(followup(drift=True), ([('tab', 1)], 'error'))

    def test_corrected_identity_survives_a_second_resolution(self):
        self.assertEqual(followup(interrupted=True, disagreement=True), ([('tab', 1)], 'error'))
        with patch('desk_session.tail_conflict', return_value=False) as veto:
            self.assertEqual(followup(interrupted=True, confirmed=True),
                             ([('tab', 1), ('tab', 2), ('down', 2)], 'done'))
            veto.assert_called_once()

    def test_changed_competitor_after_early_selection_blocks_the_tail(self):
        self.assertEqual(followup(rival=True), ([('tab', 1)], 'error'))

    def test_release_during_rebinding_does_not_forget_a_correction(self):
        self.assertEqual(followup(interrupted=True, release_midway=True), ([('tab', 1)], 'error'))

    def test_reordered_neighbour_blocks_preview_scroll(self):
        s = Session(WIN, None, lambda: (Mock(), None))
        origin, target = page(0), page(1)
        a,b,c,doc = target.items
        s.scene = replace(target, items=(a,replace(c,box=b.box),replace(b,box=c.box),doc))
        self.assertEqual([t.uid for t in s.scene.tabs], [(0,), (2,), (1,)])
        s.speech = Speech(2, 'Перейди на соседнюю вкладку и прокрути вниз')
        ops = Order('next'), Order('down')
        s.draft = Proposal(s.speech, ops, Proposal(Speech(1, 'Перейди на соседнюю вкладку'),ops))
        s._apply = Mock(return_value=Result(s.scene))
        with patch('desk_session.visit_goal', return_value='partial'):
            try:
                s._preview(s.draft, s.speech, [ops[0]], (origin, origin.tabs[1], s.speech))
            except Refused:
                pass
        s._apply.assert_not_called()

    def test_foreground_loss_during_shortcut_preparation(self):
        scene, access = page(0), Mock()
        access.snapshot.return_value = scene
        with patch.object(Window, 'valid', return_value=True) as owned, patch('desk_actions.user') as user:
            def sample(key):
                if key == 84:
                    owned.return_value = False
                return 0
            user.GetAsyncKeyState.side_effect = sample
            user.SendInput.return_value = 4
            with self.assertRaises((Refused, InterruptedError)):
                execute(access, scene, Action('new'), lambda: True, lambda: True)
            user.SendInput.assert_not_called()

    def test_target_title_change_during_switch(self):
        source = page(0)
        dest = Window(6, 8, 'fixture.exe', 'Fixture')
        changed = Scene(dest, 'Another document', (), 0.)
        action = Action('switch', value='Expected document', window=dest)
        with patch.object(Window, 'valid', return_value=True), patch.object(Window, 'identify', return_value=dest), \
                patch('desk_windows.inventory', return_value=[(dest, action.value)]), \
                patch('desk_windows.win32api') as api, \
                patch('desk_windows.win32gui') as gui, patch('desk_windows.user') as user, \
                patch('desk_windows.sleep'):
            api.MonitorFromWindow.return_value = 7
            api.GetMonitorInfo.return_value = {'Device':'fixture', 'Monitor':(0,0,500,500), 'Work':(0,0,500,450)}
            gui.GetWindowPlacement.return_value = 0,1,(0,0),(0,0),(10,10,150,350)
            user.GetDpiForWindow.return_value = 96
            user.IsZoomed.return_value = False
            gui.IsIconic.return_value = False
            user.GetForegroundWindow.return_value = dest.hwnd
            for stage in ('before', 'after'):
                with self.subTest(stage=stage):
                    user.SetForegroundWindow.reset_mock()
                    access, issued = Mock(), Mock()
                    access.snapshot.return_value = changed
                    def title(hwnd):
                        if hwnd == WIN.hwnd:
                            return source.title
                        signal = issued if stage == 'before' else access.snapshot
                        return changed.title if signal.called else action.value
                    gui.GetWindowText.side_effect = title
                    with self.assertRaises(Refused):
                        operate(access, source, action, lambda: True, lambda: True, None, issued)
                    if stage == 'before':
                        user.SetForegroundWindow.assert_not_called()


if __name__ == '__main__':
    unittest.main()
