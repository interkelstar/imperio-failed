"""Replay disclosed Estuary synthetic gestures in an isolated installed Host."""
import argparse
from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent/'estuary_holdout'
EVIDENCE = STUDY/'evidence'
REFERENCE = '2df33d01136cbad3200f41051a9d99025c021abe83148482732f415f05b9547d'
CORRECTION = '0d773522ce29e8080a90b3d2e316de82c13cd7b1ad54a7c00253d25832072534'
sys.path[:0] = [str(HERE), str(STUDY/'acoustic'), str(HERE.parent/'stable_observer')]
try:
    import measured
    import recover
    import retry
    from paired import package
    from timeline import Timeline, BOUNDS, summarize
finally:
    del sys.path[:3]
from recover import HOST, PYTHON, LOCAL, SEAL, controller, digest, require, write


def sources():
    return {name: digest(HERE/name) for name in ('replay.py', 'timeline.py')}


def schedule(keys):
    original, _ = recover.verify_selection()
    correction = EVIDENCE/'interrupted/corrected.json'
    require(digest(correction) == CORRECTION and
            json.loads(correction.read_bytes())['sources'] == retry.procedure(),
            'Observer changed')
    journal = EVIDENCE/'receipts.jsonl'
    require(digest(journal) == REFERENCE, 'Reference changed')
    reference = {row['case']['key']: row for row in map(json.loads, journal.read_bytes().splitlines())}
    require(list(reference) == list(original), 'Reference cases changed')
    groups = []
    for key in list(reference) if keys is None else keys:
        require(key in reference, 'Unknown Estuary case')
        previous = reference[key]['case']['follows']
        if previous:
            require(groups and groups[-1] == [previous], 'Return needs its immediate predecessor')
            groups[-1].append(key)
        else:
            groups.append([key])
    return reference, groups


def navigation(h, stack, backend, output):
    import imperio_desktop
    from desk_engine import Engine
    host = imperio_desktop.Host

    def create(*args, **kw):
        kw['prefs'] = replace(kw['prefs'], backend=backend)
        return host(*args, **kw)

    trace, started = Timeline(), time.perf_counter_ns()
    try:
        with patch.object(imperio_desktop, 'Host', create), ExitStack() as loading:
            trace.watch(loading, Engine, '_launch', 'launch')
            trace.watch(loading, Engine, '_restore', 'restore')
            runner = h.Navigation(stack)
    finally:
        write(output/'loading.json', trace.export(started))
    require(runner.host.backend == runner.host.panel.prefs.backend == backend
            and runner.host.pool.worker.desktop and not runner.host.panel.persist
            and (backend == 'auto' or backend == runner.engine.backend), 'Backend mismatch')
    return runner


def measure(record, runner, keep, output):
    trace = Timeline()
    try:
        with ExitStack() as stack:
            trace.attach(stack, record)
            row = runner.run(record, keep_context=keep)
            require(row.get('kind') != 'scope', 'Lost isolated foreground')
        marks = trace.export(record.t0)
        require(row['frames'][1:] == [trace.produced, trace.consumed], 'Telemetry mismatch')
        return row, marks
    except Exception:
        # Preserve timing even if no independent after-state could be verified.
        write(output/'interrupted.json', dict(key=record.case.key,
              timing=trace.export(getattr(record, 't0', time.perf_counter_ns()))))
        raise


def replay(output, subject, backend, groups, reference):
    h, suite, _ = controller.load()
    Browser, Record = measured.observer(h, suite)
    cases = {case.key: case for case in suite.CASES}
    ledger = output/'diagnostics.jsonl'
    meta = dict(subject=subject, host=Path(sys.executable).name, source=h.c.initial,
                requested=backend, groups=groups, seal=SEAL, sources=sources(), reference=REFERENCE)
    count = 0
    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x', encoding='utf8', newline='\n') as f:
        audio = recover.recover()
        for key, (pcm, details) in audio.items():
            old = reference[key]
            require(old['clip_info'] == details and old['planned_pcm'] == sha256(pcm[0]).hexdigest()
                    and recover.eligible(details), 'PCM mismatch')
        runner = navigation(h, stack, backend, output)
        meta.update(actual=runner.engine.backend, model=runner.engine.model)
        write(output/'startup.json', meta)
        stack.enter_context(patch.object(h, 'HERE', output))
        for group in groups:
            first = group[0]
            emit, checksums = controller.generated(h, suite, first)
            with h.temporary_profile() as root, patch.object(h, 'pages', emit), ExitStack() as owned:
                target = Browser(Path(root), 'Chrome', suite.seed(first),
                                 suite.fixture(first)['site'], suite.FACT_KEY.get(first))
                owned.callback(target.close)
                previous = None
                for index, key in enumerate(group):
                    target.fact = suite.FACT_KEY.get(key)
                    reference_row = reference[key]
                    require(checksums == reference_row['html']
                            and runner.host.pool.engine is runner.engine
                            and runner.engine.backend == meta['actual'], 'Scene or engine changed')
                    receipt = dict(index=count, key=key, requested=backend, actual=meta['actual'],
                                   pcm=reference_row['planned_pcm'], html=checksums,
                                   follows=cases[key].follows, activation=reference_row['activation'])
                    if index and not previous['ok']:
                        receipt.update(skipped=first, ok=False)
                    else:
                        if index:
                            fields = ('key', 'order', 'y', 'documents', 'tabs', 'versions')
                            prior, current = previous['after'], target.observe()
                            require(all(prior[k] == current[k] for k in fields), 'Return source changed')
                        record = Record(cases[key], target, audio[key][0])
                        row, timing = measure(record, runner, index+1 < len(group), output)
                        require(row['pcm_sha256'] == receipt['pcm'], 'Different recording')
                        if index:
                            row['continued'] = all(prior[k] == row['before'][k] for k in fields)
                            row['ok'] &= row['continued'] and row['origin'] == previous['origin']
                        receipt.update(ok=row['ok'], result=row, timing=timing)
                        previous = row
                    f.write(json.dumps(receipt, ensure_ascii=False)+'\n')
                    f.flush()
                    count += 1
                runner.host.panel.interrupt()
    require(h.c.verify_imports() and sources() == meta['sources'], 'Runtime changed')
    controller.verified_seal(SEAL)
    meta.update(complete=True, count=count, sha256=digest(ledger))
    write(output/'manifest.json', meta)


