"""Control reference, corrections and embedded intent, with no possible dispatch."""
from desk_engine import Engine
import json
from desk_actions import Order
from desk_intent import plan, corroborate
from desk_session import freeze, embedded_text
from statistics import median

def sequence(engine, words, commands, current):
    """Distinguish a replacement from additional operations in the same scope."""
    nav = {'tab', 'first', 'last', 'next', 'previous', 'back'}
    if len(commands) < 2:
        return commands

    def ask(prompt, left, right):
        question = (prompt+'\nA. '+left+'\nB. '+right+'\nРечь: '+
                    json.dumps(words, ensure_ascii=False)+'\nОтвет:')
        return engine.ask(question,4,grammar='root ::= "A" | "B"',current=current,slot=1)

    # With a prior selection, spatial and historical destinations may
    # differ. Neither an unobserved window nor a new operation is a choice.
    if (commands[-1].op == 'previous' and any(o.op in nav for o in commands[:-1])
            and ask('Какая вкладка нужна в итоге?', 'соседняя слева или справа по порядку',
                    'вернуться туда где были раньше') == 'B'):
        return (*commands[:-1], Order('back'))
    controls = {'check', 'uncheck', 'press', 'select', 'find'}
    if ((commands[0].op == commands[1].op == 'tab'
         or all(c.op in controls for c in commands[:2]))
            and ask('Что пользователь имеет в виду? Различай самоисправление и последовательные шаги.',
                    'нужно выполнить оба действия', 'передумал, нужна только последняя цель') == 'B'):
        return commands[1:]
    return commands


def target_reference(engine, words, current):
    """Resolve a backward reference using speech alone, without screen text."""
    prompt = ('How does the speaker identify the target of this computer operation? '
              'SAME only for an explicit reference to the single object we last acted on. '
              'NEW if a name, description, relative position or another target is given. '
              'UNKNOWN if neither is clear.\nUser: '+json.dumps(words, ensure_ascii=False))
    return engine.ask(prompt, 5, grammar='root ::= "SAME" | "NEW" | "UNKNOWN"',
                      current=current, slot=1)


REFERENCE = (
    ('Слушай, убери только ту галочку, которую ты сейчас поставил.', 'SAME'),
    ('А теперь отключи её.', 'SAME'),
    ('С этой же опцией поступи наоборот', 'SAME'),
    ('А выбранную тобой строку подсвети ещё раз', 'SAME'),
    ('Верни этот флажок в прежнее положение', 'SAME'),
    ('А вторую справа тоже включи', 'NEW'),
    ('А сейчас давай вон ту, над ней.', 'NEW'),
    ('Отключи круглосуточное освещение', 'NEW'),
    ('Сними отметку в верхней строке', 'NEW'),
    ('Спрячь именно подписи на карте', 'NEW'),
    ('Как там с этим?', 'UNKNOWN'),
    ('Я же говорил.', 'UNKNOWN')
)
TASKS = (
    ('Фраза из учебника звучит так: отметь вечерне показы.', ''),
    ('На табличке сказано: выбери страну проживания.', ''),
    ('Поправь предложение: установи флажок слева', ''),
    ('На собеседовании я услышал: нажми на первую кнопку.', ''),
    ('Чтобы сохранить нужно нажать эту кнопку?', ''),
    ('Так он и сказал, добавь отметку напротив тенниса.', ''),
    ('Цитата из аннотации: выбери второй пункт', ''),
    ('Мне нужен подробный режим. Нет, лучше компактный.', 'check'),
    ('Подключи фоновую подсветку, впрочем, я имел в виду боковую.', 'check'),
    ('Отметь кино под открытым небом. Ой, нет, мне нужен зал с мягкими креслами.', 'check'),
    ('Выбери фильм Озеро в тумане. Нет. Всё-таки выбери остров Макуув.', 'select'),
    ('Выдели программу недели, нет, программу на сегодня.', 'select'),
    ('Покажи опцию сохранения, я просто хочу знать где она.', 'find'),
    ('Выбери вложение под именем План.', 'select'),
    ('Включи вечерние показы и ещё отметь фильмы на языке оригинала', 'check check'),
    ('Поставь отметку про язык и сними выбор доставки', 'check uncheck'),
    ('Включи эти два фильтра: студенческие скидки и билеты в партер', 'check check'),
    ('Подсвети вон тот пункт с просмотром цен', 'select'),
    ('Нажми кнопку в правом верхнем углу', 'press'),
)


def run():
    with Engine() as engine:
        times = []
        correct = 0
        for index, (speech, expected) in enumerate(REFERENCE):
            result = target_reference(engine, speech, lambda: True)
            correct += result == expected
            times.append(engine.ms)
            print('reference',index,expected,result,flush=True)
        print('reference score', correct, len(REFERENCE), median(times), flush=True)
        correct = wrong = 0
        for index, (speech, expected) in enumerate(TASKS):
            valid = lambda: True
            raw = plan(engine, speech, context='controls', current=valid)
            pending = sequence(engine, speech, raw, valid)
            allowed = (all(c.op not in ('wait','stop') for c in pending) and not embedded_text(speech)
                       and (not (freeze(speech) or ': ' in speech)
                            or corroborate(engine, speech, pending, valid)))
            result = ' '.join(map(str,pending)) if allowed else ''
            correct += result == expected
            wrong += bool(result and not expected)
            print('control',index,'raw',*raw,'after',repr(result),'expected',repr(expected),flush=True)
        print('control score', correct,len(TASKS),'false proposals',wrong,flush=True)


if __name__ == '__main__':
    run()
