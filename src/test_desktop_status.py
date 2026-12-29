"""Replay status interleavings without a GUI, input devices or child processes."""
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
from queue import Queue
import sys
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


def host_type():
    imports = ('comtypes', 'pywin32_bootstrap', 'win32api', 'win32event',
               'PySide6.QtCore', 'PySide6.QtWidgets', 'desk_audio', 'desk_resident',
               'desk_session', 'desk_ui')
    with patch.dict(sys.modules, {name: Mock() for name in imports}), patch.dict(os.environ):
        source = Path(__file__).with_name('imperio_desktop.py')
        spec = spec_from_file_location('desktop_status_subject', source)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.Host


class Status(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Host = host_type()

    def setUp(self):
        host = self.host = self.Host.__new__(self.Host)
        host.event = host.session = host.memory = host.armed = None
        host.draining = []
        host.pool = Mock(status=Queue())
        host.pool.worker.proc.poll.return_value = None
        host.pool.available.return_value = True
        self.panel = host.panel = Mock(enabled=True, state='loading', prefs=SimpleNamespace(standby=0))
        self.panel.ready.side_effect = lambda: setattr(self.panel, 'enabled', True)
        self.panel.model_state.side_effect = lambda phase, *args: setattr(self.panel, 'state', phase)

    def deliver(self, *states):
        for state in states:
            self.host.pool.status.put((state, ''))
        self.host.refresh()

    def test_locked_profile_defers_models_and_capture_until_recovery(self):
        panel = Mock(warning=True, prefs=SimpleNamespace(warm=True, backend='auto'))
        pool = Mock()
        with patch.dict(self.Host.__init__.__globals__, Panel=Mock(return_value=panel),
                        Resident=Mock(return_value=pool), QTimer=Mock()):
            host = self.Host(Mock(), source=Mock())
            host.models(True)
            self.assertFalse(host.start())
            host.source.assert_not_called()
            pool.request.assert_not_called()
            panel.warning = False
            panel.prefs = SimpleNamespace(warm=False, backend='cpu')
            host.changed(panel.prefs)
            self.assertFalse(host.awaiting_settings)
            pool.request.assert_called_once_with(False, 'cpu')

    def answer(self):
        s = self.host.session = Mock(outcome='done', message='evidence', feedback='',
                                    arm_answer=Event(), answer_armed=Event(), done=Event(),
                                    intermediate=None)
        self.host.capture = Mock()
        self.host.prompt = s.prompt = None
        s.answer = ((s.window, 'synthetic'),)
        s.arm_answer.set()
        return s

    def test_partial_navigation_reports_only_the_verified_effect_and_failure(self):
        s = self.answer()
        s.answer = None
        s.outcome = 'error'
        s.message = 'Не удалось прокрутить'
        s.feedback = 'Переключил вкладку'
        s.detail = 'Synthetic page title'
        self.host._finish(s)
        self.assertEqual(self.panel.update_status.call_args.args,
                         ('error','Переключил вкладку · Не удалось прокрутить'))
        self.assertIsNone(self.host.memory)
        self.assertEqual(self.panel.update_status.call_args.kwargs['feedback'],'')

    def test_no_late_registration_on_retired_session(self):
        s = self.answer()
        s.done.set()
        self.deliver()
        self.assertFalse(s.answer_armed.is_set())
        self.assertIsNone(self.host.memory)
        args = self.panel.update_status.call_args.args
        self.assertEqual(args[0], 'error')
        self.assertNotIn(s.message, args)

    def test_answer_watch_is_not_recreated_at_presentation(self):
        s = self.answer()
        watch = Mock()
        with patch.dict(self.Host.refresh.__globals__, AnswerScope=Mock(return_value=watch)) as ns:
            self.deliver()
            self.assertTrue(s.answer_armed.is_set())
            s.done.set()
            self.panel.scope = watch
            self.deliver()
            ns['AnswerScope'].assert_called_once()
        self.assertIs(self.panel.update_status.call_args.kwargs['scope'], watch)
        self.assertIsNone(self.host.armed)
        watch.close.assert_not_called()

    def intermediate(self):
        s = self.answer()
        s.flushed.is_set.return_value = s.released.is_set.return_value = True
        s.detail = 'Synthetic text'
        watch = Mock()
        p = self.panel
        p.busy, p.closing, p.prompt, p.scope, p.words = True, False, None, None, ''
        p.isVisible.return_value = True
        p.windowHandle.return_value.isExposed.return_value = True
        p.visibleRegion.return_value.isEmpty.return_value = False
        p.reading_ms.return_value = 5000
        p.in_scope.return_value = True
        def display(phase, text, *, scope):
            p.phase, p.words, p.scope = phase, text, scope
        def hide():
            p.words, p.scope = '', None
            p.isVisible.return_value = False
        p.present.side_effect = display
        p.clear.side_effect = hide
        s.intermediate = item = SimpleNamespace(
            read=Event(), hidden=Event(), verified=Event(), until=None, answer=s.answer)
        p.fully_painted = False
        with patch.dict(self.Host.refresh.__globals__, AnswerScope=Mock(return_value=watch)):
            self.deliver()
        return s, item, watch

    def test_intermediate_read_holds_until_paint_and_second_source_check(self):
        s, item, watch = self.intermediate()
        self.assertIs(self.panel.scope, watch)
        self.assertIsNone(item.until)
        self.assertFalse(item.read.is_set())
        self.panel.fully_painted = True
        with patch.dict(self.Host.refresh.__globals__, monotonic=lambda: 1.):
            self.deliver()
        self.assertEqual(item.until,6.)
        with patch.dict(self.Host.refresh.__globals__, monotonic=lambda: 6.):
            self.deliver()
            self.assertTrue(item.read.is_set())
            self.assertFalse(item.hidden.is_set())
            self.assertEqual(self.panel.words,s.detail)
            item.verified.set()
            self.deliver()
        self.assertTrue(item.hidden.is_set())
        self.assertFalse(self.panel.words)
        self.assertTrue(self.panel.busy)
        self.assertFalse(s.arm_answer.is_set() or s.answer_armed.is_set())
        self.assertIsNone(s.intermediate)
        self.assertIsNone(self.host.armed)
        self.panel.update_status.assert_not_called()

    def test_hidden_read_never_acknowledged_on_revocation(self):
        for fault in ('scope', 'lock', 'hidden', 'clear', 'request'):
            with self.subTest(fault=fault):
                self.setUp()
                s, item, watch = self.intermediate()
                self.panel.fully_painted = True
                item.verified.set()
                item.until = 0.
                if fault == 'scope':
                    self.panel.in_scope.return_value = False
                elif fault == 'lock':
                    self.panel.lock_sink = None
                elif fault == 'hidden':
                    self.panel.isVisible.return_value = False
                elif fault == 'clear':
                    self.panel.clear.side_effect = None
                else:
                    s.answer = None
                self.deliver()
                self.assertFalse(item.hidden.is_set())
                s.cancel.assert_called_once()

    def test_intermediate_read_requires_exposure_before_and_through_delivery(self):
        for stage in ('reading', 'verifying', 'verified'):
            with self.subTest(stage=stage):
                self.setUp()
                s, item, _ = self.intermediate()
                self.panel.fully_painted = True
                self.panel.windowHandle.return_value.isExposed.return_value = False
                self.deliver()
                self.assertIsNone(item.until)
                self.assertFalse(item.read.is_set())
                s.cancel.assert_not_called()
                self.panel.windowHandle.return_value.isExposed.return_value = True
                with patch.dict(self.Host.refresh.__globals__, monotonic=lambda: 1.):
                    self.deliver()
                    self.assertEqual(item.until, 6.)
                with patch.dict(self.Host.refresh.__globals__, monotonic=lambda: 6.):
                    if stage != 'reading':
                        self.deliver()
                        self.assertTrue(item.read.is_set())
                    if stage == 'verified':
                        item.verified.set()
                        self.panel.visibleRegion.return_value.isEmpty.return_value = True
                    elif stage == 'verifying':
                        self.panel.windowHandle.return_value = None
                    else:
                        self.panel.windowHandle.return_value.isExposed.return_value = False
                    self.deliver()
                s.cancel.assert_called_once()
                self.assertFalse(item.hidden.is_set())
                if stage == 'reading':
                    self.assertFalse(item.read.is_set())
                self.assertFalse(self.panel.words)

    def test_revoked_answer_has_no_text_or_lingering_scope(self):
        for cancel in (False, True):
            s = self.answer()
            watch = Mock()
            self.panel.in_scope.return_value = True
            with patch.dict(self.Host.refresh.__globals__, AnswerScope=Mock(return_value=watch)):
                self.deliver()
            self.panel.in_scope.return_value = False
            if cancel:
                self.host.cancel()
            else:
                s.done.set()
                self.deliver()
                self.assertEqual(self.panel.update_status.call_args.args[0], 'error')
                self.assertNotIn(s.message, self.panel.update_status.call_args.args)
            watch.close.assert_called_once()
            self.assertIsNone(self.host.memory)
            self.assertIsNone(self.host.armed)

    def test_device_drain_cannot_delay_request_to_retire_children(self):
        events = []
        host = self.host
        host.closing, host.timer = False, Mock()
        session, capture = Mock(), Mock()
        host.draining = [(session,capture)]
        for component, method, label in (
                (host.pool.worker,'interrupt','speech'),
                (host.pool.engine,'cancel','cancel pending'),
                (host.pool,'interrupt','retire models'),
                (capture,'join','wait device'),(session,'join','wait session'),
                (session,'discard','clear'),(host.pool,'close','wait models')):
            getattr(component,method).side_effect = lambda value=label: events.append(value)
        host.close()
        host.close()
        self.assertEqual(events, ['speech','cancel pending','retire models',
                                  'wait device','wait session','clear','wait models'])
        self.assertFalse(host.draining)

    def test_speech_exit_during_language_load_or_unload(self):
        self.host.pool.worker.proc.poll.return_value = 1
        self.deliver()
        self.assertFalse(self.panel.enabled)
        self.assertEqual(self.panel.state, 'error')
        for state in ('ready', 'off'):
            with self.subTest(state=state):
                self.deliver(state)
                self.assertFalse(self.panel.enabled)
                self.assertEqual(self.panel.state, 'error')

    def test_worker_exited_before_speech_ready_reached_ui(self):
        self.panel.enabled = False
        self.host.pool.worker.proc.poll.return_value = 1
        self.deliver('asr', 'ready')
        self.panel.ready.assert_not_called()
        self.assertEqual(self.panel.state, 'error')
        self.assertFalse(self.panel.enabled)

    def test_dead_worker_does_not_publish_even_a_transient_ready_state(self):
        self.host.pool.worker.proc.poll.return_value = 1
        self.deliver('ready', 'off')
        self.assertEqual([call.args[0] for call in self.panel.model_state.call_args_list], ['error'])
        self.assertFalse(self.panel.enabled)

    def test_only_a_live_speech_notification_restores_activation(self):
        self.host.pool.worker.proc.poll.return_value = 1
        self.deliver()
        self.host.pool.worker = Mock()
        self.host.pool.worker.proc.poll.return_value = None
        self.deliver('ready')
        self.assertFalse(self.panel.enabled)
        self.assertEqual(self.panel.state, 'error')
        self.deliver('asr', 'ready')
        self.assertTrue(self.panel.enabled)
        self.assertEqual(self.panel.state, 'ready')

    def test_standby_and_return_leave_live_speech_available(self):
        self.deliver('off')
        self.assertTrue(self.panel.enabled)
        self.assertEqual(self.panel.state, 'off')
        self.deliver('ready')
        self.assertTrue(self.panel.enabled)
        self.assertEqual(self.panel.state, 'ready')
        self.panel.ready.assert_not_called()


if __name__ == '__main__':
    unittest.main()
