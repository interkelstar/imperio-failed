"""Concurrent Course PCM, INT8 and first-clause E4B. Measurements only."""
from base64 import b64decode
from collections import Counter
from contextlib import closing, contextmanager
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from threading import Event, RLock, Thread
from time import perf_counter as clock, sleep, time_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = Path(sys.executable).resolve().parents[2]
INSTALLED = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
sys.path[:0] = [str(HERE), str(HERE.parent/'course'), str(HERE.parent/'owed'),
                str(HERE.parent/'revision')]
import prefix as p
import audio as deck

FLOOR = .5
FILES = {
    'desk_engine': '133fb915d64a6d6fc5960c16911aa1506c1060089288c3befef23ca847d4d947',
    'desk_session': 'f469c0f0c9e5061ab23a4721e4b2b304f8aebf2a216546e3eece90a3d0b0b295',
    'desk_intent': '850d44f9429a2b921812fd68d6acb10059930509592fe42bbb9d72bf97b0b029',
    'next_audio': '4400ba7f81605c0a8e644ca3ac744668658e922d9e42e2d2e86b8f6b2859bb71',
    'next_giga': '0ce5b4e2569a6400236f682994d61472f585cc5c7df539c18111af185d2aa35e',
}


def offline(name, args):
    if name in ('socket.connect', 'socket.getaddrinfo'):
        dst = args[1] if name == 'socket.connect' else args[:2]
        if isinstance(dst, tuple) and dst[0] == '127.0.0.1' and type(dst[1]) is int:
            return
        raise OSError('Only local inference is permitted')
    if name in ('socket.sendto', 'socket.gethostbyname', 'socket.gethostbyaddr'):
        raise OSError('External networking is disabled')


def compatible(job, r, text):
    return (r.epoch == job['epoch'] and job['last'] <= r.revision <= job['last']+1
            and text.startswith(job['full'])
            and tuple(text.split()[:len(job['segment'])]) == job['segment'])


def pair(job, a, b):
    """Only newer publications count. A result finishing late cannot join."""
    return bool(job.get('match') and a and a['job'] == b['job'] == job['id']
                and job['ready_id'] < a['id'] and a['seq']+1 == b['seq']
                and job['ready'] < a['published'] <= a['start'] <= a['end']
                < b['published'] <= b['start'] <= b['end']
                and a['epoch'] == b['epoch'] == job['epoch'] and a['id']+1 == b['id']
                and b['words'].startswith(a['words']+' '))


