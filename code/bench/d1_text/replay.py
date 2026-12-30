r"""D1-2B text-only shadow replay. No media, observations or input authority.

    .local\py\python.exe -I -B -X utf8 bench\d1_text\replay.py
    .local\py\python.exe -I -B -X utf8 bench\d1_text\replay.py --measure [--cpu]

No arguments audits the archived publications and small metadata only.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter as clock, sleep, time_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOME = ROOT / '.local/d1-text'
MANIFEST = '6bc7e0d2e7679e6e992270a6e036cbc1031f364bfed83f4927d3d173b95bb329'
CATALOG = '9e954654df820a308d24bbaf9c3e229a52ad01fd91b5ae4ecb5a0d54d71470d9'
sys.path.insert(0, str(HERE.parent / 'omni'))
from grounded import PINS, cases, emit, questions, timings


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def metadata():
    manifest = HOME / 'MANIFEST.sha256'
    catalog = ROOT / '.local/next-decision/bin/model_list.json'
    for path, digest in ((manifest, MANIFEST), (catalog, CATALOG)):
        check(path.resolve(strict=True) == path and sha256(path.read_bytes()).hexdigest() == digest,
              'Unexpected ' + path.name)
    spec = json.loads(catalog.read_bytes())['models']['d1']['2b']
    names = [s.split('  ')[1] for s in manifest.read_text('ascii').splitlines()]
    model = HOME / 'models/D1-2B-NPU2'
    check(spec['name'] == model.name and len(names) == len(set(names)) == 8
          and set(names) == set(spec['files']), 'Unexpected d1:2b package')
    sizes = []
    for name in names:
        path = model / name
        check(path.name == name and path.resolve(strict=True) == path and path.is_file(), 'Bad path')
        sizes.append(path.stat().st_size)
    check(sum(sizes) == spec['size'], 'Unexpected package size')

    rows = [c for source in PINS for c in cases(source)]
    check(len(rows) == len({c.key for c in rows}) == 71, 'Unexpected case set')
    for c in rows:
        check(c.speech and c.speech[-1][2] and c.speech[-1][0] >= c.end
              and all(isinstance(s, str) and s.strip() for _, s, _ in c.speech)
              and all(not a[2] and 0 <= a[0] < b[0] for a, b in zip(c.speech, c.speech[1:])),
              'Incomplete ASR history')
    streams = [c for c in rows if c.cuts]
    slots = [t < c.end for c in streams for t, _, _ in c.speech[:-1]]
    def moves(group):
        return sum(c.target is not None for c in group)

    check((moves(rows), len(streams), moves(streams), len(slots), sum(slots)) == (41, 29, 13, 488, 471),
          'Unexpected publication counts')
    emit(stage='design', model='d1:2b', manifest=MANIFEST, finals=len(rows), moves=moves(rows),
         streams=len(streams), stream_moves=moves(streams), pre_end=sum(slots),
         late_nonfinal=len(slots)-sum(slots), max_scored_calls=len(rows)+len(slots),
         streamed_kinds=Counter(c.kind for c in streams))
    return rows


def ask(query, strip, words):
    state = dict(strip['state'], current_russian_transcript=words)
    reply = query(dict(state=state, questions=strip['questions']))
    destination = reply['answers']['destination']
    raw = destination['choice']
    probs = destination['probabilities']
    veto = float(reply['answers']['withhold']['noul'])
    keys = state['browser_tabs_left_to_right']
    check(set(probs) == set(keys) | {'stay'} and raw in probs
          and all(0 <= float(p) <= 1 for p in (*probs.values(), veto)), 'Malformed D1 reply')
    p = float(probs[raw])
    top = None if raw in ('stay', state['selected']) else keys.index(raw)
    return dict(raw=raw, top=top, joint=top if p >= .5 and veto < .5 else None,
                current=raw == state['selected'], p=p, stay=float(probs['stay']), veto=veto,
                tokens=reply['usage']['input_tokens'])


def lane(c, decide, sample=None, *, catalog_ms=0.):
    """Real-time D1, or projected single-lane CPU service when sample is absent."""
    i = 0 if c.cuts else len(c.speech)-1
    offset = c.speech[i][0]
    origin = clock()
    free = catalog_ms
    steps = {}
    while i < len(c.speech):
        begin = max(free, c.speech[i][0])
        if sample is not None:
            while (delay := (begin-offset)/1000 - (clock()-origin)) > 0:
                sleep(delay)
            begin = offset + (clock()-origin)*1000
        # Consume everything that was published while the previous call was busy.
        while i+1 < len(c.speech) and c.speech[i+1][0] <= begin:
            i += 1
        published, words, _ = c.speech[i]
        start = clock()
        answer = decide(words)
        done = clock()
        ms = (done-start)*1000
        free = offset+(done-origin)*1000 if sample is not None else begin+ms
        steps[i] = dict(published=published, begin=begin, ready=free, ms=ms, **answer)
        if sample is not None:
            sample()
        i += 1
    return steps


def growing(old, new):
    if not old or not new.startswith(old):
        return False
    suffix = new[len(old):].lstrip('.,!?…:;')
    return bool(suffix and suffix[0].isspace() and any(ch.isalnum() for ch in suffix))


def hits(c, steps, rule):
    """An intervening publication always breaks an adjacent pair."""
    prev = None
    for i, step in steps.items():
        if i == len(c.speech)-1:
            break
        until = min(c.speech[i+1][0], c.end)
        dest, ready = step[rule], step['ready']
        if dest is None or ready >= until:
            prev = None
            continue
        yield 'single', dest, ready, until
        if prev == (i-1, dest):
            old, new = c.speech[i-1][1], c.speech[i][1]
            if old != new and new.startswith(old):
                yield 'pair', dest, ready, until
                if growing(old, new):
                    yield 'word_pair', dest, ready, until
                    if ready+150 < until:
                        yield 'word_pair_150', dest, ready, until
        prev = i, dest


def audit_pairs():
    c = SimpleNamespace(end=900, speech=((100, 'a', False), (300, 'a b', False),
                                        (600, 'a b c', False), (920, 'a b c', True)))

    def modes(*answers):
        steps = {i: dict(ready=t, vote=0) for i, t in answers}
        return [v[0] for v in hits(c, steps, 'vote')]

    check(modes((0, 150), (1, 449)) == ['single', 'single', 'pair', 'word_pair', 'word_pair_150']
          and modes((0, 150), (1, 450)) == ['single', 'single', 'pair', 'word_pair']
          and modes((0, 150), (2, 650)) == ['single', 'single']
          and modes((0, 300), (1, 400), (2, 900)) == ['single']
          and not growing('a', 'ab') and not growing('a', 'a'), 'Broken freshness rule')


def summarize(source, data, rule):
    counts = Counter()
    kinds = {}
    risk, clean = {}, {}
    leads, slack = [], []
    for c, steps in data:
        group = kinds.setdefault(c.kind, Counter())
        final = steps[len(c.speech)-1][rule]
        if c.target is None:
            field = 'correct_stay' if final is None else 'false_switch'
        else:
            field = 'miss' if final is None else 'exact' if final == c.target else 'wrong_tab'
        counts[field] += 1
        group[field] += 1
        if not c.cuts:
            continue
        votes = list(hits(c, steps, rule))
        for mode in ('single', 'pair', 'word_pair', 'word_pair_150'):
            right = [(t, limit) for m, dest, t, limit in votes if m == mode and dest == c.target]
            wrong = [t for m, dest, t, _ in votes if m == mode and dest != c.target]
            if wrong:
                risk.setdefault(mode, []).append(c.key)
                counts[mode+('_false' if c.target is None else '_wrong')] += 1
                group[mode+'_risk'] += 1
                if c.repair_onset is not None and max(wrong) >= c.repair_onset:
                    counts[mode+'_risk_after_onset'] += 1
            if right:
                counts[mode+'_right'] += 1
                if final == c.target and not wrong:
                    clean.setdefault(mode, []).append(c.key)
                    counts[mode+'_consistent'] += 1
                    group[mode+'_consistent'] += 1
                    if mode == 'word_pair_150':
                        t, limit = right[0]
                        leads.append(c.end-t)
                        slack.append(limit-t)
    emit(stage='scores', source=source, rule=rule, counts=counts, by_kind=kinds, risk=risk,
         consistent=clean, reserved_lead_ms=timings(leads), reserved_slack_ms=timings(slack))
    return (counts['exact'] >= 21 and not counts['wrong_tab'] and not counts['false_switch']
            and counts['word_pair_150_consistent'] >= 7 and not risk.get('word_pair'))


def service(source, data):
    final = [s[len(c.speech)-1] for c, s in data]
    attempts = [(c, i, v) for c, s in data for i, v in s.items() if i < len(c.speech)-1]
    live = [v for c, i, v in attempts if v['ready'] < min(c.end, c.speech[i+1][0])]
    emit(stage='service', source=source, prefix_calls=len(attempts), skipped=488-len(attempts),
         live=len(live), late=len(attempts)-len(live), warm_final_ms=timings(v['ms'] for v in final),
         prefix_ms=timings(v['ms'] for _, _, v in attempts),
         wait_ms=timings(v['begin']-v['published'] for _, _, v in attempts),
         final_since_publication_ms=timings(v['ready']-v['published'] for v in final),
         after_speech_ms=timings(v['ready']-c.end for (c, _), v in zip(data, final, strict=True)),
         current_final=sum(bool(v.get('current')) for v in final))


def cpu_comparison(data):
    """Retrospective agreement on the identical publication. No live FLM."""
    import onnxruntime as ort
    ort.disable_telemetry_events()
    from next_relevance import Encoder, Retrieval
    from desk_match import TabIndex
    enc = Retrieval()
    enc.comparison = Encoder()
    check(all(e.model.get_providers() == ['CPUExecutionProvider'] for e in (enc, enc.comparison)),
          'Unexpected CPU provider')
    cpu, joint, indexing = [], [], []
    for c, d1 in data:
        start = clock()
        tabs = tuple(SimpleNamespace(name=t, key=i, selected=i == c.active, complete_name=True)
                     for i, t in enumerate(c.titles))
        scene = SimpleNamespace(tabs=tabs, private=False, incomplete=False)
        index = TabIndex.create(scene, enc, lambda: True)
        check(index is not None, 'Invalid CPU index')
        indexing.append((clock()-start)*1000)

        def rank(words):
            match = index.rank([words], lambda: True)[words]
            return dict(tab=match.key if match is not None else None)

        steps = lane(c, rank, catalog_ms=indexing[-1])
        cpu.append((c, steps))
        agreed = {}
        for i, s in steps.items():
            if i in d1:
                agreed[i] = dict(ready=max(s['ready'], d1[i]['ready']),
                                 **{k: s['tab'] if s['tab'] == d1[i][k] else None
                                    for k in ('top', 'joint')})
        joint.append((c, agreed))
        emit(stage='cpu_case', key=c.key, catalog_ms=indexing[-1], steps=steps)
    emit(stage='catalog', ms=timings(indexing))
    service('cpu', cpu)
    summarize('cpu', cpu, 'tab')
    for rule in ('top', 'joint'):
        summarize('same_publication_agreement', joint, rule)


def measure(rows, cpu):
    sys.path.insert(0, str(ROOT / 'src'))
    from runner import NetworkCheck, psutil, serve
    from next_accel_probe import counters
    data = []
    path = HOME / f'replay-{time_ns()}.jsonl'
    emit(stage='journal', name=path.name)
    with path.open('x', encoding='utf8', newline='\n') as journal:
        with NetworkCheck(psutil.Process()), serve(text_digest=MANIFEST) as (child, query):
            start = clock()
            ask(query, questions(('A', 'B'), 0, None), 'Hello')
            emit(stage='warmup', cold_ms=(clock()-start)*1000)
            start, times, peak = clock(), child.cpu_times(), 0
            with counters(child.pid) as sample:
                for c in rows:
                    strip = questions(c.titles, c.active, c.previous)
                    steps = lane(c, lambda words: ask(query, strip, words), sample)
                    data.append((c, steps))
                    peak = max(peak, child.memory_info().rss)
                    record = dict(series=c.series, key=c.key, kind=c.kind, active=c.active,
                                  target=c.target, end=c.end, repair_onset=c.repair_onset, steps=steps)
                    journal.write(json.dumps(record, allow_nan=False)+'\n')
                    journal.flush()
                    emit(stage='progress', case=c.key, n=len(data), calls=len(steps))
            used = child.cpu_times()
            emit(stage='resource', seconds=clock()-start, sample_peak_mib=round(peak/2**20),
                 cpu_seconds=used.user+used.system-times.user-times.system)
    emit(stage='completed', name=path.name, sha256=sha256(path.read_bytes()).hexdigest())
    service('d1:2b', data)
    summarize('d1:2b', data, 'top')
    passed = summarize('d1:2b', data, 'joint')
    emit(stage='screen', eligible_for_independent_study=passed)
    if cpu:
        with NetworkCheck(psutil.Process()):
            cpu_comparison(data)


if __name__ == '__main__':
    if (not sys.flags.isolated or not sys.flags.dont_write_bytecode or not sys.flags.utf8_mode
            or not __debug__ or Path(sys.executable).resolve() != ROOT / '.local/py/python.exe'
            or sys.argv[1:] not in ([], ['--measure'], ['--measure', '--cpu'])):
        raise SystemExit(__doc__)
    audit_pairs()
    rows = metadata()
    if sys.argv[1:]:
        measure(rows, '--cpu' in sys.argv)
