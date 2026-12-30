"""Six fictional local directory pages. The first two cards share the viewport."""
from html import escape
from random import Random


EXHIBITS = (
    ('Киноклуб', (
        ('start', 'Расписание', 'Сеанс начинается в семь часов вечера.'),
        ('length', 'Программа', 'Фильм идёт восемьдесят минут.'),
        ('', 'Обсуждение', 'После показа встреча с режиссёром продлится полчаса.'),
        ('', 'Билеты', 'Касса открывается в четыре часа дня.'))),
    ('Велопрокат', (
        ('close', 'График', 'Прокат заканчивает работу в девять вечера.'),
        ('return', 'Возврат', 'Велосипеды возвращают в павильон у пруда.'),
        ('', 'Старт', 'Утром велосипеды выдают у северных ворот.'),
        ('', 'Инструктаж', 'Встреча с тренером назначена на полдень.'))),
    ('Шахматы', (
        ('count', 'Состав', 'На турнир принимают двадцать четыре участника.'),
        ('numbers', 'Регистрация', 'Номера участникам раздают в фойе.'),
        ('', 'Места', 'На балконе разместятся шестьдесят зрителей.'),
        ('', 'Награждение', 'После финала грамоты вручат на сцене.'))),
    ('Музыкальная студия', (
        ('', 'Классы', 'Для сольных занятий отведён первый зал.'),
        ('room', 'Ансамбль', 'Репетиция проходит в зале номер шесть.'),
        ('', 'Инструменты', 'Футляры хранятся на стеллаже за сценой.'),
        ('coats', 'Перед началом', 'Верхнюю одежду оставляют в гардеробе у лестницы.'))),
    ('Лекторий', (
        ('doors', 'До встречи', 'Двери для слушателей открывают в пять часов вечера.'),
        ('speaker', 'Сегодня', 'Лекцию ведёт историк Наталья Орлова.'),
        ('', 'Беседа', 'После встречи вопросы принимает ведущий Виктор Зорин.'),
        ('', 'Начало', 'Программа начнётся в шесть часов вечера.'))),
    ('Районная библиотека', (
        ('day', 'Режим работы', 'Читальный зал закрыт по пятницам.'),
        ('', 'Абонемент', 'Во вторник открыта только справочная.'),
        ('', 'Выдача', 'Новые книги выдают на первом этаже.'),
        ('books', 'Возврат', 'Книги сдают в окно напротив лифта.'))),
)

FACTS, DOCUMENT = {}, {}
for d, (title, items) in enumerate(EXHIBITS):
    for index, (key, _, sentence) in enumerate(items):
        if key:
            FACTS[key] = ('home', index, sentence)
            DOCUMENT[key] = d

FOOT = (
    ('Контакты', 'Стойка информации находится возле входа.'),
    ('Здание', 'У крыльца разбит небольшой сквер.'),
)
PAGES = {
    'home': ('Справочная', FOOT),
    'calendar': ('Афиша', (
        ('Суббота', 'Во дворе пройдёт выставка рисунков.'),
        ('Воскресенье', 'Утром в сквере собираются любители бега.')) + FOOT),
    'transit': ('Транспорт', (
        ('Автобус', 'Главная остановка находится на площади.'),
        ('Трамвай', 'На углу улицы есть трамвайное кольцо.')) + FOOT),
    'park': ('Прогулки', (
        ('Парк', 'Клёны посажены вдоль главной аллеи.'),
        ('Пруд', 'На берегу установлены скамейки.')) + FOOT),
}


def pages(folder, seed, document):
    title, items = EXHIBITS[document]
    PAGES['home'] = title, tuple((heading, sentence) for _, heading, sentence in items) + FOOT
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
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
body {{color:#1d2634; margin:0; font:21px 'Segoe UI'; background:#f6faf8}}
header,section {{box-sizing:border-box; padding:2vh 7vw}}
header {{color:#fefaf5; background:#284347}}
h1 {{font:600 32px Georgia; margin:.2em 0}}
h2 {{font:500 24px 'Segoe UI'; margin:.1em 0; color:#2d5a62}}
p {{margin: .45em 0; line-height:1.35}}
section {{min-height:28vh; border-top:2px solid #aaafb9}}
section:nth-child(n+3) {{min-height:{rng.randint(97,104)}vh; padding-top:11vh}}
aside {{float:right; color:#345053; font:600 18px 'Segoe UI'}}
section:nth-child(even) {{background:#e5f0e9}}
</style><body><header><small>НАШ РАЙОН</small><h1>{escape(title)}</h1></header>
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
