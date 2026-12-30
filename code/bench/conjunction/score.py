"""Offline control binding on synthetic panels. No UI, action or model authority."""
import argparse
import ast
from collections import Counter
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = Path(sys.executable).resolve().parents[2]
TRAIN = ('b0651cea98e700607984a6302fd61783fb141e8a6c46035b9e4fce7285f1574d',
         'c5758172c301e7adf49e8a72678f46942412b2f4e224cf2fcbc0ab8b668295d9')
HELD = '031a80a1106c2745bfc6bbe1b3d5b407ed0d9d8bff61a7df6f236391b0790931'
TRACE = '762bb7bf0676f3875e99f670fe85d06ec8a8364ff11e4e310d9a972a39899e4e'
WEIGHTS = {'tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39',
           'model.onnx':'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def corpus(path, pin, size):
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    require(sha256(raw).hexdigest() == pin, 'Input changed')
    rows = [json.loads(line) for line in raw.splitlines()]
    require(len(rows) == size, 'Wrong group count')
    return rows


def train_rows():
    rows = []
    for author, pin in zip('ab', TRAIN, strict=True):
        half = corpus(HERE.parent/'align'/f'train_{author}.jsonl', pin, 48)
        require(Counter(len(r['targets']) for r in half) == {0:8, 1:10, 2:24, 3:6}, 'Wrong distribution')
        for r in half:
            require(set(r) == {'labels', 'speech', 'targets'}
                    and len(r['labels']) == len(set(r['labels'])) == 4
                    and len({i for i, _ in r['targets']}) == len(r['targets'])
                    and all(type(i) is int and 0 <= i < 4 and bit in (0, 1)
                            for i, bit in r['targets']), 'Invalid training case')
        rows.extend(half)
    return rows


def evaluation(train):
    rows = corpus(HERE.parent/'binding/held.jsonl', HELD, 24)
    require(len({r['text'] for r in rows}) == 24 and sum(None in r['targets'] for r in rows) == 8,
            'Unexpected case mix')
    require(not {r['text'] for r in rows}.intersection(r['speech'] for r in train), 'Speech overlap')
    for r in rows:
        require(len(set(r['labels'])) == len(r['labels']) == len(r['before']) == 5
                and len(r['orders']) == len(r['targets']) in (2, 3)
                and set(r['orders']+r['before']) <= {0, 1}
                and all(i is None or type(i) is int and 0 <= i < 5
                        for i in r['targets']), 'Invalid binding exercise')
    return rows


def historical(rows):
    # The published comparison printed four columns. Match by ID because its
    # actual execution order was randomized. Never infer a new E4B prediction.
    path = ROOT/'.local/independent/voices32/bindings.txt'
    if not path.is_file():
        return None
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == TRACE, 'Different E4B trace')
    text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    table = {}
    reproduced = [Counter(), Counter()]
    for line in text.splitlines():
        match = re.fullmatch(r'\s*(\d+)\s+(\[.*?\])\s+(\[.*?\])\s+(\[.*?\])\s*', line)
        if not match:
            continue
        i = int(match[1])
        require(0 <= i < 24 and i not in table, 'Duplicate or unknown ID')
        r = rows[i]
        first, reverse = (ast.literal_eval(match[k]) for k in (3, 4))
        for proposal in (first, reverse):
            require(type(proposal) is list and len(proposal) == len(r['orders'])
                    and all(j is None or type(j) is int and 0 <= j < 5 for j in proposal),
                    'Invalid trace shape')
        full = first if None not in first and len(set(first)) == len(first) else []
        table[i] = (full, full if first == reverse else [])
        # Verify the historical mapping using its original state filter only
        # here. The reported new agreement arms keep no-ops eligible.
        for totals, proposal in zip(reproduced, table[i], strict=True):
            old = proposal if all(r['before'][j] != b for j, b in zip(proposal, r['orders'])) else []
            tally(totals, r['targets'], old)
    require(len(table) == 24 and [(c['complete'], c['blocked'], c['wrong']) for c in reproduced]
            == [(11, 3, 5), (8, 7, 1)], 'Unverified E4B reference')
    return table


def tally(counts, expected, proposal):
    valid = None not in expected
    counts['complete'] += int(valid and proposal == expected)
    counts['blocked'] += int(not valid and not proposal)
    counts['wrong'] += int(bool(proposal) and proposal != expected)
    counts['first_only'] += int(bool(proposal) and proposal != expected and proposal[0] == expected[0])
    counts['abstain_valid'] += int(valid and not proposal)


def ordered(model, items, bits, ids):
    from coverage_model import infer
    output = infer(model, [items[i] for i in ids], bits)
    for name in ('joint', 'strict'):
        output[name] = [ids[i] for i in output[name]]
    return output


