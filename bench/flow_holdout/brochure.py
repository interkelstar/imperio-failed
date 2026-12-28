"""Local short guides to places in a fictional town, independent of requests."""
from html import escape
from random import Random

FACTS = {
    'home': (2, 'Записаться на прогулку можно до двадцать пятого сентября.'),
    'tram': (1, 'Поездка по историческому кольцу длится сорок пять минут.'),
    'post': (3, 'Последнюю группу экскурсовод встречает в семнадцать часов.'),
    'tower': (2, 'К обзорной площадке ведут двести тринадцать ступеней.'),
}

PAGES = {
    'home': ('Городские прогулки', (
        ('Карта', 'У пешеходных переходов установлены указатели.'),
        ('Старт', 'Собираемся во дворе у памятника художнику.'),
        ('Участие', FACTS['home'][1]),
        ('С собой', 'Возьмите удобную обувь и лёгкую куртку.'),
        ('Дети', 'Рядом с остановкой есть игровая площадка.'))),
    'stars': ('Планетарий', (
        ('Купол', 'Главный зал вмещает две сотни человек.'),
        ('Сетка', 'Меридианы выделены синим цветом.'),
        ('Сезоны', 'В зимней программе рассказывают о созвездиях.'),
        ('Фойе', 'В фойе работает выставка телескопов.'),
        ('Наблюдения', 'Площадка открыта только в ясную погоду.'))),
    'tram': ('Музей трамваев', (
        ('Сбор', 'Приходите за десять минут до посадки.'),
        ('Ретро', FACTS['tram'][1]),
        ('Депо', 'На осмотр вагонов отведено полчаса.'),
        ('Кольцо', 'Старинный вагон проходит вдоль набережной.'),
        ('Выход', 'Пассажиры выходят со стороны сквера.'))),
    'post': ('Музей почты', (
        ('Коллекция', 'У витрин дежурит специалист по маркам.'),
        ('Утро', 'Первый обход начинается в десять часов.'),
        ('Письма', 'В архиве можно рассмотреть старинные конверты.'),
        ('Вечер', FACTS['post'][1]),
        ('Двор', 'На улице сохранилась каретная конюшня.'))),
    'shop': ('Старинная аптека', (
        ('Вывеска', 'Резной герб восстановили по старой фотографии.'),
        ('Витрина', 'На полках выставлены сосуды из цветного стекла.'),
        ('Весы', 'На столе стоит набор латунных гирек.'),
        ('Часы', 'У двери стоят напольные часы старого образца.'),
        ('Вход', 'В здание можно попасть через арку.'))),
    'tower': ('Часовая башня', (
        ('Циферблат', 'Цифры вырезаны из листовой меди.'),
        ('Ярусы', 'Сохранились три старых колокола.'),
        ('Подъём', FACTS['tower'][1]),
        ('Перерыв', 'На каждом пролёте есть скамейка.'),
        ('Вид', 'В хорошую погоду различим соседний посёлок.'))),
    'garden': ('Ботанический сад', (
        ('У ворот', 'Первая аллея ведёт к бассейну с кувшинками.'),
        ('Цветы', 'Сады зацветают в начале лета.'),
        ('Галерея', 'Образцы растений подписаны на латыни.'),
        ('Тропики', 'В оранжерее растут бананы и пальмы.'),
        ('Скамейки', 'Отдохнуть можно на открытой террасе.'))),
}


def pages(folder, seed, missing):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    paths = []
    for key in order:
        title, notes = PAGES[key]
        cards = []
        for i, (heading, line) in enumerate(notes):
            if missing and key == 'home' and i == FACTS['home'][0]:
                line = 'Для записи на прогулку укажите своё имя.'
            tag = rng.choice(('article', 'section'))
            cards.append(f'<{tag}><span>0{i+1}</span><div><h2>{escape(heading)}</h2>'
                         f'<p>{escape(line)}</p></div></{tag}>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#26372e; margin:0; font:21px 'Segoe UI'; background:#e2eee8}}
header,section,article {{box-sizing:border-box; min-height:{rng.randint(101,114)}vh; padding:12vh 9vw}}
header {{color:#f4efe2; background:#224135}}
h1 {{font:600 52px Georgia}}
h2 {{font:400 36px Georgia; margin:0}}
section,article {{display:grid; grid-template-columns:90px auto; border-top:2px solid #c1cbbf}}
span {{color:#8f511a; font:36px Georgia}}
article {{background:#fffaf0}}
</style><body><header><small>ПУТЕВОДИТЕЛЬ ПО ЗАРЕЧЬЮ</small><h1>{escape(title)}</h1></header>
<main>{''.join(cards)}</main>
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
