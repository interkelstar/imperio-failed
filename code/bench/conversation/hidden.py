"""Unseen synthetic requests. Never imported by the application or its fixture."""
from cases import Case

BACK = ('Слушай, убери только ту галочку, которую ты сейчас поставил',)
CASES = (
    Case('q21', ('Отметь для меня сеансы с субтитрами',), ('subs+',), .86),
    Case('q22', BACK, ('subs-',), 1.12, follows='q21'),
    Case('q23', ('Поставь галочку рядом с семейными сеансами',), ('family+',), 1.14),
    Case('q24', BACK, ('family-',), 1.12, follows='q23'),
    Case('q25', BACK, (), 1.12),
    Case('q26', ('Отметь кино под открытым небом', 'ой, нет, мне нужен зал с мягкими креслами'),
         ('seats+',), .92, 80),
    Case('q27', ('Выбери фильм Озеро в тумане', 'нет, всё-таки выбери Остров маяков'),
         ('island',), 1.08, 280),
    Case('q28', ('Фраза из учебника звучит так', 'отметь вечерние показы'), (), 1.13, 0),
    Case('q29', ('Только не ставь галочку напротив семейных сеансов',), (), .87),
    Case('q30', ('Включи вечерние показы', 'и ещё отметь фильмы на языке оригинала'),
         ('evening+', 'original+'), 1.11, 0),
    Case('q31', ('Включи фильтр, чтобы остались только чёрно-белые фильмы',), (), .89),
    Case('q32', ('Выбери из списка самый короткий фильм по продолжительности',), ('river',), .91),
)

# The first two pairs converge on the same initial conditions for the follow-up.
# The third version receives the same waveform with no conversational history.
LAYOUTS = {
    'q21': (846123, ('local', 'family')),
    'q23': (846123, ('local', 'subs')),
    'q25': (846123, ('local', 'family', 'subs')),
}


def layout(case):
    return LAYOUTS.get(case.key, (942179 + CASES.index(case), ('local',)))
