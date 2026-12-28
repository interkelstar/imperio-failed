"""A sealed UTF-8 data file supplies the synthetic sites and utterances."""
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from random import Random
import re

from cases import Case


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECK = HERE/'reserve'
if not DECK.exists():
    DECK = ROOT/'.local/estuary-reserve'
DATA = json.loads((DECK/'deck.json').read_bytes())
SITES = DATA['sites']
REQUESTS = DATA['requests']
TASKS = {r['id']: r for r in REQUESTS}
CASES = tuple(Case(r['id'], (r['words'],), tuple(r['route']), r['rate'],
                   follows=r.get('after', '')) for r in REQUESTS)
HOLD = {r['id'] for r in REQUESTS if r['gesture'] == 'hold'}
PRIMARY_FIRST = {r['id'] for r in REQUESTS if r['gesture'] == 'primary'}
VISIBLE = {r['id'] for r in REQUESTS if r['group'] == 'visible'}
BELOW = {r['id'] for r in REQUESTS if r['group'] == 'below'}
OTHER = {r['id'] for r in REQUESTS if r['group'] == 'other'}
FACT_KEY = {r['id']: r['fact'] for r in REQUESTS if 'fact' in r}
FACTS = {topic: (key, i, text) for site in SITES for key, title, alt, entries in site['pages']
         for i, (topic, heading, text) in enumerate(entries) if topic}


def fixture(key):
    task = TASKS[key]
    return TASKS[task['after']] if 'after' in task else task


def seed(key):
    return DATA['seed'] + 109*int(fixture(key)['id'][1:])


def layout(key):
    site = SITES[fixture(key)['site']]
    pages = [p[0] for p in site['pages']]
    return ['home', *Random(seed(key)).sample(pages[1:], len(pages)-1)]


def validate():
    def check(ok):
        if not ok:
            raise RuntimeError('Invalid reserved fixture or task partition')

    check(len(TASKS) == len({r['words'] for r in REQUESTS}) == len(REQUESTS) == 24)
    check(Counter(r['group'] for r in REQUESTS) == dict(
        visible=4, below=4, other=3, retract=3, visit=3, repair=2, travel=3, back=2))
    check(len(SITES) == 4 and sum(bool(r.get('rename')) for r in REQUESTS) == 4)
    topics = {}
    for i, site in enumerate(SITES):
        pages = site['pages']
        check(len(pages) == len({r[0] for r in pages}) == 4 and pages[0][0] == 'home')
        names = [name for _, title, alt, _ in pages for name in (title, alt) if name]
        check(len(names) == len(set(names)) and all(0 < len(s) < 70 for s in names))
        check(not any(d in site['style'].lower() for d in ('url(', '@import', '<', '>')))
        for key, title, alt, notes in pages:
            check(bool(alt) == (key != 'home') and len(notes) == 4)
            check(key not in ('down', 'end', 'fact'))
            for index, (tag, head, text) in enumerate(notes):
                check(0 < len(text) <= 120 and head)
                if tag:
                    check(tag not in topics)
                    topics[tag] = (i, key, index)
    for i, r in enumerate(REQUESTS):
        key, group, steps = r['id'], r['group'], r['route']
        check(re.fullmatch('b[0-9]+', key) and r['gesture'] in ('tap', 'primary', 'hold'))
        check(.8 <= r['rate'] <= 1.04 and r['words'].strip() == r['words'])
        pages = layout(key)
        check(bool(steps) == (group not in ('other', 'retract')))
        check(('fact' in r) == (group in ('visible', 'below', 'other', 'retract')))
        if 'fact' in r:
            doc, page, index = topics[r['fact']]
            check(doc == r['site'])
            if group == 'below':
                check(page in pages[1:] and steps == [page, 'fact'] and index == 3)
            else:
                check(page == 'home' and index < 2)
                if group == 'visible':
                    check(steps == ['fact'])
        if group in ('visit', 'repair'):
            check(len(steps) == 1 and steps[0] in pages[1:])
        if group == 'travel':
            check(len(steps) == 2 and steps[0] in pages[1:] and steps[1] in ('end', 'down'))
        check(('after' in r) == (group == 'back'))
        if group == 'back':
            parent = REQUESTS[i-1]
            check(i and parent['id'] == r['after'] and parent['group'] == 'visit'
                  and parent['site'] == r['site'] and not parent.get('rename')
                  and steps == ['home'] and parent['gesture'] == r['gesture'])
        if r.get('rename'):
            check(group in ('travel', 'below', 'visit', 'repair'))


def build(key):
    """Produce the pages without a measurement channel inside the document."""
    task = fixture(key)
    site = SITES[task['site']]
    pages, names, contents = {}, {}, {}
    for uid, title, expanded, notes in site['pages']:
        detail = expanded if task.get('rename') else ''
        pages[uid] = title, tuple((heading, text) for _, heading, text in notes)
        names[uid] = (title, detail) if detail else (title,)
        body = ''.join(f'<section><h2>{escape(h)}</h2><p>{escape(s)}</p></section>'
                       for tag, h, s in notes)
        change = ''
        if detail:
            # A background page fills in its editorial subtitle on first
            # display. There are no position counters, answer bits or IPC.
            second = json.dumps(detail, ensure_ascii=False).replace('<', r'\u003c')
            change = f"""<script>
document.addEventListener('visibilitychange', function publish() {{
  if (document.visibilityState !== 'visible') return;
  document.removeEventListener('visibilitychange', publish);
  setTimeout(() => {{ document.title = {second}; }}, 240);
}});
</script>"""
        contents[uid] = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{margin:0; color:#253141; font:20px 'Segoe UI'}}
header,section {{box-sizing:border-box; padding:2vh 6vw}}
h1 {{font:600 30px 'Segoe UI'; margin:.1em 0}}
h2 {{font:600 23px 'Segoe UI'; margin:.1em 0}}
section {{min-height:26vh}}
p {{line-height:1.45; margin:.2em 0}}
section:nth-child(even) {{background:#fff}}
{site['style']}
section:nth-child(n+3) {{min-height:105vh; padding-top:10vh}}
</style><body><header><small>{escape(site['label'])}</small><h1>{escape(title)}</h1></header>
<main>{body}</main>{change}</body></html>""".encode('utf8')
    return pages, names, contents


def identities(contents):
    return {key: sha256(value).hexdigest() for key, value in contents.items()}


validate()
