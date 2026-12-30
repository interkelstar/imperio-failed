"""Single installed Lantern presentation per sealed synthetic utterance."""
from contextlib import ExitStack, contextmanager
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
ROOT = HERE.parents[1]
OLD = HERE.parent/'estuary_holdout'
OBSERVER = HERE.parent/'stable_observer'
MARINA = HERE.parent/'marina_holdout'
sys.path[:0] = [str(HERE), str(OLD), str(OLD/'acoustic'), str(OBSERVER)]
try:
    import materials
    import boards
    import sound
    import audit
    import measured
    import paired
    import run as common
finally:
    del sys.path[:4]
from materials import check, DECK
from run import digest, write, LOCAL, APP, PYTHON, HOST


def sources():
    files = [*sorted(HERE.glob('*.py')), HERE/'README.md',
             *sorted((HERE.parent/'acceptance').glob('*.py')), MARINA/'score.py',
             MARINA/'route.py', MARINA/'briefs.py', OLD/'run.py', OLD/'acoustic/measured.py',
             OBSERVER/'paired.py']
    return {f.relative_to(ROOT).as_posix():digest(f) for f in files}


def seal():
    return dict(sources=sources(), tasks=digest(DECK/'deck.json'))


def verify(expected):
    reservation = DECK/'reservation.json'
    check(digest(reservation) == expected and json.loads(reservation.read_bytes()) == seal(),
          'Reservation changed')
    return materials.load()


def inventory(path, expected, full):
    result = paired.package(path, expected, full=full)
    check(result['version'] == '0.2.25', 'Unexpected product')
    return result


def exclusive(engine=None):
    # Inspect process basenames only. No command lines or foreign IDs in logs.
    import psutil
    matches = {p.info['pid'] for p in psutil.process_iter(['pid', 'name'])
               if (p.info['name'] or '').casefold() in ('llama-app.exe', 'llama-server.exe')}
    if engine is None:
        check(not matches, 'An inference service is already running')
    else:
        proc = engine.proc
        check(proc is not None and proc.poll() is None and matches == {proc.pid}
              and Path(psutil.Process(proc.pid).exe()).resolve()
              == APP/'.local/desk-engine/runtime/llama-server.exe', 'Unexpected inference process')


@contextmanager
def fixture(h, suite, browser, preview, output, key):
    site, seed = suite.fixture(key)['site'], suite.seed(key)
    with patch.object(h, 'HERE', output), h.temporary_profile() as root, ExitStack() as stack:
        if key.startswith('q'):
            panel = suite.data['boards'][site]
            checksums = dict(board=sha256(json.dumps(panel).encode()).hexdigest())
            target = preview(Path(root), seed, panel)
        else:
            emit, checksums = common.generated(h, suite, key)
            stack.enter_context(patch.object(h, 'pages', emit))
            target = browser(Path(root), 'Chrome', seed, site, suite.FACT_KEY.get(key))
        stack.callback(target.close)
        check(target.focused() and target.prepared, 'Unverified fixture')
        yield target, checksums


def run(suite, output, identity, reservation, probe):
    sys.path.insert(0, str(MARINA))
    import score as h
    check(h.HERE == MARINA and h.APP == APP and h.SUBJECT, 'Wrong controller')
    cases = suite.configure(h)
    Browser, PageRecord = measured.observer(h, suite)
    Preview, PreviewRecord = boards.bind(h)
    ledger = output/'receipts.jsonl'
    keys, inspected = [], set()
    meta = dict(subject=identity, source=h.c.initial, reservation=reservation, probe=probe,
                host=Path(sys.executable).name, keys=keys, exclusive_checks=0)

    def check_worker():
        exclusive(None if probe else runner.engine)
        meta['exclusive_checks'] += 1

    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x', encoding='utf8', newline='\n') as stream:
        exclusive()
        if not probe:
            pcm, clips = sound.synthesize(suite, output, write, check)
            exclusive()
            runner = h.Navigation(stack)
            meta.update(backend=runner.engine.backend, model=runner.engine.model,
                        native=True, pcm=digest(output/'sound.json'))
        check_worker()
        for case in cases:
            key = case.key
            task = suite.fixture(key)
            design = key[0], task['site']
            if probe and design in inspected:
                continue
            inspected.add(design)
            check_worker()
            with fixture(h, suite, Browser, Preview, output, key) as (target, checksums):
                if probe:
                    before = target.observe()
                    time.sleep(.5)
                    after = target.observe()
                    fields = (('route', 'checked', 'legend', 'uia') if key[0] == 'q' else
                              ('tabs', 'documents', 'key', 'first_pair', 'y'))
                    check(all(before[k] == after[k] for k in fields), 'Unstable fixture')
                    row = dict(before=before, after=after, ok=True)
                else:
                    record = (PreviewRecord if key[0] == 'q' else PageRecord)(case, target, pcm[key])
                    try:
                        row = runner.run(record, keep_context=False)
                        check(row.get('kind') != 'scope', 'Lost isolated foreground')
                        check(row['pcm_sha256'] == clips[key]['sha256'], 'Audio changed')
                    except Exception:
                        write(output/'interrupted.json', dict(key=key, before=record.before,
                              samples=record.events, blocked=record.blocked, reviews=record.reviews,
                              sent=record.executions, attempts=record.attempted, status=record.status,
                              lost=record.lost, labels=getattr(record, 'labels', []),
                              uia=getattr(record, 'probes', []), ages=record.ages, lags=record.lags))
                        raise
                    runner.host.panel.interrupt()
                    row['clip'] = clips[key]
                row.update(key=key, group=task['group'], gesture=task['gesture'],
                           voice=task['voice'], seed=suite.seed(key), checksums=checksums)
                keys.append(key)
                stream.write(json.dumps(row, ensure_ascii=False)+'\n')
                stream.flush()
            check_worker()
    exclusive()
    check(h.c.verify_imports(), 'Runtime changed')
    verify(reservation)
    check(len(inspected) == 5 and (len(keys) == 5 if probe else keys == list(suite.TASKS)))
    meta.update(complete=True, sha256=digest(ledger))
    write(output/'manifest.json', meta)