def present(worker, predict, engine, pcm, runtime, planner):
    listen = Event()
    request = Event()
    lock = RLock()
    publications, votes, jobs, candidates = [], [], [], []
    audio, faults = [], []
    active = None
    latest = None

    def elapsed():
        return (clock()-start)*1000

    def report(event, value):
        nonlocal latest
        if event == 'audio':
            audio.append(value)
        elif event in ('fault', 'audio_fault'):
            faults.append((event, value))
        elif event == 'speech':
            reading = session.speech
            at = elapsed()
            publications.append((at, reading.revision, reading.epoch, *value))
            latest = reading, at, len(publications)
            listen.set()

    session = runtime.Session(runtime.Window(0, 0, 'synthetic.exe', 'Panel'), worker, None, report=report)

    def open_session():
        return not (session.done.is_set() or session.released.is_set())

    def valid(r):
        return (open_session() and r is session.speech and not r.sealed
                and session.epoch == r.epoch and not session._behind())

    def clean(r):
        return not (r.quoted or r.lost_guard or r.revised or runtime.freeze(r.words)
                    or '?' in r.words or runtime.presentation(r.words))

    def revoke(reason):
        nonlocal active
        if active is not None:
            active.update(until=elapsed(), stop=reason)
            active = None

    def current(job):
        # Called by the inference owner during every stage of a cancellable call.
        with lock:
            if active is not job:
                return False
            r = session.speech
            if not valid(r) or not clean(r) or not compatible(job, r, deck.d.roles.normalize(r.words)):
                revoke('invalidated')
                return False
            return True

    def plan():
        while open_session():
            request.wait(.04)
            request.clear()
            with lock:
                job = active
                if job is None or 'start' in job or not current(job):
                    continue
                job['start'] = elapsed()
            log = planner.compute(engine, ' '.join(job['segment']), lambda: current(job))
            with lock:
                ok = bool(current(job) and log.get('ops') == [planner.MOVE[job['op']]]
                          and log.get('retained'))
                job.update(log, match=ok, ready=elapsed(), ready_id=session.speech.revision)

    def follow():
        nonlocal active
        prior = seen = pending = None
        while open_session():
            timeout = .04 if pending is None else min(.04, max(0, (pending['at']+p.UI-elapsed())/1000))
            listen.wait(timeout)
            listen.clear()
            with lock:
                if active is not None:
                    current(active)
                if pending is not None:
                    if active is None or pending['job'] != active['id'] or not valid(seen):
                        pending = None
                    elif elapsed() >= pending['at']+p.UI:
                        at = elapsed()
                        if valid(seen):
                            pending['mature'] = at
                        pending = None
            update = latest
            if not update:
                continue
            r, published, seq = update
            if not r.words or seen is r or not valid(r):
                continue
            seen = r
            start_vote = elapsed()
            clear = clean(r)
            text = deck.d.roles.normalize(r.words)
            answer = deck.d.decision(predict, text) if clear and text else None
            with lock:
                v = dict(id=r.revision, epoch=r.epoch, seq=seq, published=published,
                         words=text, clean=clear, start=start_vote, end=elapsed(),
                         late=not valid(r), answer=answer, job=None, quoted=r.quoted,
                         lost_guard=r.lost_guard, revised=r.revised)
                votes.append(v)
                if v['late'] or not answer or not answer[2] > FLOOR:
                    revoke('late_or_no_vote')
                    prior = pending = None
                    continue
                op, segment, _ = answer
                segment = tuple(segment)
                if active is not None and (
                        active['last']+1 != r.revision or active['seq']+1 != seq
                        or not compatible(active, r, text) or op != active['op']
                        or segment != active['segment']):
                    revoke('discontinuity')
                if active is None:
                    active = dict(id=len(jobs), epoch=r.epoch, op=op, segment=segment,
                                  trigger=v['end'], first=r.revision)
                    jobs.append(active)
                    request.set()
                active.update(last=r.revision, seq=seq, full=text)
                v['job'] = active['id']
                if pair(active, prior, v) and valid(r):
                    pending = dict(job=active['id'], op=op, segment=segment, seq=seq,
                                   first=prior['id'], second=r.revision, at=elapsed(), mature=None)
                    candidates.append(pending)
                prior = v

    threads = [Thread(target=session._safe, args=(task,), name=task.__name__)
               for task in (session._listen, follow, plan)]
    start = clock()
    lag = 0.
    for t in threads:
        t.start()
    try:
        for n in range(0, len(pcm), 1280):
            target = min(n+1280, len(pcm))/32
            sleep(max(0, (target-elapsed())/1000))
            if not open_session():
                break
            lag = max(lag, elapsed()-target)
            session.feed(pcm[n:n+1280].ljust(1280, b'\0'))
            listen.set()
        released = elapsed()
        session.release()
        with lock:
            revoke('release')
        request.set()
        listen.set()
        for t in threads:
            t.join(8)
        peak = max((x['age_ms'] for x in audio), default=0.)
        complete = (not any(t.is_alive() for t in threads) and not session.done.is_set()
                    and session.flushed.is_set() and not faults and not session.audio_fault
                    and len(audio) == (len(pcm)+1279)//1280 and peak < 850)
        assert not session.sent and not session.count
        return dict(ms=len(pcm)/32, released=released, frames=len(audio), lag=lag, peak=peak,
                    depth=max((x['depth'] for x in audio), default=0), faults=faults,
                    audio_fault=session.audio_fault, complete=complete, final=session.speech.words,
                    updates=publications, proposals=votes, trace=jobs, windows=candidates)
    finally:
        session.cancel()
        listen.set()
        request.set()
        for t in threads:
            t.join()
        session.discard()


def score_windows(r):
    for w in r['windows']:
        j = r['trace'][w['job']]
        end = min(r['ms'], r['released'], j['until'])
        if w['seq'] < len(r['updates']):
            end = min(end, r['updates'][w['seq']][0])
        w['until'] = end
        w['zero'] = w['at'] < end
        w['reserved'] = (w['mature'] is not None and w['at']+p.UI <= w['mature'] < end)


def times(values):
    x = sorted(values)
    if x:
        return dict(n=len(x), median=round(median(x), 2),
                    p95=round(x[ceil(len(x)*.95)-1], 2), peak=round(x[-1], 2))


def summarize(rows, gold):
    eligible = len(rows) == 80 and all(r['complete'] for r in rows)
    print('packet_health', dict(complete=sum(r['complete'] for r in rows),
          frames=sum(r['frames'] for r in rows), peak=max(r['peak'] for r in rows),
          lag=max(r['lag'] for r in rows)), flush=True)
    for mode in ('whole', 'split'):
        group = [r for r in rows if r['mode'] == mode]
        jobs = [j for r in group for j in r['trace']]
        print(mode, 'jobs', len(jobs), 'started', sum('start' in j for j in jobs),
              'matched', sum(bool(j.get('match')) for j in jobs),
              'interrupted', sum(bool(j.get('interrupted')) for j in jobs),
              'match_ms', times(j['ready']-j['trigger'] for j in jobs if j.get('match')),
              'vote_ms', times(v['end']-v['start'] for r in group for v in r['proposals'] if v['clean']))
        for level in ('reserved', 'zero'):
            tally, lead, keys = Counter(), [], []
            for r in group:
                windows = [v for v in r['windows'] if v[level]]
                if not windows:
                    continue
                key = r['key']
                kind = gold[key]['kind']
                expected = p.words(gold[key]['words'].split('|')[0])
                correct = [w for w in windows if w['op'] == kind]
                wrong = any(w['op'] != kind for w in windows)
                early = r['edge'] is not None and any(w['at'] < r['edge'] for w in windows)
                if correct:
                    lead.append(r['ms']-correct[0]['mature' if level == 'reserved' else 'at'])
                tally.update(hit=int(bool(correct)), wrong=int(wrong), premature=int(early),
                             exact=int(any(tuple(w['segment']) == expected for w in correct)),
                             clean=int(bool(correct) and not wrong and not early and r['complete']))
                if kind not in p.OPS:
                    tally[kind] += 1
                keys.append(key)
            if level == 'reserved':
                eligible &= tally['clean'] >= 3 and not tally['wrong'] and not tally['premature']
            print(mode, level, dict(tally), keys, 'lead_ms', times(lead), flush=True)
    print('independent_shadow_candidate', bool(eligible), flush=True)


def metadata():
    rows, gold = p.inputs()
    for s, r in zip(deck.stimuli(), rows, strict=True):
        assert s[:3] == (r['mode'], r['key'], r['kind'])
        assert s[4:] == (r['speed'], r['pause'])
    assert APP == INSTALLED and Path(sys.executable).resolve() == APP/'.local/py/python.exe'
    for stem, digest in FILES.items():
        assert sha256((APP/'src'/(stem+'.py')).read_bytes()).hexdigest() == digest, stem
    assert sha256((ROOT/'.local'/p.GRAPH.split('/')[0]/'report.json').read_bytes()).hexdigest() == p.GRAPH.split('/')[2]
    print('installed', APP, 'clips', len(rows), 'graph', p.GRAPH, flush=True)
    return rows, gold


def render(rows):
    data = subprocess.run([ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8', deck.HERE/'audio.py'],
                          check=True, stdout=subprocess.PIPE, timeout=240, stdin=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW).stdout.splitlines()
    for raw, r in zip(data, rows, strict=True):
        mode, key, edge, digest, body = json.loads(raw)
        pcm = b64decode(body, validate=True)
        assert (mode, key, edge, digest) == (r['mode'], r['key'], r['edge'], r['pcm'])
        assert sha256(pcm).hexdigest() == digest and len(pcm)/32 == r['ms']
        yield pcm


def check():
    from types import SimpleNamespace
    job = dict(id=1, ready=90., ready_id=3, match=True, epoch=2, segment=('a',), last=3, full='a b')
    r = SimpleNamespace(epoch=2, revision=4)
    assert compatible(job, r, 'a b c') and not compatible(job, r, 'a x')
    a = dict(id=4, seq=4, epoch=2, words='a b c', published=100, start=101, end=115, job=1)
    b = dict(id=5, seq=5, epoch=2, words='a b c d', published=200, start=202, end=219, job=1)
    assert pair(job, a, b) and not pair(job | dict(ready=100), a, b)
    assert not pair(job | dict(ready_id=4), a, b)
    for edit in (dict(id=6), dict(seq=6), dict(epoch=3), dict(words='a b d'), dict(job=2), dict(published=115)):
        assert not pair(job, a, b | edit)
    w = dict(seq=1, at=220, mature=370, job=0)
    row = dict(ms=600, released=601, trace=[dict(until=500)], updates=[(0,), (370,)], windows=[w])
    score_windows(row)
    assert w['zero'] and not w['reserved']
    row['updates'][1] = (371,)
    score_windows(row)
    assert w['reserved']


@contextmanager
def activity(pid):
    """PID-scoped PDH compute samples across clip intervals. No adapter claims."""
    import win32pdh as pdh
    query = pdh.OpenQuery()
    try:
        entries = {}
        try:
            names = pdh.EnumObjectItems(None, None, 'GPU Engine', pdh.PERF_DETAIL_WIZARD)[1]
            for name in set(names):
                if name.startswith(f'pid_{pid}_') and 'Compute' in name:
                    entries[name] = pdh.AddCounter(query, rf'\GPU Engine({name})\Utilization Percentage')
            if entries:
                pdh.CollectQueryData(query)
        except pdh.error:
            entries.clear()

        def sample():
            out = {}
            if entries:
                try:
                    pdh.CollectQueryData(query)
                    for name, handle in entries.items():
                        out[name] = pdh.GetFormattedCounterValue(handle, pdh.PDH_FMT_DOUBLE)[1]
                except (pdh.error, pdh.counter_status_error):
                    return {}
            return out

        yield sample
    finally:
        pdh.CloseQuery(query)


def run(rows, gold):
    import prepare
    import startup_trace as harness
    import ort
    from desk_resident import Engine, PRIME
    import desk_session
    from next_giga import Worker
    import next_audio
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    assert harness.APP == APP and next_audio.MAX_AGE == .85 and next_audio.FRAME_SAMPLES == 640
    for stem in FILES:
        assert Path(sys.modules[stem].__file__).resolve() == APP/'src'/(stem+'.py')
    name = ROOT/'.local'/f'parallel-{time_ns()}.jsonl'
    resources = name.with_suffix('.resources.jsonl')
    print(name, resources, flush=True)
    results = []
    with harness.exclusive():
        pcm = list(render(rows))
        assert len(pcm) == 80
        m = harness.memory()
        print('verified_pcm', len(pcm), m, flush=True)
        assert m['available'] > 9200 and m['headroom'] > 8500
        predict = ort.load(p.GRAPH)
        with resources.open('x', encoding='utf8', newline='\n') as journal:
            trace = harness.Trace(journal)
            thread = Thread(target=trace.sample)
            thread.start()
            try:
                with Engine('vulkan') as engine, closing(Worker(desktop=True)) as worker:
                    engine.prime(PRIME)
                    with trace.lock:
                        trace.children.extend([('language', engine.proc), ('speech', worker.proc)])
                    processes = dict(host=harness.psutil.Process(),
                                     language=harness.psutil.Process(engine.proc.pid),
                                     speech=harness.psutil.Process(worker.proc.pid))

                    def used():
                        result = {}
                        for k, proc in processes.items():
                            t = proc.cpu_times()
                            result[k] = t.user+t.system
                        return result

                    print('ready', engine.backend, harness.memory(), flush=True)
                    with activity(engine.proc.pid) as sample, name.open('x', encoding='utf8', newline='\n') as out:
                        for old, wave in zip(rows, pcm, strict=True):
                            m = harness.memory()
                            assert min(m['available'], m['headroom']) > 480, m
                            assert not trace.external and not trace.error, (trace.external, trace.error)
                            trace.log('clip', mode=old['mode'], key=old['key'])
                            sample()
                            before = used()
                            result = present(worker, predict, engine, wave, desk_session, prepare)
                            result['cpu_seconds'] = {k: v-before[k] for k, v in used().items()}
                            result['compute_percent'] = sample()
                            result.update({k: old[k] for k in ('mode', 'key', 'kind', 'speed', 'pause',
                                                               'edge', 'pcm', 'pin', 'identity')})
                            score_windows(result)
                            print(json.dumps(result, ensure_ascii=False, allow_nan=False), file=out, flush=True)
                            results.append(result)
                            print(result['mode'], result['key'], 'peak', round(result['peak'], 2),
                                  'jobs', len(result['trace']), 'pairs', len(result['windows']),
                                  'complete', result['complete'], flush=True)
                            if result['trace']:
                                with trace.stage('forget'):
                                    engine.forget()
                            if not result['complete']:
                                raise RuntimeError('Interrupted clip. Incomplete run fails the screen.')
            finally:
                trace.stop.set()
                thread.join()
                print('samples', trace.samples, 'external', trace.external, 'monitor', trace.error, flush=True)
        assert trace.samples and not trace.external and not trace.error and harness.descendants_clear()
    assert len(results) == 80 and sum(r['frames'] for r in results) == 10920
    summarize(results, gold)
    for path in (name, resources):
        print(path.name, sha256(path.read_bytes()).hexdigest(), flush=True)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    assert sys.argv[1:] in (['--check'], ['--live'])
    sys.addaudithook(offline)
    check()
    data, labels = metadata()
    if sys.argv[1:] == ['--live']:
        run(data, labels)
