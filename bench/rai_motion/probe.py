"""Private Ryzen AI 1.9 experiment. No capture, application or action path."""
import argparse
import base64
from collections import Counter
import ctypes as ct
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter, sleep


ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / '.local'
RAI = LAB / 'rai'
SDK = RAI / 'image/PFiles64/RyzenAI/1.9.0'
PY = RAI / 'py/python.exe'
CAPI = RAI / 'site/onnxruntime/capi'
DATA = LAB / 'frames-1798513502501590900'
CPU = 'CPUExecutionProvider'
VAI = 'VitisAIExecutionProvider'
REPORT = 'vitisai_ep_report.json'
GIB = 1024**3
JOB_GIB = 6
RESERVE_GIB = 2
LENGTH = 32
HEADS = {'p': (1, LENGTH, 5), 'a': (1, 3), 't': (1, 5)}
COMPILED = {
    'context.json':'b88a7c88549a10d364ba2a76926e3ce52db4068a8245647405de33d4f77af57d',
    'motion32.rai':'d02a8563ecacf8159d6614522faaba32efd1138039954d13a827cf73b46af823',
    'scenario_paths.json':'f5991bf47719b976bdf39c596e25048e5e83d5df7c8377f3f6137803effd684c',
    REPORT:'3e29888495a1eb3d19677d865fdb7f5087c1ccc05a84595fc44c403d8aad5d5d',
}
COMPILED_INPUT = ('rai-mask-1igh3drv','5fdfe64773d76ce8b09cb7fae1bc6fb5d095c9bb24a94002808acaf22592357a',
                  '13bd73d37eec177c1d9278c8372040e3353407ec4177fc8af04c4595621c69f8')
PINS = {
    PY: '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a',
    PY.with_name('python312._pth'): '1e17a04ad115d18c2b22d01c1918188ea8ef59b93c21c757c539f7e4bce8277d',
    DATA / 'report.json': '20d44fc87b1eda9eb801e34e814fe0be3397c670b3411a45440c5e6305cd8aa3',
}
# URL-safe SHA-256 values from the private onnxruntime_vitisai 1.30.0 RECORD.
BINARIES = {
    'onnxruntime.dll': 'FS1iz41S7_jCA72xmqDsyKtpjBBCV4LYSSa4VQ1Plv0',
    'onnxruntime_providers_vitisai.dll': 'lBGTu1OrBWln7GLe8Us2M0rGAy033I8MDnVdRReq3AM',
    'onnxruntime_vitisai_ep.dll': 'QWraLdDHljjtmqULopIF6AeFiC-qiTHYElz4Bd9z90o',
    'onnxruntime_pybind11_state.pyd': 'AFUEa2SaPYyU_5zMTOt0QfcZauz6eZgBIxbRZ8HMZ1A',
}


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def offline(name, args):
    if name.startswith('socket.'):
        raise PermissionError('Network disabled for measurements')


sys.addaudithook(offline)


def sha(path):
    check(path.resolve(strict=True) == path, 'Redirected file')
    with path.open('rb') as f:
        return file_digest(f, 'sha256').digest()


def validate():
    check(Path(sys.executable) == PY and sys.flags.isolated and sys.flags.dont_write_bytecode,
          'Use the private embedded Python with -I -B')
    for path, digest in PINS.items():
        check(sha(path).hex() == digest, f'Changed {path.name}')
    for name, digest in BINARIES.items():
        check(base64.urlsafe_b64encode(sha(CAPI / name)).decode().rstrip('=') == digest,
              f'Changed {name}')
    check(SDK.resolve(strict=True) == SDK and (SDK / 'deployment').is_dir(), 'Missing SDK')


def stage(work):
    files = json.loads((DATA / 'report.json').read_bytes())['fp32']['files']
    check(files.keys() == {'fp32.onnx', 'fp32.bin'}, 'Unexpected graph files')
    for name, row in files.items():
        source = DATA / name
        check(source.resolve(strict=True) == source and source.stat().st_size == row['bytes'],
              'Unexpected source')
        path = work / name
        shutil.copyfile(source, path)
        check(sha(path).hex() == row['sha256'],
              f'Changed {name}')


