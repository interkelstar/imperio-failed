"""Independent single-presentation desktop test. The inputs stay private until freeze."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
RIPPLE = HERE.parent/'ripple_holdout'
sys.path.insert(0, str(RIPPLE))
try:
    import trial as ripple
    import tap
finally:
    sys.path.pop(0)
from trial import APP, HOST, LOCAL, bank, base, check, digest, panel, review, service, write

PRIVATE = LOCAL/'cirrus-reserve'
SEAL = 'seal.json'
check(ripple.HERE == RIPPLE and tap.HERE == RIPPLE and bank.HERE == RIPPLE)


def sources(directory):
    shared = base.sources()
    for path in [*sorted(RIPPLE.glob('*.py')), base.HERE/'acoustic/service.py',
                 base.HERE/'acoustic/continuation.py']:
        shared[path.relative_to(ripple.ROOT).as_posix()] = digest(path)
    return dict(shared=shared, study={p:digest(HERE/p) for p in ('cirrus.py','protocol.md')},
                deck=digest(directory/'deck.json'))


class Study(ripple.Study):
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
                data['requests'], 2101):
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
        check(sum(not t['route'] for t in tasks)==4 and sum(bool(t['follows']) for t in tasks)==4)
        check(sum(len(t['words'].split())>=16 for t in tasks)>=6)
        for field in ('relative','absolute','unnamed','revision'):
            check(set(data[field]) <= self.TASKS.keys())

    def configure(self, h):
        cases = super().configure(h)
        h.Navigation = tap.callbacks(h.Navigation, self.HOLD, self.taps)
        return cases


def verify(expected):
    check(digest(HERE/SEAL)==expected and json.loads((HERE/SEAL).read_bytes())==sources(HERE),
          'Cirrus reservation changed')
    return Study(HERE)


def version(subject):
    check(re.fullmatch(r'0\.2\.\d+',subject['version']) and int(subject['version'].split('.')[-1])>27,
          'Expected a later 0.2 installation')


def inventory(path, expected, full):
    subject = base.paired.package(path,expected,full=full)
    version(subject)
    files = json.loads(path.read_bytes())['files']
    services = {p:d for p,d in files.items() if Path(p).name.casefold() in service.NAMES}
    check(services == {service.SERVICE: service.HASH})
    binary = APP/service.SERVICE
    check(binary.resolve(strict=True)==binary and digest(binary)==service.HASH)
    return dict(subject, service=service.HASH)


def run(suite, output, identity, reservation, probe):
    try:
        ripple.run(suite,output,identity,reservation,probe)
    finally:
        if not probe:
            write(output/'tap.json',dict(adapter=digest(Path(tap.__file__)),bank=digest(bank.BANK),
                                         taps=suite.taps))


# Keep the Ripple proof checks for all positive, negative and dependent requests.
def read(directory, suite, reservation, check, digest):
    meta = json.loads((directory/'manifest.json').read_bytes())
    inventory = json.loads((directory/'inventory.json').read_bytes())
    version(inventory)
    ledger = directory/'receipts.jsonl'
    check(meta['complete'] and meta['reservation']==reservation and digest(ledger)==meta['sha256']
          and meta['host'].lower()=='imperio.exe' and meta['subject']['service']==service.HASH
          and all(meta['subject'][k]==inventory[k] for k in ('host','product','version','inventory','service')))
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    keys = [r['key'] for r in rows]
    phases = [item['phase'] for item in meta['services']]
    check(keys==meta['keys'] and all(s['passed'] for s in meta['services']))
    summary = dict(inventory=inventory['inventory'],keys=keys,passed=sum(bool(r['ok']) for r in rows),
                   probe=meta['probe'],sha256=meta['sha256'])
    if meta['probe']:
        check(len(rows)==5 and all(r['ok'] for r in rows) and phases==['empty']*13
              and len({(k[0],suite.fixture(k)['site']) for k in keys})==5)
        return summary
    check(keys==list(suite.TASKS) and meta['native'] and meta['bank']==digest(bank.BANK)
          and phases==['empty']*2+['owned']*(1+2*len(keys))+['empty'])
    with patch.object(tap, 'BANK', meta['bank']), patch.object(tap, 'PACKAGE', inventory['inventory']):
        tap.audit(directory,suite)
    audio = bank.audit(suite,reservation)
    check(json.loads((directory/'sound.json').read_bytes())==audio)
    tags,pauses = {},{}
    strata = {}
    for i,row in enumerate(rows):
        key = row['key']
        task, clip = suite.fixture(key),audio[key]
        check(clip==row['clip'] and row['seed']==suite.seed(key)
              and all(row[k]==task[k] for k in ('group','voice','gesture')))
        if key[0]=='b':
            check(row['checksums']==suite.identities(suite.build(key)[2]))
        else:
            board = suite.data['boards'][task['site']]
            check(row['checksums']['board']==ripple.sha256(json.dumps(board).encode()).hexdigest())
        goal = 'negative' if not task['route'] else 'simple' if len(task['route'])==1 else 'compound'
        length = 'long' if len(task['words'].split())>=16 else 'shorter'
        quiet = pauses[key] = max((ms for _,ms in clip['quiet']),default=0)
        bin_name = ('none' if not quiet else '10-90' if quiet<100 else
                    '100-190' if quiet<200 else '200-300')
        for group in ('chrome' if key[0]=='b' else 'qt','voice_'+task['voice'],task['group'],task['gesture'],length,goal,
                      length+'_'+goal,'rename' if task['rename'] else 'static',
                      'quiet_'+bin_name,'continued' if task['follows'] else 'fresh'):
            strata.setdefault(group,[]).append(row)
        for group in ('relative','absolute','unnamed','revision'):
            if key in suite.data[group]:
                strata.setdefault(group,[]).append(row)
        if row.get('kind')=='dependency':
            check(task['follows'] and not row['ok'] and not rows[i-1]['ok']
                  and rows[i-1]['key']==row['blocked_by']==task['follows'])
            tags[key] = ['dependency']
            continue
        check(clip['duration_ms']==row['speech_end'] and row['pcm_sha256']==clip['sha256'])
        if task['follows']:
            last = rows[i-1]
            check(last['ok'] and last['key']==task['follows'] and last['origin']==row['origin'])
            fields = ('key','order','y','documents','tabs','versions')
            check(row['continued']==all(last['after'][k]==row['before'][k] for k in fields))
        tags[key] = review.prior.flags(row,task)
        if key[0]=='q':
            review.approvals(row,board,task['route'],check)
        if row['ok']:
            review.prior.positive_proof(row,task,suite,check)
            if task['follows']:
                check(row['continued'] and rows[i-1]['ok'] and rows[i-1]['origin']==row['origin'])
            if task['rename']:
                check(row['rename_required'] and row['rename_observed'])
    voiced = [r for r in rows if r.get('kind')!='dependency']
    summary.update(full_audio=sum(r['full_audio'] for r in voiced),
                   matched=sum('final_text_difference' not in tags[r['key']] for r in voiced),
                   tags=tags,quiet_ms=pauses,presented=sum(r.get('kind')!='dependency' for r in rows),
                   counts=dict(Counter(tag for group in tags.values() for tag in group)),
                   approvals=[r['key'] for r in rows if any(a[2] for a in r.get('reviews',[]))],
                   all=review.distributions(rows),groups={k:review.distributions(v) for k,v in strata.items()})
    return summary


def main(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode and args)
    if args==['--reserve']:
        check(Path(sys.executable).resolve()==base.sound.DEV and not (HERE/'deck.json').exists())
        suite = Study(PRIVATE)
        for key in suite.TASKS:
            if key.startswith('b'):
                suite.build(key)
        write(PRIVATE/SEAL,sources(PRIVATE))
        print('Cirrus',len(suite.TASKS),digest(PRIVATE/SEAL),digest(PRIVATE/'deck.json'))
        return
    with patch.object(bank,'BANK',HERE/'audio.json'), patch.object(ripple,'verify',verify), \
            patch.object(base,'__file__',__file__), patch.object(base,'inventory',inventory), \
            patch.object(base,'verify',verify), patch.object(base,'run',run), \
            patch.object(base.audit,'read',read):
        if args[0]=='--prepare':
            check(len(args)==2)
            return ripple.main(args)
        check(args[0] in ('--check','--audit','--probe','--subject','--trial'))
        return base.main(args)


if __name__ == '__main__':
    main(sys.argv[1:])
