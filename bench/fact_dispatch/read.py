"""Replay installed .30 up to a mandatory denial at Session._dispatch."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Thread
from time import perf_counter_ns, sleep, time_ns
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
try:
    import pages
    from pages import h,ref,check,digest
finally:
    sys.path.pop(0)

DENIED = 'Diagnostic boundary. No effect requested from an executor.'


def stamp():
    return dict(subject=h.SOURCE,inventory=h.INSTALL,adapter=pages.PINS,trace=h.TRACE,
                cirrus=[ref.SEAL,ref.MANIFEST],drift=[pages.D_SEAL,pages.D_MANIFEST],
                files={name:digest(HERE/name) for name in ('read.py','pages.py','checks.py','protocol.md')})


class Trace(h.Journal):
    def __init__(self):
        super().__init__()
        self.stages, self.blocked, self.observed = [], [], []

    def report(self, event, data):
        if event == 'observed':
            self.observed.append(self.ms())
        super().report(event,data)

    def record(self, name, fn):
        def watch(*a, **kw):
            entry = dict(name=name,start=self.ms())
            try:
                result = fn(*a,**kw)
                if type(result) is bool:
                    entry['value'] = result
                elif name == 'ground':
                    entry.update(op=result.op,uid=list(result.item.uid) if result.item else [])
                elif name == 'choose':
                    entry['index'] = result[0]
                elif name=='plan':
                    entry['ops'] = [o.op for o in result]
                return result
            except BaseException as exc:
                entry['error'] = type(exc).__name__
                raise
            finally:
                entry['end'] = self.ms()
                self.stages.append(entry)
        return watch


def intercept(refusal):
    """No reference to a real dispatcher and no successful return path."""
    def deny(self, action, before, current):
        t = self.trace.ms()
        item = action.item
        speech = self.speech
        tab, documents = before.selected, before.documents
        self.trace.blocked.append(dict(ms=t, denied=True, current=bool(current()),
            op=action.op, value=action.value, review=action.review, after_visit=action.after_visit,
            uid=list(item.uid) if item else [], name=item.name if item else '',
            role=item.role if item else '', visible=bool(item and item.visible),
            complete=bool(item and item.complete_name),
            item_identity=any(i is item for i in before.items),
            same_scene=self.scene is before, title=before.title, tab=list(tab.uid) if tab else [],
            document=list(documents[0].uid) if len(documents)==1 else [],
            epoch=self.epoch, speech=list(speech.key), revision=speech.revision, sealed=speech.sealed,
            released=self.released.is_set(),flushed=self.flushed.is_set()))
        raise refusal(DENIED)
    return deny


def isolate(stack,api,access,ground):
    import desk_actions
    import desk_windows
    import desk_keys
    import next_uia
    def blocked(*a, **kw):
        raise RuntimeError('No desktop, observation, review or execution in this diagnostic')
    for obj, names in (
            (api.Session, ('begin','_observe','_watch','_apartment','_rank','_prepare',
                           '_submit','_issue','_approve','_verify_answer','focused')),
            (api, ('execute','Access','ReviewWatch','ViewWatch','confirm_view')),
            (access, ('Access','CreateObject','require_focus')),
            (access.Window, ('valid','active','identify')),
            (desk_keys, ('Input',)), (next_uia, ('View',)),
            (desk_actions, ('execute','new_tab')),
            (desk_windows, ('launch','operate'))):
        for name in names:
            stack.enter_context(patch.object(obj,name,blocked))
    def no_inventory():
        raise api.Refused('Diagnostic boundary. No application inventory.')
    for obj in (ground,desk_windows):
        stack.enter_context(patch.object(obj,'inventory',no_inventory))
    stack.enter_context(patch.object(api.Session,'_dispatch',intercept(api.Refused)))


def deliver(s,wave,log):
    for offset in range(0,len(wave),h.FRAME):
        if s.done.is_set():
            break
        due = log.start+(1+offset//h.FRAME)*40_000_000
        while (remaining := due-perf_counter_ns())>0:
            sleep(remaining/1e9)
        log.lag.append((perf_counter_ns()-due)/1e6)
        s.feed(wave[offset:offset+h.FRAME])
    release = log.ms()
    s.release()
    return release, not s.done.wait(30)


def present(api,access,ground,worker,engine,retrieval,spec,wave):
    log = Trace()
    scene = pages.build(access,spec,api.clock())
    check(len(scene.tabs)==5 and len(scene.documents)==1 and scene.selected
          and scene.selected.name==scene.title==scene.documents[0].name)
    # Do not simulate a successful prior gesture or supply a fake view watch.
    s = h.measured(api.Session,log)(scene.window,worker,lambda: (engine,retrieval),report=log.report)
    s.trace = log
    s._begin_scope(scene)
    check(s.anchor==(scene.window,scene.selected.uid,scene.documents[0].uid))
    s.scene = scene
    s.seen_scene.set()
    s.flushed, s.done = h.Flush(), h.Flush()
    frames = len(wave)//h.FRAME
    with ExitStack() as stack:
        stack.enter_context(patch.object(worker,'exchange',log.observe(worker.exchange,frames)))
        for owner,names in ((api,('plan','indirect','ground','source_permits','line_permits',
                                 'inquiry_conflict','attribution_conflict','withdrawal_conflict',
                                 'passive_request','requests_evidence','research_scope',
                                 'single_evidence','corroborate')),
                            (ground.OnPage,('choose',))):
            for name in names:
                stack.enter_context(patch.object(owner,name,log.record(name,getattr(owner,name))))
        log.start = perf_counter_ns()
        try:
            for work in (s._listen,s._infer,s._decide):
                thread = Thread(target=s._safe,args=(work,),name=work.__name__)
                thread.start()
                s.threads.append(thread)
            release,timeout = deliver(s,wave,log)
        finally:
            if not s.done.is_set():
                s.cancel()
            s.join()
    speech,proposals = log.publications()
    row = dict(scene=spec,frames=frames,samples=s.captured_samples,decoded=s._decoded_samples,
               decoded_sha=log.decoded.hexdigest(),padding=log.padding,lag=log.lag,audio=log.audio,
               wire=log.wire,stages=log.stages,blocked=log.blocked,speech=speech,proposals=proposals,
               epoch=s.epoch,release=release,ended=(s.done.at-log.start)/1e6,
               flushed=(s.flushed.at-log.start)/1e6 if s.flushed.is_set() else None,
               timeout=timeout,faults=log.faults,outcome=s.outcome,message=s.message,
               sent=s.sent,count=s.count,empty_jobs=s.jobs.empty(),prompt=s.prompt is not None,
               answer=s.answer is not None,observed=log.observed)
    s.discard()
    return row


def live(c,banks,fixtures,guard,folder):
    identity = c.inventory(h.INVENTORY,h.INSTALL,True)
    check(identity['version']=='0.2.30' and h.APP==c.APP==guard.APP)
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import desk_session as api
    import desk_ground as ground
    import desk_access as access
    import desk_engine
    import next_child
    import next_audio
    check(next_audio.FRAME_SAMPLES==640 and next_audio.MAX_AGE==.85)
    modules = {n:Path(m.__file__).resolve() for n,m in list(sys.modules.items())
               if n.startswith(('desk_', 'next_')) and getattr(m,'__file__',None)}
    check({'desk_resident','desk_session','desk_ground','desk_actions','desk_intent','desk_engine',
           'desk_access','next_giga','next_audio','next_child','next_relevance'}<=modules.keys())
    check(all(p==h.APP/'src'/(n+'.py') for n,p in modules.items()) and not h.BLOCK.intersection(sys.modules))
    waves = pages.render(c,banks)
    check(guard.descendants_clear())
    guard.check_idle()
    memory = guard.memory()
    check(memory['available']>9200 and memory['headroom']>8500,'Insufficient memory')
    checks,rows = [],[]
    c.service.inspect_service(None,checks)
    with (folder/'resources.jsonl').open('x',encoding='utf8') as journal:
        trace = guard.Trace(journal)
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
                isolate(stack,api,access,ground)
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
                backend = engine.backend
                check(Path(guard.psutil.Process(worker.proc.pid).exe()).resolve()==c.base.PYTHON)
                c.service.inspect_service(engine,checks)
                print('ready',backend,len(waves),'distinct clips',len(pages.PLAN),'sessions',flush=True)
                with (folder/'rows.jsonl').open('x',encoding='utf8',newline='\n') as out:
                    for key,mode in pages.PLAN:
                        mem = guard.memory()
                        check(not trace.external and not trace.error and worker.proc.poll() is None
                              and min(mem['available'],mem['headroom'])>480)
                        trace.log('clip',key=key,mode=mode)
                        fixture = fixtures[key]
                        spec = pages.layout(fixture,key,mode)
                        row = present(api,access,ground,worker,engine,retrieval,spec,waves[key])
                        row.update(key=key,mode=mode,duration=fixture['clip']['duration_ms'])
                        print(json.dumps(row,ensure_ascii=False,allow_nan=False),file=out,flush=True)
                        rows.append(row)
                        pages.validate(row,fixture)
                        result = pages.score(row,fixture)
                        print(key,mode,result['operations'],result['exact_candidate'],
                              result['first_dispatch_ms'],result['last_stage'],row['message'],flush=True)
                        c.service.inspect_service(engine,checks)
                        with trace.stage('forget'):
                            engine.forget()
                        check(engine.backend==backend)
                        c.service.inspect_service(engine,checks)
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
    c.service.inspect_service(None,checks)
    check(not h.BLOCK.intersection(sys.modules) and c.inventory(h.INVENTORY,h.INSTALL,False)['version']=='0.2.30')
    return rows,dict(installed=identity,backend=backend,services=checks,
                     modules={n:digest(p) for n,p in modules.items()})


def audit(folder,fixtures):
    folder = folder.resolve(strict=True)
    check(folder.parent==h.LOCAL and folder.name.startswith('fact-dispatch-'))
    meta = json.loads((folder/'manifest.json').read_bytes())
    check(meta['protocol']==stamp() and meta['installed']['inventory']==h.INSTALL
          and meta['installed']['version']=='0.2.30')
    files = json.loads(ref.pinned(h.INVENTORY,h.INSTALL))['files']
    check(meta['installed']['verified_files']==len(files)
          and meta['installed']['host']==files['bin/Imperio.exe']
          and meta['installed']['service']==files['.local/desk-engine/signed/llama-app.exe']
          and all(files['src/'+n+'.py']==d for n,d in meta['modules'].items()))
    check(set(meta['files'])=={'rows.jsonl','resources.jsonl','summary.json'})
    data = {n:ref.pinned(folder/n,d) for n,d in meta['files'].items()}
    records = meta['services']
    check(all(r['passed'] for r in records)
          and [r['phase'] for r in records]==['empty']+['owned']*(1+2*len(pages.PLAN))+['empty'])
    snapshots = list(map(json.loads,data['resources.jsonl'].splitlines()))
    closed = snapshots[-1]
    check(closed['event']=='closed' and closed['descendants_clear'] and closed['samples']
          and not closed['external'] and not closed['sample_error']
          and None not in closed['codes'].values() and len(closed['codes'])>=2)
    check([(r['key'],r['mode']) for r in snapshots if r['event']=='clip']==pages.PLAN)
    rows = list(map(json.loads,data['rows.jsonl'].splitlines()))
    summary = pages.summarize(rows,fixtures)
    check(summary==json.loads(data['summary.json']) and summary['frames']==2262)
    print('audited',digest(folder/'manifest.json'),json.dumps(summary['groups']),flush=True)


def run(c,banks,fixtures):
    check(Path(sys.executable).resolve()==c.base.PYTHON and c.APP==h.APP
          and all(Path(p).resolve().is_relative_to(h.APP) for p in sys.path),
          'Use the installed private interpreter')
    sys.path.insert(0,str(HERE.parent/'revision'))
    try:
        import startup_trace as guard
    finally:
        sys.path.pop(0)
    with guard.exclusive():
        before = stamp()
        folder = h.LOCAL/f'fact-dispatch-{time_ns()}'
        folder.mkdir()
        print(folder,flush=True)
        rows,evidence = live(c,banks,fixtures,guard,folder)
        check(before==stamp())
        h.write(folder/'summary.json',pages.summarize(rows,fixtures))
        hashes = {f:digest(folder/f) for f in ('rows.jsonl','resources.jsonl','summary.json')}
        h.write(folder/'manifest.json',dict(protocol=before,files=hashes,**evidence))
    audit(folder,fixtures)


def main(argv):
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    sys.addaudithook(h.offline)
    check(argv in (['--check'],['--run']) or len(argv)==2 and argv[0]=='--audit')
    check(sha256((HERE.parent/'revision/startup_trace.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h.TRACE)
    c,banks,fixtures = pages.archives()
    if argv[0]=='--audit':
        return audit(Path(argv[1]),fixtures)
    check(digest(h.INVENTORY)==h.INSTALL)
    if argv==['--run']:
        return run(c,banks,fixtures)
    total = sum(ref.ceil(fixtures[k]['clip']['duration_ms']/40) for k,_ in pages.PLAN)
    print('Archive, references and inventory ID verified',len(fixtures),len(pages.PLAN),total)


if __name__ == '__main__':
    main(sys.argv[1:])
