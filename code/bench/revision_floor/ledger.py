"""Published synthetic clocks. Do not inspect any other local journals."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'bench/admission/report.py': 'd88979d3fe480b80af5be71ff45f9a643f6531da65eefac33654a85d97d20a5f',
    'bench/engine/revisions.py': 'de123d92f98075dbcda55f9aad3d627340d237d98e40787f786ec69ef2ee0e34',
    'bench/retire_slots/run.py': '64f4ebcf83e5da51aa2d1f52aab6359b6040819f0a33167403061a8ba44febf0',
    'bench/retire_slots/variant.py': 'dacfd630d96a5329309c6042b5244455ce514cb70df03cc6ad5d05363e527d5e',
    'bench/retire_slots/inert.py': 'efa82d72d977b17d70940a003045e8da108cd10944a58edbd68387097c317a3a',
}
JOURNAL = '.local/parallel-1798517685299075200.jsonl'
COMPASS = '077bf6565c71cfcf4a21b9a23f4f8adce02fea0036f81437ec66d8979f450a6d'
TARGET = dict(left='previous', right='next', first='first', last='last',
              up='up', down='down', top='top', bottom='bottom')


def pin(name):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    data = p.read_bytes()
    if name == JOURNAL:
        assert sha256(data).hexdigest() == COMPASS
    else:
        data = data.replace(b'\r\n', b'\n')
        assert sha256(data).hexdigest() == PINS[name], name
    return data.decode()


def dispatch():
    source = ast.parse(pin('bench/engine/revisions.py'))
    values, = [ast.literal_eval(n.value) for n in source.body if isinstance(n, ast.Assign)
               and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'REVISIONS']
    assert len(values) == 18
    return {f'dispatch-{i}':words for i, words in enumerate(values)}


def compass(prompts):
    rows = list(map(json.loads, pin(JOURNAL).splitlines()))
    assert len(rows) == 80 and sum(len(r['windows']) for r in rows) == 9
    cases = []
    for r in rows:
        assert r['complete'] and not r['faults'] and not r['audio_fault'] and r['peak'] < 850
        key = f"{r['mode']}-{r['key']}"
        target = TARGET.get(r['kind'])
        scope = r['mode']+('-positive' if target else '-control')
        stamps = r['updates']
        end = min(r['ms'], r['released'])
        opened, every = [], []
        for i, (at, _, epoch, words, sealed) in enumerate(stamps):
            if sealed or at >= end:
                break
            due = min(end, stamps[i+1][0]) if i+1 < len(stamps) else end
            # Deliberately generous exposure clock. Unlike the published
            # opportunities, it assumes no decision cost for any prior vote.
            if any(not s and ep == epoch and len(old) >= 5 and words.startswith(old)
                   and any(ch.isspace() for ch in words[len(old):])
                   for _, _, ep, old, s in stamps[:i]):
                every.append(due-at)
        for w in r['windows']:
            seq = w['seq']
            at, _, _, words, sealed = stamps[seq-1]
            assert not sealed and at <= w['at'] and w['until'] <= end
            assert seq == len(stamps) or w['until'] <= stamps[seq][0]
            name = f'{key}-{seq}'
            prompts[name] = words
            opened.append(dict(name=name, width=w['until']-at, after_votes=w['until']-w['at']))
        if key == 'split-21':
            # Check the failed intervention and the adjacent full readings.
            # Do not feed the segment, expected operation or timing to E4B.
            assert [w['seq'] for w in r['windows']] == [13] and len(stamps) == 16
            for seq in (12,14,15,16):
                prompts[f'{key}-{seq}'] = stamps[seq-1][3]
        cases.append(dict(group=scope, key=key, expected=target,
                          windows=opened, raw_max=max(every, default=0)))
    assert sum(c['expected'] is not None for c in cases) == 48
    assert sum(c['group'] == 'whole-positive' for c in cases) == 24
    return cases


def cirrus(prompts, exhaustive):
    pin('bench/admission/report.py')
    sys.path.insert(0, str(ROOT/'bench/admission'))
    import report
    assert Path(report.__file__).resolve() == ROOT/'bench/admission/report.py'
    turns, _ = report.cirrus()
    cases = []
    for turn in turns:
        seconds = sorted({j for _,j in report.scored(turn)})
        correct = {j for _,j in report.scored(turn, exact=True)}
        windows = []
        for j in seconds:
            stamp = turn.live[j]
            windows.append(dict(name=f'{turn.key}-{j}', width=stamp.due-stamp.start,
                                exact=j in correct, index=j))
        if windows:
            widest = max(windows, key=lambda x:x['width'])
            for w in windows if exhaustive else [widest]:
                prompts[w['name']] = turn.live[w['index']].words
        cases.append(dict(group='Cirrus', key=turn.key, expected='tab', windows=windows))
    assert len(cases) == 11 and sum(len(c['windows']) for c in cases) == 89
    return cases


def workload(exhaustive):
    prompts = dispatch()
    cases = compass(prompts) + cirrus(prompts, exhaustive)
    assert len(prompts) == (120 if exhaustive else 38)
    assert all(isinstance(s, str) and s.strip() for s in prompts.values())
    return prompts, cases


def summarize(clocks, measured, cost):
    """Free first witness, idle worker. Timings are strictly before expiration."""
    out = {}
    for name in sorted({c['group'] for c in clocks}):
        cases = [c for c in clocks if c['group'] == name]
        by_key = []
        for c in cases:
            windows = c['windows']
            known = [w for w in windows if w['name'] in measured]

            def at(w):
                return measured[w['name']]

            timing = [w for w in known if at(w)['elapsed']+150 < w['width']]
            allowed = [w for w in timing if c['expected'] and not at(w)['speaker']
                       and not at(w)['withdrawal'] and at(w)['orders'][:1] == [c['expected']]]
            row = dict(key=c['key'], slots=len(windows), measured=len(known),
                       max_ms=round(max((w['width'] for w in windows), default=0.), 3),
                       free_ui=any(at(w)['elapsed'] < w['width'] for w in known),
                       timed=bool(timing), aligned=bool(allowed),
                       possible=bool(timing) or any(w['name'] not in measured and w['width'] > 150
                                                    for w in windows),
                       fastest=any(cost+150 < w['width'] for w in windows))
            if name == 'Cirrus':
                row['exact_timed'] = any(w['exact'] for w in timing)
            else:
                row['after_votes'] = any(at(w)['elapsed']+150 < w['after_votes'] for w in known)
                row['all_updates_fastest'] = cost+150 < c['raw_max']
            by_key.append(row)
        flags = {k:sum(r[k] for r in by_key) for k,v in by_key[0].items() if type(v) is bool}
        out[name] = dict(episodes=len(cases), counts=flags, details=by_key)
    return out
