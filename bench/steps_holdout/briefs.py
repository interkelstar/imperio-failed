"""Three fictional inert sites for a prospective spoken correction trial."""
from html import escape
from random import Random


EXHIBITS = (
    (
        ('home', 'Танцевальный клуб', (
            ('warm', 'До урока', 'Разминка начинается в семь вечера.'),
            ('', 'Музыка', 'Рояль настраивают перед каждым концертом.'),
            ('', 'В зале', 'Зеркала установлены вдоль дальней стены.'),
            ('', 'Обувь', 'На паркете разрешены мягкие туфли.'))),
        ('tango', 'Танго', (
            ('', 'Подготовка', 'Шаги разучивают под аккомпанемент скрипки.'),
            ('', 'Ритм', 'Повороты отрабатывают под медленную музыку.'),
            ('', 'Показ', 'В конце месяца пройдёт открытый урок.'),
            ('coach', 'Наставник', 'Группу танго ведёт Антон Волков.'))),
        ('waltz', 'Вальс', (
            ('', 'Время', 'Начало занятия в половине восьмого.'),
            ('', 'Пары', 'Приходить можно без партнёра.'),
            ('', 'Вечер', 'По пятницам играет небольшой оркестр.'),
            ('', 'Ведущая', 'Основы вальса преподаёт Инна Островская.'))),
        ('polka', 'Полька', (
            ('', 'Разучивание', 'Сначала группа повторяет движение по кругу.'),
            ('', 'Темп', 'После перерыва танец ускоряют.'),
            ('', 'Участники', 'В программу включены детские пары.'),
            ('', 'Знакомство', 'С новичками работает Павел Титов.'))),
    ),
    (
        ('home', 'Ремонт бытовой техники', (
            ('counter', 'Приём', 'Технику в ремонт принимают у стойки номер три.'),
            ('', 'Режим работы', 'В субботу мастерская открыта до двух часов дня.'),
            ('', 'Документы', 'Для выдачи нужна квитанция.'),
            ('', 'Связь', 'О готовности сообщает мастер.'))),
        ('vacuum', 'Пылесосы', (
            ('', 'Принадлежности', 'В комплекте должны быть шланг и насадка.'),
            ('', 'Обслуживание', 'Фильтры меняют в день обращения.'),
            ('', 'Запчасти', 'Колёса и ручки есть в наличии.'),
            ('fee', 'Стоимость', 'Диагностика пылесоса стоит триста рублей.'))),
        ('kettle', 'Чайники', (
            ('', 'Осмотр', 'Приносите чайник вместе с подставкой.'),
            ('', 'Корпус', 'Перед осмотром слейте воду.'),
            ('', 'Проверка', 'Нагрев проверяют на отдельном стенде.'),
            ('', 'Прейскурант', 'Замена сетевого шнура стоит двести рублей.'))),
        ('iron', 'Утюги', (
            ('', 'На месте', 'Подошву утюга осматривают при владельце.'),
            ('', 'Детали', 'Регуляторы температуры поставляют по заказу.'),
            ('', 'Тест', 'После ремонта проверяют подачу пара.'),
            ('', 'Сроки', 'Чистка занимает один рабочий день.'))),
    ),
    (
        ('home', 'Бюро переводов', (
            ('documents', 'Приёмная', 'Документы приносят в кабинет на втором этаже.'),
            ('', 'Выдача', 'Готовые переводы выдают до шести вечера.'),
            ('', 'Редактура', 'Текст проверяет второй специалист.'),
            ('', 'График', 'В выходные приёмная закрыта.'))),
        ('diploma', 'Дипломы', (
            ('', 'Оригинал', 'Вкладыш с оценками нужен отдельно.'),
            ('', 'Печати', 'Надписи на печатях переводят целиком.'),
            ('', 'Дисциплины', 'Указывают полное название курса.'),
            ('', 'Учёт', 'Переводы хранятся в архиве месяц.'))),
        ('form', 'Анкеты', (
            ('', 'Бланк', 'В каждом разделе есть пояснение.'),
            ('', 'Даты', 'День и месяц записывают цифрами.'),
            ('', 'Переносы', 'Длинные строки разбивают на части.'),
            ('', 'Печать', 'Готовый бланк печатают с одной стороны.'))),
        ('note', 'Справки', (
            ('', 'Срок', 'Работа занимает два дня.'),
            ('', 'Требования', 'Копии должны быть разборчивыми.'),
            ('', 'Подпись', 'Подпись переводчика заверяют в приёмной.'),
            ('', 'Экземпляры', 'Стандартная выдача включает две копии.'))),
    ),
)

FACTS = {topic: (key, index, phrase)
         for site in EXHIBITS for key, title, notes in site
         for index, (topic, heading, phrase) in enumerate(notes) if topic}
PAGES = {}
DECOR = (
    ('КЛУБ   /   ПАРКЕТ', '#fdf6fa', '#722447',
     'main{padding:1vh 5vw} section{border-left:6px solid #ca90a7} '
     'h1,h2{font-family:Georgia} h2{font-style:italic}'),
    ('СЕРВИСНЫЙ ЦЕНТР', '#eff8ff', '#03486c',
     'section{display:grid;grid-template-columns:26% auto;align-content:start;'
     'border-bottom:2px solid #778899} header small{float:right} h2{font-size:21px}'),
    ('ПЕРЕВОДЫ   /   ОФИС', '#fffcef', '#423703',
     'body{display:grid;grid-template-columns:30% 70%} header{padding:5vh 3vw} '
     'section{border-bottom:1px solid #ac925a;padding:3vh 4vw}'),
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
