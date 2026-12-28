"""Paired CPU GigaAM loader study. Synthetic Estuary PCM only, no product changes."""
from base64 import b64encode, b64decode
from hashlib import sha256, file_digest
import json
import os
from pathlib import Path
import runpy
from statistics import median
import subprocess
import sys
import tempfile
from threading import Event, Thread
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/'.local'
PY = LOCAL/'py/python.exe'
LAB = LOCAL/'next-giga'
STUDY = HERE.parent/'estuary_holdout'
RECEIPTS = STUDY/'evidence/receipts.jsonl'
ACOUSTIC = STUDY/'acoustic'
MIB = 1 << 20
SOURCE = 'c10b99b8eab1817e0c06dad6fc552cf0355d3633191685da57e30c539fbb736f'


def digest(path):
    assert path.resolve() == path
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def check(full=False):
    assert Path(sys.executable).resolve() == PY
    manifest = ROOT/'packaging/weights.json'
    assert digest(manifest) == 'b14aa2981e6c7b830f47564e6b1baae34f06a9071c267adb1054528470a4e52f'
    assert digest(ROOT/'src/next_giga.py') == SOURCE
    assert digest(ACOUSTIC/'recover.py') == '6ae394a64c2a940be900ce08308795be37eb6539d47fb647327ba8847f91ce8e'
    assert digest(ACOUSTIC/'render.py') == '800210ceaa97ebc54407840c1e132df41417f6352caddc9a591292cd19f0a2a3'
    assert digest(RECEIPTS) == '2df33d01136cbad3200f41051a9d99025c021abe83148482732f415f05b9547d'
    if full:
        records = {LOCAL/k: v for k,v in json.loads(manifest.read_bytes()).items()
                   if k.startswith('next-giga/')}
        assert len(records) == 5 and all(digest(path) == v for path,v in records.items())
    ref = {r['case']['key']:r for r in map(json.loads, RECEIPTS.read_bytes().splitlines())}
    assert len(ref) == 24
    return ref


