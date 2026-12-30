"""Independent first-presentation receipt and answer checks after 0.2.29."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
DRIFT = HERE.parent/'drift_holdout'
sys.path.insert(0,str(DRIFT))
try:
    import drift
finally:
    sys.path.pop(0)
from drift import LOCAL, bank, base, check, common, digest, panel, review, ripple, write


PRIVATE = LOCAL/'fen-reserve'
SEAL = 'seal.json'
check(drift.HERE == DRIFT and common.HERE == HERE.parent/'cirrus_holdout'
      and ripple.HERE == HERE.parent/'ripple_holdout')


def sources(directory):
    shared = base.sources()
    paths = [DRIFT/'drift.py', common.HERE/'cirrus.py', *sorted(ripple.HERE.glob('*.py')),
             base.HERE/'acoustic/service.py',base.HERE/'acoustic/continuation.py']
    for path in paths:
        shared[path.relative_to(ripple.ROOT).as_posix()] = digest(path)
    return dict(shared=shared,study={p:digest(HERE/p) for p in ('fen.py','preview.py','protocol.md')},
                deck=digest(directory/'deck.json'))


def verify(expected):
    check(digest(HERE/SEAL)==expected and json.loads((HERE/SEAL).read_bytes())==sources(HERE),
          'Fen reservation differs')
    return inspect(HERE)


def version(subject):
    check(re.fullmatch(r'0\.2\.\d+',subject['version']) and int(subject['version'].split('.')[-1]) > 29,
          'Expected a later installed desktop product')


# All three layouts preserve exact headings, paragraphs and tab observation.
# Only the independently observed first two blocks may be initially visible facts.
LAYOUT = (
    """body{background:#e8efe2}
       main{grid-template-columns:58fr 42fr}
       article{border:0;border-top:6px solid #255c48;border-radius:4px}
       article:nth-child(2){background:#f8f6df}""",
    """main{display:block;margin:3vh 4vw}
       header{background:#783713}
       article{min-height:0;border-left:0;border-bottom:1px solid #af9767;padding:2vh 2vw}
       article:nth-child(-n+2){display:grid;grid-template-columns:25% 1fr;gap:2vw;align-items:start}
       article:nth-child(-n+2) h2{margin:0}
       article:nth-child(3){min-height:116vh}""",
    """body{background:#f0ece9}
       header{display:block;text-align:center;background:#3c294f}
       main{margin:3vh 7vw;grid-template-columns:46fr 54fr}
       article{border:1px solid #d5c9db;border-radius:12px;padding:2vh 3vw}
       article h2{color:#4b2657}
       article:nth-child(2){background:#f8f2fd}""",
)


class Study(drift.Study):
    def __init__(self,directory):
        data = self.data = json.loads((directory/'deck.json').read_bytes())
        self.TASKS, self.FACTS, self.FACT_KEY = {}, {}, {}
        self.taps = []
        self.HOLD,self.PRIMARY_FIRST,self.VISIBLE,self.BELOW,self.OTHER = (set() for _ in range(5))
        check(len(data['sites']) == len(LAYOUT) == 3 and len(data['boards']) == 2)
        titles,sentences = set(),set()
        for site in data['sites']:
            pages = site['pages']
            check(next(iter(pages)) == 'home' and len(pages)==5)
            for name,(title,variant,notes) in pages.items():
                check(bool(variant) == (name!='home') and len(notes)==4)
                for label in filter(bool,(title,variant)):
                    check(not any(label.startswith(t) or t.startswith(label) for t in titles))
                    titles.add(label)
                for index,(topic,heading,phrase) in enumerate(notes):
                    check(topic not in self.FACTS and heading and phrase and phrase not in sentences)
                    self.FACTS[topic] = name,index,phrase
                    sentences.add(phrase)

        check({b['style'] for b in data['boards']} == {'canvas','rail'})
        for board in data['boards']:
            labels = [*board['choices'].values(),*board['checks'].values(),board['open'],board['close']]
            check(len(labels)==len(set(labels)) and len(board['checks'])==len(board['choices'])==4)
            check(set(board['on']) <= board['checks'].keys() and board['selected'] in board['choices'])
        for n,(key,site,group,words,route,topic,gesture,rate,voice,rename) in enumerate(data['requests'],3901):
            check(re.fullmatch('[bq]'+str(n),key) and key not in self.TASKS)
            check(gesture in ('tap','primary','hold') and .8<=rate<=1.04 and voice in ('a','b'))
            check(type(rename) is bool and len(words.split())>=4)
            check(bool(route) == (group not in ('report','withdraw','other')))
            follows = next(reversed(self.TASKS)) if group in ('return','redirect','follow') else ''
            self.TASKS[key] = dict(site=site,group=group,words=words,route=route,topic=topic,
                                   gesture=gesture,rate=rate,voice=voice,rename=rename,follows=follows)
            if gesture=='hold':
                self.HOLD.add(key)
            if gesture=='primary':
                self.PRIMARY_FIRST.add(key)
            role = data['roles'][key]
            check(bool(route) == (role!='none'))
            if key[0]=='q':
                check(not topic and not follows and not rename and role in ('control','none'))
                board = data['boards'][site]
                state = dict(legend=board['expanded'],checked=set(board['on']),route=board['selected'])
                for step in route:
                    check(panel.permits(board,state,step))
                    if step=='legend+':
                        state['legend'] = True
                    elif step in board['choices']:
                        state['route'] = step
                    else:
                        state['checked'].symmetric_difference_update([step[:-1]])
                continue
            order = self.layout(key)
            start = 0
            if follows:
                parent = self.TASKS[follows]
                check(not parent['rename'] and not rename and parent['site']==site
                      and parent['gesture']==gesture and parent['voice']==voice)
                check(parent['group']==('return' if group=='follow' else 'visit'))
                check(order==self.layout(follows) and len(parent['route'])==1)
                start = order.index(parent['route'][0])
            check(not rename or group in ('retrieve','travel'))
            check(bool(topic) == (not route or 'fact' in route))
            if topic:
                name,index,phrase = self.FACTS[topic]
                check(data['sites'][site]['pages'][name][2][index][::2]==[topic,phrase])
                self.FACT_KEY[key] = topic
                if group=='retrieve':
                    check(route==[name,'fact'] and index==3 and name!='home' and role in ('ask','show'))
                    self.BELOW.add(key)
                else:
                    check(start==0 and name=='home' and index<2 and route in ([],['fact']))
                    if route:
                        check(role=='ask')
                        self.VISIBLE.add(key)
                    if group=='other':
                        self.OTHER.add(key)
            else:
                check(route[0]!=order[start] and route[0] in order and (route[0]=='home')==(group=='return'))
                check(route[1:]==(['end'] if group=='travel' else []))
                check(role=='end' if group=='travel' else role in ('visit','self'))
                if key in data['relative']:
                    check(order.index(route[0])-start == data['relative'][key])
                if key in data['absolute']:
                    check(order.index(route[0]) == data['absolute'][key])
        tasks = list(self.TASKS.values())
        check(len({r['words'] for r in tasks}) == len(tasks) == 24)
        check(Counter(k[0] for k in self.TASKS)==dict(q=6,b=18))
        check(Counter(t['voice'] for t in tasks)==dict(a=12,b=12))
        check(sum(t['rename'] for t in tasks)==2 and len(self.BELOW)==len(self.VISIBLE)==4)
        check(sum(not t['route'] for t in tasks)==4 and sum(bool(t['follows']) for t in tasks)==3)
        check(sum(len(t['words'].split())>=16 for t in tasks)>=6)
        for field in ('relative','absolute','unnamed','revision'):
            check(set(data[field])<=self.TASKS.keys())
        check(data['roles'].keys()==self.TASKS.keys() and
              Counter(data['roles'].values())==dict(visit=4,self=2,ask=6,show=2,end=1,control=5,none=4))
        pairs,contrasts = data['pairs'],data['contrasts']
        check(len(pairs)==2 and len(contrasts)==3 and {self.fixture(a)['site'] for a,b in contrasts}=={0,1,2})
        check({k for k,v in data['roles'].items() if v=='self'}=={a for a,_ in pairs})
        for left,right in pairs+contrasts:
            a,b = self.fixture(left),self.fixture(right)
            check(all(a[k]==b[k] for k in ('site','gesture','voice','rate')))
            check(not a['follows'] and not b['follows'] and right in self.BELOW)
            if left in self.VISIBLE:
                check([left,right] in contrasts and a['topic']!=b['topic'])
            else:
                check([left,right] in pairs and b['route']==[*a['route'],'fact'])
            check(self.layout(left)==self.layout(right) and self.build(left)[2]==self.build(right)[2])

    def seed(self,key):
        aliases = {left:right for left,right in self.data['pairs']+self.data['contrasts']}
        while self.fixture(key)['follows']:
            key = self.fixture(key)['follows']
        return self.data['seed'] + 71*int(aliases.get(key,key)[1:])

    def build(self,key):
        pages,labels,contents = super().build(key)
        style = LAYOUT[self.fixture(key)['site']].encode('ascii')
        marker = b'</style>'
        check(all(value.count(marker)==1 for value in contents.values()))
        return pages,labels,{name:value.replace(marker,style+marker) for name,value in contents.items()}

    def configure(self,h):
        cases = super().configure(h)

        class Display(h.Navigation):
            def sample(self,r):
                finished = super().sample(r)
                state = self.host.delivery
                check(state in (None,'pending','shown','failed','cancelled'))
                # Compare immutable values on Qt's own thread. Never initiate a paint.
                exposed = all(r.panel[-1][1:])
                item = dict(state=state,pending=self.host.pending_display is not None,exposed=exposed)
                if state=='shown' and exposed:
                    item.update(geometry(self.host.panel))
                if not r.frames_seen or item!=r.frames_seen[-1][1] or finished:
                    r.frames_seen.append([round(r.now()-r.retired,2),item])
                return finished

            def run(self,record,*,keep_context):
                record.frames_seen = []
                row = super().run(record,keep_context=keep_context)
                if row.get('kind')!='scope':
                    row['delivery'] = record.frames_seen
                    row['delivery_ok'] = delivered(row)
                    row['ok'] &= row['delivery_ok']
                return row

        h.Navigation = Display
        return cases


def geometry(panel):
    """Measure the full overlay text with the live Qt font and logical widget coordinates."""
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QRegion
    body = panel.body
    area = body.toAlignedRect()
    bounds = panel.fontMetrics().boundingRect(QRect(),Qt.AlignLeft,panel.words)
    global_rect = QRect(panel.mapToGlobal(area.topLeft()),area.size())
    return dict(lines=len(panel.words.splitlines()),width=bounds.width(),height=bounds.height(),
                room_x=round(body.width()-57,2),room_y=round(body.height()-12,2),
                inside=panel.rect().contains(area),
                unobstructed=QRegion(area).subtracted(panel.visibleRegion()).isEmpty(),
                on_screen=panel.windowHandle().screen().availableGeometry().contains(global_rect),
                painted=bool(panel.fully_painted),opaque=panel.alpha==1.0)


def delivered(row):
    trace = row['delivery']
    if not trace or trace[-1][0]<900:
        return False
    if row['role'] not in ('ask','show'):
        return all(s['state'] is None and not s['pending'] and not s['exposed'] for _,s in trace)

    def complete(s):
        return bool(s['state']=='shown' and s['exposed'] and not s['pending']
                    and all(s[k] for k in ('painted','opaque','inside','on_screen','unobstructed'))
                    and s['lines']>0 and 0<s['width']<=s['room_x'] and 0<s['height']<=s['room_y'])

    start = next((t for t,s in trace if complete(s)),None)
    return bool(start is not None and start < 400 and all(complete(s) for t,s in trace if t>=start))


def read(directory,suite,reservation,check,digest):
    summary = common.read(directory,suite,reservation,check,digest)
    if summary['probe']:
        return summary
    rows = [json.loads(line) for line in (directory/'receipts.jsonl').read_bytes().splitlines()]
    groups = {}
    for row in rows:
        key = row['key']
        role = suite.data['roles'][key]
        groups.setdefault(role,[]).append(row)
        if row.get('kind')=='dependency':
            continue
        check(row['role']==role and drift.role_proof(suite,key,row)==row['role_proof'])
        check(delivered(row)==row['delivery_ok'])
        check(row['ok']==bool(row['base_ok'] and row['role_proof'] and row['delivery_ok']
                              and row.get('continued',True)))
    score = {row['key']:row['ok'] for row in rows}
    summary['roles'] = {k:review.distributions(v) for k,v in groups.items()}
    for name in ('pairs','contrasts'):
        summary[name] = [[a,b,bool(score[a] and score[b])] for a,b in suite.data[name]]
    return summary


def inspect(directory):
    suite = Study(directory)
    drift.inert(suite)
    for key in suite.TASKS:
        if key.startswith('b'):
            suite.build(key)
    full = dict(state='shown',pending=False,exposed=True,lines=2,width=410,height=38,
                room_x=419,room_y=54,painted=True,opaque=True,inside=True,on_screen=True,unobstructed=True)
    idle = dict(state=None,exposed=False,pending=False)
    for role in ('ask','show'):
        check(delivered(dict(role=role,delivery=[[200,full],[900,full]])))
        for bad in (dict(state='pending'),dict(state='failed'),dict(pending=True),dict(exposed=False),
                    dict(painted=False),dict(width=420),dict(height=55),dict(inside=False),
                    dict(opaque=False),dict(on_screen=False),dict(unobstructed=False)):
            check(not delivered(dict(role=role,delivery=[[180,full],[300,full|bad],[910,full]])))
        check(not delivered(dict(role=role,delivery=[[400,full],[920,full]])))
        check(not delivered(dict(role=role,delivery=[[190,full],[899,full]])))
    for role in ('self','visit','none','control','end'):
        check(delivered(dict(role=role,delivery=[[100,idle],[920,idle]])))
        check(not delivered(dict(role=role,delivery=[[100,full],[920,idle]])))
    return suite


def main(args):
    check(sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode and args)
    if args==['--reserve']:
        check(Path(sys.executable).resolve()==base.sound.DEV and not (HERE/'deck.json').exists())
        suite = inspect(PRIVATE)
        write(PRIVATE/SEAL,sources(PRIVATE))
        print('Fen',len(suite.TASKS),digest(PRIVATE/SEAL),digest(PRIVATE/'deck.json'))
        return
    with patch.object(common,'version',version), patch.object(bank,'BANK',HERE/'audio.json'), \
            patch.object(ripple,'verify',verify), patch.object(ripple,'__file__',__file__), \
            patch.object(base,'__file__',__file__), patch.object(base,'inventory',common.inventory), \
            patch.object(base,'verify',verify), patch.object(base,'run',common.run), \
            patch.object(base.audit,'read',read):
        if args[0]=='--prepare':
            check(len(args)==2)
            return ripple.main(args)
        check(args[0] in ('--check','--audit','--probe','--subject','--trial'))
        return base.main(args)


if __name__=='__main__':
    main(sys.argv[1:])
