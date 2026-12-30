"""Separate relative locations and topic references from corrected absolute positions."""
from desk_engine import Engine
from desk_intent import choices
from statistics import median
import json

WORDS = (
    ('Покажи пятую вкладку.', '5'),
    ('Хочу на предпоследнюю вкладку', '4'),
    ('На третью с конца, пожалуйста', '3'),
    ('Мне нужна вторая вкладка слева', '2'),
    ('Вкладка номер четыре', '4'),
    ('Выбери третью по счёту', '3'),
    ('Не вторую. Я имел в виду самую первую', '1'),
    ('Пятую вкладку. Оговорился, всё-таки четвёртую.', '4'),
    ('Открой первую, ой, да нет, третью.', '3'),
    ('Перебрось меня на номер два. Вернее на один.', '1'),
    ('Покажи вторую с правого края, а не с левого', '4'),
    ('Третью. Нет, вторую вкладку. Точно.', '2'),
    ('Мне нужна вкладка про Первый канал', 'name'),
    ('Поищи вкладку с выступлением второй группы', 'name'),
    ('На вкладку со статистикой за третий квартал', 'name'),
    ('Покажи документ, где сорок пять указано в заголовке', 'name'),
    ('Снова вкладку с полярными медведями', 'name'),
    ('Не ферму, а где про скрипку.', 'name'),
    ('Открой вкладку номер девять', 'none'),
    ('Первую или вторую? Я пока выбираю.', 'none'),
    ('Что значит перейти на вкладку номер четыре?', 'none'),
    ('Не показывай мне вторую вкладку', 'none'),
    ('Слушай, вкладку с номером... вообще ничего пока', 'none'),
    ('Выбери пятую. Нет, я не уверен.', 'none'),
)

PROMPTS = (
    'A browser has {n} tabs in left-to-right order. Does the user explicitly request one by '
    'position? Return its FINAL position counted from the LEFT starting at 1. Handle speech '
    'repairs first. Return name if selected by topic, title or history. Use none for '
    'an invalid position, quotation, withdrawn request or uncertainty.',
    'В браузере {n} вкладок. Если человек явно просит перейти на конкретную вкладку по номеру, '
    'выбери её окончательный номер по порядку слева направо, от единицы. Важна последняя '
    'поправка. name — вкладка задана названием или темой. none — за пределами списка, '
    'неясно, передумал, просто обсуждение или просьбы нет.',
)


def predict(engine, template, words, n=5):
    prompt = template.format(n=n)+'\nUser: '+json.dumps(words,ensure_ascii=False)+'\nAnswer:'
    rule = 'root ::= '+choices(['name','none',*(str(i+1) for i in range(n))])
    return engine.ask(prompt, 5, grammar=rule, slot=1)


if __name__ == '__main__':
    with Engine() as engine:
        for i, template in enumerate(PROMPTS):
            rows = []
            for n,(words, expected) in enumerate(WORDS):
                observed = predict(engine, template, words)
                rows.append(engine.ms)
                if observed != expected:
                    print(i,n,expected,'saw',observed,flush=True)
            print('mode',i,'median ms',median(rows),flush=True)
