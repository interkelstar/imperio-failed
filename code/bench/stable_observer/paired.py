"""Paired, synthetic development replay of two disclosed browser studies."""
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import file_digest, sha256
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
SCHEDULE = {
    'steps_holdout': (
        ('b523', 'marked'), ('b523', 'plain'),
        ('b516', 'plain'), ('b516', 'marked'),
        ('b523', 'plain'), ('b523', 'marked')),
    'atelier_holdout': (
        ('b455', 'plain'), ('b455', 'marked'),
        ('b461', 'marked'), ('b461', 'plain')),
}
ARCHIVES = {
    'steps_holdout': ('trial-1798486417235147800.jsonl',
                      '6877b100b6554bcd813623671ea695f057401b4030c18e40f4760ac0b4250f21'),
    'atelier_holdout': ('trial-1798482737235602500.jsonl',
                        'a73b298c36d0ae496dd4c49e7e41741118c2c78c2f38067fa3c750f9c0e2dad8'),
}


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def digest(path):
    with path.open('rb') as file:
        return file_digest(file, 'sha256').hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf8')


def package(path, expected, *, full):
    path = path.resolve(strict=True)
    require(path.is_relative_to(LOCAL/'delivery') and path.name == 'installed.json'
            and digest(path) == expected, 'Unexpected inventory')
    inv = json.loads(path.read_bytes())
    verified = {}
    for name, checksum in inv['files'].items():
        if not full and not name.startswith(('src/', 'bin/', '.local/py/python')):
            continue
        location = (APP/name).resolve(strict=True)
        require(location.is_relative_to(APP) and digest(location) == checksum,
                'Installed file mismatch: '+name)
        verified[name] = checksum
    require({'src/imperio_desktop.py', 'src/desk_session.py', 'src/desk_actions.py',
             'bin/Imperio.exe', '.local/py/python.exe'} <= verified.keys(), 'Incomplete package')
    return dict(inventory=expected, version=inv['version'], product=inv['product'],
                host=verified['bin/Imperio.exe'], verified_files=len(verified))


def load(suite):
    # Import one archived controller per isolated process. Never put the
    # development application sources on the subject's Python search path.
    directory = ROOT/'bench'/suite
    name, expected = ARCHIVES[suite]
    journal = directory/'evidence'/name
    require(digest(journal) == expected, 'Wrong reference journal')
    reference = {row['case']['key']: row for row in
                 map(json.loads, journal.read_bytes().splitlines())}
    meta = json.loads(journal.with_suffix('.manifest.json').read_bytes())
    require(meta['complete'] and meta['sha256'] == expected, 'Wrong reference manifest')
    files = [p for d in (directory, ROOT/'bench/acceptance') for p in d.glob('*.py')
             if p.name != 'review.py']
    require({p.name: digest(p) for p in files} == meta['harness'], 'Changed replay dependencies')
    sys.path.insert(0, str(HERE))
    try:
        from watch import observer, generated_pages
    finally:
        sys.path.pop(0)
    sys.path.insert(0, str(directory))
    import score as h
    require(h.HERE == directory and h.digest() == meta['harness'], 'Unexpected scorer')
    return h, observer(h), generated_pages, reference


