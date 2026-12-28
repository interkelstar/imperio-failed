r"""Replay installed synthetic ASR times against one local E4B speech lane.

    .local\py\python.exe -I -B -X utf8 bench\latency\handoff.py --check
    .local\py\python.exe -I -B -X utf8 bench\latency\handoff.py --live [--details]

Immediate drops superseded work through the usual engine predicate.
Boundary lets an already started request reach its first unambiguous tool
before yielding, even on a text change. Both stop at end of speech. Late
tools are measured and discarded. No action, UI, ASR model or target ranker.
The same sealed request follows each replay. All labels are retrospective.
Paired counts require the intended type on both revisions while each was
current. They omit grounding, acoustic epochs and policy, and cannot prove
permission. A withdrawn goal's replacement can itself require the same
tool on a different target. These controls demonstrate ambiguous timing.

JSONL timing distributions are [count, median, nearest-rank p95] in ms.
Details use the original PCM time origin. POST is the start of the local
HTTP request after draining the preceding reader and verifying the listener.
Headers are not proof that GPU prefill started. Server prompt_ms is available
only for complete streams. Missing a first token counts as censoring.
"""
import argparse
from collections import Counter, namedtuple
from contextlib import redirect_stdout
from io import StringIO
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from threading import local
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows


DEFAULT = ('b19', 'b31', 'b32', 'b34', 'b54', 'b74', 'b76', 'b77', 'b78', 'b98', 'b99', 'b101')
MODES = ('immediate', 'boundary')


def episodes(keys):
    rows = {r['case']['key']: r for _, *spec in windows.SERIES for r in windows.load(*spec)}
    for key in keys:
        r = rows[key]
        end = r['speech_end']
        speech = [(t, args) for t, kind, args in r['events'] if kind == 'speech']
        seal, (final, closed) = speech[-1]
        if not (r['full_audio'] and closed and seal >= end and all(not x[1] for _, x in speech[:-1])):
            raise ValueError(f'Unsupported speech timeline for {key}')
        live = []
        for t, (text, _) in speech:
            if t < end and len(text) >= 5 and (not live or live[-1][1] != text):
                live.append((t, text))
        if not live or any(a[0] >= b[0] for a, b in zip(live, live[1:])):
            raise ValueError(f'Invalid update order for {key}')
        # Use the same annotations and deadlines as windows.py, for scoring only.
        n = windows.REVOKED[key] if key in windows.REVOKED else windows.MOVES[key][1]
        timing = windows.windows(speech, end, windows.words(final)[:n])
        yield SimpleNamespace(key=key, end=end, live=live, seal=seal, final=final,
                              timing=timing, revoked=key in windows.REVOKED)


def instrument(base):
    class Timed(base):
        _thread = local()
        active = None

        @property
        def _receive(self):
            # The engine obtains its thread target on the caller's thread.
            # Capture this attempt now. A canceled reader may still be alive
            # when active already points to the successor.
            receive, trace = super()._receive, self.active

            def read(*args):
                self._thread.trace = trace
                trace['reader'] = self.now()
                try:
                    return receive(*args)
                finally:
                    trace['drained'] = self.now()
                    self._thread.trace = None
            return read

        def _request(self, *args):
            trace = getattr(self._thread, 'trace', None)
            if trace is not None:
                trace['post'] = self.now()
            response = super()._request(*args)
            if trace is not None:
                trace['headers'] = self.now()
            return response

    return Timed


def attempt(engine, api, episode, mode, index, onset, text, deadline):
    now = engine.now
    sealed = deadline is None
    r = dict(index=index, onset=onset, deadline=deadline, started=now(), sealed=sealed)
    engine.active = r

    def current():
        t = now()
        if sealed or t < deadline:
            return True
        r.setdefault('noticed', t)
        if mode == 'boundary' and t < episode.end and 'tool' not in r and 'post' in r:
            return True
        r.setdefault('yielded', t)
        return False

    def ask(*args, on_token, **kwargs):
        def piece(value):
            r.setdefault('token', now())
            on_token(value)
        return engine.ask(*args, on_token=piece, **kwargs)

    def progress(orders):
        if 'tool' not in r:
            r.update(tool=now(), op=orders[0].op)
        if not current():
            raise InterruptedError

    try:
        orders = api.plan(SimpleNamespace(ask=ask), text, current=current, progress=progress,
                          context=api.BROWSER, location='none')
        r.update(complete=now(), plan=[o.op for o in orders])
        if r['plan'][0] != r.get('op'):
            raise ValueError('Inconsistent streamed operation')
        for name in ('prompt_ms', 'prompt_n', 'cache_n'):
            if name in engine.usage:
                r[name] = engine.usage[name]
    except InterruptedError:
        if sealed or now() < deadline:
            raise
        r['canceled'] = now()
    finally:
        engine.active = None
    r['fresh'] = 'tool' in r and (sealed or r['tool'] < deadline)
    return r


