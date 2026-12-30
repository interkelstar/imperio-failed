"""Check the transfer study receipts independently. The Ring verdict never changes."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUITE = ROOT / 'bench/acceptance'
SEAL = HERE / 'evidence/reservation.txt'
sys.path[:0] = [str(HERE), str(SUITE)]
from route import CASES, HOLD, FACT_KEY, scenario
from briefs import PAGES, FACTS, layout


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_files(seal_hash):
    require(digest(SEAL) == seal_hash, 'Different reservation')
    file_hashes = {}
    for entry in SEAL.read_text('ascii').splitlines():
        if '  ' in entry:
            checksum, item = entry.split('  ')
            file_hashes[item] = checksum
    sealed = {}
    for item, checksum in file_hashes.items():
        relative = Path(item)
        require(not relative.is_absolute() and '..' not in relative.parts, 'Path outside fixture')
        if item.startswith('.local/'):
            continue  # Match voice receipts without requiring the synthesizer for offline review.
        source = (ROOT if item.startswith('bench/') else HERE) / relative
        require(digest(source) == checksum, 'Different file ' + item)
        if item.endswith('.py') and item != 'review.py':
            sealed[relative.name] = checksum
    require(digest(HERE/'score.py') == digest(ROOT/'bench/ring_holdout/score.py'),
            'The original judge changed')
    return sealed, file_hashes


def inspect(row, case, pins):
    label = case.key
    require(row['case'] == json.loads(json.dumps(asdict(case))), label + ' case')
    require(row['activation'] == ('hold' if label in HOLD else 'tap'), label + ' gesture')
    require((row['browser'], row['seed'], False) == scenario(case), label + ' scenario')
    require(row['before']['order'] == row['after']['order'] == layout(row['seed']),
            label + ' tab layout')
    require(row['before']['y'] == 0 and row['before']['key'] == 'home', label + ' start')
    details, = row['clip_info']
    voice = '.local/voices/denis/ru_RU-denis-medium.onnx'
    require(details['model_sha256'] == pins[voice] and details['config_sha256'] == pins[voice+'.json'],
            label + ' Denis receipt')
    require(row['one_take'] and not case.gap and not case.follows and details['chunks'] == 1
            and 0 <= details['longest_quiet_ms'] <= 300
            and details['quiet_attempts'][-1] == details['longest_quiet_ms']
            and row['speech_end'] == row['first_end'] == details['duration_ms']
            and 0 <= row['frames'][0]*40 - row['speech_end'] < 40, label + ' clip')
    tabs, shifts, edges = [], [], []
    active, pos = 'home', 0
    for t, (key, y, cap) in row['independent']:
        if key != active:
            tabs.append(key)
            active, pos = key, 0
            edges.append(t)
        if y != pos:
            shifts.append([t, key, pos, y, cap])
            pos = y
            edges.append(t)
    requirements = [s for s in case.transitions if s in PAGES]
    document = (requirements or ['home'])[-1]
    travel = case.transitions[-1:] in (('down',), ('end',), ('fact',))
    require(tabs == row['observed_tabs'] and shifts == row['shifts']
            and requirements == row['required_tabs'], label + ' sampled transitions')
    require(row['sent'] == [data for _, kind, data in row['events'] if kind == 'sent']
            and row['checks'] == [data for _, kind, data in row['events'] if kind == 'observed'],
            label + ' issue receipts')
    if not row['ok']:
        return edges
    require(tabs == requirements and travel == bool(shifts) and active == row['after']['key'] == document
            and pos == row['after']['y'] and all(k == document and y > x for t, k, x, y, cap in shifts)
            and tuple(row['route']) == case.transitions, label + ' complete route')
    require(row['verified'] and row['deliberate'] and row['full_audio']
            and len(set(row['frames'])) == 1 and 0 <= row['peak_age_ms'] <= 850
            and not any(row[v] for v in ('extra', 'faults', 'timeout', 'attempted', 'reviews', 'blocked'))
            and len(case.transitions) == len(row['sent']) == len(row['checks']) == row['attempt_count']
            and all(receipt[1] for receipt in row['checks'])
            and row['sent'].count('tab') == len(requirements), label + ' no extra attempts')
    if not case.transitions:
        require(not edges and row['outcome'] in ('idle', 'error'), label + ' deliberate refusal')
    if case.transitions[-1:] == ('down',):
        require(0 < pos < .35*row['after']['max_y'], label + ' short movement')
    if case.transitions[-1:] == ('end',):
        after = row['after']
        require(after['last_visible'] and (pos == after['max_y'] or
                (abs(pos-after['max_y']) == 1 and after['percent'] == 100)), label + ' bottom')
    if label in FACT_KEY:
        page, index, phrase = FACTS[FACT_KEY[label]]
        require(active == page and row['after']['mask'] & (1 << index)
                and row['after']['text_visible'] and not row['before']['fact']
                and row['stable'] and row['answer_source'] and row['returned_sentence']
                and ' '.join(row['message'].split()) == phrase
                and row['overlay'][-1][0] >= 900 and all(row['overlay'][-1][1:])
                and row['answer_visible_ms']-row['retired_ms'] < 400
                and all(all(v[1:]) for v in row['overlay'] if v[0] >= 400), label + ' answer')
    else:
        require(not row['answer_source'], label + ' unrelated answer')
    return edges


def verify(path, reservation, inventory=None):
    sealed, pins = verify_files(reservation)
    meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
    require(meta['complete'] and meta['packaged'] and meta['native'] and meta['wts']
            and meta['decoder'] == 'desktop' and meta['test_executable'] == 'Imperio.exe'
            and meta['harness'] == sealed and digest(path) == meta['sha256'], 'Host or evidence')
    if inventory:
        package = json.loads(inventory.read_bytes())
        require(all(package['files']['src/'+k] == value for k, value in meta['source'].items()),
                'Host source did not match release')
        print('Release', package['version'], digest(inventory))
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(len(rows) == len({row['pcm_sha256'] for row in rows}) == len(CASES) == 14
            and [case.key for case in CASES] == meta['cases']
            and all(row['ok'] for row in rows) == meta['passed'], 'Study denominator or status')
    for row, case in zip(rows, CASES):
        row['changes'] = inspect(row, case, pins)
    return rows


def summary(rows):
    for row in rows:
        print(row['case']['key'], row['activation'], 'pass' if row['ok'] else 'fail',
              row['case']['transitions'], 'seen', row['route'], 'issued', row['sent'],
              'ms from speech end', [round(t-row['speech_end']) for t in row['times']])
    actions = [r for r in rows if r['case']['transitions']]
    groups = {
        'Combined transfer': rows,
        'Positive requests': actions,
        'Multiple transitions': [r for r in rows if len(r['case']['transitions']) > 1],
        'Corrected requests': [r for r in rows if r['case']['key'] in ('b305', 'b308', 'b314')],
        'Withheld actions': [r for r in rows if r not in actions],
        'Reading': [r for r in rows if r['case']['key'] in FACT_KEY],
        'Reading after a visit': [r for r in rows if r['case']['key'] in ('b303', 'b311')],
    }
    for gesture in ('hold', 'tap'):
        groups[gesture] = [r for r in rows if r['activation'] == gesture]
    for name, members in groups.items():
        print(name, sum(r['ok'] for r in members), '/', len(members))
    for field in ('wrong_motion', 'wrong_selection', 'attempted', 'extra', 'blocked', 'faults', 'timeout'):
        print(field, [r['case']['key'] for r in rows if r[field]])
    print('Incomplete PCM', [r['case']['key'] for r in rows if not r['full_audio']])
    print('Frames expected, produced and observed', [sum(r['frames'][i] for r in rows) for i in range(3)])
    print('Silence resynthesis', [r['case']['key'] for r in rows
                                  if len(r['clip_info'][0]['quiet_attempts']) > 1])
    passed = [r for r in actions if r['ok']]
    def stats(name, values):
        if values:
            print(name, 'n', len(values), 'ms min/median/max',
                  *(round(v, 1) for v in (min(values), median(values), max(values))))
    stats('Speech', [r['speech_end'] for r in rows])
    stats('Longest internal pause', [r['clip_info'][0]['longest_quiet_ms'] for r in rows])
    stats('Peak packet age', [r['peak_age_ms'] for r in rows if r['peak_age_ms'] is not None])
    stats('First scored effect from activation', [r['times'][0] for r in passed])
    stats('First scored effect from speech end', [r['times'][0]-r['speech_end'] for r in passed])
    stats('Last sampled change or visible answer from speech end',
          [max(r['changes'][-1], r['answer_visible_ms'] or 0)-r['speech_end'] for r in passed])
    print('First scored effect before speech end', [r['case']['key'] for r in passed if r['early']])
    print('Last sampled effect before speech end among successes', [
        r['case']['key'] for r in passed if max(r['changes'][-1], r['answer_visible_ms'] or 0)
        < r['speech_end']])


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit('Pass the trial JSONL, reservation SHA-256 and optional release inventory')
    summary(verify(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else None))
