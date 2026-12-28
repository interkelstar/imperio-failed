"""AMD 1.9 isolated text-only measurement. No desktop, speech input or actions."""
import argparse
import ast
from collections import Counter
import ctypes
import hashlib
import json
import os
from pathlib import Path
import queue
from statistics import median
import subprocess
import sys
import tempfile
import threading
import time


def offline(name, args):
    if name.startswith('socket.'):
        raise PermissionError('Network disabled for measurements')


sys.addaudithook(offline)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assets import ROOT, LAB, MODEL, digest, check, verify


RAI = ROOT/'.local/rai'
SDK = RAI/'image/PFiles64/RyzenAI/1.9.0'
CONTROL = RAI/'gemma'
PY = RAI/'py/python.exe'
SUITE = ROOT/'bench/engine/ordered.py'
MIB = 1024**2
clock = time.perf_counter
PINS = {
    SUITE: '316fbfc5dbe3d3b65c29c7f7cdbd8ee21d4b834acc77424ba46cf71df453a4f5',
    PY: '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a',
    PY.with_name('python312._pth'): '1e17a04ad115d18c2b22d01c1918188ea8ef59b93c21c757c539f7e4bce8277d',
    CONTROL/'genai_config.json': 'c55beb4e4b42a19c8ff8954c8f075335603e88be655ca70600562876200d33c3',
    SDK/'LLM/example/vlm/vlm_run.py': '746095ee3a28c8db8243b4351644933fc1625a3d163b33ded422ab24576c2448',
    RAI/'site/onnxruntime_genai/onnxruntime-genai.dll':
        'edb65b0dcef50f891bed6f499c62963e64193ea4fa7fb39e25f513c696e29b0b',
    RAI/'site/onnxruntime_genai/onnxruntime_genai.cp312-win_amd64.pyd':
        '2a8e608d1f86ebe48fdeda6848b0b36986ce2c9ee92ef2b19805290206067873',
    RAI/'site/onnxruntime/capi/onnxruntime.dll':
        '152d62cf8d52eff8c203bdb19aa0ecc8ab698c10425782d84926b8550d4f96fd',
    RAI/'site/onnxruntime_genai/onnxruntime_providers_ryzenai.dll':
        'a2bbb382536b82a3c860c8bd9aa68f1faa148612df4f30d85c034c8405d16300',
    RAI/'site/onnxruntime/capi/onnxruntime_providers_ryzenai.dll':
        '11ee78bde23a84a383c4af41b4a4c5c85dbcc1eb3d6c81f7285c4c300a21d65e',
    RAI/'inspect/onnx/onnx_cpp2py_export.pyd':
        'a5e6a9415ec7b041d1c8ae29cf90698875af6c04f53cc2c9d2d00d72f30e04fa',
}


def workload():
    fields = {a.targets[0].id: ast.literal_eval(a.value)
              for a in ast.parse(SUITE.read_text('utf8')).body
              if isinstance(a, ast.Assign) and a.targets[0].id in ('HEADER', 'CASES')}
    check(len(fields['CASES']) == 20, 'Expected 20 rows')
    return fields['HEADER'], fields['CASES']


def config(model):
    cfg = json.loads((model/'genai_config.json').read_bytes())['model']
    opts, = cfg['decoder']['session_options']['provider_options']
    check(cfg['type'] == 'gemma4' and opts['RyzenAI']['hybrid_opt_max_seq_length'] == '4096'
          and opts['RyzenAI']['hybrid_opt_token_backend'] == 'npu'
          and opts['RyzenAI']['external_data_file'] == 'decoder/model.pb.bin', 'Unexpected graph')
    for kind, name in (('embedding', 'embedding'), ('vision', 'vision_encoder'),
                       ('speech', 'audio_encoder'), ('decoder', 'decoder')):
        filename = cfg[kind]['filename']
        check(filename == name+'/model.onnx' and (model/filename).is_file()
              and (model/filename).resolve() == model/filename, 'Invalid graph path')


def ms(start):
    return round((clock()-start)*1000, 2)


def emit(event, **fields):
    print('RESULT '+json.dumps(dict(event=event, at=clock(), **fields)), flush=True)


