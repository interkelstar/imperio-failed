"""Pair the original Folio PCM on installed .34 against the recorded .33 run."""
import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from threading import local
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
PAIR33 = 'd4b1a9b5d6e5d9ea0e8fb62f8bc220602064ab15b408a4e1e60fb671768e9ffa'
ARCHIVE = '253b15e4086b5b3e98861bdbd923702cb1b2237f638e44ac59a39770a2ffa795'
RESULT = 'fff1645c7d1ed45df57293e4b4d4c76a5fbfedb8089351c179ecc6de7be47e9c'
VERSION = '0.2.34'


def adapter():
    path = HERE/'pair33.py'
    if path.resolve(strict=True)!=path or sha256(path.read_bytes()).hexdigest()!=PAIR33:
        raise RuntimeError('Unexpected Folio adapter')
    spec = importlib.util.spec_from_file_location('folio33',path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.check(m.HERE==HERE and m.VERSION=='0.2.33')
    return m


p = adapter()
f,check = p.f,p.check
BASE = f.LOCAL/'folio-1798534516311030400'
OLD = (f.LOCAL/'delivery/release-53we1y34/installed.json',
       'b7ab2cf8d23ef4ed8fddcd00cfd9fac3316ee71d2b3aa3356808038a240377bd',
       'd686acb9485e01077a74772030eaf66642351b95')


def frozen(deck,full):
    p.pinned(BASE/'manifest.json',ARCHIVE)
    p.pinned(BASE/'paired33.json',RESULT)
    if full:
        # Also authenticate and unpack both previous PCM banks, verifying the
        # old decisions and service records without exercising any runtime.
        p.paired(OLD,deck,p.baseline(deck),BASE)
    rows,receipt = p.data(BASE)
    check(receipt['manifest']==ARCHIVE and receipt['inventory']==OLD[1])
    check([r['key'] for r in rows]==list(deck) and sum(r['frames'] for r in rows)==971)
    return rows,receipt


def identity(*fields):
    return sha256(json.dumps(fields,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


class Calls:
    """Observe ask and reservation without polling current or touching the lease."""
    def __init__(self,engine):
        self.engine,self.original,self.route = engine,engine.ask,engine._route
        self.local,self.latest,self.events = local(),None,[]

    def reserve(self,slot,formatted,limit):
        physical = self.route(slot,formatted,limit)
        # _route runs under the engine's original lease. Track each new
        # reservation, including one that supersedes a returning caller.
        event = getattr(self.local,'event',None)
        self.latest = event
        if event is not None:
            event.update(routed=self.log.ms(),physical=physical,budget=limit)
        return physical

    def ask(self,prompt,*args,**kwargs):
        caller = sys._getframe(1).f_code.co_name
        event = dict(start=self.log.ms(),caller=caller,slot=kwargs.get('slot',0),
                     limit=args[0] if args else kwargs.get('limit',96))
        self.local.event = event
        try:
            reply = self.original(prompt,*args,**kwargs)
        except BaseException as exc:
            event['error'] = type(exc).__name__
            raise
        else:
            return reply
        finally:
            event['end'] = self.log.ms()
            # The worker clears usage before routing, then assigns a new
            # immutable-by-convention dict at the terminal frame. Keep numbers
            # only when no subsequent reservation has intervened.
            usage = self.engine.usage
            if self.latest is event and 'error' not in event:
                event['metrics'] = {k:v for k,v in usage.items() if type(v) in (float,int)
                                    and k in ('prompt_n','predicted_n','cache_n','prompt_ms','predicted_ms')}
            if 'error' not in event:
                event['answer'] = identity(reply)
            event['request'] = identity(prompt,event['slot'],event['limit'],kwargs.get('grammar'),
                kwargs.get('prefix',''),kwargs.get('stop'),kwargs.get('attribution',False),
                kwargs.get('withdrawal',False),kwargs.get('on_token') is not None)
            self.events.append(event)
            del self.local.event


def observe(present):
    wrapped = p.observe(present)
    def session(*args):
        engine = args[4]
        calls = Calls(engine)
        measured = f.h.measured
        def capture(base,log):
            calls.log = log
            return measured(base,log)
        with (patch.object(f.h,'measured',capture),patch.object(engine,'ask',calls.ask),
              patch.object(engine,'_route',calls.reserve)):
            result = wrapped(*args)
        result['model'] = sorted(calls.events,key=lambda x:x['start'])
        return result
    return session


def spans(row):
    counts = Counter()
    events = {}
    for event in sorted(row['stages'],key=lambda x:x['start']):
        name = event['name']
        counts[name] += 1
        check(0<=event['start']<=event['end'])
        events[f'{name}/{counts[name]}'] = event
    return events


def label(event):
    if event is not None:
        return {k:v for k,v in event.items() if k not in ('start','end')}


def duration(event):
    if event is not None:
        return event['end']-event['start']


def paired_stages(a,b):
    left,right = spans(a),spans(b)
    def final(events):
        return [label(e) for e in events.values() if e['name'] not in ('plan','indirect')]
    changes = []
    for key in dict.fromkeys([*left,*right]):
        x,y = left.get(key),right.get(key)
        changes.append(dict(stage=key,old=label(x),new=label(y),old_ms=duration(x),new_ms=duration(y),
                            delta_ms=duration(y)-duration(x) if label(x)==label(y) else None))
    return dict(checks_equal=final(left)==final(right),stages=changes)


def detail(row):
    events = spans(row)
    requests = []
    for event in row['model']:
        start,end = event['start'],event['end']
        check(0<=start<=end and ('error' in event)!=('answer' in event))
        if 'physical' in event:
            check(start<=event['routed']<=end and event['budget']==event['limit'])
        else:
            check('error' in event)
        enclosing = [k for k,e in events.items() if e['start']<=start<=end<=e['end']]
        # Choose the narrowest bracket. In particular choose() can be nested
        # in ground(). Never add both wall times to estimate model work.
        which = min(enclosing,key=lambda k:duration(events[k]),default=None)
        requests.append(dict(event,ms=end-start,stage=which,
                             overlaps_release=start<=row['release']<end))
    check(requests and requests==sorted(requests,key=lambda x:x['start']))
    return requests


def calls_summary(calls):
    def stats(part):
        ok = [c for c in part if 'answer' in c]
        interrupted = [c for c in part if c.get('error')=='InterruptedError']
        return dict(n=len(part),complete=len(ok),routed=sum('physical' in c for c in part),
                    interrupted=len(interrupted),other_errors=len(part)-len(ok)-len(interrupted),
                    one_token_budget=sum(c.get('budget')==1 for c in part),
                    completed_ms=f.ref.times(c['ms'] for c in ok),
                    interrupted_ms=f.ref.times(c['ms'] for c in interrupted),
                    predicted=f.ref.times(c.get('metrics',{}).get('predicted_n') for c in ok))
    return dict(overall=stats(calls),by_caller={name:stats([c for c in calls if c['caller']==name])
                for name in sorted({c['caller'] for c in calls})})


def matched(subset):
    # Avoid credit for shorter chains, changed values or omitted repeats.
    # Report nested stage times separately, never sum unlike stage names.
    by_name = {}
    for pair in subset:
        names = {s['stage'].split('/')[0] for s in pair['stages']}
        for name in sorted(names):
            events = [s for s in pair['stages'] if s['stage'].startswith(name+'/')]
            if not all(s['delta_ms'] is not None for s in events):
                continue
            entry = by_name.setdefault(name,[])
            entry.append((pair['key'],sum(s['old_ms'] for s in events),sum(s['new_ms'] for s in events)))
    return {name:dict(keys=[k for k,a,b in values],old=f.ref.times(a for k,a,b in values),
                      new=f.ref.times(b for k,a,b in values),delta=f.ref.times(b-a for k,a,b in values))
            for name,values in by_name.items()}


def compare(deck,old,new,*,models=True):
    result = p.compare(deck,old,new)
    for pair,a,b in zip(result['pairs'],old,new,strict=True):
        pair.update(old_gate=p.gate(a),**paired_stages(a,b))
        if models:
            pair['model'] = detail(b)
    for key,group in result['groups'].items():
        subset = [r for r in result['pairs'] if key=='all' or (r['kind']=='fact')==(key=='questions')]
        check(group['n']==len(subset))
        group['old_offers'] = {name:sum(r['old_gate'][name] for r in subset)
                               for name in group['new_offers']}
        group['changed_checks'] = [r['key'] for r in subset if not r['checks_equal']]
        group['changed_final'] = [r['key'] for r in subset if any(
            r['old'][name]!=r['new'][name] for name in ('plan','attempted','targets','reason'))]
        group['matched_ms'] = matched(subset)
        if models:
            group['model'] = calls_summary([c for r in subset for c in r['model']])
    return result


def replay(target,deck,original,folder):
    rows,receipt = original
    old_stamp,old_audit = f.stamp,f.audit

    def stamp():
        return dict(old_stamp(),baseline=ARCHIVE,replay=p.AUDIO,pair33=PAIR33,paired33=RESULT,
                    replay34=f.panel.digest(HERE/'replay34.py'),protocol34=f.panel.digest(HERE/'protocol34.md'))

    def audit(where,deck):
        where = where.resolve(strict=True)
        check(where not in (p.BASE,BASE))
        old_audit(where,deck)
        new,record = p.data(where)
        result = dict(compare(deck,rows,new),old=receipt,new=record)
        dest = where/'paired34.json'
        if folder is None:
            f.h.write(dest,result)
        check(json.loads(dest.read_bytes())==result)
        group = result['groups']['all']
        print('Paired .33 to .34',f.panel.digest(dest),group['new'])
        print('Checks',group['changed_checks'],'final',group['changed_final'])
        print('Offers',group['old_offers'],group['new_offers'])
        print('Model',group['model']['overall'])
        print('Hits',group['changes']['paragraph'],group['ms']['hit_after_end_ms'])

    with ExitStack() as stack:
        stack.enter_context(patch.object(p,'VERSION',VERSION))
        values = p.candidate(*target)
        check(all(values[k]!=v for k,v in zip(('INV','INSTALL','SOURCE'),OLD,strict=True)))
        for name,value in dict(values,stamp=stamp,render=p.bank,audit=audit).items():
            stack.enter_context(patch.object(f,name,value))
        stack.enter_context(patch.object(f.read,'present',observe(f.read.present)))
        if folder is None:
            f.trial(deck)
        else:
            audit(folder,deck)


def inert(deck,rows):
    same = compare(deck,rows,rows,models=False)['groups']['all']
    check(same['old']==same['new'] and same['old_offers']==same['new_offers'])
    check(same['old_offers']['attempts']==104 and same['old_offers']['revision']==57
          and same['old']['counts']['published']==47 and not same['old']['counts']['stale'])
    check(not same['changed_checks'] and not same['changed_final'])
    check(all(s['delta']['maximum']==0 for s in same['matched_ms'].values()))
    a = dict(name='choose',start=1,end=2,index=3)
    b = dict(a,index=1)
    for unequal in ([a,b],[b]):
        trial = paired_stages(dict(stages=[a]),dict(stages=unequal))
        check(not trial['checks_equal'] and not matched([dict(key='invalid',**trial)]))
    check(all(not x['lost'] and not x['gained'] and (not x['delta']['n']
          or x['delta']['median']==x['delta']['maximum']==0) for x in same['ms'].values()))
    class Double:
        usage = {}
        def _route(self,slot,formatted,limit):
            return 5
        def ask(self,prompt,limit,*,slot,current):
            if not current():
                raise InterruptedError
            self.usage = {}
            self._route(slot,prompt,limit)
            if not current():
                raise InterruptedError
            self.usage = dict(predicted_n=1,unexpected='discard')
            return 'A'
    e = Double()
    sensor = Calls(e)
    sensor.log = SimpleNamespace(ms=iter(range(1,10)).__next__)
    with patch.object(e,'ask',sensor.ask),patch.object(e,'_route',sensor.reserve):
        for values in ((False,),(True,False),(True,True)):
            try:
                reply = e.ask('synthetic',1,slot=1,current=iter(values).__next__)
            except InterruptedError:
                check(not values[-1])
            else:
                check(values[-1] and reply=='A')
    stages = [dict(name='ground',start=0,end=10),dict(name='choose',start=6,end=9)]
    calls = detail(dict(model=sensor.events,stages=stages,release=4))
    check(calls[-1]['metrics']==dict(predicted_n=1) and calls[-1]['stage']=='choose/1')
    stats = calls_summary(calls)['overall']
    check(stats['complete']==1 and stats['interrupted']==stats['routed']==2)
    check({'desk_session','desk_resident','psutil','torch','onnxruntime','PySide6',
           'comtypes','piper','sounddevice'}.isdisjoint(sys.modules))
    print('Inert .33 record, agreement, nested timing and cancellation checks passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--run',action='store_true')
    mode.add_argument('--audit',type=Path)
    parser.add_argument('--target',nargs=3,metavar=('RECEIPT','SHA256','SOURCE'))
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    check(args.check==(args.target is None))
    deck = f.load()
    original = frozen(deck,not args.check)
    if args.check:
        return inert(deck,original[0])
    path,pin,source = args.target
    replay((path,pin.lower(),source.lower()),deck,original,args.audit)


if __name__=='__main__':
    main()
