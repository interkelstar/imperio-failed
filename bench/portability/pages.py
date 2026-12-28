"""Second blind fixture. The browser never receives speech or a proposed route."""
from html import escape
from random import Random

HOME = 'Готовые инструменты выдают до девятнадцати часов.'
VIOLIN = 'Скрипку можно взять на четырнадцать дней.'
PAGES = {
    'home': ('Городская мастерская', [
        ('О районе', 'От остановки к нам ведёт пешеходная дорожка.'),
        ('Вход', 'У северных ворот есть пандус.'),
        ('Распорядок', HOME),
        ('Воскресенье', 'В зале проходит выставка старых афиш.'),
    ]),
    'wind': ('Настройка кларнета', [
        ('Инструменты', 'Для проверки пригодится электронный тюнер.'),
        ('Температура', 'Прежде чем играть, согрейте инструмент.'),
        ('Проверка', 'Сравните звучание нескольких нот.'),
        ('Хранение', 'После занятия протрите клапаны.'),
    ]),
    'piano': ('Ремонт роялей', [
        ('Осмотр', 'Первым делом мастер смотрит на состояние корпуса.'),
        ('Оценка', 'Стоимость зависит от найденных повреждений.'),
        ('Сроки', 'Если детали есть на складе, работа занимает неделю.'),
        ('Доставка', 'Перевозку выполняют два специалиста.'),
    ]),
    'violin': ('Прокат скрипок', [
        ('Знакомство', 'Размер подбирают по длине руки.'),
        ('Комплект', 'Вместе с инструментом выдают смычок и футляр.'),
        ('Порядок выдачи', VIOLIN),
        ('Продление', 'Повторное продление оформляется у администратора.'),
    ]),
    'cello': ('Прокат виолончелей', [
        ('Подбор', 'В учебном зале есть детские модели.'),
        ('Качество', 'Перед выдачей всегда проверяют колки.'),
        ('Порядок выдачи', 'Виолончель можно взять на месяц.'),
        ('В дороге', 'В стоимость включён мягкий чехол.'),
    ]),
    'choir': ('Репетиции хора', [
        ('Встречи', 'Каждая группа встречается раз в неделю.'),
        ('Зал', 'Занятия проходят на втором этаже.'),
        ('Ведущий', 'В этом сезоне хором руководит приглашённый дирижёр.'),
        ('Новичкам', 'На первую встречу можно прийти без подготовки.'),
    ]),
}


def pages(folder, seed, missing):
    rng = Random(seed)
    order = ['home', *rng.sample(list(PAGES)[1:], len(PAGES)-1)]
    paths = []
    for key in order:
        title, sections = PAGES[key]
        content = [f'<header><small>Аллегро · Бюро инструментов</small><h1>{escape(title)}</h1></header>']
        for i, (heading, sentence) in enumerate(sections):
            if missing and sentence == HOME:
                sentence = 'Для получения заказа принесите квитанцию.'
            tag = rng.choice(['article', 'section', 'aside'])
            content.append(f'<{tag}><span>0{i+1}</span><div><h2>{escape(heading)}</h2>'
                           f'<p>{escape(sentence)}</p></div></{tag}>')
        html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#27252d; margin:0; font:22px "Segoe UI",sans-serif; background:#fffbea}}
header,section,article,aside {{min-height:{rng.randint(101,114)}vh; padding:60px 9%; box-sizing:border-box}}
header {{background:#332139; color:#ffe09f}}
section,article,aside {{display:grid; grid-template-columns: 90px auto; border-top:2px solid #735b50}}
section {{background:#ffead2}}
aside {{background:#f3e8fe}}
h1 {{font:600 52px Georgia}}
h2 {{font:400 38px Georgia; margin:0}}
span {{color:#ae4d49; font:40px Georgia}}
</style><body>{''.join(content)}
<script>
const label = document.title;
function position() {{
  const max = document.scrollingElement.scrollHeight - innerHeight;
  const masks = Array.from(document.querySelectorAll('p')).reduce((mask, p, i) => {{
    const r = p.getBoundingClientRect();
    const visible = r.height>0 && r.width>0 && r.top>=0 && r.bottom<=innerHeight &&
      r.left>=0 && r.right<=innerWidth &&
      document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2) === p;
    return mask + (visible ? (1 << i) : 0);
  }}, 0);
  document.title=label+' · '+Math.round(scrollY)+'/'+max+' · '+masks;
}}
addEventListener('scroll', position, {{passive:true}});
addEventListener('resize', position);
addEventListener('load', position);
position();
</script></body></html>"""
        target = folder / (str(rng.getrandbits(52)) + '.html')
        target.write_text(html, encoding='utf8')
        paths.append(target)
    return order, paths
