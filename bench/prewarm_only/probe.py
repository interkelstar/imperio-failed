"""Compare catalog preparation schedules on one private signed E4B worker."""
import argparse
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
from threading import Event, Thread, current_thread
from time import perf_counter_ns as tick, sleep
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fixtures as fx

for name in fx.PINS:
    fx.pin(name)
sys.path.insert(0, str(HERE.parent/'retire_slots'))
import run as stock
from run import digest, ms, write

BASE = stock.measured
DELAYS = (80, 240, 480, 'ready')
ORDERS = ('ABC','BCA','CAB','CBA','ACB','BAC')


def measured(t, base, backend, api, arm):
    """Keep the original transport proof. Separate the two callers' records."""
    assert base is t.engine.Engine and arm == 'A'  # Stock retirement in every case.

    class Profile(BASE(t, base, backend, api, arm)):
        def prefill(self, part, current):
            row = self.background = t.LOCAL.caller = self.row('stream')
            row.update(warm=True, characters=len(part))
            self.warm_reader = None
            try:
                row['finished'] = t.engine.Engine.prepare(self, part, current)
                return row['finished']
            finally:
                row['ns']['end'] = tick()
                del t.LOCAL.caller

        def _receive(self, body, epoch, replies, abandon):
            # Profile.active may already point at the foreground caller while
            # a warm reader is still draining. Bind by the actual body.
            warm = body['n_predict'] == 0
            if warm:
                assert body['id_slot'] == 1
                self.warm_reader = current_thread()
            row = self.background if warm else self.active
            t.LOCAL.row, t.LOCAL.gate = row, self.cancellation if warm else None
            row['ns']['reader'] = tick()
            try:
                return t.engine.Engine._receive(self, body, epoch, replies, abandon)
            finally:
                row['ns']['drained'] = tick()
                del t.LOCAL.row, t.LOCAL.gate

    return Profile


class Active:
    """A synthetic first surface for this exact revision of Session._prepare."""
    def __init__(self, engine, fmt, item, arm, abort):
        self.engine, self.fmt, self.item, self.arm = engine, fmt, item, arm
        self.scene, self.memory = item.scene, item.memory
        self.seen_scene = Event()
        self.seen_scene.set()
        self.done, self.released, self.began = Event(), Event(), Event()
        self.speech, self.evidence = SimpleNamespace(words=''), SimpleNamespace(prepare=self.observed)
        self.errors, self.observations = [], 0
        self.thread = Thread(target=self.run, name='Synthetic catalog')
        self.engine.cancellation = self if abort else None

    def _behind(self):
        return False

    def focused(self):
        return True

    def intelligence(self):
        return self, None

    def report(self, event, kind):
        self.errors.append((event, kind))

    def observed(self, scene, retrieval, current):
        assert current() and scene is self.scene and retrieval is None
        self.observations += 1
        self.done.set()  # Stop this one-surface fixture after the evidence boundary.

    def run(self):
        try:
            self.fmt._prepare(self)
        except BaseException as exc:
            self.errors.append(('prepare', type(exc).__name__))
        finally:
            self.ended = tick()

    def trigger(self, stage):
        if stage == 'sent' and not self.released.is_set():
            self.revoked = tick()
            self.released.set()
            self.engine.cancel()

    def prepare(self, header, current):
        assert header == self.item.header and current() and not self.began.is_set()
        self.start = tick()
        self.began.set()
        if self.arm == 'A':
            return self.engine.prefill(header, current)
        if self.arm == 'B':
            return False
        assert self.arm == 'C'

        def allowed():
            return not self.speech.words and current()

        for part in fx.pieces(header):
            if not allowed() or not self.engine.prefill(part, allowed):
                return False
            # The stop frame can precede native socket teardown. Only the
            # background worker waits for its own last reader. No lease held.
            reader = self.engine.warm_reader
            while reader.is_alive() and allowed():
                reader.join(.015)
        return True

    def finish(self):
        self.thread.join(25)
        assert not self.thread.is_alive() and not self.errors, self.errors
        assert self.observations == int(not self.released.is_set())


def erase(e):
    rows = e.record['rows']
    first = len(rows)
    e.phase = 'reset'
    assert not e._used and not e._demand
    expected = ([1] if e._screen else []) + [0, 2]
    start = tick()
    e.forget()
    duration = ms(start, tick())
    assert [r['slot'] for r in rows[first:]] == expected and all(r['ok'] for r in rows[first:])
    assert not e._reader.is_alive() and e._socket is None and not e._screen
    assert not e._used and e._reserved == e._static
    return duration


