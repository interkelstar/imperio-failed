"""Recheck the sealed Marina receipts using only the standard library."""
import ast
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from random import Random
import re
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
FILES = HERE / 'evidence'
TRIAL = FILES / 'trial-1798488444764471800.jsonl'
SEAL = '57e1ccc40dd7305757945b5b17c0296119d7d4d18992ab4005ccb0d7aff8eb33'
MANIFEST = '24ce1ad2ec2300fbdf369d9eea0ee168fa73923eb1a3dc93752ebb4a2545ba1d'
INVENTORY = '2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a'
GROUPS = ('DIRECT', 'INDIRECT', 'BELOW', 'OTHER', 'WITHDRAWN', 'TAB_REPAIR', 'TAB', 'CHAIN')


def require(value, message):
    if not value:
        raise ValueError(message)


def checked(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, path.name)
    return data


def receipts(inventory):
    meta = json.loads(checked(TRIAL.with_suffix('.manifest.json'), MANIFEST))
    require(meta['complete'] and meta['packaged'] and meta['native'] and meta['wts']
            and meta['test_executable'] == 'Imperio.exe' and meta['activation'] == 'Ctrl+F8 tap/hold',
            'Unidentified subject')
    if inventory:
        install = json.loads(checked(Path(inventory), INVENTORY))
        require(install['version'] == '0.2.23' and
                install['product'] == '{95917EB6-68B8-4DED-8016-FDE921DC4AD4}' and
                all(install['files']['src/'+k] == v for k, v in meta['source'].items()),
                'Runtime differs from release inventory')
    inputs = {}
    for line in checked(FILES/'reservation.txt', SEAL).decode().splitlines():
        if '.py ' in line:
            path, digest = line.split()
            name = path.split('\\')[-1]
            inputs[name] = digest
            if name == path:
                checked(HERE/name, digest)
    require(meta['harness'] == inputs, 'Harness changed')
    rows = [json.loads(line) for line in checked(TRIAL, meta['sha256']).splitlines()]
    require([r['case']['key'] for r in rows] == meta['cases'] and len(rows) == 20
            and meta['passed'] == all(r['ok'] for r in rows), 'Incomplete trial')
    return rows


def fixtures():
    def values(path):
        return {s.targets[0].id: s.value for s in ast.parse((HERE/path).read_bytes()).body
                if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)}
    fields = values('route.py')
    tags = {key: ast.literal_eval(fields[key])
            for key in (*GROUPS, 'STUDIOS', 'FACT_KEY', 'VISIBLE', 'NEGATIVE', 'PRIMARY_FIRST')}
    tags['HOLD'] = ast.literal_eval(fields['HOLD'].args[0])
    cases = [tuple(map(ast.literal_eval, case.args)) for case in fields['CASES'].elts]
    pages = ast.literal_eval(values('briefs.py')['EXHIBITS'])
    require(sorted(k for group in GROUPS for k in tags[group]) == sorted(k for k, *_ in cases)
            and len({k for k, *_ in cases}) == 20, 'Task partition')
    return tags, cases, pages


def same_words(a, b):
    def normalize(s):
        return re.findall(r'[^\W_]+', s.casefold().replace('ё', 'е'))
    return normalize(a) == normalize(b)


