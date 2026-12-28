"""Replay status interleavings without a GUI, input devices or child processes."""
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
from queue import Queue
import sys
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
        host.event = host.session = host.memory = None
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
