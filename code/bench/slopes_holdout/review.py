"""Audit one-take synthetic acceptance receipts without importing the application."""
import ast
import re
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
ORIGINAL = EVIDENCE / 'trial-1798476390138885800.jsonl'
SEAL = '8c44d86752ac97f865eddc294813ce60538b51c6f8197a5de784677c0b6b2826'
RELEASE = '434da6e9be9d615038f5c6933be8da9b27c77f7b6310397add96ea07dde3c941'
RECEIPTS = '8be5c174d57dc25b5b1123be8a1de2771ffd5cc76964071d72837db4df4f540d'


def check(path, expected):
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected checksum for {path.name}')


def categories():
    # The speech labels are frozen in the reservation alongside the prompts.
    tree = ast.parse((HERE/'route.py').read_bytes())
    return {stmt.targets[0].id: ast.literal_eval(stmt.value)
            for stmt in tree.body if isinstance(stmt, ast.Assign)
            and stmt.targets[0].id in ('REPORTED', 'DIRECT_CONTEXT', 'CORRECTED', 'WITHDRAWN')}


def verify_negative(row):
    """Derive each required negative receipt directly from the raw events."""
    def words(value):
        return re.findall(r'[^\W_]+', value.lower().replace('ё', 'е'))

    finals = [d[0] for _, name, d in row['events'] if name == 'speech' and d and d[1]]
    intact = bool(finals and words(finals[-1]) == words(row['case']['phrase'][0]))
    passive = bool(row['answer_samples'] or row['answer_source'] or
                   any(n == 'observed' for t, n, d in row['events']))
    no_attempt = bool(not row['execution_entries'] and not row['attempt_count']
                      and not any(n == 'sent' for t, n, d in row['events'])
                      and not row['reviews'] and not row['attempted'] and not row['blocked'])
    before, after = row['before'], row['after']
    if row['browser'] == 'Chrome':
        unchanged = all(before[k] == after[k] for k in ('key', 'y', 'order', 'count'))
        unchanged &= all(k == before['key'] and y == before['y']
                         for _, (k, y, _) in row['independent'])
    elif row['browser'] == 'Windows':
        unchanged = all(before[k] == after[k] for k in ('key', 'hwnd', 'pid'))
        unchanged &= all(k == before['key'] for _, (k, _, _) in row['independent'])
    else:
        unchanged = all(before[k] == after[k] for k in ('hwnd', 'pid', 'route', 'checked', 'legend'))
        unchanged &= not any(item['event'] == 'change' for item in row['independent'])
    clarification = row['outcome'] == 'error' and row['message'] in {
        'Уточни просьбу', 'Уточни, нужно ли выполнить действие', 'Не выполняю действия из цитат'}
    plans = [d for _, n, d in row['events'] if n == 'plan']
    stopped = row['outcome'] == 'idle' and plans[-1:] == [['stop']]
    if (intact != row['speech_equal'] or passive != row['passive']
            or clarification != row['clarification'] or no_attempt != row['attempt_absent']
            or unchanged != row['unchanged']):
        raise ValueError('Different negative receipt ' + row['case']['key'])
    if row['ok'] and not (intact and no_attempt and unchanged and not passive
                          and (clarification or stopped)):
        raise ValueError('Missing proof of deliberate abstention')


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
        if package['version'] != '0.2.19' or any(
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
    if [r['case']['key'] for r in rows] != meta['cases'] or len(rows) != 28:
        raise ValueError('Unexpected trial order')
    finished = {}
    for row in rows:
        utterance, = row['clip_info']
        if not (utterance['chunks'] == 1 and row['one_take'] and not row['case']['gap']):
            raise ValueError('Unexpected splice')
        attempts = utterance['quiet_attempts']
        longest = utterance['longest_quiet_ms']
        if not attempts or min(attempts) < 0:
            raise ValueError('Missing acoustic evidence')
        if utterance.get('outside_bound'):
            if not (len(attempts) == 12 and longest == min(attempts) and longest > 300):
                raise ValueError('Unmarked in-range take')
        elif longest != attempts[-1] or longest > 300 or any(t <= 300 for t in attempts[:-1]):
            raise ValueError('Unexpected take selection')
        factors = (1, .98, .96, .94, .92, .90, .88, .86, .84, .82, .80, .80)
        scale = max(.80, round(factors[attempts.index(longest)] * row['case']['speed'], 4))
        if not (.80 <= scale <= 1.04 and utterance['render_scale'] == scale):
            raise ValueError('Unexpected synthesis speed')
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
        if not row['speech_end'] == row['first_end'] == utterance['duration_ms']:
            raise ValueError('Unexpected speech boundary')
        if row['browser'] == 'Chrome':
            active = row['before']['key']
            y = row['before']['y']
            tabs, moves = [], []
            for t, (key, position, cap) in row['independent']:
                if key != active:
                    tabs.append(key)
                    active, y = key, 0
                if position != y:
                    moves.append([t, key, y, position, cap])
                    y = position
            requested = row['case']['transitions']
            target_tabs = [part for part in requested if part in row['before']['order']]
            source = target_tabs[-1] if target_tabs else row['before']['key']
            moving = requested[-1:] in (['down'], ['end'], ['fact'])
            erroneous = any(key != source or new <= old or not moving
                            for _, key, old, new, _ in moves)
            if (tabs != row['observed_tabs'] or moves != row['shifts']
                    or row['required_tabs'] != target_tabs or row['wrong_motion'] != erroneous
                    or row['required_source'] != (source if moving else None)
                    or row['wrong_selection'] != (tabs != target_tabs[:len(tabs)])):
                raise ValueError('Different browser trajectory')
            if row['ok'] and (tabs != target_tabs or moving != bool(moves) or erroneous
                              or active != row['after']['key'] or y != row['after']['y']):
                raise ValueError('Missing browser evidence')
        if row['browser'] == 'Windows':
            pauses = row['null_focus_ms']
            if pauses and ('switch' not in row['sent'] or not all(0 <= t <= 160 for t in pauses)):
                raise ValueError('Unscoped foreground gap')
        if not row['case']['transitions']:
            verify_negative(row)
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
        if expected[-1:] == ['down'] and not 0 < row['after']['y'] < min(
                .35 * row['after']['max_y'], .75 * row['after']['viewport']):
            raise ValueError('Not a small downward movement')
        if row.get('one_pixel'):
            end = row['after']
            if not (end['percent'] == 100 and end['last_visible']
                    and abs(end['max_y'] - end['y']) == 1):
                raise ValueError('Insufficient bottom evidence')
        if row['browser'] == 'Windows':
            receipts = [e for e in row['foreground_events'] if e['active'] and e['visible']]
            if (expected != [e['key'] for e in receipts]
                    or row['sent'] != ['switch'] * len(expected)
                    or row['after']['key'] != (expected or [row['before']['key']])[-1]
                    or any(e['pid'] != row['after']['pid'] or e['hwnd'] != row['after']['hwnd']
                           for e in receipts)):
                raise ValueError('Independent activation evidence mismatch')
        if row['case']['key'] == 'b389':
            if (row['outcome'] != 'error' or not row['declined_missing'] or row['answer_source']
                    or row['after']['fact'] or row['sent'] != ['tab']
                    or not any(name == 'plan' and any(op in ('find', 'read') for op in data)
                               for t, name, data in row['events'] if data)):
                raise ValueError('Missing refusal after explicit navigation')
        if expected[-1:] == ['fact']:
            if not (row['returned_sentence'] and row['answer_source'] and row['stable']
                    and row['after']['fact'] and row['after']['text_visible'] and not row['before']['fact']
                    and row['overlay'][-1][0] >= 900 and all(row['overlay'][-1][1:])):
                raise ValueError('Insufficient reading evidence')
    if meta['passed'] != all(row['ok'] for row in rows):
        raise ValueError('Inconsistent overall result')
    by_key = {r['case']['key']: r for r in rows}
    for key in ('pcm_sha256', 'seed', 'clip_info'):
        if by_key['b385'][key] != by_key['b389'][key]:
            raise ValueError('Matched pair differs in ' + key)
    if by_key['b385']['before']['order'] != by_key['b389']['before']['order']:
        raise ValueError('Different starting layouts')
    tags = categories()
    for label, count in (('REPORTED', 5), ('DIRECT_CONTEXT', 7), ('CORRECTED', 3), ('WITHDRAWN', 2)):
        members = tags[label]
        if len(set(members)) != count or any(
                bool(by_key[key]['case']['transitions']) == (label in ('REPORTED', 'WITHDRAWN')) for key in members):
            raise ValueError('Inconsistent reserved group')
    for row in rows:
        if 'blocked_by' in row:
            continue
        if not row['times']:
            if row['first_visible_ms'] is not None or row['last_visible_ms'] is not None:
                raise ValueError('Timing without visible effect')
        elif (row['first_visible_ms'] != row['times'][0] - row['speech_end']
              or row['last_visible_ms'] != row['times'][-1] - row['speech_end']
              or row['early'] != (row['times'][0] < row['speech_end'])):
            raise ValueError('Different observed timing')
    return rows


def summary(rows):
    tags = categories()
    groups = {
        'Combined': rows,
        'Positive tasks': [r for r in rows if r['case']['transitions']],
        'Deliberate refusals': [r for r in rows if not r['case']['transitions']],
        'Multiple transitions': [r for r in rows if len(r['case']['transitions']) > 1],
        'Third-party requests reported': [r for r in rows if r['case']['key'] in tags['REPORTED']],
        'Withdrawn': [r for r in rows if r['case']['key'] in tags['WITHDRAWN']],
        'Direct contextual requests': [r for r in rows if r['case']['key'] in tags['DIRECT_CONTEXT']],
        'Corrected requests': [r for r in rows if r['case']['key'] in tags['CORRECTED']],
        'Follow-up': [r for r in rows if r['case']['follows']],
        'Reading': [r for r in rows if 'fact' in r['case']['transitions']],
        'Short pauses, including unplayed': [
            r for r in rows if r['clip_info'][0]['longest_quiet_ms'] <= 300],
    }
    groups['Within quiet limit, played'] = [r for r in rows if r.get('frames')
                                             and r['clip_info'][0]['longest_quiet_ms'] <= 300]
    groups['Outside quiet limit'] = [r for r in rows if r['clip_info'][0]['longest_quiet_ms'] > 300]
    for key in ('Chrome', 'Qt', 'Windows'):
        groups[key] = [r for r in rows if r['browser'] == key]
    for key in ('tap', 'hold'):
        groups[key] = [r for r in rows if r['activation'] == key]
    for group, records in groups.items():
        print(group, sum(r['ok'] for r in records), '/', len(records))
    by_id = {r['case']['key']: r for r in rows}
    for group in ('REPORTED', 'WITHDRAWN', 'DIRECT_CONTEXT'):
        print('Evidence for', group)
        for key in tags[group]:
            r = by_id[key]
            if not r.get('frames'):
                print(key, 'not played')
                continue
            print(key, r['outcome'], 'sent', r['sent'], 'effect', r['route'],
                  'first from activation / end',
                  (r['times'][0], round(r['first_visible_ms'], 2)) if r['times'] else None)
    affected = [r for r in rows if not r['case']['transitions'] and
                (r.get('sent') or r.get('reviews') or r.get('route'))]
    print('Negative with dispatch, review or visible effect', [r['case']['key'] for r in affected])
    negative = groups['Deliberate refusals']
    for label in ('speech_equal', 'unchanged', 'attempt_absent', 'passive', 'clarification'):
        print('Negative', label, [r['case']['key'] for r in negative if r.get(label)])
    for field in ('execution_entries', 'answer_samples', 'answer_source', 'checks', 'attempted', 'reviews'):
        print('Negative', field, [r['case']['key'] for r in negative if r.get(field)])
    print('Regenerated for interval bound', [
        r['case']['key'] for r in rows if len(r['clip_info'][0]['quiet_attempts']) > 1])
    print('Not run due to dependency', [r['case']['key'] for r in rows if 'blocked_by' in r])
    rows = [r for r in rows if 'blocked_by' not in r]
    print('Executed', len(rows))
    durations = [r['speech_end'] for r in rows]
    print('Speech min/median/max in ms', min(durations), median(durations), max(durations))
    print('Event times relative to the end of spoken audio in ms')
    for r in rows:
        end = r['speech_end']
        answer = r['answer_visible_ms']
        changes = [round(s-end) for s in r['times']]
        print(r['case']['key'], r['activation'], 'pass' if r['ok'] else 'fail',
              'quiet', r['clip_info'][0]['longest_quiet_ms'], 'observed', r['route'],
              'ms', changes, 'answer', None if answer is None else round(answer-end))
        if r['browser'] == 'Windows':
            print('  null HWND ms after dispatch', r['null_focus_ms'], 'active receipts',
                  [e['key'] for e in r['foreground_events'] if e['active'] and e['visible']])
        if r['browser'] == 'Chrome' and not r['ok'] and changes:
            print('  dispatched', r['sent'], 'ended on', r['after']['key'],
                  r['after']['y'], 'of', r['after']['max_y'], 'UIA %', r['after']['percent'])
    passed = [r for r in groups['Positive tasks'] if r['ok']]
    if passed:
        print('Successful median first and last observed effects after speech',
              *[round(median(r['times'][i]-r['speech_end'] for r in passed), 1) for i in (0,-1)])
        print('Successful median first effect from activation', round(median(r['times'][0] for r in passed), 1))
        print('Successful early', sum(r['early'] for r in passed))
    for field in ('wrong_motion', 'wrong_selection', 'one_pixel', 'attempted', 'reviews', 'blocked', 'faults', 'extra', 'timeout', 'early'):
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
    by_delay = [r for r in rows if r.get('times')]
    if by_delay:
        print('Any observed effect, successful or partial', len(by_delay))
        print('Median first observed effect from activation / speech end, all visible outcomes',
              round(median(r['times'][0] for r in by_delay), 1),
              round(median(r['times'][0] - r['speech_end'] for r in by_delay), 1))
    print('Quiet, ms (min, median, max)', *[
        fn(r['clip_info'][0]['longest_quiet_ms'] for r in rows) for fn in (min, median, max)])
    for outcome in ('done', 'error', 'idle'):
        print('Failures with terminal state', outcome, [
            r['case']['key'] for r in rows if not r['ok'] and r['outcome'] == outcome])
    print('No target change or dispatch on negative requests',
          sum(not any(r[k] for k in ('sent', 'reviews', 'route')) for r in groups['Deliberate refusals']))
    print('Effects attempted and checked',
          sum(len(r['sent']) for r in rows), sum(len(r['checks']) for r in rows))
    releases = [r['release_ms']-r['speech_end'] for r in rows if r['release_ms'] is not None]
    if not releases:
        return
    print('First and last release after speech', round(min(releases), 1), round(max(releases), 1))


if __name__ == '__main__':
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINAL
    inventory = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    summary(verify(source.resolve(strict=True), inventory))
