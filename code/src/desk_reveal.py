"""Narrow observation of a reviewed native disclosure. No actuation or approvals."""
from dataclasses import dataclass, replace
from functools import wraps
from threading import get_ident
from time import monotonic, sleep
from weakref import ref

from desk_access import Changed, PROPS, ROLES, Refused, U
from desk_actions import Result, guard, same_content, unique_control
from desk_expand import _belongs, _flag, _geometry, _inside, _subtree
from desk_review import ReviewWatch


_LAYOUT = ('Group', 'Pane')
_OPS = {'Button': {'Invoke'}, 'List': set(), 'ListItem': {'SelectionItem', 'ScrollItem'},
        'Group': set(), 'Pane': set(), 'Text': {'Text'}, 'CheckBox': {'Toggle'}}


def _require(condition):
    if not condition:
        raise Changed()


def _identical(access, pinned, other, uid):
    _require(pinned and other and not pinned.CurrentIsPassword and not other.CurrentIsPassword
             and tuple(pinned.GetRuntimeId() or ()) == tuple(other.GetRuntimeId() or ()) == uid
             and access.api.CompareElements(pinned, other))


def _relationship(access, button, listing):
    relation = access.refs[button.uid].CurrentControllerFor
    _require(relation and relation.Length == 1)
    _identical(access, access.refs[listing.uid], relation.GetElement(0), listing.uid)


def _selection(access, listing, rows, check):
    target = access.refs[listing.uid]
    selection = target.GetCurrentPattern(U.UIA_SelectionPatternId).QueryInterface(
        U.IUIAutomationSelectionPattern)
    required = _flag(selection.CurrentIsSelectionRequired)
    _require(not _flag(selection.CurrentCanSelectMultiple))
    expected = [r for r in rows if r.selected]
    _require(int(required) <= len(expected) <= 1)
    for row in rows:
        check()
        item = access.pattern(row, 'SelectionItem')
        _identical(access, target, item.CurrentSelectionContainer, listing.uid)
        _require(_flag(item.CurrentIsSelected) == row.selected)
    actual = selection.GetCurrentSelection()
    _require(actual and actual.Length == len(expected))
    if expected:
        uid = expected[0].uid
        _identical(access, access.refs[uid], actual.GetElement(0), uid)
    return required


def _inside_row(access, win, client, row):
    _inside(win, client, row)
    point = access.api.ElementFromPoint(U.tagPOINT(*row.center))
    _identical(access, access.refs[row.uid], point, row.uid)
    _require(point.CurrentProcessId == win.pid and not point.CurrentIsOffscreen)


def _container(box, row):
    a,b,c,d = row.box
    _require(box[0] <= a < c <= box[2] and box[1] <= b < d <= box[3])


@dataclass(frozen=True, repr=False)
class _Frame:
    scene: object
    refs: dict
    scope: tuple
    focus: tuple
    required: bool
    listing: object
    rows: tuple

    def recheck(self, access, button, valid):
        """Close the gap left by a potentially slow mutable-field scan."""
        win = self.scene.window
        check = lambda: guard(valid, win)
        check()
        _require(access._latest is self.scene and _geometry(win, button) == self.scope[1])
        _require(_selection(access, self.listing, self.rows, check) == self.required)
        pinned = {uid: values for uid, *values in self.scope[2]}
        for item in (button, self.listing, *self.rows):
            check()
            node = access.refs[item.uid]
            _identical(access, self.refs[item.uid], node, item.uid)
            parent = access.api.RawViewWalker.GetParentElementBuildCache(node, access.structure)
            expected, handle, framework, kind, alias = pinned[item.uid]
            _identical(access, self.refs[expected], parent, expected)
            _require((int(node.CurrentNativeWindowHandle) & 0xffffffff) == handle
                     and (node.CurrentFrameworkId or '') == framework
                     and node.CurrentClassName == kind and node.CurrentAutomationId == alias
                     and _flag(node.CurrentIsOffscreen) == (not item.visible)
                     and _flag(node.CurrentIsEnabled) == item.enabled)
            access.revalidate(item, node)
        _relationship(access, button, self.listing)
        focused = access.api.GetFocusedElement()
        _identical(access, self.refs[self.focus], focused, self.focus)
        _require(focused.CurrentProcessId == win.pid and _flag(focused.CurrentHasKeyboardFocus)
                 and access._latest is self.scene)
        check()

    def compare(self, access, prior, valid, *, opening=False, choice=None):
        _require(self.scope == prior.scope and self.required == prior.required
                 and self.refs.keys() == prior.refs.keys())
        _require(self.focus == prior.focus or choice is not None and self.focus == choice)
        for uid, pinned in prior.refs.items():
            guard(valid, self.scene.window)
            _identical(access, pinned, self.refs[uid], uid)
        # A disclosure may change only the visibility and bounds of the
        # pre-existing list and its direct rows. Preserve even item order.
        allowed = {prior.listing.uid, *(r.uid for r in prior.rows)} if opening else set()
        options = {r.uid for r in prior.rows}
        _require(choice is None or not opening and choice in options)
        for a,b in zip(prior.scene.items, self.scene.items, strict=True):
            if choice is not None and a.uid in options:
                # Only this exact row can be selected. All siblings must
                # now be unselected, even if a stale container says otherwise.
                a = replace(a, selected=a.uid == choice)
            _require((replace(b, visible=a.visible, box=a.box) if a.uid in allowed else b) == a)


