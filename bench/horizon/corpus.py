"""Read only disclosed synthetic transcripts. Labels stay outside the predictor."""
import ast
from dataclasses import dataclass
import json
from pathlib import Path

from replay import read

HERE = Path(__file__).resolve().parent
HELD = '59469ff1803ee513383a44fe25ce04ae49809eabcf6da8072e01c893e76c9f68'


@dataclass(frozen=True)
class Update:
    text: str
    formed: int
    scope: tuple = (0, 0)
    onset: float = 0.
    until: float = 0.
    sealed: bool = False


@dataclass(frozen=True)
class Case:
    key: str
    group: str
    kind: str
    titles: tuple
    active: int
    frames: tuple
    expected: int | None
    linked: int | None
    revoke: int | None = None
    ui: float = 0.


def examples():
    # The slash separates the first sufficient continuation and further detail.
    data = (HERE / 'pairs.txt').read_text(encoding='utf8')
    for line in data.splitlines():
        fold, visit, linked, reject, other, indirect = line.split('|')
        early, tail = linked.split('/')
        assert fold in ('train', 'cal') and all((visit, early, tail, reject, other, indirect))
        yield fold, visit, early, early + ' ' + tail, reject, other, indirect


def study():
    data = read('bench/batched/witness_phrases.py',
                '591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a')
    labels = ast.literal_eval(ast.parse(data).body[0].value)
    records = [json.loads(line) for line in read(
        'bench/batched/evidence/dry-witness.jsonl',
        '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8').splitlines()]
    clocks = {r['index']: r['boundary'] - r['start'] for r in records if r['group'] == 'calibration'}
    for r in records:
        if r['group'] != 'trial':
            continue
        i = r['index']
        kind, first, _, _, names, active, expected = labels[i]
        order = r['order']
        assert sorted(order) == list(range(len(names)))
        frames = tuple(Update(f['words'], f['formed'] or 0, (f['epoch'], f['turn']), f['onset'],
                              min(r['end'], r['release'], f.get('revised', r['end'])), f['sealed'])
                       for f in r['records'])
        # The old study marks the first source, without an annotated relation.
        # Measure a continuation only after at least one additional word.
        target = order.index(expected) if kind == 'continue' else None
        yield Case(f"{r['mode']}-{i}", r['mode'], kind, tuple(names[j] for j in order),
                   order.index(active), frames, target, len(first.split())+1, ui=clocks[i])


def held():
    data = read('bench/horizon/held/held.jsonl', HELD)
    keys = set()
    for line in data.splitlines():
        row = json.loads(line)
        key = row['id']
        assert key not in keys
        keys.add(key)
        titles = tuple(row['titles'])
        active = row['active']
        assert 0 <= active < len(titles)
        words = (row['opening'] + ' ' + row['tail']).split()
        # One complete word at a time. No synthetic millisecond clock.
        frames = []
        for n in range(1, len(words)+1):
            text = ' '.join(words[:n])
            frames.append(Update(text, len(text), sealed=n == len(words)))
        kind, expected = row['kind'], row['expected']
        linked, revoke = row['linked'], row['revoke']
        assert kind in ('continue', 'withdraw', 'replace', 'quoted', 'other', 'missing', 'late')
        assert (expected is not None) == (kind == 'continue')
        if expected is not None:
            assert 0 <= expected < len(titles) and expected != active
        if kind in ('continue', 'late'):
            assert 1 <= linked <= len(words)
        if kind == 'late':
            assert linked < revoke <= len(words)
        yield Case(key, row['group'], kind, titles, active, tuple(frames), expected, linked, revoke)
    assert len(keys) == 84
