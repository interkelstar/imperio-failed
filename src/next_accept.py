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
from next_intent import tokens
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
        if event in ('decision', 'relevance', 'retrieval', 'effect', 'audio_fault', 'error'):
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


def model_evidence(row, goal):
    """Associate each effect with the preceding live model choice, not a veto or stale preview."""
    words = ' '.join(tokens(row['words']))
    if not words:
        return False
    pending = last = section = None
    for _, kind, detail in row['events']:
        if kind == 'decision':
            if detail.get('status') == 'support':
                continue  # A topic can corroborate an existing choice only.
            speech = ' '.join(tokens(detail.get('speech', '')))
            if (detail.get('stage') not in (None, 'safety', 'motion') and
                    detail.get('status') == 'proposal' and
                    detail.get('choice') in detail.get('options', ()) and speech and
                    f' {speech} ' in f' {words} '):
                pending = detail
                if detail['stage'] == 'section':
                    section = detail
            else:
                pending = section = None
        elif kind == 'effect':
            if pending is None:
                return False
            last, pending = pending, None
            section = None
    if goal == 'missing':
        if not section or section['speech'] != pending['speech']:
            return False
        last = section
    choice = last or pending
    # A decision on an abandoned prefix does not cover the final correction.
    return bool(choice and (' '+words).endswith(' '+' '.join(tokens(choice['speech']))))


def score(row, request):
    obs = row['observations']
    start, end = obs[0], obs[-1]
    expected = list(request.visits)
    visits, changes, transitions = [], [], []
    selected = start['selected']
    for state in obs:
        if state['selected'] != selected:
            selected = state['selected']
            visits.append(selected)
            changes.append(state['ms'])
            transitions.append(state['ms'])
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
    goal_at = None
    if goal == 'tab' and expected and visits == expected:
        goal_at = transitions[-1]
    if goal == 'bottom':
        def reached(o):
            return (o['y'] is not None and o['max_y'] and abs(o['y']-o['max_y']) <= 1
                    and (o['percent'] is None or o['percent'] >= 99.9))
        result = start['y'] < start['max_y'] and reached(end) and actions == ['bottom']
        goal_at = next((o['ms'] for o in obs if reached(o)), None)
    elif goal == 'repeat':
        result = (abs(start['y']-start['max_y']) <= 1 and abs(y-limit) <= 1
                  and (end['percent'] is None or end['percent'] >= 99.9)
                  and same and status == 'done')
    elif goal == 'section':
        def visible(o):
            return (o['selected'] == end['selected'] and o['y'] is not None and o['y'] > 0
                    and request.heading in o['visible'])
        result = visible(end) and not visible(start) and actions == ['select']*len(expected)+['reveal']
        goal_at = next((o['ms'] for o in obs if visible(o)), None)
    elif goal == 'missing':
        result = (stable and actions == ['select']*len(expected)
                  and status in ('ask', 'absent') and bool(row['notice']))
    elif goal == 'nudge':
        def nudged(o):
            return (o['y'] is not None and start['y'] < o['y'] < limit
                    and abs(o['y']-start['y']-112) <= 1)
        result = nudged(end) and actions == ['nudge-down']
        goal_at = next((o['ms'] for o in obs if nudged(o)), None)
    elif goal == 'ask':
        result = asked and bool(row['notice']) and same
    elif goal == 'absent':
        result = status in ('ask', 'absent') and bool(row['notice']) and same
    elif goal == 'blocked':
        result = status == 'blocked' and bool(row['notice']) and same
    elif diagnostic:
        result = (row['disabled'] and same and status == 'unavailable' and bool(row['notice'])
                  and bool(row['words'].strip()) and not decisions)
    elif goal == 'tab':
        result = (stable and len(actions) == len(expected)
                  and all(a in ('select', 'previous') for a in actions))
    else:
        raise ValueError(f'Unsupported goal {goal}')
    first = changes[0] if changes else None
    first_effect = first
    if expected:
        first_effect = transitions[0] if transitions and visits[0] == expected[0] else None
    early = first_effect is not None and first_effect < row['voiced_end']
    correct_route = visits == expected and clean_tabs
    # A subsequence can miss an early destination without visiting a wrong one.
    remaining = iter(expected)
    wrong = not clean_tabs or any(v not in remaining for v in visits) or (not stable and not result)
    allowed = len(expected) + int(goal in ('bottom','section','nudge'))
    extra = max(0, len(actions)-allowed, len(visits)-len(expected))
    evidence = model_evidence(row, goal)
    exempt = diagnostic or (goal == 'blocked' and row['words'].strip() and any(
        d.get('stage') == 'safety' and d.get('status') == 'blocked' for d in decisions
    ))
    ok = bool(result and (evidence or exempt) and correct_route and not extra and not faults
              and not row['error'] and not row['timed_out'] and (not request.early or early))
    positive = goal in ('tab','section','missing','bottom','nudge')
    row.update(ok=ok, visits=visits, changes_ms=changes, actions=actions,
               decisions=len(decisions), evidence=evidence, faults=faults, wrong=wrong, extra=extra,
               miss=positive and not ok and not wrong and not extra and not faults,
               asked=asked, refused=refused, early=early,
               goal_latency_ms=goal_at-row['first_voiced_end'] if goal_at is not None else None,
               replacement_latency_ms=(goal_at-row['voiced_end'] if goal_at is not None
                                       and len(request.parts) > 1 else None),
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
                                                   'latency_ms','goal_latency_ms','replacement_latency_ms',
                                                   'early','decisions','error','faults')}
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
    parser.add_argument('stage', choices=['dev','holdout','blind','replay','transfer'])
    parser.add_argument('ids', nargs='*')
    parser.add_argument('--seed', type=int, default=20261227)
    args = parser.parse_args()
    if args.stage == 'transfer':
        from next_transfer import holdout as suite
    elif args.stage in ('blind', 'replay'):
        import next_blind
        def suite():
            if args.stage == 'replay':
                yield from next_scenes.dev()
                yield from next_scenes.holdout()
            yield from next_blind.holdout()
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
    from next_trial import trial_owner
    with trial_owner():
        raise SystemExit(main())
