"""Fictional textile district. Count only complete paragraphs on the active page."""
from html import escape
from random import Random


FACTS = {
    'guide': ('home', 1, 'Экскурсовода зовут Ольга.'),
    'meeting': ('home', 3, 'Группы собираются у ворот старой фабрики.'),
    'district': ('flax', 2, 'Лён выращивают в долине реки Белой.'),
    'mass': ('silk', 2, 'Готовый шёлковый шарф весит сорок граммов.'),
}

PAGES = {
    'home': ('Ткацкая слобода', (
        ('Знакомство', 'Выставку подготовила художница Марина.'),
        ('Прогулка', FACTS['guide'][2]),
        ('Гостиная', 'Администратор Павел дежурит у стойки.'),
        ('Место встречи', FACTS['meeting'][2]),
        ('История', 'Во дворе сохранилась водонапорная башня.'),
        ('Мастерская', 'На втором этаже ткут половики.'))),
    'flax': ('Лён', (
        ('Пряжа', 'Пряжу привозят из соседней деревни.'),
        ('Вода', 'Для обработки стеблей используют воду из пруда.'),
        ('Поля', FACTS['district'][2]),
        ('Цех', 'В городе ткут полотно и шьют скатерти.'),
        ('Отделка', 'На край скатерти пришивают тесьму.'))),
    'silk': ('Шёлк', (
        ('Витрина', 'В коллекции около ста платков.'),
        ('Материал', 'Один моток ниток весит двадцать граммов.'),
        ('Шарф', FACTS['mass'][2]),
        ('Платок', 'Вес расписного платка составляет шестьдесят граммов.'),
        ('Упаковка', 'Футляр делают из бересты.'))),
    'wool': ('Шерсть', (
        ('Волокно', 'На выставке показаны образцы овечьей шерсти.'),
        ('Обработка', 'Шерсть расчёсывают на станке.'),
        ('Узор', 'Сочетание оттенков создаёт плавные переходы.'),
        ('Мастера', 'За стеклом можно увидеть работу пряхи.'),
        ('Зима', 'В холодное время года здесь вяжут варежки.'))),
    'cotton': ('Хлопок', (
        ('Поступление', 'Хлопок приходит на склад большими тюками.'),
        ('Нитки', 'В цехе из волокон прядут нити.'),
        ('Краски', 'Рисунок наносят деревянной печатью.'),
        ('Выставка', 'Вдоль стены развешены образцы ситца.'),
        ('Пошив', 'В мастерской шьют детские одеяла.'))),
    'lace': ('Кружево', (
        ('Школа', 'Ученики начинают с простых узоров.'),
        ('Подушка', 'Основу закрепляют на плотной ткани.'),
        ('Инструменты', 'Коклюшки вытачивают из берёзы.'),
        ('Традиция', 'У каждой семьи есть свой орнамент.'),
        ('Реставрация', 'На стенде находится восстановленный воротник.'))),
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
            if missing and key == 'silk' and i == FACTS['mass'][1]:
                text = 'Шёлковый шарф украшен бахромой.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#40273c; margin:0; font:22px 'Segoe UI'; background:#fff9ec}}
header,section {{box-sizing:border-box;min-height:{rng.randint(101,107)}vh;padding:13vh 15vw}}
header {{color:#fff3dd; background:#553956}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#77434a}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#f0f3e7}}
</style><body><header><small>ПУТЕВОДИТЕЛЬ ПО СЛОБОДЕ</small><h1>{escape(title)}</h1></header>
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
