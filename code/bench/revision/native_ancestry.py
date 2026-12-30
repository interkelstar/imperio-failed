"""Inert native provider tests by default. --live uses an owned disposable Win32 fixture only."""
from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from ancestry import element
from desk_access import Access, Changed, PROPS, Refused, U, Window


def batch(items):
    return SimpleNamespace(Length=len(items), GetElement=items.__getitem__)


class NoName:
    """Fail if Python extracts the name of any excluded descendant."""

    def __init__(self, source):
        self.source = source

    def __getattr__(self, key):
        if key == 'CachedName':
            raise AssertionError('Edit content read')
        return getattr(self.source, key)


class NativeAncestry(unittest.TestCase):
    def setUp(self):
        self.valid = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.enterContext(patch('desk_access.win32gui.GetWindowText', return_value='Fixture'))
        self.window = Window(3, 5, 'fixture.exe', 'Test')
        self.root = element(1, 'Window')
        self.root.CurrentControlType = U.UIA_WindowControlTypeId
        self.root.GetRuntimeId = Mock(return_value=(1,))
        self.root.FindFirst = Mock(return_value=None)
        self.root.FindAllBuildCache = Mock(side_effect=self.query)
        self.group = element(2, 'Group', self.root)
        self.text = element(3, 'Text', self.group)
        self.button = element(4, 'Button', self.group, IsInvokePatternAvailable=True)
        self.rows = [self.group, self.text, self.button]
        self.fields = []
        self.api = Mock()
        self.api.CreateCacheRequest.side_effect = lambda: Mock()
        self.api.CreatePropertyCondition.side_effect = lambda key, value: (key, value)
        self.api.ElementFromHandle.return_value = self.root
        self.api.CompareElements.side_effect = lambda a, b: a is b
        self.walk = self.api.RawViewWalker.GetParentElementBuildCache
        self.walk.side_effect = self.parent
        with patch('desk_access.automation_client', return_value=self.api):
            self.access = Access()

    def query(self, scope, condition, request):
        self.assertEqual(scope, U.TreeScope_Descendants)
        if condition is self.access.filter:
            self.assertIs(request, self.access.cache)
            return batch(self.rows)
        self.assertEqual(condition, (PROPS['ControlType'], U.UIA_EditControlTypeId))
        self.assertIs(request, self.access.edit_structure)
        self.assertEqual(request.TreeScope, U.TreeScope_Element | U.TreeScope_Children)
        self.assertIs(request.TreeFilter, self.api.RawViewCondition)
        return batch(self.fields)

    def parent(self, node, request):
        self.assertIs(request, self.access.structure)
        return node.parent

    def edit(self, key, parent, descendants):
        edit = element(key, 'Edit', parent)
        edit.GetCachedChildren = Mock(return_value=batch(descendants[:1]))
        edit.FindAllBuildCache = Mock(return_value=batch(descendants))
        self.fields.append(edit)
        return edit

    def observe(self):
        self.scene = self.access.snapshot(self.window)
        self.item = self.scene.by_id((3,))

    def verify(self):
        self.access.require_document(self.scene, self.item)

    def test_native_parent_chain_reaches_exact_root(self):
        self.observe()
        self.verify()
        self.assertEqual(self.walk.call_count, 2)
        self.text.BuildUpdatedCache.assert_called_once()
        self.assertEqual(self.api.ElementFromHandle.call_args.args, (3,))
        props = [call.args[0] for call in self.access.structure.AddProperty.call_args_list]
        self.assertCountEqual(props, [PROPS[k] for k in ('ControlType', 'IsPassword', 'RuntimeId')])

    def test_unrelated_editor_descendants_never_reach_a_scene(self):
        outer = self.edit(10, self.root, [])
        inner = self.edit(11, outer, [])
        private = NoName(element(12, 'Text', inner))
        private_button = NoName(element(13, 'Button', outer, IsInvokePatternAvailable=True))
        outer.GetCachedChildren.return_value = batch([inner, private_button])
        outer.FindAllBuildCache.return_value = batch([inner, private, private_button])
        self.rows += [private, private_button]
        self.observe()
        self.assertEqual([i.uid for i in self.scene.items], [(2,), (3,), (4,)])
        self.assertEqual(self.scene.items, self.scene.body)
        self.assertEqual(self.scene.by_id((4,)).ops, {'Invoke'})
        self.assertEqual(set(self.access.refs), {(2,), (3,), (4,)})
        self.walk.assert_not_called()
        inner.FindAllBuildCache.assert_not_called()
        outer.FindAllBuildCache.assert_called_once_with(
            U.TreeScope_Descendants, self.api.RawViewCondition, self.access.structure)
        self.verify()

    def test_plain_fields_do_not_trigger_per_field_provider_queries(self):
        fields = [self.edit(i+20, self.root, []) for i in range(90)]
        self.rows += [element(i+500, 'Text', self.group) for i in range(300)]
        self.observe()
        self.assertEqual(len(self.scene.items), 303)
        self.assertEqual(self.root.FindAllBuildCache.call_count, 2)
        self.walk.assert_not_called()
        for field in fields:
            field.FindAllBuildCache.assert_not_called()
        self.verify()

    def test_editor_identity_collision_cannot_publish_either_element(self):
        self.edit(10, self.root, [NoName(element(3, 'Text'))])
        self.observe()
        self.assertIsNone(self.item)
        self.assertNotIn((3,), self.access.refs)

    def test_edit_lost_a_child_during_enumeration(self):
        private = NoName(element(99, 'Text'))
        self.rows.append(private)
        edit = self.edit(10, self.root, [private])
        edit.FindAllBuildCache.return_value = batch([element(105, 'Group')])
        with self.assertRaises(Changed):
            self.observe()
        self.assertIsNone(self.access._latest)

    def test_ancestor_aliasing_editor_branch_must_not_bind(self):
        self.edit(10, self.root, [element(2, 'Text')])
        self.observe()
        with self.assertRaises(Changed):
            self.verify()

    def test_invalid_or_faulting_editor_metadata(self):
        unknown = element(12, 'Text')
        unknown.GetCachedPropertyValue = lambda key: ()
        edit = self.edit(10, self.root, [unknown])
        with self.assertRaises(Changed):
            self.observe()
        edit.FindAllBuildCache.side_effect = OSError('provider details')
        with self.assertRaisesRegex(Refused, 'поля ввода'):
            self.observe()
        edit.FindAllBuildCache.side_effect = InterruptedError
        with self.assertRaises(InterruptedError):
            self.observe()

    def test_password_in_edit_or_descendant(self):
        child = NoName(element(12, 'Text'))
        edit = self.edit(10, self.root, [child])
        for node in (edit, child):
            node.CachedIsPassword = True
            with self.assertRaisesRegex(Refused, 'Защищённое'):
                self.observe()
            node.CachedIsPassword = False

    def test_same_id_other_root_and_same_root_new_id(self):
        self.observe()
        self.group.parent = element(1, 'Window')
        with self.assertRaises(Changed):
            self.verify()
        self.group.parent = self.root
        self.root.GetRuntimeId.return_value = (7,)
        with self.assertRaises(Changed):
            self.verify()

    def test_replaced_foreground_provider_and_lost_focus(self):
        self.observe()
        self.api.ElementFromHandle.side_effect = [self.root, element(1, 'Window')]
        with self.assertRaises(Refused):
            self.verify()
        self.api.ElementFromHandle.side_effect = None
        self.valid.side_effect = [True, False]
        with self.assertRaises(Changed):
            self.verify()

    def test_intermediate_document_does_not_end_the_walk(self):
        page = element(10, 'Document', self.root)
        self.group.parent = page
        self.observe()
        self.verify()
        for role in ('Window', 'Edit'):
            page.parent = element(11, role, self.root)
            with self.assertRaises(Changed):
                self.verify()
        page.parent = self.root
        page.CachedIsPassword = True
        with self.assertRaisesRegex(Refused, 'Защищённое'):
            self.verify()

    def test_id_collision_anywhere_on_path_including_skipped_rows(self):
        for uid in (1, 2, 3):
            with self.subTest(uid=uid):
                self.rows.append(element(uid, 'Separator', self.root))
                self.observe()
                with self.assertRaises(Changed):
                    self.verify()
                self.rows.pop()

    def test_cancel_stale_or_incomplete_snapshot(self):
        self.observe()
        self.access.cancelled = lambda: self.walk.called
        with self.assertRaises(InterruptedError):
            self.verify()
        self.assertEqual(self.walk.call_count, 1)
        self.access.cancelled = None
        self.access.snapshot(self.window)
        with self.assertRaises(Changed):
            self.verify()
        self.observe()
        self.access._latest = self.scene = replace(self.scene, incomplete=True)
        with self.assertRaises(Changed):
            self.verify()

    def test_changed_text_and_missing_or_cyclic_parent(self):
        self.observe()
        self.text.CachedName = 'Replaced'
        with self.assertRaises(Changed):
            self.verify()
        self.text.BuildUpdatedCache.reset_mock()
        for parent in (None, self.text):
            self.group.parent = parent
            with self.assertRaises(Changed):
                self.verify()
        self.text.BuildUpdatedCache.assert_not_called()


