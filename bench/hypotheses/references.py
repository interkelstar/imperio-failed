"""Published Cirrus references and independent scoring. No application imports."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CIRRUS = HERE.parent/'cirrus_holdout'
TRIAL = CIRRUS/'evidence/trial'
SEAL = '138a1b32ac35c0d82abb7923de842aa10adedb847ec0ddbbc9abd3a3feb5778a'
MANIFEST = '367db74e98203ae3bba54091bf85880368a3a05a8e4c246a6c96454f57e72fde'
FRAME = 1280


def check(ok, reason='Unexpected replay data'):
    if not ok:
        raise RuntimeError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pinned(path, sha):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == sha, 'Unexpected '+path.name)
    return raw


def archive():
    seal = json.loads(pinned(CIRRUS/'seal.json', SEAL))
    for base, files in ((ROOT, seal['shared']), (CIRRUS, seal['study'])):
        for name, sha in files.items():
            pinned(base/name, sha)
    pinned(CIRRUS/'deck.json', seal['deck'])
    meta = json.loads(pinned(TRIAL/'manifest.json', MANIFEST))
    check(meta['complete'] and not meta['probe'] and meta['reservation'] == SEAL)
    pinned(CIRRUS/'audio.json', meta['bank'])
    ledger = list(map(json.loads, pinned(TRIAL/'receipts.jsonl', meta['sha256']).splitlines()))
    sys.path.insert(0, str(CIRRUS))
    try:
        import cirrus
    finally:
        sys.path.pop(0)
    suite = cirrus.verify(SEAL)
    with patch.object(cirrus.bank, 'BANK', CIRRUS/'audio.json'):
        info = cirrus.bank.audit(suite, SEAL)
    check(info == json.loads((TRIAL/'sound.json').read_bytes()))
    check(len(ledger) == 24 and list(suite.TASKS) == [r['key'] for r in ledger] == meta['keys'])
    for r in ledger:
        key = r['key']
        clip = info[key]
        check(clip == r['clip'])
        if r.get('kind') != 'dependency':
            check(r['full_audio'] and r['pcm_sha256'] == clip['sha256']
                  and r['speech_end'] == clip['duration_ms']
                  and r['frames'] == [ceil(clip['duration_ms']/40)]*3)
        else:
            check(suite.TASKS[key]['follows'] == r['blocked_by'])
    return cirrus, suite, info


def render(cirrus, suite, info):
    with patch.object(cirrus.bank, 'BANK', CIRRUS/'audio.json'):
        clips, meta = cirrus.bank.make(suite, SEAL, None, False)
    check(meta == info)
    waves = {}
    for key in suite.TASKS:
        wave, end, _ = clips[key]
        size = int(end*32)
        check(end == info[key]['duration_ms'] and 0 <= len(wave)-size < FRAME
              and len(wave) % FRAME == 0 and not any(wave[size:])
              and sha256(wave[:size]).hexdigest() == info[key]['attempts'][-1]['sha256']
              and sha256(wave).hexdigest() == info[key]['sha256'], 'PCM mismatch '+key)
        waves[key] = wave
    return waves


def reference(key, suite):
    task = suite.TASKS[key]
    group = task['group']
    if group in ('withdraw', 'report'):
        return 'negative', []
    if group == 'other':
        return 'missing', ['tab', 'read']
    cohort = 'dependent' if task['follows'] else 'independent'
    if key[0] == 'q':
        # A disclosure button in the original Qt form, not a UIA tree node.
        ops = ['press' if x == 'legend+' else 'check' if x.endswith('+') else
               'uncheck' if x.endswith('-') else 'select' for x in task['route']]
    elif key in suite.data['relative']:
        ops = [{1: 'next', -1: 'previous'}[suite.data['relative'][key]]]
    elif key in suite.data['absolute']:
        ops = [{0: 'first', 4: 'last'}[suite.data['absolute'][key]]]
    elif group == 'return':
        ops = ['back']
    else:
        ops = [{'fact':'read', 'end':'bottom'}.get(step, 'tab') for step in task['route']]
    check(ops)
    return cohort, ops


def words(text):
    return re.findall(r'[^\W_]+', text.casefold().replace('ё', 'е'))


def active(ops):
    return any(op not in ('wait', 'stop') for op in ops)


def score(r, suite):
    key = r['key']
    cohort, expected = reference(key, suite)
    speech = r['speech']
    last = speech[-1] if speech else None
    text = last and last['value']
    sealed = bool(text and text['sealed'])
    proposals = r['proposals']
    final = proposals[-1] if proposals else None
    available = bool(r['flushed'] is not None and sealed and not text['lost_guard']
                     and text['epoch'] == r['epoch'] and final and final['complete']
                     and final['key'] == last['key'] and not r['timeout'] and not r['faults'])
    orders = final['ops'] if available else None
    ready = max(last['ms'], final['ms'], r['flushed']) if available else None
    end = r['duration']
    # Time each partial at publication, without backdating for later evidence.
    current = [p for p in proposals if p['current'] and active(p['ops'])]
    early = [p for p in current if p['ms'] < end and not p['released']]
    positive = cohort in ('independent', 'dependent')
    return dict(key=key, cohort=cohort, expected=expected, final=orders,
                exact_text=bool(sealed and words(text['words']) == words(suite.TASKS[key]['words'])),
                sealed=sealed, lost_guard=bool(text and text['lost_guard']),
                bad_epoch=bool(text and text['epoch'] != r['epoch']),
                indirect=bool(available and final['indirect']),
                reused=bool(available and not final['sealed']),
                exact_shape=(orders == expected) if positive else None,
                final_active=active(orders or []), any_active=bool(current),
                first_text_ms=speech[0]['ms'] if speech else None,
                sealed_after_end_ms=last['ms']-end if sealed else None,
                first_any_ms=proposals[0]['ms'] if proposals else None,
                first_active_ms=current[0]['ms'] if current else None,
                first_complete_ms=next((p['ms'] for p in proposals if p['complete'] and p['current']), None),
                early_active=bool(early),
                early_complete_shape=positive and any(p['ops'] == expected and p['complete'] for p in early),
                early_mismatch=positive and any(p['ops'] != expected[:len(p['ops'])] for p in early),
                ready_ms=ready, after_end_ms=ready-end if available else None,
                after_release_ms=ready-r['release'] if available else None,
                since_seal_ms=ready-last['ms'] if available else None,
                peak_age_ms=max((a['age_ms'] for a in r['audio']), default=None),
                max_lag_ms=max(r['lag'], default=None), timeout=r['timeout'], faults=r['faults'])


def times(values):
    x = sorted(v for v in values if v is not None)
    return dict(n=len(x), median=median(x), p90=x[ceil(.9*len(x))-1], maximum=x[-1]) if x else dict(n=0)


def summarize(rows, suite, info):
    check(list(suite.TASKS) == [r['key'] for r in rows])
    for r in rows:
        clip = info[r['key']]
        check(r['duration'] == clip['duration_ms'] and r['expected_sha'] == clip['sha256']
              and r['frames'] == ceil(clip['duration_ms']/40) and not r['sent'] and not r['count']
              and r['empty_jobs'])
        if not r['faults']:
            check(r['decoded_sha'] == clip['sha256'] and r['frames'] == len(r['lag']) == len(r['audio'])
                  and r['samples'] == r['decoded'] == r['frames']*640
                  and max(a['age_ms'] for a in r['audio']) <= 850 and min(r['lag']) >= 0
                  and r['release'] >= r['frames']*40 and r['padding'] in (0, 4))
    scores = [score(r, suite) for r in rows]
    def group(part):
        counts = ('exact_text','sealed','lost_guard','bad_epoch','indirect','reused',
                  'final_active','any_active','early_active','early_complete_shape','early_mismatch',
                  'timeout','faults')
        delays = ('first_text_ms','sealed_after_end_ms','first_any_ms','first_active_ms',
                  'first_complete_ms','ready_ms','after_end_ms','after_release_ms','since_seal_ms',
                  'peak_age_ms','max_lag_ms')
        return dict(n=len(part), shapes=sum(s['exact_shape'] is not None for s in part),
                    exact_shapes=sum(s['exact_shape'] is True for s in part),
                    missing_final=[s['key'] for s in part if s['final'] is None],
                    **{k:sum(bool(s[k]) for s in part) for k in counts},
                    **{k:times(s[k] for s in part) for k in delays})
    cohorts = {k:group([s for s in scores if s['cohort'] == k])
               for k in ('independent','dependent','negative','missing')}
    return dict(all=group(scores), cohorts=cohorts, scores=scores,
                frames=sum(len(r['audio']) for r in rows),
                lag_over_frame=[s['key'] for s in scores if (s['max_lag_ms'] or 0) >= 40])
