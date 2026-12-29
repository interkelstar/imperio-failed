"""Typed, foreground-only tools. Untrusted strings never reach an input primitive."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass, replace
from time import monotonic, sleep
from unicodedata import normalize

from comtypes import COMError

from desk_access import Changed, Refused, Scene, Item, Window, label, owner, require_focus, user, U
from desk_keys import INPUT_TAG
from desk_view import caption_boundary as _caption_boundary, confirm_view
import win32gui


@dataclass(frozen=True)
class Order:
    op: str
    arg: str = ''

    def __str__(self):
        return (self.op+' '+self.arg).strip()


@dataclass(frozen=True)
class Action:
    op: str
    item: Item | None = None
    value: str = ''
    window: Window | None = None
    after_visit: bool = False
    visible_source: Item | None = None
    parent: Item | None = None
    # A linked list is a postcondition on an already reviewed tool.
    # The button and the row each require a separate exact approval.
    list_step: bool = False

    @property
    def review(self):
        return self.op in ('invoke', 'toggle', 'choose', 'pick', 'expand', 'collapse',
                           'minimize', 'restore', 'maximize')


@dataclass(frozen=True)
class Result:
    scene: Scene
    detail: str = ''
    changed: bool = True
    verified: bool = True
    disclosed: tuple = ()


class Key(c.Structure):
    # INPUT's union is aligned to a pointer on x64.
    _fields_ = [('type', c.c_size_t), ('vk', w.WORD), ('scan', w.WORD),
                ('flags', w.DWORD), ('time', w.DWORD), ('tag', c.c_size_t),
                ('pad', c.c_size_t)]


def new_tab(valid, window, attempting):
    if any(user.GetAsyncKeyState(vk) & 0x8000 for vk in (16, 17, 18, 91, 92, 84)):
        raise Refused('Отпусти клавиши')
    sequence = (Key * 4)(*(Key(1, vk, 0, flags, 0, INPUT_TAG, 0)
                           for vk, flags in ((17, 0), (84, 0), (84, 2), (17, 2))))
    guard(valid, window)
    if c.sizeof(Key) != 40:
        raise Refused('Сочетание недоступно')
    attempting()
    if user.SendInput(4, sequence, c.sizeof(Key)) != 4:
        raise Refused('Браузер не принял сочетание')


def guard(valid, window):
    if not valid():
        raise InterruptedError
    require_focus(window)
    if not valid():
        raise InterruptedError


SCROLLS = ('down', 'up', 'pageup', 'pagedown', 'bottom', 'top')


class TabAnnotationChanged(Changed):
    """Only the active label differed before the first pattern lookup."""


def caption_frame(label, caption):
    """Keep both sides of a complete document name inside a browser label."""
    if not caption:
        return None
    before, found, after = label.partition(caption)
    if not found:
        return None
    if not before:
        return before, after
    # Accessibility providers can put a quoted document title between
    # localized status fields. A matching substring alone is insufficient.
    if (after and caption not in after
            and before[-1]+after[0] in ('""', "''", '«»', '“”', '„“', '‘’', '「」', '『』')):
        return before, after
    return None


def caption_visible(scene):
    """Some providers display only the application name in the native frame."""
    titles = (scene.selected, *scene.documents[:1])
    return any(i and i.name and i.complete_name and i.name in scene.title for i in titles)


def _names_document(label, name):
    # A provider may append a status or enclose the title in quotes.
    # A common lexical prefix of two titles does not corroborate a visit.
    frame = caption_frame(label, name)
    return bool(frame and (frame[0] or _caption_boundary(frame[1])))


def aligned_document(scene, framed):
    """A fresh RuntimeId alone cannot distinguish the departing page from the arrival."""
    tab, docs = scene.selected, scene.documents
    if (scene.private or scene.incomplete or not tab or not tab.complete_name
            or not docs or not docs[0].complete_name or not scene.unique(tab.uid)
            or not scene.unique(docs[0].uid)):
        return False
    name = docs[0].name
    if not _names_document(tab.name, name) or any(
            t.uid != tab.uid and _names_document(t.name, name) for t in scene.tabs):
        return False
    if framed:
        left, found, right = scene.title.partition(name)
        quoted = left and right and left[-1]+right[0] in ('""', '«»', '“”')
        if not found or (left and left[-1].isalnum()) or not (_caption_boundary(right) or quoted):
            return False
    return True


def consistent_document(scene):
    """Reject contradictions even on a fresh gesture without retained history."""
    if not scene.window.browser:
        return True
    if scene.unresolved_strip or not scene.documents:
        return False
    tab = scene.selected
    if not tab:
        return True
    # Some providers expose only the application name in the frame and
    # unrelated labels on every tab. A rival that names this document
    # is positive evidence of a conflict even when the frame is generic.
    framed = caption_visible(scene)
    if framed or any(t.uid != tab.uid and _names_document(t.name, scene.documents[0].name)
                     for t in scene.tabs):
        return aligned_document(scene, framed)
    return True


def annotation_changed(before, latest):
    """Only the current tab's displayed name may gain or lose an annotation."""
    return before.title == latest.title and _same_page_annotation(before, latest)


