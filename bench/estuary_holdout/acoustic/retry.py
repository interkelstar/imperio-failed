"""Use the corrected external observer on the exact frozen audio sequence."""
from contextlib import ExitStack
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
sys.path.insert(0, str(HERE))
try:
    import recover
    import measured
finally:
    sys.path.pop(0)
from recover import (HOST, LOCAL, PYTHON, SEAL, controller, digest, package, require,
                     verify_selection, write)


def procedure():
    require(digest(recover.SUMMARY) == '386d1b491da4eac4aa9c18a690ce5a8cf7031b69fdf0a566bfe2cf34bb341fca',
            'New audio after first presentation')
    return {f: digest(HERE/f) for f in ('retry.py', 'measured.py', 'correction.md')}


def dwell():
    """Wait for the independent Chrome memory report before leaving a page."""
    h, suite, _ = controller.load()
    Browser, _ = measured.observer(h, suite)
    receipts = []
    with h.c.trial_owner(), patch.object(h, 'HERE', LOCAL):
        for case in suite.CASES:
            if case.key not in suite.VISIBLE:
                continue
            key = case.key
            emit, checksums = controller.generated(h, suite, key)
            with h.temporary_profile() as root, patch.object(h, 'pages', emit), ExitStack() as context:
                target = Browser(Path(root), 'Chrome', suite.seed(key), suite.fixture(key)['site'],
                                 suite.FACT_KEY[key])
                context.callback(target.close)
                initial = target.observe()
                time.sleep(3)
                final = target.observe()
                require(target.prepared and initial['fact'] and final['fact'] and all(
                    initial[field] == final[field] for field in ('tabs','documents','versions','key','y')),
                    'Observer unavailable on unchanged fixture')
                print('Dwell passed', key, final['wrapped'], flush=True)
                receipts.append(dict(key=key, html=checksums, initial=initial, final=final))
    require(len(receipts) == 4 and any(r['final']['wrapped'][0] for r in receipts),
            'No observed late decoration')
    write(recover.INITIAL.parent/'interrupted/corrected.json', dict(
        sources=procedure(), observations=receipts))


def bind(output):
    load = controller.load

    def loaded():
        h, suite, _ = load()
        h.stimuli = recover.recover

        class Capture(h.Navigation):
            def run(self, record, *, keep_context):
                try:
                    return super().run(record, keep_context=keep_context)
                except Exception:
                    # Preserve available synthetic evidence before propagating
                    # any interruption. Never invent an after state.
                    write(output/'interrupted.json', dict(
                        key=record.case.key, before=record.before, events=record.events,
                        uia=record.probes, changes=record.captions, labels=record.labels,
                        misses=record.misses, samples=record.samples, gap=record.gap,
                        overlay=record.panel, status=record.status, entries=record.executions,
                        attempted=record.attempted, count=record.attempt_count,
                        blocked=record.blocked, reviews=record.reviews, lost=record.lost))
                    raise

        h.Navigation = Capture
        return h, suite, measured.observer(h, suite)

    controller.load = loaded


def supervise(inventory, checksum):
    identity = package(inventory, checksum, full=True)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='estuary-trial-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    cmd = [HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', output,
           inventory.resolve(), checksum]
    child = subprocess.Popen(cmd, cwd=output)
    end = time.monotonic()+1200
    ledger = output/'receipts.jsonl'
    seen = 0
    try:
        while child.poll() is None:
            require(time.monotonic() < end, 'Controller timeout')
            if ledger.exists():
                for line in ledger.read_bytes().splitlines(keepends=True)[seen:]:
                    if line.endswith(b'\n'):
                        row = json.loads(line)
                        print(row['case']['key'], row.get('ok'), row.get('route'),
                              row.get('max_observation_gap_ms'), flush=True)
                        seen += 1
            time.sleep(.45)
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
    if child.returncode:
        if (output/'error.json').exists():
            print((output/'error.json').read_text('utf8'))
        raise RuntimeError('Controller failed')
    meta = json.loads((output/'manifest.json').read_bytes())
    require(meta['complete'] and meta['seal'] == SEAL and digest(ledger) == meta['sha256']
            and len(ledger.read_bytes().splitlines()) == 24, 'Incomplete trial')
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    recover.crosscheck(output)


def main(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and args, 'Use -I -B')
    mode, *args = args
    require(Path(sys.executable).resolve() == (HOST if mode == '--subject' else PYTHON),
            'Use installed interpreter')
    verify_selection()
    if mode == '--dwell' and len(args) == 2:
        package(Path(args[0]), args[1], full=False)
        return dwell()
    require(json.loads((recover.INITIAL.parent/'interrupted/corrected.json').read_bytes())['sources']
            == procedure(), 'Different post-dwell observer')
    if mode == '--trial' and len(args) == 2:
        return supervise(Path(args[0]), args[1].lower())
    require(mode == '--subject' and len(args) == 3, 'Unexpected caller')
    output = Path(args[0]).resolve(strict=True)
    require(output.parent == LOCAL and re.fullmatch('estuary-trial-[a-z0-9_]+', output.name),
            'Unexpected output path')
    try:
        identity = package(Path(args[1]), args[2], full=False)
        bind(output)
        controller.run(output, identity, SEAL, False)
    except Exception as exc:
        trace = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, trace])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
