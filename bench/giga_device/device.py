"""Profile the fixed GigaAM middle block in a separate Ryzen AI 1.9 job."""
from collections import Counter
import ctypes as ct
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from time import perf_counter as clock, sleep
from types import SimpleNamespace


SCRIPT = Path(__file__).resolve()
BENCH = SCRIPT.parents[1]
LAB = BENCH.parent/'.local'
PINS = {
    'revision/startup_trace.py':'BFB35F398098AC4F4A3CAB131F5B42F7F52AF791F0127759F64E437EE8CDE7B9',
    'rai_giga/replay.py':'99553980718CFE4A0FE7FE74131D8223C3730D37913ACC4465D4B323BB2E0A7E',
    'rai_giga/middle.py':'1798C6D42D88637E20EC8C1778AAFDB1A0ACDF9C8752CF94A627C98B990439EA',
    'rai_motion/probe.py':'B54AD8B2DFE4A483F22142B627C70ADE0451AF2C5C5687B2562359A70838F55B',
    'rai_motion/cached.py':'39DF2DB1B8D0D975ACA921320D779AED78B2F8D9969D644C3875DC0D1AC36A76',
}


def digest(path):
    assert path.resolve(strict=True)==path
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def modules():
    for path, pin in PINS.items():
        assert digest(BENCH/path).upper()==pin
    sys.path[:0] = [str(BENCH/'rai_motion'),str(BENCH/'rai_giga')]
    try:
        import middle
        import replay
        assert Path(replay.__file__)==BENCH/'rai_giga/replay.py'
        assert (middle.INPUTS,middle.OUTPUTS)==(replay.INPUTS,replay.OUTPUTS)
        import probe
        assert Path(middle.__file__)==BENCH/'rai_giga/middle.py'
        assert Path(probe.__file__)==BENCH/'rai_motion/probe.py'
        return middle,probe
    finally:
        del sys.path[:2]


def save(path,data):
    with path.open('x',encoding='utf8') as f:
        json.dump(data,f,allow_nan=False)


def time_ms(start):
    return round((clock()-start)*1000,4)


def load_graph(work, ep, p, middle, ort):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    opts.add_session_config_entry('session.inter_op.allow_spinning','0')
    opts.enable_profiling = True
    opts.profile_file_prefix = str(work/ep)
    params = {} if ep==p.CPU else dict(cache_dir=str(work/'cache'),cache_key='middle',
                                       enable_cache_file_io_in_mem='0')
    start = clock()
    session = ort.InferenceSession(str(work/'fp32.onnx'),sess_options=opts,providers=[ep],
                                   provider_options=[params],enable_fallback=0)
    load_ms = time_ms(start)
    session.disable_fallback()
    devices = session.get_providers()
    assert devices[0]==ep and set(devices)<={p.CPU,ep}
    for actual, expected in ((session.get_inputs(),middle.INPUTS),(session.get_outputs(),middle.OUTPUTS)):
        assert [(a.name,a.type,tuple(a.shape)) for a in actual]==[(k,'tensor(float)',v) for k,v in expected.items()]
    return session,dict(load_ms=load_ms,providers=devices)


def report(work,p):
    paths = list((work/'cache').rglob(p.REPORT))
    assert len(paths)==1 and paths[0]==paths[0].resolve(strict=True)
    data = json.loads(paths[0].read_bytes())
    totals = {r['name']:r['nodeNum'] for r in data['deviceStat']}
    assert len(data['deviceStat'])==len(totals)
    nodes = Counter(n['device'] for n in data['nodeStat'])
    assert totals['all']==sum(nodes.values()) and totals['all']>0
    assert {k:n for k,n in totals.items() if k!='all' and n}==dict(nodes)
    detail = dict(counts=totals, subgraphs=data.get('subgraphStat'),
                  cpu_ops=dict(Counter(n['opType'] for n in data['nodeStat'] if n['device']=='CPU')),
                  digest=digest(paths[0]))
    context = paths[0].with_name('context.json')
    if 'VAIML' in nodes:
        assert set(nodes)<={'CPU','VAIML'} and context.resolve(strict=True)==context
        tree = json.loads(context.read_bytes())
        detail['partitions'] = [len(d['nodes']) for d in tree['metaDef']]
        detail['stx'] = any(i.get('vaimlConfig',{}).get('device')=='stx' for i in tree['config']['passes'])
        assert detail['stx'] and sum(detail['partitions'])==nodes['VAIML']
        assert detail['subgraphs']==[{'device':'VAIML','count':len(detail['partitions'])}]
    return detail


