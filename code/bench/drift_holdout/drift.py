"""Independent, one-presentation role and goal checks for installed Imperio 0.2.29."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'cirrus_holdout'
sys.path.insert(0,str(SHARED))
try:
    import cirrus as common
finally:
    sys.path.pop(0)
from cirrus import LOCAL, bank, base, check, digest, panel, review, ripple, write


PRIVATE = LOCAL/'drift-reserve'
SEAL = 'seal.json'
check(common.HERE == SHARED and ripple.HERE == HERE.parent/'ripple_holdout')


def sources(directory):
    shared = base.sources()
    for path in [SHARED/'cirrus.py', *sorted(ripple.HERE.glob('*.py')),
                 base.HERE/'acoustic/service.py', base.HERE/'acoustic/continuation.py']:
        shared[path.relative_to(ripple.ROOT).as_posix()] = digest(path)
    return dict(shared=shared, study={p:digest(HERE/p) for p in ('drift.py','protocol.md')},
                deck=digest(directory/'deck.json'))


def verify(expected):
    check(digest(HERE/SEAL)==expected and json.loads((HERE/SEAL).read_bytes())==sources(HERE),
          'Drift reservation differs')
    suite = Study(HERE)
    inert(suite)
    return suite


def version(subject):
    check(subject['version']=='0.2.29','Expected the installed 0.2.29 subject')


class Study(common.Study):
    def __init__(self, directory):
        data = self.data = json.loads((directory/'deck.json').read_bytes())
        self.TASKS, self.FACTS, self.FACT_KEY = {}, {}, {}
        self.taps = []
        self.HOLD, self.PRIMARY_FIRST, self.VISIBLE, self.BELOW, self.OTHER = (set() for _ in range(5))
        check(len(data['sites']) == 3 and len(data['boards']) == 2)
        titles, sentences = set(), set()
        for site in data['sites']:
            pages = site['pages']
            check(list(pages)[0] == 'home' and len(pages) == 5)
            for name, (title, alt, notes) in pages.items():
                check(bool(alt) == (name != 'home') and len(notes) == 4)
                for label in filter(bool, (title,alt)):
                    check(not any(label.startswith(t) or t.startswith(label) for t in titles))
                    titles.add(label)
                for i, (topic, head, text) in enumerate(notes):
                    check(topic not in self.FACTS and text and head and text not in sentences)
                    self.FACTS[topic] = name, i, text
                    sentences.add(text)
        for n, (key, site, group, words, route, topic, gesture, rate, voice, rename) in enumerate(
                data['requests'], 2701):
            check(re.fullmatch('[bq]'+str(n),key) and key not in self.TASKS)
            check(gesture in ('tap','primary','hold') and .8 <= rate <= 1.04 and voice in ('a','b'))
            check(type(rename) is bool and len(words.split()) >= 4)
            check(bool(route) == (group not in ('report','withdraw','other')))
            follows = next(reversed(self.TASKS)) if group in ('return','redirect','follow') else ''
            self.TASKS[key] = dict(site=site, group=group, words=words, route=route, topic=topic,
                                   gesture=gesture, rate=rate, voice=voice, rename=rename, follows=follows)
            if gesture == 'hold':
                self.HOLD.add(key)
            if gesture == 'primary':
                self.PRIMARY_FIRST.add(key)
            if key.startswith('q'):
                check(not topic and not follows and not rename)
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
                name, index, phrase = self.FACTS[topic]
                check(data['sites'][site]['pages'][name][2][index][::2] == [topic,phrase])
                self.FACT_KEY[key] = topic
                if group == 'retrieve':
                    check(route == [name,'fact'] and index==3 and name!='home')
                    self.BELOW.add(key)
                else:
                    check(start==0 and name=='home' and index<2 and route in ([],['fact']))
                    if route:
                        self.VISIBLE.add(key)
                    if group=='other':
                        self.OTHER.add(key)
            else:
                check(route[0] in order and route[0]!=order[start] and (route[0]=='home')==(group=='return'))
                check(route[1:] == (['end'] if group=='travel' else []))
                if key in data['relative']:
                    check(order.index(route[0])-start == data['relative'][key])
                if key in data['absolute']:
                    check(order.index(route[0]) == data['absolute'][key])
        tasks = list(self.TASKS.values())
        check(len({r['words'] for r in tasks}) == len(tasks) == 24)
        check(Counter(k[0] for k in self.TASKS) == dict(q=6,b=18))
        check(Counter(t['voice'] for t in tasks) == dict(a=12,b=12))
        check(sum(t['rename'] for t in tasks)==2 and len(self.BELOW)==4 and len(self.VISIBLE)==2)
        check(sum(not t['route'] for t in tasks)==4 and sum(bool(t['follows']) for t in tasks)==3)
        check(sum(len(t['words'].split())>=16 for t in tasks)>=6)
        for field in ('relative','absolute','unnamed','revision'):
            check(set(data[field]) <= self.TASKS.keys())

        check(data['roles'].keys()==self.TASKS.keys())
        for key, role in data['roles'].items():
            task = self.TASKS[key]
            route = task['route']
            if not route:
                check(role=='none')
            elif key.startswith('q'):
                check(role=='control')
            elif 'fact' in route:
                check(role in ('ask','show') and (role!='show' or key in self.BELOW))
            elif 'end' in route:
                check(role=='end')
            else:
                check(role in ('visit','self') and len(route)==1)
        check(Counter(data['roles'].values()) ==
              dict(visit=5,self=2,ask=4,show=2,control=5,end=2,none=4))
        for left,right in data['pairs']:
            a,b = self.fixture(left),self.fixture(right)
            check(data['roles'][left]=='self' and data['roles'][right]=='ask'
                  and b['route']==[*a['route'],'fact']
                  and all(a[k]==b[k] for k in ('site','gesture','voice','rate'))
                  and not a['follows'] and not b['follows']
                  and self.layout(left)==self.layout(right)
                  and self.build(left)[2]==self.build(right)[2])
        check({k for k,v in data['roles'].items() if v=='self'}=={a for a,_ in data['pairs']})

    def seed(self,key):
        # A matched role comparison starts with the same strip in a fresh profile.
        original = {right:left for left,right in self.data['pairs']}
        return super().seed(original.get(key,key))

    def configure(self,h):
        cases = super().configure(h)
        suite = self

        class Audited(h.Navigation):
            def sample_live(self):
                super().sample_live()
                r = self.record
                if (r and r.case.transitions and 'fact' not in r.case.transitions
                        and r.retired is None and not r.pending_answers
                        and getattr(self.host.session,'answer',None)):
                    r.pending_answers.append(r.now())

            def run(self, record, *, keep_context):
                row = super().run(record,keep_context=keep_context)
                if row.get('kind')!='scope':
                    key = record.case.key
                    # Apply before returning the verdict to the dependency gate.
                    row['base_ok'] = bool(row['ok'])
                    row['role'] = suite.data['roles'][key]
                    row['role_proof'] = role_proof(suite,key,row)
                    row['ok'] = row['base_ok'] and row['role_proof']
                return row

        h.Navigation = Audited
        return cases


def role_proof(suite,key,row):
    """Additional necessary conditions, never an alternative to the physical judge."""
    task = suite.fixture(key)
    role = suite.data['roles'][key]
    route = task['route']
    if row['route']!=route or len(row['execution_entries'])!=len(route):
        return False
    if role not in ('ask','show') and (row['answer_source'] or row['answer_samples']):
        return False
    if role=='none':
        return not any(row[p] for p in ('sent','checks','reviews','attempted','blocked'))
    if role=='control':
        return len(row['reviews'])==len(route) and all(ok for _,_,ok in row['reviews'])
    before, after = row['before'],row['after']
    target = 'home' if route[0]=='fact' else route[0]
    visit = target != before['key']
    if (after['key']!=target or row['observed_tabs']!=([target] if visit else [])
            or row['caption_path']!=row['observed_tabs']
            or before['order']!=after['order'] or before['tabs']!=after['tabs']
            or not row['identity_ok'] or not row['document_ok']
            or visit and before['documents']==after['documents']):
        return False
    if role in ('visit','self'):
        return bool(visit and not row['shifts'] and after['percent']==0
                    and row['sent']==['tab'] and row['first_matching_answer'] is None)
    if role=='end':
        return bool(visit and after['percent']==100 and after['last_visible']
                    and row['shifts'] and all(key==target for _,key,*_ in row['shifts']))

    page, _, sentence = suite.FACTS[task['topic']]
    # A correct-looking string alone cannot supply either evidence of
    # reaching the right document or evidence the user saw the answer.
    if not (page==target and row['answer_source'] and row['stable'] and row['returned_sentence']
            and row['first_matching_answer'] is not None and after['centre_hit'] and after['fact']
            and ' '.join(row['message'].split())==sentence and row['checks'] and len(row['checks'][-1]) >= 3
            and ' '.join((row['checks'][-1][2] or '').split())==sentence
            and any(p[0]==page and p[3] and p[4] and p[7]==after['documents']
                    for _,_,p in row['uia_changes'])):
        return False
    if visit:
        return bool(len(row['times'])==2 and row['times'][0]<=row['first_matching_answer']
                    and row['shifts'] and all(key==page for _,key,*_ in row['shifts']))
    return bool(before['fact'] and not row['sent'] and not row['shifts'])


def read(directory, suite, reservation, check, digest):
    summary = common.read(directory,suite,reservation,check,digest)
    if summary['probe']:
        return summary
    rows = [json.loads(line) for line in (directory/'receipts.jsonl').read_bytes().splitlines()]
    roles = {}
    for row in rows:
        key = row['key']
        role = suite.data['roles'][key]
        roles.setdefault(role,[]).append(row)
        if row.get('kind')=='dependency':
            continue
        check(row['role']==role and role_proof(suite,key,row)==row['role_proof'])
        check(row['ok']==bool(row['base_ok'] and row['role_proof'] and row.get('continued',True)))
    summary['roles'] = {role:review.distributions(records) for role,records in roles.items()}
    return summary


def inert(suite):
    """Check role rules against constructed receipts before any subject is involved."""
    for left,right in suite.data['pairs']:
        ask = suite.fixture(right)
        page,_,phrase = suite.FACTS[ask['topic']]
        before = dict(key='home',documents='old',tabs=['a','b'],order=['home',page])
        after = dict(before,key=page,documents='new',percent=0)
        only = dict(before=before,after=after,observed_tabs=[page],caption_path=[page],
                    identity_ok=True,document_ok=True,answer_source=False,answer_samples=[],
                    route=[page],execution_entries=[[2,'tab']],sent=['tab'],shifts=[],first_matching_answer=None)
        check(role_proof(suite,left,only) and not role_proof(suite,right,only))
        check(not role_proof(suite,left,dict(only,answer_source=True)))
        check(not role_proof(suite,left,dict(only,shifts=[[5,page,0,10,100]])))
        full = dict(only,after=dict(after,percent=60,centre_hit=True,fact=True),
                    route=[page,'fact'],execution_entries=[[2,'tab'],[4,'reveal']],
                    sent=['tab','reveal'],shifts=[[5,page,0,60,100]],times=[3,5],
                    answer_source=True,stable=True,returned_sentence=True,first_matching_answer=6,
                    message=phrase, checks=[['tab',True,''],['find',True,phrase]],
                    uia_changes=[[4,5,[page,60,800,True,True,[],[],'new']]])
        check(role_proof(suite,right,full) and not role_proof(suite,left,full))
        for bad in (dict(stable=False),dict(message='other'),dict(first_matching_answer=1),
                    dict(uia_changes=[]),dict(after=dict(full['after'],centre_hit=False)),
                    dict(after=dict(full['after'],documents='unrelated')),
                    dict(shifts=[[5,'home',0,60,100]]),dict(caption_path=['wrong',page])):
            check(not role_proof(suite,right,dict(full,**bad)))
        check(role_proof(suite,right,json.loads(json.dumps(full))))


def main(args):
    check(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode and args)
    if args==['--reserve']:
        check(Path(sys.executable).resolve()==base.sound.DEV and not (HERE/'deck.json').exists())
        suite = Study(PRIVATE)
        inert(suite)
        for key in suite.TASKS:
            if key.startswith('b'):
                suite.build(key)
        write(PRIVATE/SEAL,sources(PRIVATE))
        print('Drift',len(suite.TASKS),digest(PRIVATE/SEAL),digest(PRIVATE/'deck.json'))
        return
    with patch.object(common,'version',version), patch.object(bank,'BANK',HERE/'audio.json'), \
            patch.object(ripple,'verify',verify), patch.object(base,'__file__',__file__), \
            patch.object(base,'inventory',common.inventory), patch.object(base,'verify',verify), \
            patch.object(base,'run',common.run), patch.object(base.audit,'read',read):
        if args[0]=='--prepare':
            check(len(args)==2)
            return ripple.main(args)
        check(args[0] in ('--check','--audit','--probe','--subject','--trial'))
        return base.main(args)


if __name__ == '__main__':
    main(sys.argv[1:])
