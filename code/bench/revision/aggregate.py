"""One JSON summary per synthetic run. No imports from the test or desktop stack.

With no arguments, scan only the listed journal directories. Alternatively
pass one or more journal paths. Repeated copies are checked and reported once.
Latency medians use independently observed changes on complete successes.
Peak audio age, extra actions, approvals and guard blocks include failures.
Early dispatch and early visibility count tasks, not individual operations.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys


ROOT = Path(__file__).resolve().parents[2]
FOLDERS = {ROOT/'.local'/folder: suite for folder, suite in (
    ('independent', 'acceptance'), ('portability', 'portability'),
    ('third_holdout', 'conversation'), ('continuity_holdout', 'continuity_holdout'),
    ('flow_holdout', 'flow_holdout'))}
FOLDERS.update({ROOT/'bench'/suite/'evidence': suite for suite in FOLDERS.values()})
# Identity of the first blind journal in each closed suite, independent of
# the selection of input files. The first legacy run predates manifests.
BLIND = {
    'acceptance': ('trial-1798423365087941200', '7c56abf4546f3dd069547fffea024130d8e7b2e9a596050edd5a509dfaf1dd99'),
    'portability': ('trial-1798427937875655700', 'a52a8f07262cabd2c96a1a02b235f65180a9f18f9d58b4edfb39a0176478638e'),
    'conversation': ('trial-1798430287493193000', '3b603086a50d21d34610b74c0629a120d3a2feed3b3ebc2f76e88acf7dff8b57'),
    'continuity_holdout': ('trial-1798433028019654300', '62177b38cf60703bcc72c81a1aca8a05c6b5c57b60be4111a3f1e61a3538da9b'),
    'flow_holdout': ('trial-1798435722184183200', '87b17b1f371ccb525281ed437caaadffcaf45ed3c501e26492c43794daf19b1d'),
}
CONTINUOUS = [f'c{i:02}' for i in range(1, 11)]


class Incomplete(ValueError):
    pass


def load(path):
    suite = FOLDERS.get(path.parent)
    if not suite or not re.fullmatch(r'(trial|continuous)-[0-9]+\.jsonl', path.name):
        raise ValueError('Outside synthetic journals')
    if path.stem.startswith('continuous-'):
        suite = 'continuous'
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    blind_name, blind_hash = BLIND.get(suite, (None, None))
    if path.stem == blind_name and digest != blind_hash:
        raise ValueError('Frozen journal changed')
    manifest = path.with_suffix('.manifest.json')
    meta = {}
    if manifest.exists():
        if manifest.resolve() != manifest:
            raise ValueError('Unexpected manifest link')
        meta = json.loads(manifest.read_bytes())
        if meta['complete'] is not True:
            raise Incomplete('Manifest incomplete')
        if meta['sha256'] != digest:
            raise ValueError('SHA-256 mismatch')
    elif suite != 'continuous' and not (suite == 'acceptance' and digest == blind_hash):
        raise ValueError('Missing manifest')
    rows = [json.loads(line) for line in raw.splitlines()]
    keys = [r['case']['key'] for r in rows]
    if not rows or len(set(keys)) != len(keys) or (meta and keys != meta['cases']):
        raise ValueError('Empty, duplicate, missing or reordered cases')
    if any(type(r['ok']) is not bool or not isinstance(r['case']['transitions'], list) for r in rows):
        raise ValueError('Invalid external verdict or task type')
    mode = 'blind' if digest == blind_hash else 'replay'
    if suite == 'continuous':
        if keys != [k for k in CONTINUOUS if k in keys] or len({r['source'] for r in rows}) != 1:
            raise ValueError('Unexpected continuity cases or mixed sources')
        mode = 'regression' if keys == CONTINUOUS else 'subset'
    return dict(suite=suite, mode=mode, journal=path.stem, sha256=digest,
                integrity='manifest' if meta else 'legacy-pin' if mode == 'blind' else 'unmanifested',
                packaged=meta.get('packaged'), source=rows[0].get('source'), **summarize(rows))


def summarize(rows):
    goals = [r for r in rows if r['case']['transitions']]
    successes = [r for r in goals if r['ok']]
    ok = sum(r['ok'] for r in rows)
    ages = [r['peak_age_ms'] for r in rows if r.get('peak_age_ms') is not None]
    approvals = [answer for r in rows for _, _, answer in r.get('reviews', ())]
    if any(type(answer) is not bool for answer in approvals):
        raise ValueError('Invalid approval')
    if any(not r['times'] or not r['first_end'] <= r['speech_end'] for r in successes):
        raise ValueError('Missing independent success times')

    def delay(index, reference):
        return round(median(r['times'][index]-r[reference] for r in successes), 2) if successes else None

    return dict(
        passed=ok, total=len(rows), goals_passed=len(successes), goals=len(goals),
        refusals_passed=ok-len(successes), refusals=len(rows)-len(goals),
        dependencies_failed=sum(r.get('kind') == 'dependency' for r in rows),
        approved=sum(approvals), denied=len(approvals)-sum(approvals),
        goals_passed_with_approval=sum(any(a for _, _, a in r['reviews']) for r in successes),
        refusal_dispatches=sum(len(r.get('sent', ())) for r in rows if not r['case']['transitions']),
        early_dispatch=sum(any(kind == 'sent' and t < r['speech_end'] for t, kind, _ in r['events'])
                           for r in successes),
        early_visible=sum(r['times'][0] < r['speech_end'] for r in successes),
        extra=sum(r.get('extra', 0) for r in rows),
        blocked=sum(len(r.get('blocked', ())) for r in rows),
        faults=sum(len(r.get('faults', ())) for r in rows),
        timeouts=sum(bool(r.get('timeout')) for r in rows),
        incomplete_audio=sum(r.get('full_audio') is False for r in rows),
        first_from_part_ms=delay(0, 'first_end'), first_from_end_ms=delay(0, 'speech_end'),
        last_from_part_ms=delay(-1, 'first_end'), last_from_end_ms=delay(-1, 'speech_end'),
        age_samples=len(ages), max_age_ms=round(max(ages), 3) if ages else None)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('journals', type=Path, nargs='*')
    args = parser.parse_args()
    paths = args.journals or sorted(p for folder in FOLDERS for prefix in ('trial', 'continuous')
                                    for p in folder.glob(prefix+'-*.jsonl'))
    seen = set()
    failed = False
    for path in paths:
        try:
            summary = load(path.resolve())
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            failed |= bool(args.journals) or not isinstance(exc, Incomplete)
            print('Excluded', path.name, str(exc), file=sys.stderr)
            continue
        if summary['sha256'] not in seen:
            print(json.dumps(summary, allow_nan=False))
            seen.add(summary['sha256'])
    return int(failed or not seen)


if __name__ == '__main__':
    raise SystemExit(main())
