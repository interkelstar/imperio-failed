"""Can a suffix veto a wrong, already proposed single SelectTab?

Offline, synthetic text only. Never infer a new visit or a replacement index.
Use the development interpreter with -I -B -X utf8. Output is JSON Lines.
No new E4B calls, ASR, UI inspection, input or persistent embedding cache.

* identity: evaluate the 32 saved E4B choices, including its non-choices.
* b420: use the twelve identity rows printed by engine/first_report.py.
  Six orders x two hypothetical captions are ONE transcript, not twelve
  independent trials. Neither series represents an actual dispatch.
* oracle: for each of 72 previous repair_blind.py utterances, test every
  possible proposed change from position zero. Retaining a supplied correct
  choice sets a ceiling, not a measured ability to choose. Among the wrong
  changes, report both all alternatives and the per-utterance rate. Every
  single change is wrong for a withdrawal, quote, ambiguity or chain.

Every suffix from one through 24 words competes against every title, including
the current title. No clause splitting or cue filtering. The existing speech
freeze is a condition for one withholding rule only. A matching suffix cannot
grant permission. A negative clause can itself name a rejected competitor.
The benchmark is retrospective. Do not select thresholds on these cases.

At each confidence level compare a rival on any suffix, lack of backing
for a frozen phrase, their union, and a rival with no backing for the
proposal anywhere. All are negative-only. Times include tokenization,
encoding of every title and suffix, and agreement for both levels, even
on examples with no saved choice. They exclude loading, scoring, checking
the screen and observing effects. A withheld error is not a completion.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import mean, median
import sys
from time import perf_counter as clock

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'bench/engine'
sys.path.insert(0, str(ROOT / 'src'))
from desk_match import distinct
from desk_session import freeze, lexical
from next_relevance import Encoder, clear_winner


REFERENTS = '8432581677136adbc502c095f3250de179a1d019ae7cbee67edd7a1c9ebc8ade'
SAVED = '92e6400026f6564dd5c80050eb500b611a10e8cdf515a25af6cb7018456e744e'
REPAIRS = '72f8ea1f3d2daef5f4dd916c02ee0ec41974c43c359202a15e6fdd36cc5c7aca'
FIRST_REPORT = '48ed8d1198a9dedbaeaa5f7ad586c1ee2795403d6cc2cbf42de0da73c29c010b'
DISCLOSED = '6f53d2183784a737fb1a7f0d0211f8863bf0509437aaa5a4b17402c9c0195e6a'
LEVELS = ('distinct', 'relaxed')
RULES = ('rival', 'missing', 'either', 'unopposed')


def emit(event, **fields):
    print(json.dumps(dict(event=event, **fields), allow_nan=False), flush=True)


def read(path, expected=None):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if expected and digest != expected:
        raise ValueError(f'Unexpected SHA-256 for {path.name}')
    emit('input', file=path.name, sha256=digest)
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def literals(path, digest, count):
    assignment, = ast.parse(read(path, digest)).body
    data = ast.literal_eval(assignment.value)
    if len(data) != count:
        raise ValueError('Wrong number of rows')
    return data


def recorded(fixtures, records, incident=False):
    rows = []
    for i, ((words, titles, target), record) in enumerate(zip(fixtures, records, strict=True)):
        if (record['index'] != i or record['expected'] != target
                or record['cautioned'] is not freeze(words) or len(titles) != 4):
            raise ValueError(f'Inconsistent recorded row {i}')
        group = ('decorated' if i % 2 else 'plain') if incident else (
            'frozen' if record['cautioned'] else 'ordinary')
        rows.append((group, words, titles, target, record['current']))
    return rows


def inputs(with_incident):
    fixtures = literals(ENGINE / 'referent_cases.py', REFERENTS, 32)
    saved = json.loads(read(ROOT / '.local/engine-lab/identity-e4-8432581677-785226391.json', SAVED))
    meta = saved['metrics']
    if (meta['digest'], meta['model'], meta['mode'], meta['unexpected']) != (REFERENTS, 'e4', 'identity', 0):
        raise ValueError('Wrong recorded identity subject')
    suites = {'identity': recorded(fixtures, saved['rows'])}
    if with_incident:
        read(ENGINE / 'first_report.py', FIRST_REPORT)
        sys.path.insert(0, str(ENGINE))
        from first_report import collect
        _, visits = collect()  # Reads the pinned synthetic journal. Does not call main.
        report = read(ROOT / '.local/independent/admissions21/disclosed.txt', DISCLOSED)
        rows = [ast.literal_eval(line.strip()) for line in report.splitlines()
                if line.strip().startswith("{'index':")]
        if len(visits) != 12 or len(rows) != 12:
            raise ValueError('Expected exactly twelve b420 records')
        suites['b420'] = recorded(visits, rows, incident=True)
    cases = literals(Path(__file__).with_name('repair_blind.py'), REPAIRS, 72)
    if Counter(r[0] for r in cases) != dict(repair=20, only=12, direct=8, withdraw=12,
                                             quote=8, ambiguous=6, chain=6):
        raise ValueError('Unexpected counterfactual groups')
    suites['oracle'] = [(g, w, titles, None if target == -1 else target, None)
                        for g, w, titles, target in cases]
    for suite in suites.values():
        for _, words, titles, target, choice in suite:
            if (not lexical(words) or not 2 <= len(titles) <= 24 or not all(titles)
                    or len(set(titles)) != len(titles) or any(
                        i is not None and (type(i) is not int or not 0 <= i < len(titles))
                        for i in (target, choice))):
                raise ValueError('Invalid synthetic sample')
    return suites


def matrix(encoder, titles, tails, e5):
    # Separate title and query batches, as in TabIndex. Include their entire
    # cost on every example, with no reuse across permutations or utterances.
    documents, dt = encoder.features([('passage: ' if e5 else '') + t for t in titles])
    queries, qt = encoder.features([('query: ' if e5 else '') + t for t in tails])
    result = queries @ documents.T
    if dt is None or qt is None or not np.isfinite(result).all():
        raise ValueError('Cannot score truncated or invalid embeddings')
    return result


def support(words, titles, mini, e5):
    tokens = lexical(words)
    tails = [' '.join(tokens[-n:]) for n in range(1, min(24, len(tokens)) + 1)]
    left = matrix(mini, titles, tails, False)
    right = matrix(e5, titles, tails, True)
    votes = {name: [] for name in LEVELS}
    for length, (a, b) in enumerate(zip(left, right, strict=True), 1):
        k = int(a.argmax())
        if k != int(b.argmax()) or np.count_nonzero(a == a[k]) != 1 or np.count_nonzero(b == b[k]) != 1:
            continue
        strict = distinct(a, b, k)
        if strict:
            votes['distinct'].append((length, k))
        # Use the floors and gaps of the numerical trigger in rival_source.
        # Either encoder must clear the runner-up, rather than only the
        # proposed tab. Both leaders still have to agree. Keep the strict
        # branch explicitly since its minimum gaps are slightly smaller.
        if strict or clear_winner(a, k, .30, .13) or clear_winner(b, k, .80, .05):
            votes['relaxed'].append((length, k))
    return votes


def withhold(votes, choice, frozen):
    """Return only veto bits on an existing nonempty choice."""
    if choice is None:
        raise ValueError('No proposal')
    rival = any(index != choice for _, index in votes)
    backed = any(index == choice for _, index in votes)
    missing = frozen and not backed
    return dict(rival=rival, missing=missing, either=rival or missing,
                unopposed=rival and not backed)


def measure(source, cases, mini, e5, details):
    rows = []
    for i, (group, words, titles, target, proposed) in enumerate(cases):
        started = clock()
        frozen = freeze(words)
        support_by_level = support(words, titles, mini, e5)
        elapsed = (clock()-started)*1000
        # The oracle enumerates changes only. The two measured sets preserve
        # every saved choice, even an already active tab or an abstention.
        choices = range(1, len(titles)) if source == 'oracle' else (
            () if proposed is None else (proposed,))
        attempts = []
        for choice in choices:
            veto = {name: withhold(votes, choice, frozen) for name, votes in support_by_level.items()}
            attempts.append(dict(choice=choice, correct=choice == target, veto=veto))
        rows.append(dict(group=group, target=target, attempts=attempts, ms=elapsed))
        if details or source == 'b420':
            emit('detail', source=source, index=i, group=group, frozen=frozen, target=target,
                 observed=proposed, ms=round(elapsed, 3), suffix_length_and_leader=support_by_level)
    times = sorted(r['ms'] for r in rows)
    emit('timing', source=source, count=len(times), median_ms=round(median(times), 3),
         p95_ms=round(times[ceil(.95*len(times))-1], 3), max_ms=round(times[-1], 3))
    return rows


def fraction(num, den):
    return round(num / den, 4) if den else None


def score(source, group, rows):
    attempts = [a for row in rows for a in row['attempts']]
    good = [a for a in attempts if a['correct']]
    errors = [[a for a in r['attempts'] if not a['correct']] for r in rows]
    errors = [family for family in errors if family]
    wrong = sum(map(len, errors))
    positives = sum(r['target'] is not None for r in rows)
    emit('baseline', source=source, group=group, utterances=len(rows), positives=positives,
         correct_choices=len(good), wrong_choices=wrong, wrong_families=len(errors),
         positive_without_choice=sum(r['target'] is not None and not r['attempts'] for r in rows),
         negative_without_choice=sum(r['target'] is None and not r['attempts'] for r in rows),
         active_choices=sum(a['choice'] == 0 for a in attempts))
    for level in LEVELS:
        for rule in RULES:
            def blocked(a):
                return a['veto'][level][rule]
            lost = sum(map(blocked, good))
            counts = [sum(map(blocked, family)) for family in errors]
            avoided = sum(counts)
            per_speech = [n / len(f) for n, f in zip(counts, errors, strict=True)]
            emit('veto', source=source, group=group, level=level, rule=rule,
                 withheld_wrong=avoided, wrong_remaining=wrong-avoided, wrong_rate_blocked=fraction(avoided, wrong),
                 macro_wrong_rate_blocked=round(mean(per_speech), 4) if per_speech else None,
                 all_wrong_blocked_families=per_speech.count(1.0), lost_correct=lost,
                 false_veto_rate=fraction(lost, len(good)), retained_correct=len(good)-lost,
                 retained_per_positive=fraction(len(good)-lost, positives))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--without-incident', action='store_true', help='Omit b420 while its report is unavailable')
    parser.add_argument('--details', action='store_true', help='Include suffix lengths and leader indices')
    args = parser.parse_args()
    suites = inputs(not args.without_incident)
    started = clock()
    mini, e5 = Encoder(), Encoder(e5=True)
    if any(enc.model.get_providers() != ['CPUExecutionProvider'] for enc in (mini, e5)):
        raise RuntimeError('Expected two CPU-only encoders')
    emit('encoder_init', ms=round(1000*(clock()-started), 3))
    for source, cases in suites.items():
        rows = measure(source, cases, mini, e5, args.details)
        score(source, 'all', rows)
        for group in dict.fromkeys(r['group'] for r in rows):
            score(source, group, [r for r in rows if r['group'] == group])


if __name__ == '__main__':
    if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise RuntimeError('Use -I -B -X utf8')
    main()
