"""Replay 26 logged title opportunities in two primed Gemma E4B slots.

Use the real streaming plan() and identical text. A first chunk such as
Select or Open can still denote several tools. Time the first unambiguous
progress callback on the host's monotonic clock. CPU time is for the Python
client only. The model runs once on Vulkan, with sequential requests.

These are retrospective positives from four requests. The first spoken
fragment may be ambiguous. The rank log omits item identity and epochs.
Neither two streamed tab proposals nor a timing fit prove authorization,
live dispatch, target correctness, task completion or safe abstention.
"""
import argparse
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from dataclasses import dataclass
from io import StringIO
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import witness_windows as ww


@dataclass(frozen=True)
class Pair:
    key: str
    old: str
    new: str
    gap: float
    window: float


def pairs():
    logs = ww.witness()
    rows = ww.lines('dev-flow/trial-1798440728759961100.jsonl',
                    '3c43e8a4485cd0835fe46fe182b4c5c52ffa4ce76b5c4e559dc34aae98e42b36')
    for row in map(json.loads, rows):
        key = row['case']['key']
        windows = {p['length']: p['window'] for p in ww.opportunities(row, logs[key])}
        ranked = {int(n) for _, event, n, status, *_ in logs[key] if event == 'rank' and status == 'True'}
        seen = []
        for at, event, args in row['events']:
            if event != 'speech' or args[1] or at >= row['speech_end']:
                continue
            text = args[0]
            if seen and text == seen[-1][1]:
                continue
            if len(text) in windows:
                # Most recent compatible positive inside the same eight-entry
                # retention budget. No model sees the reference or timestamps.
                prior, old = next((t, w) for t, w in reversed(seen[-7:])
                                  if len(w) in ranked and ww.extends(w, text))
                yield Pair(key, old, text, round(at-prior, 2), windows[len(text)])
            seen.append((at, text))


def elapsed(start):
    return round((perf_counter_ns()-start)/1e6, 3)


def proposal(engine, api, mode, text):
    updates = {}
    chunks = 0

    def ask(prompt, *args, on_token, **kwargs):
        def chunk(part):
            nonlocal chunks
            chunks += 1
            if chunks == 1:
                updates['piece_ms'] = elapsed(start)
            on_token(part)
        return engine.ask(prompt, *args, slot=2 if mode == 'scope' else 0,
                          on_token=chunk, **kwargs)

    def progress(orders):
        if 'op' not in updates:
            updates.update(first_ms=elapsed(start), client_cpu_ms=round((process_time_ns()-cpu)/1e6, 3),
                           chunks=chunks, op=orders[0].op)

    settings = dict(PRIME=api.SCOPE_PRIME, BROWSER_RULE=api.SCOPE_RULE,
                    BROWSER_TOOLS=api.SCOPE_TOOLS) if mode == 'scope' else {}
    # Keep prime()/forget() outside the patch. Engine.prime(PRIME) itself
    # restores both distinct public prefixes in the pinned Vulkan backend.
    with patch.multiple(api, **settings) if settings else nullcontext():
        cpu, start = process_time_ns(), perf_counter_ns()
        orders = api.plan(SimpleNamespace(ask=ask), text, context=api.BROWSER,
                          location='none', progress=progress)
        total = elapsed(start)
    if not orders or updates.get('op') != orders[0].op:
        raise ValueError('Missing or inconsistent streaming proposal')
    return dict(**updates, total_ms=total, blocked=any(o.op in ('stop', 'wait') for o in orders),
                cached=engine.usage.get('cache_n'), fresh=engine.usage.get('prompt_n'))


def result(pair, mode, prior, current, reused):
    # Immediate service is an optimistic bound. The serial comparison
    # charges any prior completion time still outstanding at the update.
    two = all(r['op'] == 'tab' and not r['blocked'] for r in (prior, current))
    serial = current['first_ms'] + max(0., prior['total_ms']-pair.gap)
    return dict(mode=mode, key=pair.key, old=len(pair.old), new=len(pair.new),
                gap_ms=pair.gap, window_ms=pair.window, reused=reused, prior=prior, current=current,
                both_tab=two, tab_fits=current['op'] == 'tab' and current['first_ms'] < pair.window,
                both_fit=two and current['first_ms'] < pair.window,
                serial_fit=two and serial < pair.window)


