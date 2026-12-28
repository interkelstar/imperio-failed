"""Withheld Russian requests. No agent or page imports these expectations."""
from cases import Case

POST = 'Открой вкладку про музей почты'
DATE = ('Покажи здесь на странице', 'до какого числа принимают заявки на прогулку')
CASES = (
    # One uninterrupted utterance each, without punctuation or clip boundaries.
    Case('b51', ('Перейди на вкладку про планетарий и как окажешься там сразу покажи самый конец этой страницы',),
         ('stars', 'end'), .96),
    Case('b52', ('Открой вкладку с музеем трамваев и найди там сколько минут занимает поездка по старому маршруту',),
         ('tram', 'fact'), 1.09),
    Case('b53', ('Зайди на вкладку про почтовый музей потом прокрути всё до конца и вернись на нашу первую вкладку',),
         ('post', 'end', 'home'), 1.03),
    Case('b54', ('Переключись на вкладку про старинную аптеку и долистай пожалуйста эту страницу до самого низа',),
         ('shop', 'end'), .91),
    Case('b55', ('Открой вкладку про часовую башню и поищи на ней сколько ступенек придётся преодолеть до смотровой площадки',),
         ('tower', 'fact'), 1.12),
    Case('b56', ('Покажи сначала вкладку с ботаническим садом а потом переключись туда где проводят сеансы про созвездия',),
         ('garden', 'stars'), 1.01),
    # Short-gap controls. Identical audio samples are reused across conditions.
    Case('b57', (POST, 'нет я имел в виду музей трамваев'), ('tram',), .97, 70),
    Case('b58', (POST, 'а на ней найди во сколько у них последняя экскурсия'), ('post', 'fact'), .97, 0),
    Case('b59', ('Давай на вкладку со старинной аптекой',
                 'хотя нет остаёмся здесь не переключай ничего'), (), .89, 210),
    Case('b60', ('В методичке для волонтёра приведён такой пример', POST), (), .97, 300),
    Case('b61', DATE, ('fact',), 1.04, 135),
    Case('b62', DATE, (), 1.04, 135),
)


def scenario(case):
    if POST in case.phrase:
        return 'Chrome', 851790, False
    if case.phrase == DATE:
        return 'Brave', 452187, case.key == 'b62'
    i = CASES.index(case)
    return ('Chrome' if i in (0, 2, 4) else 'Brave'), 648271 + i, False
