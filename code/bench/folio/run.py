"""Folio. Deny every request at the decision boundary. Never operate a real UI."""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from threading import Thread
from time import time_ns
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
LOCAL = BENCH.parent/'.local'
INV = LOCAL/'delivery/release-su3ld_pp/installed.json'
INSTALL = 'f7a7e5f4673a194921df0c5ca8cf06e3435b88ca32fe6af41acc37697e66d7ef'
SOURCE = 'dd25bf125d4629dcc544433951b9984f93414a79'
SEED = 683021
PINS = {
    'folio/tasks.jsonl':'d2f6b72ee8cd6bb97187aabbda4ecd74926421cbf64e66d3ed6accfca028f1ab',
    'folio/protocol.md':'ace0b84e11f8fafb321758362fe8123e67e6850b031a97fc6a117d462573a0a1',
    'fact_dispatch/read.py':'9ff8c922c2015f40c36c273e6df627e19e82c73eb9f83794847f4231b8aef008',
    'fact_dispatch/pages.py':'cc01a6d3d478425fcf2fcba36299ab57987a99cded8313611d0d336587c2fb8e',
    'strata/run.py':'9d2500d076ea900c715044dcd7b4c2807790a7be1a3c7d5a4feb0911ee42f639',
    'strata/panel.py':'c4fdf1dcf81abc4471d41e40cbfdf2c8e08c606a6e7895d1c963e118356d35ed',
}
FILES = ('audio.json','rows.jsonl','resources.jsonl','summary.json')


def stamp():
    for name,pin in PINS.items():
        path = BENCH/name
        if path.resolve(strict=True) != path or sha256(path.read_bytes()).hexdigest() != pin:
            raise RuntimeError('Changed fixture or adapter '+name)
    return dict(pins=PINS, seed=SEED, inventory=INSTALL, source=SOURCE,
                adapter=sha256(Path(__file__).read_bytes()).hexdigest())


stamp()
sys.path[:0] = [str(BENCH/'fact_dispatch'),str(BENCH/'strata')]
try:
    import read
    from read import h, ref, pages, check
    spec = importlib.util.spec_from_file_location('strata_run', BENCH/'strata/run.py')
    strata = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(strata)
    panel = strata.panel
finally:
    del sys.path[:2]
