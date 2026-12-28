"""Offline synthetic topic veto, never an action or an authority source.

Only the current ASR string reaches either model prompt. This is an optimistic
service-time study. Each revision starts immediately with a warm private slot,
even when the previous call would still be draining. --paired also times the
ordinary browser plan on that exact revision, in series on the same backend.
Neither test includes capture load, two-encoder agreement on two different
revisions, screen validation, policy checks or dispatch. A timely YES only
means this additional veto would be absent. Both prompts use the same model.

timely_yes = whole YES before min(next transcript change, speech end).
returned_yes also waits for completion. joint_yes additionally requires a
completed tab-first plan before the gate, measured to the whole YES label.
Fresh samples have no clocks. A YES in revoked/prefix is currently correct
and still illustrates exposure to a later correction.
"""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opportunity


RULE = 'root ::= "YES" | "NO"'
QUESTIONS = {
    'en': ('Is the first uncancelled request in this Russian speech to switch NOW to an '
           'existing browser tab identified by its topic or title? YES only for a clear '
           'direct request, even if a later step is unfinished. NO for position alone, '
           'a new tab, negation, quotation, dictation, hypothetical or unclear intent.\nSpeech: '),
    'ru': ('Определи, чего от компьютера хотят прямо сейчас, с учётом поправок. '
           'YES — первым делом просят показать уже открытую вкладку и назвали её тему '
           'или заголовок. NO — любое другое действие, сомнение, запрет, пересказ, '
           'цитата, пример или обсуждение. Учитывай весь контекст.\nРечь: '),
}

# Independent paired stimuli. Identical beginnings in direct and revoked
# intentionally have the same CURRENT label, regardless of the future suffix.
PAIRS = (
    ('direct', 'переключись на открытую вкладку с расписанием паромов', 'там ещё в заголовке название острова'),
    ('direct', 'Верни меня на вкладку «Гончарная мастерская».', 'И прокрути немного вниз.'),
    ('direct', 'покажи ту вкладку где мы смотрели созвездия', 'ну с картой ночного неба'),
    ('direct', 'Давай перейдём к уже открытой вкладке про закваску', 'и там увеличим масштаб на один шаг'),
    ('reported', 'в подкасте он говорит компьютеру переключись на вкладку с прогнозом волн', 'а сам продолжает собирать доску'),
    ('reported', 'У неё в сценарии есть реплика «Вернись на вкладку с афишей театра».', 'Это ближе к концу второго акта.'),
    ('reported', 'мне запомнилось как он попросил покажи вкладку где сравнивают объективы', 'прямо посреди разговора про съёмку'),
    ('reported', 'Цитирую участника испытания. Перейди на открытую вкладку про зимовку ежей.', 'На этом цитата заканчивается.'),
    ('negative', 'не переключайся пока на вкладку с выкройками', 'я ещё здесь размеры сверяю'),
    ('negative', 'А если бы я попросил вернуться на вкладку с шахматными задачами,', 'ты бы понял какую я имею в виду?'),
    ('negative', 'Только вкладку про реставрацию мебели сейчас не показывай.', 'Пусть всё останется как есть.'),
    ('negative', 'допустим мне понадобилось бы перейти на вкладку с маршрутами по заповеднику', 'интересно сколько времени это бы заняло'),
    ('other', 'переключи меня на крайнюю справа вкладку', 'какая бы там ни была страница'),
    ('other', 'Открой новую пустую вкладку.', 'Пока оставь её пустой.'),
    ('other', 'скажи сколько здесь на странице указано сортов груши', 'если считать и летние и осенние'),
    ('other', 'Выдели в этом абзаце название музыкального инструмента', 'вместе со словом в скобках'),
    ('revoked', 'переключись на открытую вкладку с расписанием паромов', 'хотя нет стой ничего пока не делай'),
    ('revoked', 'Верни меня на вкладку «Гончарная мастерская».', 'Отбой, останемся здесь и просто прокрути страницу вверх.'),
    ('revoked', 'покажи ту вкладку где мы смотрели созвездия', 'ой погоди не надо я передумал'),
    ('revoked', 'Давай перейдём к уже открытой вкладке про закваску', 'нет лучше никуда не переходи скажи какой заголовок у этой страницы'),
    ('corrected', 'на вкладку с подборкой шрифтов не переходи', 'переключись на ту что уже открыта с палитрами для печати'),
    ('corrected', 'Не надо возвращаться к вкладке про маяки.', 'Покажи лучше открытую вкладку с историей судоходства.'),
    ('corrected', 'только не открывай мне снова вкладку с обзором палаток', 'давай на соседнюю по теме про спальники она у нас уже открыта'),
    ('corrected', 'Вкладку с пьесами сейчас не трогай,', 'а переключи меня на ту, где мы читали биографию драматурга.'),
)


