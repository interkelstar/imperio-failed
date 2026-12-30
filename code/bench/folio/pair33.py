"""Replay the frozen Folio clips against a separately verified installation.

--check is strictly archival and inert. --run and --audit FOLDER both take
--target RECEIPT RECEIPT_SHA256 SOURCE_COMMIT. Run only from the installed
interpreter with -I -B -X utf8 for --run. No synthesis or real dispatch.
Only .33 has an offer sensor. A rejected offer is never a publication.
Early means before unpadded PCM end and before release. Count a revision
conflict at the store by comparing the live and proposed revision numbers.
For rejected offers report stable, isolated revision differences separately
from overlapping and multiple vetoes. Preserve raw timing brackets. Delays
are in ms, paired differences are new minus old only for shared endpoints.
The benchmark still denies all requests and observes no visible effect.
"""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/'.local/folio-1798532698443211700'
ARCHIVE = '853fbf8fffc32a5e5cd454728971b9eabcf9f646abbee38fe27cfb04cb8b83b3'
AUDIO = '3f43ec932a3deba43bc1dd5b89deab8c98b29e53cce80ebbfcef1dfca9c53392'
ADAPTER = 'e71f0bac75a5fdd2599cc593f108301e769899018c96e7573317ab4d70640ca5'
VERSION = '0.2.33'


def pinned(path,want):
    data = path.read_bytes()
    if path.resolve(strict=True)!=path or sha256(data).hexdigest()!=want:
        raise RuntimeError('Archive pin failed for '+path.name)
    return data


def adapter():
    path = HERE/'run.py'
    pinned(path,ADAPTER)
    spec = importlib.util.spec_from_file_location('folio32',path)
    f = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f)
    f.check(f.HERE==HERE and f.LOCAL==BASE.parent and f.stamp()['adapter']==ADAPTER)
    sys.addaudithook(f.h.offline)
    return f


f = adapter()
check = f.check


def bank(deck,folder):
    raw = pinned(BASE/'audio.json',AUDIO)
    waves,clips = f.panel.unpack(deck,json.loads(raw))
    check(folder.parent==f.LOCAL and folder!=BASE)
    with (folder/'audio.json').open('xb') as out:
        out.write(raw)
    return waves,clips


def snapshot(s):
    # The producer's original RLock, scheduling and validity checks are
    # untouched. Never hold a second lock across a speech or draft store.
    return s.speech,s.epoch,s.released.is_set(),s.done.is_set()


def offer_records(log,history):
    rows = []
    n = 0

    def state(sample):
        speech,epoch,released,done = sample
        return dict(revision=speech.revision,epoch=epoch,released=released,done=done)

    for t,p,before,ok,after,end in history:
        check(type(ok) is bool)
        if ok:
            check(log.proposals[n][1] is p and t<=log.proposals[n][0]<=end)
        rows.append(dict(start=t,end=end,revision=p.source.revision,key=list(p.source.key),
                         words=p.source.words,chain=p.source.chain,sealed=p.source.sealed,
                         complete=p.complete,indirect=p.indirect,ops=[o.op for o in p.orders],
                         before=state(before),after=state(after),accepted=ok,store=n if ok else None))
        n += ok
    check(n==len(log.proposals),'A draft store did not pass the observed gate')
    return rows


def instrument(measured,history):
    def wrapper(base,log):
        class Observed(measured(base,log)):
            def _offer_draft(self,proposal):
                t = log.ms()
                start = snapshot(self)
                result = super()._offer_draft(proposal)
                end = snapshot(self)
                history.append((t,proposal,start,result,end,log.ms()))
                return result
        history.log = log
        return Observed
    return wrapper


class History(list):
    pass


def observe(present):
    def session(*args):
        check(hasattr(args[0].Session,'_offer_draft'))
        h = History()
        with patch.object(f.h,'measured',instrument(f.h.measured,h)):
            result = present(*args)
        result['offers'] = offer_records(h.log,h)
        return result
    return session