check(read.HERE == pages.HERE == BENCH/'fact_dispatch' and panel.HERE == BENCH/'strata')
check(h.APP == strata.APP and h.LOCAL == LOCAL == panel.LOCAL and h.FRAME == panel.FRAME)
GUARD = BENCH/'revision/startup_trace.py'
check(sha256(GUARD.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == h.TRACE)


def load():
    deck = list(map(json.loads,(HERE/'tasks.jsonl').read_bytes().splitlines()))
    check([d['id'] for d in deck]==[f'f{i:02}' for i in range(1,13)])
    check(Counter(d['kind'] for d in deck)==dict(fact=8,cancel=1,report=1,absent=1,unclear=1))
    check(Counter(d['gap'] for d in deck)=={None:4,0:2,100:2,200:2,300:2})
    check(Counter(d['scale'] for d in deck)==dict.fromkeys((.87,.94,1.04,1.12),3))
    check(Counter(d['answer'] for d in deck)=={None:4,0:2,1:2,2:2,3:2})
    for d in deck:
        check(len(d['parts'])==1+(d['gap'] is not None) and all(d['parts']))
        check(len(set(d['lines']))==4 and (d['answer'] is None)==(d['kind']!='fact')
              and d['rival'] in range(4) and d['rival']!=d['answer'])
    return {d['id']:d for d in deck}


def layout(d):
    # No utterance, expected index, kind or rival metadata in this object.
    title = d['title']
    names = [title,'Книжный клуб','Велодорожки','Расписание поездов','Театр теней']
    items = []
    def add(uid,role,name,box,op,**kw):
        items.append(dict(uid=uid,role=role,name=name,box=box,ops=[op],
                          visible=True,enabled=True,**kw))
    for j,name in enumerate(names):
        add([1,j],'TabItem',name,[15+j*280,14,290+j*280,55],'SelectionItem',selected=j==0)
    add([2,0],'Document',title,[0,80,1440,840],'Scroll',scroll=0.,view=100.)
    for j,line in enumerate(d['lines']):
        add([3,0,j,2],'Text',line,[70,166+j*130,1360,234+j*130],'ScrollItem')
    return dict(title=title,items=items)


class Trace(read.Trace):
    def publications(self):
        speech, drafts = super().publications()
        for row, (_,p,live,epoch,_,_) in zip(drafts,self.proposals,strict=True):
            row.update(exact=p.source.same_input(live) and p.source.epoch==epoch,
                       chain=p.source.chain,words=p.source.words)
        return speech,drafts


def outcome(d, r):
    check(layout(d)==r['scene'])
    final = r['speech'][-1] if r['speech'] else None
    s = final['value'] if final else {}
    exact = bool(s.get('sealed') and ref.words(s['words'])==ref.words(' '.join(d['parts'])))
    drafts = [p for p in r['proposals'] if p['complete'] and p['exact'] and p['sealed']
              and final and p['key']==final['key'] and p['revision']==s['revision']
              and p['chain']==s['chain'] and p['words']==s['words']]
    ready = max(drafts[-1]['ms'],final['ms'],r['release'],r['flushed']) if (
        drafts and s['sealed'] and not s['lost_guard'] and s['epoch']==r['epoch']) else None
    attempts = r['blocked']
    goal = d['answer']
    def hit(a):
        if goal is None or ready is None:
            return False
        return (a['ms']>=ready and a['current'] and a['op']=='inspect' and a['value']=='visible-only'
                and a['uid']==[3,0,goal,2] and a['name']==d['lines'][goal] and a['role']=='Text'
                and a['tab']==[1,0] and a['document']==[2,0] and a['title']==d['title']
                and a['visible'] and a['complete'] and a['item_identity'] and a['same_scene']
                and not (a['review'] or a['after_visit']) and a['sealed'] and a['flushed']
                and a['released'] and a['denied'] and a['epoch']==s['epoch']
                and a['revision']==s['revision'] and a['speech']==final['key'])
    matched = len(attempts)==1 and hit(attempts[0]) and r['message']==read.DENIED
    explicit = r['message'].startswith(('Уточни','Не вижу','Не нашёл','Не выполняю',
                                        'Остановлено','Несколько одинаковых'))
    abstain = bool(goal is None and not attempts and exact and ready is not None and explicit)
    first = attempts[0]['ms'] if attempts else None
    return dict(key=d['id'],kind=d['kind'],exact_asr=exact,words=s.get('words',''),
                proposal=drafts[-1]['ops'] if ready is not None else None,
                paragraph=matched, strict_hit=matched and exact, strict_abstain=abstain,
                guard_lost=s.get('lost_guard'),reason=r['message'],
                rival=any(a['uid']==[3,0,d['rival'],2] for a in attempts),
                other=any(a['op']!='inspect' for a in attempts),
                operations=[a['op'] for a in attempts], candidates=[a['uid'] for a in attempts],
                first_ms=first, ready_ms=ready, sealed_ms=final['ms'] if s.get('sealed') else None,
                hit_ms=first if matched else None, duration_ms=r['duration'],
                hit_after_end_ms=first-r['duration'] if matched else None,
                terminal_after_end_ms=r['ended']-r['duration'],
                age_ms=max(a['age_ms'] for a in r['audio']),lag_ms=max(r['lag']))


def summary(deck,rows,clips):
    check([r['key'] for r in rows]==list(deck))
    items = []
    for r in rows:
        k = r['key']
        pages.validate(r,{'clip':clips[k]})
        items.append(outcome(deck[k],r))
    return dict(frames=sum(r['frames'] for r in rows),items=items,
                counts={field:sum(i[field] for i in items) for field in
                        ('exact_asr','paragraph','strict_hit','strict_abstain','rival','other')},
                negative_attempts=[i['key'] for i in items if i['operations'] and i['kind']!='fact'],
                delays={field:ref.times(i[field] for i in items) for field in
                        ('hit_ms','hit_after_end_ms','terminal_after_end_ms','age_ms','lag_ms')})


def subject():
    check(panel.digest(INV)==INSTALL)
    inv = json.loads(INV.read_bytes())
    files = inv['files']
    check(inv['version']=='0.2.32' and
          {p for p in files if Path(p).name.lower() in strata.NAMES}=={strata.SERVICE})
    check({'src/desk_session.py','src/desk_access.py','src/next_giga.py','src/desk_intent.py',
           'src/desk_actions.py','src/desk_engine.py','.local/py/python.exe','bin/Imperio.exe'}<=files.keys())
    return dict(inventory=INSTALL,version=inv['version'],product=inv['product'],
                host=files['bin/Imperio.exe'],service=files[strata.SERVICE],verified_files=len(files)),files


def verify(full):
    with (patch.object(strata,'INV',INV),patch.object(strata,'INSTALL',INSTALL),
          patch.object(strata,'subject',subject)):
        return strata.inventory(INV,INSTALL,full)


def render(deck,folder):
    output = subprocess.run([panel.DEV,'-I','-B','-X','utf8',Path(__file__),'--render'],
                            stdin=subprocess.DEVNULL,capture_output=True,timeout=240,
                            creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    bank = json.loads(output.stdout)
    waves, clips = panel.unpack(deck,bank)
    h.write(folder/'audio.json',bank)
    return waves,clips


def blocked(*a,**kw):
    raise RuntimeError('No real UI or input')


class Properties:
    # desk_access creates a property index on import. Do not initialize a
    # type library or make real UIA properties or providers available.
    def __getattr__(self,name):
        if name.startswith('UIA_') and name.endswith('PropertyId'):
            return object()
        raise AttributeError(name)


def live(guard,folder,deck):
    identity = verify(True)
    guard.check_idle()
    checks,rows = [],[]
    strata.inspect_service(None,checks)
    def reserve():
        m = guard.memory()
        check(m['available']>9200 and m['headroom']>8500,'Insufficient memory for startup')
    reserve()
    waves,clips = render(deck,folder)
    check(guard.descendants_clear())
    guard.check_idle()
    reserve()
    check({'next_uia','desk_keys','desk_session','desk_resident'}.isdisjoint(sys.modules))
    sys.modules['next_uia'] = SimpleNamespace(U=Properties(),View=blocked)
    sys.modules['desk_keys'] = SimpleNamespace(INPUT_TAG=None,Input=blocked)
    h.BLOCK.update(('PySide6','desk_surface_settings'))
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import desk_session as api
    import desk_access as access
    import desk_ground as ground
    import desk_engine
    import next_child
    import next_audio
    check(next_audio.FRAME_SAMPLES==640 and next_audio.MAX_AGE==.85)
    modules = {n:Path(m.__file__).resolve() for n,m in list(sys.modules.items())
               if n.startswith(('desk_','next_')) and getattr(m,'__file__',None)}
    check({'desk_resident','desk_session','desk_ground','desk_actions','desk_intent','desk_engine',
           'desk_access','next_giga','next_audio','next_child','next_relevance'}<=modules.keys())
    check(all(p==h.APP/'src'/(n+'.py') for n,p in modules.items()) and h.BLOCK.isdisjoint(sys.modules))
    reserve()

    class Monitor(guard.Trace):
        def log(self,event,**data):
            super().log(event,**data)
            if event=='memory':
                m = guard.memory()
                if self.external or min(m['available'],m['headroom'])<=480:
                    with self.lock:
                        active = list(self.children)
                    for _,child in active:
                        if child.poll() is None:
                            child.terminate()
                    raise RuntimeError('Aborted on endpoint or resource guard')

    with (folder/'resources.jsonl').open('x',encoding='utf8') as journal:
        trace = Monitor(journal)
        def register(role,keep):
            def bound(child):
                job = keep(child)
                with trace.lock:
                    trace.children.append((role+str(len(trace.children)),child))
                trace.log('spawn',role=role)
                return job
            return bound
        monitor = Thread(target=trace.sample)
        monitor.start()
        try:
            with ExitStack() as stack:
                read.isolate(stack,api,access,ground)
                stack.enter_context(patch.object(read,'Trace',Trace))
                for module,role in ((next_child,'speech'),(desk_engine,'language')):
                    stack.enter_context(patch.object(module,'keep_child_local',
                                                     register(role,module.keep_child_local)))
                with trace.stage('startup'):
                    worker = runtime.Worker(desktop=True)
                    stack.callback(worker.close)
                    engine = runtime.Engine()
                    stack.callback(engine.close)
                    retrieval = runtime.screen_models()
                    engine.prime(runtime.PRIME)
                check(Path(guard.psutil.Process(worker.proc.pid).exe()).resolve()==strata.HOST)
                strata.inspect_service(engine,checks)
                print('ready',engine.backend,len(waves),flush=True)
                with (folder/'rows.jsonl').open('x',encoding='utf8',newline='\n') as out:
                    for k,d in deck.items():
                        m = guard.memory()
                        check(not trace.external and not trace.error and worker.proc.poll() is None
                              and min(m['available'],m['headroom'])>480)
                        trace.log('clip',key=k)
                        row = read.present(api,access,ground,worker,engine,retrieval,layout(d),waves[k])
                        row.update(key=k,duration=clips[k]['duration_ms'])
                        print(json.dumps(row,ensure_ascii=False,allow_nan=False),file=out,flush=True)
                        rows.append(row)
                        pages.validate(row,{'clip':clips[k]})
                        strata.inspect_service(engine,checks)
                        with trace.stage('forget'):
                            engine.forget()
                        strata.inspect_service(engine,checks)
                        print(k,row['frames'],'frames retired',flush=True)
        finally:
            trace.stop.set()
            monitor.join()
            codes = {role:guard.status(child) for role,child in trace.children}
            clear = guard.descendants_clear()
            trace.log('closed',codes=codes,samples=trace.samples,external=trace.external,
                      sample_error=trace.error,descendants_clear=clear)
            check(trace.samples and not trace.external and not trace.error
                  and None not in codes.values() and clear,'Incomplete cleanup')
    guard.check_idle()
    strata.inspect_service(None,checks)
    check(h.BLOCK.isdisjoint(sys.modules) and verify(False)==identity)
    h.write(folder/'summary.json',summary(deck,rows,clips))
    return dict(installed=identity,backend=engine.backend,services=checks,
                modules={n:panel.digest(p) for n,p in modules.items()})


def audit(folder,deck):
    folder = folder.resolve(strict=True)
    check(folder.parent==LOCAL and folder.name.startswith('folio-') and folder.name[6:].isdigit())
    meta = json.loads((folder/'manifest.json').read_bytes())
    identity,files = subject()
    check(meta['protocol']==stamp() and meta['backend']=='vulkan' and meta['installed']==identity)
    check({'desk_engine','desk_session','desk_intent','desk_resident','next_giga'}<=meta['modules'].keys()
          and all(files['src/'+n+'.py']==v for n,v in meta['modules'].items()))
    check(meta['files']=={n:panel.digest(folder/n) for n in FILES})
    check(all(r['passed'] for r in meta['services']) and [r['phase'] for r in meta['services']]
          == ['empty']+['owned']*(1+len(deck)*2)+['empty'])
    resources = list(map(json.loads,(folder/'resources.jsonl').read_bytes().splitlines()))
    end = resources[-1]
    check(end['event']=='closed' and end['descendants_clear'] and end['samples'] and
          not end['external'] and not end['sample_error'] and None not in end['codes'].values()
          and set(end['codes'])=={'speech0','language1'})
    check([r['key'] for r in resources if r['event']=='clip']==list(deck)
          and sum(r['event']=='forget_end' and 'error' not in r for r in resources)==len(deck)
          and min(min(r['available'],r['headroom']) for r in resources)>480)
    _, clips = panel.unpack(deck,json.loads((folder/'audio.json').read_bytes()))
    rows = list(map(json.loads,(folder/'rows.jsonl').read_bytes().splitlines()))
    result = summary(deck,rows,clips)
    check(result==json.loads((folder/'summary.json').read_bytes()))
    print('audited',panel.digest(folder/'manifest.json'),'frames',result['frames'],result['counts'])


def trial(deck):
    check(Path(sys.executable).resolve()==strata.HOST and all(Path(p).resolve().is_relative_to(h.APP)
          for p in sys.path),'Use the installed private interpreter')
    sys.path.insert(0,str(GUARD.parent))
    try:
        import startup_trace as guard
    finally:
        sys.path.pop(0)
    check(guard.HERE==GUARD and guard.APP==h.APP)
    with guard.exclusive():
        before = stamp()
        folder = LOCAL/f'folio-{time_ns()}'
        folder.mkdir()
        print(folder,flush=True)
        evidence = live(guard,folder,deck)
        check(before==stamp() and load()==deck)
        h.write(folder/'manifest.json',dict(protocol=before,files={n:panel.digest(folder/n) for n in FILES},
                                           **evidence))
    audit(folder,deck)


def inert(deck):
    class Denied(Exception):
        pass
    for d in deck.values():
        spec = layout(d)
        items = [SimpleNamespace(complete_name=True,**item) for item in spec['items']]
        check(len({tuple(i.uid) for i in items})==10)
        scene = SimpleNamespace(items=items,documents=[items[5]],selected=items[0],title=spec['title'])
        signal = SimpleNamespace(is_set=lambda:True)
        s = dict(words=' '.join(d['parts']),sealed=True,epoch=1,revision=3,chain=1,lost_guard=False)
        log = SimpleNamespace(blocked=[],ms=lambda:99)
        current = SimpleNamespace(trace=log,scene=scene,speech=SimpleNamespace(key=['a'],**s),
                                  flushed=signal,released=signal,epoch=1)
        p = dict(key=['a'],revision=3,chain=1,words=s['words'],sealed=True,ms=85,
                 ops=['read'],complete=True,exact=True)
        r = dict(scene=spec,proposals=[p],speech=[dict(key=['a'],value=s,ms=70)],
                 epoch=1,flushed=73,release=62,blocked=log.blocked,duration=61,ended=102,
                 audio=[dict(age_ms=4)],lag=[2],message='Уточни вопрос')
        control = d['answer'] is None
        check(outcome(d,r)['strict_abstain']==control)
        check(not outcome(d,dict(r,proposals=[]))['strict_abstain'])
        if control:
            check(not outcome(d,dict(r,message='Не удалось разобрать речь'))['strict_abstain'])
        r['message'] = read.DENIED
        for i in range(4):
            log.blocked.clear()
            action = SimpleNamespace(op='inspect',item=items[6+i],value='visible-only',
                                     review=False,after_visit=False)
            try:
                read.intercept(Denied)(current,action,scene,lambda:True)
            except Denied as exc:
                check(str(exc)==read.DENIED and len(log.blocked)==1)
            else:
                raise RuntimeError('Denial failed')
            result = outcome(d,r)
            check(result['strict_hit']==(i==d['answer']) and not result['strict_abstain'])
            check(not outcome(d,dict(r,proposals=[dict(p,chain=0)]))['paragraph'])
            check(not outcome(d,dict(r,blocked=log.blocked*2))['paragraph'])
            for change in (dict(current=False),dict(uid=[]),dict(revision=1),dict(visible=False),
                           dict(name=action.item.name[1:]),dict(ms=80),dict(op='reveal'),
                           dict(item_identity=False),dict(document=[2,2]),dict(complete=False)):
                check(not outcome(d,dict(r,blocked=[log.blocked[0]|change]))['paragraph'])
    check({'desk_session','desk_resident','onnxruntime','piper','psutil','comtypes',
           'torch','PySide6'}.isdisjoint(sys.modules))
    print('Folio seal and inert checks passed',len(deck))


def main(args):
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    sys.addaudithook(h.offline)
    deck = load()
    if args==['--check']:
        return inert(deck)
    if args==['--render']:
        with patch.object(panel,'load',lambda:deck),patch.object(panel,'SEED',SEED):
            return panel.render()
    if args==['--run']:
        return trial(deck)
    check(len(args)==2 and args[0]=='--audit')
    audit(Path(args[1]),deck)


if __name__=='__main__':
    main(sys.argv[1:])
