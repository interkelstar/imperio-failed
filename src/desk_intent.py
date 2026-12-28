"""Streaming proposals. Speech defines permissions, separate observed data fills arguments."""
import json

from desk_actions import Order


PLAIN = ('wait', 'stop', 'new', 'next', 'previous', 'back', 'last', 'first', 'repeat',
         'down', 'up', 'pageup', 'pagedown', 'top', 'bottom', 'minimize', 'maximize', 'restore')
NAMED = ('tab', 'find', 'read', 'open', 'switch', 'select', 'press', 'settings')
SPEC = """Управление компьютером. Преобразуй русскую речь в минимальный JSON-массив строк.
Верни все явно запрошенные действия в порядке выполнения. Без добавлений. Учитывай самоисправления. Если человек передумал, оставь только новый вариант. Если просьба не закончена, верни только законченные действия. Слова распознаны на слух, возможны ошибки и обрывы.
wait — нет явной просьбы, отрицание, цитата, пример, гипотеза, опасная операция или не хватает данных.
stop — остановиться.
Вкладки браузера
new — создать вкладку
next — соседняя справа
previous — соседняя слева
back — вернуться туда, где были
first — первая
last — последняя
tab описание — выбрать вкладку по номеру или теме. Не придумывай номер.
Прокрутка
bottom — в самый конец страницы
top — в начало страницы
down — немного вниз
up — немного вверх
pagedown или pageup — на один экран
repeat — повторить действие
Окна
minimize — свернуть
maximize — развернуть
restore — восстановить размер
open название — запустить приложение
switch название — перейти в открытое окно
settings раздел — параметры Windows
Содержимое
find цель — найти элемент или текст
read вопрос — показать содержащий ответ фрагмент
select цель — выделить элемент списка
press цель — нажать кнопку или ссылку
После действия пиши конкретный аргумент из речи, только когда он нужен. Учитывай историю для ссылок, не повторяй её.
"""
def choices(strings):
    return ' | '.join(json.dumps(s, ensure_ascii=False) for s in strings)


PRIME = SPEC+'History: none\nSpeech: "'
GRAMMAR = r'''root ::= "[" step ("," " "? step){0,7} "]"
step ::= "\"" (plain | named " " [^"\\\n\r]{1,70}) "\""
plain ::= ''' + choices(PLAIN) + '\nnamed ::= ' + choices(NAMED)


def parse(text):
    parts = json.loads(text)
    if type(parts) is not list or not 1 <= len(parts) <= 8:
        raise ValueError
    plan = []
    for part in parts:
        op, _, arg = part.strip().partition(' ')
        if not (op in PLAIN and not arg or op in NAMED and 0 < len(arg.strip()) <= 70):
            raise ValueError
        plan.append(Order(op, arg.strip()))
    return tuple(plan)


def plan(engine, words, history=(), current=None, progress=None):
    data = json.dumps(words, ensure_ascii=False)
    prompt = SPEC + 'History: '+ (', '.join(map(str, history[-3:])) or 'none') + '\nSpeech: ' + data
    partial = ''
    def show(chunk):
        nonlocal partial
        partial += chunk
        if progress and ',' in chunk and partial.rsplit(',', 1)[0].endswith('"'):
            progress(parse(partial.rsplit(',', 1)[0]+']'))
    remainder = r'''root ::= (plain | named " " [^"\\\n\r]{1,70}) "\"" ("," " "? step){0,7} "]"'''
    grammar = remainder + '\n' + GRAMMAR.split('\n', 1)[1]
    text = engine.ask(prompt, 116, grammar=grammar, current=current, on_token=show, prefix='["')
    return parse(text)
