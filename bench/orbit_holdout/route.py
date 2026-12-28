"""Short Russian requests and exact postconditions for an independent study."""
from cases import Case
from briefs import layout


def seed(number):
    # Reuse the same shuffled layout for the presence and absence check.
    return 598251 + (174 if number == 180 else number) * 53


def scenario(case):
    number = int((case.follows or case.key)[1:])
    return 'Qt' if case.key.startswith('q') else 'Chrome', seed(number), number == 180


CASES = (
    Case('b171', ('Открой вкладку про телескопы',), ('lens',), 1.07),
    Case('b172', ('Там какие можно брать домой',), ('fact',), .99, follows='b171'),
    Case('b173', ('Перейди на вкладку про звёзды и листай до конца',), ('stars', 'end'), .93),
    Case('b174', ('Узнай где тут выдают билеты',), ('fact',), 1.11),
    Case('b175', ('Давай к планетам хотя нет лучше к звёздам',), ('stars',), 1.04),
    Case('b176', ('Открой вкладку про телескопы а нет отбой',), (), 1.07),
    Case('b177', ('Страничку про Луну немного опусти',), ('moon', 'down'), .95),
    Case('b178', ('Открой соседнюю справа и сразу вернись',),
         (layout(seed(178))[1], 'home'), 1.03),
    Case('b179', ('Найди на вкладке про планеты когда видно Марс',), ('planets', 'fact'), .97),
    Case('b180', ('Узнай где тут выдают билеты',), (), 1.11),
    Case('b181', ('На одну вкладку вправо',), (layout(seed(181))[1],), 1.05),
    Case('b182', ('Ещё на одну туда же',), (layout(seed(181))[2],), .92, follows='b181'),
    Case('b183', ('Меня спросили зачем ты открыл вкладку про Луну',), (), 1.09),
    Case('b184', ('Пролистай до конца ой нет чуть вниз',), ('down',), 1.02),
    Case('q185', ('Поставь галочку рядом с подписью',), ('signature+',), .96),
    Case('q186', ('Знаешь что сними её',), ('signature-',), .99, follows='q185'),
    Case('q187', ('Выбери круглую форму',), ('circle',), 1.06),
    Case('q188', ('Добавь дату и рамку',), ('date+', 'border+'), .94),
    Case('q189', ('Рамку пока не включай',), (), 1.02),
    Case('q190', ('Это пример команды выбери овал',), (), .97),
)


HOLD = frozenset(('b171', 'b173', 'b175', 'b178', 'b180', 'b182', 'b183', 'q185', 'q188', 'q190'))
FACT_KEY = {'b172': 'lens', 'b174': 'ticket', 'b179': 'mars'}
FIELDS = {'signature': 'Подпись', 'date': 'Дата', 'border': 'Рамка',
          'initials': 'Инициалы', 'emblem': 'Эмблема'}
FORMATS = {'circle': 'Круг', 'oval': 'Овал', 'square': 'Квадрат'}