def worker(work,middle,p):
    assert work.parent==LAB and work.name.startswith('giga-device-') and sys.stdin.buffer.readline()==b'go\n'
    member = ct.c_int()
    assert ct.windll.kernel32.IsProcessInJob(ct.c_void_p(-1),None,ct.byref(member)) and member.value
    p.validate()
    pins = json.loads((work/'inputs.json').read_bytes())
    for name in ('fp32.onnx','fp32.bin','cases.npz'):
        assert digest(work/name)==pins[name]['sha256']
    handles = [os.add_dll_directory(str(d)) for d in (p.CAPI,p.SDK/'deployment')]
    import numpy as np
    import onnxruntime as ort
    ort.disable_telemetry_events()
    assert ort.__version__=='1.30.0' and Path(ort.__file__).resolve().parent==p.CAPI.parent
    assert Path(np.__file__).resolve().parent==p.RAI/'site/numpy'
    assert {p.VAI,p.CPU}<=set(ort.get_available_providers())
    import replay
    bank = replay.load(work/'cases.npz')
    for ep in (p.CPU,p.VAI):
        print('Start',ep,flush=True)
        session,row = load_graph(work,ep,p,middle,ort)
        feed = {k:bank[k][0] for k in middle.INPUTS}
        start = clock()
        session.run(None,feed)
        row['first_ms'] = time_ms(start)
        trace = Path(session.end_profiling()).resolve(strict=True)
        assert trace.parent==work
        events = Counter(event['args']['provider'] for event in json.loads(trace.read_bytes())
                         if event.get('cat')=='Node' and event.get('args',{}).get('provider'))
        row['profile'] = dict(events)
        if ep==p.VAI:
            row['placement'] = report(work,p)
        save(work/(ep+'-initial.json'),row)
        print(ep,row,flush=True)
        assert events[ep]>0 and set(events)<={ep,p.CPU}
        if ep==p.VAI:
            assert any(row['placement']['counts'].get(k,0) for k in ('NPU','VAIML'))
            if 'partitions' in row['placement']:
                assert events[ep]==len(row['placement']['partitions'])
        row.update(replay.verify(session,bank))
        for mode in ('direct','rollout'):
            print(ep,mode,{k:v for k,v in row[mode].items() if k!='rows'},flush=True)
        save(work/(ep+'.json'),row)
        if ep==p.CPU:
            assert row['passed']
        else:
            (work/'active').write_text(str(os.getpid()),'ascii')
            end = clock()+7
            n = 0
            while clock()<end:
                session.run(None,feed)
                n += 1
            save(work/'load.json',dict(calls=n))
        del session


def stage(source,pin,work):
    assert source.parent==LAB and source.name.startswith('giga-load-')
    assert source==source.resolve(strict=True) and digest(source/'result.json')==pin
    meta = json.loads((source/'result.json').read_bytes())
    assert meta['pass_cpu'] is True and meta['cases']==44
    assert digest(source/'comparison.json')==meta['comparison']
    assert meta['pins']['middle.py']==digest(BENCH/'rai_giga/middle.py')
    for name in ('replay.py','export.py','graph.py'):
        assert meta['scripts'][name]==digest(BENCH/'rai_giga'/name)
    items = {}
    for name in ('fp32.onnx','fp32.bin','cases.npz'):
        row = meta['files'][name]
        original = source/name
        assert 0<original.stat().st_size==row['bytes']<1024**3
        assert digest(original)==row['sha256']
        shutil.copyfile(original,work/name)
        assert digest(work/name)==row['sha256']
        items[name] = row
    save(work/'inputs.json',items)