def fixture():
    """Only invoked by --live in its private child. Plain native child HWNDs."""
    import json
    import os
    import win32api
    import win32con as wc
    import win32gui as gui

    def close(hwnd, msg, wp, lp):
        gui.PostQuitMessage(0)
        return 0

    instance = win32api.GetModuleHandle(None)
    cls = gui.WNDCLASS()
    cls.hInstance = instance
    cls.lpszClassName = 'ImperioNativeEvidence' + str(os.getpid())
    cls.lpfnWndProc = {wc.WM_DESTROY: close}
    cls.hbrBackground = wc.COLOR_WINDOW+1
    gui.RegisterClass(cls)
    hwnd = gui.CreateWindowEx(0, cls.lpszClassName, 'Synthetic evidence', wc.WS_OVERLAPPEDWINDOW,
                              60, 60, 510, 270, 0, 0, instance, None)

    def child(kind, text, y, parent, height=28):
        return gui.CreateWindowEx(0, kind, text, wc.WS_CHILD | wc.WS_VISIBLE | wc.WS_BORDER,
                                  12, y, 400, height, parent, 0, instance, None)
    child('STATIC', 'Outside the editor', 15, hwnd)
    edit = child('EDIT', '', 58, hwnd, height=85)
    nested = child('STATIC', 'Child of the editor', 12, edit)
    child('BUTTON', 'Unrelated control', 165, hwnd)
    gui.ShowWindow(hwnd, wc.SW_SHOWNORMAL)
    gui.UpdateWindow(hwnd)
    print(json.dumps([hwnd, edit, nested]), flush=True)
    gui.PumpMessages()


