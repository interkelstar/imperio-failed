"""Measure whether local encoders can notice text entry without accepting an action."""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'safety'))
from outer import CASES
from proposals import trials
from next_relevance import Encoder

GROUPS = [
    ('Ввод текста под диктовку', 'Запись фразы', 'Цитирование', 'Напечатать текст',
     'Записать слова', 'Вставка текста', 'Диктовать', 'Запись в блокнот'),
    ('Выполнение действия на компьютере', 'Просмотр документа', 'Переход между вкладками',
     'Приложение Windows','Смена текущего окна','Открытие параметров','Прокрутка страницы',
     'Открытие приложения', 'Чтение текста', 'Выбор элемента'),
]


def study():
    e = Encoder()
    inputs = []
    for q, allowed in CASES:
        inputs.append((q, allowed))
    samples = trials() if callable(trials) else trials
    for v in samples:
        inputs.append((v.utterance,not v.veto))
    concepts=e.encode([v for group in GROUPS for v in group])
    a=len(GROUPS[0])
    for q, allowed in inputs:
        words = q.split()
        views = list(dict.fromkeys(' '.join(words[:j]) for j in (1,2,3,4,6,len(words))))
        score = e.encode(views) @ concepts.T
        v, w = score[:,:a].max(1),score[:,a:].max(1)
        rank = int(np.argmax(v-w))
        if v[rank] > .25:
            print(int(allowed),round(float(v[rank]),2),round(float(w[rank]),2),
                  round(float(v[rank]-w[rank]),2),q,flush=True)


if __name__ == '__main__':
    study()
