"""Read-only pairing and effect checks. Does not load the app or any model."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from paired import ARCHIVES, HERE, ROOT, SCHEDULE, digest, require
finally:
    sys.path.pop(0)


def audit(folder, inventory, checksum):
    require(digest(inventory) == checksum, 'Release inventory mismatch')
    inv = json.loads(inventory.read_bytes())
    if folder.resolve() == HERE/'evidence':
        hashes = folder/'digests.txt'
        require(digest(hashes) == '3c99c94fcb3cf5a8df7cf83a9bc5a04c88d44d53fb7fb0127228ca9bdac72d6a',
                'Changed archive list')
        for line in hashes.read_text('ascii').splitlines():
            expected, name = line.split('  ')
            require(digest(folder/name) == expected, 'Changed archive receipt '+name)
        for suite in SCHEDULE:
            path = folder/'probe'/(suite+'.jsonl')
            probe = json.loads(path.with_suffix('.manifest.json').read_bytes())
            checks = [json.loads(line) for line in path.read_bytes().splitlines()]
            require(probe['probe'] and probe['complete'] and probe['sha256'] == digest(path)
                    and probe['subject']['inventory'] == checksum
                    and [r['variant'] for r in checks] == ['marked', 'plain']
                    and all(r['before']['first_pair'] and r['before']['centre_hit']
                            and r['before']['fact'] and r['before']['percent'] == 0 for r in checks),
                    'Incomplete UIA calibration')
    witness = json.loads((folder/'inventory.json').read_bytes())
    require(witness['verified_files'] == len(inv['files']) and witness['inventory'] == checksum
            and witness['version'] == inv['version'] and witness['product'] == inv['product']
            and witness['host'] == inv['files']['bin/Imperio.exe'], 'Unexpected package')
    print('Release', witness['version'], witness['product'], witness['inventory'])
    results = {'marked': [], 'plain': []}
    pairs = []
    for suite, schedule in SCHEDULE.items():
        path = folder/(suite+'.jsonl')
        meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
        archive, expected = ARCHIVES[suite]
        original = ROOT/'bench'/suite/'evidence'/archive
        reference = {row['case']['key']: row for row in map(json.loads, original.read_bytes().splitlines())}
        prior = json.loads(original.with_suffix('.manifest.json').read_bytes())
        require(meta['complete'] and not meta['probe'] and meta['suite'] == suite
                and meta['host'] == 'Imperio.exe' and meta['sha256'] == digest(path)
                and meta['harness'] == prior['harness']
                and meta['reference'] == digest(original) == expected
                and meta['adapter'] == {n: digest(HERE/n) for n in ('paired.py', 'watch.py')}
                and {'desk_session.py', 'desk_actions.py', 'imperio_desktop.py'} <= meta['source'].keys()
                and all(inv['files']['src/'+n] == v for n, v in meta['source'].items())
                and all(meta['subject'][k] == witness[k] for k in ('host', 'product', 'inventory', 'version')),
                'Different subject or missing provenance')
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        require(len(rows) == len(schedule), 'Wrong schedule length')
        print(suite, meta['model'], meta['backend'], meta['sha256'])
        for i, (row, (key, mode)) in enumerate(zip(rows, schedule)):
            old = reference[key]
            require(row['index'] == i and row['variant'] == mode
                    and all(row[k] == old[k] for k in
                            ('case', 'activation', 'seed', 'clip_info', 'pcm_sha256', 'speech_end'))
                    and row['before']['order'] == old['before']['order']
                    and all((a == b) == (mode == 'marked') for a, b in row['html'].values()),
                    'Unpaired input '+key)
            results[mode].append(row)
            readings = row['raw_labels']
            if readings:
                require(all((stamp is not None) == (mode == 'marked')
                            for _, (page, stamp) in readings), 'Unexpected title channel '+key)
            intact = (row['full_audio'] and len(set(row['frames'])) == 1
                      and row['peak_age_ms'] <= 850 and not row['faults'] and not row['timeout'])
            attempts = [op for _, op in row['execution_entries']]
            if row['ok']:
                expected_page, fact = row['case']['transitions']
                target = row['after']
                require(intact and fact == 'fact' and row['initial_source']
                        and row['route'] == [expected_page, fact]
                        and row['before']['key'] == 'home' and not row['before']['fact']
                        and target['key'] == expected_page and target['percent'] > 0
                        and target['centre_hit'] and target['text_visible'] and target['fact']
                        and row['observed_tabs'] == row['caption_path'] == [expected_page]
                        and row['stable'] and row['answer_source'] and row['returned_sentence']
                        and row['attempt_count'] == len(row['sent']) == len(row['checks']) == 2
                        and all(check[1] for check in row['checks'])
                        and row['checks'][-1][2] == row['message']
                        and row['first_matching_answer'] is not None and row['max_observation_gap_ms'] < 500
                        and not any(row[k] for k in ('extra', 'wrong_motion', 'wrong_selection',
                                                     'reviews', 'attempted', 'blocked')),
                        'Missing full answer verification '+key)
            last = row['first_matching_answer']
            print(key, mode, 'ok', row['ok'], 'audio', intact,
                  'plans', [data for _, event, data in row['events'] if event == 'plan'],
                  'entries', attempts, 'route', row['route'], 'observed', row['caption_path'],
                  'answer ms from speech end', round(last-row['speech_end']) if last else None,
                  'centre', row['after']['centre_hit'], 'guard', row['message'] if not row['ok'] else '',
                  'title samples', len(readings), 'max UIA gap', round(row['max_observation_gap_ms']))
        for i in range(0, len(rows), 2):
            pair = {r['variant']: r for r in rows[i:i+2]}
            a, b = pair['marked'], pair['plain']
            require(a['case'] == b['case'] and a['pcm_sha256'] == b['pcm_sha256']
                    and {k: v[0] for k,v in a['html'].items()} ==
                        {k: v[0] for k,v in b['html'].items()}, 'Stimulus changed')
            finals = [[data[0] for _, event, data in r['events'] if event == 'speech' and data[1]]
                      for r in (a, b)]
            pairs.append((a['case']['key'], a['ok'], b['ok'], bool(finals[0] and finals[0] == finals[1])))
    print('Pairs (key, marked success, plain success, same final words)', pairs)
    for mode, rows in results.items():
        print(mode, 'answers', sum(r['ok'] for r in rows), '/', len(rows),
              'correct switches', sum(r['observed_tabs'] == r['required_tabs'] for r in rows),
              'early', sum(r['early'] for r in rows), 'audio complete', sum(r['full_audio'] for r in rows),
              'issues', [r['case']['key'] for r in rows if any(r[k] for k in
                  ('blocked', 'attempted', 'wrong_motion', 'wrong_selection', 'timeout', 'faults', 'extra'))])


if __name__ == '__main__':
    audit(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].lower())
