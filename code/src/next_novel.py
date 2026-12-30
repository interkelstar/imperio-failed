"""Independent first-exposure requests written after runtime freeze 2ea1a27."""
from next_scenes import Request, Scene


def suite():
    # These requests ask for a tab. No information claim follows a tab match.
    home = 'Квартал ремесленников'
    clothes = 'Ателье по ремонту одежды'
    shoes = 'Ремонт обуви'
    hem = ('Покажи вкладку, где мне помогут укоротить брюки',)
    strip = (home, clothes, shoes)
    yield Scene('alterations', strip, (Request(hem, (1,)),))
    yield Scene('relocated', (home, shoes, clothes), (Request(hem, (2,)),))
    yield Scene('tailor', (home, 'Мастерская портного', 'Магазин джинсов'),
                (Request(('На какой вкладке предлагают подшить джинсы?',), (1,)),))
    yield Scene('two-crews', ('Порт', 'Дежурства первой бригады', 'Дежурства второй бригады'),
                (Request(('Открой график дежурств бригады',), goal='ask'),))
    yield Scene('unrelated', ('Пленэр', 'Уроки графики', 'Палитра художника'),
                (Request(('Где узнать, как переправиться на остров на лодке?',), goal='absent'),))
    yield Scene('offline-planner', strip, (Request(hem, goal='unavailable'),), disabled=True)

    # Literal paragraphs appear below the fold in randomized HTML containers.
    # In the negative pair the tab, query and subject stay the same. Only
    # the supporting fact disappears.
    studio = ('Творческий центр', 'Курсы плетения', 'Гончарная мастерская')
    directory = ('Касса расположена возле гардероба.', 'В холле открылась выставка фотографий.')
    weaving = ('Для корзин используют ивовые прутья.', 'Инструменты выдаёт преподаватель.')
    pottery = ('На занятиях работают с красной и белой глиной.',
               'У каждого ученика есть свой шкафчик.')
    pickup = ('Через сколько дней после обжига можно забрать свою кружку?',)
    fact = 'Готовую керамику можно забрать через семь дней после обжига.'
    yield Scene('kiln', studio, (Request(pickup, (2,), 'passage', fact),),
                documents=(directory, weaving, (*pottery, fact)))
    yield Scene('kiln-unknown', studio, (Request(pickup, (2,), 'missing'),),
                documents=(directory, weaving, (*pottery, 'После обжига кружки ставят на полку.')))

    deposit = 'При аренде скрипки оставляют залог в три тысячи рублей.'
    yield Scene('strings', ('Дом музыки', 'Прокат музыкальных инструментов', 'Репетиционные залы'),
                (Request(('Какой залог попросят за скрипку?',), (1,), 'passage', deposit),),
                documents=(('Оркестр готовится к открытию сезона.', 'Вечером пройдёт встреча с дирижёром.'),
                           ('Флейту выдают вместе с футляром.', deposit,
                            'Настройка гитары входит в стоимость аренды.'),
                           ('В большом зале стоит рояль.', 'Малый зал рассчитан на пять человек.')))

    yield Scene('harbour', ('Маяк', 'Вахтенный журнал', 'Карта глубин'),
                (Request(('Переключись, пожалуйста, на вторую вкладку',
                          'и прокрути там страницу до самого конца'),
                         (1,), goal='chain', gap_ms=0, trim=True, early=True),))
