"""Fictional baking workshop. Count only complete paragraphs on the active page."""
from html import escape
from random import Random


FACTS = {
    'closed': ('home', 2, 'Выходной у пекарни по вторникам.'),
    'feeding': ('starter', 3, 'Закваску подкармливают каждые двенадцать часов.'),
    'count': ('cookies', 1, 'В коробке восемь штук миндального печенья.'),
}

PAGES = {
    'home': ('Пекарня на площади', (
        ('Витрина', 'В понедельник мы показываем новинки.'),
        ('Дворик', 'Розовые кусты цветут у входа до осени.'),
        ('Режим работы', FACTS['closed'][2]),
        ('Знакомство', 'По субботам здесь знакомят гостей с работой пекаря.'),
        ('Праздники', 'В конце месяца у нас день открытых дверей.'),
        ('История', 'Наша первая печь до сих пор стоит в цехе.'))),
    'rye': ('Ржаной хлеб', (
        ('Мука', 'Мука поступает с местной мельницы.'),
        ('Тесто', 'Тесто замешивают рано утром.'),
        ('Буханка', 'Раньше весь хлеб выпекали в круглых формах.'),
        ('Добавки', 'В новую буханку добавили семечки подсолнуха.'),
        ('Аромат', 'Запах тмина слышен на всей улице.'))),
    'cookies': ('Миндальное печенье', (
        ('Поднос', 'На дегустационном подносе лежат три печенья.'),
        ('Упаковка', FACTS['count'][2]),
        ('Форма', 'Печенье вырезают в форме полумесяца.'),
        ('Противень', 'За один раз выпекают двадцать штук.'),
        ('Традиция', 'Угощение подают к кофе с корицей.'))),
    'buns': ('Слоёные булочки', (
        ('Утро', 'Первый противень остужают у окна.'),
        ('Масло', 'В тесто закатывают тонкие пласты масла.'),
        ('Вкус', 'Сладкие булочки посыпают ванильным сахаром.'),
        ('Размер', 'Булочки для завтрака делают небольшими.'),
        ('Бумага', 'На каждом пакете есть рисунок печки.'))),
    'pie': ('Ягодный пирог', (
        ('Лето', 'В июле пекут пирог со смородиной.'),
        ('Осень', 'В сентябре в начинке появляется брусника.'),
        ('Раскатка', 'Для основы делают тонкий круг.'),
        ('Узор', 'Поверх ягод кладут решётку из теста.'),
        ('Подача', 'К каждому кусочку подают взбитые сливки.'))),
    'starter': ('Закваска', (
        ('Семья', 'Закваску для хлеба передают от мастера к ученику.'),
        ('Смесь', 'Здесь смешивают муку с водой.'),
        ('Первые пузырьки', 'В тёплой комнате пузырьки появляются через сутки.'),
        ('Уход', FACTS['feeding'][2]),
        ('Отдых', 'Часть смеси оставляют в прохладном месте.'))),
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
            if missing and key == 'cookies' and i == FACTS['count'][1]:
                text = 'Коробку с печеньем перевязывают лентой.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#2d2722; margin:0; font:22px 'Segoe UI'; background:#fff5d5}}
header,section {{box-sizing:border-box;min-height:{rng.randint(97,108)}vh;padding:12vh 11vw}}
header {{color:#fff3dd; background:#7a361d}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#522c19}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#f5e1ba}}
</style><body><header><small>ХЛЕБНАЯ МАСТЕРСКАЯ</small><h1>{escape(title)}</h1></header>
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
