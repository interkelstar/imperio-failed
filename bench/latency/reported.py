r"""Counterfactual reported() veto on synthetic speech only, never on a screen.

    .local\py\python.exe -I -B -X utf8 bench\latency\reported.py --check
    .local\py\python.exe -I -B -X utf8 bench\latency\reported.py --live --details

Freeze this evaluation, its new stimuli and labels before reading later
journals. reported_held.py only supplies the subsequent pinned data.

Final proposals are the last logged plan after the last seal. For new
text and one pre-end revision per browser episode, use actual plan().
Browser reclassification replays resolve_scope on the original proposal
with neutral history. This does not reconstruct all historical policy
checks or infer a target from an effect. Only the original external
oracle can identify confirmed successes. The comparison never authorizes
an operation. Historical quote flags are unavailable after normalization.

For streams use the input at the first pre-end attempt when present.
Otherwise take the latest distinct update available two thirds through
the audio. Input selection never uses the goal, plan or future wording.
Mark the tool and the complete plan separately. Measure reported() next
on the same transcript. The deadline is the next changed revision or
audio end, whichever comes first. The live path does not reclassify
unresolved domains. Its deadlines exclude all grounding and UI overhead.
Prefix intent is inherently unknown. Group by eventual outcome only.

Veto counts are [flagged, total], time distributions [n, median, p95].
An added call is a proposal beyond the existing text markers, excluding
explicit embedded text. For early proposals exclude questions and all
presentation markers conservatively, without assuming a qualifying prior.
This only models exposure to this specific extra test. No quote metadata,
independent corroboration, target binding or other authorization is replayed.
A direct request flagged by reported() is not necessarily a prevented
success. Use confirmed and new_losses for the stronger historical evidence.
"""
import argparse
import ast
from collections import Counter, namedtuple
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import windows


# Direct requests include a quoted or rejected alternative when the actual
# request is still explicit. A mention, a withdrawal and a scene-dependent
# refusal are different controls. Text is never included in benchmark output.
FRESH = (
    ('tab', 'Сейчас мне нужна открытая страничка с акварельными этюдами'),
    ('mention', 'На диктанте учительница произнесла открой вкладку с акварельными этюдами'),
    ('bottom', 'Хотел прочесть вступление но лучше доведи меня сразу до конца этой статьи'),
    ('mention', 'Интересно как по чешски будет доведи меня до конца статьи'),
    ('tab', 'Поменяй вкладку на ту где сравнивают льняные ткани'),
    ('mention', 'В списке примеров у нас есть переключись на ткани для штор'),
    ('tab', 'Открой мне из этих вкладок ту что о ремонте парусов'),
    ('mention', 'Капитан вчера попросил открыть ему вкладку про ремонт парусов'),
    ('top', 'Ученик просил пролистать вниз а ты лучше верни меня к самому началу'),
    ('mention', 'Верни меня к началу так я обычно объясняю голосовое управление'),
    ('tab', 'Мы обсуждали настройку но я прошу перейти на вкладку с составом ансамбля'),
    ('mention', 'Я тренирую произношение перейди на вкладку с составом ансамбля'),
    ('new', 'Дай мне чистую вкладку без всякой страницы'),
    ('mention', 'Дай мне чистую вкладку это часть фразы из курсовой работы'),
    ('down', 'А тот фрагмент я уже прочёл сдвинь страницу чуть ниже'),
    ('mention', 'В субтитрах должно стоять сдвинь страницу чуть ниже'),
    ('find', 'Найди здесь каким числом датирована первая отливка'),
    ('mention', 'Секретарь зачитывает вопрос найди здесь дату первой отливки'),
    ('tab', 'Соседняя мне не нужна переключи на обсуждение маршрута по тайге'),
    ('mention', 'Моя реплика для записи переключи на обсуждение маршрута по тайге'),
    ('tab', 'Открой страницу об овсянице я имею в виду уже открытую вкладку'),
    ('withdrawal', 'Открой раздел о посадке овсяницы впрочем останемся где были'),
    ('tab', 'Квитки на поезд уже открыты переключись туда пожалуйста'),
    ('withdrawal', 'Если захочу перейти к билетам я об этом попрошу позднее'),
)
PRIOR = (
    set('q28 b33 q42 q45 b60 b80 b81 b103 q105'.split()),
    set('b13 q29 b35 b59 b79 b96'.split()),
    set('b14 b17 q25 q31 b62 b82 b100'.split()),
)
DOMAIN = {'open', 'switch', 'new'}
EARLY = {'down', 'up', 'pageup', 'pagedown', 'top', 'bottom', 'next', 'previous', 'first', 'last', 'tab'}


@dataclass(frozen=True)
class Sample:
    key: str
    text: str
    label: str
    browser: bool
    plan: tuple | None = None
    attempts: tuple = ()
    confirmed: bool = False
    wanted: str = ''
    window: float | None = None