def _read(access, scene, button, valid, *, choice=None):
    win = scene.window
    check = lambda: guard(valid, win)
    check()
    _require(access._latest is scene and not win.browser and not scene.private and not scene.incomplete
             and not scene.duplicates and not access._unsafe_ancestors and 3 <= len(scene.items) <= 32
             and scene.by_id(button.uid) == button and button.visible and button.enabled)
    root, key = access._native_root, access._native_key
    _require(key and root and root.CurrentProcessId == win.pid and not root.CurrentIsPassword
             and (int(root.CurrentNativeWindowHandle) & 0xffffffff) == win.hwnd
             and root.CurrentControlType == U.UIA_WindowControlTypeId
             and root.CurrentIsEnabled and not root.CurrentIsOffscreen)
    _identical(access, root, access.api.ElementFromHandle(win.hwnd), key)
    window = root.GetCurrentPattern(U.UIA_WindowPatternId).QueryInterface(U.IUIAutomationWindowPattern)
    _require(not _flag(window.CurrentIsModal)
             and window.CurrentWindowInteractionState == U.WindowInteractionState_ReadyForUserInteraction)
    unique_control(scene, button)
    access.require_document(scene, button)
    access.require_invoke(win, button)
    geometry = _geometry(win, button)
    raw = _subtree(access, win, root, valid)
    # Refuse filtered, virtualized, unnamed or unaccounted-for raw nodes.
    _require(len(raw) == len(scene.items) and key not in raw and raw.keys() == access.refs.keys()
             and raw.keys() == {r.uid for r in scene.items})
    listing, = (r for r in scene.items if r.role == 'List')
    rows = tuple(r for r in scene.items if r.role == 'ListItem')
    _require(1 <= len(rows) <= 16 and listing.enabled)
    _relationship(access, button, listing)
    providers = {key:root, **access.refs}
    parents, states = {}, []
    focused = access.api.GetFocusedElement()
    _require(focused and focused.CurrentProcessId == win.pid and not focused.CurrentIsPassword)
    focus = tuple(focused.GetRuntimeId() or ())
    _require(focus in providers and (focus == choice or focus not in {listing.uid, *(r.uid for r in rows)}))
    _identical(access, providers[focus], focused, focus)
    for r in scene.items:
        check()
        _require(r.uid and r.name and r.complete_name and r.role in _OPS and r.ops <= _OPS[r.role])
        node = providers[r.uid]
        _identical(access, node, raw[r.uid], r.uid)
        _require(node.CurrentProcessId == win.pid and ROLES.get(node.CurrentControlType) == r.role
                 and _flag(node.CurrentHasKeyboardFocus) == (focus == r.uid)
                 and _flag(node.CurrentIsOffscreen) == (not r.visible))
        for prop in (U.UIA_IsValuePatternAvailablePropertyId, U.UIA_IsRangeValuePatternAvailablePropertyId):
            _require(not _flag(node.GetCurrentPropertyValueEx(prop, True)))
        if r.role == 'CheckBox':
            _require('Toggle' in r.ops and r.toggle in (0,1,2))
        handle = int(node.CurrentNativeWindowHandle) & 0xffffffff
        if handle:
            _belongs(win, handle)
        parent = access.api.RawViewWalker.GetParentElementBuildCache(node, access.structure)
        _require(parent and not parent.CachedIsPassword)
        uid = tuple(parent.GetCachedPropertyValue(PROPS['RuntimeId']) or ())
        _require(uid in providers and uid != r.uid)
        _identical(access, providers[uid], parent, uid)
        framework = node.CurrentFrameworkId or ''
        if r.role == 'ListItem':
            _require(uid == listing.uid and r.enabled and 'SelectionItem' in r.ops
                     and r.visible == listing.visible and r.framework == framework and framework != 'Qt')
            if r.visible:
                _container(listing.box, r)
                unique_control(scene, r)
                _inside_row(access, win, geometry[0], r)
        else:
            _require(uid == key or scene.by_id(uid).role in _LAYOUT)
        parents[r.uid] = uid
        states.append((r.uid, uid, handle, framework,
                       node.CurrentClassName, node.CurrentAutomationId))
        access.revalidate(r, node)
    for uid in parents:
        seen = set()
        while uid != key:
            _require(uid not in seen)
            seen.add(uid)
            uid = parents[uid]
    owner = parents[button.uid]
    _require(owner == parents[listing.uid])
    if owner != key:
        holder = scene.by_id(owner)
        _require(holder.visible and holder.enabled)
        _container(holder.box, button)
        if listing.visible:
            _container(holder.box, listing)
    if listing.visible:
        _inside(win, geometry[0], listing)
    required = _selection(access, listing, rows, check)
    _inside_row(access, win, geometry[0], button)
    check()
    _relationship(access, button, listing)
    access.require_invoke(win, button)
    _identical(access, root, access.api.ElementFromHandle(win.hwnd), key)
    _require(access._latest is scene and not _flag(window.CurrentIsModal)
             and window.CurrentWindowInteractionState == U.WindowInteractionState_ReadyForUserInteraction
             and _geometry(win, button) == geometry)
    check()
    identity = key, root.CurrentFrameworkId, root.CurrentClassName, root.CurrentAutomationId
    return _Frame(scene, providers, (identity, geometry, tuple(states)), focus, required, listing, rows)