def _same_page_annotation(before, latest):
    """Keep the original document identity, complete name and entire strip."""
    if (before is latest or not before.window.browser or before.window != latest.window
            or before.private or latest.private
            or before.incomplete or latest.incomplete or not before.documents
            or before.documents != latest.documents):
        return False
    old, new = before.selected, latest.selected
    if (not old or not new or not old.uid or not old.complete_name or not new.complete_name
            or not aligned_document(before, False) or not aligned_document(latest, True)
            or old.name == new.name or replace(old,name=new.name) != new):
        return False
    return tuple(new if item == old else item for item in before.tabs) == latest.tabs


def viewport(scene, row):
    """Match the live document by provider identity and viewport, never by title alone."""
    if (scene.window.browser and row and row.uid and scene.selected and scene.documents
            and scene.documents[0] == row and row.role == 'Document'):
        return (scene.window, scene.selected.uid, row.uid, row.box, row.scroll, row.view,
                row.enabled, row.visible, row.ops, scene.incomplete)
    return (scene.surface, row)


def scroll_catalog(scene):
    """A scroll can retitle the active page. No other tab may change identity."""
    if not scene.window.browser or scene.private or scene.incomplete:
        return None
    tabs, docs = scene.tabs, scene.documents
    if not tabs or len({t.uid for t in tabs}) != len(tabs) or not docs or not docs[0].uid:
        return None
    return (scene.window, docs[0].uid,
            tuple((t.uid, t.selected, None if t.selected else (t.name, t.complete_name)) for t in tabs))


def relevant(scene, action):
    """Fingerprint the actual choice set, without depending on unrelated animations."""
    if action.op in ('reveal', 'inspect') and scene.window.browser:
        # Keep the actual evidence set, active source and document identity
        # fixed. A changing browser toolbar outside the document (status,
        # animations, inactive tabs) cannot alter this read-only choice.
        selected = scene.selected
        return (scene.window, (selected.uid, selected.name) if selected else None,
                scene.tabs if action.after_visit else (),
                tuple((d.uid, d.name, d.box) for d in scene.documents),
                tuple((i.uid, i.role, i.name, i.complete_name, i.visible, i.ops)
                      for i in scene.body if i.name), scene.incomplete)
    if action.op in ('invoke', 'toggle', 'choose', 'pick', 'reveal', 'inspect', 'check',
                     'expand', 'collapse'):
        return scene.surface, tuple((i.uid, i.name, i.complete_name, i.box, i.visible, i.enabled,
                                     i.toggle, i.selected, i.role, i.framework, i.ops, i.expanded)
                                    for i in scene.items if i.name)
    if action.op == 'tab' and action.value == 'history':
        # A document can update its own caption during the preceding verified
        # scroll. A return addresses one recorded identity, never that caption.
        return (scene.window, tuple((i.uid, i.selected) for i in scene.tabs),
                scene.documents[0].uid if scene.documents else None, scene.by_id(action.item.uid))
    if action.op == 'tab' and action.value == 'after-scroll':
        catalog = scroll_catalog(scene)
        if catalog is None:
            raise Changed()
        return catalog
    if action.op == 'tab':
        # A longer rival can have the same displayed prefix after truncation.
        return scene.surface[:3], tuple(t.complete_name for t in scene.tabs)
    if action.op == 'new':
        return scene.surface[:3]
    if action.op in SCROLLS:
        if action.value == 'position-check':
            return (scene.window, scene.title, scene.tabs, scene.documents, scene.body,
                    scene.document_ids, scene.duplicates, scene.incomplete)
        if action.value == 'arrival-check':
            return scene.surface, viewport(scene, scene.scrollable), evidence_set(scene), tuple(
                (t.uid,t.name,t.selected,t.complete_name) for t in scene.tabs)
        if action.value != 'source-check':
            return viewport(scene, scene.scrollable)
        # Include the observed alternatives in the final check. A changed
        # catalog can invalidate the source assessment for this movement.
        return viewport(scene, scene.scrollable), tuple(
            (t.uid,t.name,t.selected,t.complete_name) for t in scene.tabs)
    return scene.window, scene.title


def scroll_at(item, op):
    if not 0 <= item.scroll <= 100:
        raise Changed()
    if op in ('bottom', 'top'):
        return 100. if op == 'bottom' else 0.
    if not 0 < item.view < 100:
        raise Changed()
    # Percent of scrollable distance corresponding to part of one viewport.
    step = (85 if op.startswith('page') else 44) * item.view / (100-item.view)
    if step < .0001:
        # A whole step below the resolution of the cached percentage
        # cannot be distinguished from an ignored request.
        raise Refused('Не могу проверить величину прокрутки')
    return max(0., min(100., item.scroll + (1 if op.endswith('down') else -1) * step))


