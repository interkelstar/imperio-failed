"""Installed .30 speech and inference leases only. No desktop or actuator."""
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event, Thread
from time import perf_counter_ns, sleep, time_ns
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import references as ref
    from references import ROOT, FRAME, check, digest
finally:
    sys.path.pop(0)

APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
LOCAL = ROOT/'.local'
INVENTORY = LOCAL/'delivery/release-ty_8v1_f/installed.json'
INSTALL = 'b14f371112257cc477322123c41c2a86afb9e345265e36609f1e3f33e47461b5'
SOURCE = '685d5d4e604ef92e13cb1ae9e353d27c244d0a5e'
TRACE = 'bfb35f398098ac4f4a3cab131f5b42f7f52af791f0127759f64e437ee8cde7b9'
BLOCK = {'sounddevice','pyaudio','soundcard','desk_audio','desk_ui','desk_surface',
         'imperio_desktop','PySide6.QtWidgets','pynput','keyboard','pyautogui'}


def offline(name, args):
    if name == 'import' and (args[0] in BLOCK or args[0].partition('.')[0] in BLOCK):
        raise RuntimeError('Input or GUI import')
    if name in ('socket.connect', 'socket.bind', 'socket.getaddrinfo'):
        dst = args[:2] if name == 'socket.getaddrinfo' else args[1]
        if isinstance(dst, tuple) and dst[0] == '127.0.0.1' and type(dst[1]) is int:
            return
        raise OSError('Only local inference is permitted')
    if name in ('socket.sendto','socket.gethostbyname','socket.gethostbyaddr'):
        raise OSError('External networking is disabled')


def stamp():
    return dict(inventory=INSTALL, source=SOURCE, reservation=ref.SEAL, archive=ref.MANIFEST,
                startup_trace=TRACE, scripts={p.name:digest(p) for p in (Path(__file__),
                    Path(ref.__file__), HERE/'protocol.md', HERE/'checks.py')})


def write(path, obj):
    with path.open('x', encoding='utf8', newline='\n') as f:
        print(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2), file=f)


def measured(base, log):
    """Observe stores at publication. No wrapper on admission, ASR or the planner."""
    class Observed(base):
        @property
        def speech(self):
            return self._reading

        @speech.setter
        def speech(self, value):
            self._reading = value
            if value.words:
                log.speech.append((log.ms(), value, self.captured_samples))

        @property
        def draft(self):
            return self._proposal

        @draft.setter
        def draft(self, value):
            self._proposal = value
            if value is not None:
                log.proposals.append((log.ms(), value, self.speech, self.epoch,
                                      self.released.is_set(), self.captured_samples))
    return Observed


class Flush(Event):
    def set(self):
        self.at = perf_counter_ns()
        super().set()


class Journal:
    def __init__(self):
        self.speech, self.proposals, self.audio = [], [], []
        self.wire, self.faults, self.lag = [], [], []
        self.decoded = sha256()
        self.seen = self.padding = 0

    def ms(self):
        return (perf_counter_ns()-self.start)/1e6

    def report(self, event, data):
        if event == 'audio':
            self.audio.append(dict(ms=self.ms(), **data))
        if event in ('audio_fault', 'fault'):
            self.faults.append([event, data])

    def observe(self, exchange, frames):
        def send(size, data=b'', **kw):
            start = self.ms()
            reply = exchange(size, data, **kw)
            end = self.ms()
            text, lexical, complete, *other = reply
            if size > 0:
                check(len(data) == size == FRAME)
                if self.seen < frames:
                    self.decoded.update(data)
                    self.seen += 1
                else:
                    check(data == bytes(FRAME))
                    self.padding += 1
            self.wire.append(dict(start=start, ms=end, size=size, text=text,
                                  lexical=lexical, complete=complete, refinement=other))
            return reply
        return send

    def publications(self):
        speech = [dict(ms=ms, value=asdict(s), key=list(s.key), samples=n)
                  for ms,s,n in self.speech]
        proposals = [dict(ms=ms, key=list(p.source.key), revision=p.source.revision,
                          live_revision=s.revision, samples=n, sealed=p.source.sealed,
                          complete=p.complete, indirect=p.indirect, released=released,
                          current=p.source.key == s.key and p.source.epoch == epoch,
                          ops=[o.op for o in p.orders])
                     for ms,p,s,epoch,released,n in self.proposals]
        return speech, proposals


