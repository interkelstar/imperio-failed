"""Independent, inert local studio, rescue centre and parcel service pages."""
from html import escape
from random import Random


EXHIBITS = (
    (
        ('home', 'Мастерская керамики', (
            ('artist', 'Наставник', 'Занятие ведёт художница Варвара Лебедева.'),
            ('wash', 'Чистота', 'Кисточки моют в раковине у окна.'),
            ('', 'Инструменты', 'Фартуки и стеки выдаёт дежурный.'),
            ('', 'Подготовка', 'Материалы привозит помощник Леонид Котов.'))),
        ('paint', 'Роспись', (
            ('', 'Орнамент', 'Полосы наносят широкой кистью.'),
            ('', 'Узор', 'Для точек используют деревянную палочку.'),
            ('', 'Палитра', 'Для кружек доступны пять оттенков синего.'),
            ('', 'Просушка', 'Рисунок оставляют сохнуть на сутки.'))),
        ('clay', 'Лепка', (
            ('', 'Сырьё', 'На столах лежит красная глина.'),
            ('', 'Модели', 'В витрине стоят образцы кувшинов.'),
            ('', 'Приёмы', 'Ручки делают из тонких жгутов.'),
            ('', 'Практика', 'Свободная работа занимает сорок минут.'))),
        ('kiln', 'Обжиг', (
            ('', 'Помещение', 'Печь стоит в отдельной комнате.'),
            ('', 'Очередь', 'Вазы загружают по четвергам.'),
            ('', 'Режим', 'Температуру меняют постепенно.'),
            ('hours', 'Время', 'Обжиг длится восемь часов.'))),
    ),
    (
        ('home', 'Центр спасения зверей', (
            ('food', 'Поставки', 'Корм привозят по средам утром.'),
            ('blankets', 'Утепление', 'Одеяла приносят в домик у шлагбаума.'),
            ('', 'Уборка', 'В субботу помощники меняют подстилки.'),
            ('', 'Сезон', 'Зимой двор закрывают на час раньше.'))),
        ('squirrel', 'Белки', (
            ('', 'Кормушка', 'Сегодня в меню орешки и яблоки.'),
            ('', 'Снаряды', 'Канаты натянуты между стволами.'),
            ('', 'Соседство', 'Рядом растут высокие дубы.'),
            ('', 'Укрытие', 'В дупле живёт молодая белка.'))),
        ('hedgehog', 'Ежи', (
            ('', 'Режим', 'Обитатели просыпаются в сумерках.'),
            ('', 'Гнездо', 'К вечеру ежи сгребают листья в кучу.'),
            ('', 'Кормление', 'В загоне есть небольшая поилка.'),
            ('', 'Привычки', 'По тропинкам удобно следить за следами.'))),
        ('hare', 'Зайцы', (
            ('', 'Потомство', 'Этим летом появились трое зайчат.'),
            ('', 'Тишина', 'Высокая изгородь защищает от шума.'),
            ('', 'Сарай', 'В сарае хранится сухое сено.'),
            ('', 'Выпуск', 'В сентябре взрослые зайцы вернутся в лес.'))),
    ),
    (
        ('home', 'Служба доставки', (
            ('days', 'Хранение', 'Посылка хранится семь дней.'),
            ('', 'Срок в пути', 'На доставку по городу отводят два дня.'),
            ('', 'Проверка', 'Состояние отправления видно по номеру.'),
            ('', 'Вопросы', 'На письма отвечает дежурный оператор.'))),
        ('pickup', 'Пункты выдачи', (
            ('', 'Районы', 'В центре работают три отделения.'),
            ('', 'Перерыв', 'Перерыв начинается в час дня.'),
            ('', 'Вход', 'У каждого входа есть пандус.'),
            ('closed', 'График', 'Выходной в пунктах выдачи по вторникам.'))),
        ('rates', 'Тарифы', (
            ('', 'Базовый', 'Цена зависит от расстояния.'),
            ('', 'Срочный', 'Экспресс оплачивают по двойной ставке.'),
            ('', 'Габариты', 'При расчёте учитывают объём коробки.'),
            ('', 'Возврат', 'Обратную пересылку считают отдельно.'))),
        ('wrap', 'Упаковка', (
            ('', 'Форма', 'Плакаты перевозят в тубусах.'),
            ('', 'Материалы', 'Для книг подойдут прочные конверты.'),
            ('', 'Защита', 'Хрупкие предметы заворачивают в плёнку.'),
            ('', 'Размер', 'Пустоты заполняют мятой бумагой.'))),
    ),
)

FACTS = {topic: (key, index, phrase)
         for site in EXHIBITS for key, title, notes in site
         for index, (topic, heading, phrase) in enumerate(notes) if topic}
PAGES = {}
DECOR = (
    ('СТУДИЯ   /   01', '#f8efe8', '#723521',
     'main{padding:1vh 4vw} section{border-bottom:1px solid #bf8d79} h1{font-family:Georgia}'),
    ('ДИКИЕ СОСЕДИ', '#f0f9ee', '#194435',
     'body{display:grid;grid-template-columns:29% 71%} header{padding:5vh 3vw} '
     'section{border-bottom:3px solid white;padding:3vh 4vw}'),
    ('СЕТЬ ДОСТАВКИ', '#eff1fb', '#233882',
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