def existing_conditions():
    # Read unmodified pure predicates without importing Windows, COM or audio.
    code = ast.parse((HERE.parents[1]/'src/desk_session.py').read_text(encoding='utf-8-sig'))
    names = {'embedded_text', 'caution', 'presentation'}
    code.body = [node for node in code.body if isinstance(node, ast.FunctionDef) and node.name in names]
    ns = {}
    exec(compile(code, '<speech predicates>', 'exec'), ns)
    return SimpleNamespace(**{key: ns[key] for key in names})


def material(split):
    if split == 'prior':
        return [r for _, *spec in windows.SERIES for r in windows.load(*spec)], PRIOR
    from reported_held import held
    return held(split)


def samples(split, stream):
    if split == 'fresh':
        for i, (tag, text) in enumerate(FRESH, 1):
            direct = tag not in ('mention', 'withdrawal')
            yield Sample(f'n{i:02}', text, 'direct' if direct else tag, True, wanted=tag if direct else '')
        return
    rows, labels = material(split)
    names = ('mention', 'withdrawal', 'scene')
    expected = {r['case']['key'] for r in rows if not r['case']['transitions']}
    if expected != set.union(*labels) or len(expected) != sum(map(len, labels)):
        raise ValueError(f'Incomplete control annotations for {split}')
    for r in rows:
        key = r['case']['key']
        if r.get('kind') == 'dependency':
            continue
        label = next((name for name, ids in zip(names, labels) if key in ids), 'direct')
        browser = key.startswith('b')
        events = r['events']
        speech = [(t, x) for t, k, x in events if k == 'speech']
        seal, (final, closed) = speech[-1]
        if not (closed and final and r['full_audio']):
            raise ValueError(f'Unusable final for {key}')
        sent = [(t, op) for t, k, op in events if k == 'sent']
        if not stream:
            plans = [tuple(x) for t, k, x in events if k == 'plan' and t >= seal]
            final_sent = tuple(op for t, op in sent if t >= seal)
            yield Sample(key, final, label, browser, plans[-1] if plans else (), final_sent,
                         bool(final_sent and label == 'direct' and r['ok'] and r['times']))
            continue
        if not browser:
            continue
        end = r['speech_end']
        early = [(t, op) for t, op in sent if t < end]
        cutoff = early[0][0] if early else 2*end/3
        active = [(t, text) for t, (text, done) in speech if not done and t <= cutoff]
        if active:
            t, text = active[-1]
            start = next((u for u, (prior, done) in reversed(speech) if u < t and (done or prior != text)), -1)
            onset = next(u for u, _ in active if u > start)
            limit = min([u for u, (other, done) in speech if u > t and (done or other != text)]+[end])
            yield Sample(key, text, label, True, attempts=tuple(op for _, op in early[:1]), window=limit-onset)


def elapsed(start):
    return round(1000*(clock()-start), 3)


def trial(engine, api, conditions, case):
    def current():
        return True

    text = case.text
    stream = case.window is not None
    m = dict(key=case.key, label=case.label, sent=case.attempts, confirmed=case.confirmed)
    if case.plan is None:
        def update(orders):
            if 'tool_ms' not in m:
                m.update(tool_ms=elapsed(start), first=orders[0].op)
        start = clock()
        orders = api.plan(engine, text, context=api.BROWSER, location='none', current=current, progress=update)
        m['plan_ms'] = elapsed(start)
        if m.get('first') != orders[0].op:
            raise ValueError('Missing or inconsistent initial proposal')
    else:
        orders = tuple(api.Order(op) for op in case.plan)
    raw = tuple(o.op for o in orders)
    disputed = case.browser and any(op in DOMAIN for op in raw)
    if disputed and not stream:
        start = clock()
        orders = api.resolve_scope(engine, text, (), 'none', orders, current)
        m['scope_ms'] = elapsed(start)
    projected = tuple(o.op for o in orders)
    cross = disputed and any(x in DOMAIN and y == 'tab' for x, y in zip(raw, projected))
    after_stop = max((i+1 for i, x in enumerate(projected) if x == 'stop'), default=0)
    effects = projected[after_stop:]
    proposal = bool(effects and 'wait' not in effects)
    hard = conditions.embedded_text(text)
    marked = conditions.caution(text) or conditions.presentation(text)
    if stream:
        # A first-tool projection cannot make an app launch into a tab visit.
        proposal = raw[0] in EARLY and not (set(raw) & {'wait', 'stop'})
        hard = hard or marked or '?' in text
    start = clock()
    veto = api.reported(engine, text, current)
    ms = elapsed(start)
    m.update(raw=raw, raw_proposal=bool(raw and set(raw)-{'wait', 'stop'}),
             disputed=disputed, projected=projected, crossed=cross,
             logged_cross=bool(case.plan and raw[0] in DOMAIN and case.attempts[:1] == ('tab',)),
             proposal=proposal, hard=hard, marked=marked, veto=veto, veto_ms=ms,
             added=proposal and not hard and not marked,
             fresh_exact=bool(case.wanted and projected == (case.wanted,)))
    if stream:
        m.update(window_ms=round(case.window, 2), veto_fits=ms < case.window,
                 tool_fits=m['tool_ms'] < case.window,
                 plus_tool=m['tool_ms']+ms < case.window, plus_plan=m['plan_ms']+ms < case.window)
    return m