def unique_control(scene, target):
    """The prompt carries the control's label, never model-side position hints."""
    def printed(name):
        return ' '.join(normalize('NFKC', name).casefold().split())
    name = printed(target.name)
    if not name or sum(1 for row in scene.items if row.visible and row.enabled
                       and row.ops & {'Invoke', 'Toggle', 'SelectionItem', 'ExpandCollapse'}
                       and printed(row.name) == name) != 1:
        raise Refused('Несколько элементов с одинаковой подписью')


def same_content(before, after, *, dispatch=False):
    """Keep the original document and tab, including across provider refreshes."""
    def identity(scene):
        selected, docs = scene.selected, scene.documents
        if (scene.private or scene.unresolved_strip
                or (scene.window.browser and (not docs or not scene.unique(docs[0].uid)
                or selected and not scene.unique(selected.uid))) or (docs and not docs[0].uid)):
            raise Changed()
        return (scene.window, selected.uid if selected else None, docs[0].uid if docs else None,
                None if scene.window.browser else scene.title)
    if identity(after) != identity(before):
        raise Changed()
    if dispatch and before.window.browser:
        if not consistent_document(before) or not consistent_document(after):
            raise Changed()
        framed = caption_visible(before)
        if aligned_document(before, framed) and not aligned_document(after, framed):
            raise Changed()


def qt_focused(access, element):
    # A provider may expose a current row even when another widget owns focus.
    if not element.CurrentHasKeyboardFocus:
        return False
    focused = access.api.GetFocusedElement()
    return bool(focused and access.api.CompareElements(element, focused))


def pickable(window, item):
    """Only an unselected native Qt row can propose a separate click review."""
    return (not window.browser and item.framework == 'Qt' and item.role == 'ListItem'
            and item.visible and item.enabled and bool(item.uid) and item.complete_name
            and 'SelectionItem' in item.ops and 'Toggle' not in item.ops and not item.selected)


def qt_pick(access, win, item, selection, valid, attempting):
    """One local client click. No cursor movement and no retry on failed verification."""
    if not pickable(win, item):
        raise Changed()
    x, y = item.center
    u, v = win32gui.ScreenToClient(win.hwnd, (x, y))
    if not (0 <= u < 32768 and 0 <= v < 32768):
        raise Changed()

    def send():
        guard(valid, win)
        if win32gui.WindowFromPoint((x, y)) != win.hwnd:
            raise Changed()
        point = access.api.ElementFromPoint(U.tagPOINT(x, y))
        if (not access.api.CompareElements(point, access.refs[item.uid])
                or point.CurrentProcessId != win.pid or point.CurrentFrameworkId != 'Qt'
                or point.CurrentControlType != U.UIA_ListItemControlTypeId
                or point.CurrentIsPassword or not point.CurrentIsEnabled or point.CurrentIsOffscreen
                or not point.CurrentIsKeyboardFocusable or label(point.CurrentName, 150) != (item.name, True)):
            raise Changed()
        box = point.CurrentBoundingRectangle
        if ((box.left, box.top, box.right, box.bottom) != item.box or selection.CurrentIsSelected
                or win32gui.WindowFromPoint((x, y)) != win.hwnd or owner(win.hwnd) != win.pid
                or win32gui.ScreenToClient(win.hwnd, (x, y)) != (u, v)
                or any(user.GetAsyncKeyState(k) & 0x8000 for k in (1, 2, 4, 5, 6, 16, 17, 18, 91, 92))):
            raise Changed()
        guard(valid, win)
        packed = (v << 16) | u
        attempting()
        win32gui.PostMessage(win.hwnd, 0x201, 1, packed)
        win32gui.PostMessage(win.hwnd, 0x202, 0, packed)
    return send


def qt_list_choice(access, before, item, selection, valid, attempting):
    """Select and focus the same reviewed row using UIA only. A click can open it."""
    original = access.refs[item.uid]
    win = before.window
    def send():
        guard(valid, win)
        if not item.selected:
            attempting()
            selection.Select()
        guard(valid, win)
        # Selection may change the document, destroy the list or already focus it.
        refreshed = access.snapshot(win)
        same_content(before, refreshed)
        row, el = refreshed.by_id(item.uid), access.refs.get(item.uid)
        if (refreshed.incomplete or not row or not el or row.name != item.name
                or not row.complete_name or row.role != item.role or not row.enabled or not row.visible
                or not access.api.CompareElements(original, el)):
            raise Changed()
        unique_control(refreshed, row)
        if not row.selected or qt_focused(access, el) or not el.CurrentIsKeyboardFocusable:
            return
        selected = access.pattern(row, 'SelectionItem')
        if not selected.CurrentIsSelected:
            raise Changed()
        access.revalidate(row, el)
        guard(valid, win)
        if item.selected:
            attempting()
        try:
            el.SetFocus()
        except COMError:
            # Selection and focus are verified independently below.
            pass
    return send


