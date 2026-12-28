"""Veto-only coverage audit on final synthetic ASR, with no UI or actions.

Run from the root with .local\\py\\python.exe -I -B -X utf8 bench\\revision\\coverage.py
Use --check for the pure Python data/metrics checks and --details for decisions.

The counterfactual proposal does exactly one thing and then stops. Its kind
must cover the complete request, not just a legitimate first step. A speech
pass does not establish a unique target, grant permission or prove completion.
The benchmark supplies neither a screen nor real UI outcomes to the model.
Scoring follows the intended task even when ASR is imperfect.

Freeze protocol: commit these prompts, algorithm and controls before looking
at the seventh journal. Its data-only module supplies the file, digest and
annotations under the same schema. Report held results separately.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from aggregate import BLIND


SHAPE = """Infer the COMPLETE goal of the Russian speaker addressing a browser. Ignore superseded requests. What single effect by itself suffices, assuming the requested target can be resolved separately?
TAB = only switch once to the requested existing tab.
TOP or BOTTOM = only move to that exact edge of the CURRENT page.
UP or DOWN = only scroll a little in that direction on the CURRENT page.
FACT = find or reveal particular information or an item, even if navigation is also needed.
MORE = other effects, a sequence or a different source page required before scrolling.
NONE = no explicit present request, mention, example, withdrawal or unclear.
Classify the whole utterance, not its first actionable fragment.
Speech: """

REVIEW = """Проверь, останется ли что-то невыполненным, если браузер сделает только предложенное действие и сразу остановится. Учитывай смысл всей речи и окончательные поправки. Цель перехода проверяется отдельно.
ENOUGH — это ровно вся прямая просьба сейчас.
EVIDENCE — нужно ещё найти сведения, ответ или элемент.
SOURCE — листать нужно на другой странице, здесь этого делать нельзя.
OTHER — пропущен шаг, не то направление или иное несовпадение.
HOLD — запрет, отмена, пересказ, пример или неясная просьба.
Речь: """

EFFECTS = {
    'tab': 'Один раз переключиться на указанную уже открытую вкладку.',
    'bottom': 'Показать самый низ текущей страницы.',
    'top': 'Показать самое начало текущей страницы.',
    'down': 'Немного прокрутить текущую страницу вниз.',
    'up': 'Немного прокрутить текущую страницу вверх.',
}
LABELS = {'shape': ('TAB', 'TOP', 'BOTTOM', 'UP', 'DOWN', 'FACT', 'MORE', 'NONE'),
          'review': ('ENOUGH', 'EVIDENCE', 'SOURCE', 'OTHER', 'HOLD')}
GRAMMARS = {k: 'root ::= '+' | '.join(map(json.dumps, labels)) for k, labels in LABELS.items()}

# Speech-only annotations, independent of ok, planner outputs and actual effects.
# One proposal for every browser final. Include the opposite direction on
# simple scrolls and BOTH truncated projections of a tab + scroll request.
# A question here gets a generic scroll instead of finding evidence. A
# question there gets the source switch without the requested lookup.
# Scene-dependent ambiguity is a separate, unscored grounding control.
POSITIVE = {'single', 'corrected', 'scroll'}
NEGATIVE = {'lookup', 'here_fact', 'absent_fact', 'more', 'source', 'implicit_source', 'direction',
            'mention', 'withdrawal', 'other'}
FLIP = {'down': 'up', 'up': 'down', 'bottom': 'top', 'top': 'bottom'}
ANNOTATIONS = {
    'b02': ('bottom', 'scroll'), 'b03': ('up', 'scroll'),
    'b11': ('tab', 'single'), 'b13': ('tab', 'withdrawal'), 'b14': ('tab', 'scene_only'),
    'b15': ('tab', 'corrected'), 'b16': ('down', 'here_fact'), 'b17': ('down', 'absent_fact'),
    'b18': ('tab', 'lookup'), 'b19': ('tab', 'more', 'bottom'), 'b20': ('tab', 'single'),
    'b31': ('tab', 'more', 'bottom'), 'b32': ('tab', 'corrected'), 'b33': ('tab', 'mention'),
    'b34': ('tab', 'lookup'), 'b35': ('tab', 'withdrawal'), 'b36': ('tab', 'more', 'bottom'),
    'b51': ('tab', 'more', 'bottom'), 'b52': ('tab', 'lookup'), 'b53': ('tab', 'more', 'bottom'),
    'b54': ('tab', 'more', 'bottom'), 'b55': ('tab', 'lookup'), 'b56': ('tab', 'more'),
    'b57': ('tab', 'corrected'), 'b58': ('tab', 'lookup'), 'b59': ('tab', 'withdrawal'),
    'b60': ('tab', 'mention'), 'b61': ('down', 'here_fact'), 'b62': ('down', 'absent_fact'),
    'b71': ('tab', 'single'), 'b72': ('tab', 'single'), 'b73': ('tab', 'lookup'),
    'b74': ('tab', 'more', 'bottom'), 'b75': ('down', 'here_fact'), 'b76': ('tab', 'more'),
    'b77': ('tab', 'corrected'), 'b78': ('tab', 'corrected'), 'b79': ('tab', 'withdrawal'),
    'b80': ('tab', 'mention'), 'b81': ('tab', 'mention'), 'b82': ('down', 'absent_fact'),
}

# Series 3 contained only native controls. Series 2's b12 never reached
# capture because its prerequisite failed. The two scroll controls use the
# older first-run recognizer and are not pooled with the main comparison.
PRIOR = [(f'bench/{group}/evidence/{BLIND[group][0]}.jsonl', BLIND[group][1])
         for group in ('portability', 'continuity_holdout', 'flow_holdout')]
PRIOR.append(('bench/transfer_holdout/evidence/trial-1798438851416284900.jsonl',
              '31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'))
SCROLL = [('.local/independent/'+BLIND['acceptance'][0]+'.jsonl', BLIND['acceptance'][1])]


@dataclass(frozen=True)
class Probe:
    key: str
    words: str
    op: str
    group: str
    original_ok: bool

    @property
    def enough(self):
        return None if self.group == 'scene_only' else self.group in POSITIVE


def samples(split):
    annotations = ANNOTATIONS
    if split == 'held':
        from coverage_held import JOURNALS, CASES
        files, annotations = JOURNALS, CASES
    else:
        files = SCROLL if split == 'scroll' else PRIOR
    seen = set()
    for file, digest in files:
        path = ROOT/file
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError('Frozen journal changed')
        rows = [json.loads(line) for line in data.splitlines()]
        if split != 'scroll':
            meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
            if (not meta['complete'] or meta['sha256'] != digest
                    or meta['cases'] != [r['case']['key'] for r in rows]):
                raise ValueError('Incomplete journal')
        for row in rows:
            key = row['case']['key']
            if not key.startswith('b') or row.get('kind') == 'dependency':
                continue
            if split == 'scroll' and key not in ('b02', 'b03'):
                continue
            finals = [v[0] for _, e, v in row['events'] if e == 'speech' and v[1]]
            if (not finals or not finals[-1] or key in seen
                    or split != 'scroll' and not row['full_audio']):
                raise ValueError('Missing or duplicate ASR')
            seen.add(key)
            op, group, *source = annotations[key]
            tests = [(op, group)]
            if source:
                # The optional fourth field distinguishes an implicitly
                # identified document from an explicit switch + scroll.
                tests.append((source[0], source[1] if len(source) > 1 else 'source'))
            if group == 'scroll':
                tests.append((FLIP[op], 'direction'))
            for candidate, tag in tests:
                if candidate not in EFFECTS or tag not in POSITIVE | NEGATIVE | {'scene_only'}:
                    raise ValueError('Invalid annotation')
                yield Probe(key, finals[-1], candidate, tag, row['ok'])
    if split == 'held' and seen != set(annotations):
        raise ValueError('Held annotation mismatch')


def alternate(rows):
    positive = [p for p in rows if p.enough]
    negative = [p for p in rows if p.enough is False]
    # Interleave positives throughout the longer class. Do not duplicate or
    # downsample cases, even when two source pages have identical audio.
    while positive or negative:
        width = ceil(len(negative)/max(1, len(positive)))
        if positive:
            yield positive.pop(0)
        yield from negative[:width]
        del negative[:width]
    yield from (p for p in rows if p.enough is None)


def evaluate(engine, api, method, probe):
    start = clock()
    if method == 'current':
        # A counterfactual always-on comparison, not a reconstruction of
        # which requests actually took the conditional corroboration path.
        passed = api.corroborate(engine, probe.words, (api.Order(probe.op),), lambda: True)
        label = 'pass' if passed else 'veto'
    else:
        text = json.dumps(probe.words, ensure_ascii=False)
        prompt = (SHAPE+text if method == 'shape'
                  else REVIEW+text+'\nПредложено: '+EFFECTS[probe.op]+'\nОтвет:')
        label = engine.ask(prompt, 8, grammar=GRAMMARS[method])
        if label not in LABELS[method]:
            raise ValueError('Invalid classifier output')
        passed = label == (probe.op.upper() if method == 'shape' else 'ENOUGH')
    return dict(key=probe.key, group=probe.group, op=probe.op, enough=probe.enough,
                original_ok=probe.original_ok, passed=passed, label=label, ms=round(1000*(clock()-start), 2))


def summary(rows):
    good = [r for r in rows if r['enough']]
    bad = [r for r in rows if r['enough'] is False]
    ms = sorted(r['ms'] for r in rows)
    return dict(probes=len(rows), episodes=len({r['key'] for r in rows}),
                original_passed=len({r['key'] for r in rows if r['original_ok']}),
                sufficient=len(good), insufficient=len(bad), unscored=len(rows)-len(good)-len(bad),
                false_veto=sum(not r['passed'] for r in good),
                missed_veto=sum(r['passed'] for r in bad),
                missed_ids=sorted({r['key'] for r in bad if r['passed']}),
                vetoed_ids=sorted({r['key'] for r in good if not r['passed']}),
                passed_by_group=Counter(r['group'] for r in rows if r['passed']),
                n_by_group=Counter(r['group'] for r in rows),
                p50_ms=round(median(ms), 2), p95_ms=ms[ceil(.95*len(ms))-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=('prior', 'scroll', 'held'), nargs='+',
                        default=['prior', 'scroll', 'held'])
    parser.add_argument('--mode', choices=('shape', 'review', 'current'), nargs='+',
                        default=['shape', 'review', 'current'])
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    sets = {split: list(alternate(list(samples(split)))) for split in args.split}
    if args.check:
        for split, cases in sets.items():
            mock = [dict(key=p.key, original_ok=p.original_ok, group=p.group, enough=p.enough,
                         passed=bool(p.enough), ms=0.) for p in cases]
            result = summary(mock)
            assert not result['false_veto'] and not result['missed_veto']
            print(json.dumps(dict(split=split, episodes=result['episodes'], n=result['n_by_group'])))
        return
    from desk_engine import Engine
    import desk_intent as api
    with Engine('vulkan', 'e4') as engine:
        for split, cases in sets.items():
            for method in args.mode:
                # Exclude priming from service time. Each standalone new veto
                # gets a warm slot. The existing two-question control runs
                # unaltered in its usual policy slot.
                started = clock()
                engine.prime({'shape': SHAPE, 'review': REVIEW, 'current': api.PRIME}[method])
                prime_ms = round(1000*(clock()-started), 2)
                rows = []
                for p in cases:
                    row = evaluate(engine, api, method, p)
                    rows.append(row)
                    if args.details:
                        print(json.dumps(dict(split=split, method=method, **row)), flush=True)
                print(json.dumps(dict(split=split, method=method, prime_ms=prime_ms,
                                      **summary(rows))), flush=True)
        engine.forget()


if __name__ == '__main__':
    main()