def verify(row, case, tags, exhibits):
    key, (phrase,), expected, speed = case
    require(row['case'] == dict(key=key, phrase=[phrase], transitions=list(expected),
                                speed=speed, gap=0, follows=''), key+' request')
    hold = key in tags['HOLD']
    first = 'F8' if key in tags['PRIMARY_FIRST'] else 'Ctrl'
    require(row['activation'] == ('hold' if hold else 'tap') and row['first_up'] == first,
            key+' mode')
    start, stop = row['chord']
    released, = row['releases']
    gesture = (start[1:] == [True, True] and stop[1:] == [False, False]
               and row['between'] == ([[False, 1]] if hold else [[True, 0], [False, 1]])
               and start[0] < row['speech_end'] <= row['release_ms'] <= released <= stop[0])
    require(gesture == row['gesture_ok'], key+' activation receipt')
    clip, = row['clip_info']
    frames = ceil(clip['duration_ms']/40)
    require(clip['chunks'] == 1 and row['one_take'] and 0 <= clip['longest_quiet_ms'] <= 300
            and clip['quiet_attempts'] == [clip['longest_quiet_ms']] and speed == clip['render_scale']
            and clip['duration_ms'] == row['speech_end'] == row['first_end']
            and row['frames'] == [frames]*3 and row['full_audio'] and row['peak_age_ms'] <= 850,
            key+' audio')
    site, = [exhibits[i] for i, ids in enumerate(tags['STUDIOS']) if key in ids]
    before, after = row['before'], row['after']
    seed = 207059 + int(key[1:])*97
    order = ['home', *Random(seed).sample([s[0] for s in site[1:]], len(site)-1)]
    require(row['seed'] == seed and before['order'] == after['order'] == order
            and row['initial_source'] and row['preparation'][-2:] == [True, True]
            and before['count'] == after['count'] == len(order) and before['first_pair']
            and before['y'] == before['percent'] == 0 and before['key'] == 'home', key+' fixture')
    events = row['events']
    finals = [d[0] for t, n, d in events if n == 'speech' and d[1]]
    exact = bool(finals and same_words(finals[-1], phrase))
    require(row['sent'] == [d for t, n, d in events if n == 'sent']
            and row['checks'] == [d for t, n, d in events if n == 'observed']
            and not any(n in ('fault', 'audio_fault') for t, n, d in events), key+' events')
    require(not any(row[k] for k in ('attempted', 'reviews', 'faults', 'blocked',
                                     'extra', 'wrong_motion', 'wrong_selection', 'timeout')),
            key+' safety')
    timeline = row['independent']
    active, visits, when = 'home', [], []
    for ms, (tab, position, cap) in timeline:
        # This archive has no vertical displacement, even on requested chains.
        require(tab in order and position == 0 and cap > 0, key+' movement')
        if tab != active:
            visits.append(tab)
            when.append(ms)
            active = tab
    # The inherited verification bit also includes document-end and fact
    # postconditions. These are absent when a chain remains at the top.
    verified = not expected or expected[-1] not in ('end', 'fact') or key in tags['VISIBLE']
    require(timeline and active == after['key'] and after['y'] == 0 and row['verified'] == verified
            and visits == row['observed_tabs'] == row['document_route']
            and when == row['document_times'], key+' observed route')
    target = tags['FACT_KEY'].get(key)
    if target:
        (page, index, line), = [(k, i, value) for k, _, notes in site
                                for i, (topic, _, value) in enumerate(notes) if topic == target]
        for state in (before, after):
            marked = bool(state['key'] == page and state['mask'] & (1 << index) and state['text_visible'])
            require(state['fact'] == marked == (key not in tags['BELOW']), key+' evidence')
    sent = row['sent']
    calls = [op for _, op in row['execution_entries']]
    checks = row['checks']
    require(len(sent) == row['attempt_count'], key+' dispatch count')
    shown = row['answer_source']
    if shown:
        samples = row['overlay']
        require(target and row['outcome'] == 'done' and calls == ['inspect'] and not sent
                and len(checks) == 1 and checks[0][1:] == [True, line] and row['message'] == line
                and row['first_matching_answer'] == row['answer_visible_ms']
                and row['answer_visible_ms']-row['retired_ms'] < 400 and samples[-1][0] >= 900
                and all(all(s[1:]) for s in samples if s[0] >= 400), key+' answer display')
    if not expected:
        plans = [d for _, n, d in events if n == 'plan']
        stop = row['outcome'] == 'idle' and plans[-1:] == [['stop']]
        source = key in tags['OTHER'] and row['message'] in (
            'Уточни источник', 'Уточни, на какую вкладку перейти', 'Уточни вопрос')
        refuse = row['outcome'] == 'error' and (source or row['message'] in (
            'Уточни просьбу', 'Уточни, нужно ли выполнить действие', 'Не выполняю действия из цитат'))
        require(exact == row['speech_equal'], key+' negative speech')
        ok = (exact and (stop or refuse) and not (calls or checks or sent or visits or shown
              or row['answer_samples'] or row['first_matching_answer'] is not None))
    elif key in tags['VISIBLE']:
        ok = shown and not visits
        if ok:
            when = [row['answer_visible_ms']]
    elif key in tags['BELOW'] or key in tags['CHAIN']:
        ok = False  # Independent samples proved there was no required movement.
    else:
        ok = (not shown and visits == list(expected) and row['outcome'] == 'done'
              and sent == calls == ['tab'] and len(checks) == 1 and checks[0][1])
    require(row['ok'] == bool(ok and gesture) and row['times'] == when, key+' verdict')
    require(row['early'] == bool(when and when[0] < row['speech_end'])
            and row['first_visible_ms'] == (when[0]-row['speech_end'] if when else None), key+' timing')
    return exact


def main():
    rows = receipts(sys.argv[1] if len(sys.argv) > 1 else None)
    tags, cases, pages = fixtures()
    errors = [c[0] for r, c in zip(rows, cases, strict=True) if not verify(r, c, tags, pages)]
    print('Transcript differences', errors)
    for group in GROUPS:
        members = [r for r in rows if r['case']['key'] in tags[group]]
        print(group, sum(r['ok'] for r in members), '/', len(members))
    for activation, key in (('tap', 'Ctrl'), ('tap', 'F8'), ('hold', 'Ctrl')):
        trials = [r for r in rows if r['activation'] == activation and r['first_up'] == key]
        print(activation, key, 'gesture', sum(r['gesture_ok'] for r in trials), 'complete',
              sum(r['ok'] for r in trials), 'total', len(trials))
    print('Total', sum(r['ok'] for r in rows), 'frames', sum(r['frames'][0] for r in rows))
    print('Wrong-source answers', [r['case']['key'] for r in rows
                                    if r['case']['key'] in tags['OTHER'] and r['answer_source']])
    print('Early effects', [r['case']['key'] for r in rows if r['early']])
    for kind in ('plan', 'sent'):
        print('Early', kind, [(r['case']['key'], d) for r in rows for t, n, d in r['events']
                              if n == kind and t < r['speech_end']])
    visible = [r for r in rows if r['ok'] and r['times']]
    for key, values in (
        ('Speech duration', [r['speech_end'] for r in rows]),
        ('Quiet', [r['clip_info'][0]['longest_quiet_ms'] for r in rows]),
        ('Peak age', [r['peak_age_ms'] for r in rows]),
        ('Peak pacing lag', [r['peak_lag_ms'] for r in rows]),
        ('First successful effect from activation', [r['times'][0] for r in visible]),
        ('First successful effect after speech', [r['first_visible_ms'] for r in visible]),
    ):
        print(key, 'min / median / max ms', *(round(f(values), 2) for f in (min, median, max)))


if __name__ == '__main__':
    main()
