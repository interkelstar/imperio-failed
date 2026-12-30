"""Single-pass installed acceptance. Exclusive isolated Windows desktop only."""
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
import os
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
LOCAL = ROOT/'.local'
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
HOST = APP/'bin/Imperio.exe'
PYTHON = APP/'.local/py/python.exe'
SHARED = ROOT/'bench/acceptance'
MARINA = ROOT/'bench/marina_holdout'
OBSERVER = ROOT/'bench/stable_observer'
RESERVE = HERE/'reserve' if (HERE/'reserve').exists() else LOCAL/'estuary-reserve'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def files():
    paths = [*sorted(SHARED.glob('*.py')), MARINA/'score.py', MARINA/'route.py',
             MARINA/'briefs.py', OBSERVER/'paired.py',
             *(HERE/name for name in ('README.md', 'measure.py', 'route.py', 'run.py',
                                       'review.py', 'sound.py'))]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def verified_seal(expected):
    path = RESERVE/'reservation.json'
    require(digest(path) == expected, 'Unexpected reservation')
    frozen = json.loads(path.read_bytes())
    require(frozen['sources'] == files() and frozen['tasks'] == digest(RESERVE/'deck.json'),
            'Reservation changed')
    return frozen


def package(inventory, checksum, full):
    sys.path.insert(0, str(OBSERVER))
    try:
        import paired
    finally:
        sys.path.pop(0)
    require(Path(paired.__file__).resolve() == OBSERVER/'paired.py', 'Wrong inventory reader')
    result = paired.package(inventory, checksum, full=full)
    require(result['version'] == '0.2.24', 'Unexpected installed version')
    return result