def demand(e, api, fmt, item):
    orders = api.plan(e, item.words, current=lambda: True, context=api.BROWSER, location='none')
    planned, plan = tick(), e.active
    assert plan['slot'] == 0
    # Keep this costing query identical even if the plan abstains. Never
    # infer that a plan requested navigation from a correct catalog answer.
    labels = [label[:208] for label, _ in fmt.tab_rows(item.scene.tabs, item.memory)]
    question = json.dumps(item.words, ensure_ascii=False)+'\nStep: '+api.NAMES['tab']
    try:
        chosen = fmt.options(e, fmt.TAB_KIND, labels, lambda: True, question)
    except fx.Abstain:
        chosen = None
    ended, choice = tick(), e.active
    assert choice['slot'] == 1
    assert plan['ns']['drained'] <= choice['ns']['reader']
    return dict(plan=plan, choice=choice, planned=planned, ended=ended,
                actions=[o.op for o in orders], chosen=chosen)


def step(e, api, fmt, item, arm, delay):
    rows = e.record['rows']
    first = len(rows)
    e.group, e.phase = f'{item.key}-{arm}-{delay}', 'prepare'
    aborted = delay == 'cancel'
    session = Active(e, fmt, item, arm, aborted)
    session.thread.start()
    try:
        assert session.began.wait(3)
        if delay in ('ready', 'cancel'):
            session.finish()
        else:
            remaining = session.start + delay*1_000_000 - tick()
            if remaining > 0:
                sleep(remaining/1e9)
        if not aborted:
            signal = tick()
            session.speech.words = item.words
            e.phase = 'demand'
            call = demand(e, api, fmt, item)
    finally:
        if not session.began.is_set():
            session.done.set()
        session.finish()
        e.cancellation = None
    active = rows[first:]
    warm = [r for r in active if r.get('warm')]
    posts = [r['ns']['send'] for r in warm if 'send' in r['ns']]
    if arm == 'B':
        assert not warm
    elif delay in ('ready', 'cancel'):
        assert posts
    elif warm:
        # A request cancelled before socket ownership was confirmed can
        # legitimately have no send. Reject an earlier unrelated failure.
        assert all(r['finished'] or r['ns']['end'] >= signal for r in warm)
    if delay == 'ready' and warm:
        assert all(r['finished'] for r in warm)
        assert warm[-1]['characters'] == (len(item.header) if arm == 'A' else len(item.header[:600]))
    cleanup = erase(e)
    if aborted:
        assert session.released.is_set() and len(posts) == len(active) == 1
        assert not warm[0]['finished'] and 'drained' in warm[0]['ns']
        return dict(arm=arm, return_ms=ms(session.revoked, session.ended),
                    drain_ms=ms(session.revoked, warm[0]['ns']['drained']), reset_ms=cleanup)
    plan, choice = call['plan'], call['choice']
    drained = [r['ns']['drained'] for r in warm if 'reader' in r['ns']]
    assert len(active) == len(warm)+2 and all(at <= plan['ns']['reader'] for at in drained)
    assert arm == 'B' or warm or signal <= session.ended
    assert all(r['ns']['start'] <= r['ns']['end'] for r in warm)
    assert all('prompt_n' in r['usage'] and 'cache_n' in r['usage'] for r in (plan, choice))
    return dict(arm=arm, scene=item.key, delay=delay, demand_ms=ms(session.start, signal),
                first_post_lead_ms=ms(posts[0], signal) if posts else None,
                warm_posts=len(posts), submitted_after_signal=sum(at >= signal for at in posts),
                warm_completed=sum(r['finished'] for r in warm),
                warm_return_ms=ms(signal, session.ended), warm_drain_ms=ms(signal, max(drained)) if drained else None,
                first_ms=ms(signal, plan['ns']['got_first']), decision_ms=ms(signal, call['planned']),
                full_ms=ms(signal, call['ended']), choice_ms=ms(call['planned'], call['ended']),
                reset_ms=cleanup, cycle_ms=ms(session.start, call['ended']),
                plan=call['actions'], choice=call['chosen'], correct=call['chosen'] == item.target,
                proposed_tab=call['actions'] == ['tab'], cached=choice['usage']['cache_n'],
                fresh=choice['usage']['prompt_n'],
                signature=digest([(r['signature'], r['answer']) for r in (plan, choice)]))


def schedule(items, reverse):
    rows = [(item, delay, ORDERS[(i*len(items)+j) % len(ORDERS)])
            for i, delay in enumerate(DELAYS) for j, item in enumerate(items)]
    if reverse:
        rows = [(item, delay, order[::-1]) for item, delay, order in reversed(rows)]
    return rows


