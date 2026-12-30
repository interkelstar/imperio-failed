"""An invented garden guide. The local document reports only numeric visibility."""
from html import escape
from random import Random


FACTS = {
    'umbrella': ('home', 2, 'Зонты напрокат выдают в домике у каменного моста.'),
    'parrot': ('birds', 3, 'Попугаев кормят в одиннадцать часов утра.'),
    'limit': ('evening', 1, 'На вечернюю прогулку в группу берут не больше восьми человек.'),
}

PAGES = {
    'home': ('Ботанический сад', (
        ('Как добраться', 'В сад ведёт дорожка от площади музыкантов.'),
        ('Детский прокат', 'Самокаты для детей выдают в кассе у ворот.'),
        ('Если пойдёт дождь', FACTS['umbrella'][2]),
        ('Возврат вещей', 'Вернуть зонтик можно на выходе у смотрителя.'),
        ('Экскурсии для школ', 'В школьной группе может быть до двадцати человек.'),
        ('Сувениры', 'В магазине продаются значки с птицами и бабочками.'))),
    'morning': ('Утренние прогулки', (
        ('Место встречи', 'С утра гид ждёт гостей у чайного домика.'),
        ('Участники', 'В утреннюю группу берут до пятнадцати человек.'),
        ('На воде', 'В пруду у дорожки растут кувшинки.'),
        ('Горка', 'Здесь собраны самые маленькие растения сада.'),
        ('После прогулки', 'В кафе подают завтрак до полудня.'))),
    'evening': ('Вечерние прогулки', (
        ('Место встречи', 'После захода солнца идите к старому дубу.'),
        ('Участники', FACTS['limit'][2]),
        ('Освещение', 'На каждой остановке есть фонарь.'),
        ('Смотровая площадка', 'На балконе помещается до пяти человек.'),
        ('Дорога назад', 'Прогулка заканчивается у светящихся ворот.'))),
    'butterfly': ('Бабочки тропиков', (
        ('Перед входом', 'В павильоне очень влажный воздух.'),
        ('Расписание', 'Бабочек кормят в полдень.'),
        ('Коллекция', 'В просторном зале живут десятки видов.'),
        ('Поведение', 'Крылья складываются во время отдыха.'),
        ('Сад', 'За стеклом можно увидеть цветущие лианы.'))),
    'birds': ('Птицы тропиков', (
        ('Павильон', 'В оранжерее живут птицы из жарких стран.'),
        ('У воды', 'Фламинго кормят в девять утра.'),
        ('Беседы', 'Встреча с орнитологом начинается в два часа дня.'),
        ('На ветках', FACTS['parrot'][2]),
        ('У выхода', 'Фотографии попугаев выставлены в галерее.'))),
    'palms': ('Пальмы под стеклом', (
        ('Старожил', 'Самая высокая пальма касается крыши.'),
        ('Листья', 'Размер листа можно сравнить с шириной дорожки.'),
        ('Плоды', 'В витрине лежат образцы семян.'),
        ('Уход', 'У каждой кадки есть метка для полива.'),
        ('Отдых', 'Возле ручья расставлены скамейки.'))),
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
            if missing and key == 'home' and i == FACTS['umbrella'][1]:
                text = 'Зонтик пригодится на открытых участках маршрута.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#293626; margin:0; font:22px 'Segoe UI'; background:#fcf7ed}}
header,section {{box-sizing:border-box;min-height:{rng.randint(94,103)}vh;padding:14vh 10vw}}
header {{color:#fff3dd; background:#264433}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#8e3819}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e7f2e3}}
</style><body><header><small>ЗЕЛЁНЫЙ ОСТРОВ</small><h1>{escape(title)}</h1></header>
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
