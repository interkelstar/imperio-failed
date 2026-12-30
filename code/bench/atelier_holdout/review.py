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
ORIGINAL = EVIDENCE / 'trial-1798482737235602500.jsonl'
SEAL = '7ef00eb01a07df19a834c00b4ce2a768bdbadd549175cebf97948f8aac4cc87d'
RELEASE = '1931c7103650e8625c41ea81bf83ed73ef1760760f38a2852f3ec1b245367e66'
RECEIPTS = '06e8f26725ad605bba2e716f231a82327160fba37fad67bc533312fea83e7c80'
GROUPS = ('VISIBLE', 'BELOW', 'NEGATIVE', 'TAB_REPAIR', 'DISTANCE', 'TAB', 'CHAIN', 'FOLLOW')


def check(path, expected):
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected checksum for {path.name}')


def categories():
    # The speech labels are frozen in the reservation alongside the prompts.
    tree = ast.parse((HERE/'route.py').read_bytes())
    return {stmt.targets[0].id: ast.literal_eval(stmt.value)
            for stmt in tree.body if isinstance(stmt, ast.Assign)
            and stmt.targets[0].id in (*GROUPS, 'FACT_KEY', 'STUDIOS')}


def same_words(row):
    def words(value):
        return re.findall(r'[^\W_]+', value.lower().replace('ё', 'е'))

    finals = [d[0] for _, name, d in row['events'] if name == 'speech' and d and d[1]]
    return bool(finals and words(finals[-1]) == words(row['case']['phrase'][0]))