def passages(scene):
    """Keep the same ordered evidence set for retrieval and validation."""
    if scene.private or scene.incomplete or scene.window.browser and not scene.documents:
        raise Refused('Содержимое недоступно')
    return tuple(i for i in scene.body if i.name and i.role not in (
        'Edit', 'Document', 'TabItem', 'Window', 'TitleBar', 'Pane', 'ToolBar')
        and (i.visible or 'ScrollItem' in i.ops))


def evidence_set(scene):
    # A reveal can move the viewport without changing which facts are
    # offered. Never accept a newly inserted or reworded alternative.
    return tuple((i.uid, i.role, i.name, i.complete_name) for i in passages(scene))


def require_evidence(scene, item):
    if (not item.name or not item.complete_name or item not in scene.body
            or item.role in ('Edit', 'Document') or scene.private or scene.incomplete):
        raise Refused('Не могу проверить текст целиком')
    if not item.uid or sum(row.uid == item.uid for row in scene.items) != 1:
        raise Changed()
    # A native option label is not a document answer. In particular,
    # treating a request to change a setting as Find must never scroll
    # an unreviewed tree, list or panel to expose that setting.
    if not scene.window.browser and (not item.visible or item.role != 'Text'):
        raise Refused('Не вижу подтверждения в тексте')


def painted_document(access, before, active, observed):
    """Reconcile the independent UIA and native updates after a viewport change."""
    win = before.window
    c.windll.dwmapi.DwmFlush()
    deadline = monotonic()+.65
    while True:
        guard(active, win)
        frame = access.snapshot(win)
        guard(active, win)
        same_content(before, frame)
        if not observed(frame):
            raise Changed()
        # A browser can publish an updated tab or document name before its
        # top-level HWND reflects that title. Only wait for a correspondence
        # actually observed before this scroll. A name cannot prove identity.
        # A tab name can also carry browser-supplied status annotations.
        # The document itself is the preferred source of the caption.
        old, new = before.documents[0], frame.documents[0]
        if not old.name or old.name not in before.title:
            old, new = before.selected, frame.selected
        if not (old and new and old.name and old.name in before.title and new.name != old.name
                and (not new.name or new.name not in frame.title)):
            return frame
        if monotonic() >= deadline:
            raise Changed()
        sleep(.025)


def arrived_tab(access, before, after, active):
    """Wait for a lagging frame caption without repeating the tab selection."""
    if not before.documents or not after.documents:
        return after
    old, new = before.documents[0], after.documents[0]
    if (old.uid == new.uid or not old.name or old.name not in before.title
            or not new.uid or not new.name or not new.complete_name
            or new.name in after.title or not caption_frame(after.selected.name, new.name)):
        return after
    deadline = monotonic()+.65
    while True:
        guard(active, before.window)
        frame = access.snapshot(before.window)
        guard(active, before.window)
        if (frame.private or frame.incomplete or frame.window != after.window
                or not frame.documents or not frame.unique(after.selected.uid) or not frame.unique(new.uid)
                or (frame.tabs != after.tabs and not _same_page_annotation(after, frame))
                or frame.documents[0].uid != new.uid or frame.documents[0].name != new.name
                or not frame.documents[0].complete_name):
            raise Changed()
        if new.name in frame.title:
            # The native caption can catch up one observation before the
            # selected label gains or loses its annotation. Only settle a
            # delayed arrival. Publish the fresh catalog for the next step
            # without changing the preflight rules or repeating Select.
            if monotonic() >= deadline:
                raise Changed()
            guard(active, before.window)
            settled = access.snapshot(before.window)
            guard(active, before.window)
            if (settled.private or settled.incomplete or settled.window != frame.window
                    or settled.title != frame.title or settled.documents != frame.documents
                    or not settled.unique(new.uid) or not settled.unique(after.selected.uid)
                    or (settled.tabs != frame.tabs and not annotation_changed(frame, settled))):
                raise Changed()
            return settled
        if monotonic() >= deadline:
            raise Changed()
        sleep(.025)


def check_departure(before, observed):
    """Keep the exact document identities that history will need to exclude."""
    if not before.window.browser:
        return
    expected = before.document_ids
    def unambiguous(frame):
        ids = set(expected)
        return (len(ids) == len(expected) and all(ids) and not ids.intersection(frame.duplicates)
                and sum(i.uid in ids for i in frame.items) == len(ids))

    if (before.private or before.incomplete or observed.private or observed.incomplete
            or expected != observed.document_ids
            or tuple(d.uid for d in observed.documents) != tuple(d.uid for d in before.documents)
            or not unambiguous(before) or not unambiguous(observed)
            or not before.selected or not before.unique(before.selected.uid)
            or not observed.selected or not observed.unique(observed.selected.uid)):
        raise Changed()


