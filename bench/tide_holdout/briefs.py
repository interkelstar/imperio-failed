"""A fictional harbour guide with independently marked rendered text and viewport."""
from html import escape
from random import Random


FACTS = {
    'steps': ('beacon', 2, 'Внутри башни маяка восемьдесят шесть ступенек.'),
    'close': ('market', 3, 'Рыбные прилавки закрываются в четыре часа дня.'),
    'lockers': ('home', 1, 'Камера хранения находится под лестницей у касс.'),
}

PAGES = {
    'home': ('Гости бухты', (
        ('Как добраться', 'От остановки до причала ведёт дорожка вдоль берега.'),
        ('Багаж', FACTS['lockers'][2]),
        ('Стойка информации', 'В зале ожидания вам дадут схему пляжей.'),
        ('Прогулки', 'В саду у старой гостиницы установили скамейки.'),
        ('На набережной', 'В сувенирной лавке есть местные открытки.'),
        ('Вечер', 'Солнце садится за каменную гряду.'))),
    'beacon': ('Маяк', (
        ('Утёс', 'От моря до основания башни тридцать метров.'),
        ('История', 'Строительство маяка заняло три года.'),
        ('Подъём', FACTS['steps'][2]),
        ('Свет', 'Лампа даёт две вспышки в минуту.'),
        ('Смотровая площадка', 'Наверху видно пять островов.'))),
    'market': ('Рыбный рынок', (
        ('Доставка', 'Рыбаки возвращаются с уловом в пять утра.'),
        ('Покупателям', 'Рынок открывается в восемь утра.'),
        ('Перерыв', 'В киоске с газетами обед в полдень.'),
        ('Часы торговли', FACTS['close'][2]),
        ('Кафе у ворот', 'Кухня заканчивает работу в десять вечера.'))),
    'ferry': ('Паромная переправа', (
        ('Билеты', 'Касса стоит перед въездом на пирс.'),
        ('Маршрут', 'По пути на материк паром огибает мыс.'),
        ('На борту', 'Пассажиры размещаются на нижней палубе.'),
        ('Время', 'Переход занимает двадцать минут.'),
        ('Встреча', 'От конечной пристани ходит автобус.'))),
    'isle': ('Птичий остров', (
        ('Дорога', 'К острову ведёт деревянный мост.'),
        ('Тропинка', 'Маршрут проходит вдоль сосновой рощи.'),
        ('Залив', 'Под обрывом гнездятся чайки.'),
        ('Наблюдения', 'Из беседки хорошо виден берег.'),
        ('Отлёт', 'Осенью птицы собираются в стаи.'))),
    'rental': ('Прокат лодок', (
        ('Павильон', 'За белой аркой стоит домик с синей крышей.'),
        ('Выбор', 'В прокате есть лодки с вёслами и катамараны.'),
        ('Инструктор', 'У пирса дежурит команда инструкторов.'),
        ('Акватория', 'Границы зоны отмечены жёлтыми шарами.'),
        ('Возвращение', 'У дальнего настила предусмотрено место для швартовки.'))),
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
            if missing and key == 'beacon' and i == FACTS['steps'][1]:
                text = 'В башню ведёт дверь с кованой ручкой.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#113147; margin:0; font:22px 'Segoe UI'; background:#f5f8ee}}
header,section {{box-sizing:border-box;min-height:{rng.randint(96,107)}vh;padding:15vh 16vw}}
header {{color:#fff3dd; background:#11535b}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#1b5878}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e4f1f1}}
</style><body><header><small>ПУТЕВОДИТЕЛЬ ПО ПОБЕРЕЖЬЮ</small><h1>{escape(title)}</h1></header>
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
  document.title=label+' · '+Math.round(scrollY)+'/'+max+' · '+mask+' · '+innerHeight;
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
