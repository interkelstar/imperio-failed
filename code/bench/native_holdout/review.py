"""Audit synthetic evidence without opening a window, using a device or running a model."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
SEAL = '7dfdfc34ca6f5c7e30366a0184fb5fc0a70fe2a91b0afdfc7bf9e53dd3faa869'
BRIDGE = 'ce05dd6bd65980f40c2f5f537bdaf945cd31b6dafb23fb8d92e13a4404e90ac7'
ARCHIVE = '065339b6eff52d6e130db219f90cf59083ce6cb167d9adea6c3f504f90181bc8'
ORIGINAL = EVIDENCE / 'trial-1798442736925000000.jsonl'


def verify(path):
    reservation = (EVIDENCE / 'reservation.txt').read_bytes()
    if sha256(reservation).hexdigest() != SEAL:
        raise ValueError('Reservation changed')
    if path.resolve() == ORIGINAL:
        archive = (EVIDENCE / 'digests.txt').read_bytes()
        if sha256(archive).hexdigest() != ARCHIVE:
            raise ValueError('Evidence list changed')
        for line in archive.decode('ascii').splitlines():
            checksum, name = line.split('  ')
            if sha256((EVIDENCE / name).read_bytes()).hexdigest() != checksum:
                raise ValueError(f'Archived evidence changed in {name}')
    metadata = json.loads(path.with_suffix('.manifest.json').read_bytes())
    data = path.read_bytes()
    if not metadata['complete'] or sha256(data).hexdigest() != metadata['sha256']:
        raise ValueError('Incomplete series')
    if not (metadata['native'] and metadata['wts'] and metadata['packaged']
            and metadata['test_executable'] == 'Imperio.exe' and metadata['activation'] == 'tap'):
        raise ValueError('Wrong host')
    sealed = {line.split()[0].split('\\')[-1]: line.split()[-1]
              for line in reservation.decode().splitlines() if '.py ' in line}
    for name, checksum in {**sealed, 'bridge.py': BRIDGE}.items():
        if metadata['harness'][name] != checksum:
            raise ValueError(f'Unexpected file digest in {name}')
        if name in ('route.py', 'briefs.py', 'score.py', 'sky.py', 'sound.py', 'bridge.py') and (
                sha256((HERE / name).read_bytes()).hexdigest() != checksum):
            raise ValueError(f'Archived source differs in {name}')
    rows = [json.loads(line) for line in data.splitlines()]
    if [r['case']['key'] for r in rows] != metadata['cases'] or len(rows) != 15:
        raise ValueError('Task order changed')
    for row in rows:
        clip, = row['clip_info']
        if (not row['one_take'] or clip['chunks'] != 1 or row['case']['gap']
                or row['speech_end'] != clip['duration_ms']):
            raise ValueError('Unexpected clip boundary')
        if row.get('one_pixel'):
            end = row['after']
            if not (end['percent'] == 100 and end['last_visible']
                    and abs(end['max_y'] - end['y']) == 1):
                raise ValueError('Insufficient bottom evidence')
        if row['ok'] and 'fact' in row['case']['transitions']:
            if not (row['returned_sentence'] and row['answer_source'] and row['stable']
                    and row['after']['fact'] and row['after']['text_visible'] and not row['before']['fact']
                    and row['overlay'][-1][0] >= 900 and all(row['overlay'][-1][1:])):
                raise ValueError('Insufficient reading evidence')
    by_key = {r['case']['key']: r for r in rows}
    for key in ('pcm_sha256', 'seed', 'clip_info'):
        if by_key['b94'][key] != by_key['b100'][key]:
            raise ValueError('Matched pair differs in ' + key)
    if by_key['b94']['before']['order'] != by_key['b100']['before']['order']:
        raise ValueError('Different starting layouts')
    return rows


def summary(rows):
    print('Times relative to end of speech in ms. Negative means early.')
    dispatch = []
    for row in rows:
        end = row['speech_end']
        times = [t - end for t, name, data in row['events'] if name == 'sent']
        dispatch.extend(times)
        visible = [round(t - end) for t in row['times']]
        answer = row['answer_visible_ms']
        status = 'pass' if row['ok'] else 'fail'
        print(row['case']['key'], status, 'quiet', row['clip_info'][0]['longest_quiet_ms'],
              'sent', [round(t) for t in times], 'shown', visible, 'route', row['route'],
              'answer', None if answer is None else round(answer-end))
    groups = {
        'Changes': [r for r in rows if r['case']['transitions']],
        'Sequences': [r for r in rows if len(r['case']['transitions']) > 1],
        'Corrections': [r for r in rows if r['case']['key'] in ('b93', 'b101')],
        'Facts': [r for r in rows if 'fact' in r['case']['transitions']],
        'Refusals': [r for r in rows if not r['case']['transitions']],
        'Overall': rows,
    }
    for name, group in groups.items():
        print(name, sum(r['ok'] for r in group), '/', len(group))
    passed = [r for r in groups['Changes'] if r['ok']]
    if passed:
        print('Successful median first and last document effects',
              *[round(median(r['times'][i]-r['speech_end'] for r in passed), 1) for i in (0,-1)])
        print('Successful median first effect from activation', round(median(r['times'][0] for r in passed), 1))
        print('Successful early', sum(r['early'] for r in passed))
    print('Sent during speech', sum(t < 0 for t in dispatch), '/', len(dispatch))
    print('Plans during speech', [r['case']['key'] for r in rows if any(
        name == 'plan' and t < r['speech_end'] for t, name, data in r['events'])])
    stop = [r['release_ms'] - r['speech_end'] for r in rows if r['release_ms'] is not None]
    if stop:
        print('Earliest and latest release', round(min(stop), 1), round(max(stop), 1))
    for field in ('one_pixel', 'attempted', 'reviews', 'blocked', 'faults', 'extra', 'timeout', 'early'):
        print(field, [r['case']['key'] for r in rows if r.get(field)])
    print('Audio incomplete', [r['case']['key'] for r in rows if not r['full_audio']])
    print('Frame totals', [sum(r['frames'][i] for r in rows) for i in range(3)])
    print('Max age and producer lag in ms',
          *(round(max(r[field] for r in rows), 1) for field in ('peak_age_ms', 'peak_lag_ms')))


if __name__ == '__main__':
    summary(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINAL))