def session(ort, ep, work, masked=False):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
    opts.add_free_dimension_override_by_name('tokens', LENGTH)
    opts.enable_profiling = True
    opts.profile_file_prefix = str(work / ep)
    params = {}
    if ep == VAI:
        params = dict(cache_dir=str(work / 'cache'), cache_key='motion32',
                      enable_cache_file_io_in_mem='0')
    start = perf_counter()
    runtime = ort.InferenceSession(str(work / 'fp32.onnx'), sess_options=opts,
                                   providers=[ep], provider_options=[params], enable_fallback=0)
    elapsed = (perf_counter() - start) * 1000
    runtime.disable_fallback()
    providers = runtime.get_providers()
    check(providers[0] == ep and set(providers) <= {ep, CPU}, 'Provider fallback')
    inp, *extra = runtime.get_inputs()
    check(inp.name == 'input_ids' and inp.type == 'tensor(int64)' and inp.shape == [1, LENGTH],
          'Expected one fixed input')
    check([(x.name,x.type,x.shape) for x in extra] ==
          ([('attention_mask','tensor(float)',[1,1,1,LENGTH])] if masked else []),
          'Unexpected extra input')
    check([x.name for x in runtime.get_outputs()] == list(HEADS), 'Unexpected output order')
    return runtime, dict(load_ms=elapsed, providers=providers)


def placement(work):
    paths = list((work / 'cache').rglob(REPORT))
    check(len(paths) == 1 and paths[0].resolve() == paths[0], 'No unique EP assignment report')
    report = json.loads(paths[0].read_bytes())
    stats = report['deviceStat']
    counts = {row['name']: row['nodeNum'] for row in stats}
    if 'VAIML' in counts:
        # Preserve AMD's exact backend name. Require node-by-node agreement
        # with the report, compiled graph and specific profiled partition.
        check(counts == {'all':946, 'CPU':1, 'VAIML':945} and len(stats)==3
              and Counter(n['device'] for n in report['nodeStat'])=={'CPU':1,'VAIML':945}
              and [n['opType'] for n in report['nodeStat'] if n['device']=='CPU']==['Gather']
              and report['subgraphStat']==[{'device':'VAIML','count':1}],
              'Unexpected VAIML report')
        context = json.loads(paths[0].with_name('context.json').read_bytes())
        definition, = context['metaDef']
        check(len(definition['nodes'])==945 and definition['outputs']==list(HEADS)
              and definition['inputs']==['attention_mask','n7_0']
              and any(p.get('vaimlConfig',{}).get('device')=='stx' for p in context['config']['passes']),
              'Unexpected compiled graph')
        return counts
    check(len(counts) == len(stats) and {'all', 'NPU'} <= counts.keys() <= {'all', 'CPU', 'NPU'}
          and all(type(n) is int and n >= 0 for n in counts.values())
          and counts['all'] == counts.get('CPU', 0) + counts['NPU'], 'Inconsistent assignment')
    return counts


def compare(np, ref, values):
    changes = {}
    for (name, shape), a, b in zip(HEADS.items(), ref, values, strict=True):
        for arr in (a, b):
            check(arr.shape == shape and arr.dtype == np.float32 and np.isfinite(arr).all(),
                  'Invalid output')
        changes[name] = dict(max_abs=float(np.max(np.abs(a.astype(np.float64) - b))),
                             changed=int(np.count_nonzero(a.argmax(-1) != b.argmax(-1))),
                             total=int(np.prod(shape[:-1])))
    return changes


def masked_inputs(np, work):
    with np.load(work/'cases.npz', allow_pickle=False) as data:
        rows = {k: data[k] for k in data.files}
    sizes = rows['lengths']
    n = len(sizes)
    check(32 < n < 512 and sizes.dtype == np.int64 and sizes.shape == (n,)
          and sizes.min() == 1 and sizes.max() == LENGTH, 'Bad lengths')
    indices = rows['input_ids']
    check(indices.shape == (n,LENGTH) and indices.dtype == np.int64
          and indices.min() >= 0 and indices.max() < 200000, 'Bad inputs')
    mask = rows['attention_mask']
    check(mask.shape == (n,1,1,LENGTH) and mask.dtype == np.float32
          and np.array_equal(mask[:,0,0], np.where(
              np.arange(LENGTH)[None,:] < sizes[:,None], 0., -10000.)), 'Wrong padding')
    kind = rows['kind']
    check(kind.shape == (n,) and set(kind) == {0,1}
          and sorted(sizes[kind==0]) == list(range(1, LENGTH+1)), 'Wrong controls')
    for k, shape in HEADS.items():
        check(rows[k].shape == (n,*shape[1:]) and rows[k].dtype == np.float32
              and np.isfinite(rows[k]).all(), 'Bad reference')
    return rows


