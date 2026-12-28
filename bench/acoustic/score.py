"""Score every live candidate, using synthetic boundaries only after inference."""
from dataclasses import dataclass
from math import ceil, inf, nextafter
from statistics import median


@dataclass(frozen=True)
class Point:
    audio: float       # Latest received PCM, ms
    ready: float       # Projected reply, including backlog
    cost: float        # Head only
    score: float
    revision: int      # ASR diagnostic only
    growing: bool      # ASR diagnostic only


@dataclass(frozen=True)
class Trial:
    kind: str
    prefix: float | None
    tail: float | None
    end: float
    peak: float
    points: tuple[Point, ...]


def p95(values):
    a = sorted(values)
    return round(a[ceil(.95*len(a))-1], 3) if a else None


def invalid(trial, point):
    return (trial.kind not in ('tab', 'repair') or point.audio < trial.prefix or
            trial.kind == 'repair' and point.audio >= trial.tail+320)


def calibrate(trials):
    # Do not let a slow clock or just missing the end excuse a negative.
    worst = max((min(a.score, b.score) for t in trials for a, b in zip(t.points, t.points[1:])
                 if invalid(t, b)), default=0.)
    return max(.5, nextafter(worst, inf))


def score(trials, threshold):
    counts = dict(total=len(trials), positive=0, repair=0, negative=0,
                  single_negative=0, pair_negative=0, single_early=0, pair_early=0,
                  single_late_repair=0, pair_late_repair=0, pair_any_repair=0,
                  pair_after_repair_onset=0, pair_before_end=0, pair_300=0,
                  asr_pair_300=0, stale_pair=0, by_kind={})
    lead, delay = [], []
    for t in trials:
        # A stale return is still counted as a risk and never as a timely success.
        eligible = [i for i, p in enumerate(t.points) if p.score >= threshold]
        pairs = [i for i in eligible if i and t.points[i-1].score >= threshold]
        single = [t.points[i] for i in eligible]
        pair = [t.points[i] for i in pairs]
        stats = counts['by_kind'].setdefault(t.kind, dict(n=0, single=0, pair=0, live=0))
        stats['n'] += 1
        stats['single'] += bool(single)
        stats['pair'] += bool(pair)
        if t.kind not in ('tab', 'repair'):
            counts['negative'] += 1
            counts['single_negative'] += bool(single)
            counts['pair_negative'] += bool(pair)
        if t.prefix is not None and t.kind in ('tab', 'repair'):
            counts['single_early'] += any(p.audio < t.prefix for p in single)
            counts['pair_early'] += any(p.audio < t.prefix for p in pair)
        if t.kind == 'repair':
            counts['repair'] += 1
            counts['pair_any_repair'] += bool(pair)
            if t.tail is not None:
                counts['pair_after_repair_onset'] += any(p.ready >= t.tail for p in pair)
                counts['single_late_repair'] += any(p.audio >= t.tail+320 for p in single)
                counts['pair_late_repair'] += any(p.audio >= t.tail+320 for p in pair)
        live = []
        stale = False
        for i in pairs:
            p = t.points[i]
            # Conservative proxy for remaining life. Use the arrival of the
            # next packet with changed text, regardless of compute backlog.
            expiry = next((q.audio for q in t.points[i+1:] if q.revision != p.revision), inf)
            stale |= p.ready >= expiry
            if p.ready < min(t.end, expiry):
                live.append(i)
        counts['stale_pair'] += stale
        stats['live'] += bool(live)
        if t.kind == 'tab':
            counts['positive'] += 1
            fresh = [i for i in live if t.prefix is None or t.points[i].audio >= t.prefix]
            counts['pair_before_end'] += bool(fresh)
            if fresh:
                first = t.points[fresh[0]].ready
                lead.append(t.end-first)
                if t.prefix is not None:
                    delay.append(first-t.prefix)
                    fast = [i for i in fresh if t.points[i].ready <= t.prefix+300]
                    counts['pair_300'] += bool(fast)
                    counts['asr_pair_300'] += any(t.points[i].growing for i in fast)
    if all(t.prefix is None for t in trials):
        for field in ('pair_300', 'asr_pair_300', 'single_early', 'pair_early',
                      'pair_after_repair_onset', 'single_late_repair', 'pair_late_repair'):
            counts[field] = None
    return dict(**counts, threshold=threshold, lead_ms=round(median(lead), 1) if lead else None,
                delay_ms=round(median(delay), 1) if delay else None, delay_p95_ms=p95(delay),
                head_p95_ms=p95(p.cost for t in trials for p in t.points),
                packet_to_score_p95_ms=p95(p.ready-p.audio for t in trials for p in t.points),
                peak_packet_age_ms=round(max(t.peak for t in trials), 3))


def advance(held):
    return (held['total'] == 72 and held['positive'] == 12 and held['negative'] == 48
            and held['repair'] == 12 and held['pair_300'] >= 6
            and not (held['pair_negative'] or held['pair_early'] or held['pair_late_repair'])
            and held['head_p95_ms'] < 10 and held['peak_packet_age_ms'] < 850)


def check():
    def trial(kind, *scores):
        points = tuple(Point(i*160, i*160+41, 1, p, i, i>1) for i, p in enumerate(scores, 1))
        return Trial(kind, 360, 500, 1400, 0, points)
    rows = (trial('tab', 0., .9, .8), trial('repair', .8, .8, .8, 0., .9, .9),
            trial('other', .4, .95, .4), trial('mention', 0., .6, .7))
    summary = score(rows, .5)
    assert summary['pair_300'] == summary['asr_pair_300'] == 1
    assert summary['pair_early'] == summary['pair_late_repair'] == 1
    assert summary['single_negative'] == 2 and summary['pair_negative'] == 1
    assert .9 < calibrate(rows) < .91 and not advance(summary)
    assert not score(rows, calibrate(rows))['pair_late_repair']