def report(rows):
    def stats(key):
        times = sorted(r['current'][key] for r in rows if r['current'][key] is not None)
        if times:
            return [round(median(times), 2), round(times[ceil(.95*len(times))-1], 2)]

    return dict(n=len(rows), mode=rows[0]['mode'], ops=Counter(r['current']['op'] for r in rows),
                p50_p95={k: stats(k) for k in ('piece_ms', 'first_ms', 'total_ms',
                                               'client_cpu_ms', 'cached', 'fresh')},
                multi_chunk=sum(r['current']['chunks'] > 1 for r in rows),
                **{name: sum(r[name] for r in rows)
                   for name in ('both_tab', 'tab_fits', 'both_fit', 'serial_fit')},
                serial_cases=sorted({r['key'] for r in rows if r['serial_fit']}))


def replay(engine, api, trials, reverse, details):
    modes = ('scope', 'selector') if reverse else ('selector', 'scope')
    # Both slots are empty before the first prime. The second probe shares
    # an already running device, so these two timings are diagnostic only.
    for mode in modes:
        print(json.dumps(dict(unprimed=mode, **proposal(engine, api, mode, trials[0].old))), flush=True)
    start = perf_counter_ns()
    engine.prime(api.PRIME)
    print(json.dumps(dict(prime_ms=elapsed(start))), flush=True)
    results = {m: [] for m in modes}
    previous = {}
    last = None
    for i, pair in enumerate(trials):
        if last and last != pair.key:
            engine.forget()
            previous.clear()
        last = pair.key
        # Alternate device order. A slot may reuse only its immediately
        # preceding, identical earlier input, never a future response.
        for mode in (modes if i%2 == 0 else modes[::-1]):
            old, prior = previous.get(mode, (None, None))
            if old != pair.old:
                prior = proposal(engine, api, mode, pair.old)
            current = proposal(engine, api, mode, pair.new)
            previous[mode] = pair.new, current
            item = result(pair, mode, prior, current, old == pair.old)
            results[mode].append(item)
            if details:
                print(json.dumps(item), flush=True)
    engine.forget()
    for rows in results.values():
        print(json.dumps(report(rows)), flush=True)
    return results


def check(trials, reverse):
    # The only desk_actions dependency of desk_intent is Order. Avoid all
    # native UIA imports during this stand-alone protocol check.
    with patch.dict(sys.modules, desk_actions=SimpleNamespace(Order=lambda op: SimpleNamespace(op=op))):
        import desk_intent as api
    prime, original_rule = api.PRIME, api.BROWSER_RULE

    class Fake:
        usage = {}
        resets = 0

        def ask(self, prompt, limit, *, grammar, on_token, slot, prefix, current):
            assert slot in (0, 2) and limit == 84 and prefix == '["'
            assert prompt.startswith(api.SCOPE_PRIME if slot else prime)
            assert grammar == (api.SCOPE_RULE if slot else original_rule)
            pieces = ('["Open', 'Existing', 'Tab"]') if slot else ('["Select', 'T', 'ab"]')
            for part in pieces:
                on_token(part)
            return ''.join(pieces)

        def prime(self, value):
            assert value == api.PRIME == prime

        def forget(self):
            assert api.PRIME == prime
            self.resets += 1

    engine = Fake()
    with redirect_stdout(StringIO()):
        out = replay(engine, api, trials, reverse, False)
    assert engine.resets == 4 and len(out) == 2
    for rows in out.values():
        assert len(rows) == 26 and all(r['both_tab'] and r['current']['chunks'] == 2 for r in rows)
    print('Stub check only. Two modes, 26 pairs each, four resets. No timing or accuracy result.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate the real parser with a fake backend')
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--details', action='store_true')
    args = parser.parse_args()
    trials = list(pairs())
    if len(trials) != 26 or len({p.key for p in trials}) != 4:
        raise ValueError('Unexpected witness set')
    if args.check:
        return check(trials, args.reverse)
    from desk_engine import Engine
    import desk_intent as api
    start = perf_counter_ns()
    with Engine('vulkan', 'e4', policy_cache=True) as engine:
        if not engine._policy:
            raise RuntimeError('Distinct policy slot required')
        print(json.dumps(dict(load_ms=elapsed(start))), flush=True)
        replay(engine, api, trials, args.reverse, args.details)
    print(json.dumps(dict(elapsed_ms=elapsed(start))))


if __name__ == '__main__':
    main()