def active(p):
    return any(op not in ('wait','stop') for op in p['ops'])


def early(p,end):
    return p['ms']<end and not p['released']


def rejection(p):
    # An unambiguous conflict needs unchanged bracketing snapshots.
    # Do not apportion racing or multiple explanations to revision.
    b,a = p['before'],p['after']
    if b!=a:
        return 'overlap'
    reasons = []
    if b['done']:
        reasons.append('done')
    if b['epoch']!=p['key'][0]:
        reasons.append('epoch')
    if p['key'][4]:
        reasons.append('lost_guard')
    if b['released'] and not p['sealed']:
        reasons.append('released')
    if b['revision']!=p['revision']:
        reasons.append('revision')
    if len(reasons)==1:
        return reasons[0]
    return 'multiple' if reasons else 'unexplained'


def metrics(row,d):
    result = f.outcome(d,row)
    speech,drafts,end = row['speech'],row['proposals'],row['duration']
    by_revision = {}
    for value in speech:
        s = value['value']
        identity = value['key'],s['words'],s['chain'],s['sealed']
        check(by_revision.setdefault(s['revision'],identity)==identity)
    for p in drafts+row.get('offers',[]):
        check(by_revision[p['revision']]==(p['key'],p['words'],p['chain'],p['sealed']))
    for p in drafts:
        check(p['exact']==(p['current'] and p['revision']==p['live_revision']))
        check(not p['current'] or p['key']==by_revision[p['live_revision']][0])

    def exact_active(p):
        return p['exact'] and active(p) and not p['indirect'] and not p['key'][4]

    def read_route(p):
        # A reading-shaped proposal is a timing proxy only. In this task
        # even a Wait can lead to successful retrieval through passive checks.
        return exact_active(p) and p['ops'][:1] in (['find'],['read'])

    def total(pred):
        return sum(pred(p) for p in drafts)

    def first(pred):
        return next((p['ms'] for p in drafts if pred(p)),None)

    def before(p):
        return early(p,end)

    def conflict(p):
        return p['revision']!=p['live_revision']

    counts = dict(speech=len(speech),published=len(drafts),
                  complete=total(lambda p:p['complete']),active=total(active),
                  stale=total(lambda p:not p['exact']),revision_conflict=total(conflict),
                  stale_active=total(lambda p:not p['exact'] and active(p)),
                  same_key_conflict=total(lambda p:conflict(p) and p['current']),
                  ineligible_store=total(lambda p:not p['exact'] or (p['released'] and not p['sealed'])),
                  early=total(before),early_active=total(lambda p:before(p) and active(p)),
                  early_stale=total(lambda p:before(p) and not p['exact']),
                  early_revision_conflict=total(lambda p:before(p) and conflict(p)),
                  early_exact=total(lambda p:before(p) and p['exact']),
                  early_exact_active=total(lambda p:before(p) and exact_active(p)),
                  early_exact_complete=total(lambda p:before(p) and p['exact'] and p['complete']),
                  early_read=total(lambda p:before(p) and read_route(p)),
                  early_full_read=total(lambda p:before(p) and read_route(p) and p['complete']),
                  plan_interrupts=sum(x['name']=='plan' and x.get('error')=='InterruptedError'
                                      for x in row['stages']))
    flags = {n:bool(result[n]) for n in ('paragraph','strict_hit','strict_abstain','rival',
                                        'other','exact_asr','guard_lost')}
    flags.update(attempt=bool(row['blocked']),ready=result['ready_ms'] is not None,
                 early_candidate=any(c['ms']<end for c in row['blocked']),
                 wrong_candidate=bool(row['blocked']) and not result['paragraph'])
    timings = {k:result[k] for k in ('age_ms','lag_ms','first_ms','ready_ms','sealed_ms',
                                     'hit_ms','hit_after_end_ms','terminal_after_end_ms')}
    timings.update(release_ms=row['release'],flushed_ms=row['flushed'],terminal_ms=row['ended'],
                   first_text_ms=speech[0]['ms'] if speech else None,
                   first_wire_ms=next((x['ms'] for x in row['wire'] if x['size']>0 and x['text']),None),
                   first_formed_ms=next((x['ms'] for x in speech if x['value']['formed']),None),
                   first_published_ms=first(lambda p:True),
                   first_exact_ms=first(lambda p:p['exact']),
                   first_active_ms=first(active),first_exact_active_ms=first(exact_active),
                   first_exact_complete_ms=first(lambda p:p['exact'] and p['complete']),
                   first_early_read_ms=first(lambda p:before(p) and read_route(p)),
                   first_conflict_ms=first(conflict))
    def diff(a,b):
        return None if a is None or b is None else a-b
    for point in ('release','flushed','sealed','ready','first','first_published','first_exact_active'):
        timings[point+'_after_end_ms'] = diff(timings[point+'_ms'],end)
    for a,b in (('hit','release'),('hit','ready'),('ready','sealed'),('ready','release'),
                ('terminal','release'),('terminal','ready')):
        timings[a+'_after_'+b+'_ms'] = diff(timings[a+'_ms'],timings[b+'_ms'])
    for name in ('plan','indirect','passive_request','requests_evidence','research_scope',
                 'source_permits','ground','choose','line_permits','inquiry_conflict'):
        stages = [x for x in row['stages'] if x['name']==name]
        timings[name+'_total_ms'] = sum(x['end']-x['start'] for x in stages) if stages else None
    return dict(counts=counts,flags=flags,timings=timings,plan=result['proposal'],
                attempted=result['operations'],targets=result['candidates'],reason=result['reason'])


