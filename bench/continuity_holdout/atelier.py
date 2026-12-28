"""A static arts programme composed of independent, instrumented documents."""
from html import escape
from random import Random

FACT = 'Первый обжиг в печи занимает восемь часов.'
PAGES = {
    'home': ('Двор ремёсел', (
        ('Залы', 'Главный вход находится у большого крыльца.'),
        ('Встречи', 'Гостей встречает дежурный преподаватель.'),
        ('Выставки', 'В галерее представлены работы выпускников.'),
        ('Библиотека', 'Читальный зал расположен в восточном крыле.'))),
    'glass': ('Витражи', (
        ('Замысел', 'Макет окна согласуют до начала занятий.'),
        ('Эскиз', 'Калька помогает перенести контуры.'),
        ('Стекло', 'В мастерской есть образцы разных оттенков.'),
        ('Монтаж', 'Готовую работу вставляют в раму.'))),
    'mosaic': ('Мозаика', (
        ('Палитра', 'Холодные цвета зрительно отдаляют предметы.'),
        ('Смальта', 'Фрагменты раскладывают по оттенкам.'),
        ('Композиция', 'Центр узора подчёркнут контрастным цветом.'),
        ('Основа', 'Панно закрепили на подложке из фанеры.'))),
    'wood': ('Роспись по дереву', (
        ('Узоры', 'Черновой рисунок выполняют на бумаге.'),
        ('Основа', 'Заготовки делают из липы.'),
        ('Грунт', 'Поверхность обрабатывают в два слоя.'),
        ('Кисти', 'Тонким ворсом удобно рисовать ветви.'))),
    'clay': ('Гончарная мастерская', (
        ('Подготовка', 'Вводное занятие длится сорок минут.'),
        ('Просушка', 'Сосуды оставляют на полке на трое суток.'),
        ('Печь', FACT),
        ('Роспись', 'Для глазури выделен отдельный стол.'))),
    'silk': ('Роспись по шёлку', (
        ('Материал', 'В комплект входит небольшой лоскут.'),
        ('Подрамник', 'Ткань натягивают равномерно.'),
        ('Контуры', 'Пробный рисунок помогает подобрать палитру.'),
        ('Уход', 'Готовую работу хранят вдали от солнца.'))),
}


def pages(folder, seed):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    paths = []
    for key in order:
        title, notes = PAGES[key]
        cards = ''.join(f'<section><small>Памятка {n}</small><h2>{escape(label)}</h2>'
                        f'<p>{escape(sentence)}</p></section>'
                        for n, (label, sentence) in enumerate(notes, 1))
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#26354f; margin:0; font:23px 'Segoe UI'; background:#e9f1fb}}
header,section {{box-sizing:border-box; min-height:{rng.randint(105,115)}vh; padding:10vh 9vw}}
header {{color:#fff3cb; background:#1b3c58}}
h1 {{font:600 52px Georgia}}
h2 {{font:400 36px Georgia}}
small {{letter-spacing:.1em; text-transform:uppercase}}
section:nth-child(even) {{background:#f8e9da}}
</style><body><header><small>Мастерские на площади</small><h1>{escape(title)}</h1></header>
<main>{cards}</main>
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
        paths.append(target)
    return order, paths
