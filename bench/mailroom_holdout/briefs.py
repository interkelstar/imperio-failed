"""An invented communications museum with numeric document position markers."""
from html import escape
from random import Random


FACTS = {
    'pickup': ('boxes', 2, 'Письма из ящиков вынимают в четыре часа дня.'),
    'mass': ('phones', 1, 'Тяжелее всех настенный телефон с двумя звонками.'),
    'guide': ('radio', 3, 'Экскурсию по радиостудии ведёт диктор Ольга Лукина.'),
    'cases': ('home', 2, 'Чемодан можно оставить в камере хранения за гардеробом.'),
}

PAGES = {
    'home': ('Музей связи', (
        ('Вход', 'Центральная дверь открывается в десять утра.'),
        ('Личные вещи', 'Маленькие сумки разрешено брать в зал.'),
        ('Для путешественников', FACTS['cases'][2]),
        ('Музейная почта', 'Готовые открытки можно опустить в синий ящик.'),
        ('На память', 'Копии старых марок продают в лавке.'),
        ('Праздники', 'В зимние каникулы работает дополнительный вход.'))),
    'stamps': ('Почтовые марки', (
        ('Коллекция', 'Здесь собраны самые разные выпуски.'),
        ('Темы', 'На стенде справа расположены портреты учёных.'),
        ('Альбомы', 'Часть собрания хранится под стеклом.'),
        ('Цвет', 'Ранние оттиски сделаны одной краской.'),
        ('Поля', 'Внимание коллекционеров привлекают редкие ошибки печати.'))),
    'boxes': ('Почтовые ящики', (
        ('На улице', 'Первые образцы устанавливали у гостиниц.'),
        ('Для гостей', 'Бланки писем выдают с девяти утра.'),
        ('Выемка', FACTS['pickup'][2]),
        ('Сортировка', 'Разбор писем начинается в пять часов вечера.'),
        ('Снаружи', 'Городские ящики легко узнать по цвету.'))),
    'phones': ('Старинные телефоны', (
        ('Ручная станция', 'Связь устанавливала телефонистка.'),
        ('Вес', FACTS['mass'][2]),
        ('Новые модели', 'Самый лёгкий аппарат помещается в ладони.'),
        ('Набор номера', 'Старый диск вращается медленно.'),
        ('Справочники', 'К каждому столику прикреплена копия городской книги.'))),
    'wire': ('Телеграф', (
        ('Линия', 'Первая линия связала два соседних города.'),
        ('Скорость', 'Сравните время в пути телеграммы и письма.'),
        ('Приём', 'На бумажной ленте остались цветные следы.'),
        ('Профессия', 'Сотрудники станции носили тёмную форму.'),
        ('Архив', 'Старые бланки хранятся в плоском шкафу.'))),
    'radio': ('Радиостудия', (
        ('Новости', 'Дневные новости читает Иван Сергеев.'),
        ('За стеклом', 'В аппаратной работает звукоинженер.'),
        ('Репетиции', 'Для детей устроена учебная кабина.'),
        ('Для посетителей', FACTS['guide'][2]),
        ('Программа', 'В конце встречи звучит запись старой передачи.'))),
}


def layout(seed):
    return ['home', *Random(seed).sample(list(PAGES)[1:], len(PAGES)-1)]


def pages(folder, seed, missing):
    rng = Random(seed)
    order = layout(seed)
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for i, (heading, text) in enumerate(notes):
            if missing and key == 'boxes' and i == FACTS['pickup'][1]:
                text = 'При выемке сотрудник пользуется специальной сумкой.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#2b3846; margin:0; font:22px 'Segoe UI'; background:#fbf1e7}}
header,section {{box-sizing:border-box;min-height:{rng.randint(94,103)}vh;padding:12vh 9vw}}
header {{color:#fff3dd; background:#263953}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#813643}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e7edf4}}
</style><body><header><small>ЭКРАН НА УГЛУ</small><h1>{escape(title)}</h1></header>
<main>{''.join(rows)}</main>
<script>
const label = document.title;
function position() {{
  const max = document.scrollingElement.scrollHeight - innerHeight;
  const mask = [...document.querySelectorAll('p')].reduce((mask, p, i) => {{
    const r = p.getBoundingClientRect();
    const seen = r.height>0 && r.width>0 && r.top>=0 && r.bottom<=innerHeight &&
        r.left>=0 && r.right<=innerWidth &&
        document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2) === p;
    return mask + (seen ? (1 << i) : 0);
  }}, 0);
  document.title=label+' · '+Math.round(scrollY)+'/'+max+' · '+mask;
}}
addEventListener('scroll', position, {{passive:true}});
addEventListener('resize', position);
addEventListener('load', position);
position();
</script></body></html>"""
        target = folder / (str(rng.getrandbits(52)) + '.html')
        target.write_text(html, encoding='utf8')
        files.append(target)
    return order, files
