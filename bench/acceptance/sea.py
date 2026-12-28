"""Read-only local browser documents. No agents, account data, forms or network."""
from html import escape
from pathlib import Path
from random import Random


FACT = 'За сутки взрослому тюленю требуется около пяти килограммов рыбы.'
PAGES = {
    'home': ('Океанографическая станция', ('Морская экспедиция', 'Дневник наблюдателей',
                                          'Бортовые камеры', 'Наши партнёры')),
    'whale': ('Погружения зубатых китов', ('Среда обитания', 'Продолжительность погружения',
                                          'Глубже километра', 'Звуковая связь')),
    'seal': ('Рацион тюленей', ('Жизнь на берегу', 'Охота в холодной воде',
                               'Меню на сутки', 'Перемещения по сезону')),
    'ship': ('Исследовательское судно', ('Внешний вид', 'Капитанский мостик',
                                        'Команда корабля', 'Научные приборы')),
    'maps': ('Карты OpenStreetMap', ('Район станции', 'Побережье', 'Проливы', 'Острова'))
}


def pages(folder, seed):
    rng = Random(seed)
    ordered = ['home', *rng.sample(['whale','seal','ship','maps'], 4)]
    paths = []
    for key in ordered:
        title, sections = PAGES[key]
        content = [f'<header><h1>{escape(title)}</h1></header>']
        for i, section in enumerate(sections):
            body = FACT if key == 'seal' and i == 2 else 'Полевые материалы экспедиции.'
            tag = rng.choice(['article', 'section'])
            content.append(f'<{tag}><h2>{escape(section)}</h2><p>{escape(body)}</p></{tag}>')
        page = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#152f47; margin:0; font:22px "Segoe UI",sans-serif}}
header,section,article {{min-height:{rng.randint(101,121)}vh; padding:44px 8%; box-sizing:border-box}}
h1,h2 {{font-size:38px; margin:0}}
header {{background:#d7e8f0}}
section {{background:#f4efe4}}
article {{background:#e2eeeb}}
</style><body>{''.join(content)}
<script>
const label=document.title;
function position() {{
const max = document.scrollingElement.scrollHeight - innerHeight;
document.title=label+' · '+Math.round(scrollY)+'/'+max;
}}
addEventListener('scroll', position, {{passive:true}});
addEventListener('resize', position);
addEventListener('load', position);
position();
</script></body></html>"""
        target = Path(folder) / (str(rng.getrandbits(52)) + '.html')
        target.write_text(page, encoding='utf8')
        paths.append(target)
    return ordered, paths