def gate(row):
    events = row['offers']
    stores = row['proposals']
    denied = [p for p in events if not p['accepted']]
    accepted = [p for p in events if p['accepted']]
    check([p['store'] for p in accepted]==list(range(len(stores))))
    check(all(0<=p['start']<=p['end'] for p in events)
          and all(a['end']<=b['start'] for a,b in zip(events,events[1:])))
    for p,s in zip(accepted,stores,strict=True):
        check(p['start']<=s['ms']<=p['end'] and
              all(p[n]==s[n] for n in ('ops','key','words','chain','revision','sealed','complete','indirect')))
    check(all(p['store'] is None for p in denied))
    reasons = {name:sum(rejection(p)==name for p in denied) for name in
               ('revision','epoch','lost_guard','released','done','overlap','multiple','unexplained')}
    check(sum(reasons.values())==len(denied))
    def early_offer(p):
        return p['start']<row['duration'] and not p['before']['released']
    return dict(attempts=len(events),accepted=len(accepted),closed=len(denied),
                early=sum(early_offer(p) for p in events),
                early_closed=sum(early_offer(p) for p in denied),
                early_closed_revision=sum(early_offer(p) and rejection(p)=='revision' for p in denied),
                early_active_closed=sum(early_offer(p) and active(p) for p in denied),
                complete_closed=sum(p['complete'] for p in denied),
                active_closed=sum(active(p) for p in denied),
                stable_revision_any=sum(p['revision']!=p['before']['revision']==p['after']['revision']
                                        for p in denied),**reasons)


def aggregate(pairs,sensor):
    def totals(rows):
        return {k:sum(r[k] for r in rows) for k in rows[0]}
    old,new = ([p[side] for p in pairs] for side in ('old','new'))
    def changed(field,pred):
        return [p['key'] for p in pairs if pred(p['old']['flags'][field],p['new']['flags'][field])]
    diffs = {k:dict(lost=changed(k,lambda x,y:x and not y),
                    gained=changed(k,lambda x,y:y and not x)) for k in old[0]['flags']}
    times = {}
    for key in old[0]['timings']:
        x,y = ([r['timings'][key] for r in seq] for seq in (old,new))
        delta = [b-a for a,b in zip(x,y) if a is not None and b is not None]
        times[key] = dict(old=f.ref.times(x),new=f.ref.times(y),delta=f.ref.times(delta),
                          faster=sum(t<0 for t in delta),
                          lost=[p['key'] for p,a,b in zip(pairs,x,y) if a is not None and b is None],
                          gained=[p['key'] for p,a,b in zip(pairs,x,y) if a is None and b is not None])
    def counts(rows):
        return {k:totals([r[k] for r in rows]) for k in ('counts','flags')}
    return dict(n=len(pairs),old=counts(old),new=counts(new),changes=diffs,ms=times,
                old_offers=None,new_offers=totals([p['gate'] for p in pairs]) if sensor else None)


