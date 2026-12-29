"""Verify the probes on inert objects without importing the application."""
from contextlib import ExitStack
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from types import SimpleNamespace as Stub
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from diagnose import Checkpoints, check
finally:
    sys.path.pop(0)


@dataclass(frozen=True)
class Item:
    uid: tuple
    role: str
    name: str
    box: tuple = (1, 2, 3, 4)
    enabled = visible = complete_name = True
    selected = False
    ops = framework = view = scroll = toggle = None
    center = (2, 3)

    def contains(self, point):
        return point == self.center


class Refused(Exception):
    pass


def scene(title, changed=False):
    tab = Item((1,), 'TabItem', title)
    doc = Item((2,), 'Document', title)
    pane = Item((3,), 'Pane', title+' suffix')
    text = Item((4,), 'Text', 'private')
    if changed:
        text = replace(text, box=(1, 2, 4, 5))
    return Stub(window=Stub(hwnd=100, pid=200), title=pane.name, items=(pane, tab, doc, text),
                documents=(doc,), selected=tab, tabs=(tab,), private=False, incomplete=False,
                body=(text,), duplicates=(), unique=lambda uid: uid == pane.uid)


def noop(*args):
    pass


class Session:
    arrival = None
    anchor = None
    _publish = _apply = _dispatch = _scope = _pin_visit = _document = noop
    _check_source = _same_neighbours = _confirm_visit = feed = noop

    @staticmethod
    def _named_source(view):
        if view.incomplete:
            raise Refused('private')
        pane, tab, doc, text = view.items
        rows = (pane, replace(tab, name=''), replace(doc, name=''), text)
        return doc.name, (('', ' suffix'), ('', ''), rows)

    @staticmethod
    def _mirrored_frame(first, latest, view):
        return first[0] != latest[0] and first[1][2][1:] == latest[1][2][1:]

    def _remember(self, before, order, result, action):
        self.anchor = (True, True, True)
        self.arrival = (True, (True, self._named_source(result.scene)))

    def _visit_strip(self, first, frame, commands, completed, bound, interrupted, current, memory):
        if not self._mirrored_frame(self.arrival[1][1], self._named_source(frame), frame):
            raise Refused('private')
        return (), True


def facts(view):
    if view.incomplete:
        raise Refused('private')
    return view.body[0].name,


class Access:
    def snapshot(self, view):
        return view


class Empty:
    ask = prepare = _receive = feed = finish_window = exchange = get = fail = noop


def verify():
    modules = dict(desk_session=Stub(Session=Session, Refused=Refused, evidence_set=facts,
                                    visit_goal=noop, visit_question=noop, annotation_changed=noop),
                   desk_access=Stub(Refused=Refused, Access=Access),
                   desk_actions=Stub(recheck_strip=noop, recheck_scroll=noop),
                   desk_engine=Stub(Engine=Empty), next_audio=Stub(Ingress=Empty, MAX_AGE=.85),
                   next_giga=Stub(Worker=Empty, Stream=Empty))
    first, new, moved = scene('private A'), scene('private B'), scene('private C', True)
    missing, other = scene('private D'), scene('private E')
    missing.incomplete = True
    other.window.pid = 1
    trace = Checkpoints()
    session = Session()
    action = Stub(op='tab')
    result = Stub(verified=True, changed=True, scene=first)
    record = Stub(report=noop, target=first.window)
    with patch.dict(sys.modules, modules):
        t0 = perf_counter_ns()
        with ExitStack() as stack:
            trace.attach(stack, record)
            record.report('speech', ('private', True))
            record.report('plan', ('switch', 'private'))
            check(Access().snapshot(first) is first)
            session._remember(first, action, result, action)
            for frame in (new, moved):
                check(Access().snapshot(frame) is frame)
                try:
                    check(session._visit_strip((first,), frame, (action,), (), Stub(sealed=True),
                                               False, noop, True) == ((), True))
                    check(frame is new)
                except Refused as exc:
                    check(frame is moved and str(exc) == 'private')
            check(Access().snapshot(missing) is missing and Access().snapshot(other) is other)
        data = trace.export(t0)
    check('private' not in json.dumps(data) and not trace.scenes)
    check(not any(e.get('probe_error') for e in data['events']))
    check([e['accepted'] for e in data['events'] if e['op'] == 'mirrored_frame'] == [True, False])
    check(any(e['op'] == 'refusal' for e in data['events']))
    old, valid, rejected, pending = data['profiles']
    check(data['arrival'] == old['scene'] and valid['mirror']['would_pass'])
    check(not rejected['mirror']['would_pass'] and rejected['mirror']['only_pane_name'])
    check(rejected['mirror']['normalized_deltas'][-1]['fields'] == ['box'])
    check(pending['evidence'] is None and not pending['named'])
    print('Synthetic probes, withheld scenes, refusal propagation and redaction verified')


if __name__ == '__main__':
    verify()
