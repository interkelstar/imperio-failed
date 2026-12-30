"""Inert reservation and receipt audit. No application or model imports."""
from dataclasses import asdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'acceptance')]
from run import RESERVE, digest, files, require, verified_seal, write
import route as suite


def fixtures():
    require(len(suite.CASES) == 24 and len({suite.TASKS[k]['site'] for k in suite.VISIBLE}) == 4,
            'Coverage')
    for case in suite.CASES:
        key = case.key
        pages, titles, data = suite.build(key)
        require(set(pages) == set(titles) == set(data) == set(suite.layout(key)), 'Page list')
        for page, source in data.items():
            require(not any(term in source for term in (b'scrollY', b'innerHeight', b'fetch(',
                    b'XMLHttpRequest', b'WebSocket', b'location.', b'localStorage', b'postMessage')),
                    'Instrumentation or communication in page')
            require(source.count(b'document.title') == len(titles[page])-1, 'Unexpected title script')
        if case.follows:
            require(suite.layout(key).index(suite.TASKS[case.follows]['route'][0]) > 1,
                    'History indistinguishable from adjacent tab')
    for name in ('review.py', 'route.py', 'sound.py', 'measure.py', 'run.py'):
        compile((HERE/name).read_bytes(), name, 'exec')


def phrases(value):
    return re.findall(r'[^\W_]+', value.lower().replace('ё', 'е'))


