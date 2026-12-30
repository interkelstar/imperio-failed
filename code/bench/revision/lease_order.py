"""Recount the published tab_pcm clocks. No model, application or arbitrary inputs."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

ARCHIVE = Path(__file__).resolve().parents[2]/'.local/independent'
# Only the three explicitly disclosed pairs in docs/desktop-latency.md.
CLOCKS = (
    ('aa6aa6d',
     'continuous-1798498348193323300.jsonl', 'fe95dbfd001d6b0206c3231ce8f9d4174257bd0efe4bf9ffbd9d11826b71ee9a',
     'overlap-1798498348185203500.jsonl', '065c3a16f257aaa37f8e658f08524b2868b5474041e5190878d3fbd59ee2ab2d'),
    ('0.2.25',
     'continuous-1798501726183088900.jsonl', 'da414f41af526b5647515a47ce635c25c385e0f212861f7bb640c0d5079e85a7',
     'overlap-1798501726174891800.jsonl', '02f31f95a4a9453afe881f519fa6932b4c1f4c475777251c8cfc0a98f6ab5f80'),
    ('0.2.26',
     'continuous-1798503867630028200.jsonl', '0aa6486c5f22cb103271459ac8360535395eea1130cfc154ae456a70e2411770',
     'overlap-1798503867625031200.jsonl', '84af9bb00d07dd059a638e18ca096d01fa594e58ca18d6bb5840fcb52c923394'),
)


def load(name, pin):
    path = ARCHIVE/name
    assert path.resolve(strict=True) == path
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    rows = [json.loads(s) for s in raw.splitlines()]
    assert len(rows) == 10
    return rows


def episode(outcome, trace, pcm):
    key = outcome['case']['key']
    end = outcome['speech_end']
    assert trace['key'] == key and end == trace['speech_end'] and outcome['times'] == trace['times']
    assert trace['digest'] == outcome['pcm_sha256'] == pcm.setdefault(key, outcome['pcm_sha256'])
    assert outcome['full_audio'] and outcome['peak_age_ms'] < 850 and not outcome['faults']
    # continuous/check.py rescored c05 after the timing wrapper returned.
    # The outer result owns scoring. Both raw clocks share the activation.
    assert trace['outcome'] == outcome['ok'] or key == 'c05'
    speech = [e for e in outcome['events'] if e[1] == 'speech']
    assert len(speech) > 1 and sum(e[2][1] for e in speech) == 1 and speech[-1][2][1]
    assert all(left[0] <= right[0] for left,right in zip(speech, speech[1:]))
    seal, _, (words, _) = speech[-1]
    assert seal >= end
    events = sorted(trace['events'], key=lambda e:e[0])
    asks = [e for e in events if e[1] == 'ask']
    plans = [e for e in asks if e[2] == 'PRIME']
    early = [e for e in asks if e[2] in ('ATTRIBUTION','WITHDRAWAL') and e[0] < end]
    shots = [e for e in events if e[1] == 'attempting']
    assert all(e[0] >= end for e in shots)
    result = dict(key=key, live=[], plans=len(plans), complete=sum(e[4] for e in plans),
                  before=sum(e[0] < end for e in plans), sealed_lag=seal-end,
                  exact=any(e[2][0] == words for e in speech[:-1]),
                  same_letters=any(letters(e[2][0]) == letters(words) for e in speech[:-1]))
    if not shots:
        assert not early
        return result
    attempt, _, op = shots[0]
    assert outcome['ok'] and outcome['times'] and outcome['times'][0] >= attempt
    issued, = [e[0] for e in events if e[1:] == ['issued',op] and e[0] <= attempt]
    chain = [e for e in asks if seal <= e[0] < issued]
    assert all(e[4] for e in chain) and chain[0][2] == 'PRIME'
    assert all(left[3] <= right[0] for left,right in zip(chain[1:], chain[2:]))
    checks = [e for e in chain if e[2] in ('ATTRIBUTION','WITHDRAWAL')]
    assert [e[2] for e in checks] == ['ATTRIBUTION','WITHDRAWAL'] * (len(checks)//2)
    assert checks and checks[-1] == chain[-1] and checks[-1][3] <= issued
    # One sealed attribution call started inside PRIME. Exclude the
    # intersection to avoid charging an apparent wait twice.
    if chain[0][3] > chain[1][0]:
        assert chain[1] == checks[0] and chain[0][3] < chain[1][3]
        result['sealed_overlap'] = chain[0][3]-chain[1][0]
    votes = checks[1][3] - max(checks[0][0],chain[0][3])
    guard = attempt-issued
    result.update(votes=votes, guard=guard, lag=outcome['times'][0]-end)
    for vote in early:
        start = vote[0]
        assert vote[2] == 'ATTRIBUTION' and not vote[4] and op == 'tab'
        apply, = [e for e in events if e[1:3] == ['apply',op] and e[0] <= start <= vote[3] <= e[3]]
        assert apply[0] < end
        simultaneous = [e for e in plans if e[0] <= start < e[3]]
        assert len(simultaneous) <= 1
        # A repeated boundary alone is not a changed speech input.
        index = max(i for i,e in enumerate(speech) if e[0] <= start)
        change = next(e for e in speech[index+1:] if e[2] != speech[index][2])
        close = min(end,change[0])
        budget = close-start
        sample = dict(budget=budget, cap=budget-guard, margin=budget-votes-guard)
        if simultaneous:
            plan, = simultaneous
            assert plan[5] and plan[5][0] <= start
            assert not any(plan[0] < e[0] <= start for e in speech)
            sample.update(overlap=min(vote[3],plan[3])-start,
                          callback_gap=start-plan[5][0], finished=plan[4],
                          complete_room=close-plan[3] if plan[4] else None,
                          strict=close-plan[3]-guard if plan[4] else None)
        result['live'].append(sample)
    if op == 'tab' and len(chain) == 3:
        # Ignore cases with additional model work or a second speech reading.
        # Even with identical model times the first chunk is an optimistic
        # proxy for an unambiguous primitive, never proof of one.
        token, = chain[0][5]
        result['pre_issue'] = min(chain[0][3]-token, issued-checks[-1][3])
        assert result['pre_issue'] >= 0
    return result


def letters(text):
    return ''.join(c for c in text.casefold() if c.isalnum())


def summarize(label, rows):
    assert len({r['key'] for r in rows}) == 10
    live = [dict(key=r['key'],**w) for r in rows for w in r['live']]
    active = [r for r in rows if 'lag' in r]
    simple = [r for r in rows if 'pre_issue' in r]
    overlap = [w for w in live if 'overlap' in w]
    matched = [w for w in overlap if w['finished']]
    print(label, 'plans, complete, opened before end, live attribution, concurrent, completed concurrent plan',
          *(sum(r[k] for r in rows) for k in ('plans','complete','before')), len(live), len(overlap), len(matched))
    print('equal final, equal letters, median seal lag',
          sum(r['exact'] for r in rows), sum(r['same_letters'] for r in rows),
          round(median(r['sealed_lag'] for r in rows),2))
    print('live key, simultaneous ms, room from attribution, less guard, less votes, completed-plan room, less guard')
    for w in live:
        print(w['key'], *(round(w[k],2) if w.get(k) is not None else '-'
                         for k in ('overlap','budget','cap','margin','complete_room','strict')))
    print('combined veto cost vs fitting concurrent calls, reserving final guard only')
    print({v:sum(w['cap'] > v for w in overlap) for v in (0,100,200,250,280,300,400)})
    print('concurrent call overlap median, max, max first-token gap',
          round(median(w['overlap'] for w in overlap),2), round(max(w['overlap'] for w in overlap),2),
          round(max(w['callback_gap'] for w in overlap),2))
    print('post-seal simple first tabs, optimistic pre-issue overlap ms',
          {r['key']:round(r['pre_issue'],2) for r in simple})
    print('sealed plan-attribution intersection ms',
          {r['key']:round(r['sealed_overlap'],2) for r in rows if 'sealed_overlap' in r})
    print('simple median, all first effects median with excluded savings zero, pooled first visible medians before/after',
          round(median(r['pre_issue'] for r in simple),2),
          round(median(r.get('pre_issue',0) for r in active),2),
          round(median(r['lag'] for r in active),2),
          round(median(r['lag']-r.get('pre_issue',0) for r in active),2))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Checks required')
    pcm = {}
    for label, speech, a, overlap, b in CLOCKS:
        series = [episode(x,y,pcm) for x,y in zip(load(speech,a),load(overlap,b),strict=True)]
        summarize(label, series)
    assert len(pcm) == 10
