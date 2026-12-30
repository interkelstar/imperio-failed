"""Measure a fixed middle stack at the real speech-worker boundary on synthetic PCM."""
from base64 import b64decode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import ctypes as ct
from hashlib import sha256
import importlib.util
import json
import msvcrt
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter as clock, process_time
from types import SimpleNamespace
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
HERE, BENCH = SCRIPT.parent, SCRIPT.parents[1]
LAB = BENCH.parent/'.local'
CPU = BENCH/'rai_giga'
STAMP = '20935d54d1da97a2d50049307f1ce555cca342e1a5fe228a8c9be2b22f429f35'
COMPILE = LAB/'giga-device-v9b9y97a'
PINS = {
    'context.json':'3455c5b13dae600d557a62b0c05614622ad5e0643478947c80e868b355ff5ffb',
    'scenario_paths.json':'f5991bf47719b976bdf39c596e25048e5e83d5df7c8377f3f6137803effd684c',
    'vitisai_ep_report.json':'8e7acb76b34af75e37696761d167abcd0fa562972e3c45887e88aa61cbee0adf',
    'middle.rai':'222e385f5ebb5455d4e110e888e3ad1419ab122a6175aec662e4b4c71b3b150a',
}
sys.path.insert(0,str(HERE))
import device as d
assert Path(d.__file__)==HERE/'device.py'
assert d.digest(HERE/'device.py')=='ec49110240a28c39a897bdb7367aa7003203e28f536fa6e90703502ed995ebb5'
middle,p = d.modules()
CHUNKS = 451


@contextmanager
def handles(*fds):
    # Anonymous, single-reader pipes. Share only the two needed ends at launch.
    listed = [msvcrt.get_osfhandle(fd) for fd in fds]
    startup = subprocess.STARTUPINFO()
    startup.lpAttributeList = {'handle_list':listed}
    assert not any(os.get_handle_inheritable(handle) for handle in listed)
    try:
        for handle in listed:
            os.set_handle_inheritable(handle,True)
        yield startup, list(map(str,listed))
    finally:
        for handle in listed:
            os.set_handle_inheritable(handle,False)


def channel(handle,mode):
    number = int(handle)
    assert number>0 and ct.windll.kernel32.GetFileType(ct.c_void_p(number))==3
    fd = msvcrt.open_osfhandle(number,os.O_BINARY | (os.O_RDONLY if mode=='rb' else os.O_WRONLY))
    os.set_inheritable(fd,False)
    return os.fdopen(fd,mode)


def owned():
    work = Path.cwd()
    assert work.parent==LAB and work.name.startswith('giga-load-') and work.resolve()==work
    assert all(Path(os.environ[k])==work for k in ('USERPROFILE','TEMP','TMP','APPDATA','LOCALAPPDATA'))
    inside = ct.c_int()
    assert ct.windll.kernel32.IsProcessInJob(ct.c_void_p(-1),None,ct.byref(inside)) and inside.value
    return work


def cache(work,stage):
    assert d.digest(COMPILE/'receipt.json')=='020382b556813dffbdc6ce4844f27cc453e566570534dfe5e221526b0971073f'
    receipt = json.loads((COMPILE/'receipt.json').read_bytes())
    assert receipt['inputs']==STAMP and receipt['script']==d.digest(HERE/'device.py')
    for k,v in receipt['files'].items():
        assert d.digest(COMPILE/k)==v
    target = work/'cache/middle'
    if stage:
        target.mkdir(parents=True)
        d.stage(LAB/'giga-load-39v3smw_',STAMP,work)
    assert d.digest(work/'inputs.json')==receipt['files']['inputs.json']
    for name,row in json.loads((work/'inputs.json').read_bytes()).items():
        assert d.digest(work/name)==row['sha256']
    for name,pin in PINS.items():
        if stage:
            origin = COMPILE/'cache/middle'/name
            assert d.digest(origin)==pin
            shutil.copyfile(origin,target/name)
        assert d.digest(target/name)==pin