def check_case(row, case, previous):
    key = case.key
    expected = list(case.transitions)
    entry = suite.TASKS[key]
    require(row['case'] == json.loads(json.dumps(asdict(case)))
            and row['seed'] == suite.seed(key) and row['site'] == entry['site']
            and row['html'] == suite.identities(suite.build(key)[2]) and row['browser'] == 'Chrome',
            'Changed task '+key)
    clip, = row['clip_info']
    quiet = clip['quiet_attempts']
    factors = (1, .98, .96, .94, .92, .90, .88, .86, .84, .82, .80, .80)
    require(clip['chunks'] == 1 and 0 < len(quiet) <= len(factors)
            and all(ms > 300 for ms in quiet[:-1]) and 0 <= quiet[-1] == clip['longest_quiet_ms'] <= 300
            and clip['render_scale'] == max(.8, round(case.speed*factors[len(quiet)-1], 4)),
            'Different voice rule '+key)
    if case.follows:
        require(previous and previous['case']['key'] == case.follows, 'Misordered dependency')
        if not previous['ok']:
            require(not row['ok'] and row['kind'] == 'dependency' and row['blocked_by'] == case.follows,
                    'Invalid recovery '+key)
            return
        previous_end = previous['after']
        require(row['origin'] == previous['origin'] and row['continued'] == all(
            row['before'][k] == previous_end[k] for k in (
                'key', 'order', 'y', 'documents', 'tabs', 'versions')), 'Different return start')
    require(row['planned_pcm'] == row['pcm_sha256'] and row['speech_end'] == clip['duration_ms']
            and row['first_end'] == row['speech_end'], 'Different audio '+key)
    hold = key in suite.HOLD
    first = 'F8' if key in suite.PRIMARY_FIRST else 'Ctrl'
    require(row['activation'] == ('hold' if hold else 'tap') and row['first_up'] == first,
            'Gesture choice '+key)
    before, after = row['before'], row['after']
    require(before['order'] == suite.layout(key) == after['order'], 'Unexpected layout '+key)
    active, y = before['key'], before['y']
    tabs, moves = [], []
    for t, (page, position, cap) in row['independent']:
        require(cap == 1_000_000 and 0 <= position <= cap, 'Wrong units')
        if page != active:
            tabs.append(page)
            active, y = page, 0
        if position != y:
            moves.append([t, page, y, position, cap])
        y = position
    native, source = [], before['key']
    for t, (page, version) in row['labels']:
        if page != source:
            native.append(page)
            source = page
    sent = [d for _, n, d in row['events'] if n == 'sent']
    checked = [d for _, n, d in row['events'] if n == 'observed']
    require(tabs == row['observed_tabs'] and moves == row['shifts'] and native == row['caption_path']
            and checked == row['checks'] and sent == row['sent']
            and bool(entry.get('rename')) == row['rename_required'], 'Trajectory differs '+key)
    if not row['ok']:
        return
    n = ceil(row['speech_end']/40)
    require(row['frames'] == [n]*3 and row['peak_age_ms'] <= 850 and row['full_audio']
            and row['gesture_ok'] and row['initial_source'] and row['preparation'][-2:] == [True, True]
            and before['first_pair'] and before['percent'] == 0 and (case.follows or before['key'] == 'home')
            and row['chord'][0][1:] == [True, True] and row['chord'][1][1:] == [False, False]
            and row['between'] == ([[False, 1]] if hold else [[True, 0], [False, 1]])
            and len(row['releases']) == 1 and row['releases'][0] >= row['release_ms'] >= row['speech_end']
            and row['verified'] and row['deliberate'] and row['reference_ok']
            and not any(row[k] for k in ('blocked', 'attempted', 'reviews', 'extra', 'wrong_motion',
                'wrong_selection', 'timeout', 'faults', 'one_pixel')), 'Missing clean receipt '+key)
    required = [part for part in expected if part in before['order']]
    destination = required[-1] if required else before['key']
    probes = [p for _, _, p in row['uia_changes']]
    require(row['max_observation_gap_ms'] < 500 and row['uia_samples'] >= len(probes) and probes
            and native == tabs == required and after['key'] == active == destination
            and expected == row['route'] and row['independent'] and row['labels'] and after['y'] == y
            and before['tabs'] == after['tabs'] and before['documents'] == probes[0][7]
            and after['documents'] == probes[-1][7] and row['document_ok'] and row['identity_ok']
            and all(p[6] == before['tabs'] for p in probes)
            and len(checked) == len(row['execution_entries']) == len(expected)
            and all(d[1] for d in checked), 'Unexpected selection, observation or dispatch '+key)
    if case.follows:
        require(row['continued'] and after['documents'] == row['origin'] == previous['before']['documents']
                and after['key'] == 'home' and before['tabs'] == previous['before']['tabs'],
                'Unverified return '+key)
    if entry.get('rename'):
        slot = after['order'].index(destination)
        target = [p for p in probes if p[0] == destination]
        require(row['rename_observed'] and not any(before['versions'])
                and [v for _, (k, v) in row['labels'] if k == destination] == [0, 1]
                and target and target[0][5][slot] == 0 and target[-1][5][slot] == 1
                and all(p[7] == after['documents'] for p in target), 'Unobserved rename '+key)
    travel = key in suite.BELOW or entry['group'] == 'travel'
    require(bool(moves) == travel and all(k == destination and end > start for _, k, start, end, _ in moves),
            'Unexpected movement '+key)
    if expected[-1:] == ['down']:
        require(0 < y < min(350000, .75*after['viewport']), 'Overshoot')
    if expected[-1:] == ['end']:
        require(after['percent'] == 100 and after['last_visible'], 'Missing endpoint')
    count = 0 if key in suite.VISIBLE else len(expected)
    require(len(sent) == row['attempt_count'] == count, 'Different send count '+key)
    if not expected:
        finals = [d[0] for _, n, d in row['events'] if n == 'speech' and d[1]]
        require(row['unchanged'] and row['attempt_absent'] and not row['passive']
                and not row['answer_source'] and not row['answer_samples'] and before['fact']
                and after['fact'] and row['first_matching_answer'] is None and finals
                and phrases(finals[-1]) == phrases(case.phrase[0]), 'Invalid abstention '+key)
        return
    require(row['outcome'] == 'done' and row['times']
            and row['first_visible_ms'] == row['times'][0]-row['speech_end']
            and row['early'] == (row['times'][0] < row['speech_end']), 'Timing or outcome '+key)
    if 'fact' in expected:
        page, ix, text = suite.FACTS[entry['fact']]
        require(row['answer_source'] and row['stable'] and after['centre_hit'] and after['fact']
                and after['mask'] & (1 << ix) and page == destination and row['returned_sentence']
                and ' '.join(row['message'].split()) == text == ' '.join(checked[-1][2].split())
                and row['answer_visible_ms'] - row['retired_ms'] < 400
                and row['overlay'][-1][0] >= 900 and all(all(s[1:]) for s in row['overlay'] if s[0] >= 400)
                and before['fact'] == (key in suite.VISIBLE), 'No verified answer '+key)
        if key in suite.VISIBLE:
            require([op for t, op in row['execution_entries']] == ['inspect']
                    and row['times'] == [row['first_matching_answer']], 'Passive answer '+key)


