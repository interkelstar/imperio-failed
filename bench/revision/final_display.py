"""Inert replay by default. Explicit --qt also paints on an exclusive desktop.

The optional fixture uses a real overlay and a local blank source. No microphone,
raw input, model, browser, persisted preferences or native answer subscription.
Use answer_handoff.py separately to exercise that native subscription.
"""
import ast
from pathlib import Path
from queue import Queue
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch


SRC = Path(__file__).resolve().parents[2] / 'src'
sys.path.insert(0, str(SRC))
from test_desktop_status import host_type


def methods(file, name, selected, **imports):
    """Use actual methods with inert bases instead of importing native modules."""
    path = SRC / file
    tree = ast.parse(path.read_bytes(), str(path))
    cls, = [item for item in tree.body if isinstance(item, ast.ClassDef) and item.name == name]
    cls.body = [f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name in selected]
    assert {f.name for f in cls.body} == set(selected)
    tree.body = [cls]
    exec(compile(tree, str(path), 'exec'), imports)
    return imports[name]


class Scope:
    valid = True
    closed = False

    def __call__(self):
        return self.valid and not self.closed

    def close(self):
        self.closed = True


class Surface:
    busy = enabled = native = visible = exposed = True
    closing_app = closing = context = clipped = False
    previous = scope = prompt = None
    lock_sink = 1
    state = 'ready'
    prefs = SimpleNamespace(standby=0, mic='')

    def __init__(self):
        self.keys = Mock(listening=False)
        self.refresh, self.dismiss, self.shutdown = Mock(), Mock(), Mock()
        self.watch, self.expire = Mock(), Mock()
        self.expire.isActive.return_value = True

    def present(self, phase, text, *, timeout, scope=None):
        self.phase, self.words, self.scope = phase, text, scope
        if self.clipped and phase == 'done':
            self.phase, self.words, self.scope = 'error', 'Layout failure', None
        self.visible = True
        self.fully_painted = False
        self.expire.start(timeout)

    def clear(self):
        self.scope = None
        self.words, self.phase = '', 'idle'
        self.fully_painted = self.visible = False

    def isVisible(self):
        return self.visible

    def windowHandle(self):
        return SimpleNamespace(isExposed=lambda: self.exposed)

    def visibleRegion(self):
        return SimpleNamespace(isEmpty=lambda: not self.visible)


class FinalDisplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Host = host_type()
        cls.Panel = methods('desk_ui.py', 'Panel',
                            ('in_scope', 'interrupt', 'clear', 'present', 'update_status',
                             'answer_state', 'reading_ms'),
                            Overlay=Surface, AnswerScope=Scope, plain=str.strip)

    def setUp(self):
        self.h = host = self.Host.__new__(self.Host)
        self.p = host.panel = self.Panel()
        self.p.cancel = host.cancel
        self.s = host.session = Mock(outcome='done', message='Synthetic evidence', feedback='',
                                     answer=object(), threads=[], prompt=None)
        self.s.memory = SimpleNamespace(when=time.monotonic())
        host.capture, host.timer, host.pool = Mock(), Mock(), Mock(status=Queue())
        host.pool.worker.proc.poll.return_value = None
        host.capture.is_alive.return_value = False
        host.event = host.memory = host.prompt = None
        host.draining, host.closing = [], False
        self.scope = Scope()
        host.armed = self.s.answer, self.scope

    def present(self):
        self.h._finish(self.s)
        self.assertEqual(self.h.delivery, 'pending')
        self.assertIsNone(self.h.session)
        self.assertIsNone(self.h.memory)
        self.assertIs(self.p.scope, self.scope)
        self.assertFalse(self.p.busy)
        self.p.keys.finish.assert_called_once()
        self.assertNotIn(self.s.message, str(self.h.pending_display))

    def test_retirement_precedes_exposed_complete_frame(self):
        self.present()
        self.h.refresh()
        self.s.discard.assert_called_once()
        self.assertIsNone(self.h.memory)
        self.p.exposed, self.p.fully_painted = False, True
        self.h.refresh()
        self.assertEqual(self.h.delivery, 'pending')
        self.assertIsNone(self.h.memory)
        self.p.exposed = True
        self.h.refresh()
        self.h.refresh()
        self.assertEqual(self.h.delivery, 'shown')
        self.assertIs(self.h.memory, self.s.memory)
        self.assertEqual(self.p.expire.start.call_count, 2)
        self.p.expire.start.assert_called_with()
        self.assertIsNone(self.h.pending_display)
        self.p.interrupt()
        self.assertTrue(self.scope.closed)
        self.assertIsNone(self.h.memory)

    def test_no_display_credit_for_preflight_or_layout_failure(self):
        for problem in ('scope', 'blank', 'clipped', 'lock'):
            with self.subTest(problem=problem):
                self.setUp()
                if problem == 'scope':
                    self.scope.valid = False
                elif problem == 'blank':
                    self.s.message = '  '
                elif problem == 'clipped':
                    self.p.clipped = True
                else:
                    self.p.lock_sink = None
                self.h._finish(self.s)
                self.assertEqual(self.s.outcome, 'done')
                self.assertEqual(self.h.delivery, 'failed')
                self.assertEqual(self.p.phase, 'error')
                self.assertNotIn('evidence', self.p.words)
                self.assertTrue(self.scope.closed)
                self.assertIsNone(self.h.pending_display)
                self.assertIsNone(self.h.memory)

    def test_revocation_or_expiry_before_acknowledgement(self):
        for problem in ('scope', 'hidden', 'lock', 'fading', 'expired', 'replaced'):
            with self.subTest(problem=problem):
                self.setUp()
                self.present()
                if problem == 'scope':
                    self.scope.valid = False
                elif problem == 'hidden':
                    self.p.visible = False
                elif problem == 'lock':
                    self.p.lock_sink = None
                elif problem == 'fading':
                    self.p.closing = True
                elif problem == 'expired':
                    self.p.expire.isActive.return_value = False
                else:
                    self.p.present('done', 'Different', timeout=5000, scope=self.scope)
                self.p.fully_painted = True
                self.h.refresh()
                self.assertEqual(self.h.delivery, 'failed')
                self.assertIsNone(self.h.memory)
                self.assertTrue(self.scope.closed)
                self.assertEqual(self.p.phase, 'error')
                self.assertNotIn(self.s.message, self.p.words)

    def test_cancel_shutdown_and_new_gesture_do_not_wait_for_paint(self):
        for mode in ('interrupt', 'close', 'start'):
            with self.subTest(mode=mode):
                self.setUp()
                self.present()
                if mode == 'start':
                    self.p.clear()  # The key handler clears a terminal frame before start.
                    self.h.want_loaded, self.h.source, self.h.report = True, Mock(), None
                    with patch.dict(self.Host.start.__globals__, Window=Mock(), Thread=Mock(),
                                    Session=Mock()) as env:
                        self.assertTrue(self.h.start())
                        self.assertIsNone(env['Session'].call_args.kwargs['memory'])
                elif mode == 'close':
                    self.h.close()
                    self.h.pool.close.assert_called_once()
                else:
                    self.p.interrupt()
                    self.assertEqual(self.h.delivery, 'cancelled')
                self.p.fully_painted = True
                self.h._check_display()
                self.assertTrue(self.scope.closed)
                self.assertIsNone(self.h.pending_display)
                self.assertIsNone(self.h.memory)

    def test_navigation_without_answer_still_retires_immediately(self):
        self.h.armed = self.s.answer = None
        self.s.message = ''
        self.h._finish(self.s)
        self.assertIs(self.h.memory, self.s.memory)
        self.assertIsNone(self.h.delivery)
        self.assertIsNone(self.h.pending_display)

    def test_partial_or_inactive_paint_is_insufficient(self):
        painter, region = MagicMock(), Mock()
        overlay = methods('desk_surface.py', 'Overlay', ('paintEvent',), QWidget=object,
                          QPainter=painter, QRegion=region, Qt=Mock(), bubble=Mock(), time=time)
        p = overlay()
        p.phase, p.words, p.alpha, p.fully_painted = 'done', 'Synthetic', 1., False
        p.growth = p.extra = p.amplitude = 0.
        p.top = p.closing = False
        p.span = p.target_span = 140
        p.body, p.rect = Mock(), Mock()
        missing = region.return_value.subtracted.return_value
        missing.isEmpty.return_value = False
        p.paintEvent(Mock())
        self.assertFalse(p.fully_painted)
        missing.isEmpty.return_value = True
        p.paintEvent(Mock())
        self.assertTrue(p.fully_painted)
        painter.return_value.__enter__.return_value.isActive.return_value = False
        p.paintEvent(Mock())
        self.assertFalse(p.fully_painted)


