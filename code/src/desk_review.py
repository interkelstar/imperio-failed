"""Bind a visible review to the actual providers in the observing apartment."""
from threading import get_ident
from weakref import ref

from desk_access import Changed, FocusLost, PROPS, U, require_focus
from desk_actions import relevant, unique_control, same_content
from desk_windows import size_frame


class _Watch:
    def observe(self, access, scene):
        try:
            self.verify(access, scene)
        except (FocusLost, InterruptedError):
            self.revoked.set()
            raise
        except Exception:
            self.revoked.set()


class SizeWatch(_Watch):
    """Review only the foreground frame. Never transfer its provider or its approval."""
    def __init__(self, access, before, now, action, revoked):
        self.before, self.action, self.revoked = before, action, revoked
        self._thread, self._access = get_ident(), ref(access)
        self._root = None
        self._frame = self._read(access, now)

    def _read(self, access, scene):
        win = self.before.window
        if (self.revoked.is_set() or self._thread != get_ident() or self._access() is not access
                or access._latest is not scene or not self.action.review or self.action.window != win
                or scene.window != win or scene.title != self.before.title
                or self.before.private or self.before.incomplete or scene.private or scene.incomplete
                or scene.surface != self.before.surface
                or any(row.visible and row.role in ('Window', 'Menu')
                       for view in (self.before, scene) for row in view.items)):
            raise Changed()
        same_content(self.before, scene, dispatch=True)
        require_focus(win)
        api = access.api
        root = api.ElementFromHandle(win.hwnd)
        if (not root or root.CurrentIsPassword or not root.CurrentIsEnabled or root.CurrentIsOffscreen
                or root.CurrentProcessId != win.pid
                or (int(root.CurrentNativeWindowHandle) & 0xffffffff) != win.hwnd
                or root.GetCurrentPropertyValue(U.UIA_WindowIsModalPropertyId)
                or root.GetCurrentPropertyValue(U.UIA_WindowWindowInteractionStatePropertyId)
                    == U.WindowInteractionState_BlockedByModalWindow):
            raise Changed()
        uid = tuple(root.GetRuntimeId() or ())
        if (not uid or uid in scene.duplicates or scene.by_id(uid) is not None
                or not win.browser and (not access._native_root or uid != access._native_key
                                        or not api.CompareElements(access._native_root, root))):
            raise Changed()
        if self._root is None:
            self._root, self._uid = root, uid
        elif uid != self._uid or not api.CompareElements(self._root, root):
            raise Changed()
        frame = size_frame(scene, self.action)
        if self.revoked.is_set():
            raise Changed()
        return frame

    def verify(self, access, scene):
        try:
            if self._read(access, scene) != self._frame:
                raise Changed()
        except Exception:
            self.revoked.set()
            raise


class ReviewWatch(_Watch):
    """Only the revocation signal may cross threads. No approval lives here."""
    def __init__(self, access, before, now, action, revoked):
        self.revoked = revoked
        self.action = action
        self.before = before
        self.providers = {}
        self.check_fields(now)
        item = action.item
        scope = [item]
        if action.parent is not None:
            scope.append(action.parent)
        if now.selected:
            scope.append(now.selected)
        if now.documents:
            scope.append(now.documents[0])
        for row in scope:
            provider = access.refs.get(row.uid)
            if provider is None or not now.unique(row.uid):
                raise Changed()
            self.providers[row.uid] = provider
        self.verify_target(access, now)

    def verify_target(self, access, scene):
        item = self.action.item
        access.revalidate(item, access.refs[item.uid])
        parent = self.action.parent
        if parent is not None:
            # A row can retain its label after being moved to a different
            # section. Match the live provider and walk the raw tree on
            # every review check, including the final one before dispatch.
            if (scene.window.browser or parent.expanded != 1 or not parent.visible
                    or not scene.unique(parent.uid) or scene.by_id(parent.uid) != parent
                    or parent.uid == item.uid):
                raise Changed()
            provider = access.refs[parent.uid]
            if not access.api.CompareElements(self.providers[parent.uid], provider):
                raise Changed()
            access.revalidate(parent, provider)
            access.require_document(scene, item)
            node = access.refs[item.uid]
            for _ in range(32):
                node = access.api.RawViewWalker.GetParentElementBuildCache(node, access.structure)
                if not node or node.CachedIsPassword:
                    raise Changed()
                if access.api.CompareElements(node, provider):
                    if tuple(node.GetCachedPropertyValue(PROPS['RuntimeId']) or ()) != parent.uid:
                        raise Changed()
                    break
            else:
                raise Changed()
        if self.action.op == 'invoke':
            access.require_invoke(scene.window, item)

    def check_fields(self, scene):
        action, item = self.action, self.action.item
        if (self.revoked.is_set() or not action.review or not item or not item.name
                or not item.complete_name or not item.visible or not item.enabled
                or scene.window != self.before.window or scene.private or scene.incomplete
                or not self.before.unique(item.uid) or self.before.by_id(item.uid) != item
                or scene.by_id(item.uid) != item or not scene.unique(item.uid)
                or relevant(scene, action) != relevant(self.before, action)):
            raise Changed()
        same_content(self.before, scene, dispatch=True)
        unique_control(scene, item)

    def verify(self, access, scene):
        self.check_fields(scene)
        for uid, pinned in self.providers.items():
            current = access.refs.get(uid)
            if (not scene.unique(uid) or current is None or pinned.CurrentIsPassword
                    or current.CurrentIsPassword or not access.api.CompareElements(pinned, current)):
                raise Changed()
        self.verify_target(access, scene)
