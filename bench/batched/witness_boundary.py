"""Paced speech and read-only tab preflight. There is no native Select callback."""
from concurrent.futures import ThreadPoolExecutor
from queue import Queue, Empty, Full
from threading import Thread
from time import perf_counter, sleep
from types import SimpleNamespace
from unittest.mock import patch


def ms():
    return perf_counter()*1000


class Boundary(Exception):
    pass


def disconnected(*args, **kwargs):
    raise AssertionError('No actuator in this study')


class ReadOnly:
    """The executor can resolve a real pattern, but cannot obtain its Select method."""
    def __init__(self, client, item, trace, clock):
        self.client, self.item, self.trace, self.clock = client, item, trace, clock
        self.api = client.api

    @property
    def refs(self):
        return self.client.refs

    def snapshot(self, window, *, navigation=False):
        assert navigation and len(self.trace['reads']) < 2
        t = self.clock()
        try:
            return self.client.snapshot(window, navigation=True)
        finally:
            self.trace['reads'].append([t, self.clock()])

    def pattern(self, item, name):
        assert item == self.item and name == 'SelectionItem'
        self.trace['lookup'] = self.clock()
        self.pattern_lease = self.client.pattern(item, name)
        self.trace['resolved'] = self.clock()
        return SimpleNamespace(Select=disconnected)

    def revalidate(self, item, original):
        t = self.clock()
        self.client.revalidate(item, original)
        self.trace['provider'].append([t, self.clock()])


def cut(actions, client, scene, item, valid, trace, clock):
    """Only a live unselected tab enters the real, double-read preflight."""
    assert scene.window.browser and item in scene.tabs and not item.selected
    trace.update(start=clock(), reads=[], provider=[])
    proxy = ReadOnly(client, item, trace, clock)

    def stop():
        assert len(trace['reads']) == len(trace['provider']) == 2 and 'issued' in trace
        if not valid():
            raise InterruptedError
        trace['boundary'] = clock()
        raise Boundary

    try:
        actions.execute(proxy, scene, actions.Action('tab', item), valid, valid,
                        issued=lambda: trace.update(issued=clock()), attempting=stop)
    except Boundary:
        return
    raise AssertionError('A tab operation escaped the dry-run boundary')


class Expiry:
    """Policy compares the present clock with this live predicate, never future ASR."""
    def __init__(self, valid):
        self.valid = valid

    def __gt__(self, reading):
        return bool(self.valid())


class Monitor:
    """Publish joint A and current tab at the actual callbacks, before plan collection."""
    def __init__(self, current, on_pair, clock, travel):
        self.current, self.on_pair, self.clock, self.travel = current, on_pair, clock, travel
        self.label = None
        self.revoked = self.offered = False
        self.progress = []

    def live(self):
        return not self.revoked and self.current()

    def check(self):
        if (not self.offered and self.label == 'A' and self.progress
                and self.progress[0][1] == ['tab'] and self.live()):
            self.offered = True
            self.on_pair(self.live)

    def tools(self, ops):
        self.progress.append([self.clock(), ops])
        if (not ops or ops[0] != 'tab' or any(op in ('stop', 'wait') for op in ops)
                or any(a in self.travel and (b in self.travel or b == 'repeat')
                       for a, b in zip(ops, ops[1:]))):
            self.revoked = True
        self.check()

    def observe(self, policy, api, index, onset, words):
        plan, decode = api.plan, policy.backend.run

        def annotate(*args, **kw):
            def progress(orders):
                kw['progress'](orders)
                self.tools([o.op for o in orders])
            return plan(*args, **dict(kw, progress=progress))

        def run(requests, draft, current, piece, done, cost):
            def receive(slot, value):
                done(slot, value)
                if slot == 2:
                    self.label = value
                    self.check()
            return decode(requests, draft, current, piece, receive, cost)

        decoder = policy.backend
        with patch.object(api, 'plan', annotate), patch.object(decoder, 'run', run):
            event = policy.attempt(words, self.clock, onset, Expiry(self.current))
        event.update(index=index, progress=self.progress, still_current=self.current(),
                     stream_veto=self.revoked)
        event.pop('deadline')
        return event


def stable(scene):
    return scene is not None and not scene.private and not scene.incomplete and scene.selected


