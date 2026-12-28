"""Time the first read, final read, speech votes and input on the frozen short PCM exercise.

No production logging. Use the regular isolated browser controller and its
full score. Timings are attached by transparent wrappers only.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import local
from time import monotonic, time_ns
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bench/continuous'))
import check as speech
import controller
import desk_session
from desk_access import Access
from desk_engine import Engine
from desk_session import Session
import desk_intent as api


def stage(prompt):
    for name in ('PRIME','ATTRIBUTION','WITHDRAWAL','AFTER_VISIT','SCROLL_SOURCE','INQUIRY'):
        if prompt.startswith(getattr(api,name)):
            return name
    return 'another'


def replay(root):
    assert Path(desk_session.__file__).resolve()==root/'src/desk_session.py'
    path=ROOT/'.local/independent'/('overlap-'+str(time_ns())+'.jsonl')
    path.parent.mkdir(exist_ok=True,parents=True)
    print(path,flush=True)
    reader=local()
    active=None
    run,guard=controller.Direct.run,controller.Direct.guarded
    snapshot,apply,ask=Access.snapshot,Session._apply,Engine.ask

    def now():
        return active.now()

    def record(self,item,memory):
        nonlocal active,events
        active=item
        events=[]
        try:
            outcome,updated=run(self,item,memory)
            row=dict(key=item.case.key,digest=outcome['pcm_sha256'],events=events,
                     outcome=outcome['ok'],times=outcome['times'],speech_end=outcome['speech_end'])
            with path.open('a',encoding='utf8') as stream:
                print(json.dumps(row),file=stream)
            return outcome,updated
        finally:
            active=None

    def dispatch(self,access,before,action,valid,alive,**kw):
        start=now()
        prepared=kw.get('prepared')
        offer=bool(prepared is not None and prepared is access._latest)
        age=round(1000*(monotonic()-prepared.captured),2) if prepared else None
        def wrap(hook):
            def trace():
                events.append((now(),hook,action.op))
                return original[hook]()
            return trace
        original=kw.copy()
        for key in ('issued','attempting'):
            kw[key]=wrap(key)
        try:
            reader.start=start
            return guard(self,access,before,action,valid,alive,**kw)
        finally:
            reader.start=None
            events.append((start,'executor',action.op,now(),offer,age))

    def observe(reader_owner,*args,**kw):
        start=now()
        try:
            return snapshot(reader_owner,*args,**kw)
        finally:
            events.append((start,'snapshot',bool(kw.get('navigation')),now(),getattr(reader,'start',None)))

    def operate(self,action,before,current):
        start=now()
        try:
            return apply(self,action,before,current)
        finally:
            events.append((start,'apply',action.op,now()))

    def infer(self,prompt,*args,**kw):
        start=now()
        emitted=[]
        on_token=kw.get('on_token')
        if on_token:
            def token(part):
                if not emitted:
                    emitted.append(now())
                return on_token(part)
            kw['on_token']=token
        finished=False
        try:
            result=ask(self,prompt,*args,**kw)
            finished=True
            return result
        finally:
            events.append((start,'ask',stage(prompt),now(),finished,emitted))

    events=[]
    with ExitStack() as stack:
        for cls,key,method in ((controller.Direct,'run',record),(controller.Direct,'guarded',dispatch),
                               (Access,'snapshot',observe),(Session,'_apply',operate),(Engine,'ask',infer)):
            stack.enter_context(patch.object(cls,key,method))
        ok=speech.run(root,260158,None)
    print('Timing digest',sha256(path.read_bytes()).hexdigest())
    return ok


def audit(paths):
    from statistics import median
    digests={}
    for path in paths:
        records=[json.loads(line) for line in path.read_bytes().splitlines()]
        assert [r['key'] for r in records]==[task.key for task in speech.TASKS]
        print(path.name)
        for r in records:
            assert digests.setdefault(r['key'],r['digest'])==r['digest']
            events=sorted(r['events'])
            for start,kind,op,end,offer,age in (e for e in events if e[1]=='executor' and e[2]=='tab'):
                tries=[e[0] for e in events if e[1]=='attempting' and start<=e[0]<=end]
                if not tries:
                    print(r['key'],'no attempt',offer,age)
                    continue
                hit,=tries
                reads=[e for e in events if e[1]=='snapshot' and e[4]==start and e[3]<=hit]
                assert reads and reads[-1][2]
                if len(reads)<2:
                    assert offer and age is not None and 0<=age<=160.01
                print(r['key'],r['outcome'],offer,age,len(reads),round(hit-start,1),
                      round(hit-r['speech_end'],1))
        for which in ('PRIME','ATTRIBUTION','WITHDRAWAL'):
            attempts=[e for r in records for e in r['events'] if e[1]=='ask' and e[2]==which]
            costs=[e[3]-e[0] for e in attempts if e[4]]
            print(which,len(attempts),len(costs),round(median(costs),1) if costs else None)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    if sys.argv[1:2]==['--audit']:
        audit(list(map(Path,sys.argv[2:])))
    elif sys.argv[1:]==['--live']:
        raise SystemExit(0 if replay(Path(sys.executable).resolve().parents[2]) else 1)
    else:
        raise ValueError('Specify --live or --audit')
