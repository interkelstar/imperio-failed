"""An invented astronomy club on local pages with independent visibility markers."""
from html import escape
from random import Random


FACTS = {
    'ticket': ('home', 3, 'Билеты выдают в киоске рядом с фонтаном.'),
    'lens': ('lens', 2, 'Домой можно брать только настольные телескопы.'),
    'mars': ('planets', 1, 'Марс виден в этом месяце перед рассветом.'),
}

PAGES = {
    'home': ('Вечер в обсерватории', (
        ('Как прийти', 'От остановки нужно пройти через сад.'),
        ('Афиша', 'С программой вечера можно ознакомиться у входа.'),
        ('Для групп', 'Именные значки выдают в вестибюле.'),
        ('Перед посещением', FACTS['ticket'][2]),
        ('Условия обмена', 'Билеты на другую дату обменивают через администратора.'),
        ('После лекции', 'Автобус к вокзалу отправляется в полночь.'))),
    'lens': ('Телескопы клуба', (
        ('На площадке', 'Большие телескопы неподвижно закреплены на крыше.'),
        ('Для практики', 'В зале ребята учатся наводить трубу на цель.'),
        ('Выдача оборудования', FACTS['lens'][2]),
        ('В поездку', 'В полевой лагерь берут походные телескопы.'),
        ('На месяц', 'На это время бинокли брать домой нельзя.'))),
    'stars': ('Звёзды и созвездия', (
        ('Близнецы', 'Посмотрите на яркую пару небесных соседей.'),
        ('Север', 'На экскурсии мы ищем Полярную звезду.'),
        ('Юг', 'Созвездие Южного Креста легко узнать на снимках.'),
        ('Характеристики', 'Горячие звёзды кажутся голубыми.'),
        ('Атлас', 'Схемы летнего неба есть на последнем развороте.'))),
    'moon': ('Луна в объективе', (
        ('Перед съёмкой', 'Нужен устойчивый штатив.'),
        ('Начало', 'Сперва сфотографируем тонкий серп.'),
        ('Детали', 'Затем рассмотрим кратеры вдоль границы тени.'),
        ('Сравнение', 'Подберите несколько кадров одной местности.'),
        ('Обсуждение', 'Результаты посмотрим на следующей встрече.'))),
    'planets': ('Планеты на нашем небе', (
        ('Утренние наблюдения', 'Венера видна сразу после восхода.'),
        ('Красная планета', FACTS['mars'][2]),
        ('Вечерние наблюдения', 'Сатурн можно увидеть после заката.'),
        ('Редкие события', 'Соединение с Юпитером ожидается весной.'),
        ('Выставка', 'Снимки поверхности Марса покажут в пятницу.'))),
    'rock': ('Камни из космоса', (
        ('Экспозиция', 'В коллекции есть маленькие осколки.'),
        ('Соседи', 'Рядом лежат образцы земных пород.'),
        ('Весы', 'На занятии сравним массу камней.'),
        ('Музей', 'К каждому образцу приложена карточка.'),
        ('Следы', 'На макете показаны следы падения.'))),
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
            if missing and key == 'home' and i == FACTS['ticket'][1]:
                text = 'На билете указаны ряд и место в зале.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#202342; margin:0; font:22px 'Segoe UI'; background:#eee8db}}
header,section {{box-sizing:border-box;min-height:{rng.randint(94,103)}vh;padding:12vh 14vw}}
header {{color:#fff3dd; background:#25244f}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#753858}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#dfe3ef}}
</style><body><header><small>КЛУБ НА ХОЛМЕ</small><h1>{escape(title)}</h1></header>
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