def masked_comparison(np, rows, sessions):
    """Every length and causal ASR input. Ignore output tags on padding."""
    data = []
    for i, size in enumerate(rows['lengths']):
        feed = {k:rows[k][i:i+1] for k in ('input_ids', 'attention_mask')}
        row = dict(index=i, length=int(size), asr=bool(rows['kind'][i]))
        for ep in ((CPU,VAI) if i%2 == 0 else (VAI,CPU)):
            start = perf_counter()
            values = sessions[ep].run(None,feed)
            measured = {'ms': (perf_counter()-start)*1000}
            for (name,shape), actual in zip(HEADS.items(), values, strict=True):
                check(actual.shape == shape and np.isfinite(actual).all()
                      and actual.dtype == np.float32, 'Bad dynamic output')
                expected = rows[name][i:i+1]
                if name == 'p':
                    actual, expected = actual[:,:size], expected[:,:size]
                measured[name] = dict(max_abs=float(np.max(np.abs(actual-expected))),
                    changed=int(np.count_nonzero(actual.argmax(-1)!=expected.argmax(-1))),
                    total=int(np.prod(expected.shape[:-1])))
            row[ep] = measured
        data.append(row)
    with (Path.cwd()/'cases.json').open('x',encoding='utf8') as stream:
        json.dump(data, stream, allow_nan=False)
    def summary(ep, group):
        samples = sorted(r[ep]['ms'] for r in group)
        return dict(n=len(samples), median=median(samples), p95=samples[(95*len(samples)-1)//100],
                    **{k:dict(worst=max(r[ep][k]['max_abs'] for r in group),
                              changed=sum(r[ep][k]['changed'] for r in group),
                              total=sum(r[ep][k]['total'] for r in group)) for k in HEADS})
    return {ep:{'asr':summary(ep,[r for r in data if r['asr']]),
                'full':summary(ep,data)} for ep in sessions}


def measure(work, masked=False):
    # Keep both handles alive until after inference in this process.
    handles = [os.add_dll_directory(str(d)) for d in (CAPI, SDK / 'deployment')]
    import numpy as np
    import onnxruntime as ort
    ort.disable_telemetry_events()
    check(ort.__version__ == '1.30.0' and Path(ort.__file__).resolve().parent == CAPI.parent
          and Path(np.__file__).resolve().parent == RAI / 'site/numpy', 'Unexpected runtime')
    check({CPU, VAI} <= set(ort.get_available_providers()), 'Unavailable Vitis AI or CPU EP')
    feed = {'input_ids': np.arange(1000, 1000 + LENGTH, dtype=np.int64)[None, :]}
    if masked:
        rows = masked_inputs(np, work)
        feed['attention_mask'] = np.zeros((1,1,1,LENGTH),np.float32)
    results = dict(ort=ort.__version__, length=LENGTH)
    sessions = {}
    first = {}
    for ep in (CPU, VAI):
        runtime, row = session(ort, ep, work, masked)
        sessions[ep] = runtime
        start = perf_counter()
        first[ep] = runtime.run(None, feed)
        row['profiled_first_ms'] = (perf_counter() - start) * 1000
        trace = Path(runtime.end_profiling()).resolve(strict=True)
        check(trace.parent == work, 'Profile escaped private run')
        nodes = Counter(event.get('args', {}).get('provider') for event in json.loads(trace.read_bytes())
                        if event.get('cat') == 'Node' and event.get('args', {}).get('provider'))
        row['profiled_node_events'] = dict(nodes)
        print(json.dumps({ep: row}), flush=True)
        if ep == VAI:
            row['assigned_nodes'] = placement(work)
            print(json.dumps({'assigned_nodes': row['assigned_nodes']}), flush=True)
        check(nodes[ep] > 0 and set(nodes) <= {ep, CPU}, 'No provider execution evidence')
        if ep == VAI:
            if 'VAIML' in row['assigned_nodes']:
                check(nodes=={CPU:1,VAI:1}, 'Unexpected profiled events for compiled graph')
            else:
                check(row['assigned_nodes']['NPU'] > 0, 'No NPU nodes assigned')
        results[ep] = row
    results['first_diff'] = compare(np, first[CPU], first[VAI])
    samples = {ep: [] for ep in sessions}
    diffs = []
    for i in range(26):
        pair = {}
        for ep in ((CPU, VAI) if i % 2 == 0 else (VAI, CPU)):
            start = perf_counter()
            pair[ep] = sessions[ep].run(None, feed)
            elapsed = (perf_counter() - start) * 1000
            if i >= 2:
                samples[ep].append(elapsed)
        diff = compare(np, pair[CPU], pair[VAI])
        if i >= 2:
            diffs.append(diff)
    for ep, times in samples.items():
        results[ep].update(warm_ms=times, median_ms=median(times), p95_ms=sorted(times)[22])
    results['worst_warm_diff'] = {
        h: {key: max(row[h][key] for row in diffs) for key in diffs[0][h]} for h in HEADS}
    if masked:
        results['variable'] = masked_comparison(np, rows, sessions)
    (work / 'result.json').write_text(json.dumps(results, indent=2, allow_nan=False) + '\n', 'utf8')
    if masked:
        # Separate from all latency, output and profiling measurements.
        (work/'active.pid').write_text(str(os.getpid()),'ascii')
        stop, count = perf_counter()+7, 0
        while perf_counter()<stop:
            sessions[VAI].run(None,feed)
            count += 1
        print('compute-only repetitions',count,flush=True)
    for handle in handles:
        handle.close()


class Limits(ct.Structure):
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, x64 only
    _fields_ = [('basic_time', ct.c_int64 * 2), ('flags', ct.c_ulong),
                ('working_sets', ct.c_size_t * 2), ('active', ct.c_ulong),
                ('affinity', ct.c_size_t), ('priority', ct.c_ulong * 2),
                ('io', ct.c_uint64 * 6), ('process_memory', ct.c_size_t),
                ('job_memory', ct.c_size_t), ('peaks', ct.c_size_t * 2)]


class Performance(ct.Structure):
    _fields_ = [('size', ct.c_ulong)] + [(n, ct.c_size_t) for n in
        'commit limit peak total free cache kernel paged nonpaged page'.split()] + [
        ('counts', ct.c_ulong * 3)]


def resources(minimum):
    p = Performance()
    p.size = ct.sizeof(p)
    check(ct.windll.psapi.GetPerformanceInfo(ct.byref(p), p.size), 'Missing memory counters')
    check(min(p.free, p.limit - p.commit) * p.page >= minimum * GIB, 'Insufficient memory')
    check(shutil.disk_usage(LAB).free >= minimum * GIB, 'Insufficient local disk')


class Accounting(ct.Structure):
    _fields_ = [('times', ct.c_int64 * 4), ('faults', ct.c_ulong),
                ('total', ct.c_ulong), ('active', ct.c_ulong), ('terminated', ct.c_ulong)]


def supervise(proc, seconds, *, map_helper=False):
    import psutil
    k = ct.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = ct.c_void_p
    job = ct.c_void_p(k.CreateJobObjectW(None, None))
    check(job.value and ct.sizeof(Limits) == 144, 'Expected a private x64 job')
    try:
        limits = Limits(flags=0x2000 | 0x200 | 0x8, active=2 if map_helper else 1,
                        job_memory=JOB_GIB * GIB)
        cmd = Path(os.environ['SystemRoot'])/'System32/cmd.exe'
        check(k.SetInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits))
              and k.AssignProcessToJobObject(job, ct.c_void_p(int(proc._handle))),
              'Unable to contain child')
        watch = psutil.Process(proc.pid)
        deadline = perf_counter() + seconds
        proc.stdin.write(b'go\n')
        proc.stdin.close()
        while proc.poll() is None:
            check(perf_counter() < deadline, 'Compilation or execution timeout')
            resources(RESERVE_GIB)
            try:
                check(not watch.net_connections(kind='inet'), 'Unexpected socket')
                if map_helper:
                    for child in watch.children(recursive=True):
                        try:
                            program = Path(child.exe())
                            check(program in (cmd, cmd.with_name('conhost.exe')),
                                  f'Unexpected compiler helper {program.name}')
                            check(not child.net_connections(kind='inet'), 'Unexpected helper socket')
                        except psutil.NoSuchProcess:
                            pass
            except psutil.NoSuchProcess:
                proc.wait(timeout=2)
                break
            sleep(.5)
        status = proc.wait()
        stats = Accounting()
        check(k.QueryInformationJobObject(job, 1, ct.byref(stats), ct.sizeof(stats), None)
              and k.QueryInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits), None),
              'No job accounting')
        print(dict(exit=hex(status & 0xffffffff), processes=stats.total, active=stats.active,
                   terminated=stats.terminated, peak_job_bytes=limits.peaks[1]), flush=True)
        check(status == 0 and not stats.active, 'Worker failed, inspect the private log')
    finally:
        k.CloseHandle(job)


