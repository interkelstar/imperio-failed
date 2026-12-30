"""Transient timing probes for an isolated, synthetic, installed Host."""
from bisect import bisect_left
from collections import defaultdict
from functools import wraps
from math import ceil
import sys
from threading import local
from time import perf_counter, perf_counter_ns
from unittest.mock import patch


BOUNDS = (1, 5, 10, 20, 40, 80, 160, 320, 640, 850, 1280)


def histogram(values):
    ordered = sorted(values)
    if not ordered:
        return None
    counts = [0] * (len(BOUNDS) + 1)
    for value in ordered:
        counts[bisect_left(BOUNDS, value)] += 1
    return dict(n=len(ordered), p50=ordered[ceil(.50*len(ordered))-1],
                p95=ordered[ceil(.95*len(ordered))-1], maximum=ordered[-1], bins=counts)


def overlap(event, intervals):
    """Union of intersections. The two clocks here are both Host wall time."""
    cursor, total = event['start_ms'], 0
    for row in intervals:
        left = max(cursor, row['start_ms'])
        right = min(event['end_ms'], row['end_ms'])
        if right > left:
            total += right - left
            cursor = right
    return round(total, 4)


def summarize(events):
    series = defaultdict(list)
    for row in events:
        kind = row['op']
        if kind == 'exchange':
            kind += '.'+row['phase']
        for field in ('duration_ms', 'giga_ms', 'ipc_ms', 'lock_ms', 'age_ms', 'oldest_ms',
                      'before_feed_ms', 'after_feed_ms', 'ask_overlap_ms', 'receive_overlap_ms',
                      'interval_ms', 'late_ms'):
            if field in row:
                series[kind+'.'+field].append(row[field])
    return {name: histogram(values) for name, values in sorted(series.items())}


def describe_change(first, other):
    """Compare transient same-page receipts without saving identifiers or labels."""
    earlier, (old_title, old_label, before) = first
    latest, (new_title, new_label, after) = other
    rows = {row.uid: row for row in before}
    fixed = {row.uid for row in after}
    changes = defaultdict(int)
    for row in after:
        old = rows.get(row.uid)
        if old is not None and old != row:
            for name in ('role','box','name','enabled','visible','ops','selected','toggle',
                         'scroll','view','complete_name','framework'):
                if getattr(old,name) != getattr(row,name):
                    changes[(row.role, name)] += 1
    return dict(caption=earlier != latest, frame=old_title != new_title, label=old_label != new_label,
                missing=len(rows.keys()-fixed), added=len(fixed-rows.keys()),
                order=[r.uid for r in before] != [r.uid for r in after],
                fields=[(role, name, n) for (role,name),n in sorted(changes.items())])


