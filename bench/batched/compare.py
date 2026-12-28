r"""Independent offline E4B scheduling experiment. Run -I -B -X utf8. See README.md."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import time
from threading import Event, Thread

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'src')]

from abi import verify, require
from decode import Decoder
from study import api, handoff, Policy, compare, emit, now, probes, replay


@contextmanager
def observe(pid, port=None):
    """Observe only our runtime's PID. Never publish endpoint addresses or unrelated counters."""
    import psutil
    import pywin32_bootstrap
    import win32pdh as pdh

    process = psutil.Process(pid)
    stop = Event()
    data = dict(samples=0, peak_engine_pct=0., peak_rss_mib=0, unexpected_tcp=0, pdh_errors=0)
    cpu = process.cpu_times()
    start = now()
    errors = []

    def watch():
        query = None
        counters = []
        try:
            try:
                query = pdh.OpenQuery()
                _, names = pdh.EnumObjectItems(None, None, 'GPU Engine', pdh.PERF_DETAIL_WIZARD)
                counters = [pdh.AddCounter(query, rf'\GPU Engine({name})\Utilization Percentage')
                            for name in set(names) if name.startswith(f'pid_{pid}_')
                            and ('Compute' in name or '3D' in name)]
                if counters:
                    pdh.CollectQueryData(query)
            except pdh.error:
                data['pdh_errors'] += 1
                counters = []
            while not stop.is_set():
                data['samples'] += 1
                data['peak_rss_mib'] = max(data['peak_rss_mib'], process.memory_info().rss//1048576)
                for c in process.net_connections('tcp'):
                    if (port is None or tuple(c.laddr) != ('127.0.0.1', port) or
                            c.raddr and c.raddr.ip != '127.0.0.1'):
                        data['unexpected_tcp'] += 1
                if counters:
                    try:
                        pdh.CollectQueryData(query)
                        for counter in counters:
                            value = pdh.GetFormattedCounterValue(counter, pdh.PDH_FMT_DOUBLE)[1]
                            data['peak_engine_pct'] = max(data['peak_engine_pct'], round(value, 3))
                    except (pdh.error, pdh.counter_status_error):
                        data['pdh_errors'] += 1
                stop.wait(.15)
        except Exception as exc:
            errors.append(type(exc).__name__)
        finally:
            if query is not None:
                pdh.CloseQuery(query)

    sampler = Thread(target=watch, name='Synthetic process counters')
    sampler.start()
    try:
        yield
    finally:
        stop.set()
        sampler.join()
        after = process.cpu_times()
        emit(group='placement', runtime='dll' if port is None else 'http', errors=errors,
             elapsed_ms=round(now()-start), cpu_ms=round(
                 1000*(after.user+after.system-cpu.user-cpu.system)), **data)
    require(not errors and not data['unexpected_tcp'], 'Monitor failure or unexpected TCP')
    require(data['peak_engine_pct'] > 0, 'No process GPU evidence')


def measure(mode, backend, args, episodes, baseline=None):
    policy = Policy(mode, backend)
    fixed = probes(policy, 2 if args.smoke else 8)
    timelines = [(e, replay(policy, e)) for e in episodes]
    results = fixed, timelines
    compare(mode, fixed, timelines, baseline or results, args.details)
    return results


def live(args):
    # All runtime validation and loading happens inside the lifetime job.
    from desk_engine import Engine
    from native import open_native

    started = now()
    emit(group='abi', **verify(weights=True))
    examples = [] if args.smoke else list(handoff.episodes(args.cases))
    load = now()
    with Engine('vulkan', 'e4') as server:
        head, tail = server._head, server._tail
        sample = head + api.PRIME + 'Speech: "Синтетическая запись"' + tail + '["'
        ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                    parse_special=True))['tokens']
        emit(group='server', load_ms=round(now()-load), tokens=len(ids))
        with observe(server.proc.pid, server.port):
            baseline = measure('http', server, args, examples)
    require(server.proc is None or server.proc.poll() is not None, 'Server did not exit')
    load = now()
    with open_native(args.singleton) as native:
        emit(group='direct', load_ms=round(now()-load), singleton=args.singleton, **native.placement)
        require(native.tokens(sample) == ids, 'Tokenizer mismatch')
        layers, total = native.placement.get('layers', (0, 0))
        require(layers == total and layers > 0, 'Cannot attest complete layer offload')
        with observe(os.getpid()):
            for mode in args.modes:
                measure(mode, Decoder(native, head, tail), args, examples, baseline)
    emit(group='done', elapsed_ms=round(now()-started),
         singleton_accepted=native.accepted, singleton_fallback=native.fallback)


def launch(args):
    from desk_engine import _environment
    from next_child import keep_child_local

    # No unrelated environment settings, plugin paths, network listeners or GPU overrides.
    env = _environment('')
    env.pop('LLAMA_API_KEY')
    command = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
               *sys.argv[1:], '--child']
    job = None
    proc = subprocess.Popen(command, cwd=HERE, env=env, stdin=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job = keep_child_local(proc)
        proc.stdin.write(b'GO')
        proc.stdin.close()
        status = proc.wait(timeout=180 if args.smoke else 900)
        require(status == 0, f'Benchmark worker failed, status {status:#x}')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if job:
            job.Close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--live', action='store_true')
    action.add_argument('--check', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--smoke', action='store_true', help='Only two fixed requests, no replay')
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--singleton', action='store_true', help='Check argmax before full grammar')
    parser.add_argument('--modes', nargs='+', choices=('serial', 'draft', 'fused'),
                        default=('serial', 'draft', 'fused'))
    parser.add_argument('--cases', nargs='+', choices=(*handoff.DEFAULT, 'b97'),
                        default=('b74', 'b77', 'b97'))
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode,
            'Use -I -B -X utf8')
    if args.check:
        from checks import run_tests
        emit(group='static_abi', **verify())
        run_tests()
    elif args.child:
        require(sys.stdin.buffer.read(2) == b'GO', 'Missing owner')
        live(args)
    else:
        launch(args)


if __name__ == '__main__':
    main()
