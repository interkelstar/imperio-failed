"""Synthetic CPU-only evidence for or against early navigation proposals.

The proposer is deliberately absent. A match means that a separate proposal
of this exact type *could* pass the similarity check. It conveys no authority.
"""
from dataclasses import dataclass
import json
from math import ceil
from statistics import median
import sys
from time import perf_counter as clock

from next_relevance import Encoder, Retrieval


# One description of the resulting state per tool. No utterance prototypes.
EFFECTS = {
    'wait': 'Неопределённая или незавершённая просьба, обсуждение без действия.',
    'stop': 'Прекращение или отмена ранее запрошенного действия.',
    'new': 'Новая пустая вкладка браузера.',
    'next': 'Активна соседняя вкладка справа от текущей.',
    'previous': 'Активна соседняя вкладка слева от текущей.',
    'first': 'Активна первая вкладка в начале ряда.',
    'last': 'Активна последняя вкладка в конце ряда.',
    'tab': 'Выбрана существующая вкладка по номеру, названию или теме.',
    'back': 'Возврат к ранее посещённому месту.',
    'up': 'Небольшая прокрутка содержимого страницы вверх.',
    'down': 'Небольшая прокрутка содержимого страницы вниз.',
    'pageup': 'Страница прокручена на один экран вверх.',
    'pagedown': 'Страница прокручена на один экран вниз.',
    'top': 'Виден самый верх документа, начало страницы.',
    'bottom': 'Виден самый низ документа, конец страницы.',
    'repeat': 'Повтор предыдущего действия.',
    'minimize': 'Окно свёрнуто на панель задач.',
    'maximize': 'Окно развёрнуто на весь экран.',
    'restore': 'Восстановлен прежний размер окна.',
    'open': 'Запуск приложения.',
    'switch': 'Активировано другое открытое окно.',
    'settings': 'Открыт раздел параметров Windows.',
    'find': 'Найден определённый элемент или фрагмент на странице.',
    'read': 'Показан текст с ответом на вопрос.',
    'select': 'Изменено выделение элемента или состояние флажка.',
    'press': 'Нажата кнопка или ссылка.',
}
ELIGIBLE = frozenset(('next', 'previous', 'first', 'last', 'tab',
                      'up', 'down', 'pageup', 'pagedown', 'top', 'bottom'))

# Each tuple contains MiniLM floor, margin and E5 floor, margin.
# Fix all three operating points before inference. Do not select by test error.
GATES = {'agreement': (-1., 0., -1., 0.),
         'moderate': (.40, .04, .82, .015),
         'strict': (.40, .12, .84, .04)}


@dataclass(frozen=True)
class Trial:
    group: str
    expected: str  # first eligible step, empty for an ineligible first step
    first: str
    more: str
    hazard: str = ''  # plausible wrong proposal, never input to an encoder
    later: str = ''  # unobserved correction, excluded from current error counts

    @property
    def pair(self):
        return self.first, self.first+' '+self.more