class Timeline:
    """Keep probes in memory. No file writes or model argument copies in callbacks."""
    def __init__(self):
        self.events = []
        self.thread = local()
        self.produced = self.consumed = 0

    def mark(self, op, **data):
        item = dict(op=op, start=perf_counter_ns(), **data)
        self.events.append(item)
        return item

    def report(self, event, data):
        state = self.thread
        if event == 'decoder':
            row = getattr(state, 'exchange', None)
            if row is not None:
                row.update(giga_ms=data['giga_ms'], ipc_ms=data['ipc_ms'], lock_ms=data['lock_ms'])
        elif event == 'audio':
            self.consumed += 1
            state.dequeued = self.mark('dequeue', packet=self.consumed, age_ms=data['age_ms'],
                                       depth=data['depth'])
        elif event == 'audio_fault':
            self.mark(event, code=data)
        elif event == 'fault':
            self.mark(event, stage=data[0], exception=data[1])
        elif event == 'speech':
            self.mark(event, sealed=bool(data[1]))
        elif event in ('sent', 'observed'):
            self.mark(event)

    def watch(self, stack, cls, method, op):
        original = getattr(cls, method)

        @wraps(original)
        def timed(instance, *args, **kwargs):
            state = self.thread
            if op == 'capture':
                self.produced += 1
                row = self.mark(op, packet=self.produced)
                state.capturing = True
            elif op == 'exchange':
                size = args[0]
                phase = (('pad' if getattr(state, 'padding', False) else 'pcm') if size > 0 else
                         'reset' if size == -1 else 'finish' if size == 0 else 'rescore')
                row = self.mark(op, phase=phase, size=size)
                state.exchange = row
            elif op == 'feed':
                if not args[0] or getattr(state, 'padding', False):
                    return original(instance, *args, **kwargs)
                dequeue = state.dequeued
                row = self.mark(op, packet=dequeue['packet'])
                row['before_feed_ms'] = (row['start']-dequeue['start'])/1e6
            elif op == 'ask':
                row = self.mark(op, slot=kwargs.get('slot', 0),
                                attribution=bool(kwargs.get('attribution')),
                                withdrawal=bool(kwargs.get('withdrawal')))
            elif op == 'receive':
                row = self.mark(op, slot=args[0]['id_slot'], limit=args[0]['n_predict'])
            elif op in ('launch', 'restore'):
                row = self.mark(op, backend=instance.backend)
            elif op == 'visit':
                row = self.mark(op, receipt=bool(instance.arrival),
                                named=bool(instance.arrival and instance.arrival[1]),
                                anchor=bool(instance.anchor and instance.anchor[2]))
                state.visit = instance.arrival[1][1] if row['named'] else None
            else:
                row = self.mark(op)
                if op == 'finish_window':
                    state.padding = True
            try:
                result = original(instance, *args, **kwargs)
                if op == 'visit_question' and type(result) is bool:
                    row['expects_answer'] = result
                elif op == 'visit_goal' and type(result) is str:
                    row['expects_answer'] = result == 'answer'
                elif op == 'visit':
                    row['rebound'] = bool(result[1])
                elif op == 'publish' and instance.speech.sealed:
                    speech = instance.speech
                    row.update(quoted=speech.quoted, revised=speech.revised,
                               alternate=bool(speech.alternate), lost=speech.lost_guard)
                return result
            except BaseException as exc:
                row['exception'] = type(exc).__name__
                raise
            finally:
                row['end'] = perf_counter_ns()
                if op == 'exchange':
                    state.exchange = None
                elif op == 'capture':
                    state.capturing = False
                elif op == 'feed':
                    state.last = row
                elif op == 'finish_window':
                    state.padding = False
                elif op == 'visit':
                    state.visit = None

        stack.enter_context(patch.object(cls, method, timed))

    def attach(self, stack, record):
        # Enter only after the installed Host has loaded and verified all modules.
        import desk_session
        from desk_access import Refused
        from desk_session import Session
        from desk_engine import Engine
        from next_audio import Ingress, MAX_AGE
        from next_giga import Worker, Stream
        if MAX_AGE != .85:
            raise RuntimeError('Changed packet age policy')
        report, get, fail = record.report, Ingress.get, Ingress.fail
        initialize = Refused.__init__
        named = Session._named_source

        def compare(scene):
            receipt = named(scene)
            first = getattr(self.thread, 'visit', None)
            if first:
                self.mark('compare_source', **describe_change(first, receipt))
            return receipt

        def explain(error, *args, **kwargs):
            # Only record code locations from the observed installation.
            # Never include arguments, provider values, source text or paths.
            frame = sys._getframe(1)
            try:
                sites = []
                for _ in range(6):
                    if frame is None:
                        break
                    module = frame.f_globals.get('__name__')
                    if module in ('desk_access', 'desk_session', 'desk_ground',
                                  'desk_intent', 'desk_actions'):
                        sites.append((module, frame.f_lineno))
                    frame = frame.f_back
                self.mark('refusal', sites=sites)
            finally:
                del frame
            return initialize(error, *args, **kwargs)

        def noted(event, data):
            self.report(event, data)
            return report(event, data)

        def read(queue, *args, **kwargs):
            last = getattr(self.thread, 'last', None)
            if last is not None:
                last['after_feed_ms'] = (perf_counter_ns()-last['end'])/1e6
                self.thread.last = None
            self.thread.reading = True
            try:
                return get(queue, *args, **kwargs)
            finally:
                self.thread.reading = False

        def failed(queue, code):
            side = ('put' if getattr(self.thread, 'capturing', False) else
                    'get' if getattr(self.thread, 'reading', False) else 'other')
            row = self.mark('ingress_failure', code=code, side=side)
            if side == 'put':
                # The producer has already dropped the queue lock. Never block
                # cancellation to sample it. The consumer may have advanced.
                row.update(packet=self.produced, depth=len(queue._queue))
                try:
                    oldest = queue._queue[0][1]
                except IndexError:
                    pass
                else:
                    row['oldest_ms'] = (perf_counter()-oldest)*1000
            return fail(queue, code)

        stack.enter_context(patch.object(record, 'report', noted))
        stack.enter_context(patch.object(Refused, '__init__', explain))
        stack.enter_context(patch.object(Session, '_named_source', staticmethod(compare)))
        stack.enter_context(patch.object(Ingress, 'get', read))
        stack.enter_context(patch.object(Ingress, 'fail', failed))
        for cls, method, label in (
            (Session, 'feed', 'capture'), (Session, '_publish', 'publish'),
            (Stream, 'feed', 'feed'), (Stream, 'finish_window', 'finish_window'),
            (Worker, 'exchange', 'exchange'), (Engine, 'ask', 'ask'),
            (Engine, 'prepare', 'prepare'), (Engine, '_receive', 'receive'),
            (Session, '_visit_strip', 'visit'), (desk_session, 'visit_goal', 'visit_goal'),
            (desk_session, 'visit_question', 'visit_question'),
        ):
            self.watch(stack, cls, method, label)

    def export(self, t0):
        items = []
        last = {}
        for raw in sorted(self.events, key=lambda e: e['start']):
            row = raw.copy()
            name, start = row['op'], row.pop('start')
            row['start_ms'] = (start-t0)/1e6
            if 'end' in row:
                end = row.pop('end')
                row.update(end_ms=(end-t0)/1e6, duration_ms=(end-start)/1e6)
            if name in ('feed', 'capture', 'dequeue'):
                if name in last:
                    row['interval_ms'] = (start-last[name])/1e6
                last[name] = start
            if name == 'capture':
                row['late_ms'] = row['start_ms'] - row['packet']*40
            items.append({k: round(v, 4) if type(v) is float else v for k, v in row.items()})
        for name in ('ask', 'receive'):
            spans = [r for r in items if r['op'] == name and 'end_ms' in r]
            for row in items:
                if row['op'] == 'feed' and 'end_ms' in row:
                    row[name+'_overlap_ms'] = overlap(row, spans)
        return dict(events=items, histograms=summarize(items), bounds_ms=BOUNDS)