def offline(event, args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo', 'socket.bind'):
        raise OSError('Offline experiment')


def compact(torch, mg, load_file, mark, scratch=False):
    # Keep MelSpectrogram and both normal heads on CPU. Only encoder
    # construction is shape-only inside this single-purpose child.
    cfg = mg.omegaconf.OmegaConf.create(json.loads((LAB/'config.json').read_bytes())['cfg'])
    for item in cfg.decodings.values():
        item.model_path = str(LAB/Path(item.model_path).name)
    original = mg.ZapformerEncoder

    def skeleton(*args, **kwargs):
        with torch.device('meta'):
            return original(*args, **kwargs)

    with patch.object(mg, 'ZapformerEncoder', skeleton):
        model = mg.GigaAMDualASR(cfg)
    assert all(p.is_meta for p in model.encoder.parameters())
    mark('constructed')
    params = load_file(str(LAB/'model.safetensors'), device='cpu')
    mark('source')
    # Unchanged FP32 heads and buffers must not retain the mapping that
    # also contains the large encoder after all FP16 weights are replaced.
    model.load_state_dict({k.removeprefix('model.'): (
                          v.clone() if scratch and v.dtype == torch.float32 else v)
                          for k,v in params.items()},
                          strict=True, assign=True)
    del params
    assert not any(t.is_meta for t in (*model.parameters(), *model.buffers()))
    return model.eval()


def prepare(mode, mark):
    import next_giga as g
    assert Path(g.__file__).resolve() == ROOT/'src/next_giga.py'
    assert g.ASSETS == LAB and digest(LAB/'modeling_gigaam.py') == g.SOURCE
    sys.path[:0] = [str(LAB/'packages'),str(LOCAL/'lab'),str(LAB)]
    import torch
    torch.set_num_threads(4)
    import modeling_gigaam as mg
    from safetensors.torch import load_file
    assert Path(mg.__file__).resolve() == LAB/'modeling_gigaam.py'
    mark('imports')
    if mode == 'stock':
        # Time production load() directly, with two passive observation points.
        original = mg.GigaAMDualASR.__init__

        def constructor(instance, *args, **kw):
            original(instance, *args, **kw)
            mark('constructed')

        def load(*args, **kw):
            state = load_file(*args, **kw)
            mark('source')
            return state

        with patch.object(mg.GigaAMDualASR, '__init__', constructor), \
                patch('safetensors.torch.load_file', load):
            model = g.load()
    else:
        model = compact(torch, mg, load_file, mark, mode == 'scratch')
    mark('loaded')
    torch.set_num_threads(2)
    from torch.ao.nn.quantized.dynamic import Linear
    from torch.ao.quantization import quantize_dynamic
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    names = [name for name,m in active.named_modules() if type(m) is torch.nn.Linear]
    assert len(names) == 123 and sum(active.get_submodule(k).weight.numel() for k in names) == 227381568
    if mode == 'stock':
        quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
    else:
        # Cast each FP16 linear to the same FP32 used by the stock copy
        # before packing. At most one such dense matrix is needed at once.
        if mode == 'scratch':
            work = torch.empty(max(active.get_submodule(k).weight.numel() for k in names),
                               dtype=torch.float32)
        for name in names:
            layer = active.get_submodule(name)
            if mode == 'scratch':
                target = work[:layer.weight.numel()].view(layer.weight.shape)
                target.copy_(layer.weight.detach())
                layer.weight = torch.nn.Parameter(target, requires_grad=layer.weight.requires_grad)
                # Packed operators can keep a bias. Never share that storage.
                if layer.bias is not None:
                    layer.bias = torch.nn.Parameter(layer.bias.detach().float(),
                                                    requires_grad=layer.bias.requires_grad)
            else:
                layer.float()
            piece = torch.nn.ModuleList([layer]).eval()
            quantize_dynamic(piece, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
            active.set_submodule(name, piece[0])
            del piece, layer
        if mode == 'scratch':
            del target, work
        # Restore the CPU dtype for convolutions, RoPE and other operators.
        model.encoder.float()
    assert names == [name for name,m in active.named_modules() if isinstance(m, Linear)]
    assert all(t.device.type == 'cpu' and (not t.is_floating_point() or t.dtype == torch.float32)
               for t in (*model.parameters(), *model.buffers()))
    mark('converted')
    warm = g.DesktopDecoder(model)
    for _ in range(12):
        warm.feed(bytes(1280))
    warm.finish()
    del warm
    mark('ready')
    return model


def fingerprint(model):
    # No state_dict() of all packed layers at once. Hash each row of
    # semantic state independently of runtime handles and allocation addresses.
    import torch
    from torch.ao.nn.quantized.dynamic import Linear

    def tensor(t):
        if t is None:
            return None
        entry = dict(dtype=str(t.dtype), shape=list(t.shape), stride=list(t.stride()),
                     device=str(t.device), grad=t.requires_grad, layout=str(t.layout))
        if t.is_quantized:
            assert t.dtype == torch.qint8 and t.qscheme() == torch.per_tensor_affine
            entry.update(qscheme=str(t.qscheme()), scale=t.q_scale().hex(), zero=t.q_zero_point())
            t = t.int_repr()
        entry['sha256'] = sha256(t.detach().reshape(-1).contiguous().view(torch.uint8).numpy()).hexdigest()
        return entry

    packed, modules = {}, {}
    for name,m in model.named_modules():
        modules[name] = [type(m).__module__,type(m).__qualname__,m.training]
        if isinstance(m, Linear):
            w, bias = m._packed_params._weight_bias()
            packed[name] = dict(weight=tensor(w), bias=tensor(bias), size=[m.in_features,m.out_features],
                                dtype=str(m._packed_params.dtype), scale=float(m.scale).hex(),
                                zero=int(m.zero_point), version=m.version)
            del w, bias
    assert len(packed) == 123
    return dict(packed=packed, modules=modules, backend=torch.backends.quantized.engine,
                torch=str(torch.__version__), threads=torch.get_num_threads(),
                parameters={k:tensor(v) for k,v in model.named_parameters(remove_duplicate=False)},
                buffers={k:tensor(v) for k,v in model.named_buffers(remove_duplicate=False)})


def transcribe(model, pcm):
    import next_giga as g
    assert 0 < len(pcm) <= g.FINAL_CONTEXT_BYTES and len(pcm)%1280 == 0
    decoder = g.DesktopDecoder(model)
    counters = []
    elapsed = []
    for data in (pcm, bytes(1280*g.RIGHT_CONTEXT_PACKETS)):
        for i in range(0,len(data),1280):
            t = clock()
            text = decoder.feed(data[i:i+1280])
            counters.append([sha256(text.encode()).hexdigest(), *decoder.markers()])
            elapsed.append(round(1000*(clock()-t), 3))
    start = clock()
    final = decoder.finish()
    markers = decoder.markers(final=True)
    refinement = decoder.rescore()
    return dict(packets=counters, final=[sha256(final.encode()).hexdigest(), *markers],
                rescore=sha256(refinement.encode()).hexdigest(), feed_ms=elapsed,
                finish_ms=round(1000*(clock()-start), 3))


def child(mode, *args):
    sys.addaudithook(offline)
    raw = sys.stdin.buffer.read(12*MIB)
    assert raw.startswith(b'GO\n') and len(raw)<12*MIB
    if mode == 'render':
        seed, path = args
        assert 670381 <= int(seed) <= 670384
        assert Path(path) in (LOCAL/'voice.onnx', LOCAL/'voices/denis/ru_RU-denis-medium.onnx')
        sys.argv = [str(ACOUSTIC/'render.py'), '--render', seed, path]
        runpy.run_path(sys.argv[0], run_name='__main__')
        return
    assert mode in ('stock','compact','scratch') and not args
    ref = check()
    bank = {k:b64decode(v, validate=True) for k,v in json.loads(raw[3:]).items()}
    del raw
    assert list(bank) == list(ref)
    assert all(sha256(data).hexdigest()==ref[key]['planned_pcm'] for key,data in bank.items())
    import psutil
    proc = psutil.Process()
    marks = []
    start = clock()

    def mark(stage):
        m = proc.memory_info()
        marks.append(dict(stage=stage, ms=round((clock()-start)*1000), private=m.private//MIB,
                          rss=m.rss//MIB, peak=m.peak_pagefile//MIB, peak_rss=m.peak_wset//MIB))

    mark('initial')
    model = prepare(mode, mark)
    print('Lifecycle',marks, file=sys.stderr, flush=True)
    # Fingerprinting intentionally follows all timing measurements.
    rows = []
    for order in (list(bank), list(reversed(bank))):
        rows.append({k:transcribe(model,bank[k]) for k in order})
        mark('forward' if len(rows)==1 else 'reverse')
    state = fingerprint(model)
    mark('fingerprint')
    print(json.dumps(dict(mode=mode, state=state, rows=rows, marks=marks)))


def spawn(out, mode, args=(), bank=b''):
    import psutil
    import next_child
    import win32job as job
    from memory import memory
    env = {k: os.environ[k] for k in ('SystemRoot','WINDIR','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS')}
    env.update(PATH=str(Path(env['SystemRoot'])/'System32'), TEMP=str(out), TMP=str(out),
               USERPROFILE=str(out), LOCALAPPDATA=str(out), APPDATA=str(out), OPENBLAS_NUM_THREADS='1',
               HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TRANSFORMERS_OFFLINE='1', USE_TF='0')
    initial = memory()
    assert min(initial['headroom'],initial['available']) >= 7168
    proc = subprocess.Popen([PY, '-I','-B','-X','utf8',Path(__file__).resolve(),'--child',mode,*args],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env, cwd=out, creationflags=subprocess.CREATE_NO_WINDOW)
    done = Event()
    guard = monitor = None
    stats = dict(samples=0, min_commit=initial['headroom'], min_ram=initial['available'])

    def observe():
        try:
            observed = psutil.Process(proc.pid)
            assert Path(observed.exe()) == PY and observed.ppid() == os.getpid()
            while not done.is_set() and proc.poll() is None:
                status = memory()
                stats['min_commit'] = min(stats['min_commit'], status['headroom'])
                stats['min_ram'] = min(stats['min_ram'], status['available'])
                assert min(stats['min_commit'],stats['min_ram']) >= 4096
                assert not observed.net_connections('inet')
                stats['samples'] += 1
                done.wait(.06)
        except psutil.NoSuchProcess:
            if proc.poll() is None:
                stats['error'] = 'Missing child'
        except Exception as exc:
            stats['error'] = type(exc).__name__
            if proc.poll() is None:
                proc.kill()

    try:
        guard = next_child.keep_child_local(proc)
        key = job.JobObjectExtendedLimitInformation
        limits = job.QueryInformationJobObject(guard, key)
        flags = (job.JOB_OBJECT_LIMIT_JOB_MEMORY | job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS |
                 job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        limits['BasicLimitInformation'].update(ActiveProcessLimit=1, LimitFlags=flags)
        limits['JobMemoryLimit'] = 3072*MIB
        job.SetInformationJobObject(guard,key,limits)
        limits = job.QueryInformationJobObject(guard,key)
        assert limits['JobMemoryLimit']==3072*MIB
        assert limits['BasicLimitInformation']['LimitFlags'] & flags == flags
        assert limits['BasicLimitInformation']['ActiveProcessLimit']==1
        monitor = Thread(target=observe, daemon=True)
        monitor.start()
        raw, errors = proc.communicate(b'GO\n'+bank, timeout=160)
        stats['job_peak'] = job.QueryInformationJobObject(guard,key)['PeakJobMemoryUsed']//MIB
        if proc.returncode:
            print(errors.decode('utf8','replace')[-1800:], flush=True)
            raise RuntimeError(f'{mode} child failed {proc.returncode} {stats}')
    finally:
        done.set()
        if proc.poll() is None:
            proc.kill()
        proc.wait(5)
        if guard:
            guard.Close()
        if monitor:
            monitor.join(2)
            assert not monitor.is_alive()
    assert stats['samples'] and 'error' not in stats
    print(mode,stats,flush=True)
    return raw, stats


def clips(ref, out):
    import recover
    renders = []

    def limited(cmd, **kwargs):
        assert list(cmd[:6]) == [PY, '-I','-B','-X','utf8', ACOUSTIC/'render.py']
        assert cmd[6]=='--render' and len(cmd)==9
        pcm, stats = spawn(out, 'render', cmd[7:])
        renders.append(stats)
        return pcm

    with patch.object(subprocess,'check_output',limited):
        takes = recover.recover()
    assert list(takes) == list(ref)
    bank = {}
    for key, (take, info) in takes.items():
        assert ref[key]['clip_info'] == info and recover.eligible(info)
        assert sha256(take[0]).hexdigest() == ref[key]['planned_pcm']
        bank[key] = b64encode(take[0]).decode('ascii')
    return json.dumps(bank).encode(), renders


def verify(results):
    original = results[0]
    for case in results:
        assert case['state'] == original['state'], 'Parameter, module or quantization state changed'
        for rows in case['rows']:
            assert set(rows) == set(original['rows'][0])
            for key, result in rows.items():
                for field in ('packets','final','rescore'):
                    assert result[field] == original['rows'][0][key][field], (case['mode'],key,field)
        packets = [t for rows in case['rows'] for row in rows.values() for t in row['feed_ms']]
        finals = [r['finish_ms'] for rows in case['rows'] for r in rows.values()]
        print(case['mode'], 'frames',len(packets),'median / max feed', median(packets),max(packets),
              'median final',median(finals),'exact equality',flush=True)


def main(args):
    assert args in (['--check'],['--live'],['--live','--mirror'],['--live','--scratch'],
                    ['--live','--pair'])
    sys.path[:0] = [str(HERE),str(ACOUSTIC)]
    ref = check()
    import recover
    original, _ = recover.verify_selection()
    assert list(original) == list(ref)
    if args == ['--check']:
        assert 'torch' not in sys.modules and 'onnxruntime' not in sys.modules
        print('Verified source, Estuary selection, and', len(ref), 'published PCM receipts')
        return
    from memory_edge import owner
    with owner():
        check(full=True)
        out = Path(tempfile.mkdtemp(dir=LOCAL,prefix='giga-load-'))
        print(out,flush=True)
        bank, renders = clips(ref,out)
        results = []
        (out/'renders.json').write_text(json.dumps(renders))
        modes = ['stock','compact']
        if '--pair' in args:
            modes = ['stock','scratch']
        if '--scratch' in args:
            previous = LOCAL/'giga-load-tlidrm59/0-stock.json'
            assert digest(previous) == '0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a'
            results.append(json.loads(previous.read_bytes()))
            modes = ['scratch']
        for index, mode in enumerate(modes+modes[::-1] if '--mirror' in args else modes):
            raw, stats = spawn(out,mode,bank=bank)
            r = json.loads(raw)
            assert r['mode'] == mode
            r['monitor'] = stats
            print(r['marks'],flush=True)
            (out/f'{index}-{mode}.json').write_text(json.dumps(r))
            results.append(r)
        verify(results)


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise RuntimeError('Use -I -B')
    if sys.argv[1:2] == ['--child']:
        assert Path.cwd().parent == LOCAL and Path.cwd().name.startswith('giga-load-')
        child(*sys.argv[2:])
    else:
        main(sys.argv[1:])
