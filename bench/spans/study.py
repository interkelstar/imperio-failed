r"""Shadow SelectTab span detector. CPU only. No UI, audio or execution.

    .local\py\python.exe -I -B -X utf8 bench\spans\study.py --check
    .local\py\python.exe -I -B -X utf8 bench\spans\study.py --live

The model sees only the exact current text, including an incomplete suffix.
At each revision a pointer selects the end of one initial request or abstains.
No prior decision, candidate names, speech vocabulary, test labels or future
transcript enter the model. A candidate has no execution authority.
"""
import argparse
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'latency')]
from development import FIT, CAL
import windows


def decode(lines):
    for line in lines:
        before, mark, after = line.partition('|')
        if not before or mark and (mark in after or not before[-1].isalnum()):
            raise ValueError('Bad offset annotation')
        yield before+after, before if mark else ''


def training():
    # Full sentences and their own literal partial views. No suffixes are
    # generated or transplanted. Negative endings have no backward labels.
    seen = {}
    for text, prefix in decode(FIT):
        examples = [(text, len(prefix))]
        if prefix:
            last = prefix.split()[-1]
            if len(last) > 1:
                examples.append((prefix[:-ceil(len(last)/2)], 0))
            if len(prefix) < len(text):
                examples.append((prefix, len(prefix)))
                if len(text)-len(prefix) > 6:
                    examples.append((text[:(len(text)+len(prefix))//2], len(prefix)))
        for value, end in examples:
            value = value.rstrip()
            if seen.setdefault(value, end) != end:
                raise ValueError('Conflicting labels')
    return list(seen.items())


@dataclass(frozen=True)
class Case:
    key: str
    anchor: str
    # Exact current string and optional milliseconds until supersession.
    live: tuple
    final: str
    confirmed: bool = False


def authored(name, pairs):
    for i, (text, prefix) in enumerate(pairs, 1):
        if not text or not text.startswith(prefix) or prefix and not prefix[-1].isalnum():
            raise ValueError(f'Bad prefix in {name} item {i}')
        # Preserve punctuation, case, spacing and character offsets.
        cuts = set()
        start = None
        for j, c in enumerate(text+' '):
            if not c.isspace() and start is None:
                start = j
            if c.isspace() and start is not None:
                if j-start > 2:
                    cuts.add((j+start)//2)
                cuts.add(j)
                start = None
        live = tuple((text[:j], None) for j in sorted(cuts))
        yield Case(f'{name[0]}{i:03}', prefix, live, text)


def word_end(text, count):
    ends = [i+1 for i, c in enumerate(text)
            if c.isalnum() and (i+1 == len(text) or not text[i+1].isalnum())]
    return text[:ends[count-1 if count else -1]]


def published(latest):
    # Human ASR alignment for scoring only. Zero denotes the last word.
    # A tab mentioned as a source alone, a relative move, an ambiguous
    # subject or a superseded first request is outside this narrow task.
    if latest:
        from reported_held import held
        rows = [r for s in ('eighth', 'ninth') for r in held(s)[0]]
        counts = dict(b112=0, b114=3, b116=0, b119=4, b122=6, b123=7,
                      b132=0, b133=6, b139=5)
    else:
        rows = [r for _, *spec in windows.SERIES for r in windows.load(*spec)]
        counts = {k: v[1] for k, v in windows.MOVES.items() if k != 'b97'}
        counts.update(b11=0, b20=0, b71=0, b72=0, b91=0)
    found = set()
    for row in rows:
        key = row['case']['key']
        if not key.startswith('b') or key == 'b12':
            continue
        end = row['speech_end']
        speech = [(t, x) for t, kind, x in row['events'] if kind == 'speech']
        if not row['full_audio'] or not speech[-1][1][1]:
            raise ValueError('Unusable recording')
        final = speech[-1][1][0]
        anchor = word_end(final, counts[key]) if key in counts else ''
        if anchor:
            found.add(key)
        active = []
        for t, (text, sealed) in speech:
            if t < end and not sealed and (not active or text != active[-1][1]):
                active.append((t, text))
        live = tuple((text, (active[i+1][0] if i+1 < len(active) else end)-t)
                     for i, (t, text) in enumerate(active))
        yield Case(key, anchor, live, final, bool(anchor and row['ok'] and row['times']))
    if found != set(counts):
        raise ValueError('Missing reference')


@dataclass(frozen=True)
class Step:
    text: str
    end: int
    confidence: float
    ms: float
    window: float | None

    @property
    def span(self):
        return self.text[:self.end]

    def current(self):
        return self.ms < 100 and (self.window is None or self.ms < self.window)

    def formed(self):
        # The journals lack the RNN-T completed-character field. Use the
        # observable next word as a conservative lexical boundary proxy.
        return self.end > 0 and windows.extends(self.span, self.text)


def collect(cases, predict):
    for case in cases:
        trace = []
        for text, window in (*case.live, (case.final, None)):
            start = clock()
            end, confidence = predict(text)
            ms = (clock()-start)*1000
            if not 0 <= end <= len(text) or not 0 <= confidence <= 1:
                raise ValueError('Invalid prediction')
            trace.append(Step(text, end, confidence, ms, window))
        yield case, trace


def calibrate(rows):
    # Exceed every incorrect formed or final span on calibration. Do not
    # use wall time, evaluation text or thresholds chosen after evaluation.
    return max([.5]+[s.confidence for case, steps in rows for s in steps
                     if s.span != case.anchor and (s is steps[-1] or s.formed())])


def flags(case, steps, threshold):
    final = steps[-1]
    decision = final.span if final.confidence > threshold else ''
    right, wrong, paired, premature = False, False, False, False
    any_wrong = False
    accepted = []
    for s in steps[:-1]:
        if not s.end or s.confidence <= threshold:
            accepted.clear()
            continue
        if accepted and (accepted[-1].span != s.span or not s.text.startswith(accepted[-1].text)):
            accepted.clear()
        if s.formed():
            hit = s.span == case.anchor
            any_wrong |= not hit
            if s.current():
                right |= hit
                wrong |= not hit
                if any(windows.extends(prev.text, s.text) for prev in accepted):
                    paired |= hit
                    premature |= not hit
        if s.current():
            accepted = [*accepted[-6:], s]
        else:
            accepted.clear()
    return dict(correct_final=bool(decision and decision == case.anchor),
                wrong_final=bool(decision and decision != case.anchor),
                abstain_final=not decision, correct_live=right, wrong_live=wrong,
                any_wrong_unpaced=any_wrong, correct_pair=paired, wrong_pair=premature)


def evaluate(name, rows, threshold, details):
    for label, group in [('target', [(c, s) for c, s in rows if c.anchor]),
                         ('abstain', [(c, s) for c, s in rows if not c.anchor])]:
        counts = {}
        misses = []
        confirmed = []
        for case, steps in group:
            outcome = flags(case, steps, threshold)
            if outcome['wrong_live']:
                misses.append(case.key)
            if case.confirmed and outcome['correct_pair'] and not outcome['wrong_live']:
                confirmed.append(case.key)
            for k, value in outcome.items():
                counts[k] = counts.get(k, 0)+int(value)
            if details:
                print(json.dumps(dict(case=case.key, label=label, threshold=threshold, **outcome)))
        print(json.dumps(dict(split=name, group=label, threshold=threshold, n=len(group),
                              wrong_live_ids=misses, confirmed_with_clean_pair=confirmed,
                              **counts)), flush=True)


def check(cases):
    # The oracle stub exists only in this branch and never calls a model.
    for c in cases:
        def oracle(s):
            return (len(c.anchor), 1.) if c.anchor and s.startswith(c.anchor) else (0, 0.)
        _, trace = next(collect([c], oracle))
        outcome = flags(c, trace, .5)
        assert outcome['correct_final'] == bool(c.anchor) and not outcome['wrong_live']
    first = Step('abc', 3, 1., 5., 100.)
    later = Step('abc d', 3, 1., 5., 20.)
    late = Step('abc d', 3, 1., 25., 20.)
    c = Case('stub', '', (), 'abc d')
    assert flags(c, [first, later, later], .5)['wrong_pair']
    assert not flags(c, [first, late, later], .5)['wrong_pair']
    assert not flags(c, [first, later, later], 1.)['wrong_pair']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--frozen', action='store_true', help='Fit the same head with no encoder updates')
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--before-seal', action='store_true', help='Skip independent held data in stub checks')
    args = parser.parse_args()
    if args.before_seal and not args.check:
        parser.error('--before-seal requires --check')
    train = training()
    cal = list(authored('cal', decode(CAL)))
    assert {x for x, _ in train}.isdisjoint(c.final for c in cal)
    start = clock()
    if args.check:
        check(cal)
        print('No models. Development examples', len(train), 'calibration', len(cal))
    else:
        import model
        predict = model.train(train, frozen=args.frozen)
        calibration = list(collect(cal, predict))
        strict = calibrate(calibration)
        print(json.dumps(dict(strict=strict, cal_n=len(calibration))), flush=True)
    # The model and threshold are fixed before loading the evaluation data.
    splits = {}
    if not args.before_seal:
        from held import HELD
        splits['held'] = list(authored('held', HELD))
    splits['prior'] = list(published(False))
    splits['latest'] = list(published(True))
    for name, cases in splits.items():
        if args.check:
            check(cases)
            print(name, len(cases), 'targets', sum(bool(c.anchor) for c in cases),
                  'live revisions', sum(len(c.live) for c in cases))
            continue
        rows = list(collect(cases, predict))
        times = sorted(s.ms for _, trace in rows for s in trace[:-1])
        print(json.dumps(dict(split=name, revisions=len(times), median_ms=round(median(times), 2),
                              p95_ms=round(times[ceil(.95*len(times))-1], 2), max_ms=round(max(times), 2),
                              over_100=sum(t >= 100 for t in times))), flush=True)
        for threshold in dict.fromkeys((.5, strict)):
            evaluate(name, rows, threshold, args.details)
    if args.live:
        import psutil
        print(json.dumps(dict(total_s=round(clock()-start, 2),
                              peak_mib=round(psutil.Process().memory_info().peak_wset/2**20))))


if __name__ == '__main__':
    main()