def tokens_digest(seq):
    return hashlib.sha256(json.dumps([int(v) for v in seq]).encode()).hexdigest()


def bounds():
    sys.path.insert(0, str(RAI/'inspect'))
    import onnx
    from onnx.external_data_helper import _get_all_tensors
    counts = Counter()
    for path in MODEL.glob('*/model.onnx'):
        graph = onnx.load(path, load_external_data=False)
        # The decoder wraps its tensor-bearing graphs in If branches.
        # Inspect nested graphs and attributes as well as root initializers.
        for tensor in _get_all_tensors(graph):
            if tensor.data_location == onnx.TensorProto.EXTERNAL:
                options = {r.key: r.value for r in tensor.external_data}
                data = (path.parent/options['location']).resolve()
                check(data.is_relative_to(MODEL), 'Escaped tensor path')
                size = data.stat().st_size
                offset = int(options.get('offset', 0))
                length = int(options.get('length', size-offset))
                check(0 <= offset <= size and 0 <= length <= size-offset, 'Escaped tensor data')
                counts[path.parent.name] += 1
    check(len(counts) == 4, f'Incomplete external graphs {counts}')
    emit('ready', references=counts)


def worker(stage, kind):
    check(Path.cwd().parent.parent == LAB and sys.stdin.buffer.readline() == b'GO\n', 'No owner')
    if stage == 'bounds':
        return bounds()
    from vlm_run import build_prompt_chat_template
    import onnxruntime_genai as og
    og.disable_telemetry_events()
    header, cases = workload()
    path = str(CONTROL if kind == 'e2' else MODEL)
    start = clock()
    cfg = og.Config(path)
    if stage == 'profile':
        cfg.overlay(json.dumps({'model': {p: {'session_options': {
            'enable_profiling': str(Path.cwd()/p)}} for p in ('embedding', 'decoder')}}))
    model = og.Model(cfg)
    processor = model.create_multimodal_processor()
    tokenizer = og.Tokenizer(model)
    emit('ready', device=model.device_type, load_ms=ms(start))
    reuse = stage == 'reuse'
    if reuse:
        # Derive a prefix from the static instruction alone. Never prime
        # a target utterance, its expected output or an earlier response.
        started = clock()
        static = build_prompt_chat_template(path, tokenizer, [], header.rstrip())
        boundary = static.index(header.rstrip())+len(header.rstrip())
        prefix = tokenizer.encode(static[:boundary])
        params = og.GeneratorParams(model)
        params.set_search_options(max_length=4096, do_sample=False)
        gen = og.Generator(model, params)
        gen.append_tokens(prefix)
        emit('prime', ms=ms(started), tokens=len(prefix))
    for index, (text, _) in enumerate(cases if stage in ('score', 'reuse') else cases[:1]):
        start, cpu = clock(), time.process_time()
        prompt = build_prompt_chat_template(
            path, tokenizer, [], header+json.dumps(text, ensure_ascii=False))+'["'
        if reuse:
            ids = tokenizer.encode(prompt)
            check(list(ids[:len(prefix)]) == list(prefix), 'Prefix tokenization differs')
            if index:
                gen.rewind_to(len(prefix))
        else:
            inputs = processor(prompt)
            # A zero-rewind run died between its first and second answers.
            # Keep the model, dispose each generator before its input tensors.
            params = og.GeneratorParams(model)
            params.set_search_options(max_length=4096, do_sample=False)
            gen = og.Generator(model, params)
        stream = processor.create_stream()
        setup = ms(start)
        if stage == 'cancel':
            emit('start')
        if reuse:
            gen.append_tokens(ids[len(prefix):])
        else:
            gen.set_inputs(inputs)
        bound = ms(start)
        text = '["'
        first = None
        n = 0
        while n < 48 and not gen.is_done():
            gen.generate_next_token()
            if first is None:
                first = clock()
                if stage == 'cancel':
                    emit('token')
            text += stream.decode(gen.get_next_tokens()[0])
            n += 1
            if ']' in text:
                break
        check(n, 'No tokens')
        done = clock()
        cpu_ms = round(1000*(time.process_time()-cpu), 1)
        sequence = gen.get_sequence(0)
        prompt_ids = sequence[:-n]
        check(len(prompt_ids) > 0, 'No prompt tokens')
        if reuse:
            check(list(ids) == list(prompt_ids), 'Unexpected context after rewind')
        emit('answer', index=index, actual=text, tokens=n, setup_ms=setup, prompt_tokens=len(prompt_ids),
             prompt_digest=tokens_digest(prompt_ids), sequence_digest=tokens_digest(sequence),
             inputs_ms=round(bound-setup, 2), ttft_ms=round(1000*(first-start), 2),
             total_ms=round(1000*(done-start), 2), cpu_ms=cpu_ms,
             decode_tps=round((n-1)/max(done-first, .0001), 2))
        del stream, prompt_ids, sequence
        if not reuse:
            del gen, params, inputs