def _terminal(method):
    """Any failed sample invalidates the proof, even if a later read matches."""
    @wraps(method)
    def protected(self, access, *args, **kwargs):
        try:
            _require(self._thread == get_ident() and self._access() is access
                     and self._phase not in ('dead','finished') and not self._busy)
            self._busy = True
            result = method(self, access, *args, **kwargs)
            _require(self._phase != 'dead')
            self._busy = False
            return result
        except Exception as exc:
            self.invalidate()
            if isinstance(exc, (Refused, InterruptedError)):
                raise
            raise Changed() from None
    return protected


class RevealWatch:
    """Single UIA apartment. A verified appearance never authorizes a choice."""
    def __init__(self, access, review_watch, valid):
        self._thread, self._access = get_ident(), ref(access)
        self._review = review_watch
        self._opened = access._latest
        self._phase, self._busy = 'start', False
        self._start(access, valid)

    def invalidate(self):
        """Owner must call this on observation failure, rejection or an uncertain send."""
        self._phase = 'dead'
        if type(self._review) is ReviewWatch:
            self._review.revoked.set()

    @_terminal
    def _start(self, access, valid):
        watch = self._review
        _require(type(watch) is ReviewWatch and not getattr(watch, '_reveal_claimed', False))
        watch._reveal_claimed = True
        action, before, now = watch.action, watch.before, access._latest
        _require(now is not before and now.captured > before.captured
                 and action.op == 'invoke' and action.review and action.item.role == 'Button'
                 and action.item.ops == {'Invoke'} and not action.parent and not action.value
                 and not action.window and not action.visible_source and not action.after_visit
                 and not before.window.browser and not before.duplicates and now.items == before.items)
        self._button, self._win = action.item, before.window
        self._action, self._before, self._revoked = action, before, watch.revoked
        guard(valid, self._win)
        watch.verify(access, now)
        self._prior = _read(access, now, self._button, valid)
        _require(not self._prior.listing.visible and not watch.revoked.is_set())
        self._phase = 'review'

    def _sample(self, access, scene, valid):
        guard(valid, self._win)
        _require(self._phase in ('review','shown','choice'))
        if self._review:
            _require(self._review.action is self._action and self._review.before is self._before
                     and self._review.revoked is self._revoked)
            self._review.verify(access, scene)
        same_content(self._prior.scene, scene, dispatch=True)
        frame = _read(access, scene, self._button, valid)
        frame.compare(access, self._prior, valid)
        guard(valid, self._win)
        _require(not self._review or not self._review.revoked.is_set())
        return frame

    @_terminal
    def observe(self, access, scene, valid):
        self._sample(access, scene, valid)

    @_terminal
    def verify(self, access, scene, valid):
        _require(self._phase == 'review')
        self._sample(access, scene, valid)

    def _bind(self, access, scene, action, approved, valid):
        watch = self._review
        _require(approved is action and action is watch.action and not getattr(watch, '_used', False))
        _require(scene is not self._opened and scene.captured > self._opened.captured
                 and scene is not self._prior.scene and scene.captured > self._prior.scene.captured)
        self._prior = self._sample(access, scene, valid)
        self._prior.recheck(access, self._button, valid)
        _require(not self._revoked.is_set())
        watch._used = True

    @_terminal
    def bind(self, access, scene, action, approved, valid):
        _require(self._phase == 'review')
        self._bind(access, scene, action, approved, valid)
        self._phase = 'bound'

    @_terminal
    def confirm(self, access, valid, active):
        """Only after the caller's single approved Invoke returned successfully."""
        _require(self._phase == 'bound')
        deadline = monotonic()+1.45
        witness = None
        last = self._prior.scene

        def current():
            return (valid() and active() and self._review.revoked is self._revoked
                    and not self._revoked.is_set() and self._review.action is self._action)

        while monotonic() < deadline:
            guard(current, self._win)
            scene = access.snapshot(self._win)
            _require(scene is not last and scene.captured > last.captured)
            last = scene
            same_content(self._prior.scene, scene)
            now = _read(access, scene, self._button, current)
            now.compare(access, self._prior, current, opening=now.listing.visible)
            if witness:
                now.compare(access, witness, current)
                now.recheck(access, self._button, current)
                guard(current, self._win)
                _require(monotonic() < deadline and now.listing.visible)
                self._prior, self._review, self._phase = now, None, 'shown'
                return Result(scene, 'Список показан', disclosed=tuple(r.uid for r in now.rows))
            if now.listing.visible:
                witness = now
            sleep(.05)
        raise Refused('Не удалось проверить появление списка')

    @_terminal
    def verify_choice(self, access, scene, review_watch, valid):
        _require(type(review_watch) is ReviewWatch and self._phase in ('shown','choice'))
        if self._phase == 'shown':
            self._review = review_watch
            _require(not getattr(review_watch, '_reveal_claimed', False)
                     and review_watch.revoked is not self._revoked
                     and scene is not self._prior.scene and scene.captured > self._prior.scene.captured)
            self._opened = scene
            review_watch._reveal_claimed = True
            action = review_watch.action
            self._action, self._before, self._revoked = action, review_watch.before, review_watch.revoked
            _require(review_watch.before is self._prior.scene and action.op == 'choose'
                     and action.item in self._prior.rows and not action.item.selected
                     and not action.parent and not action.value and not action.window
                     and not action.after_visit and not action.visible_source)
            self._phase = 'choice'
        _require(self._review is review_watch)
        self._sample(access, scene, valid)

    @_terminal
    def bind_choice(self, access, scene, action, approved, valid):
        _require(self._phase == 'choice')
        self._bind(access, scene, action, approved, valid)
        self._phase = 'consumed'

    @_terminal
    def confirm_choice(self, access, scene, valid):
        """One terminal postcondition after the caller's verified Select."""
        _require(self._phase == 'consumed' and self._review._used
                 and scene is not self._prior.scene and scene.captured > self._prior.scene.captured)

        def current():
            return (valid() and self._review.revoked is self._revoked and not self._revoked.is_set()
                    and self._review.action is self._action and self._review.before is self._before)

        guard(current, self._win)
        same_content(self._prior.scene, scene)
        uid = self._action.item.uid
        now = _read(access, scene, self._button, current, choice=uid)
        now.compare(access, self._prior, current, choice=uid)
        guard(current, self._win)
        access.require_document(scene, scene.by_id(uid))
        # A provider lookup can span another edit. Recheck the whole
        # selection and real focus after resolving the parent chain.
        guard(current, self._win)
        now.recheck(access, self._button, current)
        guard(current, self._win)
        self._phase, self._review = 'finished', None
        return Result(scene)
