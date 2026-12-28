"""Offline sensitivity analysis of a longer scheduling witness, not a controller.

Only the archived coissue run and its two already published synthetic ASR
journals are read. The retrospective clause annotation is for scoring only.
No inference, user input, window, package discovery or benchmark launch.
"""
import hashlib
import json
from math import inf
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'latency'))
import windows  # Standard-library-only archived speech annotations and validation.


DIGEST = '338b2fa7724fcf94425de048b74a82eb601634cd7335ce0206402bbb9d1284ec'
CASES = {'b74': 'tab', 'b77': 'tab', 'b97': 'down'}
TOTAL = 208.0  # Separate lab median. Never a measured preflight duration.
BUDGETS = (0., 100., TOTAL * 2/3, TOTAL, 300.)


def require(condition):
    if not condition:
        raise ValueError('Input or timeline mismatch')


def data():
    raw = (HERE / 'evidence/coissue-full.jsonl').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST)
    log = [json.loads(line) for line in raw.splitlines()]
    source = {r['case']['key']: r for n, *spec in windows.SERIES if n in (6, 7)
              for r in windows.load(*spec) if r['case']['key'] in CASES}
    for key in CASES:
        def part(group, mode):
            row, = (r for r in log if (r['group'], r.get('mode'), r.get('case')) == (group, mode, key))
            return row
        yield (source[key], part('episode', 'coissue'),
               part('uninterrupted', 'coissue')['events'], part('uninterrupted', 'serial')['events'])


def reconstruct(row, summary, joint, serial):
    key = row['case']['key']
    end = row['speech_end']
    speech = [(t, args) for t, kind, args in row['events'] if kind == 'speech']
    seal, (final, closed) = speech[-1]
    require(row['full_audio'] and closed and seal >= end and not any(x[1] for _, x in speech[:-1]))
    live = []
    for t, (text, _) in speech:
        if t < end and len(text) >= 5 and (not live or live[-1][1] != text):
            live.append((t, text))
    count = len(live)
    require(count == summary['updates'] == len(joint)-1 == len(serial)-1)
    deadlines = [t for t, _ in live[1:]] + [end]
    timed = {r['index']: r for r in summary['events'] if not r['sealed']}
    require(len(timed) == summary['tried'])
    for i, (start, _) in enumerate(live):
        require(start < deadlines[i])
        a, b = joint[i], serial[i]
        require(a['index'] == b['index'] == i and a['onset'] == b['onset'] == 0
                and a['coissued'] and a['plan'] == b['plan'] and a['op'] == b['op']
                and a['joint_label'] in ('A', 'B') and a['joint_ready'] >= a['started'])
        if i in timed:
            r = timed[i]
            require(r['onset'] == start and r['deadline'] == deadlines[i]
                    and start <= r['started'] < deadlines[i])
    n = windows.REVOKED[key] if key in windows.REVOKED else windows.MOVES[key][1]
    annotation = windows.windows(speech, end, windows.words(final)[:n])
    first = end - annotation['left']
    starts = {t for _, t, _ in annotation['pairs']}
    require(len(starts) == summary['windows'])
    return live, deadlines, timed, first, starts


def earliest(r):
    """Same first-tool/A/HERE opportunity clock as coissue.py."""
    if 'joint_ready' in r and r['joint_label'] == 'A' and 'checked' in r:
        return max(r['joint_ready'], r['checked'])
    return r.get('after_veto', inf)


def inherited_lag(prior, i, live, deadlines, joint, charge):
    """Sensitivity to non-preemptible first batches while a witness survives.

    Start free at the prior expiry. Serve every still-live extension, latest
    only, and give cancellation zero cleanup cost. Only model a run of first
    batches that all expire before their first result. Otherwise we would
    need a new measurement of later batches, plan conflicts and eviction.
    """
    available = deadlines[prior]
    for j in range(prior+1, i):
        begin = max(available, live[j][0])
        if begin >= deadlines[j]:
            continue
        if not windows.extends(live[prior][1], live[j][1]):
            return None
        ctl = joint[j]
        batch = ctl['cost']['first_batch_us']/1000
        if begin + batch <= deadlines[j]:
            return None
        available = begin + (batch if charge == 'batch' else ctl['joint_ready']-ctl['started'])
    return max(0., available-live[i][0])


