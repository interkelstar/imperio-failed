"""Installed 0.2.31 listening and draft publication only. No desktop calls."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from time import perf_counter_ns, time_ns
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
COMMON = HERE.parent/'hypotheses'
sys.path.insert(0,str(HERE))
try:
    import panel
    from panel import DEV, FRAME, LOCAL, SEAL, VOICE, check, digest
finally:
    sys.path.pop(0)
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
HOST = APP/'.local/py/python.exe'
INV = LOCAL/'delivery/release-w9yz8iiz/installed.json'
INSTALL = 'b3cf9cab24b2d285e08dc4d9219edc747f7e19a11ea188c68c8af89ef9cf58ae'
SOURCE = 'd4e3dcd1a7ec3aa44ed49147e1165ef0a8573ad5'
PAIR = 'b5f821f9e2103cd9c090bbb370f1653a26ef6cd9c492592fc48c00db0b4f3d49'
METRICS = 'fa20d30eb3d2afded5341885a1c4bed519154d8c217470f6cdab1353c0bebfcd'
SERVICE = '.local/desk-engine/signed/llama-app.exe'
NAMES = {'llama-app.exe','llama-server.exe'}
FILES = ('audio.json','rows.jsonl','resources.jsonl','summary.json')


def imports():
    check(panel.HERE == HERE and digest(COMMON/'pair31.py') == PAIR
          and digest(COMMON/'compare31.py') == METRICS)
    sys.path[:0] = [str(HERE),str(COMMON)]
    try:
        import pair31
        _, h, metrics = pair31.harness()
        import score
    finally:
        del sys.path[:2]
    check(Path(score.__file__).resolve() == HERE/'score.py' and score.stats is metrics.stats
          and h.APP == APP and h.LOCAL == LOCAL and h.FRAME == FRAME)
    pair31.bind(h, INV, INSTALL, SOURCE)
    sys.addaudithook(h.offline)
    return h, score


def stamp(h):
    scripts = {name:sha256((HERE/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
               for name in ('panel.py','score.py','run.py','checks.py','protocol.md','reservation.md')}
    return dict(inventory=INSTALL, source=SOURCE, reservation=SEAL, voice=VOICE, seed=panel.SEED,
                scripts=scripts, pair=PAIR, metrics=METRICS, startup_trace=h.TRACE,
                replay=digest(COMMON/'replay.py'), references=digest(COMMON/'references.py'))


def subject():
    check(digest(INV) == INSTALL)
    inv = json.loads(INV.read_bytes())
    files = inv['files']
    check(inv['version']=='0.2.31' and {n for n in files if Path(n).name.lower() in NAMES} == {SERVICE})
    check({'src/desk_session.py','src/desk_access.py','src/next_giga.py','src/desk_intent.py',
           'src/desk_actions.py','src/desk_engine.py','.local/py/python.exe','bin/Imperio.exe'} <= files.keys())
    identity = dict(inventory=INSTALL, version=inv['version'], product=inv['product'],
                    host=files['bin/Imperio.exe'], service=files[SERVICE], verified_files=len(files))
    return identity, files


def inventory(path, expected, full):
    check(path == INV and expected == INSTALL and APP.resolve(strict=True) == APP)
    identity, files = subject()
    for name,pin in files.items():
        if full or name == SERVICE or name.startswith(('src/','bin/','.local/py/python')):
            target = APP/name
            check(target.resolve(strict=True).is_relative_to(APP) and digest(target) == pin,
                  'Installed file mismatch '+name)
    return identity


def inspect_service(engine, records):
    import psutil
    if hasattr(psutil.process_iter,'cache_clear'):
        psutil.process_iter.cache_clear()
    found = {p.info['pid']:p.info['name'].lower() for p in psutil.process_iter(['pid','name'])
             if (p.info['name'] or '').lower() in NAMES}
    if engine is None:
        check(not found, 'Competing service')
        records.append(dict(phase='empty', passed=True))
    else:
        proc = engine.proc
        check(proc is not None and proc.poll() is None and found == {proc.pid:Path(SERVICE).name}
              and Path(psutil.Process(proc.pid).exe()).resolve() == APP/SERVICE
              and engine.backend == 'vulkan', 'Unexpected inference service')
        records.append(dict(phase='owned', passed=True))


def present(h, api, access, worker, engine, retrieval, browser, wave, clip):
    # Keep the instrumented Session stores, decoder exchange and 40 ms
    # schedule from pair31. Observe acoustic epoch changes at feed return.
    frames, log, d = len(wave)//FRAME, h.Journal(), clip['scene']
    epochs = []

    class Observed(h.measured(api.Session, log)):
        def feed(self, pcm):
            super().feed(pcm)
            if not epochs or self.epoch != epochs[-1][1]:
                epochs.append([log.ms(),self.epoch])

    scene = panel.scene(access,d,api.clock)
    context = api.context_for(scene)
    check(context == panel.context(d['kind']) and browser == scene.window.browser)
    s = Observed(scene.window, worker, lambda: (engine,retrieval), report=log.report)
    s.scene, s.flushed = scene, h.Flush()
    with patch.object(worker,'exchange',log.observe(worker.exchange,frames)):
        log.start = perf_counter_ns()
        try:
            for fn in (s._listen,s._infer):
                thread = Thread(target=s._safe,args=(fn,),name=fn.__name__)
                thread.start()
                s.threads.append(thread)
            release, timeout = h.deliver(s,wave,log)
        finally:
            s.cancel()
            s.join()
    check(not s.sent and not s.count and s.jobs.empty(), 'Unexpected dispatch')
    flushed = (s.flushed.at-log.start)/1e6 if s.flushed.is_set() else None
    speech, proposals = log.publications()
    for item, (_,p,live,epoch,_,_) in zip(proposals,log.proposals,strict=True):
        item.update(exact=p.source.same_input(live) and p.source.epoch==epoch, epoch=epoch)
    row = dict(context=context, frames=frames, duration=clip['duration_ms'], expected_sha=clip['sha256'],
               decoded_sha=log.decoded.hexdigest(), padding=log.padding, samples=s.captured_samples,
               decoded=s._decoded_samples, release=release, flushed=flushed, epoch=s.epoch, epochs=epochs,
               timeout=timeout, faults=log.faults, audio=log.audio, lag=log.lag, wire=log.wire,
               speech=speech, proposals=proposals, sent=s.sent, count=s.count, empty_jobs=s.jobs.empty())
    s.discard()
    return row


def render(h, guard, folder, deck, info):
    mem = guard.memory()
    check(mem['available'] > 9200 and mem['headroom'] > 8500, 'Insufficient free memory')
    process = subprocess.run([DEV,'-I','-B','-X','utf8',HERE/'panel.py','--render'],
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=300,
                             creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    bank = json.loads(process.stdout)
    waves, clips = panel.unpack(deck,bank)
    h.write(folder/'audio.json',bank)
    for key,d in deck.items():
        info[key] = dict(clips[key],scene={k:d[k] for k in ('title','labels','state','kind')})
    return waves


def progress(row,suite):
    # The inherited progress printer has two result fields. Keep them
    # private until the full run has ended. Do no scoring between clips.
    return dict(final='withheld', after_end_ms='withheld')


def run(h,score,deck):
    check(Path(sys.executable).resolve() == HOST and all(Path(p).resolve().is_relative_to(APP)
          for p in sys.path), 'Use the installed interpreter')
    sys.path.insert(0,str(HERE.parent/'revision'))
    try:
        import startup_trace as guard
    finally:
        sys.path.pop(0)
    check(guard.HERE == HERE.parent/'revision/startup_trace.py' and guard.APP == APP)
    folder = LOCAL/f'strata-{time_ns()}'
    suite, info = SimpleNamespace(TASKS=tuple(deck)), {}
    c = SimpleNamespace(inventory=inventory,APP=APP,base=SimpleNamespace(PYTHON=HOST),
                        service=SimpleNamespace(inspect_service=inspect_service))
    with guard.exclusive():
        folder.mkdir()
        print(folder,flush=True)
        before = stamp(h)
        with (patch.object(h,'present',lambda *a:present(h,*a)),
              patch.object(h.ref,'render',lambda *_:render(h,guard,folder,deck,info)),
              patch.object(h.ref,'score',progress)):
            rows, evidence = h.live(c,suite,info,guard,folder)
        check(before == stamp(h) and deck == panel.load())
        h.write(folder/'summary.json',score.summarize(deck,rows,info))
        hashes = {f:digest(folder/f) for f in FILES}
        h.write(folder/'manifest.json',dict(before, **evidence, files=hashes))
    audit(h,score,deck,folder)


def audit(h,score,deck,folder):
    folder = folder.resolve(strict=True)
    check(folder.parent == LOCAL and folder.name.startswith('strata-') and folder.name[7:].isdigit())
    meta = json.loads((folder/'manifest.json').read_bytes())
    identity, files = subject()
    check(meta['backend']=='vulkan' and meta['subject']==identity
          and all(meta[k]==v for k,v in stamp(h).items())
          and meta['files']=={n:digest(folder/n) for n in FILES})
    check({'desk_engine','desk_session','desk_intent','desk_resident','next_giga'} <= meta['modules'].keys()
          and all(files['src/'+n+'.py']==v for n,v in meta['modules'].items()))
    check(all(r['passed'] for r in meta['services']) and [r['phase'] for r in meta['services']]
          == ['empty']+['owned']*(1+len(deck)*2)+['empty'])
    trace = list(map(json.loads,(folder/'resources.jsonl').read_bytes().splitlines()))
    closed = trace[-1]
    check(closed['event']=='closed' and closed['descendants_clear'] and closed['samples']
          and not closed['external'] and not closed['sample_error']
          and None not in closed['codes'].values() and len(closed['codes'])>=2)
    check([t['key'] for t in trace if t['event']=='clip']==list(deck)
          and sum(t['event']=='forget_end' for t in trace)==len(deck))
    _, info = panel.unpack(deck,json.loads((folder/'audio.json').read_bytes()))
    rows = list(map(json.loads,(folder/'rows.jsonl').read_bytes().splitlines()))
    summary = score.summarize(deck,rows,info)
    check(summary==json.loads((folder/'summary.json').read_bytes()))
    print('audited',digest(folder/'manifest.json'),'frames',summary['frames'],
          'outcomes',summary['groups']['all']['outcomes'],flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--audit', type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    h, score = imports()
    deck = panel.load()
    subject()
    stamp(h)
    if args.check:
        sys.path.insert(0,str(HERE))
        try:
            import checks
        finally:
            sys.path.pop(0)
        checks.inert(h,score,deck)
        return print('Commitment, inventory receipt and inert checks passed')
    if args.run:
        return run(h,score,deck)
    audit(h,score,deck,args.audit)


if __name__ == '__main__':
    main()
