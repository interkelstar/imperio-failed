"""Offline scheduling bounds on six published, installed, synthetic voice trials.

No application imports, model, input devices, private logs or discovery of other
studies. Clause lengths and all use of future text are retrospective annotations.
The optimistic schedules are not controllers. They do not predict safe actions.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

BENCH = Path(__file__).resolve().parents[1]
SERIES = (
    (1, 'portability', '1798427937875655700',
     'a52a8f07262cabd2c96a1a02b235f65180a9f18f9d58b4edfb39a0176478638e'),
    (2, 'conversation', '1798430287493193000',
     '3b603086a50d21d34610b74c0629a120d3a2feed3b3ebc2f76e88acf7dff8b57'),
    (3, 'continuity_holdout', '1798433028019654300',
     '62177b38cf60703bcc72c81a1aca8a05c6b5c57b60be4111a3f1e61a3538da9b'),
    (4, 'flow_holdout', '1798435722184183200',
     '87b17b1f371ccb525281ed437caaadffcaf45ed3c501e26492c43794daf19b1d'),
    (6, 'transfer_holdout', '1798438851416284900',
     '31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'),
    (7, 'native_holdout', '1798442736925000000',
     '784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082'),
)

# Number of words through the first standalone browser movement in the
# stimulus and in the final ASR output. Include recognition errors, even
# those that lost the verb. b18 has only a source in its first clip.
MOVES = {
    'b19': (6, 6), 'b31': (4, 4), 'b34': (6, 5), 'b36': (7, 7),
    'b51': (5, 5), 'b52': (5, 5), 'b53': (6, 6), 'b54': (6, 6),
    'b55': (5, 5), 'b56': (6, 6), 'b58': (5, 5), 'b73': (6, 6),
    'b74': (7, 6), 'b76': (7, 7), 'b92': (4, 4), 'b95': (4, 4),
    'b97': (3, 3), 'b98': (6, 6), 'b99': (7, 7), 'b101': (5, 4),
}
# The first request in these browser clips is revoked. Count the very
# same apparent opportunities for the wrong first goal as a negative control.
REVOKED = {'b15': 4, 'b32': 4, 'b57': 5, 'b59': 6, 'b77': 6, 'b78': 5, 'b93': 4}


def load(group, stamp, digest):
    p = BENCH / group / 'evidence' / f'trial-{stamp}.jsonl'
    data = p.read_bytes()
    m = json.loads(p.with_suffix('.manifest.json').read_bytes())
    rows = [json.loads(line) for line in data.splitlines()]
    if not (sha256(data).hexdigest() == digest == m['sha256']
            and m['complete'] and m['packaged']
            and m['cases'] == [r['case']['key'] for r in rows]
            and m['passed'] == all(r['ok'] for r in rows)):
        raise ValueError(f'Unexpected study {group}')
    return rows


def words(text):
    return ''.join(c if c.isalnum() else ' ' for c in text.casefold().replace('ё', 'е')).split()


def extends(old, new):
    tail = new[len(old):].lstrip('.,!?…:;')
    return new.startswith(old) and tail[:1].isspace() and any(c.isalnum() for c in tail)


def windows(speech, end, anchor):
    """Keep distinct live revisions in the terminal matching run only."""
    updates = []
    for t, (text, sealed) in speech:
        if words(text)[:len(anchor)] != anchor:
            updates.clear()
        elif t < end and not sealed and (not updates or updates[-1][1] != text):
            updates.append((t, text))
    pairs = []
    for i, (t, text) in enumerate(updates):
        deadline = updates[i+1][0] if i+1 < len(updates) else end
        # With one engine, even a previous proposal finishing *after* a
        # compatible extension occupies the lease. Assume an idle engine
        # at the oldest eligible witness and every ranking successful.
        prior = [start for start, old in updates[max(0, i-7):i] if extends(old, text)]
        if prior:
            pairs.append((min(prior), t, deadline))
    return dict(left=end-updates[0][0] if updates else None, pairs=pairs)


def event_rows(version, row):
    key = row['case']['key']
    if 'events' not in row:
        if key != 'b12':
            raise ValueError(f'No timeline for {key}')
        return None
    end = row['speech_end']
    speech = [(t, x) for t, kind, x in row['events'] if kind == 'speech']
    if not (row['full_audio'] and speech[-1][1][1] and
            all(a[0] <= b[0] for a, b in zip(speech, speech[1:]))):
        raise ValueError(f'Unusable timeline for {key}')
    seal = speech[-1][0]
    sent = [t for t, k, _ in row['events'] if k == 'sent']
    plans = [t for t, k, _ in row['events'] if k == 'plan']
    final = next((t for t in plans if t >= seal), None)
    goal = row['case']['transitions']
    success = bool(goal and row['ok'] and row['times'])
    if success and not (sent and final is not None and seal <= final <= sent[0]):
        raise ValueError(f'Unordered successful stages for {key}')
    group = ('negative' if not goal else 'review' if key.startswith('q')
             else 'lookup' if goal[0] == 'fact' else 'source' if key == 'b18'
             else 'compound' if key in MOVES else 'single-or-repaired')
    if (len(goal) > 1 and key.startswith('b') and group not in ('compound', 'source')):
        raise ValueError(f'Missing annotation for {key}')
    ref = words(' '.join(row['case']['phrase']))
    heard = words(speech[-1][1][0])
    n, m = MOVES.get(key, (len(ref), len(heard)))
    timing = windows(speech, end, heard[:m])
    return dict(key=key, version=version, group=group, success=success,
                exact=ref[:n] == heard[:m], **timing,
                withdrawn=windows(speech, end, heard[:REVOKED[key]]) if key in REVOKED else None,
                peak=row['peak_age_ms'], attempted=len(sent), visible=bool(row['times']),
                early_attempt=sum(t < end for t in sent),
                early_visible=any(t < end for t in row['times']),
                plan_pre=sum(t < end for t in plans),
                plan_after_anchor=sum(end-timing['left'] <= t < end for t in plans)
                if timing['left'] is not None else 0,
                stages=[seal-end, final-seal, sent[0]-final, row['times'][0]-sent[0],
                        row['times'][0]-end] if success else None)


def budgets(row, prior_ms):
    return [deadline-max(start+prior_ms, now) for start, now, deadline in row['pairs']]


def single_lease(row, occupied, service=228, dispatch=0):
    """Conditional on one correct witness. No foreknowledge of later gaps.

    Once that proposal is in flight, try the latest eligible text whenever
    the engine becomes free. A stale call can still occupy the device.
    Stop at eviction of that first witness. No replacement is assumed.
    """
    if not row['pairs']:
        return False
    witness = row['pairs'][0][0]
    ready = witness+436
    for old, now, deadline in row['pairs']:
        if old != witness:
            break
        start = max(now, ready)
        if start >= deadline:
            continue
        if start+service+dispatch < deadline:
            return True
        ready = start+occupied
    return False


def schedule(rows):
    spans = [b for r in rows for b in budgets(r, 0)]
    best = [max(budgets(r, 436), default=0) for r in rows]
    return dict(n=len(rows), pre_end=sum(r['left'] is not None for r in rows),
                left_ms=middle(r['left'] for r in rows if r['left'] is not None),
                over_1s=sum((r['left'] or 0) > 1000 for r in rows),
                paired=sum(bool(r['pairs']) for r in rows), intervals=len(spans),
                median_ms=middle(spans), intervals_over_228=sum(b > 228 for b in spans),
                best_after_436_ms=middle(best),
                first_436_228=sum(bool(r['pairs']) and budgets(r, 436)[0] > 228 for r in rows),
                serial_228={busy: sum(single_lease(r, busy) for r in rows)
                            for busy in (228, 436, 600)},
                serial_228_plus_100={busy: sum(single_lease(r, busy, dispatch=100) for r in rows)
                                     for busy in (228, 436, 600)},
                any_436={ms: sum(b > ms for b in best) for ms in (160, 228, 328, 359, 436)})


def middle(vals):
    items = list(vals)
    return round(median(items), 1) if items else None


def report(tag, data):
    print(tag, json.dumps(data, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--detail', action='store_true', help='Print episode-level counts and timing')
    args = parser.parse_args()
    rows = []
    for version, *spec in SERIES:
        raw = load(*spec)
        current = [r for x in raw if (r := event_rows(version, x)) is not None]
        rows.extend(current)
        report(f'0.2.{version}', dict(scored=len(raw), exposed=len(current),
               positive=sum(r['group'] != 'negative' for r in current),
               success=sum(r['success'] for r in current),
               pre_plan_episodes=sum(bool(r['plan_pre']) for r in current),
               pre_attempts=sum(r['early_attempt'] for r in current),
               pre_visible=sum(r['early_visible'] for r in current),
               attempts=sum(r['attempted'] for r in current),
               visible=sum(r['visible'] for r in current), peak_ms=round(max(r['peak'] for r in current), 1)))
    if args.detail:
        for r in rows:
            report(r['key'], {**r, 'pairs': len(r['pairs']), 'withdrawn': bool(r['withdrawn']),
                              'best_after_436_ms': round(max(budgets(r, 436), default=0), 1)})
    for outcome in ('all', 'success'):
        selected = [r for r in rows if r['success'] or outcome == 'all']
        report(outcome, Counter(r['group'] for r in selected))
        for group in ('compound', 'single-or-repaired'):
            group_rows = [r for r in selected if r['group'] == group]
            report(outcome+'/'+group, dict(**schedule(group_rows),
                   plans_after_anchor=sum(r['plan_after_anchor'] > 0 for r in group_rows)))
            if group == 'compound':
                report(outcome+'/exact-compound', schedule([r for r in group_rows if r['exact']]))
    report('revoked-first-goal', schedule([r['withdrawn'] for r in rows if r['withdrawn']]))
    multi = [r for r in rows if r['success'] and r['group'] == 'compound']
    report('same-episode-duration-comparison', dict(
        n=len(multi),
        seal_to_plan_within_any_revision=sum(
            max(budgets(r, 0), default=0) > r['stages'][1] for r in multi),
        seal_to_visible_within_whole_tail=sum(
            (r['left'] or 0) > sum(r['stages'][1:4]) for r in multi)))
    for group in ('compound', 'single-or-repaired', 'lookup', 'review'):
        stages = [r['stages'] for r in rows if r['success'] and r['group'] == group]
        report('successful-stage-medians-ms/'+group, [middle(col) for col in zip(*stages)])


if __name__ == '__main__':
    main()
