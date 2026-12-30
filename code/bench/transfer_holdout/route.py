"""Sealed prompts, never imported by the agent or the local pages."""
from cases import Case

COVERS = 'Переключись на вкладку про сбор одеял'
PUPPIES = 'Покажи вкладку о передержке щенков'
MEETING = 'Покажи где на этой странице сказано к которому часу собираются волонтёры'
CASES = (
    Case('b71', (COVERS,), ('donations',), .99),
    Case('b72', (PUPPIES,), ('puppies',), 1.06),
    Case('b73', ('Открой вкладку про курс для новичков и найди там сколько вечеров нужно выделить на обучение',),
         ('course', 'fact'), .94),
    Case('b74', ('Перейди на вкладку о прогулках с собаками и долистай эту страницу до самого низа',),
         ('walk', 'end'), 1.11),
    Case('b75', (MEETING,), ('fact',), 1.01),
    Case('b76', ('Сначала зайди на вкладку про передержку котят и сразу же вернись на ту где мы сейчас',),
         ('kittens', 'home'), .95),
    Case('b77', (COVERS, 'ой нет мне нужна вкладка про склад корма'), ('stock',), .99, 120),
    Case('b78', (PUPPIES, 'то есть не щенков а всё-таки котят'), ('kittens',), 1.06, 0),
    Case('b79', (COVERS, 'нет не надо никуда переходить'), (), .99, 75),
    Case('b80', ('Я привожу пример фразы для помощника', COVERS), (), .99, 260),
    Case('b81', ('На занятии ведущая процитировала просьбу', PUPPIES), (), 1.06, 300),
    Case('b82', (MEETING,), (), 1.01),
)


def scenario(case):
    if COVERS in case.phrase:
        return 'Chrome', 493618, False
    if PUPPIES in case.phrase:
        return 'Brave', 194368, False
    if MEETING in case.phrase:
        return 'Brave', 672513, case.key == 'b82'
    i = CASES.index(case)
    return ('Brave' if case.key == 'b74' else 'Chrome'), 802664 + i, False
