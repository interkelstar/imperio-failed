"""Fictional music centre with independently rendered attendance and room information."""
from html import escape
from random import Random

FACTS = {
    'doors': ('home', 3, 'По воскресеньям двери открываются в половине двенадцатого утра.'),
    'piano': ('hall', 2, 'Концертный рояль стоит только в янтарной комнате.'),
    'composer': ('home', 1, 'Встречу с композитором перенесли на пятницу.'),
}

PAGES = {
    'home': ('Музыкальный центр', (
        ('Как пройти', 'Войдите под арку со стороны канала.'),
        ('Гости клуба', FACTS['composer'][2]),
        ('Обычный график', 'С понедельника по субботу двери открываются в восемь утра.'),
        ('Выходной', FACTS['doors'][2]),
        ('Вечер квартета', 'Воскресный концерт начнётся ровно в пять.'),
        ('Книжная полка', 'В четверг ждём читателей на встрече с биографом дирижёра.'))),
    'studio': ('Курсы звукозаписи', (
        ('Микрофоны', 'Оборудование выдаёт звукорежиссёр.'),
        ('Выездное занятие', 'Будем записывать шум города и птиц у причала.'),
        ('Теория', 'Программа включает основы акустики.'),
        ('Практика', 'Запись инструментов проходит в студии.'),
        ('Выпускникам', 'Итоговый проект разрешают представить всей группой.'))),
    'hall': ('Репетиционные залы', (
        ('Малая аудитория', 'В голубой комнате есть пианино и пара стульев.'),
        ('Восточное крыло', 'Для ударных подготовлена зелёная комната.'),
        ('Большая аудитория', FACTS['piano'][2]),
        ('Условия', 'Пользование инструментами входит в стоимость аренды зала.'),
        ('Порядок', 'Дежурный встречает группу у входа.'))),
    'loan': ('Прокат инструментов', (
        ('Кому доступно', 'Выдаём в аренду инструменты ученикам и гостям.'),
        ('В комплекте', 'Для скрипки прилагаются футляр и смычок.'),
        ('Расходные материалы', 'Струны предоставляются отдельно.'),
        ('Справочная', 'Посоветоваться с мастером можно утром в субботу.'),
        ('Возврат', 'Стойка работает по будням до шести.'))),
    'sing': ('Школа вокала', (
        ('Для начинающих', 'Первый урок посвящён дыханию.'),
        ('Кабинет', 'Занятия проходят на втором этаже.'),
        ('Традиция', 'В июне устраиваем открытый урок в саду.'),
        ('Участникам', 'Ноты для ансамбля выдадут на месте.'),
        ('Расписание', 'Педагог приглашает новых участников в среду.'))),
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
            if missing and key == 'home' and i == FACTS['doors'][1]:
                text = 'По воскресеньям двери со стороны двора закрыты.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#2c293a; margin:0; font:22px 'Segoe UI'; background:#ecedf4}}
header,section {{box-sizing:border-box;min-height:{rng.randint(91,104)}vh;padding:11vh 9vw}}
header {{color:#fff3dd; background:#3a2543}}
h1 {{font:600 48px 'Segoe UI'}}
h2 {{font:400 31px Georgia; margin:20px 0; color:#754055}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#eee3cf}}
</style><body><header><small>МАСТЕРСКИЕ НА ФОНТАНКЕ</small><h1>{escape(title)}</h1></header>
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
