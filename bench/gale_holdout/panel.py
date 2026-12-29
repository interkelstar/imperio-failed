"""Narrow, scripted confirmations for controls of a disposable Qt child."""
import time


def permits(board, state, step):
    if step == 'legend+' and not state['legend']:
        label = board['open']
        return {f'Нажать «{label}»': ('invoke', label)}
    if step in board['choices'] and state['legend'] and state['route'] != step:
        label = board['choices'][step]
        return {f'Выбрать «{label}»': ('choose', label),
                f'Щёлкнуть для выбора «{label}». Элемент может открыться': ('pick', label)}
    key = step[:-1]
    if key in board['checks'] and step[-1:] in ('+', '-') and (
            (key in state['checked']) == step.endswith('-')):
        verb = 'Включить' if step.endswith('+') else 'Выключить'
        label = board['checks'][key]
        return {f'{verb} «{label}»': ('toggle', label)}
    return {}


def approvals(c, record, index):
    win, expected = record.target, record.case.transitions
    if (win.kind != 'q' or not win.focused() or index >= len(expected)
            or any(not item[2] for item in record.reviews)):
        return {}
    rows = c.read_journal(win.log)
    if not rows:
        return {}
    row = rows[-1]
    if (row['pid'] != win.pid or row['hwnd'] != win.hwnd or not row['active']
            or not row['visible'] or not row['label']
            or not 0 <= time.perf_counter_ns()-row['t'] <= 450_000_000
            or tuple(r['transition'] for r in rows if r['event'] == 'change') != expected[:index]):
        return {}
    return permits(win.board, row, expected[index])


def bind(h, base):
    preview, record = base(h)

    class Restricted(record):
        def _monitor(self, session):
            last = None
            while not self.stop.is_set():
                win = self.target
                if not win.focused():
                    self.lost = True
                    session.cancel()
                    return
                prompt = session.prompt
                if prompt and prompt is not last:
                    last = prompt
                    app, message, reply = prompt
                    permitted = approvals(h.c, self, len(self.reviews))
                    allow = bool(message in permitted and app == session.window.app
                                 and (win.pid, win.hwnd) == (session.window.pid, session.window.hwnd)
                                 and session.prompt is prompt and win.focused())
                    self.reviews.append((self.now(), message if allow else 'refused', allow))
                    if not allow:
                        self.blocked.append('Unrequested or unverifiable board approval')
                    reply(allow)
                self.stop.wait(.014)

    return preview, Restricted


def navigation(h):
    class Scoped(h.Navigation):
        def guarded(self, access, before, action, valid, active, **kwargs):
            from desk_access import Refused
            record = self.record
            win = record.target
            if win.kind != 'q':
                return super().guarded(access, before, action, valid, active, **kwargs)

            def refuse():
                record.blocked.append('Unapproved board effect')
                raise Refused('Out of test scope')

            index = len(record.executions)
            item = action.item
            if (not win.focused() or not valid() or not active() or before.window.browser
                    or (before.window.pid, before.window.hwnd) != (win.pid, win.hwnd)
                    or action.window is not None or not item or not item.complete_name
                    or not item.enabled or not item.visible or not item.uid
                    or len(record.reviews) != index+1 or not record.reviews[index][2]
                    or approvals(h.c, record, index).get(record.reviews[index][1])
                    != (action.op, item.name) or not kwargs.get('approved')):
                refuse()
            step = record.case.transitions[index]
            if action.op == 'toggle' and action.value != ('1' if step.endswith('+') else '0'):
                refuse()
            if action.op in ('pick', 'choose'):
                rows = [r for r in before.items if r.role == 'ListItem' and r.name == item.name]
                if (item.framework != 'Qt' or rows != [item] or item.selected
                        or 'SelectionItem' not in item.ops or 'Toggle' in item.ops
                        or item.uid not in access.refs or not win.focused()):
                    refuse()
            if action.op != 'pick':
                return super().guarded(access, before, action, valid, active, **kwargs)
            # Only the exact separately approved Qt list action can take
            # this route. The real runtime still checks focus, center hit,
            # UIA identity, user input, bounds, freshness and postcondition.
            if kwargs.get('approved') is not action:
                refuse()
            record.executions.append((record.now(), 'pick'))
            return self.original(access, before, action, lambda: valid() and win.focused(),
                                 lambda: active() and win.focused(), **kwargs)

    return Scoped