def serve(rx,tx,provider):
    assert sys.stdin.buffer.read(3)==b'go\n'
    work = owned()
    p.validate()
    cache(work,False)
    assert provider in (p.VAI,p.CPU)
    dlls = [os.add_dll_directory(str(q)) for q in (p.CAPI,p.SDK/'deployment')]
    import numpy as np
    import onnxruntime as ort
    import replay
    ort.disable_telemetry_events()
    assert ort.__version__=='1.30.0' and Path(ort.__file__).resolve().parent==p.CAPI.parent
    assert Path(np.__file__).resolve().parent==p.RAI/'site/numpy'
    assert {p.VAI,p.CPU}<=set(ort.get_available_providers())
    cases = replay.load(work/'cases.npz')
    # Take only the authenticated grid constants. No reference activations.
    grids = {}
    for i in range(replay.CASES):
        key = middle.key(i//4*4,i%4+1)
        geo = {k:cases[k][i].copy() for k in ('cosine','sine','mask')}
        old = grids.setdefault(key,geo)
        assert all(np.array_equal(geo[k],old[k]) for k in geo)
    assert len(grids)==18
    del cases
    session,row = d.load_graph(work,provider,p,middle,ort)
    if provider==p.VAI:
        row['placement']=d.report(work,p)
        assert row['placement']['counts']==dict(all=946,VAIML=946)
    generation,index,terminal = 0,0,False
    costs = []
    with channel(rx,'rb') as source, channel(tx,'wb') as sink:
        d.save(work/'ready.json',row)
        for _ in range(CHUNKS):
            msg = source.read(middle.MESSAGE)
            _,g,n,v = middle.HEADER.unpack_from(msg)
            raw = middle.unpack(msg,g,n,v)
            if n==0:
                assert g==generation+1 and g<=24
                generation,index,terminal = g,0,False
                state = np.zeros(middle.INPUTS['history'],dtype=np.float32)
            assert not terminal and generation==g and index==n
            data = np.frombuffer(raw,dtype='<f4').reshape(middle.INPUTS['frame'])
            assert np.isfinite(data).all() and not data[:,v:].any()
            feed = dict(frame=data,history=state,**grids[middle.key(index*4,v)])
            if not costs:
                (work/'active').write_text(str(os.getpid()),'ascii')
            then = clock()
            encoded,append = session.run(None,feed)
            elapsed = d.time_ms(then)
            if not costs:
                profile = Path(session.end_profiling()).resolve(strict=True)
                assert profile.parent==work
                events = Counter(event['args']['provider'] for event in json.loads(profile.read_bytes())
                                 if event.get('cat')=='Node' and event.get('args',{}).get('provider'))
                assert set(events)=={provider} and events[provider]>0
                row['profile']=dict(events)
            costs.append(elapsed)
            for k,value in zip(middle.OUTPUTS,(encoded,append),strict=True):
                assert value.shape==middle.OUTPUTS[k] and value.dtype==np.float32 and np.isfinite(value).all()
            state = replay.shift(state,append)
            sink.write(middle.pack(g,n,v,encoded.tobytes()))
            sink.flush()
            index += 1
            terminal = v<4
        assert generation==24
    row.update(inference_ms=costs,cpu=process_time())
    d.save(work/'provider.json',row)


def decoder(study,ref,block,rx,tx):
    assert sys.stdin.buffer.read(3)==b'GO\n'
    owned()
    assert all(Path(path).resolve().is_relative_to(BENCH.parent) for path in sys.path)
    study.check(full=True)
    raw = sys.stdin.buffer.read(12*study.MIB)
    assert len(raw) < 12*study.MIB
    bank = {k:b64decode(v,validate=True) for k,v in json.loads(raw).items()}
    assert list(bank)==list(ref) and len(bank)==24
    assert all(sha256(data).hexdigest()==ref[k]['planned_pcm'] for k,data in bank.items())
    import next_giga as g
    import hybrid
    assert Path(hybrid.__file__)==CPU/'hybrid.py' and Path(g.__file__)==BENCH.parent/'src/next_giga.py'
    model = g.load(desktop=True)
    assert Path(sys.modules['modeling_gigaam'].__file__).resolve()==study.LAB/'modeling_gigaam.py'
    warm = g.DesktopDecoder(model)
    for _ in range(12):
        warm.feed(bytes(1280))
    warm.finish()
    del warm
    order = list(bank) if block=='0' else list(reversed(bank))
    assert block in ('0','1')
    results = {}
    with channel(rx,'rb') as source, channel(tx,'wb') as sink:
        times = []
        def remote(generation,index,valid,data):
            before = clock()
            sink.write(middle.pack(generation,index,valid,data))
            sink.flush()
            answer = bytes(middle.unpack(source.read(middle.MESSAGE),generation,index,valid))
            times.append([generation,index,valid,d.time_ms(before)])
            return answer
        for arm in ('AB' if block=='0' else 'BA'):
            with hybrid.install(model,remote if arm=='B' else None) as bridge:
                before,cpu = clock(),process_time()
                stream = {k:study.transcribe(model,bank[k]) for k in order}
                wall,spent = clock()-before,process_time()-cpu
                assert bridge.calls==CHUNKS and bridge.generation==24
                results[arm] = dict(rows=[stream],mode=arm,cpu=spent,wall=wall)
    assert len(times)==CHUNKS
    print(json.dumps(dict(results=results,ipc=times,state=study.fingerprint(model)),allow_nan=False))


def device_env(work):
    win = Path(os.environ['SystemRoot'])
    env = {k:os.environ[k] for k in ('SystemRoot','WINDIR','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS')}
    env.update({k:str(work) for k in ('TEMP','TMP','LOCALAPPDATA','APPDATA','HOME','USERPROFILE')})
    env.update(PATH=f'{p.CAPI};{p.SDK / "deployment"};{win / "System32"};{win}',
               RYZEN_AI_INSTALLATION_PATH=str(p.SDK),XLNX_ONNX_EP_REPORT_FILE=p.REPORT,
               DO_NOT_TRACK='1',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
    env.update({k:'http://127.0.0.1:1' for k in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')})
    return env


def run_pair(study,bank,block,provider):
    import cached
    import startup_trace
    work = Path(tempfile.mkdtemp(prefix='giga-load-',dir=LAB))
    print(work,provider,block,flush=True)
    assert not startup_trace.psutil.Process().children()
    p.resources(8)
    for path,expected in p.PINS.items():
        assert d.digest(path)==expected
    cache(work,True)
    with ExitStack() as cleanup:
        ends = set()
        def drop(*fds):
            for fd in fds:
                ends.remove(fd)
                os.close(fd)
        cleanup.callback(lambda: drop(*tuple(ends)))
        def pipe():
            pair = os.pipe()
            ends.update(pair)
            return pair
        receive,send = pipe()
        result,reply = pipe()
        log = cleanup.enter_context((work/'worker.log').open('xb'))
        pool = cleanup.enter_context(ThreadPoolExecutor(max_workers=2))
        with handles(receive,reply) as (info,args):
            proc = subprocess.Popen([str(p.PY),'-I','-B','-X','utf8','-X','faulthandler',str(SCRIPT),
                                     '--serve',*args,provider],
                                    cwd=work,env=device_env(work),stdin=subprocess.PIPE,
                                    stdout=log,stderr=subprocess.STDOUT,startupinfo=info,close_fds=True,
                                    creationflags=subprocess.CREATE_NO_WINDOW)

        def stop():
            if proc.poll() is None:
                proc.kill()
            proc.wait(8)

        cleanup.callback(stop)
        drop(receive,reply)
        job = pool.submit(p.supervise,proc,220)
        def wait_for(name):
            path = work/name
            deadline = clock()+100
            while clock()<deadline:
                if job.done():
                    job.result()
                    raise RuntimeError('Premature exit')
                if path.is_file() and path.stat().st_size:
                    return path
                d.sleep(.08)
            raise TimeoutError(name)

        def observe():
            assert int(wait_for('active').read_text('ascii'))==proc.pid
            return cached.monitor(SimpleNamespace(pid=os.getpid()),proc.pid)

        wait_for('ready.json')
        measured = pool.submit(observe) if provider==p.VAI else None
        class Speech(subprocess.Popen):
            def __init__(self,cmd,**params):
                with handles(result,send) as (info,args):
                    super().__init__(cmd+args,**params,startupinfo=info,close_fds=True)
                drop(result,send)
        transport = SimpleNamespace(PIPE=subprocess.PIPE,Popen=Speech,CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
        with patch.object(study,'subprocess',transport),patch.object(study,'__file__',str(SCRIPT)):
            raw, budget = study.spawn(work,'speech',args=[str(block)],bank=bank)
        job.result(timeout=12)
        peaks = measured.result(timeout=5) if measured else {}
        if measured:
            assert any('_0x000153e1_' in k.lower() and v>0 for k,v in peaks.items())
        data = json.loads(raw)
        assert not proc.returncode
    assert startup_trace.descendants_clear()
    device = json.loads((work/'provider.json').read_bytes())
    assert len(device['inference_ms'])==len(data['ipc'])==CHUNKS
    assert len({g for g,*_ in data['ipc']})==24
    data.update(device=device,peaks=peaks,monitor=budget)
    return work,data


def review(data,reference,profile):
    a,b = (data['results'][k] for k in 'AB')
    assert data['state']==reference['state']
    summary = {}
    differences = Counter()
    for arm in (a,b):
        rows, = arm['rows']
        feeds,finishes = [],[]
        assert len(rows)==len(reference['rows'][0])==24
        for key,row in rows.items():
            baseline = reference['rows'][0][key]
            for field in ('packets','final','rescore'):
                if arm is a or field=='rescore':
                    assert row[field]==baseline[field], (arm['mode'],key,field)
            if arm is b:
                changes = [int(x[0]!=y[0]) for x,y in zip(row['packets'],baseline['packets'],strict=True)]
                markers = [int(x[1:]!=y[1:]) for x,y in zip(row['packets'],baseline['packets'],strict=True)]
                differences.update(packets=sum(changes),markers=sum(markers),clips=int(any(changes)),
                                   final=int(row['final'][0]!=baseline['final'][0]),
                                   final_markers=int(row['final'][1:]!=baseline['final'][1:]))
            assert len(row['feed_ms'])==len(row['packets'])
            # 40 ms packet five supplies the first live 160 ms encoder block.
            feeds.extend(row['feed_ms'][4:-4:4])
            finishes.append(row['finish_ms'])
        assert len(feeds)==403
        def describe(values):
            return profile.describe([round(v*1e6) for v in values])
        summary[arm['mode']] = dict(active=describe(feeds),finish=describe(finishes),
                                    wall=arm['wall'],cpu=arm['cpu'])
    return dict(arms=summary,differences=dict(differences),peaks=data['peaks'],
                dispatch=describe([t[-1] for t in data['ipc']]),
                model=describe(data['device']['inference_ms']))


def main(args):
    if args[:1]==['--serve']:
        return serve(*args[1:])
    spec = importlib.util.spec_from_file_location('study_cpu',CPU/'run.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    study,ref = module.setup()
    if args[:2]==['--child','speech']:
        return decoder(study,ref,*args[2:])
    assert args in (['--check'],['--live'])
    sys.path[:0] = [str(BENCH/'revision'),str(BENCH/'rai_motion'),str(study.ACOUSTIC)]
    import startup_trace
    import cached
    import recover
    assert Path(recover.controller.__file__)==study.ACOUSTIC.parent/'run.py'
    assert list(recover.verify_selection()[0])==list(ref)
    assert d.digest(LAB/'giga-load-tlidrm59/0-stock.json')==module.STOCK
    base = json.loads((LAB/'giga-load-tlidrm59/0-stock.json').read_bytes())
    study.verify([base])
    middle.check()
    paths = [SCRIPT,CPU/'hybrid.py',CPU/'run.py']
    scripts = {str(f.name):d.digest(f) for f in paths}
    assert scripts['hybrid.py']=='e2e3848b89b43c14e1f991afd6ebab9f9781561d695b5c7a26fbfb0120549e95'
    print(scripts,flush=True)
    if args==['--check']:
        return
    with startup_trace.exclusive():
        study.check(full=True)
        out = Path(tempfile.mkdtemp(prefix='giga-load-',dir=LAB))
        print('Manifest folder',out,flush=True)
        bank,renders = study.clips(ref,out)
        files = {}
        for provider, block in ((p.VAI,0),(p.CPU,0),(p.VAI,1)):
            assert all(d.digest(f)==scripts[f.name] for f in paths)
            work,data = run_pair(study,bank,block,provider)
            data['summary']=review(data,base,module.profile_cpu)
            dest = work/'trial.json'
            d.save(dest,data)
            files[work.name]=d.digest(dest)
            print(work.name,files[work.name],data['summary'],flush=True)
        assert all(d.digest(f)==scripts[f.name] for f in paths)
        d.save(out/'verified.json',dict(cpu=module.STOCK,scripts=scripts,renders=renders,files=files))
        print('Verified',d.digest(out/'verified.json'))


if __name__=='__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise SystemExit('Run with -I -B -X utf8')
    main(sys.argv[1:])