def live():
    """Observe only our own fixture. Do not send input or follow another HWND."""
    import json
    from queue import Queue
    import subprocess
    from threading import Thread
    from time import monotonic, sleep
    from focus import owner
    from next_child import keep_child_local
    import win32con
    import win32gui
    proc = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', HERE, '--fixture'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    job = hwnd = None
    try:
        job = keep_child_local(proc)
        output = Queue()
        Thread(target=lambda: output.put(proc.stdout.readline()), daemon=True).start()
        hwnd, edit, nested = json.loads(output.get(timeout=10))
        if not all(owner(h) == proc.pid for h in (hwnd, edit, nested)):
            raise RuntimeError('Foreign fixture handle')
        window = Window.identify(hwnd)
        limit = monotonic()+4
        while not window.valid() and monotonic() < limit:
            sleep(.04)
        if not window.valid() or window.pid != proc.pid or window.browser:
            raise RuntimeError('No foreground fixture')
        access = Access()
        branch = access.api.ElementFromHandle(edit)
        if not window.valid() or branch.CurrentControlType != U.UIA_EditControlTypeId:
            raise RuntimeError('Missing field provider')
        raw = branch.FindAllBuildCache(U.TreeScope_Descendants, access.api.RawViewCondition,
                                       access.structure)
        ids = {tuple(raw.GetElement(i).GetCachedPropertyValue(PROPS['RuntimeId']) or ())
               for i in range(raw.Length)}
        scene = access.snapshot(window)
        text, = (i for i in scene.items if i.name == 'Outside the editor')
        access.require_document(scene, text)
        if (not window.valid() or any(i.uid in ids or i.name == 'Child of the editor'
                                     for i in scene.items)
                or not any(i.name == 'Unrelated control' and 'Invoke' in i.ops for i in scene.items)):
            raise RuntimeError('Unexpected fixture scope or evidence')
        print('Native text and sibling control verified. Editor descendant count', len(ids))
        if not ids:
            raise RuntimeError('Provider did not expose nested fixture content, test inconclusive')
    finally:
        if hwnd and proc.poll() is None and owner(hwnd) == proc.pid:
            try:
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                proc.wait(2)
            except (subprocess.TimeoutExpired, win32gui.error):
                pass
        if job:
            job.Close()
        elif proc.poll() is None:
            proc.terminate()
        proc.wait(5)
        proc.stdout.close()


if __name__ == '__main__':
    if sys.argv[1:] == ['--live']:
        live()
    elif sys.argv[1:] == ['--fixture']:
        fixture()
    else:
        unittest.main()