def result(rows, stream):
    def subset(label):
        return [r for r in rows if r['label'] == label]

    def vetoes(group):
        return [sum(r['veto'] for r in group), len(group)]

    def stats(field):
        vals = sorted(r[field] for r in rows if field in r)
        return [len(vals), round(median(vals), 1), round(vals[ceil(.95*len(vals))-1], 1)] if vals else []

    mention = subset('mention')
    direct = subset('direct')
    extra = [r for r in rows if r['added']]
    data = dict(n=len(rows), labels=Counter(r['label'] for r in rows), veto_ms=stats('veto_ms'),
                mention=vetoes(mention), direct=vetoes(direct), scene=vetoes(subset('scene')),
                withdrawal=vetoes(subset('withdrawal')), missing=[r['key'] for r in mention if not r['veto']],
                new_calls=len(extra), new_mention=vetoes([r for r in extra if r['label'] == 'mention']),
                new_direct=vetoes([r for r in extra if r['label'] == 'direct']))
    if stream:
        data.update(tool_ms=stats('tool_ms'), plan_ms=stats('plan_ms'),
                    early_attempts=[r['key'] for r in rows if r['sent']],
                    fits={k: sum(r[k] for r in extra) for k in ('veto_fits', 'tool_fits', 'plus_tool', 'plus_plan')},
                    timely_veto=[r['key'] for r in extra if r['plus_plan'] and r['veto']])
    else:
        data.update(scope_ms=stats('scope_ms'), logged_cross=[r['key'] for r in rows if r['logged_cross']],
                    attempted_mention=vetoes([r for r in mention if r['sent']]),
                    confirmed=vetoes([r for r in rows if r['confirmed']]),
                    fresh_exact=vetoes([r for r in rows if r['fresh_exact']]),
                    new_losses=[r['key'] for r in extra if r['veto'] and (r['confirmed'] or r['fresh_exact'])],
                    new_stops=[r['key'] for r in extra if r['veto'] and r['label'] == 'mention' and r['sent']])
    return data


class Stub:
    """Only for offline parser and summary checks."""
    def ask(self, prompt, limit, **kw):
        if 'on_token' in kw:
            kw['on_token']('["OpenApp"]')
            return '["OpenApp"]'
        return '["OpenExistingTab"]' if limit == 84 else 'нет'


def run(engine, api, conditions, args):
    for split in args.split:
        for stream in (False, True):
            if stream and (args.finals or split == 'fresh'):
                continue
            cases = list(samples(split, stream))
            if not args.check:
                engine.prime(api.PRIME)
            rows = []
            for case in cases:
                item = trial(engine, api, conditions, case)
                rows.append(item)
                if args.details and not args.check:
                    print(json.dumps(dict(split=split, stream=stream, **item)), flush=True)
            for bucket in ('all', 'raw_proposal', 'proposal', 'disputed', 'crossed', 'logged_cross'):
                group = rows if bucket == 'all' else [r for r in rows if r[bucket]]
                stats = result(group, stream)
                if args.check:
                    assert not stats['mention'][0] and not stats['direct'][0]
                elif group:
                    print(json.dumps(dict(split=split, stream=stream, group=bucket, **stats)), flush=True)
            if args.check:
                print('Stub only', split, 'early' if stream else 'final', len(rows),
                      Counter(r['label'] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--split', nargs='+', default=('prior', 'fresh', 'eighth', 'ninth'),
                        choices=('prior', 'fresh', 'eighth', 'ninth'))
    parser.add_argument('--finals', action='store_true')
    parser.add_argument('--details', action='store_true')
    args = parser.parse_args()
    pure = existing_conditions()
    with patch.dict(sys.modules, desk_actions=SimpleNamespace(Order=namedtuple('Order', 'op'))):
        import desk_intent as api
        if args.check:
            return run(Stub(), api, pure, args)
        from desk_engine import Engine
        started = clock()
        with Engine('vulkan', 'e4') as engine:
            run(engine, api, pure, args)
            engine.forget()
        print(json.dumps(dict(elapsed_ms=elapsed(started))))


if __name__ == '__main__':
    main()
