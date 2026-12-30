"""Offline weather archive. All stations, observations and dates are fictional."""
from html import escape
from random import Random


FACTS = {
    'fog': ('home', 3, 'В воскресенье туман рассеялся к половине девятого утра.'),
    'bearing': ('ridge', 2, 'Под вечер потоки воздуха приходили с северо-востока.'),
    'rain': ('july', 3, 'За июль отмечено двенадцать дождливых дней.'),
    'low': ('home', 4, 'Воскресный минимум составил шесть градусов тепла.'),
}

PAGES = {
    'home': ('Сводка за выходные', (
        ('Субботнее утро', 'В субботу туман исчез только к полудню.'),
        ('Ночная прохлада', 'Самая низкая температура в субботу составила четыре градуса тепла.'),
        ('Видимость в воскресенье', 'Уже к шести утра из-за тумана было не видно холмов.'),
        ('Прояснение', FACTS['fog'][2]),
        ('Температура воздуха', FACTS['low'][2]),
        ('Максимум за выходные', 'В воскресенье после обеда воздух прогрелся до двадцати градусов.'))),
    'june': ('Осадки за июнь', (
        ('Первые числа', 'Начало лета в городе выдалось сухим.'),
        ('Грозы', 'Сильнее всего гремело в середине месяца.'),
        ('Частота', 'За июнь зарегистрировано семь дней с дождём.'),
        ('Град', 'По сравнению с прошлым годом градин стало меньше.'),
        ('Итоги месяца', 'Всего за июнь выпало тридцать миллиметров осадков.'))),
    'july': ('Осадки за июль', (
        ('Засуха', 'Девять дней подряд не выпало ни капли.'),
        ('Сумма за месяц', 'Июль принёс восемьдесят миллиметров осадков.'),
        ('Дни с грозами', 'В июле гром слышали пять раз.'),
        ('Частота осадков', FACTS['rain'][2]),
        ('Продолжительность', 'Самый долгий дождь закончился через три часа.'))),
    'ridge': ('Ветер на хребте', (
        ('До полудня', 'На рассвете ветер дул с юга.'),
        ('Вечерние порывы', 'Вечером скорость достигала пятнадцати метров в секунду.'),
        ('Смена направления', FACTS['bearing'][2]),
        ('Ветер ночью', 'К полуночи он снова сменился на южный.'),
        ('Приборы', 'Запасной флюгер установлен на дальней вершине.'))),
    'plain': ('Ветер в степи', (
        ('Степной пост', 'Измерения ведут вдали от поселений.'),
        ('Направление утром', 'До обеда отмечен юго-западный ветер.'),
        ('Вечер', 'Под вечер в степи подул западный ветер.'),
        ('Пыль', 'Пыльная буря в этот раз обошла посадки.'),
        ('Ночные наблюдения', 'После заката скорость не измеряли.'))),
    'cloud': ('Облачность', (
        ('Рассвет', 'Розовые полосы тянулись над лесом.'),
        ('Нижний ярус', 'Слоистые облака наблюдали в пойме.'),
        ('Просветы', 'Днём солнце выглянуло ненадолго.'),
        ('Высота облаков', 'Высоту определяли по данным двух станций.'),
        ('На закате', 'Сплошная облачность сменилась переменной.'))),
}


def pages(folder, seed, missing):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for i, (heading, text) in enumerate(notes):
            if missing and key == 'home' and i == FACTS['fog'][1]:
                text = 'В воскресенье туман тоже рассеялся.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#293044; margin:0; font:22px 'Segoe UI'; background:#ecedf4}}
header,section {{box-sizing:border-box;min-height:{rng.randint(85,97)}vh;padding:9vh 11vw}}
header {{color:#fff3dd; background:#284c49}}
h1 {{font:600 48px 'Segoe UI'}}
h2 {{font:400 34px Georgia; margin:12px 0}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#285248;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e8ede7}}
</style><body><header><small>МЕТЕОСТАНЦИЯ «ИВА»</small><h1>{escape(title)}</h1></header>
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
