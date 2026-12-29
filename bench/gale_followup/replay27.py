"""Revisit the two disclosed Gale retitles on installed 0.2.27 only."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
ORIGINAL = SCRIPT.parents[1]/'gale_replay'
PINS = {
    'diagnose.py': '91548c626116660b02fd6f489e15817e05aa36367c8c754c1baa344d6a91932a',
    'checkpoints.py': '38a6e62327af90be92ee2c9e693c132511c556f182b22d50edc66aa693a4980d',
}
if not all(sha256((ORIGINAL/name).read_bytes()).hexdigest() == pin for name,pin in PINS.items()):
    raise RuntimeError('Gale diagnostic changed')
sys.path.insert(0, str(ORIGINAL))
try:
    import diagnose as d
finally:
    sys.path.pop(0)
from diagnose import gale, adapter, HOST, PYTHON, LOCAL, check, digest, read, write


def inventory(path, expected):
    canonical = path.resolve(strict=True)
    check(canonical == path.absolute() and canonical.name == 'installed.json'
          and canonical.parent.parent == LOCAL/'delivery'
          and re.fullmatch('release-[a-z0-9_]+', canonical.parent.name)
          and re.fullmatch('[a-f0-9]{64}', expected) and expected != d.PACKAGE)
    raw = canonical.read_bytes()
    check(sha256(raw).hexdigest() == expected, 'Unexpected inventory digest')
    data = json.loads(raw)
    files = data['files']
    service = {k:v for k,v in files.items() if Path(k).name.casefold() in gale.service.NAMES}
    check(data['version'] == '0.2.27' and service == {gale.service.SERVICE:gale.service.HASH}
          and data['product'] != read(d.ARCHIVE/'inventory.json')['product'])
    source = {Path(p).name: v for p,v in files.items() if Path(p).parent == Path('src')
              and p.endswith('.py') and (Path(p).stem.startswith('desk_') or Path(p).stem in (
                  'focus','imperio_desktop','raw','next_child','next_uia','next_audio','next_giga','next_relevance'))}
    check({'desk_engine.py','desk_session.py','imperio_desktop.py','next_giga.py'} <= source.keys())
    base = dict(version=data['version'], product=data['product'], inventory=expected,
                service=gale.service.HASH, host=files['bin/Imperio.exe'])
    count = sum(p.startswith(('src/', 'bin/', '.local/py/python')) for p in files)
    return dict(base, verified_files=len(files)), dict(base, verified_files=count), source


def installed(args, full):
    expected = args.full if full else args.subject
    identity = gale.base.paired.package(args.inventory, args.checksum, full=full)
    binary = gale.APP/gale.service.SERVICE
    check(binary.resolve(strict=True) == binary and digest(binary) == gale.service.HASH)
    check(dict(identity, service=gale.service.HASH) == expected, 'Wrong installed product')


def request(args):
    check(args.keys and set(args.keys) <= set(d.CASES) and args.backend in ('auto','cpu','vulkan'))
    sources = d.sources()
    check(sources['diagnostics'] == PINS)
    return dict(inventory=args.checksum, release=args.inventory.relative_to(LOCAL).as_posix(),
                baseline=d.PACKAGE, seal=d.SEAL, audio=d.SOUND, reference=d.REFERENCE,
                sources=sources, followup=digest(SCRIPT), keys=args.keys, requested=args.backend)


def virtual_state(runner, stack):
    """Keep simulated async state in step with the two delivered virtual keys.

    The historical watchdog supplied a down state only for the duration of a
    hold. A tap also has a Ctrl make before the primary key and two breaks.
    No input injection, changes to native focus, or gesture handling here.
    """
    import desk_ui
    panel = runner.host.panel
    source, callback = desk_ui.user, panel.key
    state = set()

    class Keyboard:
        def __getattr__(self, field):
            return getattr(source, field)

        def GetAsyncKeyState(self, key):
            if key in (runner.ctrl, runner.F8):
                return 0x8000 if key in state else 0
            return source.GetAsyncKeyState(key)

    def deliver(code, down, ms=None):
        if code in (runner.ctrl, runner.F8):
            (state.add if down else state.discard)(code)
        return callback(code, down, ms)

    stack.enter_context(patch.object(desk_ui, 'user', Keyboard()))
    stack.enter_context(patch.object(panel, 'key', deliver))
    return state


def replay(args, output, suite, reference):
    installed(args, full=False)
    check(read(output/'request.json') == request(args) and read(output/'inventory.json') == args.full)
    sys.path.insert(0, str(gale.base.MARINA))
    import score as h
    check(h.HERE == gale.base.MARINA and h.APP == gale.APP and h.SUBJECT and h.c.initial == args.source)
    cases = {case.key:case for case in suite.configure(h)}
    Browser, Record = gale.base.measured.observer(h, suite)
    ledger = output/'diagnostics.jsonl'
    meta = dict(request(args), subject=args.subject, host=Path(sys.executable).name,
                source=h.c.initial, services=[])

    def exclusive(engine=None):
        gale.service.inspect_service(engine, meta['services'])

    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x', encoding='utf8', newline='\n') as stream:
        exclusive()
        pcm, clips = gale.bank.make(suite, d.SEAL, write, False)
        exclusive()
        check(digest(gale.bank.BANK) == d.SOUND)
        for key, original in reference.items():
            check(clips[key] == original['clip'] and
                  sha256(pcm[key][0]).hexdigest() == original['pcm_sha256'] == clips[key]['sha256'])
        runner = adapter.navigation(h, stack, args.backend, output)
        state = virtual_state(runner, stack)
        engine = runner.engine
        exclusive(engine)
        meta.update(actual=engine.backend, model=engine.model)
        write(output/'startup.json', meta)
        for index, key in enumerate(args.keys):
            original = reference[key]
            with gale.base.fixture(h, suite, Browser, None, output, key) as (target, checksums):
                exclusive(engine)
                target.fact = suite.fixture(key)['topic']
                check(checksums == original['checksums'] and runner.host.pool.engine is engine
                      and engine.backend == meta['actual'])
                record = Record(cases[key], target, pcm[key])
                with patch.object(adapter, 'Timeline', d.Checkpoints):
                    row, timing = adapter.measure(record, runner, False, output)
                check(not state and row['pcm_sha256'] == original['pcm_sha256'])
                receipt = dict(index=index, key=key, actual=meta['actual'], gesture=original['gesture'],
                               pcm=row['pcm_sha256'], html=list(checksums.values()),
                               result=d.compact(row), timing=timing)
                stream.write(json.dumps(receipt)+'\n')
                stream.flush()
                runner.host.panel.interrupt()
                exclusive(engine)
    exclusive()
    check(h.c.verify_imports() and request(args) == read(output/'request.json'))
    d.baseline()
    meta.update(complete=True, sha256=digest(ledger), loading=digest(output/'loading.json'))
    write(output/'manifest.json', meta)


def audit(args, output, reference):
    meta = read(output/'manifest.json')
    ledger = output/'diagnostics.jsonl'
    spec = read(output/'request.json')
    check(meta['complete'] and meta['sha256'] == digest(ledger)
          and meta['loading'] == digest(output/'loading.json')
          and spec == request(args) and all(meta[k] == v for k,v in spec.items())
          and meta['source'] == args.source and meta['subject'] == args.subject
          and meta['host'] == HOST.name and read(output/'inventory.json') == args.full)
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    check([r['key'] for r in rows] == args.keys and all(t['passed'] for t in meta['services'])
          and [t['phase'] for t in meta['services']] ==
          ['empty']*2 + ['owned']*(1+2*len(rows)) + ['empty'])
    print('key actual ok changed rename sent frames peak_age_ms refusals')
    for idx, row in enumerate(rows):
        source = reference[row['key']]
        result, timing = row['result'], row['timing']
        check(row['index'] == idx and row['actual'] == meta['actual']
              and row['pcm'] == source['pcm_sha256'] and row['html'] == list(source['checksums'].values())
              and row['gesture'] == source['gesture'])
        events = timing['events']
        sites = [e['sites'] for e in events if e['op'] == 'refusal']
        print(row['key'], row['actual'], result['ok'], result['changed_message'],
              result['rename_observed'], result['sent'], result['frames'], result['peak_age_ms'], sites)
        check('profile_error' not in timing and not any(e.get('probe_error') for e in events)
              and any(e['op'] == 'snapshot' for e in events)
              and (not result['sent'] or timing['profiles']), 'Incomplete instrumentation')
    return rows


def supervise(args, reference):
    gale.service.inspect_service(None, [])
    installed(args, full=True)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='gale-followup-'))
    print(output, flush=True)
    write(output/'inventory.json', args.full)
    write(output/'request.json', request(args))
    child = subprocess.Popen([HOST, '-I', '-B', '-X', 'utf8', SCRIPT, '--subject', output,
                              args.inventory, args.checksum, '--backend', args.backend,
                              '--keys', *args.keys], cwd=output)
    try:
        child.wait(timeout=350+75*len(args.keys))
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
        gale.service.inspect_service(None, [])
        check(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if child.returncode:
        if (output/'error.json').is_file():
            print(read(output/'error.json'))
        raise RuntimeError(f'Installed follow-up exited {child.returncode}')
    rows = audit(args, output, reference)
    events = [e for row in rows for e in row['timing']['events']]
    write(output/'aggregate.json', dict(bounds_ms=adapter.BOUNDS, histograms=adapter.summarize(events)))


def main(argv):
    check(sys.flags.isolated and sys.dont_write_bytecode and argv)
    mode, *argv = argv
    suite, reference = d.baseline()  # Original .26 pins apply only to the frozen archive.
    if mode == '--check':
        check(not argv)
        for key,row in reference.items():
            check(d.compact(row)['rename_observed'])
            print(key, row['pcm_sha256'])
        return
    check(mode in ('--run','--subject','--audit'))
    parser = argparse.ArgumentParser(description=__doc__)
    if mode != '--run':
        parser.add_argument('output', type=Path)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('checksum', type=str.lower)
    if mode != '--audit':
        parser.add_argument('--backend', required=True, choices=('cpu','auto','vulkan'))
        parser.add_argument('--keys', required=True, nargs='+', choices=d.CASES)
    args = parser.parse_args(argv)
    args.full, args.subject, args.source = inventory(args.inventory, args.checksum)
    args.inventory = args.inventory.resolve(strict=True)
    if mode != '--run':
        output = args.output.resolve(strict=True)
        check(output.parent == LOCAL and re.fullmatch('gale-followup-[a-z0-9_]+', output.name))
        if mode == '--audit':
            spec = read(output/'request.json')
            args.keys, args.backend = spec['keys'], spec['requested']
            return audit(args, output, reference)
    check(Path(sys.executable).resolve() == (HOST if mode == '--subject' else PYTHON))
    if mode == '--run':
        return supervise(args, reference)
    try:
        # The installed startup.zip selects the private application root.
        # All synthetic output locations are separately validated absolute paths.
        check(Path.cwd() == gale.APP == HOST.parents[1])
        replay(args, output, suite, reference)
    except Exception as exc:
        sites = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, sites])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