def trial(modules, worker, retrieval, policy, mode, owner, initial, pcm, untouched):
    """Only the live frames, observed scene and scheduler enter planning."""
    actions, session, match, api, rules = modules
    from desk_speaker import indirect
    policy.prime()
    win, tabs = initial.window, initial.tabs
    start = ms()
    clock = lambda: ms()-start
    records, checks, faults, ages, lags, edges, release = [], [], [], [], [], [], []
    pending = Queue()
    last = None

    def report(kind, payload):
        nonlocal last
        if kind == 'speech':
            s = host.speech
            if last is None or not last.same_input(s):
                now = clock()
                if records:
                    records[-1]['revised'] = now
                last = s
                row = dict(index=len(records), onset=now, words=s.words, revision=s.revision,
                           epoch=s.epoch, turn=s.turn, formed=s.formed, sealed=s.sealed)
                records.append(row)
                pending.put((row, s))
        elif kind == 'audio':
            ages.append(payload['age_ms'])
        elif kind in ('fault', 'audio_fault'):
            faults.append(kind)

    host = session.Session(win, worker, disconnected, report=report)
    history = rules.History(mode)

    def intact():
        scene = host.scene
        return bool(not host.done.is_set() and not host.released.is_set() and owner.focused()
                    and untouched() and stable(scene) and scene.surface == initial.surface and scene.tabs == tabs)

    def pace():
        try:
            for offset in range(0, len(pcm), 1280):
                due = (offset+1280)/32
                sleep(max(0., due-clock())/1000)
                if not owner.focused() or not untouched() or host.done.is_set():
                    raise InterruptedError
                lags.append(clock()-due)
                old = host.epoch
                host.feed(pcm[offset:offset+1280])
                if old != host.epoch:
                    edges.append([clock(), host.epoch])
        except Exception as exc:
            faults.append(type(exc).__name__)
            host.cancel()
        finally:
            release.append(clock())
            host.release()

    def submit(row, candidate, bound):
        result = dict(index=row['index'], previous=row['prior'], target=row['target'], queued=clock())
        checks.append(result)

        def work(access):
            try:
                cut(actions, access, initial, candidate, bound, result, clock)
                return actions.Result(initial, changed=False, verified=False)
            except Exception as exc:
                result['denied'] = type(exc).__name__
                raise
            finally:
                result['returned'] = clock()

        try:
            host.jobs.put_nowait((work, Queue()))
        except Full:
            result['denied'] = 'occupied'

    def planning(row, s, ranked):
        index, words = row['index'], s.words
        def current():
            return bool(host.speech.same_input(s) and s.epoch == host.epoch and intact())
        scope = (s.turn, s.epoch, win, tabs)
        target = row['target'] = ranked
        previous = row['prior'] = history.publication(index, words, target, scope)
        if not current() or row['cpu'] in ('expired', 'indirect', 'ineligible'):
            return
        policy.witness = None if previous is None else (records[previous]['words'], row['onset'])
        def schedule(bound):
            if (previous is not None and target is not None and
                    rules.windows.extends(records[previous]['words'], s.words) and bound()):
                submit(row, tabs[target], bound)

        hooks = Monitor(current, schedule, clock, api.TRAVEL)
        event = row['event'] = hooks.observe(policy, api, index, row['onset'], s.words)
        # A complete plan may replace a witness only before the next revision.
        # A superseded call can still invalidate it by reporting a conflict.
        history.result(words, target, scope,
                       dict(event, deadline=Expiry(current)))

    def rank_loop(output):
        model = match.TabIndex.create(initial, retrieval, lambda: not host.done.is_set())
        assert model is not None
        chain, previous = match.Agreement(), None
        while not host.done.is_set():
            try:
                row, s = pending.get(timeout=.02)
            except Empty:
                if host.flushed.is_set():
                    return
                continue
            def current():
                return host.speech.same_input(s) and host.epoch == s.epoch and intact()
            row['cpu_start'] = clock()
            target = None
            if (not current() or s.sealed or s.lost_guard or s.revised or s.quoted or s.alternate
                    or s.formed == 0 or len(s.words) < 5):
                state = 'ineligible'
            elif indirect(retrieval, s.words):
                state = 'indirect'
            elif not rules.eligible(s.words):
                state = 'blocked'
            else:
                if (previous is None or previous.epoch != s.epoch or previous.turn != s.turn
                        or not s.words.startswith(previous.words)):
                    chain = match.Agreement()
                item = model.rank([s.words], current, chain).get(s.words)
                if item and not session.competing_title(s.words, tabs, item):
                    target = tabs.index(item)
                state = 'matched' if target is not None else 'unmatched'
            if not current():
                state, target = 'expired', None
            previous = s if target is not None else None
            row.update(cpu=state, cpu_end=clock())
            output.put((row, s, target))

    start = ms()
    feeder = Thread(target=pace, name='Synthetic PCM')
    try:
        for job in (host._listen, host._observe, host._watch):
            thread = Thread(target=host._safe, args=(job,))
            host.threads.append(thread)
            thread.start()
        feeder.start()
        output = Queue()
        with ThreadPoolExecutor(max_workers=1) as cpu:
            ranking = cpu.submit(rank_loop, output)
            try:
                while not ranking.done() or not output.empty():
                    try:
                        task = output.get(timeout=.02)
                    except Empty:
                        continue
                    planning(*task)
                ranking.result()
            finally:
                if not host.flushed.is_set():
                    host.cancel()
        feeder.join()
        assert host.flushed.is_set() and not host.done.is_set() and not host.audio_fault
        assert len(ages) == len(lags) == len(pcm)//1280 and max(ages) < 850
        assert not faults and owner.focused() and untouched()
        assert not host.sent and not host.count and not host.prompt
    finally:
        if feeder.ident is not None:
            feeder.join()
        host.cancel()
        host.join()
        host.discard()
    assert not faults
    return dict(records=records, checks=checks, onsets=edges, release=release[0], peak_age=max(ages),
                peak_lag=max(lags), packets=len(ages))