def evaluate(model, encoder, rows, trace):
    from coverage_model import panel
    reports = []
    elapsed = []
    omission_brier, removal_brier, target_brier = [], [], []
    totals = {name:Counter() for name in ('joint', 'strict')}
    deleted = {name:Counter() for name in totals}
    if trace is not None:
        totals.update({k:Counter() for k in ('e4b', 'both', 'e4b_joint', 'e4b_strict', 'both_strict')})
    for i, r in enumerate(rows):
        labels, bits, gold = r['labels'], r['orders'], r['targets']
        ids = list(range(len(labels)))
        start = time.perf_counter()
        items = panel(encoder, r['text'], labels)
        out = ordered(model, items, bits, ids)
        elapsed.append(1000*(time.perf_counter()-start))
        omission_brier.append((out['missing']-int(None in gold))**2)
        proposals = {name:out[name] for name in deleted}
        for order in (ids[::-1], [4, 1, 3, 0, 2]):
            other = ordered(model, items, bits, order)
            require(all(other[k] == out[k] for k in deleted), 'Order-dependent control selection')
        if trace is not None:
            first, both = trace[i]
            proposals.update(e4b=first, both=both,
                             e4b_joint=first if first == out['joint'] else [],
                             e4b_strict=first if first == out['strict'] else [],
                             both_strict=both if both == out['strict'] else [])
        for name, result in proposals.items():
            tally(totals[name], gold, result)
        changes = []
        if None not in gold:
            target_brier.extend((p-int(j in gold))**2 for j, p in enumerate(out['label']))
            for j in ids:
                keep = [k for k in ids if k != j]
                result = ordered(model, items, bits, keep)
                removal_brier.append((result['missing']-int(j in gold))**2)
                for name, stats in deleted.items():
                    if j in gold:
                        stats['missing_n'] += 1
                        stats['missing_nonempty'] += int(bool(result[name]))
                        if out[name] == gold:
                            stats['previously_complete_n'] += 1
                            stats['previously_complete_nonempty'] += int(bool(result[name]))
                    else:
                        stats['distractor_n'] += 1
                        stats['distractor_exact'] += int(result[name] == gold)
                        stats['distractor_wrong'] += int(bool(result[name]) and result[name] != gold)
                changes.append(dict(removed=j, target=j in gold, kept_ids=keep, result=result))
        # Every target remains mandatory even if its requested state is already
        # set. No initial vector reaches panel(), ordered() or infer().
        reports.append(dict(i=i, invalid=None in gold, prediction=out, lists=proposals,
                            changes=changes, ms=elapsed[-1]))
    summary = dict(totals=totals, deletion=deleted, median_ms=median(elapsed),
                   brier={k:sum(v)/len(v) for k, v in (('missing_or_ambiguous', omission_brier),
                          ('missing_after_deletion', removal_brier), ('target_on_valid', target_brier))},
                   p95_ms=sorted(elapsed)[math.ceil(.95*len(elapsed))-1])
    strict, removal = totals['strict'], deleted['strict']
    passed = (strict['complete'] >= 8 and strict['blocked'] == 8 and strict['wrong'] == 0
              and removal['missing_nonempty'] == removal['distractor_wrong'] == 0)
    return dict(passed=passed, summary=summary, rows=reports)


def live():
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.optimize == 0
            and os.name == 'nt' and Path(sys.executable).resolve() == RUNTIME/'.local/py/python.exe',
            'Use a private Imperio interpreter with -I -B')
    sys.addaudithook(offline)
    os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                      HF_HUB_OFFLINE='1', TOKENIZERS_PARALLELISM='false', HF_HUB_DISABLE_TELEMETRY='1')
    sys.path.insert(0, str(HERE))
    import next_relevance
    from coverage_model import fit, panel
    source = RUNTIME/'src/next_relevance.py'
    require(Path(next_relevance.__file__).resolve() == source, 'Unexpected encoder source')
    for filename, pin in WEIGHTS.items():
        require(digest(RUNTIME/'.local/next-e5'/filename) == pin, 'Mismatched E5 asset')
    start = time.perf_counter()
    encoder = next_relevance.Encoder(e5=True)
    require(encoder.model.get_providers() == ['CPUExecutionProvider'], 'Unexpected provider')
    train = train_rows()
    groups = []
    for r in train:
        groups.append((panel(encoder, r['speech'], r['labels']),
                       [i for i, _ in r['targets']], [bit for _, bit in r['targets']]))
    print('Training panels', len(groups), 'feature seconds', round(time.perf_counter()-start, 2), flush=True)
    model = fit(groups)
    print('Fitted', model[1].tolist(), flush=True)
    rows = evaluation(train)
    trace = historical(rows)
    report = evaluate(model, encoder, rows, trace)
    report.update(train=TRAIN, held=HELD, e4b=TRACE if trace is not None else None, assets=WEIGHTS,
                  weights=model[1].tolist(), encoder=digest(source),
                  sources={p.name:digest(p) for p in (Path(__file__), HERE/'coverage_model.py',
                                                      HERE/'protocol.md')})
    path = ROOT/'.local'/f'conjunction-{time.time_ns()}.json'
    with path.open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(json.dumps(report['summary'], indent=2), flush=True)
    print('Pass', report['passed'], path, digest(path), flush=True)
    return 0 if report['passed'] else 2


if __name__ == '__main__':
    flags = argparse.ArgumentParser(description=__doc__)
    flags.add_argument('--live', action='store_true', required=True)
    flags.parse_args()
    raise SystemExit(live())
