"""Synthetic activation audit. No GUI imports, native event sink, devices or profile.

Run with either embedded python.exe -I -B -S -X utf8. Read the actual gesture
class and panel methods from that interpreter's tree, without executing the
desktop modules' import-time Windows initialization. All samples are virtual.
"""
import ast
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


def definitions(stem, include):
    path = Path(sys.executable).resolve().parents[2]/'src'/(stem+'.py')
    tree = ast.parse(path.read_bytes(), str(path))
    tree.body = [node for node in tree.body if include(node)]
    exec(compile(tree, str(path), 'exec'), globals_)


def keys(node):
    if isinstance(node, ast.Assign):
        names = {n.id for n in ast.walk(node.targets[0]) if isinstance(n, ast.Name)}
        return bool(names & {'F8', 'ESC', 'HOLD_MS', 'MOD'})
    return isinstance(node, ast.ClassDef) and node.name == 'Gestures'


def panel(node):
    if isinstance(node, ast.FunctionDef):
        return node.name in {'_pressed', '_current_modifiers'}
    if isinstance(node, ast.ClassDef) and node.name == 'Panel':
        node.bases = []
        node.body = [m for m in node.body if isinstance(m, ast.FunctionDef)
                     and m.name in {'key', 'interrupt', 'reset', 'check', 'apply'}]
        return True
    return False


globals_ = {'__name__': __name__}
definitions('desk_keys', keys)
definitions('desk_ui', panel)
F8, ESC = globals_['F8'], globals_['ESC']
F9, SHIFT, J = 120, 16, 74


class Trial(globals_['Panel']):
    native = enabled = True
    persist = busy = context = closing_app = warning = False
    settings = prompt = scope = preferences = None
    words = ''

    def __init__(self, mode='both'):
        self.keys = globals_['Gestures']()
        self.prefs = SimpleNamespace(activation=mode, shortcuts=((F8, 0), (J, 6)))
        self.events = []
        self.physical = set()
        self.time = 0
        self.watch = SimpleNamespace(isActive=lambda: self.watching,
                                     start=lambda: setattr(self, 'watching', True),
                                     stop=lambda: setattr(self, 'watching', False))
        self.watching = False
        self.menu = SimpleNamespace(isVisible=lambda: False)
        self.focused = lambda: True
        self.start = lambda: self.events.append('start') or True
        self.cancel = lambda: self.events.append('cancel')
        self.release = lambda: self.events.append('release')
        self.present = self.refresh = self.clear = self.dismiss = lambda *a: None
        globals_['user'] = SimpleNamespace(
            GetAsyncKeyState=lambda k: 0x8000 if k in self.physical else 0)

    def packet(self, key, down=True, dropped=False):
        self.time += 20
        (self.physical.add if down else self.physical.discard)(key)
        if not dropped:
            self.key(key, down, self.time)

    def tick(self):
        self.time += 45
        if self.watching:
            self.check()


class ActivationAudit(unittest.TestCase):
    def test_locked_profile_cannot_arm_a_held_key_on_recovery(self):
        for mode in ('tap','hold','both'):
            with self.subTest(mode=mode):
                p = Trial(mode)
                p.warning = True
                p.packet(F8)
                p.tick()
                p.warning = False
                p.packet(F8)
                p.packet(F8,False)
                self.assertEqual(p.events,[])
                p.packet(F8)
                self.assertEqual(p.events,['start'])

    def test_plain_typing_interrupts_another_gesture_even_after_lost_break(self):
        # J alone is ordinary typing. Only Ctrl+Shift+J is an activation.
        for mode in ('tap', 'hold', 'both'):
            for lost in (False, True):
                with self.subTest(mode=mode, lost=lost):
                    p = Trial(mode)
                    p.packet(J)
                    p.packet(J, False, dropped=lost)
                    p.tick()
                    self.assertEqual(p.events, [])
                    p.packet(F8)
                    if mode != 'hold':
                        p.packet(F8, False)
                    self.assertEqual(p.events, ['start'])
                    self.assertTrue(p.busy and p.keys.listening)
                    p.packet(J)
                    p.packet(J, False)
                    self.assertEqual(p.events, ['start', 'cancel'])
                    self.assertFalse(p.busy or p.keys.listening)

    def test_reset_and_escape_leave_no_permission_for_repeats(self):
        for stop in ('reset', 'escape'):
            with self.subTest(stop=stop):
                p = Trial()
                p.packet(F8)
                if stop == 'reset':
                    p.reset()
                else:
                    p.packet(ESC)
                    p.packet(ESC, False)
                p.packet(F8)
                p.packet(F8, False, dropped=True)
                p.tick()
                p.packet(F8)
                p.packet(F8, False)
                self.assertEqual(p.events, ['start', 'cancel'])
                p.packet(F8)
                self.assertEqual(p.events, ['start', 'cancel', 'start'])

    def test_watchdog_modifier_repair_cannot_grant_a_later_repeat(self):
        p = Trial()
        p.packet(SHIFT)
        p.packet(F8)
        p.packet(SHIFT, False, dropped=True)
        p.tick()
        p.packet(F8)
        p.packet(F8, False)
        self.assertEqual(p.events, [])
        p.packet(F8)
        self.assertEqual(p.events, ['start'])

    def test_new_binding_while_held_requires_break_even_after_reset(self):
        p = Trial()
        p.packet(F9)
        self.assertTrue(p.apply(SimpleNamespace(activation='both', shortcuts=((F9, 0),))))
        p.packet(F9)
        p.reset()
        p.packet(F9)
        p.packet(F9, False)
        self.assertEqual(p.events, [])
        p.packet(F9)
        p.packet(ESC)
        self.assertEqual(p.events, ['start', 'cancel'])


if __name__ == '__main__':
    unittest.main()
