"""An invented cinema programme with independent in-page visibility markers."""
from html import escape
from random import Random


FACTS = {
    'bus': ('home', 3, 'До киноклуба ходит автобус номер сорок два.'),
    'rain': ('yard', 2, 'В дождь зрители переходят в крытую галерею.'),
    'shorts': ('animation', 1, 'Короткометражные мультфильмы показывают по средам.'),
}

PAGES = {
    'home': ('Районный киноклуб', (
        ('Встречи', 'Участники клуба выбирают фильмы на месяц вперёд.'),
        ('Транспорт', 'У входа останавливается седьмой трамвай.'),
        ('Пешком', 'Дорога от вокзала занимает десять минут.'),
        ('Маршрут', FACTS['bus'][2]),
        ('После сеанса', 'Обратный автобус до площади уезжает в полночь.'),
        ('Касса', 'Билеты можно получить у администратора.'))),
    'hall': ('Кино в зале', (
        ('Экран', 'В зале установили новый проектор.'),
        ('Ряды', 'Первые места заняты жюри.'),
        ('Одежда', 'За лестницей открыт гардероб.'),
        ('Программа', 'В антракте проходит обсуждение.'),
        ('Поздний сеанс', 'После десяти вечера выход через боковую дверь.'))),
    'yard': ('Кино во дворе', (
        ('Открытая площадка', 'Ряды скамей стоят под деревьями.'),
        ('Места', 'Подушки можно взять в фойе.'),
        ('Погода', FACTS['rain'][2]),
        ('Показ', 'В сильный ветер экран убирают.'),
        ('Беседа', 'После фильма гости встречаются в кафе.'))),
    'animation': ('Мультфильмы', (
        ('По утрам', 'Кукольные спектакли идут по воскресеньям.'),
        ('Малые формы', FACTS['shorts'][2]),
        ('Рисованные истории', 'Длинные мультфильмы можно посмотреть в пятницу.'),
        ('Техника', 'На выставке собраны рисунки художников.'),
        ('Обсуждение', 'Встреча с режиссёром пройдёт во вторник.'))),
    'family': ('Семейное кино', (
        ('Афиша', 'В этот раз выбрали приключенческие фильмы.'),
        ('Детям', 'Перед началом можно поиграть в настольные игры.'),
        ('Большой экран', 'Семьи занимают места у прохода.'),
        ('Вопросы', 'После сеанса зрители могут задать вопросы актёрам.'),
        ('Последний сеанс', 'Вечер закрывает фильм о путешествии на поезде.'))),
    'docs': ('Документальное кино', (
        ('Природа', 'Первая картина рассказывает о жизни в тайге.'),
        ('Города', 'Новые съёмки сравнивают со старой хроникой.'),
        ('Портреты', 'Герои ленты работают на речной верфи.'),
        ('История', 'Материалы для фильма собирали в архиве.'),
        ('Закрытие', 'В конце программы будет встреча с операторами.'))),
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
            if missing and key == 'home' and i == FACTS['bus'][1]:
                text = 'На автобусе удобнее ехать после обеда.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#2b2838; margin:0; font:22px 'Segoe UI'; background:#f5f5ee}}
header,section {{box-sizing:border-box;min-height:{rng.randint(94,103)}vh;padding:13vh 15vw}}
header {{color:#fff3dd; background:#5b1d3e}}
h1 {{font:600 47px Georgia}}
h2 {{font:500 32px 'Segoe UI'; margin:18px 0; color:#694367}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#eee4f3}}
</style><body><header><small>ЭКРАН НА УГЛУ</small><h1>{escape(title)}</h1></header>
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