def check_helper(win):
    import winreg
    with winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER) as user:
        for root in (user, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(root, r'Software\Microsoft\Command Processor') as key:
                    # Check existence without reading any command.
                    check(ct.windll.advapi32.RegQueryValueExW(ct.c_void_p(int(key)),
                          'AutoRun', None, None, None, None) == 2, 'Unexpected command processor startup')
            except FileNotFoundError:
                pass
    cmd = win/'System32/cmd.exe'
    check(cmd.resolve(strict=True) == cmd, 'Unexpected command processor')
    return str(cmd)


def run(masked=None, extended=False, map_helper=False, cached=False):
    resources(JOB_GIB + RESERVE_GIB)
    win = Path(os.environ['SystemRoot'])
    pci = subprocess.check_output([str(win / 'System32/pnputil.exe'), '/enum-devices', '/bus',
                                   'PCI', '/deviceids'], timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    check(any(b'PCI\\VEN_1022&DEV_17F0&REV_' + rev in pci for rev in (b'00', b'10', b'11', b'20')),
          'Expected SDK quicktest STX/KRK hardware')
    work = Path(tempfile.mkdtemp(prefix='rai-motion-', dir=LAB))
    print(work, flush=True)
    (work / 'cache').mkdir()
    stage(work)
    if cached:
        check(tuple(masked)==COMPILED_INPUT,'Unexpected cached graph')
        compiled = LAB/'rai-motion-j26vjjfo/cache/motion32'
        output = work/'cache/motion32'
        output.mkdir()
        for name,expected in COMPILED.items():
            check(sha(compiled/name).hex()==expected, 'Changed compilation')
            shutil.copyfile(compiled/name,output/name)
            check(sha(output/name).hex()==expected, 'Changed cache copy')
    if masked:
        name, graph_sha, cases_sha = masked
        home = LAB/name
        check(home.parent == LAB and home.resolve(strict=True) == home and name.startswith('rai-mask-')
              and name[9:].replace('_','').isalnum(), 'Unexpected masked graph path')
        for source, expected, limit in ((home/'graph/fp32.onnx',graph_sha,4*1024**2),
                                         (home/'cases.npz',cases_sha,8*1024**2)):
            check(source.stat().st_size <= limit and sha(source).hex() == expected, 'Changed input')
            shutil.copyfile(source,work/source.name)
            check(sha(work/source.name).hex() == expected, 'Changed copy')
    env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'PROCESSOR_ARCHITECTURE',
                                       'NUMBER_OF_PROCESSORS')}
    env.update({k: str(work) for k in ('TEMP', 'TMP', 'USERPROFILE', 'HOME', 'APPDATA', 'LOCALAPPDATA')})
    env.update(PATH=f'{CAPI};{SDK / "deployment"};{win / "System32"};{win}',
               HTTP_PROXY='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1',
               ALL_PROXY='http://127.0.0.1:1',
               RYZEN_AI_INSTALLATION_PATH=str(SDK), XLNX_ONNX_EP_REPORT_FILE=REPORT,
               DO_NOT_TRACK='1', HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
    if map_helper:
        env['ComSpec'] = check_helper(win)
    with (work / 'worker.log').open('xb') as log:
        proc = subprocess.Popen([str(PY), '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
                                 '--mask-worker' if masked else '--worker'],
                                cwd=work, env=env, stdin=subprocess.PIPE, stdout=log,
                                stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            supervise(proc, 75 if cached else 1200 if masked or extended else 300, map_helper=map_helper)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    print((work / 'result.json').read_text('utf8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--live', action='store_true', help='Compile and measure in a private child')
    mode.add_argument('--cached', action='store_true')
    mode.add_argument('--extended', action='store_true', help='Same graph with longer compilation time')
    mode.add_argument('--masked', nargs=3, metavar=('DIRECTORY','ONNX_SHA256','NPZ_SHA256'))
    mode.add_argument('--with-link-map', nargs=3, metavar=('DIRECTORY','ONNX_SHA256','NPZ_SHA256'))
    mode.add_argument('--mask-worker', action='store_true', help=argparse.SUPPRESS)
    mode.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.cached:
        validate()
        run(COMPILED_INPUT,cached=True)
    elif args.live or args.masked or args.extended or args.with_link_map:
        validate()
        run(args.masked or args.with_link_map, args.extended, bool(args.with_link_map))
    else:
        cwd = Path.cwd().resolve()
        in_job = ct.c_int()
        check(cwd.parent == LAB and cwd.name.startswith('rai-motion-') and sys.stdin.buffer.readline() == b'go\n'
              and ct.windll.kernel32.IsProcessInJob(ct.c_void_p(-1), None, ct.byref(in_job)) and in_job.value,
              'Expected a supervised launch')
        measure(cwd, args.mask_worker)
