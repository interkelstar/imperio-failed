"""One reviewed, inline UIA disclosure on the observing apartment."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass, replace
from time import monotonic, sleep

from comtypes import COMError
import win32gui

from desk_access import Changed, Item, PROPS, ROLES, Refused, Scene, U, owner, user
from desk_actions import Result, guard, same_content, unique_control
from desk_review import ReviewWatch


_START = {'expand': 0, 'collapse': 1}
_FORBIDDEN = {'Edit', 'Document', 'Window', 'Menu', 'MenuBar', 'MenuItem',
              'ComboBox', 'TabItem', 'ToolTip'}
_windows = c.WinDLL('user32', use_last_error=True)
_windows.GetWindow.argtypes = w.HWND, w.UINT
_windows.GetWindow.restype = w.HWND
_windows.GetLastActivePopup.argtypes = w.HWND,
_windows.GetLastActivePopup.restype = w.HWND


class _ThreadInfo(c.Structure):
    _fields_ = [('size', w.DWORD), ('flags', w.DWORD), ('active', w.HWND),
                ('focus', w.HWND), ('capture', w.HWND), ('menu', w.HWND),
                ('move', w.HWND), ('caret', w.HWND), ('rect', w.RECT)]


_windows.GetGUIThreadInfo.argtypes = w.DWORD, c.POINTER(_ThreadInfo)
_windows.GetGUIThreadInfo.restype = w.BOOL


def expandable(item, op):
    """Eligibility only. Never infer a state or invert a partially expanded row."""
    return bool(op in _START and item and item.role in ('TreeItem', 'Group')
                and item.uid and item.name and item.complete_name and item.area > 0
                and item.visible and item.enabled and 'ExpandCollapse' in item.ops
                and 'Toggle' not in item.ops and item.expanded == _START[op])


def _belongs(win, hwnd):
    # A UIA NativeWindowHandle property is a signed 32-bit value.
    hwnd = int(hwnd) & 0xffffffff
    if not hwnd or owner(hwnd) != win.pid or user.GetAncestor(hwnd, 2) != win.hwnd:
        raise Changed()


def _inside(win, client, row):
    left, top, right, bottom = row.box
    if not (client[0] <= left < right <= client[2] and client[1] <= top < bottom <= client[3]):
        raise Changed()
    _belongs(win, win32gui.WindowFromPoint(row.center))


def _active_owner(win):
    hwnd = win.hwnd
    if (user.GetAncestor(hwnd, 3) != hwnd or not win32gui.IsWindowEnabled(hwnd)
            or not win32gui.IsWindowVisible(hwnd)):
        raise Changed()
    c.set_last_error(0)
    popup = _windows.GetWindow(hwnd, 6)  # GW_ENABLEDPOPUP
    if not popup and c.get_last_error():
        raise Changed()
    if popup and popup != hwnd or _windows.GetLastActivePopup(hwnd) != hwnd:
        raise Changed()
    return popup


def _inert(win, handle):
    """Prove that a same-process owned surface is hidden, disabled and empty."""
    if (owner(handle) != win.pid or user.GetAncestor(handle, 2) != handle
            or user.GetAncestor(handle, 3) != win.hwnd):
        raise Changed()
    thread = user.GetWindowThreadProcessId(handle, None)
    parent = win32gui.GetWindow(handle, 4)  # GW_OWNER
    style = win32gui.GetWindowLong(handle, -16)
    extended = win32gui.GetWindowLong(handle, -20)
    if (not thread or not parent or win32gui.IsWindowVisible(handle) or win32gui.IsWindowEnabled(handle)
            or style & 0x50000000 or not style & 0x08000000):  # WS_CHILD | WS_VISIBLE, WS_DISABLED
        raise Changed()
    rect, client = win32gui.GetWindowRect(handle), win32gui.GetClientRect(handle)
    for left, top, right, bottom in (rect, client):
        if right < left or bottom < top or (left < right and top < bottom):
            raise Changed()
    return parent, thread, style, extended, rect, client


def _no_popup(win):
    """Pin the complete ownership graph without using classes or window names."""
    hwnd = win.hwnd
    popup = _active_owner(win)
    found = blocked = False
    handles = set()

    def inspect(handle, _):
        nonlocal found, blocked
        if handle == hwnd:
            blocked |= found
            found = True
        else:
            root = user.GetAncestor(handle, 3)  # GA_ROOTOWNER
            if not root:
                blocked = True
            elif root == hwnd:
                blocked |= handle in handles or len(handles) >= 32
                handles.add(handle)
        return True

    win32gui.EnumWindows(inspect, None)
    if not found or blocked:
        raise Changed()
    scope = {h: _inert(win, h) for h in handles}
    for handle in scope:
        seen = set()
        while handle != hwnd:
            if handle in seen or handle not in scope:
                raise Changed()
            seen.add(handle)
            handle = scope[handle][0]
    for tid in {info[1] for info in scope.values()}:
        info = _ThreadInfo(size=c.sizeof(_ThreadInfo))
        if not _windows.GetGUIThreadInfo(tid, c.byref(info)):
            raise Changed()
        for handle in (info.active, info.focus, info.capture, info.menu, info.move, info.caret):
            if handle:
                root = user.GetAncestor(handle, 2)
                if not root or root in scope:
                    raise Changed()
    # Detect a change even within this scan, including a reparented helper.
    if any(_inert(win, h) != previous for h, previous in scope.items()):
        raise Changed()
    _belongs(win, hwnd)
    if _active_owner(win) != popup:
        raise Changed()
    return popup, tuple(sorted(scope.items()))


def _geometry(win, row):
    _belongs(win, win.hwnd)
    ownership = _no_popup(win)
    rect = win32gui.GetClientRect(win.hwnd)
    client = (win32gui.ClientToScreen(win.hwnd, rect[:2]) +
              win32gui.ClientToScreen(win.hwnd, rect[2:]))
    _inside(win, client, row)
    return client, ownership


def _below(access, node, parent, key):
    """A stale subtree enumeration alone cannot prove current parentage."""
    for _ in range(32):
        node = access.api.RawViewWalker.GetParentElementBuildCache(node, access.structure)
        if not node or node.CachedIsPassword or ROLES.get(node.CachedControlType) in _FORBIDDEN:
            raise Changed()
        if access.api.CompareElements(node, parent):
            if tuple(node.GetCachedPropertyValue(PROPS['RuntimeId']) or ()) != key:
                raise Changed()
            return
    raise Changed()


def _subtree(access, win, parent, valid):
    meta = access.structure.Clone()
    meta.TreeFilter = access.api.RawViewCondition
    meta.AddProperty(U.UIA_ProcessIdPropertyId)
    meta.AddProperty(U.UIA_NativeWindowHandlePropertyId)
    rows = parent.FindAllBuildCache(U.TreeScope_Descendants, access.api.RawViewCondition, meta)
    guard(valid, win)
    if rows.Length > 128:
        raise Changed()
    nested = {}
    for i in range(rows.Length):
        el = rows.GetElement(i)
        uid = tuple(el.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
        if (not uid or uid in nested or uid in access._unsafe_ancestors or el.CachedIsPassword
                or el.CachedProcessId != win.pid or ROLES.get(el.CachedControlType) in _FORBIDDEN):
            raise Changed()
        if el.CachedNativeWindowHandle:
            _belongs(win, el.CachedNativeWindowHandle)
        nested[uid] = el
    return nested


def _flag(value):
    # Unsupported properties can yield a reserved COM object. Never interpret
    # it, a missing value or an arbitrary integer as an unchecked state.
    if type(value) not in (int, bool) or value not in (0, 1, -1):
        raise Changed()
    return bool(value)


def _collapse_scope(access, scene, nested, valid):
    """Include offscreen, unnamed and otherwise unpublished raw descendants."""
    win = scene.window
    guard(valid, win)
    if any(row.uid in nested and row.selected for row in scene.items):
        raise Changed()
    scope = {}
    for uid, el in nested.items():
        guard(valid, win)
        read = el.GetCurrentPropertyValueEx
        if (el.CurrentIsPassword or _flag(read(U.UIA_HasKeyboardFocusPropertyId, True))
                or _flag(el.CurrentHasKeyboardFocus)):
            raise Changed()
        selectable = _flag(read(PROPS['IsSelectionItemPatternAvailable'], True))
        if selectable:
            if _flag(read(PROPS['SelectionItemIsSelected'], True)):
                raise Changed()
            raw = el.GetCurrentPattern(U.UIA_SelectionItemPatternId)
            if _flag(raw.QueryInterface(U.IUIAutomationSelectionItemPattern).CurrentIsSelected):
                raise Changed()
        elif ROLES.get(el.CachedControlType) in ('TreeItem', 'ListItem', 'DataItem', 'RadioButton'):
            raise Changed()
        scope[uid] = (el, selectable)
    guard(valid, win)
    focus = access.api.GetFocusedElement()
    guard(valid, win)
    if not focus or focus.CurrentProcessId != win.pid or focus.CurrentIsPassword:
        raise Changed()
    key = tuple(focus.GetRuntimeId() or ())
    if not key or key in nested or any(access.api.CompareElements(focus, el) for el in nested.values()):
        raise Changed()
    return scope


def _same_scope(access, first, last):
    if first.keys() != last.keys():
        raise Changed()
    for uid, (element, selectable) in first.items():
        current, available = last[uid]
        if available != selectable or not access.api.CompareElements(element, current):
            raise Changed()


def _children(access, scene, item, parent, client, valid):
    """Bind visible evidence to this specific provider, including raw UIA parents."""
    win = scene.window
    nested = _subtree(access, win, parent, valid)
    shown = []
    for row in scene.items:
        if row.uid not in nested:
            continue
        el = access.refs.get(row.uid)
        if (el is None or not access.api.CompareElements(el, nested[row.uid])
                or access.api.CompareElements(el, parent)):
            raise Changed()
        if not row.visible:
            continue
        if len(shown) >= 24 or not row.name or not row.complete_name or row.role in _FORBIDDEN:
            raise Changed()
        guard(valid, win)
        _inside(win, client, row)
        access.require_document(scene, row)
        _below(access, el, parent, item.uid)
        shown.append(row)
    return nested, tuple(shown)


@dataclass
class _Frame:
    scene: Scene
    item: Item
    geometry: tuple
    outside: tuple
    shown: tuple
    root: object
    refs: dict
    pattern: object
    collapse: dict

    def compare(self, access, previous, *, transition=False):
        if (self.geometry != previous.geometry or self.outside != previous.outside
                or not access.api.CompareElements(self.root, previous.root)):
            raise Changed()
        if not transition and self.scene.items != previous.scene.items:
            raise Changed()
        for uid in self.refs.keys() & previous.refs.keys():
            if not access.api.CompareElements(self.refs[uid], previous.refs[uid]):
                raise Changed()


def _read(access, watch, valid, *, before_send):
    before, initial = watch.before, watch.action.item
    win = before.window
    guard(valid, win)
    now = access.snapshot(win)
    guard(valid, win)
    same_content(before, now, dispatch=True)
    item = now.by_id(initial.uid)
    if (now.window != win or now.private or now.incomplete or now.duplicates
            or len(now.items) > 96 or not item or not now.unique(initial.uid)
            or item.expanded not in (0, 1) or replace(item, expanded=initial.expanded) != initial
            or any(not row.uid or row.role == 'Window' or row.uid not in access.refs for row in now.items)):
        raise Changed()
    if before_send:
        watch.verify(access, now)
        if now.items != before.items:
            raise Changed()
    unique_control(now, item)
    geometry = _geometry(win, item)
    root, parent = access._native_root, access.refs[item.uid]
    if (not root or root.CurrentProcessId != win.pid or parent.CurrentProcessId != win.pid
            or (int(root.CurrentNativeWindowHandle) & 0xffffffff) != win.hwnd
            or not access.api.CompareElements(parent, watch.providers[item.uid])):
        raise Changed()
    if parent.CurrentNativeWindowHandle:
        _belongs(win, parent.CurrentNativeWindowHandle)
    access.require_document(now, item)
    outer = watch.action.parent
    if outer is not None:
        if (outer.expanded != 1 or now.by_id(outer.uid) != outer
                or not access.api.CompareElements(access.refs[outer.uid], watch.providers[outer.uid])):
            raise Changed()
        access.revalidate(outer, access.refs[outer.uid])
        _below(access, parent, access.refs[outer.uid], outer.uid)
    nested, shown = _children(access, now, item, parent, geometry[0], valid)
    if item.uid in nested or access._native_key in nested:
        raise Changed()
    collapse = _collapse_scope(access, now, nested, valid) if before_send and initial.expanded else {}
    outside = tuple(row for row in now.items if row.uid != item.uid and row.uid not in nested)
    access.revalidate(item, parent)
    pattern = access.pattern(item, 'ExpandCollapse')
    if pattern.CurrentExpandCollapseState != item.expanded:
        raise Changed()
    guard(valid, win)
    return _Frame(now, item, geometry, outside, shown, root, dict(access.refs), pattern, collapse)


def _issue(access, watch, valid, issued, attempting):
    action, win = watch.action, watch.before.window
    start = _START[action.op]
    first = _read(access, watch, valid, before_send=True)
    if bool(first.shown) != bool(start):
        raise Changed()
    if issued:
        issued()
    # The observer is allowed to cancel this exact review or change the scene.
    last = _read(access, watch, valid, before_send=True)
    last.compare(access, first)
    _same_scope(access, first.collapse, last.collapse)
    if last.shown != first.shown:
        raise Changed()
    send = last.pattern.Expand if action.op == 'expand' else last.pattern.Collapse
    guard(valid, win)
    watch.verify(access, last.scene)
    if start:
        parent = access.refs[last.item.uid]
        nested = _subtree(access, win, parent, valid)
        _same_scope(access, last.collapse, _collapse_scope(access, last.scene, nested, valid))
        access.revalidate(last.item, parent)
    if (_geometry(win, last.item) != last.geometry
            or last.pattern.CurrentExpandCollapseState != start):
        raise Changed()
    guard(valid, win)
    attempting()
    guard(valid, win)
    send()

    # No retry or rollback. Two fresh, stable observations must show both
    # the expected state and the appearance/disappearance of nested rows.
    deadline, witness = monotonic() + 1.45, None
    while monotonic() < deadline:
        current = _read(access, watch, valid, before_send=False)
        current.compare(access, last, transition=True)
        if witness:
            current.compare(access, witness)
            if (current.shown != witness.shown or monotonic() >= deadline
                    or _geometry(win, current.item) != current.geometry
                    or current.pattern.CurrentExpandCollapseState != 1 - start):
                raise Changed()
            guard(valid, win)
            disclosed = tuple(sorted(row.uid for row in current.shown)) if not start else ()
            return Result(current.scene, disclosed=disclosed)
        if current.item.expanded == 1 - start and bool(current.shown) == bool(1 - start):
            witness = current
        sleep(.05)
    raise Refused('Не удалось проверить результат')


def execute_expand(access, before, action, valid, active, *, approved, issued, attempting, review_watch):
    """Consume one exact reviewed request. No fallback to Invoke, keys or clicks."""
    watch = review_watch
    if (approved is not action or type(watch) is not ReviewWatch or watch.before is not before
            or watch.action is not action or watch.revoked.is_set() or getattr(watch, '_used', False)
            or not action.review or before.window.browser or before.incomplete or before.private
            or before.duplicates or action.value or action.window or action.visible_source
            or action.after_visit or not expandable(action.item, action.op)):
        raise Changed()
    watch._used = True

    def current():
        return valid() and active() and not watch.revoked.is_set()

    try:
        return _issue(access, watch, current, issued, attempting)
    except InterruptedError:
        raise
    except (COMError, win32gui.error, OSError, AttributeError, KeyError, TypeError, ValueError):
        raise Changed() from None