def run(suite, output, identity, *, probe):
    h, (Browser, Record), generated_pages, reference = load(suite)
    c = h.c
    cases = {case.key: case for case in h.CASES}
    manifest = dict(subject=identity, suite=suite, host=Path(sys.executable).name,
                    source=c.initial, harness=h.digest(), reference=ARCHIVES[suite][1],
                    adapter={name: digest(HERE/name) for name in ('paired.py', 'watch.py')},
                    probe=probe, complete=False)
    schedule = SCHEDULE[suite]
    if probe:
        # A visible, known sentence tests the independent UIA hit check
        # before any speech recognition, controller or activation.
        sentinel = 'b504' if suite == 'steps_holdout' else 'b441'
        schedule = ((sentinel, 'marked'), (sentinel, 'plain'))
    path = output/(suite+'.jsonl')
    require(not path.exists(), 'Refusing to overwrite an experiment')
    with c.trial_owner(), ExitStack() as stack:
        if not probe:
            # Synthesize the complete published stream in the original order
            # once, then retain only the selected inputs in memory.
            audio = h.stimuli()
            audio = {key: audio[key] for key, _ in schedule}
            for key, (pcm, details) in audio.items():
                old = reference[key]
                require(old['full_audio'] and len(details) == 1 and old['clip_info'] == details
                        and old['pcm_sha256'] == sha256(pcm[0]).hexdigest()
                        and old['speech_end'] == pcm[2], 'PCM mismatch '+key)
            runner = h.Navigation(stack)
            manifest.update(model=runner.engine.model, backend=runner.engine.backend)
        stack.enter_context(patch.object(h, 'HERE', output))
        for index, (key, mode) in enumerate(schedule):
            case = cases[key]
            old = reference[key]
            browser, seed, document = h.scenario(case)
            activation = 'hold' if key in h.HOLD else 'tap'
            require(not case.follows and browser == 'Chrome' and old['activation'] == activation
                    and old['seed'] == seed and json.loads(json.dumps(asdict(case))) == old['case'],
                    'Different case or fixture')
            with h.temporary_profile() as root, generated_pages(h, mode) as ids, ExitStack() as group:
                target = Browser(Path(root), browser, seed, document, h.FACT_KEY[key])
                group.callback(target.close)
                require(target.order == old['before']['order'], 'Changed tab order')
                if probe:
                    state = target.observe()
                    require(target.prepared and state['first_pair'] and state['fact']
                            and state['percent'] == 0 and state['centre_hit'],
                            'Inconclusive UIA first pair or centre hit test')
                    row = dict(before=state, case=asdict(case))
                else:
                    pcm, details = audio[key]
                    record = Record(case, target, pcm)
                    row = runner.run(record, keep_context=False)
                    require(row.get('kind') != 'scope', 'Lost isolated foreground')
                    require(row['pcm_sha256'] == old['pcm_sha256'], 'Input changed')
                    row.update(case=asdict(case), activation=activation, clip_info=details)
                    runner.host.panel.interrupt()
                row.update(variant=mode, seed=seed, html=ids, browser=browser, index=index)
                with path.open('a', encoding='utf8') as file:
                    file.write(json.dumps(row, ensure_ascii=False)+'\n')
    require(c.verify_imports() and h.digest() == manifest['harness'], 'Changed dependencies')
    manifest.update(complete=True, sha256=digest(path))
    write(path.with_suffix('.manifest.json'), manifest)


def supervise(probe, inventory, checksum):
    identity = package(inventory, checksum, full=not probe)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='stable-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    for suite in SCHEDULE:
        flag = '--observe' if probe else '--subject'
        cmd = [PYTHON if probe else HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
               flag, suite, output, inventory.resolve(), checksum]
        child = subprocess.Popen(cmd, cwd=output)
        start = time.monotonic()
        journal = output/(suite+'.jsonl')
        seen = 0
        try:
            while child.poll() is None:
                if time.monotonic()-start > 720:
                    raise TimeoutError('Subject unresponsive')
                if journal.exists():
                    for line in journal.read_bytes().splitlines(keepends=True)[seen:]:
                        if line.endswith(b'\n'):
                            row = json.loads(line)
                            print(row['case']['key'], row['variant'], row.get('route'),
                                  row.get('ok'), flush=True)
                            seen += 1
                time.sleep(.45)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(10)
        if child.returncode:
            error = output/(suite+'.error.json')
            if error.exists():
                print(error.read_text(encoding='utf8'))
            raise RuntimeError('Controller failure')
        meta = json.loads(journal.with_suffix('.manifest.json').read_bytes())
        require(meta['complete'] and digest(journal) == meta['sha256']
                and len(journal.read_bytes().splitlines()) == (2 if probe else len(SCHEDULE[suite])),
                'Incomplete receipts')
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    print('Complete', output)


def main(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and args, 'Use -I -B')
    executable = HOST if args[0] == '--subject' else PYTHON
    require(Path(sys.executable).resolve() == executable, 'Use the installed host')
    if args[0] in ('--probe', '--run') and len(args) == 3:
        return supervise(args[0] == '--probe', Path(args[1]), args[2].lower())
    require(args[0] in ('--subject', '--observe') and len(args) == 5, 'Unexpected arguments')
    flag, suite, output, inventory, checksum = args
    output = Path(output).resolve(strict=True)
    require(suite in SCHEDULE and output.parent == LOCAL
            and re.fullmatch('stable-[a-z0-9_]+', output.name), 'Unexpected output path')
    try:
        identity = package(Path(inventory), checksum, full=False)
        run(suite, output, identity, probe=flag == '--observe')
    except Exception as exc:
        # No screenshots, browser strings, PCM, exception messages or paths.
        trace = [(Path(f.filename).name, f.lineno) for f in traceback.extract_tb(exc.__traceback__)]
        write(output/(suite+'.error.json'), [type(exc).__name__, trace])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
