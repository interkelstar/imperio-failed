"""Foreground UI Automation observations. Only immutable values leave this apartment."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass
import os
from time import monotonic
from unicodedata import category

import pywin32_bootstrap
import win32gui
import psutil
from comtypes import COMError
from comtypes.client import CreateObject

from focus import foreground, owner, user
from next_uia import U


class Refused(Exception):
    """A safe, user-facing explanation. Never include a provider exception."""


class Changed(Refused):
    def __init__(self):
        super().__init__('Окно изменилось')


class FocusLost(Changed):
    """The foreground scope was lost, even if it returns before the next poll."""


def require_focus(window):
    if not window.valid():
        raise FocusLost()


def clean(value, size=192):
    return ' '.join((value or '').split())[:size]


def label(value, limit):
    """Keep long observations for reading only. Never review a hidden suffix."""
    whole = ' '.join((value or '').split())
    return whole[:limit], (len(whole) <= limit and
                           all(category(c) not in ('Cf', 'Cc', 'Cs') for c in whole))


user.GetWindowDisplayAffinity.argtypes = w.HWND, c.POINTER(w.DWORD)


def protected(hwnd):
    affinity = w.DWORD()
    return bool(user.GetWindowDisplayAffinity(hwnd, c.byref(affinity)) and affinity.value)


BROWSERS = {'chrome.exe', 'msedge.exe', 'firefox.exe', 'brave.exe', 'opera.exe', 'browser.exe',
            'vivaldi.exe', 'waterfox.exe'}
PRIVATE = {'credentialuibroker.exe', 'logonui.exe', 'consent.exe', 'lockapp.exe',
           'keepass.exe', 'keepassxc.exe', '1password.exe', 'bitwarden.exe'}


@dataclass(frozen=True)
class Window:
    hwnd: int
    pid: int
    app: str
    kind: str

    def valid(self):
        return (foreground(self.hwnd, self.pid) and not win32gui.IsIconic(self.hwnd)
                and not protected(self.hwnd))

    @property
    def browser(self):
        return self.app in BROWSERS and self.kind in ('Chrome_WidgetWin_1', 'MozillaWindowClass')

    @classmethod
    def identify(cls, hwnd):
        pid = owner(hwnd)
        if not pid or pid == os.getpid():
            raise Changed()
        try:
            app = psutil.Process(pid).name().lower()
            kind = win32gui.GetClassName(hwnd)
            if app in PRIVATE or not app or kind in ('#32768', 'tooltips_class32') or protected(hwnd):
                raise Refused('Защищённое окно')
            return cls(hwnd, pid, app, kind)
        except (win32gui.error, psutil.Error):
            raise Changed() from None

    @classmethod
    def active(cls):
        obj = cls.identify(user.GetForegroundWindow())
        require_focus(obj)
        return obj


@dataclass(frozen=True, slots=True)
class Item:
    uid: tuple
    role: str
    name: str
    box: tuple
    visible: bool
    enabled: bool
    ops: frozenset
    selected: bool = False
    toggle: int = -1
    scroll: float = -1
    view: float = 0
    complete_name: bool = True
    framework: str = ''
    expanded: int = -1

    @property
    def center(self):
        l, t, r, b = self.box
        return (l+r)//2, (t+b)//2

    @property
    def area(self):
        l, t, r, b = self.box
        return max(0, r-l)*max(0, b-t)

    def contains(self, point):
        l, t, r, b = self.box
        x, y = point
        return l <= x < r and t <= y < b


@dataclass(frozen=True)
class Scene:
    window: Window
    title: str
    items: tuple
    captured: float
    private: bool = False
    incomplete: bool = False
    duplicates: frozenset = frozenset()

    def unique(self, uid):
        # A filtered row may invalidate an otherwise unique-looking object.
        return bool(uid and uid not in self.duplicates and
                    sum(i.uid == uid for i in self.items) == 1)

    @property
    def document_ids(self):
        """Include offscreen providers. A selection can make them visible again."""
        return tuple(i.uid for i in self.items if i.role == 'Document')

    @property
    def documents(self):
        return tuple(sorted((i for i in self.items if i.visible and i.role == 'Document'),
                            key=lambda i: -i.area))

    @property
    def tabs(self):
        docs = self.documents
        tabs = [i for i in self.items if i.role == 'TabItem' and i.visible and i.enabled
                and i.uid and 'SelectionItem' in i.ops
                and not any(doc.contains(i.center) for doc in docs)]
        if not tabs:
            return ()
        # Ignore nested tab sets. Group horizontal strips or vertical rails
        # by alignment with the first top-level item.
        anchor = min(tabs, key=lambda x: (x.box[1], x.box[0]))
        line = [i for i in tabs if abs(i.box[1] - anchor.box[1]) <= 5]
        if len(line) == 1:
            line = [i for i in tabs if abs(i.box[0] - anchor.box[0]) <= 5]
        return tuple(sorted(line, key=lambda i: (i.center[0], i.center[1]))) if sum(
            i.selected for i in line) == 1 else ()

    @property
    def selected(self):
        return next((i for i in self.tabs if i.selected), None)

    @property
    def unresolved_strip(self):
        """A missing tab selection is not evidence that there is no strip."""
        if not self.window.browser or self.selected:
            return False
        docs = self.documents
        return any(i.role == 'TabItem' and i.visible
                   and not any(doc.contains(i.center) for doc in docs) for i in self.items)

    @property
    def surface(self):
        docs = self.documents
        return self.window, self.title, tuple((i.uid, i.name, i.selected) for i in self.tabs), (
            (docs[0].uid, docs[0].name) if docs else None)

    @property
    def body(self):
        """Prefer document content over toolbars, also keep out-of-view passages."""
        docs = self.documents
        if docs and self.window.browser:
            start = self.items.index(docs[0])
            return tuple(i for i in self.items[start+1:] if i.role != 'TabItem'
                         and (not i.visible or docs[0].contains(i.center)))
        return self.items

    @property
    def scrollable(self):
        boxes = sorted((i for i in self.items if i.visible and i.scroll >= 0 and i.enabled),
                       key=lambda i: (i.role == 'Document', i.area), reverse=True)
        if not boxes or len(boxes) > 1 and boxes[0].area <= boxes[1].area * 1.1 and (
                boxes[0].role == boxes[1].role):
            return None
        if self.window.browser:
            # The largest *scrollable* row may belong to another tab,
            # an iframe or the browser chrome. Only address the document
            # whose identity the session and dispatch checks actually pin.
            docs = self.documents
            if (not docs or boxes[0] != docs[0] or not self.unique(docs[0].uid)
                    or self.incomplete or self.private):
                return None
        return boxes[0]

    def by_id(self, uid):
        return next((i for i in self.items if i.uid == uid), None)


ROLES = {getattr(U, n): n[4:-13] for n in dir(U) if n.startswith('UIA_') and n.endswith('ControlTypeId')}
PATTERNS = ('Invoke', 'Toggle', 'SelectionItem', 'Scroll', 'ScrollItem', 'ExpandCollapse', 'Text')
PROPS = {key: getattr(U, 'UIA_' + key + 'PropertyId') for key in (
    'Name', 'ControlType', 'IsOffscreen', 'IsEnabled', 'IsPassword', 'BoundingRectangle', 'RuntimeId', 'FrameworkId',
    'SelectionItemIsSelected', 'ToggleToggleState', 'ExpandCollapseExpandCollapseState',
    'ScrollVerticalScrollPercent',
    'ScrollVerticalViewSize', 'ScrollVerticallyScrollable',
    *('Is'+p+'PatternAvailable' for p in PATTERNS))}
OPS = [(p, PROPS['Is'+p+'PatternAvailable']) for p in PATTERNS]


def cached_item(el, uid=None):
    """Use the same UIA property set for observation and final dispatch."""
    if el.CachedIsPassword:
        raise Refused('Защищённое окно')
    role = ROLES.get(el.CachedControlType, 'Control')
    if role in ('Thumb', 'Separator', 'ScrollBar', 'TitleBar', 'ToolTip'):
        return None
    name, complete = label(el.CachedName, 400 if role == 'Text' else 150)
    get = el.GetCachedPropertyValue
    if (not name and role not in ('Document', 'TabItem')
            and not get(PROPS['ScrollVerticallyScrollable'])):
        return None
    if uid is None:
        uid = tuple(get(PROPS['RuntimeId']) or ())
    ops = frozenset(p for p, k in OPS if get(k))
    b = el.CachedBoundingRectangle
    visible = bool(not el.CachedIsOffscreen and b.left < b.right and b.top < b.bottom)
    scroll = ('Scroll' in ops and get(PROPS['ScrollVerticallyScrollable']))
    return Item(uid, role, name, (b.left, b.top, b.right, b.bottom), visible,
                bool(el.CachedIsEnabled), ops,
                bool('SelectionItem' in ops and get(PROPS['SelectionItemIsSelected'])),
                int(get(PROPS['ToggleToggleState'])) if 'Toggle' in ops else -1,
                round(float(get(PROPS['ScrollVerticalScrollPercent'])), 4) if scroll else -1,
                float(get(PROPS['ScrollVerticalViewSize'])) if scroll else 0, complete,
                (el.CachedFrameworkId or '')[:64] if role == 'ListItem' else '',
                int(get(PROPS['ExpandCollapseExpandCollapseState'])) if 'ExpandCollapse' in ops else -1)


def check_fields(api, window, target):
    """Only inspect structure and flags. No edit names, text or values."""
    root = api.ElementFromHandle(window.hwnd)
    walker = api.RawViewWalker
    meta = api.CreateCacheRequest()
    for prop in (U.UIA_ControlTypePropertyId, U.UIA_LandmarkTypePropertyId,
                 U.UIA_IsPasswordPropertyId):
        meta.AddProperty(prop)

    def parents(element, boundary):
        chain = []
        for _ in range(48):
            element = walker.GetParentElementBuildCache(element, meta)
            if not element:
                break
            if element.CachedIsPassword:
                raise Refused('Защищённое окно')
            if api.CompareElements(element, boundary):
                return chain
            role = element.CachedControlType
            if role == U.UIA_WindowControlTypeId:
                break
            landmark = element.GetCachedPropertyValue(U.UIA_LandmarkTypePropertyId)
            navigation = (role == U.UIA_ToolBarControlTypeId or landmark == U.UIA_NavigationLandmarkTypeId)
            chain.append((element, role, landmark, navigation))
        raise Refused('Не удалось проверить границы формы')

    # Layout groups can put the submit button and its fields in different
    # branches. Only a form landmark, document or the active window bounds
    # the review. Unrelated browser chrome stays outside the document.
    scope, form = root, False
    target_bar = None
    for parent, role, landmark, navigation in parents(target, root):
        if landmark == U.UIA_FormLandmarkTypeId:
            scope, form = parent, True
            break
        if role == U.UIA_DocumentControlTypeId:
            scope = parent
            break
        if navigation:
            target_bar = parent

    # Scrolling a mutable field out of view does not remove it from a form.
    condition = api.CreatePropertyCondition
    edits = api.CreateAndCondition(condition(U.UIA_ControlTypePropertyId, U.UIA_EditControlTypeId),
                                   condition(U.UIA_IsEnabledPropertyId, True))
    fields = api.CreateCacheRequest()
    for prop in (U.UIA_IsPasswordPropertyId, U.UIA_IsValuePatternAvailablePropertyId,
                 U.UIA_ValueIsReadOnlyPropertyId):
        fields.AddProperty(prop)
    rows = scope.FindAllBuildCache(U.TreeScope_Descendants, edits, fields)
    if rows.Length > 64:
        raise Refused('Слишком много полей для проверки')
    for n in range(rows.Length):
        edit = rows.GetElement(n)
        if edit.CachedIsPassword:
            raise Refused('Защищённое окно')
        get = edit.GetCachedPropertyValue
        if (get(U.UIA_IsValuePatternAvailablePropertyId) is True
                and get(U.UIA_ValueIsReadOnlyPropertyId) is True):
            continue
        if not form:
            # A separate toolbar can have an address or search field.
            # Compare the outermost navigation ancestors, since a nested
            # group inside a shared toolbar can still own the button.
            bars = [p for p, _, _, nav in parents(edit, scope) if nav]
            if bars and (target_bar is None or not api.CompareElements(bars[-1], target_bar)):
                continue
        raise Refused('Проверь поля формы и нажми вручную')


def automation_client():
    """Set per-client limits on third-party UIA waits, never system settings."""
    api = CreateObject(U.CUIAutomation8, interface=U.IUIAutomation2)
    api.ConnectionTimeout = 1200
    api.TransactionTimeout = 2600
    return api


class Access:
    """Lifetime is bounded by the calling MTA worker. Never use a global element."""
    cancelled = None
    _latest = None
    view_watch = None

    def __init__(self):
        self.api = automation_client()
        self.refs = {}
        self.cache = self.api.CreateCacheRequest()
        for key in PROPS.values():
            self.cache.AddProperty(key)
        condition = self.api.CreatePropertyCondition
        self.password = condition(U.UIA_IsPasswordPropertyId, True)
        self.edit = condition(U.UIA_ControlTypePropertyId, U.UIA_EditControlTypeId)
        self.filter = self.api.CreateAndCondition(
            self.api.CreateNotCondition(self.password),
            self.api.CreateNotCondition(self.edit))
        self.structure = self.api.CreateCacheRequest()
        for key in ('ControlType', 'IsPassword', 'RuntimeId'):
            self.structure.AddProperty(PROPS[key])
        self.edit_structure = self.structure.Clone()
        self.edit_structure.TreeFilter = self.api.RawViewCondition
        self.edit_structure.TreeScope = U.TreeScope_Element | U.TreeScope_Children
        # Chromium exposes layout groups only in the raw cache. Its flat
        # FindAllBuildCache returns the control descendants of those groups.
        # Compare direct children in the same view as the published rows.
        self.browser_edits = self.edit_structure.Clone()
        self.browser_edits.TreeFilter = self.api.ControlViewCondition

    def _active(self):
        if self.cancelled and self.cancelled():
            raise InterruptedError

    def _edit_subtrees(self, root, cache):
        """Find editor subtrees using identities only, never their names or values."""
        self._active()
        fields = root.FindAllBuildCache(U.TreeScope_Descendants, self.edit, cache)
        self._active()
        if fields.Length > 1800:
            raise Refused('Слишком много полей для проверки')
        # FindAll returns tree order. A nested Edit was already covered by
        # its outer edit. Never walk every candidate's ancestor chain.
        hidden, edits = set(), set()
        for i in range(fields.Length):
            self._active()
            field = fields.GetElement(i)
            if field.CachedIsPassword:
                raise Refused('Защищённое окно')
            if field.CachedControlType != U.UIA_EditControlTypeId:
                raise Changed()
            key = tuple(field.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
            if not key or key in edits:
                raise Changed()
            edits.add(key)
            if key in hidden:
                continue
            hidden.add(key)
            # Plain edit boxes are leaves. Inspect the cached child list
            # locally and only issue a subtree query for a composite field.
            children = field.GetCachedChildren()
            if not children or not children.Length:
                continue
            rows = field.FindAllBuildCache(U.TreeScope_Descendants, self.api.RawViewCondition,
                                           self.structure)
            self._active()
            if len(hidden)+rows.Length > 1800 or children.Length > rows.Length:
                raise Refused('Не удалось проверить поля ввода')
            # A child disappearing between the metadata cache and the
            # subtree read must not escape into a previously captured row.
            direct = set()
            for n in range(children.Length):
                self._active()
                child = children.GetElement(n)
                if child.CachedIsPassword:
                    raise Refused('Защищённое окно')
                direct.add(tuple(child.GetCachedPropertyValue(PROPS['RuntimeId']) or ()))
            if len(direct) != children.Length or not direct.isdisjoint(hidden):
                raise Changed()
            for n in range(rows.Length):
                self._active()
                row = rows.GetElement(n)
                if row.CachedIsPassword:
                    raise Refused('Защищённое окно')
                uid = tuple(row.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
                if not uid or uid in hidden:
                    raise Changed()
                hidden.add(uid)
            if not direct <= hidden:
                raise Changed()
        return hidden

    def _edit_scope(self, root, window):
        try:
            if root.CurrentControlType == U.UIA_EditControlTypeId:
                raise Refused('Защищённое окно')
            boundary = None if window.browser else tuple(root.GetRuntimeId() or ())
            request = self.browser_edits if window.browser else self.edit_structure
            return self._edit_subtrees(root, request), boundary
        except InterruptedError:
            raise
        except (COMError, OSError, AttributeError, TypeError, ValueError):
            raise Refused('Не удалось проверить поля ввода') from None

    def snapshot(self, window, *, navigation=False):
        self._latest = None
        self._native_root = None
        self._active()
        require_focus(window)
        self.refs.clear()
        root = self.api.ElementFromHandle(window.hwnd)
        self._active()
        if root.CurrentIsPassword:
            raise Refused('Защищённое окно')
        self._active()
        private = bool(root.FindFirst(U.TreeScope_Descendants, self.password))
        if private:
            raise Refused('Защищённое окно')
        self._active()
        require_focus(window)
        # A flat UIA condition excludes the Edit itself, not its children.
        # A browser can replace a form while it supplies the page cache.
        # Remember both sets of editor identities before reading any labels.
        if window.browser:
            earlier, _ = self._edit_scope(root, window)
            self._active()
            require_focus(window)
        rows = root.FindAllBuildCache(U.TreeScope_Descendants, self.filter, self.cache)
        self._active()
        require_focus(window)
        hidden, boundary = self._edit_scope(root, window)
        if window.browser:
            hidden.update(earlier)
        self._active()
        require_focus(window)
        items, duplicate, seen = [], set(), set()
        length = rows.Length
        for n in range(min(length, 1800)):
            self._active()
            el = rows.GetElement(n)
            # Do not materialize descendant CachedName, publish a row or
            # retain a reference, even if a descendant is itself actionable.
            uid = tuple(el.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
            if hidden and (not uid or uid in hidden):
                continue
            # A pre-dispatch navigation check needs the whole tab strip,
            # every document and every potential scroll container. Avoid
            # materializing unrelated text and control patterns in Python.
            # Still examine every identity, including skipped or empty rows.
            if navigation:
                if el.CachedIsPassword:
                    raise Refused('Защищённое окно')
                keep = (el.CachedControlType in (U.UIA_DocumentControlTypeId, U.UIA_TabItemControlTypeId)
                        or el.GetCachedPropertyValue(PROPS['ScrollVerticallyScrollable']))
                item = cached_item(el, uid) if keep else None
            else:
                item = cached_item(el, uid)
            if uid in seen:
                duplicate.add(uid)
            seen.add(uid)
            if item is None:
                continue
            items.append(item)
            # Plain text and documents can expose no action patterns. Retain
            # their handles in this apartment for a live ancestry check.
            if uid:
                self.refs[uid] = el
        for uid in duplicate:
            self.refs.pop(uid, None)
        self._active()
        raw = win32gui.GetWindowText(window.hwnd)
        if '\0' in raw or any(category(ch) == 'Cs' for ch in raw):
            # A caption read can straddle a resize. A malformed native
            # string is never evidence for a new plan or a postcondition.
            raise Changed()
        title = clean(raw)
        require_focus(window)
        scene = Scene(window, title, tuple(items), monotonic(), private, length > 1800,
                      frozenset(duplicate))
        if not navigation:
            self._latest = scene
            if self.view_watch is not None:
                self.view_watch.observe(scene, self)
            if not window.browser:
                self._native_root = root
                self._native_key = None if boundary in seen or boundary in hidden else boundary
                self._unsafe_ancestors = duplicate | hidden
        return scene

    def refreshed(self, item, original):
        """A provider can rebind a live object while resolving its pattern."""
        if original is None or self.refs.get(item.uid) is not original or original.CurrentIsPassword:
            raise Changed()
        fresh = original.BuildUpdatedCache(self.cache)
        if not fresh or not self.api.CompareElements(original, fresh):
            raise Changed()
        return cached_item(fresh)

    def revalidate(self, item, original):
        if self.refreshed(item, original) != item:
            raise Changed()

    def _require_native(self, scene, item):
        """Verify the actual raw parent chain up to the original foreground HWND."""
        window = scene.window
        self._active()
        if self._latest is not scene or scene.private or scene.incomplete:
            raise Changed()
        require_focus(window)
        if (not item or not item.uid
                or not item.name or not item.complete_name or item not in scene.body
                or item.role in ('Edit', 'Document', 'TabItem', 'Window')
                or sum(row.uid == item.uid for row in scene.items) != 1):
            raise Changed()
        target = self.refs.get(item.uid)
        root = self._native_root
        if root is None or target is None:
            raise Changed()
        try:
            boundary = self._native_key
            if (not boundary or root.CurrentIsPassword or tuple(root.GetRuntimeId() or ()) != boundary
                    or not self.api.CompareElements(root, self.api.ElementFromHandle(window.hwnd))):
                raise Changed()
            walker = self.api.RawViewWalker
            node = target
            seen = {item.uid}
            for _ in range(48):
                self._active()
                node = walker.GetParentElementBuildCache(node, self.structure)
                if not node:
                    raise Changed()
                if node.CachedIsPassword:
                    raise Refused('Защищённое окно')
                uid = tuple(node.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
                if not uid or uid in seen or uid in self._unsafe_ancestors:
                    raise Changed()
                seen.add(uid)
                role = node.CachedControlType
                if role == U.UIA_EditControlTypeId:
                    raise Changed()
                if uid == boundary:
                    if not self.api.CompareElements(node, root):
                        raise Changed()
                    break
                if role == U.UIA_WindowControlTypeId:
                    raise Changed()
            else:
                raise Changed()
            self._active()
            self.revalidate(item, target)
            self._active()
            latest = self.api.ElementFromHandle(window.hwnd)
            if (latest.CurrentIsPassword or tuple(latest.GetRuntimeId() or ()) != boundary
                    or not self.api.CompareElements(root, latest)):
                raise Changed()
        except InterruptedError:
            raise
        except (COMError, OSError, AttributeError, TypeError, ValueError):
            raise Refused('Не удалось проверить источник в окне') from None
        self._active()
        require_focus(window)

    def require_document(self, scene, item):
        """Require the nearest browser document or the original native window."""
        if not scene.window.browser:
            return self._require_native(scene, item)
        self._active()
        documents = scene.documents
        if self._latest is not scene or scene.private or scene.incomplete or not documents:
            raise Changed()
        require_focus(scene.window)
        if (not item or not item.uid or not item.name or not item.complete_name
                or item.role in ('Document', 'Edit', 'TabItem') or item not in scene.body):
            raise Changed()
        page = documents[0]
        original, target = self.refs.get(page.uid), self.refs.get(item.uid)
        if (not page.uid or original is None or target is None
                or sum(row.uid == page.uid for row in scene.items) != 1
                or sum(row.uid == item.uid for row in scene.items) != 1):
            raise Changed()
        try:
            # The flattened cache gives candidates, not parentage. Request
            # flags and IDs only on the path through possible editable fields.
            walker = self.api.RawViewWalker
            meta = self.api.CreateCacheRequest()
            for key in ('ControlType', 'IsPassword', 'RuntimeId'):
                meta.AddProperty(PROPS[key])
            node = target
            for _ in range(48):
                self._active()
                node = walker.GetParentElementBuildCache(node, meta)
                if not node:
                    raise Changed()
                if node.CachedIsPassword:
                    raise Refused('Защищённое окно')
                role = node.CachedControlType
                if role in (U.UIA_WindowControlTypeId, U.UIA_EditControlTypeId):
                    raise Changed()
                if role == U.UIA_DocumentControlTypeId:
                    uid = tuple(node.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
                    if uid != page.uid or not self.api.CompareElements(node, original):
                        raise Changed()
                    break
            else:
                raise Changed()
            self._active()
            self.revalidate(page, original)
            self._active()
            self.revalidate(item, target)
        except InterruptedError:
            raise
        except (COMError, OSError, AttributeError, TypeError, ValueError):
            raise Refused('Не удалось проверить источник на странице') from None
        self._active()
        require_focus(scene.window)

    def require_invoke(self, window, item):
        """A button's label cannot bind mutable contents of an editable form."""
        require_focus(window)
        if 'Invoke' not in item.ops:
            raise Changed()
        try:
            target = self.refs.get(item.uid)
            self.revalidate(item, target)
            check_fields(self.api, window, target)
        except (COMError, OSError, AttributeError, TypeError, ValueError):
            raise Refused('Не удалось проверить поля ввода') from None
        require_focus(window)

    def pattern(self, item, name):
        if item.uid not in self.refs or name not in item.ops:
            raise Refused('Действие недоступно')
        el = self.refs[item.uid]
        if el.CurrentIsPassword:
            raise Changed()
        if name in ('Toggle', 'Invoke', 'SelectionItem', 'ExpandCollapse') and (
                not item.complete_name or label(el.CurrentName, 150) != (item.name, True)):
            raise Changed()
        if (not el.CurrentIsEnabled or
                clean(el.CurrentName, 400 if item.role == 'Text' else 150) != item.name or
                (item.visible and el.CurrentIsOffscreen)):
            raise Changed()
        raw = el.GetCurrentPattern(getattr(U, 'UIA_'+name+'PatternId'))
        pattern = raw.QueryInterface(getattr(U, 'IUIAutomation'+name+'Pattern'))
        if name in ('Toggle', 'Invoke', 'SelectionItem', 'ExpandCollapse'):
            self.revalidate(item, el)
        return pattern
