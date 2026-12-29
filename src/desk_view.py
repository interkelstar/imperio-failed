"""Prove a visible passage on the initial page when tab captions coincide."""
import pywin32_bootstrap
import win32gui
from comtypes import COMError

from desk_access import Changed, U, require_focus
from focus import matches


def caption_boundary(tail):
    tail = tail.lstrip()
    return not tail or tail[0] in ',·—–-([|:，'


def shared_view(scene):
    """Require a complete title in the HWND, active tab and another tab."""
    if (not scene.window.browser or scene.private or scene.incomplete
            or len(scene.document_ids) != 1 or len(scene.documents) != 1):
        return None
    doc, tabs = scene.documents[0], scene.tabs
    selected = next((t for t in tabs if t.selected), None)
    if (not selected or not doc.name or not doc.complete_name or not doc.enabled
            or not scene.title.startswith(doc.name) or scene.title.count(doc.name) != 1
            or not caption_boundary(scene.title[len(doc.name):])
            or not selected.name.startswith(doc.name) or selected.name.count(doc.name) != 1
            or not caption_boundary(selected.name[len(doc.name):])
            or not any(t.name == doc.name and not t.selected for t in tabs)
            or any(t.role == 'TabItem' and t not in tabs for t in scene.items)):
        return None
    text = scene.body
    if not text or len(text) > 128:
        return None
    rows = (doc, *tabs, *text)
    if not all(r.complete_name and scene.unique(r.uid) for r in rows):
        return None
    return scene.window, scene.title, doc, tabs, text


def _hit(access, window, item, original):
    """The point can veto a provider. It never selects a provider or sends input."""
    def inside():
        access._active()
        require_focus(window)
        if not matches(window.hwnd, window.pid, win32gui.WindowFromPoint(item.center)):
            raise Changed()

    inside()
    node = access.api.ElementFromPoint(U.tagPOINT(*item.center))
    for _ in range(3):
        inside()
        if not node or node.CurrentIsPassword:
            raise Changed()
        if access.api.CompareElements(node, original):
            inside()
            return
        if node.CurrentControlType in (U.UIA_EditControlTypeId, U.UIA_DocumentControlTypeId,
                                        U.UIA_WindowControlTypeId):
            break
        node = access.api.RawViewWalker.GetParentElement(node)
    raise Changed()


class ViewWatch:
    """Only the observing apartment owns these references. Never revive a failed watch."""
    def __init__(self, access, key):
        self.key = key
        _, _, doc, tabs, body = key
        self.original = {r.uid: access.refs[r.uid] for r in (doc, *tabs, *body)}

    def observe(self, scene, access):
        if self.key is None:
            return
        if shared_view(scene) != self.key:
            self.invalidate()
            return
        # A following positional selection would otherwise bind to a new
        # provider even if the cached labels and runtime IDs were reused.
        try:
            for uid, original in self.original.items():
                access._active()
                fresh = access.refs.get(uid)
                if fresh is None or not access.api.CompareElements(original, fresh):
                    self.invalidate()
                    return
        except BaseException:
            self.invalidate()
            raise

    def invalidate(self):
        self.key = None
        self.original.clear()

    def confirm(self, access, scene, item):
        self.observe(scene, access)
        if (self.key is None or access._latest is not scene or not item or not item.visible
                or item.role != 'Text' or not item.area or not item.enabled or not item.name
                or item not in scene.body):
            raise Changed()
        doc = scene.documents[0]
        x, y, r, b = item.box
        if not doc.contains((x, y)) or not doc.contains((r-1, b-1)):
            raise Changed()
        selected = scene.selected
        try:
            access.require_document(scene, item)
            for row in (selected, item):
                _hit(access, scene.window, row, self.original[row.uid])
            access.require_document(scene, item)
            access.revalidate(selected, access.refs[selected.uid])
            require_focus(scene.window)
        except (COMError, OSError, win32gui.error, AttributeError, KeyError, TypeError, ValueError):
            self.invalidate()
            raise Changed() from None


def confirm_view(access, scene, item):
    watch = access.view_watch
    if not watch:
        raise Changed()
    try:
        watch.confirm(access, scene, item)
    except BaseException:
        watch.invalidate()
        raise