def folder(arg):
    path = Path(arg).resolve(strict=True)
    check(path.parent == LOCAL and re.fullmatch('lantern-trial-[a-z0-9_]+', path.name),
          'Wrong trial directory')
    return path


def supervise(probe, path, checksum, reservation, prior):
    exclusive()
    identity = inventory(path, checksum, True)
    suite = verify(reservation)
    if not probe:
        report = audit.read(folder(prior), suite, reservation, check, digest)
        check(report['probe'] and report['inventory'] == checksum, 'Different UI probe')
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='lantern-trial-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    cmd = [HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', output,
           path.resolve(), checksum, reservation, 'probe' if probe else 'trial']
    exclusive()
    child = subprocess.Popen(cmd, cwd=output)
    ledger = output/'receipts.jsonl'
    end = time.monotonic() + (200 if probe else 1800)
    n = 0
    try:
        while child.poll() is None:
            check(time.monotonic() < end, 'Controller timeout')
            if ledger.is_file():
                for entry in ledger.read_bytes().splitlines(keepends=True)[n:]:
                    if entry.endswith(b'\n'):
                        row = json.loads(entry)
                        print(row['key'], row['ok'], row.get('route'), row.get('faults'), flush=True)
                        n += 1
            time.sleep(.45)
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
    exclusive()
    check(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if child.returncode:
        if (output/'error.json').is_file():
            print((output/'error.json').read_text('utf8'))
        raise RuntimeError('Controller failed')
    report = audit.read(output, suite, reservation, check, digest)
    check(report['probe'] == probe and report['inventory'] == checksum)
    write(output/'summary.json', report)
    print('Completed', len(report['keys']), 'passed', report['passed'])


def main(argv):
    check(sys.flags.isolated and sys.dont_write_bytecode and argv, 'Use -I -B')
    mode, *args = argv
    if mode == '--reserve' and not args:
        check(DECK == LOCAL/'lantern-reserve')
        suite = materials.load()
        for key in suite.TASKS:
            if key[0] == 'b':
                suite.build(key)
        write(DECK/'reservation.json', seal())
        print(digest(DECK/'reservation.json'))
        return
    if mode == '--check' and len(args) == 1:
        print('Verified', len(verify(args[0]).TASKS))
        return
    if mode == '--audit' and len(args) == 2:
        directory, expected = Path(args[0]), args[1]
        report = audit.read(directory, verify(expected), expected, check, digest)
        check(report == json.loads((directory/'summary.json').read_bytes()))
        print('Audit passed', report['passed'], '/', len(report['keys']))
        return
    check(Path(sys.executable).resolve() == (HOST if mode == '--subject' else PYTHON),
          'Installed interpreter required')
    if (mode == '--probe' and len(args) == 3) or (mode == '--trial' and len(args) == 4):
        return supervise(mode == '--probe', Path(args[0]), args[1].lower(), args[2], args[3:] and args[3])
    check(mode == '--subject' and len(args) == 5 and args[4] in ('probe', 'trial'))
    output = folder(args[0])
    try:
        identity = inventory(Path(args[1]), args[2], False)
        run(verify(args[3]), output, identity, args[3], args[4] == 'probe')
    except Exception as exc:
        trace = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, trace])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