def compare(deck,old,new,*,sensor=True):
    pairs = []
    def wire(row):
        return [{k:v for k,v in x.items() if k not in ('ms','start')} for x in row['wire']]
    for (key,d),a,b in zip(deck.items(),old,new,strict=True):
        check(a['key']==b['key']==key and all(a[k]==b[k] for k in
              ('scene','frames','samples','decoded','decoded_sha','duration')))
        pairs.append(dict(key=key,kind=d['kind'],sha256=a['decoded_sha'],duration=a['duration'],
                          wire_difference=wire(a)!=wire(b),
                          speech_difference=[x['value'] for x in a['speech']]!=[x['value'] for x in b['speech']],
                          final_difference=f.outcome(d,a)['words']!=f.outcome(d,b)['words'],
                          old=metrics(a,d),new=metrics(b,d),gate=gate(b) if sensor else None))
    groups = dict(all=pairs,questions=[p for p in pairs if p['kind']=='fact'],
                  controls=[p for p in pairs if p['kind']!='fact'])
    return dict(groups={k:aggregate(g,sensor) for k,g in groups.items()},pairs=pairs)


def data(folder):
    path = folder/'manifest.json'
    meta = json.loads(path.read_bytes())
    check(meta['files']['audio.json']==AUDIO)
    def rows(name):
        return list(map(json.loads,pinned(folder/name,meta['files'][name]).splitlines()))
    resources = rows('resources.jsonl')
    return rows('rows.jsonl'),dict(manifest=f.panel.digest(path),backend=meta['backend'],
        inventory=meta['installed']['inventory'],startup_ms=next(
            r['elapsed'] for r in resources if r['event']=='startup_end'),
        min_ram_mib=min(r['available'] for r in resources),
        min_commit_mib=min(r['headroom'] for r in resources),
        max_private_mib=max(sum(v['private'] for v in r.get('usage',{}).values()) for r in resources),
        samples=resources[-1]['samples'],forget_ms=f.ref.times(
            r['elapsed'] for r in resources if r['event']=='forget_end'))


def baseline(deck):
    pinned(BASE/'manifest.json',ARCHIVE)
    f.audit(BASE,deck)
    rows,receipt = data(BASE)
    check(receipt['manifest']==ARCHIVE and len(rows)==12 and sum(r['frames'] for r in rows)==971)
    return rows,receipt


def candidate(receipt,pin,source):
    path = Path(receipt).resolve(strict=True)
    check(path.name=='installed.json' and path.parent.parent==f.LOCAL/'delivery'
          and path.parent.name.startswith('release-') and path!=f.INV)
    check(re.fullmatch('[a-f0-9]{64}',pin) and re.fullmatch('[a-f0-9]{40}',source)
          and pin!=f.INSTALL and source!=f.SOURCE)
    def subject():
        inv = json.loads(pinned(path,pin))
        files = inv['files']
        check(inv['version']==VERSION and
              {p for p in files if Path(p).name.lower() in f.strata.NAMES}=={f.strata.SERVICE})
        check({'src/desk_session.py','src/desk_access.py','src/next_giga.py','src/desk_intent.py',
               'src/desk_actions.py','src/desk_engine.py','.local/py/python.exe','bin/Imperio.exe'}<=files.keys())
        return dict(inventory=pin,version=VERSION,product=inv['product'],
                    host=files['bin/Imperio.exe'],service=files[f.strata.SERVICE],verified_files=len(files)),files
    subject()
    return dict(INV=path,INSTALL=pin,SOURCE=source,subject=subject)


