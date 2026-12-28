"""Static contract for sealed local sites, boards and synthetic utterances."""
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from random import Random
import re


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECK = HERE/'reserve' if (HERE/'reserve').is_dir() else ROOT/'.local/lantern-reserve'


def check(ok, reason='Inconsistent task or fixture'):
    if not ok:
        raise RuntimeError(reason)


def load():
    return Catalogue(json.loads((DECK/'deck.json').read_bytes()))


class Catalogue:
    def __init__(self, data):
        self.data = data
        self.TASKS, self.FACTS, self.FACT_KEY = {}, {}, {}
        self.HOLD, self.PRIMARY_FIRST, self.VISIBLE, self.BELOW, self.OTHER = (set() for _ in range(5))
        check(len(data['boards']) == 2 and len(data['sites']) == 3)
        for board in data['boards']:
            check(set(board['on']) < set(board['checks']) and board['selected'] in board['choices'])
            names = [*board['checks'].values(), *board['choices'].values(), board['open'], board['close']]
            check(len(names) == len(set(names)) and all(len(n) < 60 for n in names))
        labels = set()
        for site in data['sites']:
            pages = site['pages']
            check(len(pages) == 4 and list(pages)[0] == 'home')
            for key, (title, notes) in pages.items():
                check(title not in labels and len(notes) == 4 and key not in ('down', 'end', 'fact'))
                labels.add(title)
                for i, (tag, head, text) in enumerate(notes):
                    check(tag and tag not in self.FACTS and head and 1 < len(text) < 100)
                    self.FACTS[tag] = key, i, text
        for key, site, group, words, route, topic, gesture, rate, voice in data['requests']:
            check(re.fullmatch('[bq][0-9]+', key) and key not in self.TASKS and words.strip() == words)
            check(.8 <= rate <= 1.04 and gesture in ('hold', 'tap', 'primary') and voice in ('a', 'b'))
            check(bool(route) == (group not in ('withdraw', 'other', 'report')))
            self.TASKS[key] = dict(id=key, site=site, group=group, words=words, route=route,
                                   topic=topic, gesture=gesture, rate=rate, voice=voice)
            if gesture == 'hold':
                self.HOLD.add(key)
            if gesture == 'primary':
                self.PRIMARY_FIRST.add(key)
            if key[0] == 'q':
                check(not topic)
                board = data['boards'][site]
                checks, expanded, selected = set(board['on']), board['expanded'], board['selected']
                for step in route:
                    if step == 'legend+':
                        check(not expanded)
                        expanded = True
                    elif step.endswith(('+', '-')):
                        name = step[:-1]
                        check(name in board['checks'] and (name in checks) == step.endswith('-'))
                        checks.symmetric_difference_update([name])
                    else:
                        check(expanded and step in board['choices'] and selected != step)
                        selected = step
                continue
            pages = data['sites'][site]['pages']
            check(bool(topic) == (not route or 'fact' in route))
            if topic:
                page, i, phrase = self.FACTS[topic]
                check(pages[page][1][i][::2] == [topic, phrase])
                self.FACT_KEY[key] = topic
                if group == 'retrieve':
                    check(i == 3 and page != 'home' and route == [page, 'fact'])
                    self.BELOW.add(key)
                else:
                    check(i < 2 and page == 'home' and route in ([], ['fact']))
                    if route:
                        self.VISIBLE.add(key)
                    elif group == 'other':
                        self.OTHER.add(key)
            else:
                check(route[0] in self.layout(key)[1:] and route[1:] in ([], ['end']))
        check(len(self.TASKS) == len(set(t['words'] for t in self.TASKS.values())) == 20)
        check(Counter(key[0] for key in self.TASKS) == dict(q=8, b=12))
        check(Counter(t['group'] for t in self.TASKS.values()) == dict(
            visit=2, control=3, current=2, choice=1, retrieve=3, withdraw=2,
            sequence=2, repair=2, travel=1, report=1, other=1))
        check(Counter(t['voice'] for t in self.TASKS.values()) == dict(a=10, b=10))

    def fixture(self, key):
        return self.TASKS[key]

    def seed(self, key):
        return self.data['seed'] + 53*int(key[1:])

    def layout(self, key):
        keys = list(self.data['sites'][self.fixture(key)['site']]['pages'])
        return ['home', *Random(self.seed(key)).sample(keys[1:], len(keys)-1)]

    def build(self, key):
        idx = self.fixture(key)['site']
        site = self.data['sites'][idx]
        pages, labels, contents = {}, {}, {}
        ink, accent = [('#492940', '#f7d49e'), ('#124b3c', '#ceeed6'), ('#293355', '#e7dcff')][idx]
        for page, (title, notes) in site['pages'].items():
            pages[page] = title, tuple((heading, text) for tag, heading, text in notes)
            labels[page] = (title,)
            cards = ''.join(f'<article><h2>{escape(h)}</h2><p>{escape(t)}</p></article>'
                            for _, h, t in notes)
            contents[page] = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:{ink};margin:0;font:19px 'Segoe UI'}}
header {{padding:2vh 6vw;background:{ink};color:white}}
h1 {{font:600 26px 'Segoe UI';margin:0}}
main {{display:grid;grid-template-columns:1fr 1fr;gap:2vw;padding:3vh 5vw}}
article {{background:{accent};padding:2vh 2vw;border-top:4px solid {ink};min-height:23vh}}
article:nth-child(n+3) {{grid-column:span 2;min-height:115vh;background:white}}
article:last-child {{min-height:67vh}}
h2 {{font:600 22px 'Segoe UI'}}
</style><header><small>{escape(site['label'])}</small><h1>{escape(title)}</h1></header>
<main>{cards}</main></html>""".encode('utf8')
        return pages, labels, contents

    @staticmethod
    def identities(contents):
        return {key: sha256(value).hexdigest() for key, value in contents.items()}

    def configure(self, h):
        from cases import Case
        for name in ('HOLD', 'PRIMARY_FIRST', 'VISIBLE', 'BELOW', 'OTHER', 'FACTS', 'FACT_KEY'):
            setattr(h, name, getattr(self, name))
        h.PAGES = h.c.PAGES = {}
        return [Case(k, (t['words'],), tuple(t['route']), t['rate']) for k, t in self.TASKS.items()]
