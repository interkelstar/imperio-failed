"""Adversarial scheduling tests. No input devices, desktop inspection or real actuators."""
from contextlib import contextmanager
from threading import Event, Thread
from time import monotonic as now, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

from desk_access import Scene, Item, Refused, Window, label
from desk_actions import Action, Order, execute, Result
from desk_ground import Memory, ground
from desk_intent import parse
from desk_session import Session, Speech, Proposal, freeze, embedded_text, agreement

WINDOW = Window(3, 5, 'test.exe', 'Fixture')
BUTTON = Item((2,), 'CheckBox', 'First', (5, 6, 40, 60), True, True, frozenset({'Toggle'}), toggle=1)
SCENE = Scene(WINDOW, 'Fixture', (BUTTON,), now())
FRAME = b'\x00\x04'*640


class Guards(unittest.TestCase):
    def test_slow_decoder_holds_the_inflight_packet_until_recognition(self):
        reached, release = Event(), Event()
        received = []
        def decode(data):
            if not received:
                reached.set()
                self.assertTrue(release.wait(2))
            received.append(data)
            return ''
        @contextmanager
        def decoding(*args):
            yield lambda: SimpleNamespace(feed=decode)
        worker = SimpleNamespace(decoding=decoding)
        session = Session(WINDOW, worker, None)
        session.feed(FRAME)
        listen = Thread(target=session._listen)
        listen.start()
        try:
            self.assertTrue(reached.wait(2))
            for _ in range(3):
                session.feed(FRAME)
            self.assertFalse(session._behind())
            session.feed(FRAME)
            self.assertTrue(session._behind())
            session.release()
            self.assertFalse(session.flushed.is_set())
        finally:
            release.set()
            session.release()
            listen.join(2)
        self.assertFalse(listen.is_alive())
        self.assertEqual(received,[FRAME]*5+[None])
        self.assertFalse(session._behind())
        self.assertTrue(session.flushed.is_set() and session.intent.is_set())
        self.assertFalse(session.audio_fault)

    def test_backlog_interrupts_the_plan_and_recovers_without_a_text_change(self):
        for at_return in (False,True):
            with self.subTest(at_return=at_return):
                session = Session(WINDOW, None, lambda: (None, None))
                session.scene = SCENE
                session._publish('Пожалуйста, вниз',False,0)
                suspended, restored = Event(), Event()
                schedule = []
                def infer(engine,words,history,useful,progress,**kwargs):
                    schedule.append(words)
                    if len(schedule)==1:
                        # The epoch and the text remain exactly the same.
                        for _ in range(5):
                            session.feed(bytes(len(FRAME)))
                        self.assertFalse(useful())
                        suspended.set()
                        if not at_return:
                            raise InterruptedError
                    else:
                        self.assertTrue(useful())
                        restored.set()
                        session.cancel()
                    return (Order('down'),)
                with patch('desk_session.plan',infer):
                    worker = Thread(target=session._infer)
                    worker.start()
                    try:
                        self.assertTrue(suspended.wait(1))
                        self.assertFalse(restored.wait(.1))
                        self.assertIsNone(session.draft)
                        session._decoded_samples = session.captured_samples
                        session.intent.set()
                        self.assertTrue(restored.wait(1))
                    finally:
                        session.cancel()
                        worker.join(1)
                self.assertEqual(schedule,[session.speech.words]*2)
                self.assertEqual(session.sent,0)

    def test_inquiry_can_never_clear_a_native_operation_or_scroll(self):
        from desk_intent import INQUIRY, ATTRIBUTION
        engine = Mock()
        engine.ask.side_effect = ('A','B','B','B')
        s = Session(WINDOW, None, lambda: (engine, None))
        s._publish('Где находится мастерская?', True, 0)
        read = Action('inspect', BUTTON, 'visible-only')
        with patch.object(s,'_dispatch') as submit:
            s._apply(read, SCENE, lambda:True)
            self.assertTrue(engine.ask.call_args.args[0].startswith(INQUIRY))
            self.assertNotIn('attribution', engine.ask.call_args.kwargs)
            for operation in (Action('reveal',BUTTON), Action('inspect',BUTTON),
                              Action('down'), Action('invoke',BUTTON)):
                with self.assertRaises(Refused):
                    s._apply(operation,SCENE,lambda:True)
            self.assertTrue(engine.ask.call_args.args[0].startswith(ATTRIBUTION))
            with self.assertRaisesRegex(Refused,'Уточни вопрос'):
                s._apply(read,SCENE,lambda:True)
            self.assertEqual(engine.ask.call_count,3)
            submit.assert_called_once()

    def test_either_acoustic_reading_can_block_a_visible_answer(self):
        engine = Mock()
        engine.ask.side_effect = ('A','B')
        s = Session(WINDOW, None, lambda:(engine,None))
        s._publish('Уточняли про доставку',True,0,refinement='Сколько стоит доставка?')
        self.assertTrue(s.speech.alternate)
        with patch.object(s,'_dispatch') as submit:
            with self.assertRaisesRegex(Refused,'Уточни вопрос'):
                s._apply(Action('inspect',BUTTON,'visible-only'),SCENE,lambda:True)
            self.assertEqual(engine.ask.call_count,2)
            submit.assert_not_called()

    def test_attribution_precedes_approval_and_passive_answers(self):
        for operation in ('invoke','inspect','down','tab'):
            for label in ('B','','AB','a','A '):
                engine = Mock()
                engine.ask.return_value = label
                s = Session(WINDOW, None, lambda: (engine, None))
                s._publish('Пока только общий вопрос', operation != 'down', 0)
                with patch.object(s, '_dispatch') as submit:
                    for _ in range(2):
                        with self.assertRaisesRegex(Refused, 'Уточни'):
                            s._apply(Action(operation, BUTTON), SCENE, lambda: True)
                    submit.assert_not_called()
                engine.ask.assert_called_once()
                self.assertNotIn(BUTTON.name, engine.ask.call_args.args[0])
                self.assertTrue(engine.ask.call_args.kwargs['attribution'])
                self.assertIsNone(s.prompt)
                s.discard()
                self.assertIsNone(s.checked_attribution)

    def test_withdrawal_can_only_veto_and_runs_before_confirmation(self):
        from desk_intent import WITHDRAWAL
        for vote in ('A', '', 'AB', 'b', 'B '):
            engine = Mock()
            engine.ask.side_effect = ('A', vote)
            s = Session(WINDOW, None, lambda: (engine, None))
            s._publish('Пожалуй, оставим пока', False, 0)
            with patch.object(s, '_dispatch') as submit:
                for _ in range(2):
                    with self.assertRaises(Refused):
                        s._apply(Action('invoke', BUTTON), SCENE, lambda:True)
                submit.assert_not_called()
            self.assertIsNone(s.prompt)
            self.assertEqual(engine.ask.call_count, 2)
            query = engine.ask.call_args.args[0]
            self.assertTrue(query.startswith(WITHDRAWAL))
            self.assertNotIn(BUTTON.name, query)

    def test_withdrawal_checks_other_acoustic_reading(self):
        engine = Mock()
        engine.ask.side_effect = ('A','B','A','A')
        s = Session(WINDOW, None, lambda: (engine, None))
        s._publish('Обсудим маршрут', True, 0, refinement='Покажи маршрут')
        self.assertTrue(s.speech.alternate)
        with patch.object(s, '_dispatch') as submit:
            with self.assertRaises(Refused):
                s._apply(Action('down'), SCENE, lambda:True)
            submit.assert_not_called()
        self.assertIn(s.speech.alternate, engine.ask.call_args.args[0])

    def test_withdrawal_check_can_itself_be_revoked(self):
        engine = Mock()
        s = Session(WINDOW, None, lambda: (engine, None))
        s._publish('Покажи маршрут', False, 0)
        def vote(*args, current, **kw):
            self.assertTrue(current())
            if kw.get('attribution'):
                return 'A'
            s._publish('Покажи маршрут позже', False, 0)
            self.assertFalse(current())
            return 'B'
        engine.ask.side_effect = vote
        with patch.object(s, '_dispatch') as submit:
            with self.assertRaises(InterruptedError):
                s._apply(Action('down'), SCENE, lambda:True)
            submit.assert_not_called()
        self.assertIsNone(s.checked_attribution)

    def test_attribution_checks_both_readings_and_expires_on_revision(self):
        engine = Mock()
        engine.ask.side_effect = ('A','B','B','A','B')
        s = Session(WINDOW, None, lambda: (engine, None))
        s._publish('Разговаривали о камнях', True, 0, refinement='Покажи камни')
        self.assertTrue(s.speech.alternate)
        with patch.object(s, '_dispatch') as dispatch:
            with self.assertRaises(Refused):
                s._apply(Action('down'), SCENE, lambda: True)
            dispatch.assert_not_called()
            self.assertIn(s.speech.alternate, engine.ask.call_args.args[0])
            s._publish('Покажи камни', True, 0)
            for _ in range(2):
                s._apply(Action('down'), SCENE, lambda: True)
            self.assertEqual(dispatch.call_count, 2)
            self.assertEqual(engine.ask.call_count, 5)

    def test_attribution_is_revoked_during_inference(self):
        for change in ('speech','cancel'):
            engine = Mock()
            s = Session(WINDOW, None, lambda: (engine, None))
            s._publish('Листай', False, 0)
            def replace(*args, current, **kw):
                self.assertTrue(current())
                if change == 'speech':
                    s._publish('Листай дальше', False, 0)
                else:
                    s.cancel()
                self.assertFalse(current())
                return 'A'
            engine.ask.side_effect = replace
            with patch.object(s, '_dispatch') as dispatch:
                with self.assertRaises(InterruptedError):
                    s._apply(Action('down'), SCENE, lambda: not s.done.is_set())
                dispatch.assert_not_called()
            self.assertIsNone(s.checked_attribution)

    def test_release_cannot_erase_speaker_veto_from_either_reading(self):
        readings = ('Он предложил открыть выставку', 'Открыть выставку')
        for veto in readings:
            s = Session(WINDOW, None, lambda: (None, object()))
            s.scene = SCENE
            s._publish(readings[0], True, 0, refinement=readings[1])
            self.assertTrue(s.speech.revised and not s.speech.lost_guard)
            self.assertEqual(s.speech.words, readings[1])
            seen = []
            def decision(kind, data):
                if kind == 'plan':
                    seen.append(data)
                    s.cancel()
            s.report = decision
            with patch('desk_session.indirect', side_effect=lambda _,text: text == veto), \
                    patch('desk_session.plan', return_value=(Order('open'),)) as infer:
                s._infer()
            self.assertEqual(seen, [()])
            infer.assert_not_called()

    def test_final_candidate_identity_includes_other_recognition(self):
        s = Session(WINDOW, None, None)
        primary = 'Она хотела открыть выставку'
        s._publish(primary, True, 0, refinement='Открыть выставку')
        first = s.speech
        s._publish('Пожалуйста открой выставку', True, 0, refinement=first.words)
        self.assertNotEqual(first.key, s.speech.key)
        self.assertFalse(first.same_input(s.speech))
        s.discard()
        self.assertNotIn(primary, repr(s.speech))

    def test_speaker_refusal_is_distinct_from_a_parse_error(self):
        s = Session(WINDOW, None, lambda: (None, None))
        s.scene = SCENE
        s._publish('Показать выставку?', True, 0)
        s.draft = Proposal(s.speech, (), indirect=True)
        s.release()
        s.flushed.set()
        with patch.object(s,'_apply',side_effect=AssertionError('unexpected effect')):
            s._decide()
        self.assertEqual(s.outcome, 'error')
        self.assertIn('Уточни', s.message)
        self.assertIsNone(s.checkpoint)

    def test_speaker_veto_precedes_all_partial_proposals(self):
        guard = Mock()
        s = Session(WINDOW, None, lambda: (None, guard))
        s.scene = SCENE
        s._publish('Earlier text', False, 0)
        verdicts = []
        def watch(kind, data):
            if kind == 'plan':
                verdicts.append(data)
                if len(verdicts) == 1:
                    s._publish('Earlier text continues', True, 0)
                else:
                    s.cancel()
        s.report = watch
        with patch('desk_session.indirect', side_effect=(True, False)) as gate, \
                patch('desk_session.plan', return_value=(Order('previous'),)) as infer:
            s._infer()
        self.assertEqual(verdicts, [(), ('previous',)])
        self.assertEqual(gate.call_count, 2)
        self.assertEqual(infer.call_count, 1)
        self.assertEqual(infer.call_args.args[1], 'Earlier text continues')
        self.assertEqual(s.sent, 0)

    def test_stale_speaker_check_cannot_admit_an_updated_plan(self):
        s = Session(WINDOW, None, lambda: (None, object()))
        s.scene = SCENE
        s._publish('First reading', False, 0)
        def deny(encoder, words):
            if words == 'First reading':
                s._publish('Changed reading', True, 0)
                return False
            return True
        s.report = lambda kind, data: s.cancel() if kind == 'plan' else None
        with patch('desk_session.indirect', side_effect=deny) as gate, \
                patch('desk_session.plan', side_effect=AssertionError('unexpected plan')):
            s._infer()
        self.assertEqual(gate.call_count, 2)
        self.assertIsNone(s.draft)

    def test_speaker_checks_reject_partial_or_nonfinite_features(self):
        import numpy as np
        from desk_speaker import indirect
        encoder = Mock()
        for rows in [None, (np.full((2,384), np.nan),), (np.zeros((2,3)),)]:
            encoder.features.return_value = (None, rows)
            self.assertTrue(indirect(encoder,'Embedded order'))
        self.assertTrue(indirect(encoder,'...'))

    def test_only_describe_last_verified_effect(self):
        from desk_session import feedback
        self.assertEqual(feedback(Action('tab'), Result(SCENE)), 'Переключил вкладку')
        self.assertEqual(feedback(Action('tab'), Result(SCENE, changed=False)), 'Без изменений')
        self.assertEqual(feedback(Action('down'), Result(SCENE)), 'Прокрутил вниз')
        self.assertFalse(feedback(Action('tab'), Result(SCENE, verified=False)))
        self.assertFalse(feedback(Action('inspect'), Result(SCENE, 'Transient evidence')))
        self.assertFalse(feedback(Action('unknown'), Result(SCENE)))

    def test_external_projection_cannot_add_steps_or_authority(self):
        from desk_intent import resolve_scope
        engine = Mock()
        def recheck(*ops):
            return resolve_scope(engine, 'Request', (), 'none', tuple(map(Order, ops)), lambda: True)
        self.assertEqual(recheck('down'), (Order('down'),))
        engine.ask.assert_not_called()
        engine.ask.return_value = '["OpenExistingTab","Find"]'
        self.assertEqual(recheck('open','find'), (Order('tab'), Order('find')))
        self.assertEqual(recheck('new','find'), (Order('tab'), Order('find')))
        self.assertFalse(recheck('open'))
        self.assertFalse(recheck('new','down'))
        engine.ask.return_value = '["LaunchProgram"]'
        self.assertFalse(recheck('new'))
        self.assertFalse(recheck('switch'))
        self.assertEqual(recheck('open'), (Order('open'),))

    def test_reported_request_veto_precedes_grounding(self):
        for answer in ('да', '', 'unknown'):
            engine = Mock()
            engine.ask.return_value = answer
            s = Session(WINDOW, None, lambda: (engine, None))
            s.scene = SCENE
            s._publish('The guide reads. Scroll down.', True, 0)
            s.draft = Proposal(s.speech, (Order('down'),))
            s.release()
            s.flushed.set()
            with patch('desk_session.ground') as bind:
                s._decide()
            self.assertEqual(s.outcome, 'error')
            self.assertEqual(engine.ask.call_count, 1)
            bind.assert_not_called()

    def test_scope_change_keeps_speech_safeguards(self):
        from dataclasses import replace
        win = replace(WINDOW, app='chrome.exe', kind='Chrome_WidgetWin_1')
        for op in ('new','open','switch'):
            for veto in ('purpose','control','match'):
                with self.subTest(op=op, veto=veto):
                    engine = Mock()
                    engine.ask.return_value = '["OpenExistingTab"]'
                    session = Session(win, None, lambda: (engine, None))
                    session.scene = replace(SCENE,window=win)
                    session._publish('Potentially indirect direction', True, 0)
                    session.draft = Proposal(session.speech,(Order(op),))
                    session.release()
                    session.flushed.set()
                    with patch('desk_session.reported',return_value=veto=='purpose') as purpose, \
                            patch('desk_session.corroborate',return_value=veto=='match') as check, \
                            patch('desk_session.ground',side_effect=Refused('Stopped before input')) as bind:
                        session._decide()
                    self.assertEqual(session.sent,0)
                    purpose.assert_called_once()
                    if veto == 'purpose':
                        check.assert_not_called()
                    else:
                        check.assert_called_once()
                        self.assertEqual(check.call_args.args[2],(Order('tab'),))
                    self.assertEqual(bind.call_count,int(veto=='match'))

    def test_reported_instruction_cannot_speculate_after_an_introduction(self):
        session = Session(WINDOW, None, None)
        session.scene = SCENE
        intro = Speech(1, 'A story. Scroll')
        session.speech = Speech(2, 'A story. Scroll down')
        first = Order('down'),
        session.draft = Proposal(session.speech, first, Proposal(intro, first), False)
        with patch.object(session,'_apply') as act:
            session._preview(session.draft,session.speech,[])
            act.assert_not_called()

    def test_denial_of_text_does_not_authorize_embedded_tools(self):
        self.assertFalse(embedded_text('Открой вкладку про набережную'))
        self.assertFalse(embedded_text('Найди описание печатных изданий'))
        for q in ('Напишите следующее, сверни окно', 'Запиши, пожалуйста, открой настройки'):
            s = Session(WINDOW, None, None)
            s.scene = SCENE
            s._publish(q, True, 0)
            s.draft = Proposal(s.speech, (Order('minimize'),))
            s.release()
            s.flushed.set()
            s._decide()
            self.assertEqual(s.sent, 0)
            self.assertEqual(s.outcome, 'error')

    def test_punctuation_and_turn_scope(self):
        prefix = Speech(1, 'Word')
        self.assertEqual(prefix.key, Speech(2, 'Word.', True).key)
        for value in (Speech(2, 'Word?', True), Speech(2, 'Word...', True),
                      Speech(2, 'Word', True, quoted=True), Speech(2, 'Word', True, turn=1)):
            self.assertNotEqual(prefix.key, value.key)

    def test_stop_alone_retires_without_an_effect(self):
        s = Session(WINDOW, None, lambda: (None, None))
        s.scene = SCENE
        s._publish('Стоп', True, 0)
        s.draft = Proposal(s.speech, (Order('stop'),))
        s.release()
        s.flushed.set()
        s._decide()
        self.assertEqual(s.sent, 0)
        self.assertEqual(s.detail, 'Остановлено')
        self.assertTrue(s.done.is_set())

    def test_evidence_permission_cannot_scroll_switch_or_click(self):
        from dataclasses import replace
        window = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
        tab = replace(BUTTON, role='TabItem', selected=True, ops=frozenset({'SelectionItem'}))
        second = replace(tab, uid=(8,), name='Second', box=(45, 6, 90, 60), selected=False)
        doc = replace(BUTTON, uid=(9,), role='Document', box=(5, 65, 900, 600))
        answer = replace(BUTTON, uid=(10,), name='Evidence', role='Text', box=(5, 90, 300, 135))
        scene = Scene(window, 'Browser', (tab, second, doc, answer), now())
        self.assertEqual(len(scene.tabs), 2)
        for action, crosses, expected in (
                (Action('inspect', answer), False, 1),
                (Action('inspect', answer), True, 0),
                (Action('invoke', answer), False, 0),
                (Action('reveal', replace(answer, visible=False)), False, 0)):
            s = Session(window, None, lambda: (None, None))
            s.scene = scene
            s._publish('Какова продолжительность?', True, 0)
            s.draft = Proposal(s.speech, (Order('read'),))
            s.release()
            s.flushed.set()
            with patch('desk_session.requests_evidence', return_value=True), \
                    patch('desk_session.research_scope', return_value=crosses), \
                    patch('desk_session.source_permits', return_value=True), \
                    patch('desk_session.line_permits', return_value=True), \
                    patch.object(s, '_verify_answer'), \
                    patch('desk_session.ground', return_value=action), \
                    patch.object(s, '_apply', return_value=Result(scene, 'Evidence', False)) as apply:
                s._decide()
            self.assertEqual(apply.call_count, expected)
            self.assertEqual(s.outcome, 'done' if expected else 'error')

    def test_no_blank_page_as_input_to_a_following_read(self):
        for op in ('read','find','down','top'):
            s = Session(WINDOW, None, lambda: (None, None))
            s.scene = SCENE
            s._publish('Sample', True, 0)
            s.draft = Proposal(s.speech, (Order('new'), Order(op)))
            s.release()
            s.flushed.set()
            with patch('desk_session.corroborate', return_value=True), patch.object(s,'_apply') as action:
                s._decide()
            action.assert_not_called()
            self.assertEqual(s.outcome, 'error')

    def test_explicit_find_question_can_reveal_only_observed_page_text(self):
        from dataclasses import replace
        win = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
        tab = replace(BUTTON, uid=(8,), role='TabItem', selected=True, ops=frozenset({'SelectionItem'}))
        doc = replace(BUTTON, role='Document', box=(5, 65, 900, 600))
        target = replace(BUTTON, uid=(10,), name='Passage', role='Text', visible=False,
                         ops=frozenset({'ScrollItem'}))
        for item, missing, ok in [(target, False, True), (target, True, False),
                                  (replace(target, role='Button'), False, False),
                                  (replace(target, ops=frozenset()), False, False)]:
            s = Session(win, None, lambda: (None, None))
            s.scene = Scene(win, 'Browser', (tab,doc) if missing else (tab,doc,item), now())
            s._publish('Покажи здесь, какова продолжительность?', True, 0)
            s.draft = Proposal(s.speech, (Order('find'),))
            s.release()
            s.flushed.set()
            with patch('desk_session.requests_evidence', return_value=True), \
                    patch('desk_session.research_scope', return_value=False), \
                    patch('desk_session.source_permits', return_value=True), \
                    patch.object(s, '_verify_answer'), \
                    patch('desk_session.ground', return_value=Action('reveal',item)), \
                    patch.object(s, '_apply', return_value=Result(s.scene,'Passage')) as call:
                s._decide()
            self.assertEqual(call.called, ok)

    def test_incomplete_or_disguised_label_cannot_reach_review(self):
        from dataclasses import replace
        for value in ('A'*150+'B', 'before\u202eafter', 'hidden\x00tail'):
            name, complete = label(value, 150)
            self.assertFalse(complete)
            obj = replace(BUTTON, name=name, complete_name=complete)
            session = Session(WINDOW, None, None)
            with self.assertRaises(Refused):
                session._approve(Action('toggle', obj, '0'), lambda: True)
            self.assertIsNone(session.prompt)

    def test_explicit_pick_cannot_be_authorized_by_plain_selection_consent(self):
        from dataclasses import replace
        row = replace(BUTTON, role='ListItem', name='Параграф', ops=frozenset({'SelectionItem'}),
                      framework='Qt')
        s = Session(WINDOW, None, None)
        descriptions = []
        def verify():
            if s.prompt:
                app, description, reply = s.prompt
                descriptions.append(description)
                reply(description.startswith('Выбрать «'))
            return True
        self.assertTrue(s._approve(Action('choose',row),verify))
        self.assertFalse(s._approve(Action('pick',row),verify))
        self.assertIn('Щёлкнуть', descriptions[-1])
        self.assertIn('может открыться', descriptions[-1])
        self.assertIn(row.name, descriptions[-1])
        self.assertIsNone(s.prompt)

    def test_streamed_tool_requires_a_unique_grammar_completion(self):
        from desk_intent import plan, BROWSER
        markers = []
        engine = Mock()
        def ask(prompt, *args, on_token, **kw):
            on_token('["R')
            self.assertFalse(markers)
            on_token('ight')
            self.assertEqual(markers, [(Order('next'),)])
            on_token('OneTab","Scroll')
            self.assertEqual(len(markers), 1)
            on_token('To')
            self.assertEqual(len(markers), 1)
            on_token('Bottom"]')
            return '["RightOneTab","ScrollToBottom"]'
        engine.ask = ask
        result = plan(engine, 'Speech', context=BROWSER, location='none', progress=markers.append)
        self.assertEqual(result, (Order('next'), Order('bottom')))
        self.assertEqual(markers, [result[:1], result])

    def test_strict_result(self):
        for invalid in ('[]', '["Press something"]', '[null]', '["OpenApp","Unknown"]',
                        '["Find","Read"', '["NewTab", "NewTab"] extra', '["<|"]'):
            with self.assertRaises(ValueError):
                parse(invalid)
        self.assertTrue(freeze('Возможно. Нет, подожди.'))

    def test_replacement_only_removes_an_identical_target_tool_and_still_requires_purpose(self):
        from desk_intent import remaining, corroborate
        engine = Mock()
        current = lambda: True
        words = 'Нет, другой.'
        for ops in (('tab',), ('stop', 'tab'), ('tab', 'new'), ('new', 'new'),
                    ('press', 'press'), ('down', 'down'), ('tab', 'tab', 'tab')):
            commands = tuple(map(Order, ops))
            self.assertEqual(commands, remaining(engine, words, commands, current))
        engine.ask.assert_not_called()
        pair = (Order('check'), Order('check'))
        for label, expected in [('multiple', pair), ('replace', pair[1:]), ('decline', ()), ('', ())]:
            engine.ask.return_value = label
            self.assertEqual(expected, remaining(engine, words, pair, current))
        for results, ok in [(['YES', 'OTHER'], False), (['YES', 'TEXT'], False),
                            (['NO'], False), (['YES', 'CONTROL'], True)]:
            engine.ask.side_effect = results
            self.assertEqual(ok, corroborate(engine, words, pair[1:], current, replaced=True))
        for command in ('press', 'launch', 'open', 'new', 'stop', 'switch'):
            self.assertFalse(corroborate(engine, words, (Order(command),), current, replaced=True))

    def test_toggled_target_is_bound_to_desired_state(self):
        view = Mock()
        view.snapshot.return_value = SCENE
        toggle = view.pattern.return_value
        toggle.CurrentToggleState = 1
        with patch.object(Window, 'valid', return_value=True):
            with self.assertRaises(Refused):
                execute(view, SCENE, Action('toggle', BUTTON, '1'), lambda: True,
                        lambda: True, approved=True)
            toggle.Toggle.assert_not_called()
            self.assertFalse(execute(view, SCENE, Action('check', BUTTON, '1'), lambda: True,
                                     lambda: True).changed)

    def test_unverified_history_has_no_destination(self):
        with self.assertRaises(Refused):
            ground(None, None, lambda: True, '', Order('back'), SCENE, Memory())

    def test_after_approval_provider_drift(self):
        view = Mock()
        view.snapshot.return_value = Scene(WINDOW, 'Replaced', (BUTTON,), now())
        with patch.object(Window, 'valid', return_value=True), self.assertRaises(Refused):
            execute(view, SCENE, Action('toggle', BUTTON, '0'), lambda: True,
                    lambda: True, approved=True)
        view.pattern.assert_not_called()

    def test_onset_during_decoder(self):
        blocked, resume = Event(), Event()
        class Worker:
            @contextmanager
            def decoding(self, *args):
                yield lambda: self
            def feed(self, pcm):
                if pcm is None:
                    blocked.set()
                    resume.wait(2)
                return 'Partial word'
        s = Session(WINDOW, Worker(), None)
        s.feed(FRAME)
        for _ in range(14):
            s.feed(bytes(1280))
        t = Thread(target=s._listen)
        t.start()
        self.assertTrue(blocked.wait(1))
        s.last_voice = now()-1
        s.feed(FRAME)
        observed = []
        s.report = lambda name, data: observed.append(s.speech) if name == 'speech' else None
        resume.set()
        s.release()
        t.join(2)
        self.assertFalse(t.is_alive())
        self.assertEqual(observed[0].epoch, 1)
        self.assertTrue(observed[0].sealed)
        self.assertEqual(s.epoch, 2)

    def test_lost_or_malformed_audio_revokes(self):
        for fault in ('packet', 'overflow', 'device'):
            s = Session(WINDOW, None, None)
            if fault == 'overflow':
                for _ in range(31):
                    s.feed(FRAME)
            elif fault == 'packet':
                s.feed(b'1')
            else:
                s.frames.fail('device')
            self.assertEqual(s.audio_fault, fault)
            self.assertTrue(s.done.is_set() and s.released.is_set() and s.frames.empty())

    def test_old_lexical_frames_do_not_inherit_new_onset(self):
        class Worker:
            lexical_samples = 640
            complete_chars = 8
            @contextmanager
            def decoding(self, *args):
                yield lambda: self
            def feed(self, pcm):
                return 'Go there'
            def finish_window(self):
                raise AssertionError('Acoustic padding crossed an interrupted request')
        s = Session(WINDOW, Worker(), None)
        s.feed(FRAME)
        for _ in range(10):
            s.feed(bytes(1280))
        s.last_voice = now()-1
        s.feed(FRAME)
        s.release()
        s._listen()
        self.assertEqual(s.epoch, 2)
        self.assertNotEqual(s.speech.epoch, s.epoch)
        self.assertEqual(s.speech.formed, 8)
        s._decide()
        self.assertEqual(s.outcome, 'error')
        self.assertEqual(s.sent, 0)

    def test_first_onset_can_use_right_context_after_leading_silence(self):
        class Worker:
            lexical_samples = 0
            refinement = None
            @contextmanager
            def decoding(self, *args):
                yield lambda: self
            def feed(self, pcm):
                if pcm == FRAME:
                    self.lexical_samples = 1280
                    return 'Пока'
                return ''
            def finish_window(self):
                self.refinement = 'Покажи документ.'
                return 'Покажи документы.'
        s = Session(WINDOW, Worker(), None)
        s.feed(bytes(1280))
        s.feed(FRAME)
        s.release()
        s._listen()
        self.assertEqual(s.speech.words, 'Покажи документ.')
        self.assertEqual(s.speech.epoch, s.epoch)
        self.assertTrue(s.speech.sealed and s.speech.revised)

    def test_replace_unstarted_tokens_after_the_first_witness(self):
        session = Session(WINDOW, None, lambda: (None, None))
        session.scene = SCENE
        session._publish('Пожалуйста, вниз', False, 0)
        seen = []
        def fake(engine, words, history, useful, progress, **kwargs):
            seen.append(words)
            if len(seen) == 1:
                session._publish(words+' и', False, 0)
                self.assertTrue(useful())
                progress((Order('down'),))
                self.fail('old tail was completed')
            elif len(seen) == 2:
                session._publish(words+' дальше', False, 0)
                self.assertFalse(useful())
                raise InterruptedError
            else:
                progress((Order('down'),))
                self.assertEqual(session.draft.prior.source.words, seen[0])
                self.assertEqual(session.draft.source, session.speech)
                session.cancel()
                return ()
        with patch('desk_session.plan', fake):
            session._infer()
        self.assertEqual(len(seen), 3)
        self.assertEqual(session.sent, 0)

    def test_cancel_during_inference(self):
        s = Session(WINDOW, None, lambda: (None, None))
        s.scene = SCENE
        s.speech = Speech(1, 'Please continue.', True, 0)
        entered, resume = Event(), Event()
        def infer(*args, **kwargs):
            entered.set()
            resume.wait(1)
            return Order('down'),
        with patch('desk_session.plan', infer), patch('desk_session.ground') as bind:
            t = Thread(target=s._infer)
            t.start()
            self.assertTrue(entered.wait(1))
            s.cancel()
            resume.set()
            t.join(2)
            self.assertFalse(t.is_alive())
            bind.assert_not_called()
            self.assertIsNone(s.draft)

    def test_yield_outdated_generation_after_closed_tool(self):
        session = Session(WINDOW, None, lambda: (None, None))
        session.scene = SCENE
        session._publish('Пожалуйста, вниз', False, 0)
        observed = []
        def infer(engine, words, history, useful, progress, **kwargs):
            if not observed:
                observed.append(words)
                session._publish(words+' дальше', False, 0)
                progress((Order('down'),))
                observed.append('stale tail')
            else:
                self.assertIsNone(session.draft)
                progress((Order('down'),))
                self.assertEqual(session.draft.source, session.speech)
                self.assertEqual(session.draft.prior.source.words, observed[0])
                self.assertFalse(session.draft.prior.complete)
                observed.append((words, session.draft.complete, session.draft.orders))
                session.cancel()
            return ()
        with patch('desk_session.plan', infer):
            session._infer()
        self.assertEqual(observed, ['Пожалуйста, вниз',
                                     ('Пожалуйста, вниз дальше', False, (Order('down'),))])
        self.assertEqual(session.sent, 0)

    def test_exact_text_reuse_and_quotation(self):
        s = Session(WINDOW, None, lambda: (None, None))
        s.scene = SCENE
        s._publish('«Alpha»', False, 0)
        self.assertTrue(s.speech.quoted)
        with patch('desk_session.plan', return_value=(Order('wait'),)) as infer:
            t = Thread(target=s._infer)
            t.start()
            try:
                end = now()+1
                while s.draft is None and now() < end:
                    sleep(.005)
                self.assertIsNotNone(s.draft)
                s._publish('«Alpha»', True, 0)
                s.release()
                s.flushed.set()
                s._decide()
                self.assertEqual(infer.call_count, 1)
            finally:
                s.cancel()
                t.join()

    def test_two_confirmed_prefixes_and_replacement(self):
        s = Session(WINDOW, None, None)
        s.scene = SCENE
        completed = []
        prior = Proposal(Speech(1, 'Alpha'), (Order('down'),))
        s.speech = Speech(2, 'Alpha beta')
        s.draft = Proposal(s.speech, (Order('down'),), prior)
        with patch('desk_session.ground', return_value=Action('down')), patch.object(
                s, '_apply', return_value=Result(SCENE)) as act:
            s._preview(s.draft, s.speech, completed)
            s._preview(s.draft, s.speech, completed)
            self.assertEqual(act.call_count, 1)
            self.assertTrue(act.call_args.args[2]())
            s._publish('Alpha beta, нет', False, 0)
            self.assertFalse(act.call_args.args[2]())

    def test_subword_chains_keep_only_an_unbroken_movement_witness(self):
        from dataclasses import replace
        initial = Proposal(Speech(1, 'Alpha'), (Order('down'),))
        p = Proposal(Speech(2, 'Alpha be'), initial.orders, initial)
        self.assertIs(agreement(p), initial)
        for conflict in (replace(p, source=Speech(2, 'Alpha другой', epoch=1)),
                         replace(p, source=Speech(2, 'Alpha нет')),
                         replace(p, source=Speech(2, 'Alpha beta', quoted=True)),
                         replace(p, source=Speech(2, 'Alpha beta', turn=1)),
                         replace(p, source=Speech(2, 'Beta')), replace(p, orders=(Order('up'),)),
                         replace(p, orders=(Order('wait'),))):
            self.assertIsNone(agreement(conflict).prior)
            self.assertEqual(agreement(conflict).source, conflict.source)

    def test_alignment_only_cannot_create_a_second_semantic_revision(self):
        from dataclasses import replace
        s = Session(WINDOW, None, None)
        s.scene = SCENE
        words = Speech(2, 'Alpha beta', formed=5)
        s.speech = words
        s._publish(words.words, False, 0, formed=10)
        aligned = s.speech
        self.assertEqual(aligned.formed, 10)
        pair = (Order('down'),)
        s.draft = Proposal(words, pair, Proposal(words, pair))
        with patch('desk_session.ground', return_value=Action('down')), patch.object(
                s, '_apply', return_value=Result(SCENE)) as act:
            s._preview(s.draft, aligned, [])
            act.assert_not_called()
            s.draft = Proposal(words, pair, Proposal(Speech(1, 'Alpha'), pair))
            s._preview(s.draft, aligned, [])
            act.assert_called_once()
            current = act.call_args.args[2]
            self.assertTrue(current())
            s._publish('Alpha gamma', False, 0, formed=5)
            s._publish(words.words, False, 0, formed=10)
            self.assertFalse(current())
            for delta in (dict(words='Alpha beta.'), dict(quoted=True), dict(epoch=5),
                          dict(sealed=True), dict(turn=1)):
                s.speech = replace(aligned, **delta)
                self.assertFalse(current())

    def test_already_visible_repair_and_streamed_veto_revoke_prior_effect(self):
        session = Session(WINDOW, None, None)
        session.scene = SCENE
        prefix = Speech(1, 'Перейди на первую')
        complete = Speech(2, prefix.words+' вкладку')
        repair = Speech(3, complete.words+', точнее на последнюю')
        prior = Proposal(prefix, (Order('first'),))
        draft = Proposal(complete, prior.orders, prior, False)
        with patch.object(session, '_apply', return_value=Result(SCENE)) as act, \
                patch('desk_session.ground', return_value=Action('tab', BUTTON)):
            session.speech, session.draft = repair, draft
            session._preview(draft, repair, [])
            act.assert_not_called()
            session.speech = complete
            session._preview(draft, complete, [])
            approved = act.call_args.args[2]
            self.assertTrue(approved())
            for name in ('wait', 'stop'):
                session.draft = Proposal(complete, (*draft.orders, Order(name)), prior)
                self.assertFalse(approved())
                session._preview(session.draft, complete, [])
                self.assertEqual(act.call_count, 1)

    def test_unknown_tail_never_claims_previous_verified_step(self):
        for ops in (('wait',), ('down','wait'), ('wait','up')):
            session = Session(WINDOW, None, lambda: (None, None))
            session.scene = SCENE
            session.count = 1
            session._publish('Пожалуйста, а дальше', True, 0)
            session.draft = Proposal(session.speech, tuple(map(Order, ops)))
            session.release()
            session.flushed.set()
            with patch.object(session, '_apply') as act:
                session._decide()
            act.assert_not_called()
            self.assertIsNone(session.checkpoint)
            self.assertEqual(session.outcome, 'error')

    def test_overlap_with_tail_requires_live_predecessor_and_acoustic_flush(self):
        s = Session(WINDOW,None,None)
        s.scene = SCENE
        prefix = Speech(1, 'Прокрути ниже')
        s.speech = Speech(2, prefix.words+' и продолжай', True)
        first = (Order('down'),)
        s.release()
        with patch.object(s, '_apply', return_value=Result(SCENE)) as act, \
                patch('desk_session.ground', return_value=Action('down')):
            s.draft = Proposal(s.speech, first, Proposal(prefix, first), False)
            s._preview(s.draft, s.speech, [])
            act.assert_not_called()
            s.flushed.set()
            s.draft = Proposal(s.speech, first, None, False)
            s._preview(s.draft, s.speech, [])
            act.assert_not_called()
            s.draft = Proposal(s.speech, first, Proposal(prefix, (Order('up'),)), False)
            s._preview(s.draft, s.speech, [])
            act.assert_not_called()
            s.draft = Proposal(s.speech, first, Proposal(prefix, first), False)
            completed = []
            s._preview(s.draft, s.speech, completed)
            self.assertEqual(completed, list(first))
            s.draft = Proposal(s.speech, first*2, Proposal(prefix, first*2), False)
            s._preview(s.draft, s.speech, completed)
            self.assertEqual(act.call_count, 1)

    def test_acoustic_end_cannot_override_a_conflict_or_authorize_a_new_tab(self):
        s = Session(WINDOW,None,None)
        s.scene = SCENE
        prior = Proposal(Speech(1,'Начни'), (Order('up'),))
        with patch.object(s,'_apply',return_value=Result(SCENE)) as act, \
                patch('desk_session.ground',return_value=Action('down')):
            for words, op, previous in [('Немного ниже.', 'down', prior),
                                        ('Немного ниже?', 'down', None),
                                        ('Не надо ниже.', 'down', None),
                                        ('Сказал ниже.', 'down', None),
                                        ('Новая вкладка.', 'new', None),
                                        ('Немного ниже', 'down', None)]:
                s.speech = Speech(2, words, formed=7)
                s.draft = Proposal(s.speech, (Order(op),), previous)
                s._preview(s.draft, s.speech, [])
                act.assert_not_called()
            s.speech = Speech(3, 'Немного ниже.', formed=7)
            s.draft = Proposal(s.speech, (Order('down'),))
            s._preview(s.draft, s.speech, [])
            act.assert_not_called()

    def test_new_turn_discards_old_tail_despite_prior_steps(self):
        session = Session(WINDOW, None, lambda: (None, None))
        session.scene = SCENE
        session.count, session.turn = 5, 2
        session._publish('Пожалуйста, ниже', False, 0)
        seen = []
        def infer(engine, words, history, useful, progress, **kwargs):
            if seen:
                session.cancel()
                return ()
            session._publish(words+' ещё', False, 0)
            seen.append(words)
            progress((Order('down'),))
            self.fail('outdated generation continued into a subsequent turn')
        with patch('desk_session.plan', infer):
            session._infer()
        self.assertEqual(seen, ['Пожалуйста, ниже'])

    def test_new_revision_in_final_identity_check_leaves_listener_active(self):
        from dataclasses import replace
        item = replace(BUTTON, role='TabItem', ops=frozenset({'SelectionItem'}))
        start = replace(item, uid=(1,), box=(-50, 6, 0, 60), selected=True)
        surface = replace(SCENE, items=(start, item))
        s = Session(WINDOW, None, None)
        s.scene = surface
        s._publish('Earlier', False, 0)
        earlier = s.speech
        access = Mock()
        access.refs = {item.uid: object()}
        access.snapshot.return_value = surface
        access.revalidate.side_effect = lambda *a: s._publish('Replacement', False, 0)
        with patch.object(Window, 'valid', return_value=True):
            worker = Thread(target=s._apartment, args=(access,))
            worker.start()
            try:
                with self.assertRaises(InterruptedError):
                    s._dispatch(Action('tab', item), surface, lambda: s.speech is earlier)
                access.revalidate.assert_called_once()
                access.pattern.return_value.Select.assert_not_called()
                self.assertFalse(s.done.is_set())
                self.assertEqual(s.sent, 0)
                self.assertEqual(s.speech.words, 'Replacement')
            finally:
                s.cancel()
                worker.join()

    def test_failed_dispatch_after_verified_noop_is_terminal(self):
        s = Session(WINDOW, None, None)
        s.count = 1
        def responder():
            work, reply = s.jobs.get(timeout=1)
            work(None)
            reply.put(Refused('Unverified'))
        def send(*args, issued, attempting, **kw):
            issued()
            attempting()
        with patch('desk_session.execute', send):
            t = Thread(target=responder)
            t.start()
            with self.assertRaises(InterruptedError):
                s._dispatch(Action('top'), SCENE, lambda: True)
            t.join()
        self.assertTrue(s.done.is_set())
        self.assertEqual(s.outcome, 'error')

    def test_ineligible_invoke_has_no_consent_prompt_or_dispatch(self):
        from dataclasses import replace
        item = replace(BUTTON, role='Button', ops=frozenset({'Invoke'}), toggle=-1)
        scene = replace(SCENE, items=(item,))
        s = Session(WINDOW, None, None)
        s.scene = scene
        api = Mock()
        api.snapshot.return_value = scene
        api.refs = {item.uid: Mock(CurrentIsPassword=False)}
        api.require_invoke.side_effect = Refused('Manual operation')
        with patch.object(Window, 'valid', return_value=True), patch.object(s, '_approve') as review:
            worker = Thread(target=s._apartment, args=(api,))
            worker.start()
            try:
                with self.assertRaisesRegex(Refused, 'Manual operation'):
                    s._dispatch(Action('invoke', item), scene, lambda: True)
                review.assert_not_called()
                self.assertEqual(s.sent, 0)
                api.require_invoke.assert_called_once_with(WINDOW, item)
            finally:
                s.cancel()
                worker.join()


if __name__ == '__main__':
    unittest.main()