def analyze(row, summary, joint, serial):
    key = row['case']['key']
    wanted = CASES[key]
    end = row['speech_end']
    live, deadlines, timed, first, starts = reconstruct(row, summary, joint, serial)
    correction = None
    if key in windows.REVOKED:
        require(len(row['case']['phrase']) == 2 and row['clip_info'][0]['duration_ms'] == row['first_end'])
        correction = row['first_end'] + row['case']['gap']
    raw, observed, outside, projected = [], [], [], []
    for i, (start, words) in enumerate(live):
        due = deadlines[i]
        previous = [j for j in range(max(0, i-7), i) if windows.extends(live[j][1], words)]
        used = [j for j in previous if j in timed and timed[j]['fresh'] and timed[j]['op'] == wanted]
        r = timed.get(i)
        current = r and r['fresh'] and r['op'] == wanted
        def finished(j):
            return (timed[j].get('plan') == [wanted] and
                    timed[j].get('after_veto', inf) < deadlines[j])
        if start not in starts:
            # Do not silently drop pre-anchor exposures on retracted requests.
            if used and current:
                ready = earliest(r)
                outside.append(dict(pair=[used[-1], i], complete_A_prior=any(map(finished, used)),
                                    ready=ready if ready < inf else None,
                                    margin=due-ready if ready < inf else None,
                                    after_correction=ready-correction if correction and ready < inf else None))
            continue
        eligible = [j for j in previous if live[j][0]+1e-6 >= first]
        require(eligible)
        witnesses = [j for j in used if j in eligible]
        if witnesses and current:
            raw.append(i)
            if earliest(r) < due:
                observed.append(i)
        # Give every annotated extension its own idle joint lane, even when
        # it was skipped, and first allow a perfect witness for free. Then
        # require a timely measured-duration or actually observed first vote.
        cost = joint[i]
        if cost['op'] != wanted or cost['joint_label'] != 'A' or 'checked' not in cost:
            continue
        require(wanted != 'down' or (cost['here'] == 'HERE' and cost['checked'] >= cost['source']))
        require(cost['checked'] >= cost['tool'])
        ideal_prior = any(
            v[j]['op'] == wanted and v[j]['tool']-v[j]['started'] < deadlines[j]-live[j][0]
            for j in eligible for v in (serial, joint))
        early = earliest(cost) - cost['started']
        late = cost['after_veto'] - cost['started']
        wait = r['started'] - start if r else inf
        detail = dict(index=i, width=due-start, measured_prior=ideal_prior,
                      observed_prior=witnesses, joint_ms=early, collect_ms=late,
                      immediate=due-start-early)
        if r and witnesses:
            detail.update(lag=wait, retained=due-start-wait-early, collect=due-start-wait-late,
                          to_end=end-start-wait-early, after_full_call=due-start-wait-early-TOTAL,
                          after_two_thirds=due-start-wait-early-TOTAL*2/3)
            stronger = [j for j in witnesses if finished(j)]
            detail['complete_A_prior'] = stronger
            if stronger and due > start+early:
                for block in ('batch', 'label'):
                    lag = inherited_lag(stronger[-1], i, live, deadlines, joint, block)
                    if lag is not None:
                        detail[block+'_lag'] = lag
                        detail[block+'_margin'] = due-start-lag-early
        projected.append(detail)
    require(len(raw) == summary['paired'] and not observed)
    print(key, 'annotated windows', len(starts), 'raw end indices', raw,
          'observed cleared', observed, 'outside annotation', outside)
    print('nominal correction onset', correction, 'ms')
    for p in projected:
        if p['immediate'] > 0 or p['index'] in raw:
            print({k: round(v, 2) if isinstance(v, float) else v for k, v in p.items()})
    for field, gate in [('immediate', None), ('immediate', 'measured_prior'),
                        ('retained', None), ('collect', None)]:
        margins = [p[field] for p in projected if field in p and (not gate or p[gate])]
        print(field, gate or '-', 'best', round(max(margins), 2) if margins else None,
              'number strictly above budgets', [sum(value > t for value in margins) for t in BUDGETS])
    return projected


def main():
    print('Budget ms', [round(t, 2) for t in BUDGETS])
    rows = {r['case']['key']: analyze(r, *args) for r, *args in data()}
    for field in ('immediate', 'retained', 'collect'):
        print('Positive episodes', field, [sum(any(p.get(field, -inf) > b for p in values)
              for key, values in rows.items() if key not in windows.REVOKED) for b in BUDGETS])


if __name__ == '__main__':
    main()
