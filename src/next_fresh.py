"""Five independent synthetic cases written after the e21ea0c runtime freeze."""
from next_scenes import Request, Scene


def suite():
    # Both versions identify the kiln. Only one gives the firing duration.
    titles = ('Школа ремёсел', 'Обжиг керамики', 'Роспись по стеклу')
    school = ('Мастерские находятся во дворе.', 'Фартуки выдают на входе.')
    glass = ('На занятиях используют витражные краски.', 'Кисти лежат у окна.')
    kiln = ('До загрузки изделия должны полностью высохнуть.',
            'Для каждой работы нужна отдельная подставка.')
    question = ('Сколько часов занимает обжиг керамики?',)
    answer = 'Обжиг керамики длится восемь часов.'
    yield Scene('kiln-duration', titles, (Request(question, (1,), 'passage', answer),),
                documents=(school, (*kiln, answer), glass))
    yield Scene('kiln-missing', titles, (Request(question, (1,), 'missing'),),
                documents=(school, (*kiln, 'Обжиг керамики проходит в электрической печи.'), glass))

    # The cause of the eruption is distinct from the composition of the rock.
    yield Scene('lava', ('Науки о Земле', 'Состав вулканических пород',
                         'Землетрясения', 'Причины извержений вулканов'),
                (Request(('Покажи вкладку про то, почему из горы вытекает раскалённая лава',),
                         (3,)),))

    yield Scene('textiles', ('Каталог тканей', 'Льняное полотно', 'Бархат'),
                (Request(('Переключись на вторую вкладку', 'и покажи конец страницы'),
                         (1,), 'chain', gap_ms=160, early=True, trim=True),))

    # There is no information about which craft the visitor wants to rent.
    yield Scene('boathouse', ('Лодочная станция', 'Условия аренды байдарки',
                              'Условия аренды катамарана'),
                (Request(('Покажи вкладку с условиями аренды',), goal='ask'),))