def deliver(s, wave, log):
    # Model the END of each 40 ms capture interval. No clip samples are
    # available to either consumer ahead of their scheduled arrival.
    for pos in range(0, len(wave), FRAME):
        if s.done.is_set():
            break
        due = log.start+(1+pos//FRAME)*40_000_000
        while (remaining := due-perf_counter_ns()) > 0:
            sleep(remaining/1e9)
        log.lag.append((perf_counter_ns()-due)/1e6)
        s.feed(wave[pos:pos+FRAME])
    release = log.ms()
    s.release()
    deadline = release+30_000
    while not s.done.is_set():
        s.wake.clear()
        if s.flushed.is_set():
            reading, proposal = s.speech, s.draft
            if (not reading.sealed or reading.lost_guard or reading.epoch != s.epoch
                    or proposal and proposal.complete and proposal.source.key == reading.key):
                break
        if log.ms() >= deadline:
            return release, True
        s.wake.wait(.025)
    if s.done.is_set() and not log.faults:
        log.faults.append(['interrupted', None])
    return release, False


def present(api, access, worker, engine, retrieval, browser, wave, clip):
    frames = len(wave)//FRAME
    log = Journal()
    window = (access.Window(0,0,'chrome.exe','Chrome_WidgetWin_1') if browser else
              access.Window(0,0,'fixture.exe','Qt'))
    items = () if browser else (access.Item((1,), 'CheckBox', 'A', (0,0,1,1),
                                            True, True, frozenset({'Toggle'})),)
    s = measured(api.Session, log)(window, worker, lambda: (engine, retrieval), report=log.report)
    s.scene = access.Scene(window, '', items, api.clock())
    context = api.context_for(s.scene)
    check(context == ('Current interface: web browser with tabs and document.' if browser else 'controls'))
    s.flushed = Flush()
    with patch.object(worker, 'exchange', log.observe(worker.exchange, frames)):
        log.start = perf_counter_ns()
        try:
            for fn in (s._listen, s._infer):
                t = Thread(target=s._safe, args=(fn,), name=fn.__name__)
                t.start()
                s.threads.append(t)
            release, timeout = deliver(s, wave, log)
        finally:
            s.cancel()
            s.join()
    check(not s.sent and not s.count and s.jobs.empty(), 'Unexpected dispatch')
    flushed = (s.flushed.at-log.start)/1e6 if s.flushed.is_set() else None
    speech, proposals = log.publications()
    row = dict(context=context, frames=frames, duration=clip['duration_ms'], expected_sha=clip['sha256'],
               decoded_sha=log.decoded.hexdigest(), padding=log.padding, samples=s.captured_samples,
               decoded=s._decoded_samples, release=release, flushed=flushed, epoch=s.epoch,
               timeout=timeout, faults=log.faults, audio=log.audio, lag=log.lag, wire=log.wire,
               speech=speech, proposals=proposals, sent=s.sent, count=s.count, empty_jobs=s.jobs.empty())
    s.discard()
    return row


def reject(*args, **kwargs):
    raise RuntimeError('Outside the speech-only experiment')


def live(c, suite, info, guard, folder):
    identity = c.inventory(INVENTORY, INSTALL, True)
    check(identity['version'] == '0.2.30' and APP == c.APP == guard.APP)
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import desk_session as api
    import desk_access as access
    import desk_engine
    import desk_keys
    import next_child
    import next_audio
    check(next_audio.FRAME_SAMPLES == 640 and next_audio.MAX_AGE == .85)
    modules = {n:Path(m.__file__).resolve() for n,m in list(sys.modules.items())
               if n.startswith(('desk_', 'next_')) and getattr(m,'__file__',None)}
    check(all(modules.get(n) == APP/'src'/(n+'.py') for n in
              ('desk_resident','desk_session','desk_intent','desk_engine','desk_access',
               'next_giga','next_audio','next_child','next_relevance')))
    check(all(p == APP/'src'/(n+'.py') for n,p in modules.items()) and not BLOCK.intersection(sys.modules))
    waves = ref.render(c, suite, info)
    check(guard.descendants_clear())
    guard.check_idle()
    memory = guard.memory()
    check(memory['available'] > 9200 and memory['headroom'] > 8500, 'Insufficient free memory')
    records, rows = [], []
    c.service.inspect_service(None, records)
    with (folder/'resources.jsonl').open('x', encoding='utf8') as journal:
        trace = guard.Trace(journal)
        def owner(role, keep):
            def register(child):
                job = keep(child)
                with trace.lock:
                    trace.children.append((role+str(len(trace.children)), child))
                trace.log('spawn', role=role)
                return job
            return register
        monitor = Thread(target=trace.sample)
        monitor.start()
        try:
            with ExitStack() as stack:
                for name in ('begin','_observe','_decide','_watch','_prepare','_rank','_dispatch','_apply'):
                    stack.enter_context(patch.object(api.Session, name, reject))
                for name in ('execute','Access','ground'):
                    stack.enter_context(patch.object(api, name, reject))
                stack.enter_context(patch.object(desk_keys, 'Input', reject))
                stack.enter_context(patch.object(access.Window, 'valid', reject))
                for mod, role in ((next_child,'speech'),(desk_engine,'language')):
                    stack.enter_context(patch.object(mod,'keep_child_local',owner(role,mod.keep_child_local)))
                with trace.stage('startup'):
                    worker = runtime.Worker(desktop=True)
                    stack.callback(worker.close)
                    engine = runtime.Engine()
                    stack.callback(engine.close)
                    retrieval = runtime.screen_models()
                    engine.prime(runtime.PRIME)
                backend = engine.backend
                check(Path(guard.psutil.Process(worker.proc.pid).exe()).resolve() == c.base.PYTHON)
                c.service.inspect_service(engine, records)
                print('ready', backend, '24 clips', flush=True)
                with (folder/'rows.jsonl').open('x', encoding='utf8', newline='\n') as out:
                    for key in suite.TASKS:
                        mem = guard.memory()
                        check(not trace.external and not trace.error and worker.proc.poll() is None
                              and min(mem['available'],mem['headroom']) > 480)
                        trace.log('clip', key=key)
                        row = present(api,access,worker,engine,retrieval,key[0]=='b',waves[key],info[key])
                        row['key'] = key
                        rows.append(row)
                        print(json.dumps(row,ensure_ascii=False,allow_nan=False),file=out,flush=True)
                        result = ref.score(row, suite)
                        print(key,'frames',len(row['audio']),'ops',result['final'],
                              'after_end_ms',result['after_end_ms'], 'faults',row['faults'],flush=True)
                        c.service.inspect_service(engine, records)
                        check(not row['faults'] and not row['timeout']
                              and row['decoded_sha'] == row['expected_sha'], 'Incomplete speech lease')
                        with trace.stage('forget'):
                            engine.forget()
                        c.service.inspect_service(engine, records)
                        check(engine.backend == backend)
        finally:
            trace.stop.set()
            monitor.join()
            codes = {role:guard.status(child) for role,child in trace.children}
            clear = guard.descendants_clear()
            trace.log('closed',codes=codes,samples=trace.samples,external=trace.external,
                      sample_error=trace.error,descendants_clear=clear)
            check(trace.samples and not trace.error and not trace.external
                  and None not in codes.values() and clear, 'Incomplete service cleanup')
    guard.check_idle()
    c.service.inspect_service(None,records)
    check(not BLOCK.intersection(sys.modules) and c.inventory(INVENTORY,INSTALL,False)['version']=='0.2.30')
    return rows, dict(subject=identity, backend=backend, services=records,
                      modules={n:digest(p) for n,p in modules.items()})


def run(c, suite, info):
    check(Path(sys.executable).resolve() == APP/'.local/py/python.exe'
          and all(Path(p).resolve().is_relative_to(APP) for p in sys.path),
          'Use the installed interpreter')
    sys.path.insert(0, str(HERE.parent/'revision'))
    try:
        import startup_trace as guard
    finally:
        sys.path.pop(0)
    folder = LOCAL/f'hypotheses-{time_ns()}'
    with guard.exclusive():
        folder.mkdir()
        print(folder,flush=True)
        before = stamp()
        rows, evidence = live(c,suite,info,guard,folder)
        check(before == stamp())
        write(folder/'summary.json',ref.summarize(rows,suite,info))
        files = {f:digest(folder/f) for f in ('rows.jsonl','resources.jsonl','summary.json')}
        write(folder/'manifest.json',dict(before, **evidence, files=files))
    audit(folder,suite,info)


def audit(folder,suite,info):
    folder = folder.resolve(strict=True)
    check(folder.parent == LOCAL and folder.name.startswith('hypotheses-'))
    meta = json.loads((folder/'manifest.json').read_bytes())
    check(all(meta[k] == v for k,v in stamp().items()))
    check(set(meta['files']) == {'rows.jsonl','resources.jsonl','summary.json'})
    data = {k:ref.pinned(folder/k,d) for k,d in meta['files'].items()}
    records = meta['services']
    check(all(r['passed'] for r in records)
          and [r['phase'] for r in records] == ['empty']+['owned']*49+['empty'])
    snapshots = list(map(json.loads,data['resources.jsonl'].splitlines()))
    closed = snapshots[-1]
    check(closed['event']=='closed' and closed['descendants_clear'] and closed['samples']
          and not closed['external'] and not closed['sample_error']
          and None not in closed['codes'].values() and len(closed['codes'])>=2)
    rows = list(map(json.loads,data['rows.jsonl'].splitlines()))
    summary = ref.summarize(rows,suite,info)
    check(summary == json.loads(data['summary.json']) and summary['frames'] == 2527)
    print('audited',digest(folder/'manifest.json'),json.dumps(summary['all']),flush=True)


def main(argv):
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    sys.addaudithook(offline)
    check(argv in (['--check'],['--run']) or (len(argv)==2 and argv[0]=='--audit'))
    check(sha256((HERE.parent/'revision/startup_trace.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()==TRACE)
    check(digest(INVENTORY)==INSTALL)
    c,suite,info = ref.archive()
    if argv == ['--run']:
        return run(c,suite,info)
    if argv == ['--check']:
        check(c.base.PYTHON == APP/'.local/py/python.exe' and c.APP == APP)
        if Path(sys.executable).resolve() == c.base.PYTHON:
            check(all(Path(p).resolve().is_relative_to(APP) for p in sys.path))
        check(Counter(ref.reference(k,suite)[0] for k in suite.TASKS)
              == dict(independent=16,dependent=4,negative=3,missing=1))
        check(sum(ref.ceil(v['duration_ms']/40) for v in info.values())==2527)
        return print('Archive, inventory ID and references verified. No speech or model run.')
    audit(Path(argv[1]),suite,info)


if __name__ == '__main__':
    main(sys.argv[1:])
