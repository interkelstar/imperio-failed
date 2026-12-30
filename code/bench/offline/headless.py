"""Verify installed speech, retrieval and planning with offline guards, no desktop authority."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
from time import monotonic
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent,HERE.parents[1]
MEDIA = ROOT/'.local/delivery/release-su3ld_pp/installed.json'
PIN = 'f7a7e5f4673a194921df0c5ca8cf06e3435b88ca32fe6af41acc37697e66d7ef'
KEYS = {
    'b2101': ('f3393dcab54043ced26aa06c42b30e16d25dc281b5d51f7f514739126aba50f5',1980,['next']),
    'b2112': ('2453b1162d53e0cfe2d070ec42335f28af0ca816c32f196c70a7b7f75fbf42b6',4590,[]),
}


def offline_subject(folder,root,long):
    # The host socket guard and child launch allowlist are already in effect.
    assert not long
    assert Path(sys.executable).resolve()==root/'bin/Imperio.exe'
    sys.path[:0] = [str(BENCH/'revision'),str(BENCH/'demand_prime'),str(BENCH/'hypotheses')]
    import startup_trace as obs
    from wake_guard import Watch, initial
    import pair31
    _,h,_ = pair31.harness()
    sys.addaudithook(h.offline)
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import desk_session as api
    import desk_access as access
    import desk_keys
    assert h.BLOCK.isdisjoint(sys.modules)
    assert all(Path(m.__file__).resolve()==root/'src'/(n+'.py') for n,m in list(sys.modules.items())
               if n.startswith(('desk_', 'next_')) and getattr(m,'__file__',None))
    initial(obs)
    assert obs.descendants_clear()
    rows = []
    offers = []
    offer = getattr(api.Session,'_offer_draft',None)
    def observe(session,proposal):
        accepted = offer(session,proposal)
        offers.append(dict(accepted=accepted,source=proposal.source.revision,
                           complete=proposal.complete,ops=[o.op for o in proposal.orders]))
        return accepted

    class Observed(h.Journal):
        def publications(self):
            speech,proposals = super().publications()
            for entry,(_,draft,live,_,_,_) in zip(proposals,self.proposals,strict=True):
                source,prior = draft.source,draft.prior
                entry.update(exact=source.same_input(live),chars=len(source.words),
                             prior_ops=[o.op for o in prior.orders] if prior else [],
                             extending=bool(prior and api.extension(prior.source.words,source.words)),
                             blocked=bool(source.quoted or api.freeze(source.words) or '?' in source.words),
                             early_kind=bool(draft.orders and draft.orders[0].op in (*api.EARLY,'tab')))
            return speech,proposals
    with (folder/'samples.jsonl').open('x',encoding='utf8') as journal:
        trace = obs.Trace(journal)
        guard = Watch(obs,trace)
        sample = Thread(target=trace.sample)
        monitor = Thread(target=guard.supervise)
        sample.start()
        monitor.start()
        try:
            with ExitStack() as stack:
                stack.enter_context(patch.object(h,'Journal',Observed))
                if offer:
                    stack.enter_context(patch.object(api.Session,'_offer_draft',observe))
                for name in ('begin','_observe','_decide','_watch','_prepare','_rank','_dispatch','_apply'):
                    stack.enter_context(patch.object(api.Session,name,h.reject))
                for name in ('execute','Access','ground'):
                    stack.enter_context(patch.object(api,name,h.reject))
                stack.enter_context(patch.object(desk_keys,'Input',h.reject))
                stack.enter_context(patch.object(access.Window,'valid',h.reject))
                trace.install(stack,runtime)
                guard.pool = pool = runtime.Resident()
                stack.callback(pool.close)
                pool.request(True)
                guard.wait(pool.ready,90)
                assert pool.available() and pool.engine.backend=='vulkan'
                assert pool.worker.proc.poll() is None
                assert len(trace.children)==2
                for key,(expected,duration,ops) in KEYS.items():
                    offers.clear()
                    wave = (folder/(key+'.pcm')).read_bytes()
                    assert sha256(wave).hexdigest()==expected
                    guard.deadline = monotonic()+60
                    row = h.present(api,access,pool.worker,pool.engine,pool.retrieval,True,wave,
                                    dict(duration_ms=duration,sha256=expected))
                    guard.check()
                    frames = len(wave)//1280
                    assert row['decoded_sha']==expected and len(row['audio'])==row['frames']==frames
                    assert row['samples']==row['decoded']==len(wave)//2
                    assert not row['timeout'] and not row['faults'] and row['flushed'] is not None
                    reading = row['speech'][-1]['value']
                    draft = row['proposals'][-1]
                    assert reading['sealed'] and not reading['lost_guard']
                    assert draft['current'] and draft['complete'] and draft['revision']==reading['revision']
                    assert draft['ops']==ops
                    active = [p for p in row['proposals'] if h.ref.active(p['ops'])]
                    # Preserve a failed semantic verdict while still checking
                    # slot erasure, both network guards and child termination.
                    h.write(folder/(key+'.json'),row['proposals'])
                    withheld = []
                    if offer:
                        h.write(folder/(key+'-producer.json'),offers)
                        actual = [(p['revision'],p['ops'],p['complete']) for p in row['proposals']]
                        sent = [(p['source'],p['ops'],p['complete']) for p in offers if p['accepted']]
                        assert actual==sent and all(p['exact'] for p in row['proposals'])
                        withheld = [p for p in offers if not p['accepted'] and h.ref.active(p['ops'])]
                    age = max(x['age_ms'] for x in row['audio'])
                    assert age<=850
                    rows.append(dict(key=key,frames=frames,age_ms=age,delay_ms=draft['ms']-duration,
                                     private_active=len(withheld),published_active=len(active),
                                     unexpected=len(active)+len(withheld) if not ops else 0))
                    pool.erase()
                    guard.wait(pool.clean,15)
                    assert pool.available()
        finally:
            trace.stop.set()
            monitor.join()
            sample.join()
            codes = [obs.status(p) for name,p in trace.children]
            gone = obs.descendants_clear()
            trace.log('end',gone=gone,codes=codes,minimum=guard.bounds,
                      samples=trace.samples,external=trace.external,error=trace.error,guard=guard.failure)
            guard.check()
            assert gone and None not in codes and trace.samples
    assert h.BLOCK.isdisjoint(sys.modules)
    h.write(folder/'completed.json',rows)


def controller(run,media,pin,version):
    sys.path[:0] = [str(HERE),str(BENCH/'revision'),str(BENCH/'hypotheses')]
    import check as policy
    import startup_trace as obs
    import pair31
    from next_child import keep_child_local
    assert Path(policy.__file__).resolve()==HERE/'check.py'
    _,h,_ = pair31.harness()
    c,suite,info = h.ref.archive()
    assert media.name=='installed.json' and media.parent.parent==ROOT/'.local/delivery'
    assert media.resolve(strict=True)==media and media.parent.name.startswith('release-')
    assert h.APP==c.APP==obs.APP==obs.INSTALLED and h.digest(media)==pin
    assert c.inventory(media,pin,True)['version']==version
    for k,(sha,duration,ops) in KEYS.items():
        assert info[k]['sha256']==sha and info[k]['duration_ms']==duration
        assert h.ref.reference(k,suite)[1]==ops
    if not run:
        print('Verified offline references and installed payload')
        return
    with obs.exclusive():
        directory = Path(tempfile.mkdtemp(prefix='isolated-offline-',dir=ROOT/'.local'))
        print(directory,flush=True)
        wave = h.ref.render(c,suite,info)
        for k in KEYS:
            (directory/(k+'.pcm')).write_bytes(wave[k])
        del wave
        env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   HF_HUB_DISABLE_TELEMETRY='1', HTTP_PROXY=policy.PROXY, HTTPS_PROXY=policy.PROXY,
                   ALL_PROXY=policy.PROXY, NO_PROXY='127.0.0.1,::1')
        for key in ('APPDATA','LOCALAPPDATA','USERPROFILE','HF_HOME','TORCH_HOME','TMP','TEMP'):
            (directory/key).mkdir()
            env[key] = str(directory/key)
        assert obs.descendants_clear()
        exe = h.APP/'bin/Imperio.exe'
        proc = subprocess.Popen([exe,'-I','-B','-X','utf8',__file__,'--host',directory,h.APP],
                                env=env,cwd=directory,creationflags=subprocess.CREATE_NO_WINDOW)
        job = None
        try:
            job = keep_child_local(proc)
            code = proc.wait(195)
        finally:
            if job:
                job.Close()
            if proc.poll() is None:
                proc.terminate()
            proc.wait(10)
        obs.check_idle()
        assert obs.descendants_clear()
        if code:
            print('Stopped',code,(directory/'failure').read_text() if (directory/'failure').exists() else '-')
            raise SystemExit(1)
        host = directory/f'host-{proc.pid}.log'
        worker, = directory.glob('worker-*.log')
        assert all(p.read_text('ascii')=='guarded\n' for p in (host,worker))
        assert c.inventory(media,pin,False)['version']==version
        data = (directory/'completed.json').read_text()
        print(data)
        print((directory/'samples.jsonl').read_text().splitlines()[-1])
        print('Guarded both interpreters',h.digest(directory/'samples.jsonl'))
        if any(v['unexpected'] for v in json.loads(data)):
            raise SystemExit(2)


if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode
    args = sys.argv[1:]
    if args in (['--check'],['--live']):
        controller(args==['--live'],MEDIA,PIN,'0.2.32')
    elif len(args)==3 and args[0] in ('--check33','--live33'):
        controller(args[0]=='--live33',Path(args[1]),args[2],'0.2.33')
    elif len(args)==3 and args[0]=='--host':
        folder,app = map(Path,args[1:])
        assert folder.parent==ROOT/'.local' and folder.name.startswith('isolated-offline-')
        assert folder.resolve(strict=True)==folder
        try:
            # Import policy before any source directory is added to sys.path.
            sys.path.insert(0,str(HERE))
            import check as policy
            sys.path.pop(0)
            assert Path(policy.__file__).resolve()==HERE/'check.py'
            policy.instrument('host',folder,app,subject=offline_subject)
        except BaseException as exc:
            import traceback
            lines = [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)]
            (folder/'failure').write_text(json.dumps([type(exc).__name__,lines]),encoding='ascii')
            raise
    else:
        raise SystemExit(2)