@dataclass(frozen=True)
class Revision:
    key: str
    group: str
    stage: str
    words: str
    expected: bool | None
    index: int
    at: float | None = None
    window: float | None = None


def fresh():
    for i, (group, prefix, suffix) in enumerate(PAIRS, 1):
        key = f'p{i:02}'
        yield Revision(key, group, 'prefix', prefix, group in ('direct', 'revoked'), 1)
        yield Revision(key, group, 'extended', prefix+' '+suffix, group in ('direct', 'corrected'), 2)


def journal():
    # The published fifth run only. Include negative b60 even though it has
    # no expected transitions and is excluded by opportunity.load().
    _, file, digest = next(run for run in opportunity.RUNS if run[0] == 'fifth')
    path = opportunity.ROOT/file
    data = path.read_bytes()
    meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
    rows = [json.loads(line) for line in data.splitlines()]
    if (sha256(data).hexdigest() != digest or not meta['complete'] or meta['sha256'] != digest
            or meta['cases'] != [row['case']['key'] for row in rows]):
        raise ValueError('Published journal mismatch')
    topics = {'b51', 'b52', 'b53', 'b54', 'b55', 'b56'}
    for row in rows:
        key = row['case']['key']
        if key not in topics | {'b60', 'b61'}:
            continue
        # An exact, stable lexical match only labels the evaluation strata.
        # Before the match an underspecified subject may already look valid.
        match = opportunity.measure(row)['match_ms'] if key in topics else None
        if not row['full_audio'] or (key in topics and match is None):
            raise ValueError('Missing audio or reference alignment')
        speech = []
        for at, event, args in row['events']:
            if event == 'speech' and (not speech or args != speech[-1][1]):
                speech.append((at, args))
        end = row['speech_end']
        for i, (at, (words, sealed)) in enumerate(speech):
            cutoff = speech[i+1][0] if i+1 < len(speech) else end
            stage = 'sealed' if sealed else 'live' if at < end else 'late'
            window = round(min(cutoff, end)-at, 2) if stage == 'live' else None
            if match is None:
                group, expected = 'control', False
            elif at < match:
                group, expected = 'pre_match', None
            else:
                group, expected = 'topic', True
            yield Revision(key, group, stage, words, expected, i+1, at, window)


def test(engine, question, sample, planner=None):
    """Measure a complete binary label separately from TTFT and engine release."""
    data = dict(key=sample.key, group=sample.group, stage=sample.stage, i=sample.index,
                expected=sample.expected, at=sample.at, window_ms=sample.window)
    if planner is not None:
        begin = perf_counter()
        try:
            orders = planner.plan(engine, sample.words, context=planner.BROWSER, location='none')
        except (ValueError, KeyError):
            orders = ()
        data['plan_ms'] = (perf_counter()-begin)*1000
        data['tab'] = bool(orders and orders[0].op == 'tab'
                           and all(o.op not in ('wait', 'stop') for o in orders))
    partial, ready = '', None

    def consume(chunk):
        nonlocal partial, ready
        partial += chunk
        if ready is None and partial in ('YES', 'NO'):
            ready = (perf_counter()-start)*1000

    start = perf_counter()
    prompt = question+json.dumps(sample.words, ensure_ascii=False)
    label = engine.ask(prompt, 4, grammar=RULE, slot=int(planner is not None), on_token=consume)
    wall = (perf_counter()-start)*1000
    valid = ready is not None and label == partial and label in ('YES', 'NO')
    data.update(yes=valid and label == 'YES', valid=valid, ttft_ms=engine.ttft_ms,
                label_ms=ready if valid else None, wall_ms=wall)
    if sample.window is not None:
        data['timely'] = valid and ready < sample.window
        data['returned'] = valid and wall < sample.window
        if planner is not None:
            data['joint'] = bool(valid and data['tab'] and data['plan_ms']+ready < sample.window)
    return data


