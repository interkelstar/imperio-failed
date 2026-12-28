"""An invented circus school guide with numeric position and text visibility markers."""
from html import escape
from random import Random


FACTS = {
    'supplies': ('magic', 2, 'На первое занятие принесите два цветных платка.'),
    'age': ('tumbling', 3, 'Новичков в группу акробатики набирают с девяти лет.'),
    'floor': ('home', 1, 'Раздевалка находится на третьем этаже.'),
}

PAGES = {
    'home': ('Цирковая школа', (
        ('Приёмная', 'На первом этаже вам выдадут пропуск.'),
        ('Перед тренировкой', FACTS['floor'][2]),
        ('Отдых', 'Буфет работает на втором этаже.'),
        ('Каталог', 'Здесь собраны описания всех занятий школы.'),
        ('Наши выпускники', 'У входа в манеж висят афиши гастролей.'),
        ('Касса', 'Билеты на отчётный концерт появятся в мае.'))),
    'magic': ('Фокусы', (
        ('Встреча', 'Перед началом можно познакомиться с преподавателем.'),
        ('Место', 'Занятия проходят в малом зале.'),
        ('Подготовка', FACTS['supplies'][2]),
        ('Вторая встреча', 'К следующему уроку понадобится колода карт.'),
        ('Реквизит', 'Цилиндры и трости всем выдадут в студии.'))),
    'tumbling': ('Акробатика', (
        ('Начало', 'Первая тренировка начинается в десять утра.'),
        ('Праздники', 'Юные зрители до семи лет проходят бесплатно.'),
        ('Опытные ученики', 'В старшую группу переходят в пятнадцать лет.'),
        ('Условия приёма', FACTS['age'][2]),
        ('Знакомство', 'Родители могут поговорить с тренером в субботу.'))),
    'juggling': ('Жонглирование', (
        ('Предметы', 'Набор мячиков уже готов для каждого ученика.'),
        ('Музыка', 'В этом году номера идут под аккомпанемент скрипки.'),
        ('Репетиции', 'За день до концерта собираемся в полном составе.'),
        ('Работа в парах', 'На выступлении ребята покажут общий номер.'),
        ('Фотоальбом', 'Снимки прошлых выпусков лежат в зале.'))),
    'clowns': ('Школа клоунов', (
        ('Сцена', 'Выступления проходят в летнем театре.'),
        ('Костюмы', 'Для каждой роли подбирают особый наряд.'),
        ('Этюды', 'На встрече покажем несколько коротких сценок.'),
        ('Материал', 'Ученики сами придумывают истории.'),
        ('Обсуждение', 'После показа ждём ваших отзывов.'))),
    'aerial': ('Воздушная гимнастика', (
        ('Группа', 'Выступают старшие ученики.'),
        ('Манеж', 'Зрители сидят вокруг арены.'),
        ('Свет', 'В этом номере меняется цвет декораций.'),
        ('Дуэт', 'В финале две гимнастки исполняют танец.'),
        ('Запись', 'Видеозапись концерта доступна участникам.'))),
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
            if missing and key == 'magic' and i == FACTS['supplies'][1]:
                text = 'Первое занятие длится сорок минут.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#372742; margin:0; font:22px 'Segoe UI'; background:#f7f1ee}}
header,section {{box-sizing:border-box;min-height:{rng.randint(94,103)}vh;padding:11vh 13vw}}
header {{color:#fff3dd; background:#652a35}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#52265a}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#eee4f2}}
</style><body><header><small>СТУДИЯ НА ХОЛМЕ</small><h1>{escape(title)}</h1></header>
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
