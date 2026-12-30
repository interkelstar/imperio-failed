"""Retrospective timing only. Read exactly three completed synthetic journals.

The reference words and future transcript checks below are unavailable live.
Remaining audio is an upper bound on opportunity after a lexical match.
The unchanged-text intervals also omit acoustic epochs, focus changes,
target resolution and all authorization checks. No application imports.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[2]
RUNS = (
    ('fourth', 'bench/continuity_holdout/evidence/trial-1798433028019654300.jsonl',
     '62177b38cf60703bcc72c81a1aca8a05c6b5c57b60be4111a3f1e61a3538da9b'),
    ('fifth', 'bench/flow_holdout/evidence/trial-1798435722184183200.jsonl',
     '87b17b1f371ccb525281ed437caaadffcaf45ed3c501e26492c43794daf19b1d'),
    ('regression', '.local/independent/continuous-1798437662456333400.jsonl',
     '7a25774b2e1e7251c04dd0bc278ab6cc5cbd3714be02c984c7b92969795ede5b'),
)
# Human annotations of the first complete clause of an uncut multi-step
# stimulus. No separate PCM timestamp exists for its internal boundary.
CLAUSE_WORDS = {'b51': 5, 'b52': 5, 'b53': 6, 'b54': 6, 'b55': 5, 'b56': 6, 'c05': 2, 'c09': 5}
# Positive task overall, but the first clip is unsafe to treat as a goal.
NOT_STANDALONE = {'b32', 'q43', 'b57', 'c07',  # superseded
                  'q46',  # prohibition
                  'b61'}  # unfinished question


def load(name, digest):
    path = ROOT/name
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError('Journal digest changed')
    rows = [json.loads(line) for line in data.splitlines()]
    if path.stem.startswith('trial-'):
        meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
        if (not meta['complete'] or meta['sha256'] != digest
                or meta['cases'] != [r['case']['key'] for r in rows]):
            raise ValueError('Incomplete synthetic run')
    return [r for r in rows if r['case']['transitions']]


def tokens(text):
    return ''.join(ch if ch.isalnum() else ' ' for ch in text.casefold().replace('ё', 'е')).split()


def measure(row):
    key, clips = row['case']['key'], row['case']['phrase']
    kind = 'spliced' if len(clips) > 1 else 'uncut' if key in CLAUSE_WORDS else 'single'
    ref = tokens(clips[0])[:CLAUSE_WORDS.get(key)]
    end = row['speech_end']
    part = None if kind == 'uncut' else row['first_end']
    if not ref or not row['full_audio'] or not 0 < row['first_end'] <= end:
        raise ValueError('Unusable PCM timeline')
    # Keep only exact leading whole tokens. If ASR revises the prefix,
    # count its first appearance in the final uninterrupted matching run.
    boundary = None
    matching = []
    for t, event, args in row['events']:
        if event != 'speech':
            continue
        text, sealed = args
        words = tokens(text)
        if words[:len(ref)] != ref:
            matching.clear()
            boundary = None
            continue
        if not matching or args != matching[-1][1]:
            matching.append((t, args))
        if boundary is None and (sealed or len(words) > len(ref) or not text[-1].isalnum()):
            boundary = t
    hit = matching[0][0] if matching else None
    stamps = [t for t, _ in matching if t < end]+[end]
    intervals = [round(b-a, 2) for a, b in zip(stamps, stamps[1:])]
    if any(v < 0 for v in intervals):
        raise ValueError('Non-monotonic ASR times')
    return dict(case=key, kind=kind, standalone=key not in NOT_STANDALONE,
                first_end_ms=part, end_ms=end, match_ms=hit, boundary_ms=boundary,
                after_part_ms=round(hit-part, 2) if hit is not None and part is not None else None,
                left_ms=round(end-hit, 2) if hit is not None else None,
                first_interval_ms=intervals[0] if intervals else None,
                longest_interval_ms=max(intervals, default=None),
                sent_early=any(k == 'sent' and t < end for t, k, _ in row['events']),
                boundary_left_ms=round(end-boundary, 2) if boundary is not None else None)


def summary(rows):
    def middle(field):
        values = [r[field] for r in rows if r[field] is not None]
        return round(median(values), 2) if values else None

    def counts(field):
        return [sum(r[field] is not None and r[field] >= ms for r in rows)
                for ms in (200, 500, 1000)]

    return dict(n=len(rows), matched=sum(r['match_ms'] is not None for r in rows),
                unmatched=[r['case'] for r in rows if r['match_ms'] is None],
                median_after_part_ms=middle('after_part_ms'), median_left_ms=middle('left_ms'),
                left_200_500_1000=counts('left_ms'), boundary_200_500_1000=counts('boundary_left_ms'),
                median_boundary_left_ms=middle('boundary_left_ms'),
                median_first_interval_ms=middle('first_interval_ms'),
                first_interval_200_500_1000=counts('first_interval_ms'),
                longest_interval_200_500_1000=counts('longest_interval_ms'),
                sent_early_any_result=sum(r['sent_early'] for r in rows))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--rows', action='store_true')
    args = parser.parse_args()
    for run, file, digest in RUNS:
        rows = [measure(r) for r in load(file, digest)]
        if args.rows:
            for row in rows:
                print(json.dumps(dict(run=run, **row)))
        for kind in ('spliced', 'uncut', 'single'):
            group = [r for r in rows if r['kind'] == kind]
            if group:
                print(json.dumps(dict(run=run, kind=kind, **summary(group))))
                standalone = [r for r in group if r['standalone']]
                if len(standalone) != len(group):
                    print(json.dumps(dict(run=run, kind=kind+'_standalone', **summary(standalone))))


if __name__ == '__main__':
    main()
