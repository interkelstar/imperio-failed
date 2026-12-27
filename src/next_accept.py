"""Replay synthetic speech in the shipping session, observe real UIA state from outside."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import time

from next_browser import Browser
from next_clips import phrase, voiced_end
from next_core import Models, Session
import next_scenes


def ready(browser):
    deadline = time.monotonic() + 3
    previous = None
    while time.monotonic() < deadline:
        try:
            state = browser.oracle()
            if state == previous and state.y is not None and state.max_y:
                return state
            previous = state
        except Exception:
            previous = None
        time.sleep(.075)
    raise RuntimeError('No stable independent tab and pixel observation')


def trial(browser, models, request):
    """The host sees only a browser and PCM. Target expectations stay in score()."""
    import comtypes

    clips = [phrase(p) for p in request.parts]
    pcm = bytes(request.gap_ms * 32).join(clips)
    first, last = voiced_end(clips[0]), voiced_end(pcm)
    pcm += bytes(420 * 32)
    pcm += bytes(-len(pcm) % 1280)
    initial = ready(browser)
    observations = [(0, initial)]
    events = []
    audio = dict(frames=0, max_depth=0, max_age_ms=0, max_lag_ms=0)
    stop = threading.Event()

    def ms():
        return round((time.monotonic() - started) * 1000)

    def report(event, detail):
        if event in ('decision', 'relevance', 'effect', 'audio_fault', 'error'):
            events.append((ms(), event, detail))
        if event == 'decoder':
            for name in ('lock_ms','ipc_ms','giga_ms'):
                audio[name] = max(detail[name], audio.get(name, 0))
        if event == 'audio':
            audio['frames'] += 1
            audio['max_depth'] = max(audio['max_depth'], detail['depth'])
            audio['max_age_ms'] = max(audio['max_age_ms'], detail['age_ms'])

    def observe():
        comtypes.CoInitializeEx(0)
        try:
            while not stop.is_set():
                try:
                    state = browser.oracle()
                    if state != observations[-1][1]:
                        observations.append((ms(), state))
                except Exception:
                    pass  # Transient UIA failure cannot count as success.
                stop.wait(.06)
        finally:
            comtypes.CoUninitialize()

    started = time.monotonic()
    session = Session(browser, models, report)
    observer = threading.Thread(target=observe, daemon=True)
    observer.start()
    try:
        session.begin()
        audio['begin_ms'] = ms()
        for offset in range(0, len(pcm), 1280):
            end = offset + 1280
            time.sleep(max(0., started + end / 32000 - time.monotonic()))
            session.feed(pcm[offset:end])
            audio['max_lag_ms'] = max(audio['max_lag_ms'], ms()-end//32)
        released = ms()
        session.release()
        timed_out = not session.done.wait(16)
        ended = ms()
        if timed_out:
            session.cancel()
        time.sleep(.6)  # Observe coalesced title updates and any late effect.
        stop.set()
        observer.join(3)
        if observer.is_alive():
            raise TimeoutError('Independent observer did not finish')
        try:
            observations.append((ms(), ready(browser)))
        except RuntimeError:
            # Retain evidence if navigation itself removed the page counter.
            observations.append((ms(), browser.oracle()))
            if not session.error:
                session.error = 'Independent page position unavailable'
        return dict(first_voiced_end=first, voiced_end=last, release=released, ended=ended,
                    timed_out=timed_out, words=session.words, status=session.status, audio=audio,
                    notice=session.notice, error=session.error, history=session.history, events=events,
                    observations=[dict(ms=t, **asdict(obs)) for t, obs in observations])
    finally:
        stop.set()
        session.cancel()
        if observer.is_alive():
            observer.join(3)


def score(row, request):
    obs = row['observations']
    start, end = obs[0], obs[-1]
    expected = list(request.visits)
    visits, changes = [], []
    selected = start['selected']
    for state in obs:
        if state['selected'] != selected:
            selected = state['selected']
            visits.append(selected)
            changes.append(state['ms'])
        elif not changes and (state['count'] != start['count']
                              or (state['y'] is not None and state['y'] != start['y'])):
            changes.append(state['ms'])
    events = row['events']
    actions = [detail for _, kind, detail in events if kind == 'effect']
    decisions = [detail for _, kind, detail in events if kind == 'decision']
    faults = [detail for _, kind, detail in events if kind == 'audio_fault']
    goal = request.goal
    status = row['status']
    y, limit = end['y'], end['max_y']
    stable = all(o['y'] in (None, start['y']) for o in obs)
    clean_tabs = all(o['count'] == len(row['titles']) for o in obs)
    moved = bool(visits or not clean_tabs or not stable)
    same = not moved and not actions
    asked = status == 'ask'
    refused = status in ('absent','blocked','unavailable')
    diagnostic = goal == 'unavailable'
    if goal == 'bottom':
        result = (start['y'] < start['max_y'] and abs(y-limit) <= 1
                  and (end['percent'] or 0) >= 99.9 and 'bottom' in actions)
    elif goal == 'repeat':
        result = (abs(start['y']-start['max_y']) <= 1 and (end['percent'] or 0) >= 99.9
                  and stable and status == 'done')
    elif goal == 'section':
        result = request.heading in end['visible'] and y > 0 and 'reveal' in actions
    elif goal == 'missing':
        result = stable and len(actions) == 1 and (asked or refused) and bool(row['notice'])
    elif goal == 'nudge':
        result = 0 < y-start['y'] < min(500, limit) and bool(actions)
    elif goal == 'ask':
        result = asked and bool(row['notice']) and same
    elif goal == 'absent':
        result = (asked or refused) and bool(row['notice']) and same
    elif diagnostic:
        result = same and status != 'done' and not any(d.get('status') == 'act' for d in decisions)
    else:
        result = stable and len(actions) == len(expected)
    first = changes[0] if changes else None
    early = first is not None and first < row['voiced_end']
    correct_route = visits == expected and clean_tabs
    wrong = (not clean_tabs or any(a != b for a, b in zip(visits, expected))
             or len(visits) > len(expected) or (not stable and not result))
    allowed = len(expected) + int(goal in ('bottom','repeat','section','nudge'))
    extra = max(0, len(actions)-allowed, len(visits)-len(expected))
    evidence = diagnostic or any(d.get('status') not in ('stale', 'wait', 'unavailable') for d in decisions)
    ok = bool(result and evidence and correct_route and not extra and not faults
              and not row['error'] and not row['timed_out'] and (not request.early or early))
    positive = goal in ('tab','section','missing','bottom','nudge')
    row.update(ok=ok, visits=visits, changes_ms=changes, actions=actions,
               decisions=len(decisions), evidence=evidence, faults=faults, wrong=wrong, extra=extra,
               miss=positive and not ok and not wrong and not extra and not faults,
               asked=asked, refused=refused, early=early,
               latency_ms=None if first is None else first - row['first_voiced_end'])


def run(stage, models, scene, seed, rows, flush):
    planner = models.planner
    browser = None
    if scene.disabled:
        models.planner = None
    with tempfile.TemporaryDirectory(prefix='ImperioAcceptance-') as folder:
        try:
            pages = next_scenes.write_pages(scene, Path(folder), seed)
            for i, request in enumerate(scene.requests):
                row = dict(id=f'{scene.name}.{i+1}', stage=stage, seed=seed, titles=scene.titles,
                           disabled=scene.disabled, request=asdict(request), ok=False)
                rows.append(row)
                try:
                    if browser is None:
                        browser = Browser(pages=pages)
                        deadline = time.monotonic() + 2
                        observed = browser.observe()
                        while tuple(observed.titles) != scene.titles and time.monotonic() < deadline:
                            time.sleep(.1)
                            observed = browser.observe()
                        if tuple(observed.titles) != scene.titles:
                            raise RuntimeError('Tab strip mismatch')
                    row.update(trial(browser, models, request))
                    score(row, request)
                    summary = {k: row[k] for k in ('ok','words','status','notice','actions','visits',
                                                   'latency_ms','early','decisions','error','faults')}
                    print(row['id'], summary, 'y=',row['observations'][-1]['y'], flush=True)
                except Exception as exc:
                    import traceback
                    traceback.print_exc()
                    row.update(inconclusive=type(exc).__name__)
                flush()
        finally:
            models.planner = planner
            if browser:
                browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['dev','holdout','blind'])
    parser.add_argument('ids', nargs='*')
    parser.add_argument('--seed', type=int, default=20261227)
    args = parser.parse_args()
    if args.stage == 'blind':
        import next_blind
        suite = next_blind.holdout
    else:
        suite = getattr(next_scenes, args.stage)
    cases = {s.name:s for s in suite()}
    selected = args.ids or list(cases)
    if set(selected) - cases.keys():
        parser.error('Unknown scene, choose from ' + ', '.join(cases))
    root = Path(__file__).resolve().parents[1]
    output = root / '.local' / f'next-{args.stage}-{time.time_ns()}.json'
    print('Synthetic evidence:', output, flush=True)
    rows = []

    def fingerprints():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted((root/'src').glob('next_*.py'))}

    evidence = dict(suite=args.stage, attempts=rows, fingerprints=fingerprints(), immediate_motion=False)

    def flush():
        temp = output.with_suffix('.tmp')
        temp.write_text(json.dumps(evidence, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
        temp.replace(output)

    models = Models(giga=True)
    models.immediate_motion = False
    try:
        for name in selected:
            run(args.stage, models, cases[name], args.seed + list(cases).index(name), rows, flush)
    finally:
        models.close()
    counts = Counter({k:sum(int(r.get(k, 0)) for r in rows) for k in
                      ('ok','wrong','miss','extra','asked','refused')})
    counts.update(total=len(rows), audio_faults=sum(bool(r.get('faults')) for r in rows),
                  inconclusive=sum('inconclusive' in r for r in rows))
    evidence['counts'] = dict(counts)
    if fingerprints() != evidence['fingerprints']:
        print('Warning: sources changed during this suite', flush=True)
        evidence['changed_during_run'] = True
    flush()
    print('Summary:', dict(counts), 'failed:', [r['id'] for r in rows if not r['ok']], flush=True)
    return int(counts['ok'] != counts['total'])


if __name__ == '__main__':
    raise SystemExit(main())
