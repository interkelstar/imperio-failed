"""Independent synthetic field cases written after the b3e034f runtime freeze."""
from next_scenes import Request, Scene


def suite():
    # Keep the source, question and surrounding paragraphs fixed. Only one
    # version of the print shop page specifies the minimum order quantity.
    offices = ('Деловой центр', 'Аренда переговорных', 'Типография')
    lobby = ('Стойка администратора находится у входа.', 'Во дворе работает кофейня.')
    rooms = ('В малом зале есть проектор.', 'Большой зал вмещает сорок человек.')
    printing = ('Визитки печатают на плотной бумаге.', 'Макеты принимают в электронном виде.')
    query = ('Сколько визиток минимум можно заказать в типографии?',)
    fact = 'Минимальный тираж визиток составляет сто штук.'
    yield Scene('print-run', offices, (Request(query, (2,), 'passage', fact),),
                documents=(lobby, rooms, (*printing, fact)))
    yield Scene('print-run-missing', offices, (Request(query, (2,), 'missing'),),
                documents=(lobby, rooms, (*printing, 'Для визиток можно выбрать цветной картон.')))

    # Neither destination label shares a word with the request. The second
    # layout adds a page about the same animal but a different property.
    question = ('Покажи вкладку про то, как гусеница становится бабочкой',)
    yield Scene('metamorphosis', ('Живая природа', 'Метаморфозы насекомых', 'Жизнь рыб'),
                (Request(question, (1,)),))
    yield Scene('life-cycle', ('Живая природа', 'Окраска бабочек', 'Жизнь рыб',
                               'Стадии развития насекомых'), (Request(question, (3,)),))

    yield Scene('chess', ('Шахматный клуб', 'Итоги весеннего турнира', 'Итоги осеннего турнира'),
                (Request(('Покажи вкладку с результатами турнира',), goal='ask'),))

    # Trim both synthesized parts before inserting the measured gap.
    yield Scene('quarry', ('Коллекция минералов', 'Горные породы', 'Каталог кристаллов'),
                (Request(('Перейди на третью вкладку', 'и пролистай её до самого конца'),
                         (2,), 'chain', gap_ms=0, early=True, trim=True),))
    yield Scene('philately', ('Клуб коллекционеров', 'Почтовые марки', 'Коллекционные конверты'),
                (Request(('Покажи вкладку с почтовыми марками',
                          'Нет, мне нужна вкладка с коллекционными конвертами'),
                         (2,), gap_ms=240, trim=True),))