def load():
    # Marina enforces an installed interpreter with just the designated
    # harness paths. Never import development application code.
    sys.path.insert(0, str(MARINA))
    import score as h
    require(h.HERE == MARINA and h.APP == APP, 'Unidentified adapter')
    # Load the new case file under an unambiguous module name. The old
    # controller is reused only for its protected windows, Host and judge.
    import importlib.util
    modules = []
    for name in ('route', 'measure'):
        spec = importlib.util.spec_from_file_location('estuary_'+name, HERE/(name+'.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules.append(module)
    suite, measure = modules
    require(suite.DECK == RESERVE, 'Different reservation path')
    for key in ('HOLD', 'PRIMARY_FIRST', 'BELOW', 'OTHER', 'VISIBLE', 'FACTS', 'FACT_KEY'):
        setattr(h, key, getattr(suite, key))
    h.PAGES = h.c.PAGES = {}
    return h, suite, measure.observer(h, suite)


def generated(h, suite, key):
    pages, h.labels, contents = suite.build(key)
    h.PAGES.clear()
    h.PAGES.update(pages)
    order = suite.layout(key)
    checksums = {}

    def emit(root, seed, site):
        require(seed == suite.seed(key) and site == suite.fixture(key)['site'], 'Unexpected page request')
        links = []
        from random import Random
        rng = Random(seed)
        for uid in order:
            path = root/(str(rng.getrandbits(52))+'.html')
            require(path.resolve().parent == root.resolve(), 'Out of scope')
            with path.open('xb') as f:
                f.write(contents[uid])
            links.append(path)
            checksums[uid] = digest(path)
        require(checksums == suite.identities(contents), 'Page content changed')
        return order, links

    return emit, checksums


def run(output, identity, seal, probe):
    h, suite, (Browser, Record) = load()
    c = h.c
    selected = [case for case in suite.CASES if not probe or case.key in suite.VISIBLE]
    ledger = output/'receipts.jsonl'
    meta = dict(subject=identity, host=Path(sys.executable).name, source=c.initial, seal=seal,
                cases=[case.key for case in selected], probe=probe, native=True, wts=not probe)
    rows = []
    with c.trial_owner(), ExitStack() as stack, ledger.open('x', encoding='utf8', newline='\n') as f:
        if not probe:
            with patch.object(h, 'HERE', HERE):
                audio = h.stimuli()
            require(list(audio) == meta['cases'] and all(len(info) == 1 and
                    info[0]['chunks'] == 1 and info[0]['longest_quiet_ms'] <= 300
                    for _, info in audio.values()), 'Acoustic range not met')
            runner = h.Navigation(stack)
            meta.update(backend=runner.engine.backend, model=runner.engine.model)
        stack.enter_context(patch.object(h, 'HERE', output))
        for first in selected:
            if first.follows:
                continue
            emit, checksums = generated(h, suite, first.key)
            seed = suite.seed(first.key)
            site = suite.fixture(first.key)['site']
            with h.temporary_profile() as root, patch.object(h, 'pages', emit), ExitStack() as group:
                target = Browser(Path(root), 'Chrome', seed, site, suite.FACT_KEY.get(first.key))
                group.callback(target.close)
                sequence = [first, *[case for case in selected if case.follows == first.key]]
                for index, case in enumerate(sequence):
                    key = case.key
                    target.fact = suite.FACT_KEY.get(key)
                    if probe:
                        state = target.observe()
                        require(target.prepared and state['first_pair'] and state['fact']
                                and state['centre_hit'] and state['percent'] == 0,
                                'No reliable starting evidence')
                        row = dict(before=state)
                    else:
                        pcm, info = audio[key]
                        if index and not rows[-1]['ok']:
                            row = dict(kind='dependency', blocked_by=first.key, ok=False)
                        else:
                            if index:
                                prior = rows[-1]['after']
                                before = target.observe()
                                require(all(prior[k] == before[k] for k in (
                                    'key', 'order', 'y', 'documents', 'tabs', 'versions')),
                                    'Different return source')
                            record = Record(case, target, pcm)
                            row = runner.run(record, keep_context=index+1 < len(sequence))
                            require(row.get('kind') != 'scope', 'Lost isolated foreground')
                            require(row['pcm_sha256'] == sha256(pcm[0]).hexdigest(), 'PCM changed')
                            if index:
                                row['continued'] = all(prior[k] == row['before'][k] for k in (
                                    'key', 'order', 'y', 'documents', 'tabs', 'versions'))
                                row['ok'] &= row['continued'] and row['origin'] == rows[-1]['origin']
                        row.update(clip_info=info, planned_pcm=sha256(pcm[0]).hexdigest(),
                                   activation='hold' if key in suite.HOLD else 'tap',
                                   first_up='F8' if key in suite.PRIMARY_FIRST else 'Ctrl')
                    row.update(case=asdict(case), seed=seed, site=site, html=checksums, browser='Chrome')
                    rows.append(row)
                    f.write(json.dumps(row, ensure_ascii=False)+'\n')
                    f.flush()
                if not probe:
                    runner.host.panel.interrupt()
    require(c.verify_imports() and meta['cases'] == [r['case']['key'] for r in rows],
            'Runtime or order changed')
    verified_seal(seal)
    meta.update(complete=True, sha256=digest(ledger))
    if not probe:
        meta['passed'] = all(r['ok'] for r in rows)
    write(output/'manifest.json', meta)


def supervise(probe, inventory, checksum, seal):
    identity = package(inventory, checksum, full=not probe)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='estuary-trial-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    cmd = [PYTHON if probe else HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
           '--observe' if probe else '--subject', output, inventory.resolve(), checksum, seal]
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
    require(meta['complete'] and meta['seal'] == seal and digest(ledger) == meta['sha256']
            and len(ledger.read_bytes().splitlines()) == (4 if probe else 24), 'Incomplete trial')
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    print('Complete', output)


def main(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and args, 'Use -I -B')
    mode, *args = args
    require(Path(sys.executable).resolve() == (HOST if mode == '--subject' else PYTHON),
            'Installed subject required')
    verified_seal(args[-1])
    if mode in ('--probe', '--trial') and len(args) == 3:
        return supervise(mode == '--probe', Path(args[0]), args[1].lower(), args[2])
    require(mode in ('--subject', '--observe') and len(args) == 4, 'Unexpected arguments')
    output = Path(args[0]).resolve(strict=True)
    require(output.parent == LOCAL and re.fullmatch('estuary-trial-[a-z0-9_]+', output.name),
            'Unexpected output path')
    try:
        identity = package(Path(args[1]), args[2], full=False)
        run(output, identity, args[3], mode == '--observe')
    except Exception as exc:
        trace = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, trace])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