def replay(engine, api, episode, mode, clock, pause):
    # No sleeping for the leading silence or the first short subword.
    # Thereafter every publication and the release retain their recorded
    # offsets. A blocked worker takes the newest revision on return.
    zero = clock()-episode.live[0][0]
    engine.now = lambda: clock()-zero
    records = []
    for i, (t, text) in enumerate(episode.live + [(episode.seal, episode.final)]):
        end = (episode.live[i+1][0] if i+1 < len(episode.live)
               else episode.end if i < len(episode.live) else None)
        while (wait := t-engine.now()) > 1e-6:
            pause(wait)
        if end is None or engine.now() < end:
            records.append(attempt(engine, api, episode, mode, i, t, text, end))
    engine.forget()  # Join any reader, reset dynamic contexts outside the measured timeline.
    return records


def score(episode, records):
    pairs = episode.timing['pairs']
    first = episode.end-episode.timing['left'] if pairs else episode.end
    possible = {t for _, t, _ in pairs}
    live = [r for r in records if not r['sealed']]
    relevant = [r for r in live if r['onset'] in possible]
    wanted = 'down' if episode.key == 'b97' else 'tab'
    paired = []
    for r in relevant:
        if not r['fresh'] or r['op'] != wanted:
            continue
        for prior in live:
            # Only a proposal made while its own input was current can
            # corroborate. A prior cannot act on a successor's behalf.
            if not (prior['fresh'] and prior['op'] == wanted and
                    prior['onset']+1e-6 >= first and 0 < r['index']-prior['index'] <= 7):
                continue
            if windows.extends(episode.live[prior['index']][1], episode.live[r['index']][1]):
                paired.append(r)
                break
    return dict(case=episode.key, withdrawn=episode.revoked, updates=len(episode.live),
                tried=len(live), windows=len(possible), window_tries=len(relevant),
                fresh_tools=Counter(r['op'] for r in relevant if r['fresh']),
                late_tools=Counter(r['op'] for r in relevant if 'op' in r and not r['fresh']),
                paired=len(paired), spare_100=sum(r['deadline']-r['tool'] > 100 for r in paired),
                final=records[-1]['plan'])


def stats(values):
    v = sorted(values)
    return [len(v), round(median(v), 1), round(v[ceil(.95*len(v))-1], 1)] if v else [0, None, None]


def emit(**data):
    print(json.dumps(data, separators=(',', ':'), ensure_ascii=True), flush=True)


def summarize(mode, trials):
    for revoked in (False, True):
        rows = [s for s, _ in trials if s['withdrawn'] == revoked]
        if not rows:
            continue
        emit(mode=mode, group='withdrawn' if revoked else 'compound', cases=len(rows),
             **{k: sum(s[k] for s in rows) for k in ('updates', 'tried', 'windows', 'window_tries', 'paired')},
             **{k: sum((s[k] for s in rows), Counter()) for k in ('fresh_tools', 'late_tools')},
             paired_cases=[s['case'] for s in rows if s['paired']],
             spare_100_cases=[s['case'] for s in rows if s['spare_100']])
    live = [r for _, rr in trials for r in rr if not r['sealed']]
    misses = [(a, b) for _, rr in trials for a, b in zip(rr, rr[1:]) if 'canceled' in a]
    seals = [rr[-1] for _, rr in trials]

    def durations(rows, fields):
        return {f'{a}_to_{b}': stats(r[b]-r[a] for r in rows if b in r and a in r)
                for a, b in fields}

    emit(mode=mode, group='sealed_ms', calls=len(seals),
         server_prompt_ms=stats(r['prompt_ms'] for r in seals if 'prompt_ms' in r),
         **durations(seals, [('onset', k) for k in ('post', 'token', 'tool', 'complete')]))
    emit(mode=mode, group='live_ms', calls=len(live), canceled=len(misses),
         no_token=sum('token' not in r for r in live), no_post=sum('post' not in r for r in live),
         residual_reader_ms=stats(max(0., r['drained']-r['canceled'])
                                  for r, _ in misses if 'drained' in r),
         server_prompt_ms=stats(r['prompt_ms'] for r in live if 'prompt_ms' in r),
         **durations(live, [('onset', 'started'), ('started', 'post'), ('post', 'headers'),
                            ('post', 'token'), ('started', 'tool'), ('started', 'complete'),
                            ('deadline', 'noticed'), ('deadline', 'canceled'),
                            ('yielded', 'canceled')]))
    for final in (False, True):
        successors = [(a, b) for a, b in misses if b['sealed'] == final]
        if not successors:
            continue
        emit(mode=mode, group='to_sealed_ms' if final else 'to_next_live_ms', n=len(successors),
             no_token=sum('token' not in b for _, b in successors),
             server_prompt_ms=stats(b['prompt_ms'] for _, b in successors if 'prompt_ms' in b),
             **{'superseded_to_'+k: stats(b[k]-a['deadline'] for a, b in successors if k in b)
                for k in ('post', 'headers', 'token', 'tool', 'complete', 'canceled')},
             **{'returned_to_'+k: stats(b[k]-a['canceled'] for a, b in successors if k in b)
                for k in ('post', 'token', 'tool')})


