"""Invented geology collection. Only the active page reports rendered text evidence."""
from html import escape
from random import Random


FACTS = {
    'audio': ('home', 1, 'Наушники выдают у стойки напротив лифта.'),
    'length': ('quartz', 2, 'Длина кристалла составляет сорок два сантиметра.'),
    'origin': ('marble', 3, 'Мраморную статую привезли из Италии.'),
}

PAGES = {
    'home': ('Выставка камней', (
        ('На входе', 'У гардероба можно взять план залов.'),
        ('Звуковой путеводитель', FACTS['audio'][2]),
        ('Каталог', 'Книги с рисунками лежат у выхода.'),
        ('Гостиная', 'В зимнем саду есть места для отдыха.'),
        ('Коллекция', 'В центре выставки стоит большая витрина.'),
        ('Встречи', 'По средам к нам приходят геологи.'))),
    'amber': ('Янтарь', (
        ('Берег', 'После шторма на песке находят мелкие камешки.'),
        ('Образцы', 'На стенде есть кусочки с листьями.'),
        ('Мастерская', 'На занятиях рассматривают разные способы огранки.'),
        ('Оттенки', 'Витрина освещена белыми лампами.'),
        ('Украшения', 'В конце зала выставлены бусы.'))),
    'marble': ('Мрамор', (
        ('Породы', 'Зелёный образец доставили из Индии.'),
        ('Архитектура', 'За витриной установлена мраморная колонна.'),
        ('Орнаменты', 'Каменную мозаику прислали из Греции.'),
        ('Скульптура', FACTS['origin'][2]),
        ('Копии', 'Макет фонтана приехал из Франции.'))),
    'quartz': ('Горный хрусталь', (
        ('Коллекция', 'Здесь выставлены образцы прозрачного кварца.'),
        ('Витрина', 'Высота витрины составляет два метра.'),
        ('Экспонат', FACTS['length'][2]),
        ('Подставка', 'Основание имеет ширину тридцать сантиметров.'),
        ('Подсветка', 'Луч света проходит через грани камня.'))),
    'meteor': ('Метеориты', (
        ('Вступление', 'В зале играет запись звуков природы.'),
        ('Витрина', 'Каменный осколок лежит на бархате.'),
        ('Наблюдения', 'Рядом помещена фотография ночного неба.'),
        ('Экспедиция', 'За стеклом хранится дневник путешественника.'),
        ('Исследования', 'По выходным проходит встреча с учёными.'))),
    'granite': ('Гранит', (
        ('Горы', 'Стена украшена панорамой скал.'),
        ('Карта', 'На стенде показаны места добычи камня.'),
        ('Полировка', 'Поверхность отражает свет лампы.'),
        ('Строительство', 'Из тёмного камня делают ступени.'),
        ('Мастера', 'В витрине лежат инструменты каменотёса.'))),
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
            if missing and key == 'marble' and i == FACTS['origin'][1]:
                text = 'У статуи новое основание из камня.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#20273a; margin:0; font:22px 'Segoe UI'; background:#eef3f8}}
header,section {{box-sizing:border-box;min-height:{rng.randint(101,108)}vh;padding:14vh 12vw}}
header {{color:#fff3dd; background:#1c435f}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#173653}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#dfebed}}
</style><body><header><small>ГЕОЛОГИЧЕСКАЯ ВЫСТАВКА</small><h1>{escape(title)}</h1></header>
<main>{''.join(rows)}</main>
<script>
const label = document.title;
function position() {{
  const max = document.scrollingElement.scrollHeight - innerHeight;
  const mask = [...document.querySelectorAll('p')].reduce((mask, p, i) => {{
    const r = p.getBoundingClientRect();
    const seen = document.visibilityState==='visible' && r.height>0 && r.width>0 && r.top>=0 && r.bottom<=innerHeight &&
        r.left>=0 && r.right<=innerWidth &&
        document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2) === p;
    return mask + (seen ? (1 << i) : 0);
  }}, 0);
  document.title=label+' · '+Math.round(scrollY)+'/'+max+' · '+mask+' · '+innerHeight;
}}
addEventListener('scroll', position, {{passive:true}});
addEventListener('resize', position);
addEventListener('load', position);
document.addEventListener('visibilitychange', position);
position();
</script></body></html>"""
        target = folder / (str(rng.getrandbits(52)) + '.html')
        target.write_text(html, encoding='utf8')
        files.append(target)
    return order, files
