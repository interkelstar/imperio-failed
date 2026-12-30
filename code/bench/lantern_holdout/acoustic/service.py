"""Verify the sole inventory-pinned language service for installed 0.2.25."""
import json
from pathlib import Path
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import continuation as acoustic
finally:
    sys.path.pop(0)
from continuation import runner, check, digest, sound, write

SERVICE = '.local/desk-engine/signed/llama-app.exe'
HASH = '4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
NAMES = {'llama-app.exe', 'llama-server.exe'}


def original():
    startup = HERE.parent/'evidence/startup'
    check(not (startup/'receipts.jsonl').read_bytes() and
          digest(startup/'error.json') == 'd096f7e0f6ca6468ffe76430f06d8858c7ad6d974601de407e120047291428cc'
          and digest(startup/'sound.json') == '4bfb9ff82ecc6d5cfd9b23b3b15d1cbd6974a56cd1bf785427ab2c6210024ab5'
          and digest(acoustic.CALIBRATION) == '3c35f723299678236731846c688b8fd43d669e34c30d0365cd285683f90fc896')
    check(json.loads((startup/'sound.json').read_bytes()) == acoustic.selection()[1])
    runner.verify(acoustic.RESERVE)


def manifest(path):
    check(digest(path) == acoustic.SUBJECT)
    data = json.loads(path.read_bytes())
    names = {p: d for p, d in data['files'].items() if Path(p).name.casefold() in NAMES}
    check(names == {SERVICE: HASH} and data['version'] == '0.2.25')
    check((runner.APP/SERVICE).resolve(strict=True) == runner.APP/SERVICE
          and digest(runner.APP/SERVICE) == HASH)


def inspect_service(engine, records):
    import psutil
    clear = getattr(psutil.process_iter, 'cache_clear', None)
    if clear:
        clear()
    matches = {p.info['pid']: p.info['name'].casefold()
               for p in psutil.process_iter(['pid', 'name'])
               if (p.info['name'] or '').casefold() in NAMES}
    if engine is None:
        records.append(dict(phase='empty', passed=not matches))
        check(not matches, 'An inference service is already running')
        return
    proc = engine.proc
    live = bool(proc is not None and proc.poll() is None)
    sole = live and matches == {proc.pid: Path(SERVICE).name}
    matched = sole and Path(psutil.Process(proc.pid).exe()).resolve() == runner.APP/SERVICE
    records.append(dict(phase='owned', passed=matched, live=live, sole=sole, path=matched))
    check(matched, 'Unexpected service')


def main(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and args)
    original()
    mode = args[0]
    if mode == '--check':
        manifest(Path(args[1]))
        return print('Selected PCM, prior refusal and installed service match inventory')
    if mode == '--audit':
        proof = json.loads((Path(args[1])/'service.json').read_bytes())
        check(proof['service'] == HASH and proof['observer'] == digest(Path(__file__)))
        check(all(r['passed'] for r in proof['records'])
              and [r['phase'] for r in proof['records']] == ['empty']*2+['owned']*41+['empty'])
        return acoustic.main(args)
    check(mode in ('--trial', '--subject') and args[-2] == acoustic.RESERVE
          and args[-3].lower() == acoustic.SUBJECT)
    manifest(Path(args[-4]))
    records = []
    try:
        with patch.object(runner, '__file__', __file__), \
                patch.object(sound, 'synthesize', acoustic.synthesize), \
                patch.object(runner, 'exclusive', lambda engine=None: inspect_service(engine, records)):
            runner.main(args)
    finally:
        if mode == '--subject' and Path(sys.executable).resolve() == runner.HOST:
            write(runner.folder(args[1])/'service.json',
                  dict(observer=digest(Path(__file__)), service=HASH, records=records))


if __name__ == '__main__':
    main(sys.argv[1:])