def compare(cases):
    groups = {}
    for row in cases:
        group = groups.setdefault((row['scene'],row['delay']), {})
        assert row['arm'] not in group
        group[row['arm']] = row
    fields = ('first_ms','decision_ms','full_ms','choice_ms','cycle_ms')
    pairs = []
    for (scene, delay), group in groups.items():
        assert set(group) == set('ABC')
        note = dict(scene=scene, delay=delay, same=len({r['signature'] for r in group.values()}) == 1,
                    all_correct=all(r['correct'] for r in group.values()),
                    all_tab=all(r['proposed_tab'] for r in group.values()))
        for arm in 'BC':
            note[arm] = {field: round(group[arm][field]-group['A'][field], 3) for field in fields}
        pairs.append(note)
    timed = [row for row in pairs if row['delay'] != 'ready']
    medians = {arm:{k:round(median(r[arm][k] for r in timed), 3) for k in fields} for arm in 'BC'}
    return dict(pairs=pairs, timing_vs_A=medians, same=all(r['same'] for r in pairs),
                correct=sum(r['all_correct'] for r in pairs), tab=sum(r['all_tab'] for r in pairs),
                late_posts={a:sum(r['submitted_after_signal'] for r in cases if r['arm'] == a)
                            for a in 'ABC'})


def live(t, api, fmt, items, backend, reverse):
    assert t.APP == t.engine.SERVER and t.digest(t.APP) == t.EXPECTED
    for i, expected in enumerate(t.WEIGHTS, start=1):
        assert t.digest(t.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == expected
    home = Path(tempfile.mkdtemp(dir=t.LAB, prefix='prewarm-only-'))
    assert home.resolve(strict=True) == home
    print(home, flush=True)
    record = dict(backend=backend, arm='A', retirement='stock', reverse=reverse, app=t.EXPECTED,
                  pins={**stock.PINS, **fx.PINS, 'Session._prepare':fx.METHOD},
                  rows=[], watch={}, cases=[], cancelled=[])
    try:
        with patch.object(stock, 'measured', measured), stock.worker(
                t, home, record, t.engine.Engine, api) as (e, guard):
            record['initial'] = stock.reset(e, api, 0, initial=True)
            assert [r['n_ctx'] for r in e._post('GET', '/slots')] == [4096]*15
            # Move one-time CPU attribution construction outside all three arms.
            record['settle'] = stock.reset(e, api, len(record['rows']))
            for item, delay, order in schedule(items, reverse):
                for arm in order:
                    guard.phase = f'{item.key}-{arm}-{delay}'
                    row = step(e, api, fmt, item, arm, delay)
                    record['cases'].append(row)
                    print(guard.phase, row['warm_posts'], row['decision_ms'], row['full_ms'],
                          row['plan'], row['choice'], row['correct'], flush=True)
            for arm in 'AC':
                guard.phase = f'cancel-{arm}'
                record['cancelled'].append(step(e, api, fmt, items[0], arm, 'cancel'))
            t.lightweight()
        summary = compare(record['cases'])
        record['complete'] = True
        write(home/'summary.json', summary)
        print({k:v for k,v in summary.items() if k != 'pairs'}, flush=True)
        if not summary['same'] or summary['late_posts']['C']:
            raise SystemExit(2)
    finally:
        write(home/'profile.json', record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--backend', choices=('cpu','vulkan'), default='vulkan')
    parser.add_argument('--reverse', action='store_true')
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == fx.ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B')
    for name in stock.PINS:
        stock.pin(name)
    assert 'desk_intent' not in sys.modules and 'desk_actions' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=stock.Order)}):
        import desk_intent as api
        import transport as t
        assert Path(api.__file__).resolve() == fx.ROOT/'src/desk_intent.py'
        assert Path(t.engine.__file__).resolve() == fx.ROOT/'src/desk_engine.py'
        fmt = fx.functions(api)
        items = list(fx.scenes(fmt))
        for item in items:
            parts = list(fx.pieces(item.header))
            assert parts[-1] == item.header[:600]
            assert all(y.startswith(x) and len(x) < len(y) for x,y in zip(parts, parts[1:]))
            print(item.key, len(item.header), list(map(len, parts)), flush=True)
        t.lightweight()
        if args.check:
            import dryrun
            dryrun.check(t, api, fmt, items, measured, step, compare)
            print('Inert checks passed')
        else:
            with t.owner():
                live(t, api, fmt, items, args.backend, args.reverse)


if __name__ == '__main__':
    main()