def line(row):
    if 'skipped' in row:
        return [row['key'], 'dependency']
    r, timing = row['result'], row['timing']
    peaks = [timing['histograms'].get(name, {}).get('maximum') for name in (
        'dequeue.age_ms', 'exchange.pcm.giga_ms', 'exchange.pcm.ipc_ms', 'feed.interval_ms')]
    return [row['key'], row['actual'], r['ok'], r['frames'], r['faults'], *peaks]


def supervise(args, groups):
    identity = package(args.inventory, args.checksum, full=True)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='estuary-replay-'))
    print(output, flush=True)
    write(output/'request.json', dict(subject=identity, requested=args.backend,
          groups=groups, sources=sources(), seal=SEAL))
    cmd = [HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', output,
           args.inventory.resolve(), args.checksum, '--backend', args.backend]
    cmd += ['--keys', *args.keys] if args.keys else ['--all']
    keys = [key for group in groups for key in group]
    ledger = output/'diagnostics.jsonl'
    child = subprocess.Popen(cmd, cwd=output)
    try:
        child.wait(timeout=320+75*len(keys))
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if child.returncode:
        if (output/'error.json').is_file():
            print((output/'error.json').read_text('utf8'))
        raise RuntimeError('Installed replay failed')
    meta = json.loads((output/'manifest.json').read_bytes())
    rows = [json.loads(data) for data in ledger.read_bytes().splitlines()]
    require(meta['complete'] and meta['groups'] == groups and meta['requested'] == args.backend
            and meta['subject']['inventory'] == identity['inventory'] and meta['seal'] == SEAL
            and meta['count'] == len(keys) and [r['key'] for r in rows] == keys
            and meta['sources'] == sources() and meta['sha256'] == digest(ledger), 'Incomplete replay')
    print('key actual ok frames faults max_age_ms max_giga_ms max_ipc_ms max_feed_interval_ms')
    for row in rows:
        print(*line(row))
    events = [event for row in rows if 'timing' in row for event in row['timing']['events']]
    write(output/'aggregate.json', dict(bounds_ms=BOUNDS, histograms=summarize(events),
          faults=[line(r) for r in rows if r.get('result', {}).get('faults')]))


def main(argv):
    require(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    mode, *argv = argv
    require(mode in ('--subject', '--run', '--check'), 'Choose --run or --check')
    parser = argparse.ArgumentParser(description=__doc__)
    if mode == '--subject':
        parser.add_argument('output', type=Path)
    if mode != '--check':
        parser.add_argument('inventory', type=Path)
        parser.add_argument('checksum', type=str.lower)
        parser.add_argument('--backend', required=True, choices=('cpu', 'auto', 'vulkan'))
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--keys', nargs='+')
    selection.add_argument('--all', action='store_true')
    args = parser.parse_args(argv)
    reference, groups = schedule(args.keys)
    if mode == '--check':
        print('Static reference and schedule verified', groups)
        return
    require(Path(sys.executable).resolve() == (HOST if mode == '--subject' else PYTHON),
            'Installed interpreter required')
    if mode == '--run':
        return supervise(args, groups)
    output = args.output.resolve(strict=True)
    require(output.parent == LOCAL and re.fullmatch('estuary-replay-[a-z0-9_]+', output.name),
            'Unexpected output path')
    try:
        identity = package(args.inventory, args.checksum, full=False)
        request = json.loads((output/'request.json').read_bytes())
        require(request['subject']['inventory'] == args.checksum and request['sources'] == sources()
                and request['groups'] == groups and request['requested'] == args.backend
                and request['seal'] == SEAL, 'Unexpected request')
        replay(output, identity, args.backend, groups, reference)
    except Exception as exc:
        locations = [(Path(frame.filename).name, frame.lineno)
                     for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, locations])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
