"""Separate relative position, undoing a choice and resolving spoken corrections."""
from desk_engine import Engine
from desk_intent import choices
import json

TAB = [
    ('Мне надо на самую правую вкладку и оттуда назад', 'end'),
    ('Открой крайнюю справа и пролистай к началу', 'end'),
    ('На одну правее и немного прокрути', 'adjacent'),
    ('Я хотел сказать влево, нет, имел в виду правую соседнюю вкладку', 'adjacent'),
    ('Выбери предпоследнюю вкладку', 'other'),
    ('Перелистни на соседнюю справа', 'adjacent'),
    ('Верни меня туда откуда начинали', 'history'),
    ('Отсюда на следующую вкладку, опустись пониже и вернись сюда', 'adjacent'),
    ('Покажи ту, про которую я сказал', 'other'),
    ('Переключись направо на одну вкладку и промотай её до самого низа', 'adjacent'),
    ('Пролистай до конца на следующей вкладке', 'adjacent'),
    ('Покажи последнюю страницу списка вкладок', 'end'),
]
REPAIR = [
    ('Сначала туда где дневник, затем на соседнюю', 'sequence'),
    ('Вторую вкладку, ой лучше шестую', 'correction'),
    ('Дай мне правую, нет не так мне бы левую', 'correction'),
    ('Сходи сначала на новую страницу и обратно', 'sequence'),
    ('Покажи третью вкладку. Ой, я про вторую.', 'correction'),
    ('Выдели место для купания. Нет, лучше от медзоны для пикника.', 'correction'),
    ('Спрячь сетку, выдели объект', 'sequence'),
    ('Включи поиск и галочку рядом', 'sequence'),
    ('Пройди вправо, затем влево', 'sequence'),
    ('Мне нужен заголовок. Хотя лучше проверь длину статьи', 'correction'),
    ('Открой видимость парковок и остановок', 'sequence'),
]
RETURN = [
    ('Покажи последнюю вкладку, а теперь обратно', 'return'),
    ('Из первой сразу на крайнюю справа, а потом на одну левее', 'adjacent'),
    ('На вкладку про автомобили и затем к той, с которой начал', 'return'),
    ('Открой третью, потом на одну влево', 'adjacent'),
    ('Соседнюю справа, полистай и вернись', 'return'),
    ('Покажи изначальную вкладку', 'return'),
]

QUESTIONS = [
    ('How does the user specify the FIRST intended tab destination after corrections? '
     'adjacent = next to the current tab. end = extreme edge, first or last. '
     'history = go back. other = by subject or number, or unclear.', TAB),
    ('Do these words ask for multiple actions (sequence) or does the user revise '
     'a previous choice to a different one (correction)?',REPAIR),
    ('Is the FINAL tab movement a return to a previous location by history (return) '
     'or explicitly moving to an adjacent tab (adjacent)?',RETURN),
]


def study(e):
    for k,(prompt,group) in enumerate(QUESTIONS):
        success = 0
        for n,(q, truth) in enumerate(group):
            answer = e.ask(prompt+'\nRussian speech: '+json.dumps(q,ensure_ascii=False), 8,
                           grammar='root ::= '+choices(sorted(set(v for _,v in group))), slot=1)
            if answer != truth:
                print(k,n,truth,answer,q,flush=True)
            success += answer==truth
        print(k,success,len(group),flush=True)


if __name__ == '__main__':
    with Engine() as e:
        study(e)
