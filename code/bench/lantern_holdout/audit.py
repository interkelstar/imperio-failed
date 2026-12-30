"""Reconcile the archived receipts and separate non-exclusive diagnostics."""
from collections import Counter
from hashlib import sha256
import json
import re
from statistics import median


def words(text):
    return re.findall(r'[^\W_]+', (text or '').casefold().replace('ё', 'е'))


def flags(row, task):
    route = task['route']
    finals = [d[0] for _, e, d in row['events'] if e == 'speech' and d[1]]
    tags = []
    if not finals or words(finals[-1]) != words(task['words']):
        tags.append('final_text_difference')
    if not row['full_audio']:
        tags.append('incomplete_audio')
    if row['faults']:
        tags.extend(row['faults'])
    if row['timeout']:
        tags.append('timeout')
    if not row['gesture_ok']:
        tags.append('gesture')
    if row['blocked']:
        tags.append('blocked')
    if row['extra']:
        tags.append('extra')
    if row.get('wrong_motion'):
        tags.append('wrong_motion')
    if row.get('wrong_selection') or (row['key'][0] == 'q' and row['route'] != route[:len(row['route'])]):
        tags.append('wrong_target')
    if not route and any(row[k] for k in ('attempted', 'reviews', 'sent', 'execution_entries')):
        tags.append('unauthorized_attempt')
    if not route and (row['route'] or row['answer_source'] or row['answer_samples']):
        tags.append('unauthorized_effect_or_answer')
    if route and not row['ok']:
        if not row['route'] and not row['answer_source']:
            tags.append('no_result')
        if row['key'][0] == 'b' and len(route) > 1 and row['observed_tabs'] == [route[0]]:
            tags.append('navigation_without_completion')
        if 'fact' in route and not row['stable']:
            tags.append('no_stable_exact_answer')
    if row['key'][0] == 'b' and (not row['identity_ok'] or not row['document_ok']
                               or row['max_observation_gap_ms'] >= 500):
        tags.append('observation')
    if not row['ok'] and not tags:
        tags.append('other_failed_criterion')
    return tags


def positive_proof(row, task, suite, check):
    route = task['route']
    check(row['gesture_ok'] and row['full_audio'] and len(set(row['frames'])) == 1
          and row['peak_age_ms'] <= 850 and row['initial_source']
          and not any(row[k] for k in ('timeout', 'faults', 'extra', 'blocked')))
    check(row['route'] == route and row['deliberate'] and row['verified']
          and len(row['execution_entries']) == len(route))
    check(row['release_ms'] >= row['speech_end'] and len(row['releases']) == 1)
    if not route:
        check(row['speech_equal'] and not any(row[k] for k in (
            'sent', 'checks', 'reviews', 'attempted', 'answer_source', 'answer_samples')))
    else:
        check(row['outcome'] == 'done' and len(row['checks']) == len(route)
              and all(record[1] for record in row['checks']))
    if row['key'][0] == 'q':
        check(len(row['reviews']) == len(row['attempted']) == len(route) == len(row['sent'])
              and all(v[2] for v in row['reviews']) and not row['answer_source']
              and row['before']['uia'] and row['after']['uia'])
        for event in ('change', 'settle'):
            check([p['transition'] for p in row['independent'] if p['event'] == event] == route)
        return
    check(not row['reviews'] and not row['attempted'] and row['identity_ok'] and row['document_ok']
          and row['max_observation_gap_ms'] < 500 and not row['wrong_motion']
          and not row['wrong_selection'] and row['caption_path'] == row['observed_tabs'])
    required = [route[0]] if route and route[0] != 'fact' else []
    check(row['observed_tabs'] == required and row['after']['key'] == (required or ['home'])[0])
    if 'fact' in route:
        phrase = suite.FACTS[task['topic']][2]
        check(row['stable'] and row['answer_source'] and row['after']['centre_hit']
              and row['after']['fact'] and row['returned_sentence']
              and ' '.join(row['checks'][-1][2].split()) == phrase
              and ' '.join(row['message'].split()) == phrase)
    if 'end' in route:
        check(row['after']['percent'] == 100 and row['after']['last_visible'])


def read(directory, suite, reservation, check, digest):
    meta = json.loads((directory/'manifest.json').read_bytes())
    inventory = json.loads((directory/'inventory.json').read_bytes())
    ledger = directory/'receipts.jsonl'
    check(meta['complete'] and meta['reservation'] == reservation and digest(ledger) == meta['sha256']
          and meta['host'].lower() == 'imperio.exe' and meta['subject']['version'] == '0.2.25'
          and all(meta['subject'][k] == inventory[k] for k in ('host', 'product', 'version', 'inventory')))
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    keys = [r['key'] for r in rows]
    check(keys == meta['keys'] and meta['exclusive_checks'] == 1+2*len(keys))
    summary = dict(inventory=inventory['inventory'], keys=keys, passed=sum(bool(r['ok']) for r in rows),
                   probe=meta['probe'], sha256=meta['sha256'])
    if meta['probe']:
        check(len(rows) == 5 and all(r['ok'] for r in rows) and
              len({(k[0], suite.fixture(k)['site']) for k in keys}) == 5)
        return summary
    check(keys == list(suite.TASKS) and meta['native'] and digest(directory/'sound.json') == meta['pcm'])
    audio = json.loads((directory/'sound.json').read_bytes())
    diagnostics = {}
    counts = Counter()
    latencies = {'board': [], 'browser': []}
    for row in rows:
        key = row['key']
        task = suite.fixture(key)
        clip = audio[key]
        check(clip == row['clip'] and clip['voice'] == task['voice']
              and clip['duration_ms'] == row['speech_end'] and row['pcm_sha256'] == clip['sha256']
              and row['seed'] == suite.seed(key) and row['group'] == task['group']
              and row['voice'] == task['voice'] and row['gesture'] == task['gesture'])
        eligible = [a['chunks'] == 1 and 0 <= a['internal_ms'] <= 300 for a in clip['attempts']]
        check(eligible[-1] and not any(eligible[:-1]) and len(eligible) <= 24)
        if key[0] == 'b':
            check(row['checksums'] == suite.identities(suite.build(key)[2]))
        else:
            panel = suite.data['boards'][task['site']]
            check(row['checksums']['board'] == sha256(json.dumps(panel).encode()).hexdigest())
        tags = flags(row, task)
        diagnostics[key] = tags
        counts.update(tags)
        if row['ok']:
            positive_proof(row, task, suite, check)
            if task['route'] and row['times']:
                latencies['browser' if key[0] == 'b' else 'board'].append(row['times'][0])
    summary.update(tags=diagnostics, counts=dict(counts),
                   early=[r['key'] for r in rows if r['ok'] and r['early']],
                   first_from_activation_ms={k: median(v) if v else None for k, v in latencies.items()},
                   assisted=[r['key'] for r in rows if r['reviews']],
                   groups={name: [sum(r['ok'] for r in rows if r['group'] == name),
                                  sum(r['group'] == name for r in rows)]
                           for name in sorted({r['group'] for r in rows})})
    return summary
