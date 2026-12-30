"""Reproduce interruptions with inert values, fake providers and no capture devices."""
from dataclasses import replace
from queue import Empty
import sys
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from desk_access import Item, Scene, Window
from desk_actions import Action, Order, Result, execute
import desk_resident
from desk_session import Proposal, Session, Speech


WINDOW = Window(3, 5, 'fixture.exe', 'Fixture')
TABS = tuple(Item((i,), 'TabItem', name, (90*i, 0, 90*i+80, 20), True, True,
                  frozenset({'SelectionItem'}), selected=i == 0)
             for i, name in enumerate(('Home', 'North', 'East')))
SCENE = Scene(WINDOW, 'Fixture', TABS, 0.)
PACKET = b'\x00\x04'*640


def select(uid):
    return replace(SCENE, items=tuple(replace(t, selected=t.uid == uid) for t in TABS))


def seal(session, words, proposal):
    session._publish(words, True, session.epoch)
    session.draft = Proposal(session.speech, proposal)
    session.release()
    session.flushed.set()


class Effects(unittest.TestCase):
    def test_long_document_does_not_inflate_a_relative_step(self):
        from desk_actions import scroll_at
        view = 100*600/(2_000_000+600)
        item = replace(TABS[0], role='Pane', scroll=45., view=view, box=(0,0,500,600),
                       ops=frozenset({'Scroll'}))
        for op, pixels in (('down',264),('pagedown',510),('up',-264),('pageup',-510)):
            self.assertAlmostEqual((scroll_at(item, op)-item.scroll)*20_000, pixels)

    def test_endpoint_requires_a_real_change_and_a_reached_edge(self):
        from desk_access import Refused
        for op in ('bottom', 'top'):
            def at(distance):
                return 100-distance if op=='bottom' else distance
            for start,end,expected in ((.05,.05,False),(.05,.01,False),(.05,0.,True),
                                       (.0008,.0008,False),(.0008,0.,True)):
                with self.subTest(op=op,start=start,end=end):
                    item = replace(TABS[0], role='Pane', scroll=at(start), view=.03,
                                   box=(0,0,500,600), ops=frozenset({'Scroll'}))
                    scene = replace(SCENE, items=(item,))
                    access = Mock()
                    access.pattern.return_value.CurrentVerticalScrollPercent = item.scroll
                    access.snapshot.side_effect = (scene, scene, replace(scene, items=(replace(item,scroll=at(end)),)))
                    with patch.object(Window,'valid',return_value=True), \
                            patch('desk_actions.monotonic', side_effect=(0.,2.)):
                        try:
                            result = execute(access, scene, Action(op,item), lambda:True, lambda:True)
                            ok = result.verified and result.changed
                        except Refused:
                            ok = False
                    self.assertEqual(ok, expected)
                    access.pattern.return_value.SetScrollPercent.assert_called_once()

    def test_tab_return_cannot_substitute_window_history(self):
        from desk_ground import Memory, ground
        from desk_access import Refused
        from desk_intent import sequence
        other = replace(WINDOW, hwnd=7)
        history = Memory(previous=other, window=WINDOW)
        engine = Mock()
        engine.ask.return_value = 'B'
        plan = sequence(engine, 'Return', (Order('first'), Order('previous')), lambda: True)
        history.remember(SCENE, plan[0], Result(SCENE, changed=False), Action('tab', TABS[0]))
        with patch('desk_ground.inventory', return_value=[(other, 'Other')]):
            with self.assertRaises(Refused):
                ground(engine, None, lambda: True, 'Return', plan[1], SCENE, history,
                       commands=plan, index=1)
            self.assertEqual(ground(engine, None, lambda: True, 'Return', Order('back'),
                                    SCENE, history).window, other)
        history.tabs = (TABS[1].uid,)
        self.assertEqual(ground(engine, None, lambda: True, 'Return', plan[1], SCENE,
                                history, commands=plan, index=1).item, TABS[1])

    def test_withdrawn_tab_cannot_reinterpret_relative_navigation(self):
        s = Session(WINDOW, None, lambda: (Mock(), None))
        s.scene = select(TABS[1].uid)
        seal(s, 'Correction', (Order('first'), Order('stop'), Order('previous')))
        with patch('desk_session.sequence', side_effect=lambda e,w,ops,c: ops) as resolve, \
                patch('desk_session.corroborate', return_value=True), \
                patch.object(s, '_apply', return_value=Result(SCENE)):
            s._decide()
        self.assertEqual(resolve.call_args.args[2], (Order('previous'),))

    def test_question_after_interruption_cannot_infer_a_tab_change(self):
        win = replace(WINDOW, app='chrome.exe', kind='Chrome_WidgetWin_1')
        s = Session(win, None, lambda: (Mock(), None))
        s.scene = replace(SCENE, window=win)
        seal(s, 'Correction?', (Order('stop'), Order('read')))
        with patch('desk_session.corroborate', return_value=True), \
                patch('desk_session.requests_evidence', return_value=True), \
                patch('desk_session.research_scope', return_value=True), \
                patch('desk_session.ground', return_value=Action('tab',TABS[1])), \
                patch.object(s, '_document', return_value=s.scene), \
                patch.object(s, '_apply', return_value=Result(s.scene)) as act:
            s._decide()
        act.assert_not_called()
        self.assertEqual(s.outcome, 'error')

    def test_completed_motion_cannot_pay_for_a_resumed_step(self):
        s = Session(WINDOW, None, lambda: (Mock(), None))
        s.scene = SCENE
        s._publish('Earlier', True, 0)
        s.draft = Proposal(s.speech, (Order('down'),))
        observed = []
        def act(action, before, valid):
            observed.append(action.op)
            if len(observed) == 1:
                s.epoch += 1
                seal(s, 'Earlier and later', tuple(map(Order, ('down','stop','down','next'))))
            return Result(before)
        with patch('desk_session.corroborate', return_value=True), \
                patch('desk_session.ground', side_effect=lambda *a, **k: Action(a[4].op)), \
                patch.object(s, '_apply', act):
            s._decide()
        self.assertEqual(observed, ['down'])
        self.assertEqual(s.outcome, 'error')

    def test_preview_cannot_inherit_a_later_named_operand(self):
        s = Session(WINDOW, None, lambda: (None, None))
        s.scene = SCENE
        steps = tuple(map(Order, ('next','tab','down')))
        prior = Proposal(Speech(4,'Revised destination'), steps)
        s.speech = Speech(5, 'Revised destination then move')
        s.draft = Proposal(s.speech, steps, prior, False)
        with patch('desk_session.ground', return_value=Action('down')), \
                patch.object(s,'_apply',return_value=Result(SCENE)) as act:
            s._preview(s.draft, s.speech, list(steps[:2]))
        act.assert_not_called()

    def test_scroll_verification_requires_the_requested_extent(self):
        from desk_actions import scroll_at
        from desk_access import Refused
        item = replace(TABS[0], role='Pane', scroll=20., view=20., box=(0,0,500,700),
                       ops=frozenset({'Scroll'}))
        scene = replace(SCENE, items=(item,))
        target = scroll_at(item, 'pagedown')
        for position, view, expected in ((target, 20., True), (target-.02, 20., True),
                                         (20.01, 20., False), (100., 20., False), (target, 10., False)):
            with self.subTest(position=position,view=view):
                access = Mock()
                access.pattern.return_value.CurrentVerticalScrollPercent = item.scroll
                after = replace(scene, items=(replace(item,scroll=position,view=view),))
                access.snapshot.side_effect = (scene, scene, after)
                with patch.object(Window,'valid',return_value=True), \
                        patch('desk_actions.monotonic', side_effect=(0.,2.)):
                    try:
                        ok = execute(access, scene, Action('pagedown',item), lambda:True, lambda:True).verified
                    except Refused:
                        ok = False
                self.assertEqual(ok, expected)
                access.pattern.return_value.SetScrollPercent.assert_called_once()

    def test_preview_cannot_retry_after_a_one_poll_focus_loss(self):
        from desk_access import FocusLost
        s = Session(WINDOW, None, lambda: (None, None))
        job, reply = Mock(side_effect=FocusLost()), Mock()
        s.jobs.put((job,reply))
        with patch.object(s.jobs,'get', side_effect=[(job,reply), AssertionError('Retry')]):
            s._apartment(Mock())
        self.assertTrue(s.done.is_set() and s.released.is_set())
        self.assertEqual(s.outcome,'error')
        self.assertEqual(s.sent,0)
        reply.put.assert_called_once_with(None)

    def test_new_boundary_cannot_bypass_reported_speech_check(self):
        for sealed in (False, True):
            with self.subTest(sealed=sealed):
                engine = Mock()
                engine.ask.return_value = 'да'
                s = Session(WINDOW, None, lambda: (engine, None))
                s.scene = SCENE
                first = (Order('next'),)
                prior = Proposal(Speech(1,'В инструкции написано'),first)
                s.speech = Speech(2,prior.source.words+'. Перейди вправо',sealed)
                s.draft = Proposal(s.speech,first,prior,False)
                if sealed:
                    s.release()
                    s.flushed.set()
                with patch.object(s,'_apply',return_value=Result(SCENE)) as act:
                    s._preview(s.draft, s.speech, [])
                    act.assert_not_called()

    def test_expired_observation_neither_starts_nor_publishes(self):
        for stage in ('waiting', 'snapshot', 'queued'):
            with self.subTest(stage=stage):
                s = Session(WINDOW, None, lambda: (None, None))
                access, job, reply = Mock(), Mock(), Mock()
                job.return_value = Result(SCENE)
                def take(**kwargs):
                    if stage in ('waiting', 'queued'):
                        s.cancel()
                    if stage == 'queued':
                        return job, reply
                    raise Empty
                def query(*args):
                    s.cancel()
                    return SCENE
                access.snapshot.side_effect = query
                s.jobs = Mock()
                s.jobs.get.side_effect = take
                s._apartment(access)
                self.assertEqual(access.snapshot.call_count, int(stage == 'snapshot'))
                self.assertIsNone(s.scene)
                job.assert_not_called()

    def test_release_requires_live_evidence_even_with_an_unchanged_caption(self):
        win = replace(WINDOW, app='chrome.exe', kind='Chrome_WidgetWin_1')
        doc = replace(TABS[0], uid=(5,), role='Document', box=(5, 65, 900, 600))
        item = replace(doc, uid=(6,), role='Text', box=(20, 90, 280, 135), name='Source')
        initial = Scene(win, 'Same', (*TABS, doc, item), 0.)
        for scenario, after in (
                ('unchanged', initial),
                ('tab', replace(initial, items=(*select(TABS[1].uid).items,doc,item))),
                ('doc', replace(initial, items=(*TABS, replace(doc, uid=(7,)), item))),
                ('name', replace(initial, items=(*TABS, doc, replace(item, name='Changed')))),
                ('hidden', replace(initial, items=(*TABS, doc, replace(item, visible=False)))),
                ('private', replace(initial, private=True))):
            with self.subTest(scenario=scenario):
                s = Session(win, None, lambda: (None, None))
                s.scene = initial
                seal(s, 'Read this', (Order('read'),))
                access = Mock()
                access.snapshot.return_value = after
                with patch.object(Window, 'valid', return_value=True), \
                        patch('desk_session.requests_evidence', return_value=True), \
                        patch('desk_session.line_permits', return_value=True), \
                        patch('desk_session.research_scope', return_value=False), \
                        patch('desk_session.source_permits', return_value=True), \
                        patch('desk_session.ground', return_value=Action('inspect', item)), \
                        patch.object(s, '_apply', return_value=Result(initial, item.name, False)), \
                        patch.object(s, '_submit', lambda work, valid: work(access)):
                    s._decide()
                access.snapshot.assert_called_once_with(win)
                self.assertEqual(s.outcome, 'done' if scenario == 'unchanged' else 'error')
                self.assertEqual(s.message == item.name, scenario == 'unchanged')

    def test_speech_only_quote_veto_precedes_grounding(self):
        engine = Mock()
        engine.ask.return_value = 'да'
        session = Session(WINDOW, None, lambda: (engine, None))
        session.scene = SCENE
        seal(session, 'Так учат в школе. Перейди направо.', (Order('tab'),))
        with patch('desk_session.ground') as bind, patch.object(session, '_apply') as apply:
            session._decide()
        engine.ask.assert_called_once()
        bind.assert_not_called()
        apply.assert_not_called()
        self.assertEqual(session.outcome, 'error')
        self.assertIn('цитат', session.message)

    def test_cancel_between_dispatch_report_and_provider(self):
        alive = Event()
        alive.set()
        access = Mock()
        access.snapshot.return_value = SCENE
        with patch.object(Window, 'valid', return_value=True):
            with self.assertRaises(InterruptedError):
                execute(access, SCENE, Action('tab', TABS[1]), alive.is_set, alive.is_set,
                        issued=alive.clear)
        access.pattern.return_value.Select.assert_not_called()

    def test_cancel_during_final_foreground_query(self):
        alive, issuing = Event(), Event()
        alive.set()
        access = Mock()
        access.snapshot.return_value = SCENE

        def reenter():
            # The foreground query can release the GIL. It may still return
            # True if the user pressed Esc without changing the active window.
            if issuing.is_set():
                alive.clear()
            return True

        with patch.object(Window, 'valid', side_effect=reenter):
            with self.assertRaises(InterruptedError):
                execute(access, SCENE, Action('tab', TABS[1]), alive.is_set, alive.is_set,
                        issued=issuing.set)
        access.pattern.return_value.Select.assert_not_called()

    def test_revision_invalidates_previous_information_and_approval(self):
        for operation, tool in (('read', 'inspect'), ('find', 'reveal'), ('select', 'choose')):
            with self.subTest(operation=operation):
                review = tool == 'choose'
                role = 'ListItem' if review else 'Text'
                choices = tuple(replace(t, role=role) for t in TABS)
                session = Session(WINDOW, None, lambda: (None, None))
                session.scene = replace(SCENE, items=choices)
                session._publish('Покажи раздел Север', True, 0)
                orders = (Order(operation),)
                session.draft = Proposal(session.speech, orders)
                corrected = 'Покажи раздел Север, нет, Восток'
                sent = []

                def bind(engine, retrieval, valid, words, op, scene, memory, **kwargs):
                    return Action(tool, scene.items[2 if words == corrected else 1])

                def apply(action, before, valid):
                    self.assertTrue(valid())
                    sent.append(action.item.uid)
                    if review:
                        session.scene = replace(before, items=tuple(
                            replace(t, selected=t.uid == action.item.uid) for t in choices))
                    if len(sent) == 1:
                        session.epoch += 1
                        seal(session, corrected, orders)
                    return Result(session.scene, '' if review else action.item.name, changed=review)

                with patch.object(session, '_verify_answer'), \
                        patch('desk_session.ground', bind), patch('desk_session.corroborate', return_value=True), \
                        patch('desk_session.reported', return_value=False), patch.object(session, '_apply', apply):
                    session._decide()
                if review:
                    self.assertEqual(sent, [choices[1].uid])
                    self.assertEqual(session.outcome, 'error')
                else:
                    self.assertEqual(sent, [choices[1].uid, choices[2].uid])
                    self.assertEqual(session.outcome, 'done')
                    self.assertEqual(session.message, choices[2].name)

    def test_same_operation_correction_during_verification(self):
        session = Session(WINDOW, None, lambda: (None, None))
        session.scene = SCENE
        session._publish('Покажи вкладку Север', True, 0)
        orders = (Order('tab'),)
        session.draft = Proposal(session.speech, orders)
        corrected = 'Покажи вкладку Север, нет, Восток'
        sent = []

        def bind(engine, retrieval, valid, words, op, scene, memory, **kwargs):
            return Action('tab', scene.tabs[2 if words == corrected else 1])

        def apply(action, before, valid):
            self.assertTrue(valid())
            sent.append(action.item.uid)
            session.scene = select(action.item.uid)
            if len(sent) == 1:
                # The first action was sent, but did not yet retire its turn.
                session.epoch += 1
                seal(session, corrected, orders)
            return Result(session.scene)

        with patch('desk_session.ground', bind), patch('desk_session.corroborate', return_value=True), \
                patch('desk_session.reported', return_value=False), patch.object(session, '_apply', apply):
            session._decide()
        self.assertEqual(sent, [TABS[1].uid, TABS[2].uid])
        self.assertEqual(session.scene.selected.uid, TABS[2].uid)
        self.assertEqual(session.outcome, 'done')

    def test_origin_does_not_move_when_history_rolls_over(self):
        from desk_ground import Memory, tab_rows
        memory, current = Memory(), SCENE
        for n in (1, 2, 1, 2, 1, 2, 1, 2):
            after = select(TABS[n].uid)
            memory.remember(current, Order('tab'), Result(after))
            current = after
        self.assertNotIn(TABS[0].uid, memory.tabs)
        rows = tab_rows(current.tabs, memory)
        self.assertIn('начальная', rows[0][0])
        self.assertIn('предыдущая', rows[1][0])
        self.assertNotIn('начальная', rows[1][0])
        other = replace(current, window=replace(WINDOW, pid=6))
        memory.remember(current, Order('switch'), Result(other))
        self.assertEqual(memory.origin, ())

    def test_reconcile_positions_against_original_not_shifted_tab(self):
        for chosen, outcome in ((2, 'done'), (1, 'error')):
            session = Session(WINDOW, None, lambda: (None, None))
            session.scene = SCENE
            start = Speech(1, 'Покажи крайнюю вкладку')
            prior = Proposal(start, (Order('last'),))
            session.speech = Speech(2, start.words+' справа')
            session.draft = Proposal(session.speech, prior.orders, prior)
            issued = []
            from desk_ground import ground

            def check_scope(engine, retrieval, valid, words, order, before, *a, **k):
                if order.op == 'tab':
                    self.assertIs(before, SCENE)
                    return Action('tab', before.tabs[chosen])
                return ground(engine, retrieval, valid, words, order, before, *a, **k)

            def apply(action, before, valid):
                issued.append(action.item.uid)
                session.scene = select(action.item.uid)
                seal(session, session.speech.words+'.', (Order('next'),))
                return Result(session.scene)

            with patch('desk_session.ground', check_scope), patch.object(session, '_apply', apply):
                session._decide()
            self.assertEqual(issued, [TABS[2].uid])
            self.assertEqual(session.outcome, outcome)

    def test_history_is_not_rewritten_by_ambiguous_previous(self):
        engine = Mock()
        engine.ask.return_value = 'B'  # history, selected by the final sequence check
        session = Session(WINDOW, None, lambda: (engine, None))
        session.scene = SCENE
        orders = (Order('last'), Order('previous'))
        words = 'Перейди на последнюю вкладку и вернись'
        prior = Proposal(Speech(1, words), orders)
        session.speech = Speech(2, words+' на предыдущую')
        session.draft = Proposal(session.speech, orders, prior)
        sent = []
        ticks = 0

        def wake(timeout):
            nonlocal ticks
            ticks += 1
            # Offer two early dispatch opportunities before the final intent.
            if ticks == 3:
                seal(session, words+' на предыдущую где мы были', orders)
            self.assertLess(ticks, 10)

        def apply(action, before, valid):
            self.assertTrue(valid())
            sent.append(action.item.uid)
            session.scene = select(action.item.uid)
            return Result(session.scene)

        with patch.object(session.wake, 'wait', wake), patch.object(session, '_apply', apply):
            session._decide()
        self.assertEqual(sent, [TABS[2].uid, TABS[0].uid])
        self.assertEqual(session.scene.selected.uid, TABS[0].uid)
        self.assertEqual(session.outcome, 'done')


