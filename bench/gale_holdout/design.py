"""Independent fixtures and motion-free speech inputs for the development controller."""
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from random import Random
import re

import panel


HERE = Path(__file__).resolve().parent


def check(condition, message='Unexpected Gale data'):
    if not condition:
        raise RuntimeError(message)


class Study:
    def __init__(self):
        data = self.data = json.loads((HERE/'deck.json').read_bytes())
        self.TASKS, self.FACTS, self.FACT_KEY = {}, {}, {}
        self.HOLD, self.PRIMARY_FIRST, self.VISIBLE, self.BELOW, self.OTHER = (set() for _ in range(5))
        titles = set()
        for site in data['sites']:
            pages = site['pages']
            check(list(pages)[0] == 'home' and len(pages) == 4)
            for name, (title, alt, notes) in pages.items():
                check(title not in titles and bool(alt) == (name!='home') and len(notes) == 4)
                titles.add(title)
                for i, (topic, head, text) in enumerate(notes):
                    check(topic not in self.FACTS and text and head)
                    self.FACTS[topic] = name, i, text
        previous = None
        for key, site, group, words, route, topic, gesture, rate, voice, rename in data['requests']:
            check(re.fullmatch('[bq][0-9]+', key) and key not in self.TASKS)
            check(gesture in ('tap','primary','hold') and .8<=rate<=1.04 and voice in ('a','b'))
            check(bool(route) == (group not in ('report','withdraw','other')))
            follows = previous if group == 'return' else ''
            if follows:
                parent = self.TASKS[follows]
                check(parent['group']=='visit' and not parent['rename'] and parent['site']==site
                      and parent['gesture']==gesture and route == ['home'])
            self.TASKS[key] = dict(site=site, group=group, words=words, route=route, topic=topic,
                                   gesture=gesture, rate=rate, voice=voice, rename=rename, follows=follows)
            previous = key
            if gesture == 'hold':
                self.HOLD.add(key)
            if gesture == 'primary':
                self.PRIMARY_FIRST.add(key)
            if key[0] == 'q':
                check(not topic and not rename)
                board = data['boards'][site]
                values = [*board['checks'].values(), *board['choices'].values(), board['open'], board['close']]
                check(len(values)==len(set(values)))
                state = dict(legend=board['expanded'], checked=set(board['on']), route=board['selected'])
                for step in route:
                    check(panel.permits(board, state, step))
                    if step == 'legend+':
                        state['legend'] = True
                    elif step in board['choices']:
                        state['route'] = step
                    else:
                        state['checked'].symmetric_difference_update([step[:-1]])
                continue
            check(not rename or group in ('visit','retrieve','travel'))
            check(bool(topic) == (not route or 'fact' in route))
            if topic:
                name, index, phrase = self.FACTS[topic]
                check(data['sites'][site]['pages'][name][2][index][::2] == [topic,phrase])
                self.FACT_KEY[key] = topic
                if group == 'retrieve':
                    check(route == [name,'fact'] and index==3 and name!='home')
                    self.BELOW.add(key)
                else:
                    check(name=='home' and index<2 and route in ([],['fact']))
                    if route:
                        self.VISIBLE.add(key)
                    if group=='other':
                        self.OTHER.add(key)
            elif not follows:
                check(route[0] in self.layout(key)[1:] and route[1:] in ([], ['end']))
        tasks = list(self.TASKS.values())
        check(len({r['words'] for r in tasks}) == len(tasks) == 24)
        check(Counter(k[0] for k in self.TASKS)==dict(q=8, b=16))
        check(Counter(t['voice'] for t in tasks)==dict(a=12,b=12))
        check(sum(t['rename'] for t in tasks)==4 and len(self.BELOW)==4)
        check(sum(len(t['words'].split())>=16 for t in tasks)>=5)

    def fixture(self, key):
        return self.TASKS[key]

    def seed(self, key):
        origin = self.TASKS[key]['follows'] or key
        return self.data['seed'] + 71*int(origin[1:])

    def layout(self, key):
        pages = list(self.data['sites'][self.fixture(key)['site']]['pages'])
        return ['home', *Random(self.seed(key)).sample(pages[1:],len(pages)-1)]

    def build(self, key):
        task = self.fixture(key)
        site = self.data['sites'][task['site']]
        colors = ('#63283e','#195676','#335734')
        ink = colors[task['site']]
        pages, labels, contents = {}, {}, {}
        for name,(title,variant,notes) in site['pages'].items():
            pages[name] = title, tuple((heading,text) for _,heading,text in notes)
            labels[name] = (title,)
            change = ''
            if task['rename'] and variant:
                labels[name] = (title,variant)
                change = f"""<script>
document.addEventListener('visibilitychange', function ready() {{
  if(document.visibilityState!=='visible') return;
  document.removeEventListener('visibilitychange',ready);
  setTimeout(() => {{ document.title={json.dumps(variant)}; }}, 325);
}});
</script>"""
            lines = ''.join(f'<div><dt>{escape(h)}</dt><dd>{escape(t)}</dd></div>' for _,h,t in notes)
            contents[name] = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>
body {{color:#282a35; margin:0; font:19px 'Segoe UI'}}
header {{padding:2vh 6vw; background:{ink}; color:white}}
h1 {{font:600 26px 'Segoe UI';margin:0}}
dl {{margin:0 6vw}}
div {{min-height:20vh; display:grid; grid-template-columns:29% 1fr; gap:2vw;
     padding:4vh 1vw; border-bottom:2px solid {ink};box-sizing:border-box}}
dt {{font:600 21px 'Segoe UI';color:{ink}}}
dd {{margin:0}}
div:nth-child(n+3) {{min-height:126vh}}
div:last-child {{min-height:69vh}}
</style><header><small>{escape(site['label'])}</small><h1>{escape(title)}</h1></header>
<dl>{lines}</dl>{change}</html>""".encode('utf8')
        return pages, labels, contents

    @staticmethod
    def identities(contents):
        return {key:sha256(data).hexdigest() for key,data in contents.items()}

    def configure(self, h):
        from cases import Case
        for field in ('HOLD','PRIMARY_FIRST','VISIBLE','BELOW','OTHER','FACT_KEY','FACTS'):
            setattr(h, field, getattr(self, field))
        h.PAGES = h.c.PAGES = {}
        h.Navigation = panel.navigation(h)
        return [Case(k,(t['words'],),tuple(t['route']),t['rate'],follows=t['follows'])
                for k,t in self.TASKS.items()]
