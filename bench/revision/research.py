"""Speech-only interpretation of the scope of an information request."""
import json
from desk_engine import Engine

SCOPE = """A Russian user is speaking to a browser. What is the actual final goal?
SOURCE: explicitly identifies a source tab by subject AND asks for separate information or an item there.
HERE: asks for information, a passage or a UI item on the current screen.
MOVE: only asks to navigate or switch to a tab, including a tab described by its purpose.
NONE: example, quotation, discussion, uncertain, cancelled, hypothetical or no direct request.
Ignore rejected options. Labels of UI items may have speech recognition quotation marks.
User: """
RULE = 'root ::= "SOURCE" | "HERE" | "MOVE" | "NONE"'
TASKS = (
    ('SOURCE', 'На вкладке О прокате скрипок покажи, на сколько дней дают инструмент.'),
    ('SOURCE', 'На вкладке про оранжерею найди, какая там температура по ночам.'),
    ('SOURCE', 'Выясни на странице про скалолазание, допускают ли туда детей'),
    ('SOURCE', 'Сколько стоит билет, посмотри на вкладке музея'),
    ('SOURCE', 'В материале про маяк найди время работы'),
    ('SOURCE', 'Загляни на вкладку с курсами и проверь когда начало'),
    ('HERE', 'Посмотри здесь сколько стоит участие'),
    ('HERE', 'Какой там был минимальный рост?'),
    ('HERE', 'Найди слово пароходы на этой странице'),
    ('HERE', 'На экране найди раздел про покупку билетов'),
    ('HERE', 'Поищи тут сроки посадки кедра'),
    ('HERE', 'Что тут написано про корм для слонов?'),
    ('MOVE', 'Покажи мне вкладку про буксиры'),
    ('MOVE', 'Впереди, пожалуйста, туда, где чинят рояли.'),
    ('MOVE', 'Видна там страничка с ценами на билеты? Перейди туда'),
    ('MOVE', 'Хочу перейти на страничку про вулканы'),
    ('MOVE', 'Мне нужна вкладка с информацией про рейсы'),
    ('NONE', 'Просто переведи предложение: найди длительность поездки'),
    ('NONE', 'В инструкции написано: на вкладке поддержки найди телефон'),
    ('NONE', 'Как ты понимаешь команду перейди на вторую вкладку?'),
    ('NONE', 'На странице о рыбе не ищи стоимость форели'),
    ('NONE', 'Покажи мне статью про цены. Стой, передумал'),
    ('NONE', 'Процитируй слова перейди на вкладку с расписанием и покажи номер рейса'),
    ('NONE', 'Что будет, если перейти на вкладку с документами?'),
)


def run():
    with Engine() as engine:
        engine.prime(SCOPE)
        total = 0
        for n,(expected, words) in enumerate(TASKS):
            seen = engine.ask(SCOPE+json.dumps(words,ensure_ascii=False), 5, grammar=RULE)
            total += seen == expected
            print(n,expected,seen,engine.ms,flush=True)
        print(total,'of',len(TASKS))


if __name__ == '__main__':
    run()
