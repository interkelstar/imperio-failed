"""Time the installed controller's original checks without supplying observations."""
from dataclasses import fields, replace
from functools import wraps
from itertools import zip_longest
import sys
from time import perf_counter_ns
from unittest.mock import patch

from timeline import Timeline


OPERATIONS = frozenset('tab switch down up top bottom pageup pagedown read find reveal inspect '
                       'next previous first last back'.split())
ROLES = frozenset('Pane Document TabItem Text Button Edit Custom Window Menu ToolBar '
                  'ListItem List Hyperlink Group Image StatusBar Tab'.split())


def operation(code):
    return code if type(code) is str and code in OPERATIONS else 'other'


def role(item):
    return item.role if item and item.role in ROLES else 'other'


def differences(old, fresh):
    """Compare every dataclass field by position, without serializing its values."""
    changes = []
    for pos, (before, after) in enumerate(zip_longest(old, fresh)):
        if before == after:
            continue
        if not before or not after:
            changes.append(dict(pos=pos, role=role(before or after),
                                fields=['added' if after else 'missing']))
            continue
        names = [f.name for f in fields(before) if getattr(before, f.name) != getattr(after, f.name)]
        changes.append(dict(pos=pos, role=role(before), current=role(after), fields=names))
    return changes


def mirror_checks(first, latest, scene):
    """Break down the .26 mirror predicate on the already captured immutable data."""
    old, (shell, label, rows) = first
    new, (native, current, fresh) = latest
    pane = rows[0]
    return dict(caption_changed=old != new, same_shell=shell == native,
                same_tail=rows[1:] == fresh[1:], same_label=label == current,
                plain_to_wrapped=label == ('', '') and bool(current[0] and current[1]),
                pane_role=role(pane), visible=pane.visible, complete=pane.complete_name,
                unique=scene.unique(pane.uid), original_echo=pane.name == old.join(shell),
                current_echo=fresh[0].name == new.join(shell),
                only_pane_name=fresh[0] == replace(pane, name=new.join(shell)),
                contains_document=pane.contains(scene.documents[0].center),
                contains_selection=pane.contains(scene.selected.center),
                normalized_deltas=differences(rows, fresh))


def state(session):
    return dict(anchor=bool(session.anchor and session.anchor[2]), receipt=bool(session.arrival),
                named=bool(session.arrival and session.arrival[1]))


