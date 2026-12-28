"""Synthetic layouts and an independent paint-order oracle. No UIA parser imports."""
from dataclasses import dataclass
from html import escape
from random import Random


SAMPLE = (
    'В каком зале репетирует ансамбль «Пороша»?', 'Репетиции',
    ('Ансамбль', 'День', 'Зал'),
    (('Пороша', 'Среда', 'Лесной'), ('Струны', 'Среда', 'Синий'),
     ('Яшма', 'Четверг', 'Лесной'), ('Волна', 'Пятница', 'Малый')),
    (0, 2),
)

STYLE = """
<style>
body {margin:14px; font:16px/1.26 'Segoe UI'; color:#163850}
h1 {font-size:20px; margin:4px 0 14px}
table {border-collapse:collapse; width:100%; table-layout:fixed}
th,td {padding:8px; border:1px solid #8da7bd; text-align:left; overflow-wrap:anywhere}
th {background:#dbeefa}
.item {display:flex; margin:7px 0; border:1px solid #8da7bd; border-radius:8px}
.pair {margin:5px 8px; flex:1; min-width:0; overflow-wrap:anywhere}
.key {font-size:13px; color:#465f77}
</style>
"""


@dataclass(frozen=True)
class Page:
    html: str
    title: str
    cells: tuple

    def oracle(self, scene):
        # Match the entire expected accessible text stream, including
        # repeated values, against the independently flattened snapshot.
        texts = tuple(i for i in scene.body if i.role in ('Text', 'DataItem') and i.name)
        if texts and texts[0].name == self.title and len(texts) == len(self.cells)+1:
            texts = texts[1:]
        if len(texts) != len(self.cells):
            return None
        by_uid = {}
        for item, (name, coord) in zip(texts, self.cells):
            if not (item.uid and item.visible and item.complete_name and item.name == name
                    and item.uid not in by_uid):
                return None
            by_uid[item.uid] = coord
        return by_uid


def render(case, layout, seed, *, mutation=False, fixed=False):
    _, title, labels, rows, _ = case
    rng = Random(534617+seed)
    order = list(range(len(rows)))
    keys = list(range(len(labels)))
    if not (mutation or fixed):
        rng.shuffle(order)
        rng.shuffle(keys)
        if layout == 'cards':
            order.reverse()
    stream = []

    def text(name, coord=None):
        stream.append((name, coord))
        return escape(name)

    table = layout == 'table'
    if table:
        head = ''.join('<th scope="col">'+text(labels[j])+'</th>' for j in keys)
        start = '<table><thead><tr>'+head+'</tr></thead><tbody id="data">'
        end = '</tbody></table>'
    else:
        start, end = '<div role="list" id="data">', '</div>'
    body = []
    for i in order:
        if table:
            body.append('<tr>'+''.join('<td>'+text(rows[i][j], (i, j))+'</td>'
                                       for j in keys)+'</tr>')
        else:
            if not (mutation or fixed):
                rng.shuffle(keys)
            body.append('<div role="listitem" class="item">'+''.join(
                '<div role="group" class="pair"><div class="key">'+text(labels[j])+
                '</div><div>'+text(rows[i][j], (i, j))+'</div></div>' for j in keys)+'</div>')
    html = STYLE+'<h1>'+escape(title)+'</h1>'+start+''.join(body)+end
    if mutation:
        html += CHANGES
    return Page(html, title, tuple(stream))


CHANGES = """
<script>
// Only this built-in page mutates, on its own clock. Same caption, no input.
const box = document.getElementById('data')
const first = (row) => row.firstElementChild.lastElementChild || row.firstElementChild
addEventListener('load', () => {
    setTimeout(() => {
        const a = first(box.children[0]), b = first(box.children[1])
        const tmp = a.textContent
        a.textContent = b.textContent
        b.textContent = tmp
    }, 4200)
    setTimeout(() => {
        const rows = [...box.children].map(c => c.cloneNode(true))
        box.replaceChildren(...rows.reverse())
    }, 6500)
    setTimeout(() => {
        box.children[box.children.length-2].remove()
    }, 8800)
})
</script>
"""


def stages(layout):
    question, title, keys, initial, (_, col) = SAMPLE
    rows = list(initial)
    for step in range(4):
        if step == 1:
            rows[0], rows[1] = ((rows[1][0], *rows[0][1:]), (rows[0][0], *rows[1][1:]))
        elif step == 2:
            rows.reverse()
        elif step == 3:
            rows.pop(-2)
        target = next(((i, col) for i, row in enumerate(rows) if row[0] == initial[0][0]), None)
        case = (question, title, keys, tuple(rows), target)
        yield render(case, layout, 0, mutation=True), target
