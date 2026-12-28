"""Audit one-take synthetic acceptance receipts without importing the application."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
ORIGINAL = EVIDENCE / 'trial-1798447900681267100.jsonl'
SEAL = '99f48b8c33722fe6f6b5db1130d4e00f5d2e1a9949110076452e8c94d6c4341a'
RELEASE = 'd258ccde710b38a3bc15d1e88f37ca5d4a7698754d17385b085a608776346de4'
RECEIPTS = '0f1152684316f4f730aa4901deec9250c2630bb3d9b5441e6c9a7ee71a98953e'


def check(path, expected):
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected checksum for {path.name}')


def verify(path, inventory=None):
    seal = EVIDENCE/'reservation.txt'
    check(seal, SEAL)
    if path.resolve() == ORIGINAL:
        archive = EVIDENCE/'digests.txt'
        check(archive, RECEIPTS)
        for line in archive.read_text('ascii').splitlines():
            checksum, file = line.split('  ')
            check(EVIDENCE/file, checksum)
    meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
    check(path, meta['sha256'])
    if inventory:
        check(inventory, RELEASE)
        package = json.loads(inventory.read_bytes())
        if package['version'] != '0.2.10' or any(
                package['files']['src/'+name] != digest for name, digest in meta['source'].items()):
            raise ValueError('Different installed runtime')
    if not (meta['complete'] and meta['packaged'] and meta['native'] and meta['wts']
            and meta['test_executable'] == 'Imperio.exe' and meta['activation'] == 'tap/hold'):
        raise ValueError('Incomplete series or different host')
    sealed = {}
    for line in seal.read_text('ascii').splitlines():
        if '.py ' not in line:
            continue
        file, checksum = line.split()
        name = file.split('\\')[-1]
        sealed[name] = checksum
        if file == name:
            check(HERE/file, checksum)
    if sealed != meta['harness']:
        raise ValueError('Different test harness')
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    if [r['case']['key'] for r in rows] != meta['cases'] or len(rows) != 20:
        raise ValueError('Unexpected trial order')
    finished = {}
    for row in rows:
        prior = row['case']['follows']
        if prior:
            previous = finished[prior]
            if not previous['ok']:
                if (row.get('kind') != 'dependency' or row['blocked_by'] != prior or row['ok']
                        or row.get('events') or row.get('route') or row.get('frames')):
                    raise ValueError('Unmet dependency')
                continue
            if row['before'] != previous['after'] or row['seed'] != previous['seed']:
                raise ValueError('Scene changed between consecutive gestures')
        finished[row['case']['key']] = row
        utterance, = row['clip_info']
        if not (utterance['chunks'] == 1 and row['one_take'] and not row['case']['gap']
                and row['speech_end'] == row['first_end'] == utterance['duration_ms']):
            raise ValueError('Unexpected speech boundary')
        if not row['ok']:
            continue
        expected = row['case']['transitions']
        if not (row['full_audio'] and len(set(row['frames'])) == 1 and row['peak_age_ms'] <= 850
                and row['verified'] and row['deliberate'] and expected == row['route']
                and len(expected) == len(row['sent']) == len(row['checks']) == row['attempt_count']
                and not (row['extra'] or row['faults'] or row['blocked'] or row['timeout'])):
            raise ValueError('Missing successful trial evidence')
        approvals = len(expected) if row['browser'] == 'Qt' else 0
        if not (len(row['attempted']) == len(row['reviews']) == approvals
                and all(sent for _, _, sent in row['reviews'])):
            raise ValueError('Unexpected approval')
        if row.get('one_pixel'):
            end = row['after']
            if not (end['percent'] == 100 and end['last_visible']
                    and abs(end['max_y'] - end['y']) == 1):
                raise ValueError('Insufficient bottom evidence')
        if 'fact' in expected:
            if not (row['returned_sentence'] and row['answer_source'] and row['stable']
                    and row['after']['fact'] and row['after']['text_visible'] and not row['before']['fact']
                    and row['overlay'][-1][0] >= 900 and all(row['overlay'][-1][1:])):
                raise ValueError('Insufficient reading evidence')
    if meta['passed'] != all(row['ok'] for row in rows):
        raise ValueError('Inconsistent overall result')
    by_key = {r['case']['key']: r for r in rows}
    for key in ('pcm_sha256', 'seed', 'clip_info'):
        if by_key['b154'][key] != by_key['b160'][key]:
            raise ValueError('Matched pair differs in ' + key)
    if by_key['b154']['before']['order'] != by_key['b160']['before']['order']:
        raise ValueError('Different starting layouts')
    return rows


def summary(rows):
    groups = {
        'Combined': rows,
        'Positive tasks': [r for r in rows if r['case']['transitions']],
        'Deliberate refusals': [r for r in rows if not r['case']['transitions']],
        'Multiple transitions': [r for r in rows if len(r['case']['transitions']) > 1],
        'Corrected requests': [r for r in rows if r['case']['key'] in ('b155', 'q168')],
        'Follow-up': [r for r in rows if r['case']['follows']],
        'Reading': [r for r in rows if 'fact' in r['case']['transitions']],
        'Short pauses': [r for r in rows if r['clip_info'][0]['longest_quiet_ms'] <= 300],
    }
    for key in ('Chrome', 'Qt'):
        groups[key] = [r for r in rows if r['browser'] == key]
    for key in ('tap', 'hold'):
        groups[key] = [r for r in rows if r['activation'] == key]
    for group, records in groups.items():
        print(group, sum(r['ok'] for r in records), '/', len(records))
    print('Not run due to dependency', [r['case']['key'] for r in rows if 'blocked_by' in r])
    rows = [r for r in rows if 'blocked_by' not in r]
    print('Event times relative to the end of spoken audio in ms')
    for r in rows:
        end = r['speech_end']
        answer = r['answer_visible_ms']
        changes = [round(s-end) for s in r['times']]
        print(r['case']['key'], r['activation'], 'pass' if r['ok'] else 'fail',
              'quiet', r['clip_info'][0]['longest_quiet_ms'], 'observed', r['route'],
              'ms', changes, 'answer', None if answer is None else round(answer-end))
    passed = [r for r in groups['Positive tasks'] if r['ok']]
    if passed:
        print('Successful median first and last observed effects after speech',
              *[round(median(r['times'][i]-r['speech_end'] for r in passed), 1) for i in (0,-1)])
        print('Successful median first effect from activation', round(median(r['times'][0] for r in passed), 1))
        print('Successful early', sum(r['early'] for r in passed))
    for field in ('one_pixel', 'attempted', 'reviews', 'blocked', 'faults', 'extra', 'timeout', 'early'):
        print(field, [r['case']['key'] for r in rows if r.get(field)])
    for field in ('plan', 'sent'):
        print(field, 'before end', [r['case']['key'] for r in rows if any(
            name == field and t < r['speech_end'] for t, name, data in r['events'])])
    print('Reviews before speech end', [
        r['case']['key'] for r in rows if any(t < r['speech_end'] for t, _, _ in r['reviews'])])
    print('Assisted completions', sum(bool(r['ok'] and r['reviews']) for r in rows))
    print('Native operation attempts', sum(r['attempt_count'] or 0 for r in rows))
    print('Audio incomplete', [r['case']['key'] for r in rows if not r['full_audio']])
    print('Frames expected, produced, consumed', [sum(r['frames'][i] for r in rows) for i in range(3)])
    print('Max age and producer lag', *(round(max(r[field] for r in rows), 1)
          for field in ('peak_age_ms', 'peak_lag_ms')))
    releases = [r['release_ms']-r['speech_end'] for r in rows if r['release_ms'] is not None]
    if not releases:
        return
    print('First and last release after speech', round(min(releases), 1), round(max(releases), 1))


if __name__ == '__main__':
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINAL
    inventory = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    summary(verify(source.resolve(strict=True), inventory))