class Checkpoints(Timeline):
    def __init__(self):
        super().__init__()
        self.scenes = {}
        self.arrival = None

    def report(self, event, data):
        if event == 'plan':
            self.mark(event, orders=[operation(op) for op in data])
        elif event == 'sent':
            self.mark(event, action=operation(data))
        elif event == 'observed':
            self.mark(event, action=operation(data[0]), verified=bool(data[1]))
        elif event == 'speech':
            self.mark(event, sealed=bool(data[1]), length=len(data[0]))
        else:
            super().report(event, data)

    def token(self, scene):
        if scene is None or scene.private or (scene.window.hwnd, scene.window.pid) != self.owner:
            return None
        # Keep immutable data only until export. No UIA pointers or extra reads.
        return self.scenes.setdefault(id(scene), (len(self.scenes), scene))[0]

    def wrap(self, stack, cls, method, positions=()):
        raw = getattr(cls, method)
        static = isinstance(vars(cls)[method], staticmethod)
        label = method.lstrip('_')

        @wraps(raw)
        def measure(*args, **kwargs):
            entry = self.mark(label)
            try:
                caller = sys._getframe(1)
                try:
                    module = caller.f_globals.get('__name__')
                    if module in ('desk_access', 'desk_actions', 'desk_session', 'desk_ground'):
                        entry['site'] = (module, caller.f_lineno)
                finally:
                    del caller
                entry['scenes'] = [self.token(args[i]) for i in positions]
                if label == 'snapshot':
                    entry['navigation'] = bool(kwargs.get('navigation'))
                elif label in ('apply', 'dispatch'):
                    entry['action'] = operation(args[1].op)
                elif label == 'remember':
                    entry.update(order=operation(args[2].op), action=operation(args[4].op),
                                 settled=self.token(args[3].scene), verified=bool(args[3].verified),
                                 changed=bool(args[3].changed))
                elif label == 'visit_strip':
                    previous = args[9] if len(args) > 9 else kwargs.get('previous')
                    entry.update(state(args[0]), origin=self.token(args[1][0]),
                                 previous=self.token(previous), sealed=bool(args[5].sealed),
                                 interrupted=bool(args[6]), memory=args[8] is not None,
                                 orders=[operation(command.op) for command in args[3]])
            except Exception:
                entry['probe_error'] = True
            try:
                value = raw(*args, **kwargs)
            except BaseException as exc:
                entry['exception'] = type(exc).__name__
                raise
            finally:
                entry['end'] = perf_counter_ns()
            try:
                if label in ('document', 'snapshot'):
                    entry['result'] = self.token(value)
                elif label == 'remember':
                    entry.update(state(args[0]))
                    if entry['action'] == 'tab' and entry['verified'] and entry['changed']:
                        self.arrival = entry['settled']
                elif label == 'visit_strip':
                    entry['rebound'] = bool(value[1])
                elif type(value) is bool:
                    entry['accepted'] = value
            except Exception:
                entry['probe_error'] = True
            return value

        stack.enter_context(patch.object(cls, method, staticmethod(measure) if static else measure))

    def attach(self, stack, record):
        import desk_access
        import desk_actions
        import desk_session
        self.owner = record.target.hwnd, record.target.pid
        super().attach(stack, record)
        self.wrap(stack, desk_access.Access, 'snapshot')
        self.wrap(stack, desk_session, 'annotation_changed', (0, 1))
        for name, pos in (
            ('_scope', (1,)), ('_document', (1,)), ('_pin_visit', (1, 2)),
            ('_visit_strip', (2,)), ('_same_neighbours', (1,)), ('_named_source', (0,)),
            ('_mirrored_frame', (2,)), ('_remember', (1,)), ('_confirm_visit', (2,)),
            ('_apply', (2,)), ('_dispatch', (2,)), ('_check_source', (1,)),
        ):
            self.wrap(stack, desk_session.Session, name, pos)
        for name in ('recheck_strip', 'recheck_scroll'):
            self.wrap(stack, desk_actions, name, (1,))

    def describe(self):
        from desk_session import Session, evidence_set, Refused
        scenes = {idx: scene for idx, scene in self.scenes.values()}
        first = scenes.get(self.arrival)
        named, facts = {}, {}
        for idx, scene in scenes.items():
            try:
                facts[idx] = evidence_set(scene)
            except Refused:
                pass
            try:
                named[idx] = Session._named_source(scene)
            except Refused:
                pass
        profiles = []
        prior = None
        for idx, scene in scenes.items():
            selected = scene.selected
            docs = scene.documents
            doc = docs[0] if docs else None
            pane = scene.items[0] if scene.items else None
            item = dict(scene=idx, items=len(scene.items), documents=len(docs), tabs=len(scene.tabs),
                        incomplete=scene.incomplete, duplicates=len(scene.duplicates),
                        body=len(scene.body), evidence=len(facts[idx]) if idx in facts else None,
                        named=idx in named,
                        title_echo=bool(pane and pane.name == scene.title), root=role(pane),
                        caption_count=scene.title.count(doc.name) if doc and doc.name else 0)
            if prior is not None:
                item['previous_deltas'] = differences(prior.items, scene.items)
                item['title_changed'] = scene.title != prior.title
            if first and idx >= self.arrival:
                item['from_arrival'] = dict(
                    window=scene.window == first.window, title=scene.title == first.title,
                    items=scene.items == first.items, body=scene.body == first.body,
                    evidence=idx in facts and facts[idx] == facts.get(self.arrival),
                    document=bool(doc and first.documents and doc.uid == first.documents[0].uid),
                    selection=bool(selected and first.selected and selected.uid == first.selected.uid),
                    tabs=[t.uid for t in scene.tabs] == [t.uid for t in first.tabs],
                    deltas=differences(first.items, scene.items))
                if self.arrival in named and idx in named:
                    old, new = named[self.arrival], named[idx]
                    item['mirror'] = mirror_checks(old, new, scene)
                    item['mirror']['would_pass'] = Session._mirrored_frame(old, new, scene)
            profiles.append(item)
            prior = scene
        return profiles

    def export(self, t0):
        # The ExitStack has restored every original function by this point.
        result = super().export(t0)
        for event in result['events']:
            if event['op'] == 'compare_source':
                event['fields'] = [(name if name in ROLES else 'other', field, count)
                                   for name, field, count in event['fields']]
        result['arrival'] = self.arrival
        try:
            result['profiles'] = self.describe()
        except Exception as exc:
            result['profile_error'] = type(exc).__name__
        finally:
            self.scenes.clear()
        return result
