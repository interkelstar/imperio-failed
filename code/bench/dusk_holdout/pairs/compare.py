"""Pair the two Dusk journals offline without changing the registered judge."""
from pathlib import Path
from statistics import median
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from review import digest, require, verify


SEAL = '92c3e7d98f84fa505b275278aa07b7fad0b267d6d3697972988f15df6a5cad2c'
RUNS = (
    ('1798470884834026700',
     '0a49138deee3e0c4aae39f78902846f037b3bf84faf04aad4dad787ae55e2f1f',
     '65cacf3b26568372bbcc65e76c226c3a2480c61f85af9bc91ad49fe8fa23cfb2',
     'e832db4cbfea38581cfe5dee820cf55df0fdd80539b913acf286b8c803392256'),
    ('1798472444363612100',
     '4a43a6db2da4f1c59d33a0fc9d443fee221542d3aaaf1a9b4dde582d705c2eea',
     'ecbf9b0e94c2897135ac709d41a085b53dc6b993f4159315c494e8e17e2ae01e',
     '7f8173829391cbb5e0ab8a7f56454a8796e91484335a5d6c258f9fa249d9bfdc'),
)


def load(run, inventory):
    stamp, journal, manifest, release = run
    log = ROOT / 'evidence' / f'trial-{stamp}.jsonl'
    require(digest(log) == journal and digest(log.with_suffix('.manifest.json')) == manifest,
            'Unexpected archive')
    if inventory is not None:
        require(digest(inventory) == release, 'Unexpected release inventory')
    return verify(log, SEAL, inventory)


def sealed(row):
    return [data[0] for _, event, data in row['events'] if event == 'speech' and data[1]]


def compare(old, new):
    deltas = []
    for a, b in zip(old, new, strict=True):
        key = a['case']['key']
        for field in ('case', 'browser', 'seed', 'activation', 'clip_info', 'one_take',
                      'pcm_sha256', 'first_end', 'speech_end', 'frames'):
            require(a[field] == b[field], f'{key} changed {field}')
        require(a['full_audio'] and b['full_audio'], key + ' partial playback')
        before = {k for k in a['before'] if a['before'][k] != b['before'][k]}
        if before:
            print(key, 'initial observation differences',
                  {k: (a['before'][k], b['before'][k]) for k in sorted(before)})
        require(a['before']['order'] == b['before']['order'], key + ' changed tab order')
        if not sealed(a) or sealed(a) != sealed(b):
            print(key, 'different or missing sealed speech')
        for field in ('sent', 'attempt_count', 'checks', 'route', 'after', 'outcome', 'message', 'ok'):
            if a[field] != b[field]:
                print(key, 'changed', field)
        if a['ok'] and b['ok'] and a['case']['transitions']:
            delta = b['first_visible_ms']-a['first_visible_ms']
            deltas.append(delta)
            print(key, 'paired first effect change in ms', round(delta, 2))
    print('Matched complete audio pairs', len(old))
    print('Median paired change in ms', round(median(deltas), 2), 'n', len(deltas))
    for version, rows in zip(('0.2.16', '0.2.17'), (old, new)):
        print(version, 'successes', sum(r['ok'] for r in rows),
              'attempts', sum(r['attempt_count'] for r in rows),
              'early plans or dispatches', [r['case']['key'] for r in rows if any(
                  t < r['speech_end'] and event in ('plan', 'sent') for t, event, data in r['events'])])


if __name__ == '__main__':
    if len(sys.argv) not in (1, 3):
        raise SystemExit('Supply either no inventories or both in version order')
    inputs = list(map(Path, sys.argv[1:])) or [None, None]
    compare(*(load(run, path) for run, path in zip(RUNS, inputs, strict=True)))