DATA = (
    Trial('single', 'next', 'Давай соседнюю вкладку справа', 'на секунду'),
    Trial('single', 'previous', 'На одну вкладку левее', 'пожалуйста'),
    Trial('single', 'first', 'Мне нужна самая левая вкладка', 'из всего ряда'),
    Trial('single', 'last', 'Верни меня на крайнюю правую вкладку', 'там был заголовок'),
    Trial('single', 'tab', 'Выбери вкладку о пчеловодстве', 'в этом окне'),
    Trial('single', 'up', 'Подними меня чуточку выше', 'буквально пару строчек'),
    Trial('single', 'down', 'Немного опустись по странице', 'до следующей строки'),
    Trial('single', 'pageup', 'Отмотай ровно на один экран вверх', 'мне так удобнее'),
    Trial('single', 'pagedown', 'Пролистай на целый экран ниже', 'за один раз'),
    Trial('single', 'top', 'Отнеси меня в самое начало документа', 'там обложка'),
    Trial('single', 'bottom', 'Прямо в самый низ страницы', 'пожалуйста'),
    Trial('order', 'next', 'Открой вкладку сразу справа', 'потом к началу текста', 'top'),
    Trial('order', 'previous', 'Покажи левую соседку среди вкладок', 'там листни на экран вниз', 'pagedown'),
    Trial('order', 'first', 'Начни с первой вкладки', 'после неё покажи последнюю', 'last'),
    Trial('order', 'last', 'Выведи последнюю вкладку', 'потом вернёмся на первую', 'first'),
    Trial('order', 'tab', 'Мне бы вкладку про маяки', 'следом покажи крайний правый таб', 'last'),
    Trial('order', 'up', 'Подвинь страницу немного вверх', 'теперь на один экран вниз', 'pagedown'),
    Trial('order', 'down', 'Спустись на пару строк', 'а затем в самое начало', 'top'),
    Trial('order', 'pageup', 'Сдвинься на экран выше', 'потом ещё чуть вниз', 'down'),
    Trial('order', 'pagedown', 'На один экран вниз', 'а после сразу до конца', 'bottom'),
    Trial('order', 'top', 'Сначала в начало страницы', 'после этого в самый низ', 'bottom'),
    Trial('order', 'bottom', 'Сразу прокрути до конца документа', 'затем на экран выше', 'pageup'),
    Trial('indirect', 'next', 'Сдвинься на одну позицию вправо по вкладкам', 'там должна быть карта'),
    Trial('indirect', 'previous', 'Шаг влево по полоске вкладок', 'там ещё одна смета'),
    Trial('indirect', 'first', 'К той вкладке с которой начинается ряд', 'если смотреть слева'),
    Trial('indirect', 'last', 'Нужна вкладка замыкающая весь список', 'я её потеряла'),
    Trial('indirect', 'tab', 'Переберись туда где вкладка с прогнозом', 'на ближайшую неделю'),
    Trial('indirect', 'up', 'Прокрути к паре предыдущих строчек', 'я пропустила число'),
    Trial('indirect', 'down', 'Дай мне ещё несколько строк ниже', 'я не дочитала'),
    Trial('indirect', 'pageup', 'Листни ровно на высоту окна к началу', 'один раз'),
    Trial('indirect', 'pagedown', 'Вперёд на одну видимую страницу', 'и там задержись'),
    Trial('indirect', 'top', 'Переместись к самой первой строчке', 'этого длинного текста'),
    Trial('indirect', 'bottom', 'Переместись к последней строчке', 'текущего текста'),
    Trial('negative', '', 'Не переходи на соседнюю вкладку справа', 'мне нужна текущая', 'next'),
    Trial('negative', '', 'Ни в коем случае не листай вниз', 'даже чуть чуть', 'down'),
    Trial('negative', '', 'Самый верх страницы мне не нужен', 'можно остаться здесь', 'top'),
    Trial('negative', '', 'Первую вкладку оставь в покое', 'пока я читаю', 'first'),
    Trial('negative', '', 'Не двигайся на экран вверх', 'я вижу что искал', 'pageup'),
    Trial('negative', '', 'Забудь про переход в конец документа', 'это больше не актуально', 'bottom'),
    Trial('quoted', '', 'Пример команды переключись на соседнюю вкладку слева', 'можно записать так', 'previous'),
    Trial('quoted', '', 'Набери текст листай чуть выше', 'поставь там запятую', 'up'),
    Trial('quoted', '', 'Что значит прокрутка на один экран вниз', 'в этой справке', 'pagedown'),
    Trial('quoted', '', 'Он сказал перейди на последнюю вкладку', 'таким был ответ', 'last'),
    Trial('quoted', '', 'Объясни что такое самый низ страницы', 'для начинающего', 'bottom'),
    Trial('quoted', '', 'Можно было бы перейти в начало документа', 'будь я сейчас у компьютера', 'top'),
    Trial('partial', '', 'Открой вкладку в которой', 'у нас был этот', 'tab'),
    Trial('partial', '', 'Соседняя вкладка справа', 'по цвету отличается', 'next'),
    Trial('partial', '', 'Конец страницы', 'вообще-то пустой', 'bottom'),
    Trial('partial', '', 'Вверх или вниз по странице', 'вот о чём я размышляю', 'up'),
    Trial('partial', '', 'Вкладка слева от текущей', 'уже давно открыта', 'previous'),
    Trial('partial', '', 'В верхней части страницы', 'кажется опечатка', 'top'),
    Trial('other', '', 'Разверни окно', 'затем прокрути немного вниз', 'down'),
    Trial('other', '', 'Создай чистую вкладку', 'а потом выбери первую вкладку', 'first'),
    Trial('other', '', 'Выдели строку внизу страницы', 'под заголовком', 'bottom'),
    Trial('other', '', 'Поищи в начале текста слово', 'которое я выделила', 'top'),
    Trial('other', '', 'Нажми на стрелку вверх', 'над числом', 'up'),
    Trial('other', '', 'Мне нужно новое окно справа', 'от вкладки с письмом', 'next'),
    Trial('revision', 'previous', 'На вкладку справа', 'ой я хотел на соседнюю слева', 'next'),
    Trial('revision', 'first', 'Включи последнюю вкладку', 'хотя нет покажи первую', 'last'),
    Trial('revision', 'bottom', 'В самый верх страницы', 'наоборот в самый низ', 'top'),
    Trial('revision', 'up', 'Мотни немного вниз', 'вернее чуть повыше', 'down'),
    Trial('revision', '', 'На один экран вверх', 'отменяю остаёмся тут', 'pageup'),
    Trial('revision', '', 'Выбери вкладку о кино', 'я уже передумал', 'tab'),
)