def paired(target,deck,original,folder):
    rows,receipt = original
    values = candidate(*target)
    old_stamp,old_audit = f.stamp,f.audit

    def stamp():
        return dict(old_stamp(),baseline=ARCHIVE,replay=AUDIO,pair33=f.panel.digest(Path(__file__).resolve()))

    def audit(where,deck):
        where = where.resolve(strict=True)
        check(where!=BASE)
        old_audit(where,deck)
        new,record = data(where)
        result = dict(compare(deck,rows,new),old=receipt,new=record)
        dest = where/'paired33.json'
        if folder is None:
            f.h.write(dest,result)
        check(json.loads(dest.read_bytes())==result)
        totals = result['groups']['all']
        print('Paired',f.panel.digest(dest),totals['new']['flags'],totals['new_offers'])
        print('Publications',totals['new']['counts'])
        print('Paragraphs',totals['changes']['paragraph'],totals['ms']['hit_after_end_ms'])

    with ExitStack() as stack:
        for name,value in dict(values,stamp=stamp,render=bank,audit=audit).items():
            stack.enter_context(patch.object(f,name,value))
        stack.enter_context(patch.object(f.read,'present',observe(f.read.present)))
        if folder is None:
            f.trial(deck)
        else:
            audit(folder,deck)


def inert(deck,rows):
    f.inert(deck)
    same = compare(deck,rows,rows,sensor=False)['groups']['all']
    old = same['old']
    check(same['new']==old and same['new_offers'] is None)
    check(old['counts']['published']==93 and old['counts']['revision_conflict']==54)
    check(old['flags']['paragraph']==old['flags']['strict_hit']==4
          and old['flags']['strict_abstain']==3 and old['flags']['exact_asr']==11)
    check(all(not x['lost'] and not x['gained'] and (not x['delta']['n']
              or x['delta']['median']==x['delta']['maximum']==0) for x in same['ms'].values()))
    # Exercise correlation without importing a model, session or installed module.
    seen = History()
    times = iter((1.,2.,3.,4.))
    log = SimpleNamespace(ms=lambda:next(times),proposals=[])
    off = SimpleNamespace(is_set=lambda:False)
    class Double:
        epoch = 1
        done = released = off
        speech = SimpleNamespace(revision=3)
        def _offer_draft(self,p):
            if p.source.revision!=self.speech.revision:
                return False
            log.proposals.append((3.5,p))
            return True

    def request(rev):
        return SimpleNamespace(source=SimpleNamespace(words='abc',revision=rev,chain=1,sealed=False,
                               key=[1,'abc',False,0,False]),orders=[SimpleNamespace(op='read')],
                               complete=True,indirect=False)
    actor = instrument(lambda cls,log:cls,seen)(Double,log)()
    check(not actor._offer_draft(request(1)) and actor._offer_draft(request(3)))
    offers = offer_records(log,seen)
    stats = gate(dict(duration=10,offers=offers,proposals=[dict(offers[1],ms=3.5)]))
    check(stats['early_active_closed']==stats['revision']==stats['accepted']==1)
    check(rejection(dict(offers[0],after=dict(offers[0]['after'],revision=4)))=='overlap')
    check(rejection(dict(offers[0],before=dict(offers[0]['before'],released=True),
                         after=dict(offers[0]['after'],released=True)))=='multiple')
    check(not {'desk_session','desk_resident','onnxruntime','torch','piper','psutil'} & sys.modules.keys())
    print('Archived PCM, parity accounting and inert offer checks passed',old)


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
    original = baseline(deck)
    if args.check:
        return inert(deck,original[0])
    path,pin,source = args.target
    paired((path,pin.lower(),source.lower()),deck,original,args.audit)


if __name__=='__main__':
    main()
