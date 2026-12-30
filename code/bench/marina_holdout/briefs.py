"""Local theatre, harbour and architecture guides with independent measurements."""
from html import escape
from random import Random


EXHIBITS = (
    (
        ('home', 'Театральная афиша', (
            ('show', 'Утро', 'Утренний сеанс начинается в одиннадцать часов.'),
            ('seats', 'Партер', 'В зале сто восемьдесят мест.'),
            ('', 'Фойе', 'В холле выставлены декорации к сказкам.'),
            ('', 'Перед началом', 'Звонок слышен во всех помещениях.'))),
        ('ballet', 'Балет', (
            ('', 'Постановка', 'Спектакль идёт в двух действиях.'),
            ('', 'Участники', 'В финале на сцену выходят все артисты.'),
            ('', 'Художники', 'Задник изготовлен из льняной ткани.'),
            ('', 'Гастроли', 'В мае труппа уедет в Самару.'))),
        ('opera', 'Опера', (
            ('', 'Премьера', 'Первый показ состоится зимой.'),
            ('', 'Декорации', 'На сцене воссоздали зимнюю площадь.'),
            ('', 'Состав', 'В хоре тридцать участников.'),
            ('language', 'Исполнение', 'В опере поют на итальянском языке.'))),
        ('concerts', 'Концерты', (
            ('', 'Весна', 'Духовой оркестр выступает во дворе.'),
            ('', 'Осень', 'Сезон откроет струнный квартет.'),
            ('', 'Антракт', 'Буфет находится на втором этаже.'),
            ('', 'Ноты', 'Перед концертом можно посмотреть рукописи.'))),
    ),
    (
        ('home', 'Прогулки по гавани', (
            ('tour', 'Время в пути', 'Прогулка длится полтора часа.'),
            ('departure', 'Сбор группы', 'Прогулка начинается от старого волнореза.'),
            ('', 'Маршрут', 'С воды хорошо видно здание вокзала.'),
            ('', 'Погода', 'От ветра защищают прозрачные шторы.'))),
        ('sails', 'Паруса', (
            ('', 'Форма', 'Первые модели были прямоугольными.'),
            ('', 'Материал', 'Парусину шили из отдельных полотнищ.'),
            ('', 'Традиции', 'В праздничные дни поднимают сигнальные флаги.'),
            ('', 'Хранение', 'По окончании сезона паруса сушат.'))),
        ('lights', 'Маяки', (
            ('', 'Высота', 'К фонарю ведёт винтовая лестница.'),
            ('', 'Смена', 'На острове жили семьи смотрителей.'),
            ('', 'Сигналы', 'В туман включали сирену.'),
            ('', 'Огонь', 'В новом фонаре установлена линза.'))),
        ('trips', 'Расписание рейсов', (
            ('', 'Период', 'Регулярные рейсы начинаются в июне.'),
            ('', 'Встреча', 'Матрос встречает гостей у трапа.'),
            ('', 'Очередь', 'Посадка идёт со стороны площади.'),
            ('boat', 'Вечер', 'Последний катер отходит в девять вечера.'))),
    ),
    (
        ('home', 'Павильон архитектуры', (
            ('passes', 'Посетителям', 'Пропуска выдают у бокового входа.'),
            ('hours', 'Дни работы', 'Павильон открыт по пятницам и субботам.'),
            ('', 'Переход', 'К башне ведёт крытая галерея.'),
            ('', 'Сад', 'Во дворе собраны образцы кирпича.'))),
        ('models', 'Макеты', (
            ('', 'Масштаб', 'Домики помещаются на ладони.'),
            ('', 'Свет', 'В окнах горят крошечные лампы.'),
            ('', 'История', 'Первый макет сделали студенты.'),
            ('', 'Съёмка', 'Панораму удобно снимать с балкона.'))),
        ('plans', 'Чертежи', (
            ('', 'Экспозиция', 'В шкафах хранятся копии проектов.'),
            ('', 'Бумага', 'Разрезы выполнены тушью на кальке.'),
            ('', 'Проект', 'Лестница показана в разрезе.'),
            ('', 'Подписи', 'На полях сохранились пометки инженеров.'))),
        ('glass', 'Витражи', (
            ('', 'Мотивы', 'На стекле изображены полевые цветы.'),
            ('', 'Источники', 'Эскизы привезли из частной коллекции.'),
            ('', 'Основа', 'Цветные детали обрамляет тонкая рамка.'),
            ('', 'Реставрация', 'Одно панно восстановили по фотографии.'))),
    ),
)

FACTS = {topic: (key, index, phrase)
         for site in EXHIBITS for key, title, notes in site
         for index, (topic, heading, phrase) in enumerate(notes) if topic}
PAGES = {}
DECOR = (
    ('ТЕАТР   /   АФИША', '#f7f0ff', '#4d2b63',
     'main{padding:1vh 4vw} section{border-bottom:1px solid #bf8d79} h1{font-family:Georgia}'),
    ('В ГАВАНИ', '#f0f9ee', '#1b4755',
     'body{display:grid;grid-template-columns:29% 71%} header{padding:5vh 3vw} '
     'section{border-bottom:3px solid white;padding:3vh 4vw}'),
    ('АРХИТЕКТУРА', '#eff1fb', '#633f21',
     'section{display:grid; grid-template-columns:3fr 7fr; align-content:start; '
     'border-top:1px solid #bbc3e4} header small{float:right} h2{font-size:20px}'),
)


def pages(folder, seed, document):
    PAGES.clear()
    for key, title, notes in EXHIBITS[document]:
        PAGES[key] = (title, tuple((heading, phrase) for topic, heading, phrase in notes))
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    label, bg, ink, layout = DECOR[document]
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for heading, text in notes:
            rows.append(f'<section><h2>{escape(heading)}</h2><p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{margin:0; color:#1e2830; background:{bg}; font:20px 'Segoe UI'}}
header,section {{box-sizing:border-box; padding:2vh 6vw}}
header {{background:{ink}; color:white}}
h1 {{font:600 30px 'Segoe UI'; margin:.1em 0}}
h2 {{color:{ink}; font:600 23px 'Segoe UI'; margin:.1em 0}}
section {{min-height:26vh}}
p {{line-height:1.45; margin:.2em 0}}
section:nth-child(even) {{background:#fff}}
{layout}
section:nth-child(n+3) {{min-height:{rng.randint(101,108)}vh; padding-top:9vh}}
</style><body><header><small>{label}</small><h1>{escape(title)}</h1></header>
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