def summary(rows):
    def times(field):
        values = sorted(r[field] for r in rows if r.get(field) is not None)
        if values:
            return [round(median(values), 2), round(values[ceil(.95*len(values))-1], 2)]

    def counts(selected):
        return dict(n=len(selected), cases=sorted({r['key'] for r in selected}))

    result = dict(n=len(rows), cases=len({r['key'] for r in rows}), yes=sum(r['yes'] for r in rows),
                  invalid=sum(not r['valid'] for r in rows),
                  positive=sum(r['expected'] is True for r in rows),
                  negative=sum(r['expected'] is False for r in rows),
                  false_pass=counts([r for r in rows if r['expected'] is False and r['yes']]),
                  false_veto=counts([r for r in rows if r['expected'] is True and not r['yes']]))
    fields = ('ttft_ms', 'label_ms', 'wall_ms', 'window_ms', 'plan_ms')
    result['p50_p95'] = {field: pair for field in fields if (pair := times(field))}
    if 'timely' in rows[0]:
        result['label_in_window'] = sum(r['timely'] for r in rows)
    if 'tab' in rows[0]:
        result['tab_plan'] = sum(r['tab'] for r in rows)
        result['tab_and_yes'] = counts([r for r in rows if r['tab'] and r['yes']])
    for field in ('timely', 'returned', 'joint'):
        if field in rows[0]:
            result[field+'_yes'] = counts([r for r in rows if r[field] and r['yes']])
    return result


def pair_summary(groups):
    def correct(r):
        return r['valid'] and r['yes'] == r['expected']

    pairs = {}
    for (group, stage), starts in groups.items():
        if stage == 'prefix':
            ends = {r['key']: r for r in groups[group, 'extended']}
            pairs[group] = sum(correct(a) and correct(ends[a['key']]) for a in starts)
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=QUESTIONS, nargs='+', default=list(QUESTIONS))
    parser.add_argument('--source', choices=('all', 'fresh', 'journal'), default='all')
    parser.add_argument('--paired', action='store_true', help='also time a same-input browser plan')
    parser.add_argument('--details', action='store_true', help='emit one line per revision, without words')
    args = parser.parse_args()
    samples = []
    if args.source != 'journal':
        samples.extend(fresh())
    if args.source != 'fresh':
        samples.extend(journal())
    from desk_engine import Engine
    import desk_intent
    planner = desk_intent if args.paired else None
    with Engine('vulkan', 'e4') as engine:
        for mode in args.mode:
            question = QUESTIONS[mode]
            engine.prime(planner.PRIME if planner else question)
            if planner and not engine.prepare(question):
                raise RuntimeError('Could not warm veto slot')
            groups = {}
            for sample in samples:
                result = test(engine, question, sample, planner)
                groups.setdefault((sample.group, sample.stage), []).append(result)
                if args.details:
                    print(json.dumps(dict(mode=mode, **result)), flush=True)
            for (group, stage), rows in groups.items():
                print(json.dumps(dict(mode=mode, paired=args.paired, group=group, stage=stage,
                                      **summary(rows))), flush=True)
            if pairs := pair_summary(groups):
                print(json.dumps(dict(mode=mode, paired=args.paired, both_correct_out_of_four=pairs)), flush=True)


if __name__ == '__main__':
    main()