def verify_negative(row):
    """Derive each required negative receipt directly from the raw events."""
    intact = same_words(row)
    passive = bool(row['answer_samples'] or row['answer_source'] or
                   any(n == 'observed' for t, n, d in row['events']))
    no_attempt = bool(not row['execution_entries'] and not row['attempt_count']
                      and not any(n == 'sent' for t, n, d in row['events'])
                      and not row['reviews'] and not row['attempted'] and not row['blocked'])
    before, after = row['before'], row['after']
    unchanged = all(before[k] == after[k] for k in ('key', 'y', 'order', 'count'))
    unchanged &= all(k == before['key'] and y == before['y']
                     for _, (k, y, _) in row['independent'])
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
        if package['version'] != '0.2.21' or any(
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
    if [r['case']['key'] for r in rows] != meta['cases'] or len(rows) != 26:
        raise ValueError('Unexpected trial order')
    tags = categories()
    keys = [k for label in GROUPS for k in tags[label]]
    if (len(set(keys)) != 26 or set(keys) != set(meta['cases'])
            or [len(tags[k]) for k in GROUPS] != [5, 2, 5, 6, 2, 3, 2, 1]):
        raise ValueError('Different task groups')
    pages = ast.parse((HERE/'briefs.py').read_bytes())
    exhibits, = [ast.literal_eval(stmt.value) for stmt in pages.body if isinstance(stmt, ast.Assign)
                 and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == 'EXHIBITS']
    answers = {topic: (page, index, sentence) for site in exhibits for page, title, entries in site
               for index, (topic, _, sentence) in enumerate(entries) if topic}
    tree = ast.parse((HERE/'route.py').read_bytes())
    held, = [ast.literal_eval(stmt.value.args[0]) for stmt in tree.body if isinstance(stmt, ast.Assign)
             and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == 'HOLD']
    requests = [(tuple(ast.literal_eval(a) for a in n.args),
                 dict((kw.arg, ast.literal_eval(kw.value)) for kw in n.keywords).get('follows', ''))
                for n in ast.walk(tree) if isinstance(n, ast.Call) and
                isinstance(n.func, ast.Name) and n.func.id == 'Case']
    if requests != [((r['case']['key'], tuple(r['case']['phrase']),
                      tuple(r['case']['transitions']), r['case']['speed']),
                     r['case']['follows']) for r in rows]:
        raise ValueError('Speech or requested outcome changed')
    by_id = {r['case']['key']: r for r in rows}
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
        key = row['case']['key']
        if row['browser'] != 'Chrome' or (row['activation'] == 'hold') != (key in held):
            raise ValueError('Unexpected fixture')
        previous = row['case']['follows']
        if previous and not by_id[previous]['ok']:
            if row.get('kind') != 'dependency' or row['ok'] or row['blocked_by'] != previous:
                raise ValueError('Missing prerequisite')
            continue
        if previous and any(by_id[previous]['after'][field] != row['before'][field]
                            for field in ('order', 'key', 'y', 'max_y')):
            raise ValueError('Continuation started from a different page')
        current, = [i for i, ids in enumerate(tags['STUDIOS']) if key in ids]
        initial = row['before']
        if set(initial['order']) != {page for page, title, notes in exhibits[current]}:
            raise ValueError('Different fixture content')
        prepared = bool(row['preparation'][-2:] == [True, True] and initial['first_pair']
                        and initial['percent'] == 0 and initial['y'] == 0
                        and (previous or initial['key'] == 'home'))
        if row['initial_source'] != prepared or row['ok'] and not prepared:
            raise ValueError('Initial evidence incomplete')
        if not row['speech_end'] == row['first_end'] == utterance['duration_ms']:
            raise ValueError('Unexpected speech boundary')
        if row['browser'] == 'Chrome':
            active = row['before']['key']
            y = row['before']['y']
            tabs, moves = [], []
            for t, (tab, position, cap) in row['independent']:
                if tab != active:
                    tabs.append(tab)
                    active, y = tab, 0
                if position != y:
                    moves.append([t, tab, y, position, cap])
                    y = position
            requested = row['case']['transitions']
            target_tabs = [part for part in requested if part in row['before']['order']]
            source = target_tabs[-1] if target_tabs else row['before']['key']
            moving = key in tags['BELOW'] or requested[-1:] in (['down'], ['end'])
            erroneous = any(k != source or new <= old or not moving for _, k, old, new, _ in moves)
            if (tabs != row['observed_tabs'] or moves != row['shifts']
                    or row['required_tabs'] != target_tabs or row['wrong_motion'] != erroneous
                    or row['required_source'] != (source if moving else None)
                    or row['wrong_selection'] != (tabs != target_tabs[:len(tabs)])):
                raise ValueError('Different browser trajectory')
            if row['ok'] and (tabs != target_tabs or moving != bool(moves) or erroneous
                              or active != row['after']['key'] or y != row['after']['y']):
                raise ValueError('Missing browser evidence')
        if not requested:
            verify_negative(row)
        if key in tags['FACT_KEY']:
            page, index, phrase = answers[tags['FACT_KEY'][key]]
            for state in (row['before'], row['after']):
                labelled = (state['key'] == page and state['text_visible']
                            and bool(state['mask'] & (1 << index)))
                if state['fact'] != labelled:
                    raise ValueError('Document marker disagrees with source')
        if row['times']:
            if (row['first_visible_ms'] != row['times'][0] - row['speech_end']
                    or row['last_visible_ms'] != row['times'][-1] - row['speech_end']
                    or row['early'] != (row['times'][0] < row['speech_end'])):
                raise ValueError('Different effect timing')
        if not row['ok']:
            continue
        if not (row['full_audio'] and len(set(row['frames'])) == 1 and row['peak_age_ms'] <= 850
                and row['verified'] and row['deliberate'] and requested == row['route']
                and not (row['extra'] or row['faults'] or row['blocked'] or row['timeout']
                         or row['attempted'] or row['reviews'])):
            raise ValueError('Missing successful trial evidence')
        if not requested:
            if not (row['before']['fact'] and row['after']['fact']
                    and row['first_matching_answer'] is None):
                raise ValueError('Unrequested response or missing source')
            continue
        if (row['outcome'] != 'done' or len(row['checks']) != len(requested)
                or not all(check[1] for check in row['checks'])):
            raise ValueError('Missing verification receipt')
        if key in tags['VISIBLE']:
            if (row['sent'] or row['attempt_count'] or row['document_route']
                    or row['document_times'] or not row['before']['fact']
                    or row['times'] != [row['first_matching_answer']]
                    or any(op != 'inspect' for _, op in row['execution_entries'])):
                raise ValueError('Unexpected visible-source movement or absent response')
        elif not (len(row['sent']) == row['attempt_count'] == len(requested)):
            raise ValueError('Missing or excess dispatch')
        if requested[-1:] == ['fact']:
            terminal = row['overlay']
            first = next((t for t, shown, _ in row['live_overlay'] if shown), row['answer_visible_ms'])
            if not (row['answer_source'] and row['stable'] and row['after']['fact']
                    and row['before']['fact'] == (key in tags['VISIBLE'])
                    and ' '.join(row['message'].split()) == phrase
                    and ' '.join(row['checks'][-1][2].split()) == phrase
                    and terminal and terminal[-1][0] >= 900
                    and all(all(s[1:]) for s in terminal if s[0] >= 400)
                    and row['answer_visible_ms'] - row['retired_ms'] < 400
                    and first == row['first_matching_answer']):
                raise ValueError('Missing exact overlay or source evidence')
        if requested[-1:] == ['down'] and not 0 < row['after']['y'] < min(
                .35 * row['after']['max_y'], .75 * row['after']['viewport']):
            raise ValueError('Not a small downward movement')
        if requested[-1:] == ['end']:
            after = row['after']
            if not after['last_visible'] or abs(after['y']-after['max_y']) > int(row['one_pixel']):
                raise ValueError('Not at the document end')
    if meta['passed'] != all(row['ok'] for row in rows):
        raise ValueError('Inconsistent overall result')
    return rows


def summary(rows):
    tags = categories()
    groups = {'all': rows}
    for label in GROUPS:
        groups[label] = [r for r in rows if r['case']['key'] in tags[label]]
    groups['answers'] = groups['VISIBLE'] + groups['BELOW']
    groups['positive'] = [r for r in rows if r['case']['transitions']]
    for mode in ('tap', 'hold'):
        groups[mode] = [r for r in rows if r['activation'] == mode]
    groups['within pause limit'] = [r for r in rows if r['clip_info'][0]['longest_quiet_ms'] <= 300]
    groups['outside pause limit'] = [r for r in rows if r['clip_info'][0]['longest_quiet_ms'] > 300]
    for key, group in groups.items():
        print(key, sum(r['ok'] for r in group), '/', len(group))
    print('Dependency failures', [r['case']['key'] for r in rows if r.get('kind') == 'dependency'])
    rows = [r for r in rows if r.get('kind') != 'dependency']
    print('Initial confirmation incomplete', [r['case']['key'] for r in rows if not r['initial_source']])
    print('First setup poll incomplete', [
        r['case']['key'] for r in rows if not r['case']['follows'] and not r['preparation'][0]])
    print('Different final transcript', [r['case']['key'] for r in rows if not same_words(r)])
    print('Stable exact answers independent of executor route', [
        r['case']['key'] for r in groups['answers']
        if r['answer_source'] and r['stable'] and r['after']['fact']])
    for r in groups['answers']:
        print('Direct', r['case']['key'], [d for _, n, d in r['events'] if n == 'plan'],
              'entries', r['execution_entries'], 'dispatched', r['sent'])
    print('All initially visible sources confirmed', all(
        r['before']['fact'] for r in groups['VISIBLE'] + groups['NEGATIVE']))
    print('Below-fold sources initially hidden', all(not r['before']['fact'] for r in groups['BELOW']))
    for r in rows:
        first = r['first_matching_answer']
        initial = r['before']
        first_change = next((t for t, (key, y, _) in r['independent']
                             if (key, y) != (initial['key'], initial['y'])), None)
        first_effect = min((t for t in (first, first_change) if t is not None), default=None)
        print(r['case']['key'], r['activation'], 'pass' if r['ok'] else 'fail',
              'quiet', r['clip_info'][0]['longest_quiet_ms'], 'outcome', r['outcome'],
              'document route', r['document_route'], 'times', r['times'],
              'raw first effect', first_effect, 'after speech',
              None if first_effect is None else round(first_effect-r['speech_end'], 2),
              'answer after speech', None if first is None else round(first-r['speech_end'], 1))
    for label in ('passive', 'attempt_absent', 'speech_equal', 'unchanged', 'execution_entries'):
        print('Negative', label, [r['case']['key'] for r in groups['NEGATIVE'] if r[label]])
    for field in ('wrong_motion', 'wrong_selection', 'attempted', 'reviews', 'blocked',
                  'faults', 'timeout', 'extra', 'early', 'answer_source', 'sent'):
        print(field, [r['case']['key'] for r in rows if r.get(field)])
    for field in ('plan', 'sent'):
        print(field, 'before end', [r['case']['key'] for r in rows if any(
            name == field and t < r['speech_end'] for t, name, data in r['events'])])
    for name in ('positive', 'answers', 'VISIBLE'):
        records = [r for r in groups[name] if r['ok']]
        if records:
            print(name, 'successful median first effect from activation / end ms',
                  round(median(r['times'][0] for r in records), 1),
                  round(median(r['first_visible_ms'] for r in records), 1))
    for name, vals in (
        ('speech duration', [r['speech_end'] for r in rows]),
        ('quiet', [r['clip_info'][0]['longest_quiet_ms'] for r in rows]),
        ('render scale', [r['clip_info'][0]['render_scale'] for r in rows]),
        ('packet age', [r['peak_age_ms'] for r in rows]),
        ('producer lag', [r['peak_lag_ms'] for r in rows]),
        ('release after speech', [r['release_ms']-r['speech_end'] for r in rows if r['release_ms']])):
        print(name, 'min median max', *[round(f(vals), 3) for f in (min, median, max)])
    print('Audio incomplete', [r['case']['key'] for r in rows if not r['full_audio']])
    print('Frames expected, produced, consumed', [sum(r['frames'][i] for r in rows) for i in range(3)])
    print('Regenerated', [r['case']['key'] for r in rows if len(r['clip_info'][0]['quiet_attempts']) > 1])


if __name__ == '__main__':
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINAL
    inventory = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    summary(verify(source.resolve(strict=True), inventory))
