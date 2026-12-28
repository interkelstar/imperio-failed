"""Local planetarium built from inert, fictional program notes."""
from html import escape
from random import Random


FACTS = {
    'start': ('home', 2, 'Сегодня лектор начнёт рассказ о затмениях в семь пятнадцать вечера.'),
    'meeting': ('roof', 3, 'Перед подъёмом все собираются у макета Сатурна.'),
    'lens': ('photo', 1, 'Для крупного плана Луны берите длиннофокусный объектив.'),
    'length': ('home', 1, 'На тему затмений выделено сорок пять минут.'),
}

PAGES = {
    'home': ('Афиша планетария', (
        ('Путешествие к Марсу', 'Первый показ начинается в одиннадцать часов утра.'),
        ('Длительность лекции', FACTS['length'][2]),
        ('Сегодня в зале', FACTS['start'][2]),
        ('Лекция о кометах', 'Встречаемся в субботу в шесть вечера.'),
        ('Затмения на открытках', 'Выставка открыта до девяти часов вечера.'),
        ('Бюро находок', 'Забытые вещи хранятся на стойке в гардеробе.'))),
    'schools': ('Сеансы для школ', (
        ('Группы', 'Классы принимаем по будням.'),
        ('Начальные классы', 'Младшим ученикам показывают смену времён года.'),
        ('Планеты', 'Старшие ребята изучают атмосферу Венеры.'),
        ('Руководителям', 'Взрослые заходят вместе с классом.'),
        ('Учителям', 'Карту неба выдаёт методист.'))),
    'photo': ('Ночная съёмка', (
        ('Весь небосвод', 'Для панорамного снимка звёзд нужен широкоугольный объектив.'),
        ('Съёмка спутника Земли', FACTS['lens'][2]),
        ('Подготовка камеры', 'На объективе не должно быть капель росы.'),
        ('Лунный свет', 'Полнолуние мешает снимать тусклые звёзды.'),
        ('Мастерская', 'Снимки можно разобрать со специалистом.'))),
    'roof': ('Наблюдения на крыше', (
        ('Экскурсия по залам', 'Группа для осмотра экспозиции ждёт экскурсовода у кассы.'),
        ('Погода', 'При сильном ветре площадка закрыта.'),
        ('После наблюдений', 'Обратно спускаются по восточной лестнице.'),
        ('Место встречи', FACTS['meeting'][2]),
        ('Оборудование', 'На крыше установлены два телескопа.'),
        ('Время', 'Продолжительность зависит от видимости.'))),
    'projector': ('Звёздный проектор', (
        ('Купол', 'На экран выводится небо обоих полушарий.'),
        ('Инструменты', 'В аппаратной сохранился старый оптический блок.'),
        ('Пульт', 'За ходом показа следит оператор.'),
        ('Спутники', 'Отдельный проектор рисует фазы Луны.'),
        ('Второй этаж', 'Детали первого аппарата выставлены у лестницы.'))),
}


def pages(folder, seed, missing):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    files = []
    for key in order:
        title, notes = PAGES[key]
        rows = []
        for i, (heading, text) in enumerate(notes):
            if missing and key == 'home' and i == FACTS['start'][1]:
                text = 'Сегодня на лекции о затмениях выступит приглашённый астроном.'
            rows.append(f'<section><aside>{i+1:02}</aside><h2>{escape(heading)}</h2>'
                        f'<p>{escape(text)}</p></section>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#293044; margin:0; font:22px 'Segoe UI'; background:#ecedf4}}
header,section {{box-sizing:border-box;min-height:{rng.randint(90,105)}vh;padding:9vh 11vw}}
header {{color:#fff3dd; background:#193152}}
h1 {{font:600 52px Georgia}}
h2 {{font:400 34px Georgia; margin:12px 0}}
section {{border-top:2px solid #aaafb9}}
aside {{color:#1e4174;font:600 20px 'Segoe UI'}}
section:nth-child(even) {{background:#e3eff7}}
</style><body><header><small>ПЛАНЕТАРИЙ «ЗЕНИТ»</small><h1>{escape(title)}</h1></header>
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