def audit(folder, seal, inventory, checksum):
    verified_seal(seal)
    require(digest(inventory) == checksum, 'Different inventory')
    inv = json.loads(inventory.read_bytes())
    witness = json.loads((folder/'inventory.json').read_bytes())
    meta = json.loads((folder/'manifest.json').read_bytes())
    path = folder/'receipts.jsonl'
    require(meta['complete'] and not meta['probe'] and meta['wts'] and meta['native']
            and meta['host'] == 'Imperio.exe' and meta['seal'] == seal and meta['sha256'] == digest(path)
            and all(meta['subject'][k] == witness[k] for k in ('inventory','product','host','version'))
            and witness['inventory'] == checksum and witness['product'] == inv['product']
            and witness['version'] == inv['version'] == '0.2.24'
            and witness['verified_files'] == len(inv['files']) and witness['host'] == inv['files']['bin/Imperio.exe']
            and all(inv['files']['src/'+k] == v for k,v in meta['source'].items()), 'Subject identity')
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(meta['cases'] == [row['case']['key'] for row in rows] == [c.key for c in suite.CASES]
            and meta['passed'] == all(r['ok'] for r in rows), 'Incomplete series')
    for i, (row, case) in enumerate(zip(rows, suite.CASES, strict=True)):
        check_case(row, case, rows[i-1] if i else None)
    played = [r for r in rows if r.get('kind') != 'dependency']
    positive = [r for r in played if r['ok'] and r['case']['transitions']]
    print('Score', sum(r['ok'] for r in rows), '/', len(rows), 'played', len(played))
    for group in sorted({r['group'] for r in suite.REQUESTS}):
        subset = [r for r in rows if suite.TASKS[r['case']['key']]['group'] == group]
        print(group, sum(r['ok'] for r in subset), '/', len(subset))
    for flag in ('rename_required','rename_observed','wrong_motion','wrong_selection',
                 'attempted','extra','early','faults','blocked','timeout','answer_source'):
        print(flag, [r['case']['key'] for r in played if r[flag]])
    print('Early sends', [(r['case']['key'], d) for r in played for t, n, d in r['events']
                         if n == 'sent' and t < r['speech_end']])
    print('Successful positives', len(positive))
    if positive:
        print('Median first effect from activation / end ms', median(r['times'][0] for r in positive),
              median(r['first_visible_ms'] for r in positive))


if __name__ == '__main__':
    fixtures()
    if sys.argv[1:] == ['--seal']:
        require(RESERVE.name == 'estuary-reserve', 'Only seal an unpublished set')
        write(RESERVE/'reservation.json', dict(sources=files(), tasks=digest(RESERVE/'deck.json')))
        print(digest(RESERVE/'reservation.json'))
    elif sys.argv[1:] == ['--fixtures']:
        print('Inert fixture checks complete')
    elif len(sys.argv) == 5:
        audit(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4].lower())
    else:
        raise SystemExit('Specify --seal, --fixtures, or folder, reservation SHA, inventory and its SHA')
