"""Only virtual event records. No desktop, raw input registration, microphone or actions."""
import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from desk_keys import F8, COPILOT, Gestures
from desk_preferences import Choices
from desk_ui import Panel


class Events:
    key = Panel.key
    interrupt = Panel.interrupt
    reset = Panel.reset
    check = Panel.check
    native = busy = context = closing_app = warning = False
    settings = prompt = scope = None
    enabled = True

    def __init__(self, prefs):
        self.prefs = prefs
        self.keys = Gestures()
        self.start, self.release, self.cancel = Mock(return_value=True), Mock(), Mock()
        self.menu, self.watch = Mock(), Mock()
        self.words = ''
        self.menu.isVisible.return_value = False
        self.focused = Mock(return_value=True)
        self.present, self.dismiss, self.clear, self.refresh = Mock(), Mock(), Mock(), Mock()

    def clean(self, key, mods):
        self.start.assert_not_called()
        assert not self.busy and not self.keys.listening
        for modifier in mods:
            self.key(modifier,True,610)
        self.key(key,True,620)
        self.start.assert_called_once()
        self.key(key,False,1100)
        self.interrupt()


class ActivationEdges(unittest.TestCase):
    def test_release_of_unrelated_modifier_must_not_qualify_autorepeat(self):
        for mode in ('tap','hold','both'):
            for key,mods,mask in ((F8,(),0),(F8,(17,),2),(COPILOT,(91,16),12),(74,(17,16),6)):
                with self.subTest(key=key,mask=mask,mode=mode):
                    unrelated = 16 if not mods else 18
                    p = Events(Choices(((key, mask),),activation=mode))
                    for mod in (*mods, unrelated):
                        p.key(mod,True,0)
                    p.key(key,True,10)
                    p.key(unrelated,False,400)
                    p.key(key,True,510)
                    p.key(key,False,550)
                    for mod in mods:
                        p.key(mod,False,560)
                    p.clean(key,mods)

    def test_late_modifier_is_not_a_second_press(self):
        p = Events(Choices(((F8,2),)))
        p.key(F8,True,0)
        p.key(17,True,30)
        p.key(F8,True,510)
        p.key(F8,False,550)
        p.key(17,False,560)
        p.clean(F8,(17,))

    def test_modifier_break_crosses_shortcut_editor(self):
        for active in (False,True):
            with self.subTest(active=active):
                p = Events(Choices(((F8,2),)))
                p.key(17,True,0)
                p.settings = Mock()
                p.settings.editor.isActiveWindow.return_value = active
                p.key(17,False,20)
                p.settings = None
                p.key(F8,True,50)
                p.key(F8,False,60)
                p.clean(F8,(17,))

    def test_editor_press_cannot_become_activation_on_close(self):
        for active in (False,True):
            with self.subTest(active=active):
                p = Events(Choices())
                p.settings = Mock()
                p.settings.editor.isActiveWindow.return_value = active
                p.key(F8,True,0)
                p.settings = None
                p.key(F8,True,510)
                p.key(F8,False,550)
                p.clean(F8,())

    def test_reset_during_rejected_press_is_not_a_fresh_key_down(self):
        p = Events(Choices())
        p.key(17,True,0)
        p.key(F8,True,10)
        p.reset()
        p.key(F8,True,510)
        p.key(F8,False,550)
        p.clean(F8,())

    def test_typing_does_not_accumulate_character_codes(self):
        p = Events(Choices(((F8,0),(74,6))))
        for key in range(32,112):
            p.key(key, True, 10)
        self.assertLessEqual(p.keys.held, {74})
        p.start.assert_not_called()

    def test_startup_with_primary_already_held_requires_break(self):
        p = Events(Choices())
        p.keys.reconcile(p.prefs, lambda key: key == F8)
        p.key(F8,True,510)
        p.key(F8,False,550)
        p.clean(F8,())

    def test_watchdog_cannot_clear_a_repeat_before_its_break(self):
        p = Events(Choices())
        p.key(17,True,0)
        p.key(F8,True,10)
        p.key(17,False,20)
        with patch.object(p,'native',True), patch('desk_ui.user') as user:
            user.GetAsyncKeyState.return_value = 0
            p.check()
            p.key(F8,True,510)
            p.key(F8,False,550)
        p.clean(F8,())

    def test_missing_modifier_edge_can_only_veto(self):
        for expected, tracked, sampled in ((0,(),17),(2,(17,),None),(2,(),17)):
            with self.subTest(expected=expected,tracked=tracked,sampled=sampled):
                p = Events(Choices(((F8,expected),)))
                with patch.object(p,'native',True), patch('desk_ui.user') as user:
                    user.GetAsyncKeyState.side_effect = lambda key: 0x8001 if key == sampled else 1
                    for mod in tracked:
                        p.key(mod,True,0)
                    p.key(F8,True,100)
                    for mod in tracked:
                        p.key(mod,False,120)
                    user.GetAsyncKeyState.side_effect = lambda key: 1
                    p.key(F8,True,510)
                    p.key(F8,False,550)
                p.clean(F8, (17,) if expected else ())

    def test_ordinary_native_shortcuts_with_matching_sample(self):
        for key,mods,mask in ((F8,(),0),(F8,(17,),2),(COPILOT,(91,16),12),(74,(17,16),6)):
            with self.subTest(key=key,mask=mask):
                p = Events(Choices(((key,mask),)))
                with patch.object(p,'native',True), patch('desk_ui.user') as user:
                    user.GetAsyncKeyState.side_effect = lambda k: 0x8000 if k in mods else 1
                    p.clean(key,mods)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    root = Path(sys.executable).resolve().parents[2]
    for name in ('desk_keys','desk_ui'):
        assert Path(sys.modules[name].__file__).resolve().parent == root/'src'
    unittest.main()