def run(engine, api, cases, args, clock, pause):
    modes = MODES[::-1] if args.reverse else MODES
    results = {m: [] for m in modes}
    engine.prime(api.PRIME)
    for i, episode in enumerate(cases):
        for mode in (modes if i % 2 == 0 else modes[::-1]):
            records = replay(engine, api, episode, mode, clock, pause)
            summary = score(episode, records)
            results[mode].append((summary, records))
            if not args.check:
                emit(mode=mode, **summary, **({'events': records} if args.details else {}))
    return results


class Stub:
    """Virtual time and a split SelectTab prefix. No server, sockets or native action imports."""
    t = 0.
    usage = {}

    def advance(self, ms):
        self.t += ms

    def prime(self, _):
        pass

    def forget(self):
        self.advance(10)

    def _request(self):
        self.advance(2)

    def _receive(self, current, on_token):
        self._request()
        parts = ('["Select', 'T', 'ab"]')
        for delay, part in zip((180, 45, 210), parts):
            for _ in range(delay//15):
                self.advance(15)
                if not current():
                    raise InterruptedError
            on_token(part)
        return ''.join(parts)

    def ask(self, prompt, limit, *, current, on_token, **kwargs):
        return self._receive(current, on_token)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--cases', nargs='+', default=DEFAULT,
                        choices=sorted(windows.MOVES.keys() | windows.REVOKED.keys()))
    args = parser.parse_args()
    cases = list(episodes(args.cases))
    # Only the speech parser and the Order data shape are required.
    with patch.dict(sys.modules, desk_actions=SimpleNamespace(Order=namedtuple('Order', 'op'))):
        import desk_intent as api
        if args.check:
            stub = instrument(Stub)()
            result = run(stub, api, cases, args, lambda: stub.t, stub.advance)
            for m, trials in result.items():
                with redirect_stdout(StringIO()) as output:
                    summarize(m, trials)
                groups = {r['group']: r for r in map(json.loads, output.getvalue().splitlines())}
                assert groups['sealed_ms']['calls'] == len(cases)
                for s, records in trials:
                    assert s['final'] == ['tab'] and all('drained' in r for r in records)
                    assert all(r['tool'] < r['deadline'] for r in records[:-1] if r['fresh'])
                    if m == 'immediate':
                        assert not s['late_tools']
            if tuple(args.cases) == DEFAULT:
                assert sum(s['windows'] for s, _ in result['boundary'] if not s['withdrawn']) == 77
                assert any(s['late_tools'] for s, _ in result['boundary'])
            print('Virtual-time parser and scheduler check passed. No measured inference.')
            return
        from desk_engine import Engine

        def clock():
            return time.perf_counter_ns()/1e6

        start = clock()
        with instrument(Engine)('vulkan', 'e4') as engine:
            emit(model='e4', backend=engine.backend, load_ms=round(clock()-start))
            result = run(engine, api, cases, args, clock, lambda ms: time.sleep(ms/1000))
        for m, trials in result.items():
            summarize(m, trials)
        emit(elapsed_ms=round(clock()-start),
             different_final=[a['case'] for (a, _), (b, _) in zip(*(result[m] for m in MODES))
                              if a['final'] != b['final']])


if __name__ == '__main__':
    main()
