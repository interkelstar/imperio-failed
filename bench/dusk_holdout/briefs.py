"""Fictional planetarium guide. Geometry and visibility receipts from Ring."""
from html import escape
from random import Random


FACTS = {
    'desk': ('lenses', 3, 'Линзы выдают у северной лестницы.'),
    'bags': ('home', 1, 'Рюкзаки оставляют в шкафчиках у гардероба.'),
    'broadcast': ('orbit', 2, 'Трансляция начинается в половине восьмого вечера.'),
}


PAGES = {
    'home': ('Городской планетарий', (
        ('Как добраться', 'От сквера к главному входу ведёт крытая дорожка.'),
        ('Перед посещением', FACTS['bags'][2]),
        ('Условия для групп', 'Руководитель получает билеты в дальней кассе.'),
        ('У входа', 'Зонты можно оставить в стойке рядом с охраной.'),
        ('Обед', 'Кафе открыто каждый день с полудня.'))),
    'lenses': ('Телескопы', (
        ('Обзор', 'Инструктор объяснит устройство трубы и искателя.'),
        ('Документы', 'Бланк выдадут в учебной аудитории.'),
        ('Настройка', 'Перед началом наблюдений проверьте крепление треноги.'),
        ('Комплект на вечер', FACTS['desk'][2]),
        ('После наблюдений', 'Чехлы и штативы сдайте помощнику в холле.'))),
    'orbit': ('Спутники', (
        ('Утренние встречи', 'Обзор новых запусков проходит в девять утра.'),
        ('Вечерняя программа', 'Запись на просмотр заканчивается в пять часов.'),
        ('Прямой эфир', FACTS['broadcast'][2]),
        ('Обсуждение', 'После трансляции зрители смогут задать вопросы инженеру.'),
        ('Архив', 'Слайды появляются через три дня после показа.'))),
    'club': ('Клуб астрономов', (
        ('Знакомство', 'На первом собрании выберем руководителей секций.'),
        ('Лекции', 'Доклад о кометах перенесли на четверг.'),
        ('Практика', 'Подготовьте карандаши для зарисовок лунных кратеров.'),
        ('Библиотека', 'Свежие номера журнала лежат в читальном зале.'),
        ('Следующая встреча', 'В июле собираемся на большой веранде обсерватории.'))),
    'hall': ('Звёздный зал', (
        ('Вход', 'Двери открываются за четверть часа до начала.'),
        ('Купол', 'Во время показа свет в зале постепенно гаснет.'),
        ('Программа', 'Вечер посвящён летним созвездиям.'),
        ('Удобства', 'Спинки кресел можно откинуть назад.'),
        ('Выход', 'Из зала можно пройти в галерею макетов.'))),
    'planets': ('Парад планет', (
        ('Календарь', 'Ближайшее сближение планет приходится на осень.'),
        ('Встреча на крыше', 'Гостей ждёт экскурсовод с красным фонарём.'),
        ('Время', 'Начало экскурсии зависит от прогноза облачности.'),
        ('Наблюдения', 'Лучший обзор открывается с западного балкона.'),
        ('На память', 'Карты неба можно получить у экскурсовода.'))),
}


def layout(seed):
    return ['home', *Random(seed).sample(list(PAGES)[1:], len(PAGES)-1)]


def pages(folder, seed, missing):
    if missing:
        raise ValueError('This series has no missing-paragraph variant')
    rng = Random(seed)
    order = layout(seed)
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for i, (heading, text) in enumerate(notes):
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#12312d; margin:0; font:22px 'Segoe UI'; background:#f1f8f6}}
header,section {{box-sizing:border-box;min-height:{rng.randint(98,107)}vh;padding:12vh 10vw}}
header {{color:#f8fcff; background:#122b56}}
h1 {{font:600 42px Segoe UI}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#194570}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e1eef6}}
</style><body><header><small>ПЛАНЕТАРИЙ НА ОСТРОВЕ</small><h1>{escape(title)}</h1></header>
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