class Lifetime(unittest.TestCase):
    def test_new_gesture_supersedes_standby_unload(self):
        # Replace audio and panel imports before loading the host. No Qt
        # application, sound library, window lookup or native timer is needed.
        with patch.dict(sys.modules, desk_audio=SimpleNamespace(record=None),
                        desk_ui=SimpleNamespace(Panel=None, icon=None, AnswerScope=None)):
            import imperio_desktop as desktop
        closing, resume, captured = Event(), Event(), Event()

        class FakeEngine:
            backend = 'cpu'
            proc = SimpleNamespace(poll=lambda: None)

            def __init__(self, **options):
                pass

            def prime(self, prompt):
                pass

            def cancel(self):
                pass

            def close(self):
                closing.set()
                resume.wait(2)

        panel = Mock()
        panel.prefs = SimpleNamespace(backend='cpu', warm=True, mic='', standby=0)
        panel.model_state.side_effect = lambda state, *args: setattr(panel, 'state', state)
        with patch.object(desk_resident, 'Engine', FakeEngine), \
                patch.object(desk_resident, 'screen_models', return_value=object()), \
                patch.object(desk_resident, 'Worker') as worker, \
                patch.object(desktop, 'QTimer'), patch.object(desktop, 'Panel', return_value=panel), \
                patch.object(Window, 'active', return_value=WINDOW), \
                patch.object(Session, 'begin', return_value=None):
            worker.return_value.proc.poll.return_value = None
            host = desktop.Host(Mock(), source=lambda session: captured.set())
            try:
                self.assertTrue(host.pool.ready.wait(2))
                host.refresh()
                self.assertEqual(panel.state, 'ready')
                host.models(False)
                self.assertTrue(closing.wait(2))
                self.assertTrue(host.start())
                self.assertTrue(captured.wait(1))
                resume.set()
                self.assertTrue(host.pool.ready.wait(2))
                self.assertTrue(host.pool.available())
                self.assertIsInstance(host.session.intelligence()[0], FakeEngine)
            finally:
                resume.set()
                host.close()
        self.assertFalse(host.pool.thread.is_alive())

    def test_cancel_wakes_preparation_before_first_snapshot(self):
        session = Session(WINDOW, None, None)
        session.cancel()
        self.assertTrue(session.seen_scene.is_set())
        self.assertTrue(session.intent.is_set())
        session._rank()
        session._prepare()

    def test_expired_capture_never_reaches_a_decoder(self):
        session = Session(WINDOW, None, None)
        with patch('next_audio.perf_counter', side_effect=(0., .851)):
            session.feed(PACKET)
            with self.assertRaises(Empty):
                session.frames.get()
        self.assertTrue(session.done.is_set())
        self.assertEqual(session.audio_fault, 'stale')
        self.assertTrue(session.frames.empty())

    def test_overload_does_not_poison_next_gesture(self):
        old = Session(WINDOW, None, None)
        for _ in range(31):
            old.feed(PACKET)
        self.assertTrue(old.done.is_set())
        self.assertEqual(old.audio_fault, 'overflow')
        self.assertTrue(old.frames.empty())
        new = Session(WINDOW, None, None)
        new.feed(PACKET)
        self.assertEqual(new.frames.get(timeout=0)[1], PACKET)
        self.assertFalse(new.done.is_set())


if __name__ == '__main__':
    unittest.main()
