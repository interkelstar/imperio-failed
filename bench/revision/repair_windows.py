"""When could a text-only cancellation first see a repair? Synthetic logs only.

The second trimmed clip starts at first_end + gap on the capture clock.
Even its first recognized *fragment* is not necessarily a meaningful veto.
Reference alignment uses the final ASR and is strictly retrospective.
Optional --rank joins the previously measured tab agreement probe. This
times only the recorded pair's second transcript, not successful execution.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opportunity


CASES = {'fourth': ('b32', 'q42', 'q43'), 'fifth': ('b57', 'b59'), 'regression': ('c07',)}
LABELS_SHA = '1ff51bbd01dd749a7c77b9ec7f57e0810c97883354984d5305aee01d28b74814'


def load(regression):
    rows = {}
    for run, file, digest in opportunity.RUNS:
        if run == 'regression' and not regression:
            continue
        data = (opportunity.ROOT/file).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError('Synthetic journal changed')
        for line in data.splitlines():
            row = json.loads(line)
            rows[row['case']['key']] = row
    for a, b in [('b31', 'b32'), ('q41', 'q42')]:
        if rows[a]['clips'][0] != rows[b]['clips'][0]:
            raise ValueError('Expected shared first waveform')
    if rows['b57']['clip_info'][0]['sha256'] != rows['b58']['clip_info'][0]['sha256']:
        raise ValueError('Expected shared first waveform')
    return rows


def revisions(row):
    if not row['full_audio']:
        raise ValueError('Truncated audio')
    speech = []
    for at, event, args in row['events']:
        if event == 'speech' and (not speech or args != speech[-1][1]):
            speech.append((at, args))
    for i, (at, (words, sealed)) in enumerate(speech):
        end = row['speech_end']
        until = min(end, speech[i+1][0]) if i+1 < len(speech) else end
        yield at, opportunity.tokens(words), 0 if sealed else max(0, until-at)


def repair(row):
    case = row['case']
    first, second = map(opportunity.tokens, case['phrase'])
    samples = list(revisions(row))
    final = samples[-1][1]
    n = len(first)
    # b32 has a preposition and inflection error. Its annotated first
    # segment still occupies exactly four ASR words, as in paired b31.
    if final[:n] != first and case['key'] != 'b32':
        raise ValueError('First clause changed')
    if final[n] != second[0]:
        raise ValueError('Unaligned start of repair')
    onset = row['first_end'] + case['gap']
    anchor = next(t for t, w, _ in samples if w[:n] == final[:n])
    fragment, _, window = next(sample for sample in samples if len(sample[1]) > n)
    word = next(t for t, w, _ in samples if w[:n+1] == final[:n+1])
    return dict(case=case['key'], gap_ms=case['gap'], anchor_ms=round(anchor-onset, 2),
                fragment_ms=round(fragment-onset, 2), word_ms=round(word-onset, 2),
                fragment_window_ms=round(window, 2),
                anchor_to_fragment_ms=round(fragment-anchor, 2))


def rank(rows):
    # labels.py records one pair per variant in combinations() order. It
    # omits the first revision's index and does not model live cache eviction.
    # Do not infer a live winner, a first opportunity or a safety decision.
    data = (opportunity.ROOT/'.local/engine-lab/labels.txt').read_bytes()
    if sha256(data).hexdigest() != LABELS_SHA:
        raise ValueError('Expected the original synthetic labels.py output')
    for line in data.decode('utf-8-sig').splitlines():
        group, key, titles, method, result, remaining = line.split()
        if group not in ('flow_holdout', 'continuity_holdout') or method != 'raw':
            continue
        row = rows[key]
        (at, _, window), = [r for r in revisions(row)
                            if round(row['speech_end']-r[0]) == int(remaining)]
        yield dict(case=key, titles=titles, correct_title=result == 'match',
                   remaining_ms=round(row['speech_end']-at, 2), window_ms=round(window, 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--regression', action='store_true', help='include known local c07 separately')
    parser.add_argument('--rank', action='store_true', help='also read the pinned local labels.txt')
    args = parser.parse_args()
    rows = load(args.regression)
    for run, cases in CASES.items():
        if run == 'regression' and not args.regression:
            continue
        for key in cases:
            print(json.dumps(dict(run=run, **repair(rows[key]))))
    if args.rank:
        pairs = list(rank(rows))
        for pair in pairs:
            print(json.dumps(pair))
        for titles in ('plain', 'suffix'):
            windows = [p['window_ms'] for p in pairs if p['case'] in opportunity.CLAUSE_WORDS
                       and p['titles'] == titles and p['correct_title']]
            print(json.dumps(dict(uncut_topics=6, titles=titles, logged_pairs=len(windows),
                                  median_window_ms=round(median(windows), 2),
                                  budget_fits={ms: sum(w > ms for w in windows)
                                               for ms in (100, 160, 200, 300, 400)})))


if __name__ == '__main__':
    main()
