"""Recount already published Qt observations. No application imports or reserved files."""
from collections import Counter
import json
from pathlib import Path
import re

BENCH = Path(__file__).resolve().parents[1]
SERIES = ('lantern', 'gale', 'ripple', 'cirrus', 'drift')

# Lantern's public narrative and event ledger suffice for this subset.
# Leave speech agreement unknown wherever the narrative is silent.
LANTERN = {
    'q912': ('single', 'no words', ()),
    'q914': ('visible row', 'unknown', ('select',)),
    'q917': ('reveal then row', 'same', ('press', 'select')),
    'q919': ('withdrawal', 'unknown', ()),
    'q921': ('correction', 'same', ('check',)),
    'q924': ('two settings', 'unknown', ('uncheck', 'check')),
    'q927': ('single', 'different', ('uncheck',)),
    'q929': ('single', 'unknown', ('check',)),
}


def tokens(words):
    return re.findall(r'[^\W_]+', words.lower().replace('ё', 'е'))


def goal(task, words):
    key, _, group, utterance, route = task[:5]
    same = 'same' if tokens(utterance) == tokens(words) else 'different'
    if not route:
        assert group == 'withdraw'
        return 'withdrawal', same, ()
    if route[0] == 'legend+':
        assert len(route) == 2
        return 'reveal then row', same, ('press', 'select')
    if not route[0].endswith(('+', '-')):
        assert len(route) == 1
        return 'visible row', same, ('select',)
    if len(route) == 2:
        kind = 'two settings'
    else:
        assert len(route) == 1
        # Cirrus records a replacement in the general toggle group.
        kind = 'correction' if group == 'repair' or key == 'q2121' else 'single'
    return kind, same, tuple({'+': 'check', '-': 'uncheck'}[x[-1]] for x in route)


def observations():
    for version, series in enumerate(SERIES, 25):
        root = BENCH / (series + '_holdout')
        tasks = {}
        if series != 'lantern':
            released = json.loads((root / 'deck.json').read_bytes())
            tasks = {q[0]: q for q in released['requests'] if q[0].startswith('q')}
        seen = set()
        for line in (root / 'evidence/trial/receipts.jsonl').read_bytes().splitlines():
            row = json.loads(line)
            key = row['key']
            if not key.startswith('q'):
                continue
            assert key not in seen and row['full_audio']
            seen.add(key)
            finals = [(t, data[0]) for t, name, data in row['events'] if name == 'speech' and data[1]]
            speech_time, words = finals[-1] if finals else (None, '')
            kind, speech, want = LANTERN[key] if series == 'lantern' else goal(tasks[key], words)
            plans = [(t, tuple(data)) for t, name, data in row['events'] if name == 'plan']
            when, plan = plans[-1] if plans else (None, ())
            if kind == 'withdrawal':
                assert not row['sent'] and not row['reviews']
                stage = 'scored refusal' if row['ok'] else 'uncredited refusal'
            elif row['ok']:
                assert row['reviews'] and all(entry[2] for entry in row['reviews'])
                stage = 'completed'
            elif not words:
                stage = 'no final speech'
            elif when is None or when < speech_time:
                stage = 'no later plan event'
            elif not plan or plan == ('wait',):
                stage = 'empty or wait'
            elif plan != want:
                stage = 'different tool sequence'
            elif row['sent']:
                stage = 'partial dispatch'
            elif row['reviews']:
                stage = 'review declined'
            else:
                stage = 'matching tools, no review'
            yield version, key, kind, speech, stage, plan
        assert seen == (set(LANTERN) if series == 'lantern' else set(tasks))


def main():
    rows = list(observations())
    positive = [row for row in rows if row[2] != 'withdrawal']
    assert len(rows) == 33 and len(positive) == 28
    for column, group in ((0, rows), (2, rows), (3, positive), (4, positive)):
        for label in sorted({r[column] for r in group}):
            part = [r for r in group if r[column] == label]
            approved = sum(r[4] in ('completed', 'scored refusal') for r in part)
            print(f'{label!s:26} {approved:2}/{len(part):2}  ' + ' '.join(r[1] for r in part))
        print()
    print('Positive requests since .27')
    print(Counter((r[3], r[4]) for r in positive if r[0] >= 27))
    for _, key, _, _, stage, plan in positive:
        if stage == 'different tool sequence':
            print(key, ' '.join(plan))


if __name__ == '__main__':
    main()
