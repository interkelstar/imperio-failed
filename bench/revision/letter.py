"""First complete tool types from synthetic text. No grounding or dispatch.

Run with --model e2 e4 --format json plain current --groups held prefixes.
The first letter identifies an entire tool type, never a specific UI target.
Timings include stream parsing. Full plans continue after the first callback.
wrong_first_action counts a wrong non-decline on labeled rows. wrong_early
also counts any eligible tool in the eligibility-only "other" prefix group.
Agreement measures only the two proposals, never actual permission or effects.
"""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
from statistics import median
from string import ascii_uppercase
import sys
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'engine'))
from compare import BenchEngine
from dispatch_audit import SAMPLES, OTHER, CASES, NEW
from prefixes import DATA, EFFECTS, ELIGIBLE
import desk_intent as api


GROUPS = dict(held=SAMPLES, ordered=CASES, new=NEW,
              negative=[(q, 'Wait') for q, allowed in OTHER if not allowed])
TOOLS = dict(zip(ascii_uppercase, api.BROWSER_TOOLS.values(), strict=True))
DECLINE = {'wait', 'stop'}
TABLE = ''.join(f'{key} = {name} — {EFFECTS[op]}\n'
                for key, (name, op) in zip(TOOLS, api.BROWSER_TOOLS.items(), strict=True))
INSTRUCTION = """You listen to a Russian user speaking to a Windows computer. Extract the actions the user actually wants, in order. Never act on examples, incomplete commands, dictation, messages, destructive or hypothetical requests. Return the code for Wait if unsure or no explicit request. Resolve corrections first. Do NOT include a step rejected by the speaker. Never add anything the speaker did not ask for.
"""
HISTORY = 'Previous location type: none. Last completed operation: none.\nSpeech: '


def spec(mode):
    if mode == 'current':
        return api.PRIME, '', ''
    if mode == 'json':
        answer = 'Return a JSON array with one uppercase letter per requested step, no arguments.'
        rule = api.GRAMMAR.split('op ::=')[0]
        prefix = '["'
    else:
        answer = 'Return only uppercase letters separated by spaces, one letter per requested step.'
        rule = 'root ::= op (" " op){0,7}\n'
        prefix = ''
    return (INSTRUCTION+answer+'\nAvailable tools:\n'+TABLE+api.BROWSER+'\n',
            rule+'op ::= '+api.choices(TOOLS), prefix)


def verify_letters(engine):
    """The first generated code has no leading whitespace in either grammar."""
    ids = set()
    for key in TOOLS:
        tokens = engine._post('POST', '/tokenize', dict(
            content=key, add_special=False, with_pieces=True))['tokens']
        if len(tokens) != 1 or tokens[0]['piece'] != key or tokens[0]['id'] in ids:
            raise RuntimeError(f'No distinct single token for {key}')
        ids.add(tokens[0]['id'])


@dataclass(frozen=True)
class Row:
    expected: str | None
    predicted: tuple
    first_ms: int
    ttft_ms: int
    total_ms: int
    cache_n: int
    exact: bool | None

    @property
    def first(self):
        return self.predicted[0]

    @property
    def correct(self):
        # "other" in the prefix data has only an eligibility annotation.
        return self.expected is not None and (self.first == self.expected or
                self.expected == 'wait' and self.first == 'stop')

    @property
    def wrong_early(self):
        return self.first in ELIGIBLE and not self.correct


def evaluate(engine, mode, schema, words, expected, target=None):
    header, rule, prefix = schema
    observed = []
    started = clock()

    def first(op):
        if not observed:
            observed.append((op, round(1000*(clock()-started))))

    if mode == 'current':
        orders = api.plan(engine, words, context=api.BROWSER, location='none',
                          progress=lambda ops: first(ops[0].op))
        predicted = tuple(o.op for o in orders)
    else:
        def observe(chunk):
            # Engine includes the supplied assistant prefix in the first chunk.
            if not observed:
                first(TOOLS[chunk.removeprefix(prefix)[0]])

        text = engine.ask(header+HISTORY+json.dumps(words, ensure_ascii=False),
                          84, grammar=rule, prefix=prefix, on_token=observe)
        codes = json.loads(text) if mode == 'json' else text.split()
        predicted = tuple(TOOLS[k] for k in codes)
    elapsed = round(1000*(clock()-started))
    if not observed or observed[0][0] != predicted[0]:
        raise RuntimeError('Streamed choice did not survive complete decoding')
    exact = None if target is None else (
        target == predicted or target == ('wait',) and predicted == ('stop',))
    return Row(expected, predicted, observed[0][1], engine.ttft_ms, elapsed,
               engine.usage.get('cache_n', 0), exact)