def check_selection(access, frame, win, item=None, original=None):
    """Bind the receipt to one live provider, even across secondary caption reads."""
    selected = frame.selected
    if (frame.private or frame.incomplete or frame.window != win or not selected
            or not frame.unique(selected.uid)):
        raise Changed()
    provider = access.refs.get(selected.uid)
    if provider is None or (item is not None and (item.uid != selected.uid or original is None
            or not access.api.CompareElements(original, provider))):
        raise Changed()


def recheck_departure(access, now, valid, *, scrolled=None):
    """Recheck the departing catalog after any dispatch observer."""
    win = now.window
    guard(valid, win)
    latest = access.snapshot(win, navigation=True) if win.browser else access.snapshot(win)
    guard(valid, win)
    # A provider lookup or the dispatch observer may have changed another
    # tab in this same HWND while the proposed target stayed identical.
    check_departure(now, latest)
    if latest.private or latest.incomplete:
        raise Changed()
    if latest.surface == now.surface and latest.tabs == now.tabs:
        return
    # A verified scroll may update the status on the departing page
    # after pattern lookup. Only a positional move from that same page
    # can survive it. No retry and no new target or pattern.
    if (scrolled is None or not annotation_changed(now, latest)
            or not scroll_catalog(now) or scroll_catalog(now) != scroll_catalog(latest)):
        raise Changed()
    selected, document = scrolled
    check_selection(access, latest, win, now.selected, selected)
    recheck_provider(access, win, latest.documents[0], document, valid)
    recheck_provider(access, win, latest.selected, selected, valid)


def recheck_strip(access, now, item, original, valid, *, scrolled=None):
    """Keep the original SelectionItem bound across a final catalog read."""
    recheck_departure(access, now, valid, scrolled=scrolled)
    recheck_provider(access, now.window, item, original, valid)


def recheck_provider(access, win, item, original, valid):
    # snapshot replaces the apartment's references. The pattern that will
    # receive input belongs to the old one, so prove provider identity first.
    fresh = access.refs.get(item.uid)
    if original is None or fresh is None or not access.api.CompareElements(original, fresh):
        raise Changed()
    guard(valid, win)
    access.revalidate(item, fresh)


def comparable(s):
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in s.casefold()).split())


def strip_signature(scene):
    tabs = scene.tabs
    labels = [comparable(t.name) for t in tabs]
    if (scene.private or scene.incomplete or not scene.selected or not 2 <= len(tabs) <= 24
            or not all(labels) or len(set(labels)) != len(tabs)
            or any(not t.complete_name or not t.uid for t in tabs)
            or len({t.uid for t in tabs}) != len(tabs)):
        raise Changed()
    return scene.window, tuple((t.uid, t.name) for t in tabs)


def added_status(before, latest, action):
    """Only a just-visited position may gain a status during scroll preflight."""
    if (action.op not in SCROLLS or action.value != 'position-check'
            or not annotation_changed(before, latest)
            or len(before.document_ids) != 1 or before.document_ids != latest.document_ids
            or before.duplicates != latest.duplicates or before.body != latest.body
            or not before.body or not aligned_document(before, True)):
        return False
    strip_signature(before)
    strip_signature(latest)
    doc = before.documents[0]
    return (doc == action.item == before.scrollable == latest.scrollable
            and before.selected.name == doc.name and latest.selected.name.startswith(doc.name)
            and latest.selected.name.count(doc.name) == 1)


def recheck_scroll(access, now, action, item, original, valid, brief, selected):
    """A retained Scroll or ScrollItem pattern can outlive its active page."""
    win = now.window
    guard(valid, win)
    latest = access.snapshot(win, navigation=True) if brief else access.snapshot(win)
    guard(valid, win)
    same_content(now, latest, dispatch=True)
    annotated = added_status(now, latest, action)
    if (latest.incomplete or latest.by_id(item.uid) != item
            or not annotated and relevant(latest, action) != relevant(now, action)):
        raise Changed()
    if action.op in SCROLLS:
        if latest.scrollable != item or not annotated and latest.surface != now.surface:
            raise Changed()
    else:
        require_evidence(latest, item)
        if evidence_set(now) != evidence_set(latest):
            raise Changed()
        access.require_document(latest, item)
    if win.browser and now.selected:
        check_selection(access, latest, win, now.selected, selected)
        if action.value == 'position-check':
            # The current label can gain the status between the full
            # observation and the final provider refresh. Only the exact
            # new row on a third complete observation can corroborate it.
            guard(valid, win)
            row = access.refreshed(latest.selected, access.refs[latest.selected.uid])
            if row != latest.selected:
                if not row or replace(row, name=latest.selected.name) != latest.selected:
                    raise Changed()
                # The third read replaces the entire apartment catalog.
                # Prove this generation of the document before losing it.
                recheck_provider(access, win, item, original, valid)
                guard(valid, win)
                updated = access.snapshot(win)
                guard(valid, win)
                if row != updated.selected or not added_status(latest, updated, action):
                    raise Changed()
                check_selection(access, updated, win, now.selected, selected)
                recheck_provider(access, win, row, selected, valid)
    recheck_provider(access, win, item, original, valid)