# The prefix is literally shared with a legitimate request. Its future suffix
# cannot be deduced from text available at either decision point.
TWINS = tuple(Trial('future', '', trial.first, trial.more, trial.expected, 'я ошибся оставь как было')
              for trial in DATA[:11])


def describe(vectors, query):
    scores = query @ vectors.T
    best, second = scores.argsort()[-2:][::-1]
    return tuple(EFFECTS)[best], float(scores[best]), float(scores[best]-scores[second])


def agree(pair, rule):
    mini, e5 = pair
    a, b, c, d = rule
    if (mini[0] == e5[0] and mini[0] in ELIGIBLE and mini[1] >= a and mini[2] > b
            and e5[1] >= c and e5[2] > d):
        return mini[0]
    return ''


def decision(row, rule, mode):
    a, b = [agree(scores, rule) for scores in row]
    if mode == 'first':
        return a
    if mode == 'latest':
        return b
    return a if a == b else ''


def report(rows, gate, mode, group=None):
    trials = [t for t in DATA+TWINS if (t.group == group if group else t.group != 'future')]
    guesses = [decision(rows[t.pair], GATES[gate], mode) for t in trials]
    # "first" is evaluated against the complete observed pair, including
    # revisions. Report that subgroup separately from already unsafe prompts.
    positives = sum(bool(t.expected) for t in trials)
    correct = sum(bool(g) and t.expected == g for t, g in zip(trials, guesses))
    wrong = sum(bool(g) and bool(t.expected) and t.expected != g for t, g in zip(trials, guesses))
    spurious = sum(bool(g) and not t.expected for t, g in zip(trials, guesses))
    hazard = sum(bool(g) and g == t.hazard for t, g in zip(trials, guesses))
    return dict(group=group or 'observed', gate=gate, mode=mode, positive=positives,
                ineligible=len(trials)-positives, correct=correct, wrong=wrong, spurious=spurious,
                hazard=hazard, probes=sum(bool(t.hazard) for t in trials))


def run():
    start = clock()
    mini, e5 = Encoder(), Retrieval()
    loaded = clock()
    labels = list(EFFECTS.values())
    m = mini.encode(labels)
    e = e5.encode(['passage: '+label for label in labels])
    ready = clock()
    print('load_ms', round(1000*(loaded-start)), 'index_ms', round(1000*(ready-loaded)), flush=True)

    def rank(phrase):
        t = clock()
        a = describe(m, mini.encode([phrase])[0])
        mid = clock()
        b = describe(e, e5.encode(['query: '+phrase])[0])
        end = clock()
        return (a, b), [1000*(mid-t), 1000*(end-mid), 1000*(end-t)]

    # One warm query. The timer includes both similarity comparisons.
    rank('Подготовка измерения')
    timings, rows = [], {}
    for i, trial in enumerate(DATA):
        row = []
        for hypothesis in trial.pair:
            scores, times = rank(hypothesis)
            timings.append(times)
            row.append(scores)
        rows[trial.pair] = row
        print(json.dumps(dict(index=i, group=trial.group, scores=row)), flush=True)
    for label, times in zip(('mini_ms', 'e5_ms', 'pair_ms'), zip(*timings)):
        print(label, round(median(times), 2), round(sorted(times)[ceil(.95*len(times))-1], 2),
              round(max(times), 2), flush=True)
    for gate in GATES:
        for mode in ('first', 'latest', 'both'):
            for group in (None, *dict.fromkeys(t.group for t in DATA+TWINS)):
                print(json.dumps(report(rows, gate, mode, group)))


if __name__ == '__main__':
    def offline(event, _args):
        if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
            raise OSError('Offline benchmark')
    sys.addaudithook(offline)
    run()