def supervise(source,pin,p):
    assert Path(sys.executable)==LAB/'py/python.exe'
    sys.path[:0] = [str(BENCH/'revision'),str(BENCH/'rai_motion')]
    try:
        import startup_trace as checks
        import cached
    finally:
        del sys.path[:2]
    assert Path(checks.__file__)==BENCH/'revision/startup_trace.py'
    assert Path(cached.__file__)==BENCH/'rai_motion/cached.py'
    win = Path(os.environ['SystemRoot'])
    with checks.exclusive():
        p.resources(p.JOB_GIB+p.RESERVE_GIB)
        assert checks.descendants_clear()
        for path,expected in p.PINS.items():
            assert digest(path)==expected
        pci = subprocess.check_output([str(win/'System32/pnputil.exe'),'/enum-devices','/bus','PCI',
                                       '/deviceids'],timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
        assert any(b'PCI\\VEN_1022&DEV_17F0&REV_'+rev in pci for rev in (b'00',b'10',b'11',b'20'))
        work = Path(tempfile.mkdtemp(prefix='giga-device-',dir=LAB))
        print(work,flush=True)
        (work/'cache').mkdir()
        stage(source,pin,work)
        env = {k:os.environ[k] for k in ('SystemRoot','WINDIR','PROCESSOR_ARCHITECTURE',
                                          'NUMBER_OF_PROCESSORS')}
        env.update({k:str(work) for k in ('TEMP','TMP','USERPROFILE','HOME','APPDATA','LOCALAPPDATA')})
        env.update(PATH=f'{p.CAPI};{p.SDK / "deployment"};{win / "System32"};{win}',
                   RYZEN_AI_INSTALLATION_PATH=str(p.SDK),XLNX_ONNX_EP_REPORT_FILE=p.REPORT,
                   DO_NOT_TRACK='1',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
                   ComSpec=p.check_helper(win))
        env.update({k:'http://127.0.0.1:1' for k in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')})
        peaks = {}
        def watch():
            signal = work/'active'
            while proc.poll() is None:
                if signal.exists() and signal.stat().st_size:
                    assert int(signal.read_text('ascii'))==proc.pid
                    peaks.update(cached.monitor(SimpleNamespace(pid=os.getpid()),proc.pid))
                    return
                sleep(.1)
        with (work/'worker.log').open('xb') as log:
            proc = subprocess.Popen([str(p.PY),'-I','-B','-X','utf8','-X','faulthandler',str(SCRIPT),'--worker'],
                                    cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,
                                    stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            monitor = Thread(target=watch,daemon=True)
            try:
                monitor.start()
                p.supervise(proc,1200,map_helper=True)
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                monitor.join(8)
                assert not monitor.is_alive() and checks.descendants_clear()
        save(work/'compute.json',peaks)
        print('Compute',peaks,flush=True)
        assert any('_0x000153e1_' in k.lower() and v>0 for k,v in peaks.items())
        logs = ('inputs.json','compute.json','load.json',p.VAI+'.json',p.CPU+'.json')
        save(work/'receipt.json',dict(inputs=pin,script=digest(SCRIPT),
                                       files={k:digest(work/k) for k in logs}))
        print('Receipt',digest(work/'receipt.json'))


if __name__=='__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise SystemExit('Run with -I -B -X utf8')
    middle,p = modules()
    if sys.argv[1:]==['--worker']:
        worker(Path.cwd().resolve(),middle,p)
    elif sys.argv[1:]==['--check']:
        middle.check()
        sys.path[:0] = [str(BENCH/'revision'),str(BENCH/'rai_motion')]
        import startup_trace
        import cached
        assert cached.PY == p.PY
        print('Static imports and geometry only')
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='--live' and len(sys.argv[3])==64
        supervise(Path(sys.argv[2]).absolute(),sys.argv[3],p)