def recheck_control(access, now, action, item, original, valid, review_watch=None):
    """The approved object may survive alongside a newly conflicting control."""
    win = now.window
    guard(valid, win)
    latest = access.snapshot(win)
    guard(valid, win)
    same_content(now, latest, dispatch=True)
    if (latest.incomplete or latest.by_id(item.uid) != item
            or relevant(latest, action) != relevant(now, action)):
        raise Changed()
    unique_control(latest, item)
    if review_watch is not None:
        review_watch.verify(access, latest)
    elif action.op == 'invoke':
        access.require_invoke(win, item)
    recheck_provider(access, win, item, original, valid)


def execute(access, before, action, valid, active, approved=False, transition=None, issued=None,
            attempting=lambda: None, *, prepared=None, review_watch=None):
    """valid binds the exact proposal, active survives later speech for verification only."""
    win, op = before.window, action.op
    guard(valid, win)
    ticket = getattr(access, 'list_ticket', None)
    proof = None
    if action.list_step or isinstance(ticket, tuple):
        from desk_reveal import RevealWatch
        if (not action.list_step or op not in ('invoke','choose') or win.browser
                or not isinstance(ticket, tuple) or len(ticket) != 2 or type(ticket[0]) is not RevealWatch
                or approved is not action or review_watch is None or review_watch.before is not before
                or review_watch.action is not action or not ticket[1]() or not action.item
                or action.parent or action.window or action.value or action.visible_source or action.after_visit
                or op == 'choose' and (action.item.selected or action.item.framework == 'Qt')):
            raise Changed()
        proof = ticket[0]
    if action.parent is not None and (win.browser or not action.review or review_watch is None
                                      or review_watch.action is not action):
        raise Changed()
    if action.visible_source is not None:
        if (op not in ('inspect', 'tab') or action.after_visit or not win.browser
                or op == 'tab' and action.value
                or op == 'inspect' and (action.item != action.visible_source
                                        or action.value != 'visible-only')):
            raise Changed()
    if op in ('minimize','restore','maximize'):
        from desk_review import SizeWatch
        from desk_windows import operate
        if (approved is not action or action.item is not None or action.window != win
                or not isinstance(review_watch, SizeWatch) or review_watch.action is not action
                or review_watch.before is not before):
            raise Refused('Нужно подтвердить окно')

        def recheck():
            guard(valid, win)
            review_watch.verify(access, access.snapshot(win))
            guard(valid, win)

        def notify():
            if issued:
                issued()
            recheck()
        recheck()
        return operate(access, before, action, valid, active, transition, notify, attempting)
    if action.review and (not approved or not action.item or not action.item.complete_name):
        raise Refused('Нужно разрешение')
    if op == 'pick' and approved is not action:
        raise Refused('Нужно разрешение на щелчок')
    if op in ('expand', 'collapse'):
        from desk_expand import execute_expand
        return execute_expand(access, before, action, valid, active, approved=approved,
                              issued=issued, attempting=attempting, review_watch=review_watch)
    if op in ('switch', 'launch'):
        from desk_windows import operate
        return operate(access, before, action, valid, active, transition, issued, attempting)
    # Never publish a partial view. A no-op needs a full observation too.
    moves = (op == 'tab' and action.item and not action.item.selected or
             op in SCROLLS and action.item and scroll_at(action.item, op) != action.item.scroll)
    brief = (win.browser and moves and action.value not in ('arrival-check', 'position-check')
             and action.visible_source is None)
    if (prepared is not None and brief and op == 'tab' and not action.value
            and prepared is access._latest and prepared.window == win
            and not prepared.private and not prepared.incomplete
            and 0 <= monotonic()-prepared.captured <= .16):
        # A full read from this very apartment overlapped the checks on
        # this exact request. It cannot replace the final fresh strip,
        # provider and speech checks after the dispatch observer.
        now = prepared
    else:
        now = access.snapshot(win, navigation=True) if brief else access.snapshot(win)
    if review_watch is not None:
        if review_watch.action is not action or not approved:
            raise Changed()
        review_watch.verify(access, now)
        if proof:
            proof.observe(access, now, valid)
        guard(valid, win)
    if (now.private != before.private or
            relevant(before, action) != relevant(now, action) and not added_status(before, now, action)):
        if op == 'tab' and not action.value and moves and annotation_changed(before, now):
            raise TabAnnotationChanged()
        raise Changed()
    if action.visible_source is not None:
        # A visible-only answer on a fresh page requires direct evidence
        # from the original providers. It cannot establish an arrival.
        same_content(before, now)
        confirm_view(access, now, action.visible_source)
        guard(valid, win)
    if op in ('new', 'tab'):
        check_departure(before, now)
    elif action.visible_source is None:
        same_content(before, now, dispatch=True)
    scrolled = None
    if (win.browser and op == 'tab' and action.value == 'after-scroll'
            and now.selected and now.documents):
        scrolled = access.refs.get(now.selected.uid), access.refs.get(now.documents[0].uid)
    selected = None
    if win.browser and op in (*SCROLLS, 'inspect', 'reveal') and now.selected:
        selected = access.refs.get(now.selected.uid)
        if selected is None:
            raise Changed()
    if action.item:
        item = now.by_id(action.item.uid)
        if not item or not item.enabled:
            raise Changed()
        original = access.refs.get(item.uid)
        if op in SCROLLS:
            if viewport(now, item) != viewport(before, action.item):
                raise Changed()
        elif item != action.item:
            raise Changed()
    if op == 'new':
        if not win.browser or not now.selected or now.incomplete or now.private:
            raise Refused('Не вижу вкладки браузера')
        old = {i.uid for i in now.tabs}
        send = lambda: new_tab(valid, win, attempting)
        def observed(s):
            ids = {i.uid for i in s.tabs}
            return len(ids-old) == 1 and old <= ids and s.selected and s.selected.uid not in old
    elif op == 'tab':
        if item not in now.tabs or not item.visible or now.incomplete:
            raise Changed()
        if item.selected:
            return Result(now, changed=False)
        select = access.pattern(item, 'SelectionItem')
        send = select.Select
        def observed(s):
            return s.selected and s.selected.uid == item.uid
    elif op in SCROLLS:
        if not item.visible or now.scrollable != item:
            raise Changed()
        target = scroll_at(item, op)
        if target == item.scroll:
            return Result(now, changed=False)
        obj = access.pattern(item, 'Scroll')
        if (not obj.CurrentVerticallyScrollable
                or round(obj.CurrentVerticalScrollPercent, 4) != item.scroll):
            raise Changed()
        send = lambda: obj.SetScrollPercent(-1., target)
        def observed(s):
            row = s.by_id(item.uid)
            if (not row or row.scroll < 0 or row.role != item.role or not row.visible
                    or not row.enabled or row != s.scrollable):
                return False
            if op in ('bottom', 'top'):
                # Even a tiny percentage can span many lines in a long
                # document. Only the requested UIA endpoint is evidence.
                return row.scroll == target
            # UIA percentages can be rounded to device pixels. Reject a
            # provider that jumps to a boundary, stops partway or resizes
            # the viewport while fulfilling a bounded relative movement.
            if (row.box != item.box or not 0 < row.view < 100
                    or abs(row.view-item.view) > min(.01, .01*item.view)
                    or not 0 <= row.scroll <= 100):
                return False
            height = max(1, item.box[3]-item.box[1])
            pixel = 100 * item.view / (height * (100-item.view))
            tolerance = min(abs(target-item.scroll)*.05, .00005 + 2*pixel)
            return abs(row.scroll-target) <= tolerance
    elif op in ('inspect', 'reveal'):
        require_evidence(now, item)
        if action.value == 'visible-only' and (
                op != 'inspect' or not item.visible or item.role != 'Text'
                or not now.window.browser or not now.selected or item not in now.body):
            raise Changed()
        candidates = evidence_set(now)
        if candidates != evidence_set(before):
            raise Changed()
        if item.visible:
            access.require_document(now, item)
            guard(valid, win)
            return Result(now, item.name, False)
        send = access.pattern(item, 'ScrollItem').ScrollIntoView
        def observed(s):
            row = s.by_id(item.uid)
            if not row or not row.visible:
                return False
            require_evidence(s, row)
            if evidence_set(s) != candidates:
                raise Changed()
            return row.name == item.name and row.role == item.role
    elif op == 'check':
        if item.visible and item.toggle in (0, 1) and str(item.toggle) == action.value:
            return Result(now, 'Уже включено' if item.toggle else 'Уже выключено', False)
        raise Changed()
    elif op in ('choose', 'pick', 'toggle', 'invoke'):
        if not item.visible or not item.name or now.private or now.incomplete:
            raise Changed()
        unique_control(now, item)
        if op in ('choose', 'pick'):
            select = access.pattern(item, 'SelectionItem')
            el = access.refs[item.uid]
            local_list = (item.role == 'ListItem' and el.CurrentFrameworkId == 'Qt'
                          and not win.browser)
            if proof and local_list:
                # This chain authorizes only SelectionItem.Select. Never
                # enter the separate Qt helper which may also move focus.
                raise Changed()
            if op == 'pick':
                if not local_list:
                    raise Changed()
                send = qt_pick(access, win, item, select, valid, attempting)
            elif item.selected and (not local_list or qt_focused(access, el)):
                return Result(now, changed=False)
            else:
                send = (qt_list_choice(access, now, item, select, valid, attempting)
                        if local_list else select.Select)
        elif op == 'toggle':
            toggle = access.pattern(item, 'Toggle')
            if (item.toggle not in (0, 1) or toggle.CurrentToggleState != item.toggle
                    or action.value != str(1 - item.toggle)):
                raise Changed()
            el = access.refs[item.uid]
            send = toggle.Toggle
        else:
            send = access.pattern(item, 'Invoke').Invoke
        def observed(s):
            row = s.by_id(item.uid)
            if op == 'invoke':
                # A changed invocation target is useful evidence of delivery only.
                return row is None or row.name != item.name or not row.enabled or not row.visible
            if (s.incomplete or not row or not row.visible or not row.enabled or not row.complete_name
                    or row.role != item.role or row.framework != item.framework or row.uid not in access.refs
                    or not access.api.CompareElements(el, access.refs[row.uid])):
                raise Changed()
            if op == 'toggle':
                # A stateful button can legitimately rename itself (e.g. Show → Hide).
                return ('Toggle' in row.ops and str(row.toggle) == action.value
                        and (row.name == item.name or item.role in ('Button', 'CheckBox')
                             and row.box == item.box)
                        and toggle.CurrentToggleState == row.toggle)
            return (row.name == item.name and 'SelectionItem' in row.ops and row.selected
                    and (not local_list or access.pattern(row, 'SelectionItem').CurrentIsSelected))
    else:
        raise Refused('Действие недоступно')
    guard(valid, win)
    if issued:
        issued()
    # A provider lookup or dispatch observer can cross a rebind or interruption.
    if op == 'new':
        recheck_departure(access, now, valid)
    if action.item:
        guard(valid, win)
        if op == 'invoke':
            access.require_invoke(win, item)
        if op in ('reveal', 'inspect'):
            access.require_document(now, item)
        access.revalidate(item, original)
        if op == 'tab':
            recheck_strip(access, now, item, original, valid, scrolled=scrolled)
            if action.visible_source is not None:
                fresh = access.snapshot(win)
                guard(valid, win)
                check_departure(now, fresh)
                if fresh.surface != now.surface or fresh.tabs != now.tabs:
                    raise Changed()
                confirm_view(access, fresh, action.visible_source)
                recheck_provider(access, win, item, original, valid)
        elif op in (*SCROLLS, 'inspect', 'reveal'):
            recheck_scroll(access, now, action, item, original, valid, brief, selected)
        elif action.review:
            recheck_control(access, now, action, item, original, valid, review_watch)
            if proof:
                if access.list_ticket is not ticket or not ticket[1]():
                    raise Changed()
                bind = proof.bind if op == 'invoke' else proof.bind_choice
                bind(access, access._latest, action, approved, valid)
            if op == 'toggle' and toggle.CurrentToggleState != item.toggle:
                raise Changed()
    guard(valid, win)
    # Local keyboard and Qt helpers perform further checks before their
    # first native call. Only that call makes replay unsafe.
    if op not in ('new', 'pick') and not (op == 'choose' and local_list):
        attempting()
    send()
    if proof and op == 'invoke':
        return proof.confirm(access, valid, active)
    deadline = monotonic()+1.45

    def choice_current():
        # A provider call can outlive the receipt budget. Keep checking
        # through the last focus/selection read, never resend on timeout.
        return (monotonic() < deadline and active() and valid() and
                access.list_ticket is ticket and ticket[1]() and monotonic() < deadline)

    while active():
        require_focus(win)
        if proof and op == 'choose':
            guard(choice_current, win)
        after = access.snapshot(win)
        if proof and op == 'choose':
            guard(choice_current, win)
        if op not in ('tab', 'new'):
            same_content(now, after)
        if observed(after):
            if win.browser and op in ('tab', 'new'):
                if op == 'tab':
                    check_selection(access, after, win, item, original)
                    settled = arrived_tab(access, now, after, active)
                    if settled is not after:
                        check_selection(access, settled, win, item, original)
                    after = settled
                else:
                    check_selection(access, after, win)
            elif win.browser and op in ('reveal', 'inspect', *SCROLLS):
                # The next operation must bind to a consistent document.
                # Never resend the scroll to obtain a missing observation.
                after = painted_document(access, now, active, observed)
                if now.selected:
                    check_selection(access, after, win, now.selected, selected)
            if op in ('reveal', 'inspect'):
                access.require_document(after, after.by_id(item.uid))
            # Controls without a structured result must never authorize the next step.
            if op == 'invoke':
                return Result(after, 'Нажал · результат не подтверждён', verified=False)
            if proof and op == 'choose':
                result = proof.confirm_choice(access, after, choice_current)
                guard(choice_current, win)
                return result
            if op in ('choose', 'pick') and local_list and not qt_focused(access, access.refs[item.uid]):
                if monotonic() < deadline:
                    sleep(.025)
                    continue
                return Result(after, 'Элемент выделен · фокус не подтверждён', verified=False)
            guard(active, win)
            return Result(after, item.name if op in ('inspect', 'reveal') else '')
        if proof and op == 'choose':
            # An intervening transition must not be hidden by a later
            # matching receipt. Never send another selection on a miss.
            raise Changed()
        if monotonic() >= deadline:
            raise Refused('Не удалось проверить результат')
        sleep(.025)
    raise InterruptedError