def qt_probe():
    if (Path(sys.executable).resolve() != SRC.parent/'.local/py/python.exe'
            or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize):
        raise RuntimeError('Use the development interpreter with -I -B -X utf8')
    Host = host_type()
    import pywin32_bootstrap
    import win32api
    import win32event
    import win32gui
    from PySide6.QtCore import QRect
    from PySide6.QtWidgets import QApplication, QLabel
    import desk_ui
    import desk_surface
    from desk_preferences import Choices

    for module in (desk_ui, desk_surface):
        assert Path(module.__file__).resolve() == SRC/(module.__name__+'.py')
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    source = panel = None
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another input owner')
        app = QApplication([])
        source = QLabel('Imperio synthetic display check')
        source.resize(360, 180)
        hwnd = int(source.winId())
        source.show()
        source.raise_()
        source.activateWindow()
        def focused():
            return win32gui.GetForegroundWindow() == hwnd
        deadline = time.monotonic() + 2
        while not focused() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(.005)
        assert focused()
        host = Host.__new__(Host)
        host.pool = Mock()
        host.draining = []
        host.armed = host.memory = None
        host.closing = False
        disabled = lambda: False
        panel = host.panel = desk_ui.Panel(disabled, disabled, host.cancel, disabled, focused,
                                           inputs=lambda *_: [], native=False, prefs=Choices(),
                                           welcome=False)
        assert not panel.persist and panel.raw is None and not panel.lock_sink
        message = 'A synthetic answer on a single page. ' * 6 + 'Visible end.'

        def finish():
            assert focused() and host.memory is None
            panel.update_status('work', '...')
            host.capture = Mock()
            host.capture.is_alive.return_value = False
            host.session = Mock(outcome='done', message=message, answer=object(), threads=[],
                                feedback='', window=SimpleNamespace(valid=focused), memory=object())
            host._finish(host.session)
            host._drain()
            assert host.memory is None and host.session is None

        for position in ('capsule', 'top'):
            assert panel.apply(Choices(position=position))
            finish()
            start = time.monotonic()
            while host.delivery == 'pending' and time.monotonic()-start < 3:
                app.processEvents()
                assert focused()
                host._check_display()
                time.sleep(.005)
            assert host.delivery == 'shown' and host.memory and panel.fully_painted
            assert panel.phase == 'done' and desk_surface.plain(panel.words) == message
            assert panel.scope is focused and panel.top == (position == 'top')
            print(position, 'shown', round((time.monotonic()-start)*1000), 'ms')
            panel.interrupt()
            assert not panel.words and not host.memory
        finish()
        panel.interrupt()
        app.processEvents()
        assert host.delivery == 'cancelled' and not host.memory and not panel.words
        with patch.object(desk_surface, 'active_area', return_value=QRect(0, 0, 170, 80)):
            finish()
            assert panel.phase == 'error' and host.delivery == 'failed' and not host.memory
        print('Cancellation and layout rejection verified')
    finally:
        if panel:
            panel.shutdown()
        if source:
            source.close()
        lock.Close()


if __name__ == '__main__':
    if sys.argv[1:] == ['--qt']:
        qt_probe()
    else:
        unittest.main()
