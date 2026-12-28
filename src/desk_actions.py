"""Typed, foreground-only tools. Untrusted strings never reach an input primitive."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass
from time import monotonic, sleep

import pywin32_bootstrap
import win32gui

from desk_access import Changed, Refused, Scene, Item, Window, user
from desk_keys import INPUT_TAG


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

    @property
    def review(self):
        return self.op in ('invoke', 'toggle', 'choose')


@dataclass(frozen=True)
class Result:
    scene: Scene
    detail: str = ''
    changed: bool = True
    verified: bool = True


class Key(c.Structure):
    # INPUT's union is aligned to a pointer on x64.
    _fields_ = [('type', c.c_size_t), ('vk', w.WORD), ('scan', w.WORD),
                ('flags', w.DWORD), ('time', w.DWORD), ('tag', c.c_size_t),
                ('pad', c.c_size_t)]


def new_tab():
    if any(user.GetAsyncKeyState(vk) & 0x8000 for vk in (16, 17, 18, 91, 92, 84)):
        raise Refused('Отпусти клавиши')
    sequence = (Key * 4)(*(Key(1, vk, 0, flags, 0, INPUT_TAG, 0)
                           for vk, flags in ((17, 0), (84, 0), (84, 2), (17, 2))))
    if c.sizeof(Key) != 40 or user.SendInput(4, sequence, c.sizeof(Key)) != 4:
        raise Refused('Браузер не принял сочетание')


def guard(valid, window):
    if not valid():
        raise InterruptedError
    if not window.valid():
        raise Changed()


def relevant(scene, action):
    """Fingerprint the actual choice set, without depending on unrelated animations."""
    if action.op in ('invoke', 'toggle', 'choose', 'reveal', 'inspect', 'check'):
        return scene.surface, tuple((i.uid, i.name, i.box, i.visible, i.enabled, i.toggle, i.selected)
                                    for i in scene.items if i.name)
    if action.op in ('tab', 'new'):
        return scene.surface[:3]
    if action.op in ('up', 'down', 'bottom', 'top', 'pageup', 'pagedown'):
        return scene.surface, scene.scrollable
    return scene.window, scene.title


def scroll_at(item, op):
    if op in ('bottom', 'top'):
        return 100. if op == 'bottom' else 0.
    # Percent of scrollable distance corresponding to part of one viewport.
    step = (85 if op.startswith('page') else 44) * item.view / max(1, 100-item.view)
    return max(0., min(100., item.scroll + (1 if op.endswith('down') else -1) * max(.05, step)))


def execute(access, before, action, valid, active, approved=False, transition=None, issued=None):
    """valid binds the exact proposal, active survives later speech for verification only."""
    win, op = before.window, action.op
    guard(valid, win)
    if action.review and not approved:
        raise Refused('Нужно разрешение')
    if op in ('switch', 'launch', 'minimize', 'restore', 'maximize'):
        from desk_windows import operate
        return operate(access, before, action, valid, active, transition, issued)
    now = access.snapshot(win)
    if relevant(before, action) != relevant(now, action) or now.private != before.private:
        raise Changed()
    if action.item:
        item = now.by_id(action.item.uid)
        if not item or item != action.item or not item.enabled:
            raise Changed()
    if op == 'new':
        if not win.browser or not now.selected or now.incomplete or now.private:
            raise Refused('Не вижу вкладки браузера')
        old = {i.uid for i in now.tabs}
        send = new_tab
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
    elif op in ('down', 'up', 'bottom', 'top', 'pageup', 'pagedown'):
        if not item.visible or now.scrollable != item:
            raise Changed()
        target = scroll_at(item, op)
        if abs(target - item.scroll) < .001:
            return Result(now, changed=False)
        obj = access.pattern(item, 'Scroll')
        if not obj.CurrentVerticallyScrollable or abs(obj.CurrentVerticalScrollPercent-item.scroll) > .01:
            raise Changed()
        send = lambda: obj.SetScrollPercent(-1., target)
        def observed(s):
            row = s.by_id(item.uid)
            if not row or row.scroll < 0:
                return False
            if op in ('bottom', 'top'):
                return abs(row.scroll-target) < .1
            return (row.scroll-item.scroll)*(target-item.scroll) > 0
    elif op in ('inspect', 'reveal'):
        if not item.name or now.private or item.role in ('Edit', 'Document'):
            raise Refused('Не могу показать этот элемент')
        if item.visible:
            return Result(now, item.name, False)
        send = access.pattern(item, 'ScrollItem').ScrollIntoView
        def observed(s):
            row = s.by_id(item.uid)
            return row and row.visible and row.name == item.name
    elif op == 'check':
        if item.visible and item.toggle in (0, 1) and str(item.toggle) == action.value:
            return Result(now, 'Уже включено' if item.toggle else 'Уже выключено', False)
        raise Changed()
    elif op in ('choose', 'toggle', 'invoke'):
        if not item.visible or not item.name or now.private or now.incomplete:
            raise Changed()
        if op == 'choose':
            if item.selected:
                return Result(now, changed=False)
            select = access.pattern(item, 'SelectionItem')
            def send():
                select.Select()
                # Some providers distinguish the selected set from the
                # current item. Move focus only to the same approved row.
                if item.role == 'ListItem':
                    el = access.refs[item.uid]
                    if (not el.CurrentHasKeyboardFocus and el.CurrentIsKeyboardFocusable
                            and select.CurrentIsSelected and el.CurrentIsEnabled):
                        guard(valid, win)
                        el.SetFocus()
        elif op == 'toggle':
            toggle = access.pattern(item, 'Toggle')
            if (item.toggle not in (0, 1) or toggle.CurrentToggleState != item.toggle
                    or action.value != str(1 - item.toggle)):
                raise Changed()
            send = toggle.Toggle
        else:
            send = access.pattern(item, 'Invoke').Invoke
        def observed(s):
            row = s.by_id(item.uid)
            if op == 'toggle':
                return (row and row.role == item.role and str(row.toggle) == action.value
                        and (row.name == item.name or item.role == 'Button' and row.box == item.box))
            if op == 'choose':
                return row and row.name == item.name and row.selected
            # A changed invocation target is useful evidence of delivery only.
            return row is None or row.name != item.name or not row.enabled or not row.visible
    else:
        raise Refused('Действие недоступно')
    guard(valid, win)
    if issued:
        issued()
    send()
    deadline = monotonic()+1.45
    while active():
        if not win.valid():
            raise Changed()
        after = access.snapshot(win)
        if observed(after):
            # Controls without a structured result must never authorize the next step.
            if op == 'invoke':
                return Result(after, 'Нажал · результат не подтверждён', verified=False)
            return Result(after, item.name if op in ('inspect', 'reveal') else '')
        if monotonic() >= deadline:
            raise Refused('Не удалось проверить результат')
        sleep(.025)
    raise InterruptedError
