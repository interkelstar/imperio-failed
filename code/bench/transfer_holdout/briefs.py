"""Fictional volunteer bulletin board with local documents and no network."""
from html import escape
from random import Random

FACTS = {
    'home': (2, 'Общий сбор добровольцев назначен на половину десятого утра.'),
    'course': (1, 'Занятия для новых участников занимают четыре вечера.'),
}
PAGES = {
    'home': ('Доска объявлений', (
        ('Точка встречи', 'Сотрудник встречает гостей у калитки с жёлтой крышей.'),
        ('Вывеска', 'Вдоль забора тянется новая деревянная дорожка.'),
        ('К началу смены', FACTS['home'][1]),
        ('Перерыв', 'В кухне есть чайник и набор кружек.'),
        ('На выходе', 'Верните свой гостевой значок дежурному.'))),
    'course': ('Курс для новичков', (
        ('Группа', 'В одной группе занимается шесть человек.'),
        ('Расписание', FACTS['course'][1]),
        ('Помещение', 'Учебный класс находится на втором этаже.'),
        ('Блокнот', 'Печатные материалы будут ждать на столах.'),
        ('Беседа', 'После курса наставник ответит на вопросы.'))),
    'walk': ('Прогулки с собаками', (
        ('Сборы', 'На стенде у двери указаны имена подопечных.'),
        ('Маршрут', 'Тропа проходит вдоль берёзовой рощи.'),
        ('Пары', 'Состав пар определяет координатор.'),
        ('Вода', 'У скамейки установлены поилки.'),
        ('Итоги', 'После возвращения вожатые собираются во дворе.'))),
    'donations': ('Сбор одеял', (
        ('Сезон', 'Больше всего вещей поступает в октябре.'),
        ('Сортировка', 'Чистые одеяла складывают по размеру.'),
        ('Упаковка', 'На полке есть мешки для текстиля.'),
        ('Хранение', 'Свёртки переносят в сухое помещение.'),
        ('Выдача', 'Партии отправляются в разные корпуса.'))),
    'puppies': ('Передержка щенков', (
        ('Знакомство', 'Первую встречу проводит сотрудник питомника.'),
        ('Куратор', 'За каждой семьёй закреплён свой помощник.'),
        ('Лежанка', 'Место для отдыха готовят заранее.'),
        ('Привычки', 'Каждому щенку составляют небольшую анкету.'),
        ('Связь', 'Вопросы можно обсудить на общей встрече.'))),
    'kittens': ('Передержка котят', (
        ('Комната', 'Малышей знакомят с новым домом постепенно.'),
        ('Игра', 'Волонтёры подготовили набор мягких игрушек.'),
        ('Имена', 'На карточках записаны клички котят.'),
        ('Переноска', 'Каждая семья получает переноску.'),
        ('Знакомство', 'Для будущих хозяев назначают отдельную встречу.'))),
    'stock': ('Склад корма', (
        ('Секция', 'Помещение разделено на два больших отсека.'),
        ('Окно', 'Приём поставок проходит через задний вход.'),
        ('Полки', 'Для небольших пачек выделена отдельная стойка.'),
        ('Журнал', 'Дежурный сверяет остатки с ведомостью.'),
        ('Закрытие', 'В конце смены склад проверяет заведующий.'))),
}


def pages(folder, seed, missing):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for i, (heading, text) in enumerate(notes):
            if missing and key == 'home' and i == FACTS['home'][0]:
                text = 'Добровольцев просят принести сменную обувь.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#293044; margin:0; font:22px 'Segoe UI'; background:#ecedf4}}
header,section {{box-sizing:border-box;min-height:{rng.randint(104,113)}vh;padding:9vh 11vw}}
header {{color:#fff3dd; background:#583143}}
h1 {{font:600 52px Georgia}}
h2 {{font:400 34px Georgia; margin:12px 0}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#753552;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#fffaf0}}
</style><body><header><small>ПРИЮТ «ИСКРА»</small><h1>{escape(title)}</h1></header>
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
