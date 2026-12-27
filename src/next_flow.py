"""Paced continuous speech and literal evidence below unrelated headings."""
from next_scenes import Request, Scene


def suite():
    titles = ('Навигатор по городу', 'Полезные сведения')
    first = 'Переключись на другую вкладку'
    second = 'и прокрути страницу в самый низ'
    for gap in (0, 100, 200, 300):
        yield Scene('gap'+str(gap), titles, (
            Request((first, second), (1,), 'chain', gap_ms=gap, early=True, trim=True),
        ))
    yield Scene('single', titles, (Request((first+' '+second,), (1,), 'chain', early=True),))
    yield Scene('veto', titles, (Request((first, 'и не прокручивай страницу'), goal='blocked',
                                         gap_ms=0, trim=True),))
    yield Scene('replace', ('События города', 'Тарифы на общественный транспорт', 'Бюро находок'), (
        Request(('Сколько стоит поездка на автобусе?', 'Нет, мне надо найти забытый в автобусе рюкзак'),
                (2,), gap_ms=0, trim=True),
    ))
    question = 'Сколько дней библиотека разрешает держать у себя взятые книги?'
    answer = 'Издания выдают читателям на тридцать дней.'
    pages = ('Объявления', 'Городская библиотека', 'Спортивный комплекс')
    for missing in (False, True):
        articles = (
            ('Сегодня состоится встреча.', 'Начало в полдень.', 'Зал открыт.'),
            ('Запись на первом этаже.', 'Вход со двора.',
             'С собой нужен паспорт.' if missing else answer, 'На месте есть принтер.'),
            ('Занятия проходят на стадионе.', 'Вход бесплатный.'),
        )
        request = Request((question,), (1,), 'missing' if missing else 'passage',
                          '' if missing else answer)
        yield Scene('missing' if missing else 'prose', pages, (request,), documents=articles)
