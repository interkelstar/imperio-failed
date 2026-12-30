"""Blind, synthetic requests. Only the trial controller may import this module."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    key: str
    phrase: tuple[str, ...]
    transitions: tuple[str, ...]
    speed: float = 1.0  # Piper duration scale
    gap: int = 0        # ms inserted after trimming both clips
    follows: str = ''


# The target application reads neither the speech nor this expected route.
CASES = (
    Case('q01', ('Поставь галочку, чтобы было видно, где пополнить фляжку',), ('water+',)),
    Case('q02', ('Я передумал, сними эту же галочку',), ('water-',), .89, follows='q01'),
    Case('q03', ('Выдели места для купания', 'нет, лучше отметь зоны для пикника'),
         ('lunch+',), 1.07, 200),
    Case('q04', ('Причалы на карте пока не отмечай',), (), .94),
    Case('q05', ('Выбери самый короткий маршрут по расстоянию',), ('short',), .89),
    Case('q06', ('Покажи парковку на карте',), (), 1.09),
    Case('q07', ('Где посмотреть, какой силы ветер будет завтра?',), ()),
    Case('q08', ('Включи укрытия от дождя', 'а ещё отметь причалы'),
         ('cover+', 'boats+'), 1.05, 0),
    Case('q09', ('Нажми кнопку «Показать условные знаки»',), ('legend+',), .95),
    Case('q10', ('Поставь галочку там, где есть вай-фай',), ('wifi+',), 1.1),
    Case('b01', ('Покажи вкладку о том, как глубоко ныряют кашалоты',), ('whale',), .95),
    Case('b02', ('А теперь в самый конец этой страницы',), ('end',), 1.1, follows='b01'),
    Case('b03', ('Чуточку повыше',), ('up',), .9, follows='b02'),
    Case('b04', ('Вернись на вкладку, с которой мы начали',), ('home',), 1.04, follows='b03'),
    Case('b05', ('Мне нужна вкладка про корабль', 'нет, открой ту, что про тюленей'),
         ('seal',), 1., 100),
    Case('b06', ('Вкладку с китами не открывай',), (), 1.1),
    Case('b07', ('Перейди на вкладку с описанием судна', 'затем покажи низ страницы'),
         ('ship', 'end'), .93, 0),
    Case('b08', ('На странице про тюленей найди,', 'сколько рыбы им нужно в день'),
         ('seal', 'fact'), 1.03, 300),
    Case('b09', ('Открой вкладку про судно', 'загляни вниз до самого конца и вернись сюда'),
         ('ship', 'end', 'home'), 1.09, 240),
    Case('b10', ('Переключись на вкладку с картами Оупен стрит мэп',), ('maps',), .92),
)

# Scoring: each activation must visit exactly the expected sequence of
# selections/checks. Additional effects and faults disqualify the attempt.
# No-effect cases require nonempty speech and a clean, deliberate no-op.
# Up requires actual movement to a position strictly between start and top.
# End requires both independent position counter and UIA percent if available.
# Fact requires the literal sentence visible through UIA. Visiting the page
# alone cannot succeed. Report blocked dependencies separately. For compound
# requests measure whether independent first change precedes end of speech.