class Performance(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in
        'commit limit peak total free cache kernel paged nonpaged page'.split()] + [
        (n, ctypes.c_ulong) for n in ('handles', 'processes', 'threads')]


def spare():
    p = Performance()
    p.size = ctypes.sizeof(p)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.size):
        raise ctypes.WinError()
    return (p.free*p.page//MIB, (p.limit-p.commit)*p.page//MIB)


def child_env(path):
    win = Path(os.environ['SystemRoot'])
    env = dict(SystemRoot=str(win), WINDIR=str(win),
               PATH=f'{SDK/"deployment"};{win/"System32"};{win}', RYZEN_AI_INSTALLATION_PATH=str(SDK),
               USERPROFILE=str(path), LOCALAPPDATA=str(path), APPDATA=str(path),
               TEMP=str(path), TMP=str(path), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               HF_HUB_DISABLE_TELEMETRY='1', DO_NOT_TRACK='1')
    for k in ('PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS'):
        env[k] = os.environ[k]
    return env


def guard(proc, cap):
    from next_child import keep_child_local
    import win32job as w
    job = keep_child_local(proc)
    group = w.JobObjectExtendedLimitInformation
    info = w.QueryInformationJobObject(job, group)
    flags = (w.JOB_OBJECT_LIMIT_JOB_MEMORY | w.JOB_OBJECT_LIMIT_ACTIVE_PROCESS |
             w.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
    info['BasicLimitInformation'].update(LimitFlags=flags, ActiveProcessLimit=1)
    info['JobMemoryLimit'] = cap*MIB
    w.SetInformationJobObject(job, group, info)
    actual = w.QueryInformationJobObject(job, group)
    check(actual['BasicLimitInformation']['LimitFlags'] & flags == flags
          and actual['BasicLimitInformation']['ActiveProcessLimit'] == 1
          and actual['JobMemoryLimit'] == cap*MIB, 'Missing hard job limits')
    return job


def sample_compute(pid, stop, peaks):
    """PID-scoped PDH corroboration. Provider evidence comes from ORT itself."""
    import win32pdh as pdh
    query = pdh.OpenQuery()
    try:
        counters = {}
        refresh = 0
        prefix = f'pid_{pid}_'
        while not stop.wait(.15):
            if clock() >= refresh:
                _, names = pdh.EnumObjectItems(None, None, 'GPU Engine', pdh.PERF_DETAIL_WIZARD)
                for name in set(names):
                    if name.startswith(prefix) and 'compute' in name.lower() and name not in counters:
                        counters[name] = pdh.AddCounter(
                            query, rf'\GPU Engine({name})\Utilization Percentage')
                refresh = clock()+1
            if counters:
                pdh.CollectQueryData(query)
                for name, counter in counters.items():
                    try:
                        value = pdh.GetFormattedCounterValue(counter, pdh.PDH_FMT_DOUBLE)[1]
                        key = name[len(prefix):]
                        peaks[key] = max(peaks.get(key, 0), round(value, 2))
                    except (pdh.error, pdh.counter_status_error):
                        pass
    except pdh.error as exc:
        # A query may retire when the final PID-scoped instance exits.
        # Preserve any values already observed and the actual PDH code.
        peaks['sampling'] = 'partial' if peaks else 'unavailable'
        peaks['pdh_error'] = exc.args[0]
    finally:
        pdh.CloseQuery(query)


def run(run_dir, stage, kind):
    import psutil
    sys.path.insert(0, str(ROOT/'src'))
    from next_child import win32job as w
    ram, commit = spare()
    if kind == 'e2':
        cap = min(8192, ram-3072, commit-4608)
        floor, reserve_ram, reserve_commit = 4608, 3072, 4096
    else:
        cap = min(8192, ram-3584, commit-3840)
        floor, reserve_ram, reserve_commit = 5632, 3328, 3328
    check(cap >= floor, f'Insufficient spare memory {ram} {commit}')
    path = run_dir/stage
    path.mkdir()
    events = []
    stats = dict(stage=stage, model=kind, cap_mib=cap, min_ram_mib=ram, min_commit_mib=commit,
                 peak_rss_mib=0, endpoint_samples=0, events=events)
    channel = queue.SimpleQueue()

    def consume(pipe):
        for line in pipe:
            if line.startswith(b'RESULT '):
                channel.put(line[7:])

    start = clock()
    job = None
    stop = threading.Event()
    sampler = None
    with (path/'sdk.log').open('xb') as err:
        proc = subprocess.Popen([PY, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
                                 '--worker', stage, kind], cwd=path, env=child_env(path),
                                creationflags=subprocess.CREATE_NO_WINDOW,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
        try:
            job = guard(proc, cap)
            monitored = psutil.Process(proc.pid)
            reader = threading.Thread(target=consume, args=(proc.stdout,), daemon=True)
            reader.start()
            if stage == 'profile':
                stats['compute'] = {}
                sampler = threading.Thread(target=sample_compute, daemon=True,
                                           args=(proc.pid, stop, stats['compute']))
                sampler.start()
            proc.stdin.write(b'GO\n')
            proc.stdin.close()
            deadline = start+(180 if stage in ('score', 'reuse') else 75)
            next_check = cancel_at = 0
            while proc.poll() is None:
                check(clock() < deadline, 'Timed out')
                while not channel.empty():
                    event = json.loads(channel.get())
                    events.append(event)
                    if event['event'] == 'start':
                        cancel_at = event['at']+.05
                    if event['event'] == 'ready':
                        stats['ready_ms'] = round((event['at']-start)*1000, 1)
                if cancel_at and clock() >= cancel_at:
                    check(stage == 'cancel', 'Unexpected cancellation')
                    signal = clock()
                    proc.terminate()
                    proc.wait(5)
                    stats.update(terminate_ms=ms(signal), after_ms=round((signal-cancel_at+.05)*1000, 2))
                    break
                ram, commit = spare()
                stats['min_ram_mib'] = min(stats['min_ram_mib'], ram)
                stats['min_commit_mib'] = min(stats['min_commit_mib'], commit)
                check(ram >= reserve_ram and commit >= reserve_commit, 'Reserve reached')
                try:
                    stats['peak_rss_mib'] = max(stats['peak_rss_mib'], monitored.memory_info().rss//MIB)
                    if clock() >= next_check:
                        check(not monitored.net_connections(kind='inet'), 'Unexpected socket')
                        stats['endpoint_samples'] += 1
                        next_check = clock()+.15
                except psutil.NoSuchProcess:
                    proc.wait(2)
                    break
                time.sleep(.005 if cancel_at else .025)
            reader.join(2)
            check(not reader.is_alive(), 'Unclosed pipe')
            while not channel.empty():
                events.append(json.loads(channel.get()))
        finally:
            stop.set()
            if proc.poll() is None:
                proc.kill()
            proc.wait(5)
            if job is not None:
                limits = w.QueryInformationJobObject(job, w.JobObjectExtendedLimitInformation)
                stats['job_peak_mib'] = limits['PeakJobMemoryUsed']//MIB
                job.Close()
            if sampler:
                sampler.join(2)
            proc.stdout.close()
            proc.stdin.close()
            stats.update(exit=proc.returncode, elapsed_ms=ms(start))
            (path/'events.json').write_text(json.dumps(stats, indent=2), encoding='utf8')
            print({k: v for k, v in stats.items() if k != 'events'}, flush=True)
    check(stats['endpoint_samples'] > 0 and sum(e['event'] == 'ready' for e in events) == 1,
          'No observed worker readiness')
    if stage == 'bounds':
        check(proc.returncode == 0, 'Graph validation failed')
    elif stage == 'cancel':
        check(proc.returncode != 0 and 'terminate_ms' in stats and
              [e['event'] for e in events] == ['ready', 'start'], 'Not a pending first token')
    else:
        check(proc.returncode == 0, 'Worker failed')
        rows = [e for e in events if e['event'] == 'answer']
        expected = workload()[1]
        check([r['index'] for r in rows] == list(range(len(expected) if stage in ('score', 'reuse') else 1)),
              'Incomplete answers')
        for r in rows:
            r['expected'] = expected[r['index']][1].split()
            try:
                r['ok'] = json.loads(r['actual']) == r['expected']
            except ValueError:
                r['ok'] = False
        stats.update(correct=sum(r['ok'] for r in rows), count=len(rows),
                     compound=sum(r['ok'] for r in rows if len(r['expected']) > 1),
                     ttft_ms=median(r['ttft_ms'] for r in rows),
                     total_ms=median(r['total_ms'] for r in rows))
        print('Score', stats['correct'], len(rows), stats['ttft_ms'], stats['total_ms'], flush=True)
    return stats


def profile(path):
    evidence = {}
    for part in ('embedding', 'decoder'):
        f, = path.glob(part+'_*.json')
        check(f.stat().st_size < 40*MIB, 'Oversize trace')
        trace = json.loads(f.read_bytes())
        counts = Counter(e['args']['provider'] for e in trace
                         if e.get('cat') == 'Node' and e.get('args', {}).get('provider'))
        timings = [round(e['dur']/1000, 2) for e in trace if e.get('name') == 'model_run']
        check(counts and timings, 'No provider events')
        evidence[part] = dict(events=dict(counts), runs_ms=timings)
    return evidence


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--control', action='store_true')
    mode.add_argument('--live', metavar='MANIFEST_SHA256')
    mode.add_argument('--score-only', metavar='MANIFEST_SHA256')
    parser.add_argument('--reuse', action='store_true', help='Test exact nonzero rewind separately')
    args = parser.parse_args()
    check(not args.reuse or args.live, 'Use --reuse with --live')
    for path, value in PINS.items():
        check(path.resolve() == path and digest(path) == value, 'Invalid '+path.name)
    workload()
    config(CONTROL)
    check(LAB.resolve() == LAB, 'Wrong working directory')
    print('Validated inputs. Available RAM and commit MiB', spare(), flush=True)
    if args.check:
        return
    if args.live or args.score_only:
        verify(args.live or args.score_only)
        config(MODEL)
    LAB.mkdir(exist_ok=True)
    path = Path(tempfile.mkdtemp(dir=LAB, prefix='run-'))
    kind = 'e4' if args.live or args.score_only else 'e2'
    print(path, kind, flush=True)
    info = dict(model=kind, manifest=args.live or args.score_only, suite=PINS[SUITE])
    try:
        if kind == 'e4':
            info['bounds'] = run(path, 'bounds', kind)
        if args.score_only:
            info['score'] = run(path, 'score', kind)
            return
        info['profile'] = run(path, 'profile', kind)
        placement = info['graphs'] = profile(path/'profile')
        print(placement, flush=True)
        check(placement['decoder']['events'].get('RyzenAILightExecutionProvider', 0) > 0,
              'No AMD decoder events')
        if args.live:
            info['cancel'] = run(path, 'cancel', kind)
            info['score'] = run(path, 'score', kind)
            if args.reuse:
                info['reuse'] = run(path, 'reuse', kind)
                def answers(name):
                    return [e for e in info[name]['events'] if e['event'] == 'answer']
                paired = list(zip(answers('score'), answers('reuse'), strict=True))
                info['match'] = {k: sum(a[k] == b[k] for a, b in paired)
                                 for k in ('prompt_digest', 'sequence_digest', 'actual')}
                print('Paired matches', info['match'])
                check(info['match']['prompt_digest'] == len(paired), 'Different input IDs')
    finally:
        (path/'report.json').write_text(json.dumps(info, indent=2), encoding='utf8')


if __name__ == '__main__':
    check(sys.flags.isolated and sys.flags.dont_write_bytecode, 'Use -I -B')
    if sys.argv[1:2] == ['--worker']:
        worker(*sys.argv[2:])
    else:
        main()
