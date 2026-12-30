"""Independent synthetic transfer cases for the runtime frozen at 194bc77."""
import random

from next_scenes import Request, Scene


def holdout():
    rng = random.Random(42)

    def tabs(start, *choices):
        labels = list(choices)
        rng.shuffle(labels)
        return (start, *labels)

    def positive(name, words, titles, target, heading=''):
        goal = 'section' if heading else 'tab'
        request = Request((words,), (titles.index(target),), goal, heading)
        return Scene(name, titles, (request,))

    baggage = 'Нормы провоза багажа'
    airline = ('Авиакомпания', baggage, 'Выбор кресла', 'Питание на борту')
    yield positive('t1', 'Какой вес чемодана допустим?', tabs(*airline), baggage)
    yield positive('t2', 'Сколько килограммов можно взять в самолёт?', tabs(*airline), baggage)

    sports = tabs('Спортивный комплекс', 'Школа плавания', 'Ледовая арена', 'Тренажёрный зал')
    yield positive('t3', 'Со скольких лет детей берут в бассейн?', sports,
                   'Школа плавания', 'Минимальный возраст')

    garden = tabs('Огород', 'Удобрения для томатов', 'Обрезка кустарников', 'Полив грядок')
    feeding = 'Чем подкормить помидоры?'
    yield positive('t4', feeding, garden, 'Удобрения для томатов')

    football = tabs('Футбольная лига', 'Лучшие бомбардиры', 'Составы команд', 'Судьи')
    yield positive('t5', 'Кто забил больше всех голов?', football, 'Лучшие бомбардиры')

    music = tabs('Музыкальная школа', 'Программа концерта', 'Биографии композиторов', 'Хор')
    yield Scene('t6', music, (Request(('Как настроить гитару?',), goal='absent'),))

    classes = tabs('Спортивная школа', 'Расписание младшей группы',
                   'Расписание старшей группы', 'Тренеры')
    yield Scene('t7', classes, (Request(('Во сколько начинается тренировка?',), goal='ask'),))

    yield Scene('t8', garden, (Request((feeding,), goal='unavailable'),), disabled=True)
