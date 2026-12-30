r"""Offline shadow intersections of D1 proposals and exact ASR revisions.

    .local\py\python.exe -I -B -X utf8 bench\omni\hybrid.py
    .local\py\python.exe -I -B -X utf8 bench\omni\hybrid.py --measure

The default audit uses no models. --measure adds three local CPU encoders.
Neither mode starts D1, renders audio, observes a desktop or sends input.
Historical timestamps project overlap, not live performance. See HYBRID.md.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sys
from time import perf_counter as clock, process_time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'spans')]
import grounded
from grounded import emit, timings
import study

TRACE = '2bd29db4a8d0e8bc3956276cf9ccb7b6331d1ac932f0a1279338c01bed5f6995'
ROLE = 'Говорящий сейчас просит выбрать уже открытую вкладку по её содержанию.'


def sources():
    data = grounded.verified(ROOT/'.local/d1-audio/grounded.txt', TRACE)
    parsed = [json.loads(v) for v in data.decode('utf-8-sig').splitlines() if v.startswith('{')]
    rows = [r for r in parsed if r['stage'] == 'case']
    cases = [c for name in grounded.PINS for c in grounded.cases(name)]
    if len(cases) != 71 or sum(bool(c.cuts) for c in cases) != 29:
        raise ValueError('Incomplete study')
    for c, r in zip(cases, rows, strict=True):
        expected = dict(series=c.series, key=c.key, kind=c.kind, end=c.end, target=c.target,
                        active=c.active, pcm=c.digest, slots=len(c.cuts), repair_onset=c.repair_onset)
        if (any(r[k] != v for k, v in expected.items()) or not c.speech or
                not c.speech[-1][2] or c.speech[-1][0] < c.end or not c.speech[-1][1] or
                any(a[2] or a[0] > b[0] for a, b in zip(c.speech, c.speech[1:]))):
            raise ValueError('Invalid ASR or mismatched D1 trace')
        free = 0.
        actual = []
        for cut in c.cuts:
            if cut < free:
                continue
            p = r['changes'][len(actual)]
            free = cut+p['ms']
            if (cut != p['cut'] or p['live'] != (free < min(cut+320, c.end)) or
                    p['revision'] != grounded.revision(c.speech, cut, free)):
                raise ValueError('Broken D1 schedule')
            actual.append(cut)
        if len(actual) != len(r['changes']):
            raise ValueError('Extra D1 call')
    return list(zip(cases, rows))


def train(encode, examples, calibration, report=emit):
    """Same balanced ridge and regularization as safety/paired_probe.fit."""
    import numpy as np

    def feature(words):
        return encode(words, ROLE)[0]

    x = np.stack([feature(words) for words, _ in examples])
    y = np.array([1. if end else -1. for _, end in examples])
    center = (x[y > 0].mean(axis=0)+x[y < 0].mean(axis=0))/2
    x -= center
    radius = np.sqrt((x*x).sum()/len(x))
    scale = np.sqrt(np.where(y > 0, len(y)/(2*(y > 0).sum()), len(y)/(2*(y < 0).sum())))
    x *= scale[:, None]/radius
    weights = np.linalg.solve(x@x.T + .25*np.eye(len(y)), y*scale)
    direction = (x.T@weights)/radius
    if not np.isfinite(direction).all():
        raise ValueError('Invalid fitted head')

    def predict(words):
        return float((feature(words)-center)@direction)

    cal = [(predict(text), bool(span)) for text, span in calibration]
    strict = max([0.]+[s for s, move in cal if not move])
    for label, floor in [('balanced', 0.), ('strict', strict)]:
        report(stage='calibration', rule=label, threshold=floor,
               positives=sum(move for _, move in cal),
               hit=sum(move and s > floor for s, move in cal),
               false=sum(not move and s > floor for s, move in cal))
    return predict, strict


@dataclass(frozen=True)
class Revision:
    i: int
    words: str
    start: float
    ready: float
    until: float
    tab: int | None
    score: float
    clear: bool


@dataclass(frozen=True)
class Window:
    tab: int | None
    at: float
    until: float
    text_until: float
    exact: bool
    published: float


def grows(earlier, latest):
    if not earlier or not latest.startswith(earlier):
        return False
    suffix = latest[len(earlier):].lstrip('.,!?…:;')
    return bool(suffix and suffix[0].isspace() and any(ch.isalnum() for ch in suffix))


def windows(revisions, hints, *, rule='top', floor=None, pair=False, guards=False,
            ceiling=False, cpu_only=False, intent_only=False):
    """A hint can only filter independently computed, still-current evidence."""
    recent = []
    for s in revisions:
        if (s.ready >= s.until or not s.words or guards and not s.clear or
                not (ceiling or intent_only) and s.tab is None or floor is not None and s.score <= floor):
            recent.clear()
            continue
        if recent and (not s.words.startswith(recent[-1].words) or recent[-1].tab != s.tab):
            recent.clear()
        corroborated = any(grows(r.words, s.words) for r in recent[-7:])
        recent = [*recent[-7:], s]
        if pair and not corroborated:
            continue
        if cpu_only:
            yield Window(s.tab, s.ready, s.until, s.until, True, s.start)
            continue
        for p in hints:
            if not p['live'] or p[rule] is None or not ceiling and s.tab != p[rule]:
                continue
            at = max(s.ready, p['cut']+p['ms'])
            until = min(s.until, p['cut']+320)
            if at < until:
                yield Window(p[rule], at, until, s.until, p['revision'] == s.i, s.start)


def bounds(c):
    for i, (start, words, _) in enumerate(c.speech[:-1]):
        if start < c.end:
            yield i, words, start, min(c.end, c.speech[i+1][0])


def collect(c, predict, retrieval, latency):
    from desk_match import TabIndex, Agreement
    from desk_session import freeze, presentation, quotation

    start = clock()
    tabs = tuple(SimpleNamespace(name=t, key=i, selected=i == c.active, complete_name=True)
                 for i, t in enumerate(c.titles))
    scene = SimpleNamespace(tabs=tabs, private=False, incomplete=False)
    index = TabIndex.create(scene, retrieval, lambda: True) if tabs else None
    if tabs and index is None:
        raise ValueError('No valid strip')
    free = (clock()-start)*1000
    latency['catalog'].append(free)
    retain = Agreement()

    def one(i, words, published, begin, until, live):
        nonlocal retain
        stamp = clock()
        clear = not ('?' in words or quotation(words) or freeze(words) or presentation(words))
        score = predict(words)
        middle = clock()
        if not live or not clear or not words.startswith(retain.last):
            retain = Agreement()
        item = index.rank([words], lambda: True, retain if live and clear else None)[words] if index else None
        tab = item.key if item is not None else None
        done = clock()
        latency['intent' if live else 'sealed_intent'].append((middle-stamp)*1000)
        latency['operand' if live else 'sealed_operand'].append((done-middle)*1000)
        latency['both' if live else 'sealed_both'].append((done-stamp)*1000)
        return Revision(i, words, published, begin+(done-stamp)*1000, until, tab, score, clear)

    trace = []
    if c.cuts:
        for i, words, time, until in bounds(c):
            begin = max(time, free)
            if begin >= until or not words or len(words) > 600:
                s = Revision(i, '', time, begin, until, None, 0., False)
            else:
                s = one(i, words, time, begin, until, True)
            free = s.ready
            if not s.words or not s.clear or free >= until:
                retain = Agreement()
            trace.append(s)
    time, words, _ = c.speech[-1]
    return trace, one(-1, words, time, max(time, free), float('inf'), False)


def summarize(label, episodes):
    count = Counter()
    leads, slack, text, risk, clean, elapsed = [], [], [], [], [], []
    for c, events, sealed_tab in episodes:
        count['stay' if c.target is None else 'move'] += 1
        count['windows'] += len(events)
        right = [e for e in events if e.tab == c.target]
        wrong = [e for e in events if e.tab != c.target]
        if wrong:
            count['false_switch' if c.target is None else 'wrong_tab'] += 1
            count['risk_'+c.kind] += 1
            risk.append(c.key)
            if c.repair_onset is not None and any(e.at >= c.repair_onset for e in wrong):
                count['risk_after_repair_onset'] += 1
        if right:
            count['any_right'] += 1
        if not right or wrong:
            continue
        clean.append(c.key)
        first = min(right, key=lambda e: e.at)
        count['right_without_risk'] += 1
        count['also_right_on_sealed'] += sealed_tab == c.target
        count['right_'+c.kind] += 1
        leads.append(c.end-first.at)
        slack.append(first.until-first.at)
        text.append(first.text_until-first.at)
        elapsed.append(first.at-first.published)
        for budget in (20, 50, 100):
            count['any_room_'+str(budget)] += any(e.until-e.at >= budget for e in right)
    emit(stage='live', rule=label, counts=count, clean=clean, risk=risk,
         first_lead_ms=timings(leads), first_overlap_ms=timings(slack), first_text_ms=timings(text),
         first_since_publication_ms=timings(elapsed))


def sealed(label, selections):
    count = Counter()
    risk = []
    for c, dest in selections:
        count['stay' if c.target is None else 'move'] += 1
        if dest == c.target:
            count['right' if dest is not None else 'correct_stay'] += 1
        elif dest is None:
            count['missed'] += 1
        else:
            count['false_switch' if c.target is None else 'wrong_tab'] += 1
            count['risk_'+c.kind] += 1
            risk.append(c.key)
    emit(stage='sealed', rule=label, counts=count, risk=risk)


def audit(rows):
    ceiling, exact = [], []
    for c, r in rows:
        if c.cuts:
            revs = [Revision(i, w, t, t, end, None, 0., False) for i, w, t, end in bounds(c)]
            hits = list(windows(revs, r['changes'], ceiling=True, pair=True))
            ceiling.append((c, hits, r['final']['top']))
            exact.append((c, [v for v in hits if v.exact], r['final']['top']))
    sealed('d1_top', [(c, r['final']['top']) for c, r in rows])
    summarize('zero_cpu_two_texts', ceiling)
    summarize('zero_cpu_two_texts_same_cut_revision', exact)


def measure(rows, examples, calibration):
    start, cpu = clock(), process_time()
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                      TOKENIZERS_PARALLELISM='false')
    sys.path[:0] = [str(ROOT/'src'), str(HERE.parent/'safety')]
    import assets
    import paired_graph
    from next_relevance import Encoder, Retrieval
    predict, strict = train(paired_graph.Encoder(assets.verify('mini')[0]), examples, calibration)
    retrieval = Retrieval()
    retrieval.comparison = Encoder()
    latency, live, final = defaultdict(list), defaultdict(list), defaultdict(list)
    n = Counter()
    for c, r in rows:
        steps, last = collect(c, predict, retrieval, latency)
        top = r['final']['top']
        latency['after_end'].append(max(last.ready-c.end, r['serial_after_end_ms']))
        for label, dest in (
                ('title', last.tab),
                ('cpu', last.tab if last.score > 0 else None),
                ('top_title', top if last.tab == top else None),
                ('top_cpu', top if last.tab == top and last.score > 0 else None),
                ('top_strict', top if last.tab == top and last.score > strict else None)):
            final[label].append((c, dest))
        if not c.cuts:
            continue
        for s in steps:
            n['publications'] += 1
            n['skipped' if not s.words else 'late' if s.ready >= s.until else 'timely'] += 1
            latency['publication_lifetime'].append(s.until-s.start)
            if s.words:
                latency['publication_to_ready'].append(s.ready-s.start)
        for label, kwargs in (
                ('title', dict(cpu_only=True)), ('title_pair', dict(cpu_only=True, pair=True)),
                ('top_title', {}), ('top_title_pair', dict(pair=True)),
                ('top_cpu', dict(floor=0.)), ('top_cpu_pair', dict(floor=0., pair=True)),
                ('cpu_pair', dict(floor=0., pair=True, cpu_only=True)),
                ('cpu_pair_guarded', dict(floor=0., pair=True, guards=True, cpu_only=True)),
                ('top_cpu_pair_guarded', dict(floor=0., pair=True, guards=True)),
                ('joint_cpu_pair_guarded', dict(floor=0., pair=True, guards=True, rule='joint')),
                ('top_strict_pair_guarded', dict(floor=strict, pair=True, guards=True))):
            hits = list(windows(steps, r['changes'], **kwargs))
            confirmed = last.tab
            if ('floor' in kwargs and last.score <= kwargs['floor'] or
                    not kwargs.get('cpu_only') and r['final'][kwargs.get('rule', 'top')] != last.tab):
                confirmed = None
            live[label].append((c, hits, confirmed))
            if label == 'top_cpu_pair_guarded':
                live[label+'_same_cut_revision'].append((c, [v for v in hits if v.exact], confirmed))
    for label, selections in final.items():
        sealed(label, selections)
    for label, episodes in live.items():
        summarize(label, episodes)
    emit(stage='service', publications=n, ms={k: timings(v) for k, v in latency.items()},
         seconds=round(clock()-start, 2), cpu_seconds=round(process_time()-cpu, 2))


def check():
    def rev(i, words, ready, clear=True):
        return Revision(i, words, 100*i, ready, 100*(i+1), 0, 1., clear)

    def pairs(*steps):
        return list(windows(steps, [dict(cut=0, ms=110, top=0, live=True, revision=None)],
                            floor=0., guards=True, pair=True))
    a = rev(0, 'a', 30)
    b = rev(1, 'a b', 140)
    assert pairs(a, b) == [Window(0, 140, 200, 200, False, 100)]
    assert not pairs(a, rev(1, 'ab', 120))
    assert not pairs(a, rev(1, 'a b', 200))
    assert not pairs(a, rev(1, 'a b', 120, False), rev(2, 'a b c', 225))
    assert not pairs(a, rev(1, 'a b', 200), rev(2, 'a b c', 225))
    assert not pairs(a, Revision(1, 'a b', 100, 125, 200, 1, 1., True))
    assert not pairs(a, Revision(1, 'a b', 100, 125, 200, 0, 0., True))
    assert not pairs(rev(2, 'a', 250), rev(3, 'a b', 320))


def offline(event, args):
    if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system'):
        raise PermissionError('This replay has no network or child process.')


if __name__ == '__main__':
    if (not sys.flags.isolated or not sys.flags.dont_write_bytecode or not sys.flags.utf8_mode
            or Path(sys.executable).resolve() != ROOT/'.local/py/python.exe'
            or sys.argv[1:] not in ([], ['--measure'])):
        raise SystemExit(__doc__)
    sys.addaudithook(offline)
    check()
    examples, calibration = study.training(), list(study.decode(study.CAL))
    records = sources()
    if not {w for w, _ in examples+calibration}.isdisjoint(c.speech[-1][1] for c, _ in records):
        raise ValueError('Development set overlaps a sealed ASR transcript')
    emit(stage='design', examples=len(examples), calibration=len(calibration), clips=len(records),
         streamed=sum(bool(c.cuts) for c, _ in records),
         publications=sum(len(list(bounds(c))) for c, _ in records if c.cuts))
    audit(records)
    if sys.argv[1:]:
        measure(records, examples, calibration)
