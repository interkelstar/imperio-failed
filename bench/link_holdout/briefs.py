"""Fictional crafts fair guide with independent visible document markers."""
from html import escape
from random import Random


FACTS = {
    'bike': ('home', 2, 'Стойка для велосипедов находится у западной калитки.'),
    'bowl': ('clay', 3, 'Готовую посуду отдают автору через неделю после занятия.'),
    'children': ('glass', 1, 'На занятие по выдуванию стекла принимают с четырнадцати лет.'),
}

PAGES = {
    'home': ('Ярмарка ремёсел', (
        ('Как добраться', 'От остановки трамвая идите по бульвару.'),
        ('Парковка для машин', 'Автомобили можно оставить на площади перед почтой.'),
        ('На двух колёсах', FACTS['bike'][2]),
        ('Гардероб', 'Пальто и сумки можно оставить у входа в павильон.'),
        ('Встречи', 'Группа для прогулки по городу собирается возле фонтана.'),
        ('Расписание', 'Прилавки открыты с десяти утра до семи вечера.'))),
    'glass': ('Стеклодувная мастерская', (
        ('Для зрителей', 'На демонстрацию можно прийти всей семьёй с детьми от пяти лет.'),
        ('Для участников', FACTS['children'][2]),
        ('Изделия', 'Каждый создаст небольшую стеклянную фигурку.'),
        ('Готовые работы', 'Выставка работ проходит в павильоне у реки.'),
        ('Выставочный зал', 'Детям младше семи лет вход на выставку свободный.'))),
    'clay': ('Лепка из глины', (
        ('Материалы', 'На столе лежат кусочки красной и белой глины.'),
        ('Узоры', 'Орнамент наносят деревянными штампами.'),
        ('Открытая печь', 'За обжигом можно понаблюдать на следующий день.'),
        ('Выдача изделий', FACTS['bowl'][2]),
        ('На память', 'Фотографии при желании распечатают сразу.'))),
    'loom': ('Ткачество на станке', (
        ('Место', 'Ручные станки стоят под большим навесом.'),
        ('Первый узор', 'На занятии покажут простое переплетение нитей.'),
        ('Цвет', 'Рядом со станками стоят корзины с цветной шерстью.'),
        ('Сувениры', 'Участники сплетут пояса и небольшие коврики.'),
        ('Расписание', 'Последнее занятие начинается в пять.'))),
    'oven': ('Выпечка хлеба', (
        ('Знакомство', 'У пекарни встречает помощник мастера.'),
        ('Утро', 'Утром пекари работают с ржаным тестом.'),
        ('Праздничные караваи', 'Караваи украсим колосьями из теста.'),
        ('Программа', 'За чаем расскажут о работе сельской пекарни.'),
        ('Вечер', 'Тёплый хлеб можно попробовать в шесть вечера.'))),
    'paper': ('Роспись открыток', (
        ('Для начинающих', 'Заготовки можно выбрать в самодельном альбоме.'),
        ('Графика', 'Первые наброски делаем карандашом.'),
        ('Надписи', 'За образцами букв обращайтесь к мастеру.'),
        ('Сушка', 'Рисунки оставьте на подоконнике.'),
        ('Выставка', 'В конце дня устроим показ у сцены.'))),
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
            if missing and key == 'home' and i == FACTS['bike'][1]:
                text = 'Гостям на велосипедах выдают бесплатную схему дорожек.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#17462b; margin:0; font:22px 'Segoe UI'; background:#ecedf4}}
header,section {{box-sizing:border-box;min-height:{rng.randint(92,105)}vh;padding:10vh 12vw}}
header {{color:#fff3dd; background:#154f4e}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#734832}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#deede7}}
</style><body><header><small>КАМЕННАЯ НАБЕРЕЖНАЯ</small><h1>{escape(title)}</h1></header>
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
