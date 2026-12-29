"""Time cancellable E4B prefix work against prerecorded Course publications.

No observation, application or authority. The model never sees the
future, deadlines, labels, UI or proposed direction. The only possible
output of the entire simulation is a synthetic timing record.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'revision')]
import prefix as p
from startup_trace import exclusive, descendants_clear, memory, APP, INSTALLED, ROOT
from desk_resident import Engine, PRIME
import desk_intent as api

MOVE = dict(left='previous',right='next',first='first',last='last',up='up',down='down',
            top='top',bottom='bottom')


def edges(row):
    """Emit the start or invalidation of a contiguous chain. No future scoring."""
    active = None
    prior = 0
    for v in row['proposals']:
        if v['end'] >= row['ms']:
            break
        answer = v['answer']
        vote = None
        if v['clean'] and not v['late'] and answer and answer[2]>.5:
            vote = (v['epoch'],answer[0],tuple(answer[1]))
        if prior+1!=v['id']:
            if active:
                yield row['updates'][prior][0],None
            active = None
        if active!=vote:
            yield v['end'],vote
            active = vote
        prior = v['id']
    if active and prior<len(row['updates']):
        yield min(row['ms'],row['updates'][prior][0]),None
    yield row['ms'],None


def windows(row):
    changes = list(edges(row))
    for (begin,vote),(end,_) in zip(changes,changes[1:]):
        if vote and begin<end:
            yield begin,end,vote


def compute(engine,text,current):
    before = time.perf_counter()
    log = {}
    def elapsed():
        return round((time.perf_counter()-before)*1000,3)
    try:
        log['ops'] = [c.op for c in api.plan(engine,text,(),current,context=api.BROWSER,location='none')]
        log['plan_ms'] = elapsed()
        if len(log['ops'])==1 and log['ops'][0] in MOVE.values() and current():
            log['speaker'] = not api.attribution_conflict(engine,text,current)
            log['speaker_ms'] = elapsed()
            if log['speaker'] and current():
                log['retained'] = not api.withdrawal_conflict(engine,text,current)
                log['retained_ms'] = elapsed()
    except InterruptedError:
        if current():
            raise
        log['interrupted'] = True
    log['elapsed'] = elapsed()
    return log


def present(engine,row):
    start = time.perf_counter()
    def clock():
        return (time.perf_counter()-start)*1000
    trace = []
    for begin,end,(epoch,op,segment) in windows(row):
        time.sleep(max(0,(begin-clock())*.001))
        delay = clock()
        vote = compute(engine,' '.join(segment),lambda:clock()<end) if delay<end else {}
        ready = clock()
        vote.update(begin=begin,end=end,op=op,epoch=epoch,segment=segment,start=delay,ready=ready)
        vote['match'] = bool(ready<end and vote.get('ops')==[MOVE[op]] and vote.get('retained'))
        trace.append(vote)
    return trace


def scoring(row,trace):
    pairs = list(p.pairs(row,.5))
    out = []
    for pair in pairs:
        jobs = [v for v in trace if pair.trigger==v['begin']]
        assert len(jobs)==1
        job, = jobs
        assert pair.segment==tuple(job['segment']) and pair.op==job['op']
        if job['match'] and pair.latest<job['end'] and pair.latest>=job['ready']:
            out.append(dict(op=pair.op,segment=pair.segment,both=pair.earlier>=job['ready'],
                            at=pair.mature,spare=pair.deadline-pair.mature))
    return out


def summarize(rows,gold):
    for mode in ('whole','split'):
        group = [r for r in rows if r['mode']==mode]
        assert len(group)==(48 if mode=='whole' else 32)
        log = [v for r in group for v in r['trace']]
        print(mode,len(log),dict(Counter(flag for v in log for flag in (
              'ops','speaker','retained','interrupted','match') if v.get(flag))))
        for both in (True,False):
            times,score = [],Counter()
            for r in group:
                label = gold[r['key']]
                kind = label['kind']
                votes = [v for v in r['pairs'] if not both or v['both']]
                if not votes:
                    continue
                good = [v for v in votes if v['op']==kind]
                exact = tuple(p.words(label['words'].split('|')[0]))
                if good:
                    times.append(r['ms']-good[0]['at'])
                score.update(correct=int(bool(good)),wrong=int(any(v['op']!=kind for v in votes)),
                             exact=int(any(tuple(v['segment'])==exact for v in good)),
                             premature=int(r['edge'] is not None and any(v['at']<r['edge'] for v in votes)))
                print(r['key'],kind,votes,flush=True)
            print(mode,both,dict(score),median(times) if times else None,flush=True)


def run(test=False):
    data,gold = p.inputs()
    for r in data:
        windows_by_trigger = dict((a,b) for a,b,_ in windows(r))
        for pair in p.pairs(r,.5):
            assert windows_by_trigger[pair.trigger]>pair.latest
    print('windows',sum(len(list(windows(r))) for r in data))
    if test:
        return
    assert APP in (ROOT,INSTALLED) and Path(api.__file__).resolve().parent==APP/'src'
    name = ROOT/'.local'/f'prepare-{time.time_ns()}.jsonl'
    results = []
    with exclusive():
        m = memory()
        print(m,APP,name,flush=True)
        assert m['available']>9200 and m['headroom']>8500
        with Engine('vulkan') as engine, name.open('x',encoding='utf8',newline='\n') as out:
            engine.prime(PRIME)
            for r in data:
                m = memory()
                assert min(m['available'],m['headroom'])>480,m
                rec = {k:r[k] for k in ('mode','key','ms','edge','pcm')}
                if list(windows(r)):
                    rec['trace'] = present(engine,r)
                    engine.forget()
                else:
                    rec['trace'] = []
                rec['pairs'] = scoring(r,rec['trace'])
                print(json.dumps(rec,ensure_ascii=False),file=out,flush=True)
                results.append(rec)
                print(rec['mode'],rec['key'],len(rec['trace']),len(rec['pairs']),flush=True)
        assert descendants_clear()
    summarize(results,gold)
    print(name.name,sha256(name.read_bytes()).hexdigest())


if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in (['--check'],['--live'])
    run(sys.argv[1]=='--check')
