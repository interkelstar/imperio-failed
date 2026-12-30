"""Verify the frozen audit, acoustic recovery and independent observer controls."""
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE/'acoustic')]
from run import digest, require
import review
import recover
import retry


FILES = HERE/'evidence'
INTERRUPTED = FILES/'interrupted'
SUITE = review.suite
INVENTORY = '90cd2990701d5a0003c81d7d02485826854e590dde5a8d62fb232c700408c5b6'


def read(path):
    return json.loads(path.read_bytes())


def preparation():
    checksums = FILES/'digests.txt'
    require(digest(checksums) == '617e4c5b1ea4c29521899b2890cf28d1e8168b9984c7541d53d796814382cb14',
            'Archive inventory mismatch')
    for line in checksums.read_text('ascii').splitlines():
        expected, file = line.split('  ')
        require(digest(FILES/file) == expected, 'Unexpected archive contents '+file)
    probe = FILES/'probe'
    manifest = read(probe/'manifest.json')
    data = probe/'receipts.jsonl'
    require(manifest['complete'] and manifest['probe'] and digest(data) == manifest['sha256']
            and manifest['subject']['inventory'] == INVENTORY and manifest['seal'] == recover.SEAL,
            'Unidentified probe')
    probes = [json.loads(s) for s in data.read_bytes().splitlines()]
    corrected = read(INTERRUPTED/'corrected.json')
    require(corrected['sources'] == retry.procedure() and len(probes) == len(corrected['observations']) == 4,
            'Different measurement code')
    for row, later in zip(probes, corrected['observations'], strict=True):
        require(row['case']['key'] == later['key'] and row['html'] == later['html']
                and all(s['first_pair'] and s['fact'] and s['centre_hit'] and s['percent'] == 0
                        for s in (row['before'], later['initial'], later['final']))
                and all(later['initial'][k] == later['final'][k]
                        for k in ('key', 'tabs', 'versions', 'documents')), 'Dwell mismatch')
    for folder in (FILES/'preactivation', INTERRUPTED):
        require((folder/'receipts.jsonl').stat().st_size == 0 and
                read(folder/'error.json')[0] == 'RuntimeError' and
                read(folder/'inventory.json')['inventory'] == INVENTORY, 'Missing interrupted attempt')
    require(['run.py', 132] in read(FILES/'preactivation/error.json')[1] and
            ['measure.py', 180] in read(INTERRUPTED/'error.json')[1], 'Different interruption')
    original, selection = recover.verify_selection()
    changed = [key for key, ij in selection['selected'].items() if ij]
    require(changed == [k for k in original if not recover.eligible(original[k]['info'])],
            'An eligible clip was replaced')
    print('Changed acoustic slots', changed)
    samples = read(INTERRUPTED/'decoration.json')['observations']
    first = next(r for r in samples if r['prefix'])
    require(not samples[0]['prefix'] and first['suffix']
            and len({(r['tab'], r['doc']) for r in samples}) == 1, 'Unbound annotation')
    print('Chrome wrapper on same UIA identities at ms', first['ms'])


def summary(rows):
    played = [r for r in rows if r.get('kind') != 'dependency']
    print('Untested dependencies', [r['case']['key'] for r in rows if r.get('kind') == 'dependency'])
    print('Strict first presentations', sum(r['ok'] for r in rows[1:]), '/', len(rows))
    print('First by group')
    for group in sorted({r['group'] for r in SUITE.REQUESTS}):
        members = [r for r in rows if SUITE.TASKS[r['case']['key']]['group'] == group]
        print(group, sum(r['ok'] and r is not rows[0] for r in members), '/', len(members))
    for label, probe in (
        ('No gesture proof', lambda r: not r['gesture_ok']),
        ('Unverified identity', lambda r: not r['document_ok'] or not r['identity_ok']),
        ('No full audio', lambda r: not r['full_audio']),
        ('Unrequested answer', lambda r: r['answer_source'] and 'fact' not in r['case']['transitions']),
        ('Early plan', lambda r: any(n == 'plan' and t < r['speech_end'] for t, n, _ in r['events'])),
        ('Different words', lambda r: not exact(r)),
        ('Incomplete starting evidence', lambda r: not r['initial_source']),
        ('Outside UIA interval', lambda r: r['max_observation_gap_ms'] >= 500),
        ('Rerendered', lambda r: len(r['clip_info'][0]['quiet_attempts']) > 1),
    ):
        print(label, [r['case']['key'] for r in played if probe(r)])
    print('Audio frames', [sum(r['frames'][i] for r in played) for i in range(3)])
    print('Caption wrappers', sum(any(any(p[8]) for _, _, p in r['uia_changes']) for r in played))
    print('Positive completions', sum(r['ok'] and bool(r['case']['transitions']) for r in rows), '/',
          sum(bool(r['case']['transitions']) for r in rows))
    for name, vals in (
        ('Max packet age', [r['peak_age_ms'] for r in played]),
        ('Peak pacing lag', [r['peak_lag_ms'] for r in played]),
        ('Speech duration', [r['speech_end'] for r in played]),
        ('Max internal quiet', [r['clip_info'][0]['longest_quiet_ms'] for r in played]),
        ('Largest UIA gap', [r['max_observation_gap_ms'] for r in played]),
        ('First successful effect since activation', [r['times'][0] for r in played if r['ok'] and r['times']]),
        ('First successful effect since speech end', [r['first_visible_ms'] for r in played if r['ok'] and r['times']]),
        ('Complete effect since speech end', [((r['first_matching_answer'] or r['times'][-1])-r['speech_end'])
                                              for r in played if r['ok'] and r['times']])
    ):
        valid = [v for v in vals if v is not None]
        if valid:
            print(name, len(valid), 'min median max', [round(f(valid), 2) for f in (min, median, max)])
    for r in played:
        key = r['case']['key']
        print(key, r['ok'], r['outcome'], r['route'], r['sent'], r['times'], r['first_matching_answer'],
              r['speech_end'], r['message'])


def exact(row):
    final = [data[0] for _, name, data in row['events'] if name == 'speech' and data[1]]
    return bool(final and review.phrases(final[-1]) == review.phrases(row['case']['phrase'][0]))


if __name__ == '__main__':
    inventory = Path(sys.argv[1])
    directory = Path(sys.argv[2]) if len(sys.argv) > 2 else FILES
    review.fixtures()
    preparation()
    recover.crosscheck(directory)
    review.audit(directory, recover.SEAL, inventory, INVENTORY)
    summary([json.loads(s) for s in (directory/'receipts.jsonl').read_bytes().splitlines()])
