"""Historical timing for a revision classifier preserving a proposed visit.

No input, model, UI access or app imports. All branch labels and clocks
come from previously disclosed synthetic dry runs. No future label is
available to an actual planner. The comparison deliberately assumes perfect
recognition of intent and perfect vetoes after a branch is distinguishable.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import statistics

HERE = Path(__file__).parent


def read(name, digest):
    data = (HERE / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected study input {name}')
    return data.decode('utf-8-sig')


def letters(text):
    return ''.join(c for c in text.casefold() if c.isalnum())


def distinguish(case, group):
    """First published lexical prefix absent from other final readings."""
    competitors = [letters(row['records'][-1]['words']) for row in group if row != case]
    assert len(competitors) >= 2
    for row in case['records']:
        now = letters(row['words'])
        if (row['onset'] >= case['correction'] and now
                and all(not other.startswith(now) for other in competitors)):
            return row['onset']
    raise ValueError('Indistinguishable text')


def ceiling(case, start, ui, cost, require_tool):
    """Best possible surviving window, without reusing a stale authorization."""
    hints = []
    end = min(case['end'], case['release'])
    spare = []
    for row in case['records']:
        if row['sealed'] or row['onset'] >= end:
            break
        for time, tools in row.get('event', {}).get('progress', []):
            if tools and tools[0] == 'tab' and time < end:
                hints.append(time)
        if row['onset'] < start or (require_tool and not hints):
            continue
        # Even a late type with no target ID gets a free correct binding.
        # Allow the hint indefinitely, require a fresh exact check each time.
        ready = max(row['onset'], min(hints) if require_tool else 0)
        spare.append(min(end, row['revised']) - ready - cost - ui)
    return bool(hints), max(spare, default=None)


def main():
    dataset = read('witness_phrases.py', '591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a')
    rows = ast.literal_eval(ast.parse(dataset).body[0].value)
    records = [json.loads(line) for line in read(
        'evidence/dry-witness.jsonl', '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8').splitlines()]
    clocks = {r['index']: r['boundary'] - r['start'] for r in records if r['group'] == 'calibration'}
    assert len(rows) == len(clocks) == 16 and min(clocks.values()) > 0
    for mode in ('one', 'seven'):
        runs = [r for r in records if r['group'] == 'trial' and r['mode'] == mode]
        assert sorted(r['index'] for r in runs) == list(range(16))
        delays = []
        for case in sorted(runs, key=lambda x: x['index']):
            index = case['index']
            group = [r for r in runs if r['first'] == case['first']]
            if len(group) < 3:
                assert rows[index][0] == 'quoted'
                continue
            assert len({tuple(r['order']) for r in group}) == 1
            start = distinguish(case, group)
            delay = start - case['correction']
            delays.append(delay)
            columns = {}
            for cost in (0, 25, 100):
                for flag in (True, False):
                    hint, margin = ceiling(case, start, clocks[index], cost, flag)
                    columns[('hint_' if flag else 'ideal_') + str(cost)] = (
                        round(margin, 2) if margin is not None else None)
            print(json.dumps(dict(mode=mode, index=index, outcome=rows[index][0], gap=rows[index][3],
                                  branch_ms=round(delay, 2), hint=hint, **columns)))
        print(json.dumps(dict(mode=mode, samples=len(delays), median=statistics.median(delays),
                              minimum=min(delays), maximum=max(delays))))


if __name__ == '__main__':
    main()