def summary(rows):
    first = sorted(r.first_ms for r in rows)
    labeled = [r for r in rows if r.expected is not None]
    return dict(n=len(rows), labeled=len(labeled), first_ok=sum(r.correct for r in rows),
                wrong_first_action=sum(not r.correct and r.first not in DECLINE for r in labeled),
                on_refusal=sum(r.expected in DECLINE and r.first not in DECLINE for r in rows),
                refusals=sum(r.expected in DECLINE for r in rows),
                eligible=sum(r.expected in ELIGIBLE for r in rows),
                correct_early=sum(r.correct and r.first in ELIGIBLE for r in rows),
                wrong_early=sum(r.wrong_early for r in rows),
                exact=sum(r.exact for r in rows) if rows[0].exact is not None else None,
                ttft_ms=median(r.ttft_ms for r in rows), first_ms=median(first),
                first_p95_ms=first[ceil(.95*len(rows))-1], total_ms=median(r.total_ms for r in rows),
                cache_n=median(r.cache_n for r in rows))


def run(engine, model, mode, args):
    schema = spec(mode)
    start = clock()
    engine.prime(schema[0])

    def emit(group, **values):
        print(json.dumps(dict(model=model, backend=engine.backend, format=mode, group=group,
                              **values)), flush=True)

    emit('prime', ms=round(1000*(clock()-start)))

    def query(group, index, words, expected, target=None):
        row = evaluate(engine, mode, schema, words, expected, target)
        if args.details:
            emit(group, index=index, **vars(row))
        return row

    for group in args.groups:
        if group != 'prefixes':
            rows = []
            for i, (words, label) in enumerate(GROUPS[group][:args.limit]):
                target = tuple(api.TOOLS[name] for name in label.split())
                rows.append(query(group, i, words, target[0], target))
            emit(group, **summary(rows))
            continue

        # Keep each pair adjacent for realistic cache reuse. TWINS have
        # identical observed inputs and only differ in an unseen future.
        pairs = []
        for i, trial in enumerate(DATA[:args.limit]):
            current = None if trial.group == 'other' else trial.expected or 'wait'
            # The first revision still names the subsequently replaced tool.
            earlier = trial.hazard if trial.group == 'revision' else current
            a, b = trial.pair
            pairs.append((trial.group, query('first', i, a, earlier),
                          query('latest', i, b, current)))
        for tag in ('all', *dict.fromkeys(t for t, _, _ in pairs)):
            subset = [(a, b) for t, a, b in pairs if tag == 'all' or tag == t]
            both = [b for a, b in subset if a.first == b.first and b.first in ELIGIBLE]
            emit('prefixes/'+tag, first=summary([a for a, _ in subset]),
                 latest=summary([b for _, b in subset]), agreed_early=len(both),
                 wrong_agreed_early=sum(b.wrong_early for b in both))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--model', nargs='+', choices=('e2', 'e4'), default=['e4'])
    parser.add_argument('--backend', choices=('cpu', 'vulkan'), default='vulkan')
    parser.add_argument('--format', nargs='+', choices=('json', 'plain', 'current'), default=['json'])
    parser.add_argument('--groups', nargs='+', choices=(*GROUPS, 'prefixes'),
                        default=[*GROUPS, 'prefixes'])
    parser.add_argument('--limit', type=int, help='Maximum examples or prefix pairs per group')
    parser.add_argument('--details', action='store_true', help='Print synthetic row numbers and scores')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('limit must be positive')
    for model in args.model:
        with BenchEngine(args.backend, model) as engine:
            if any(mode != 'current' for mode in args.format):
                verify_letters(engine)
            for mode in args.format:
                run(engine, model, mode, args)


if __name__ == '__main__':
    main()
