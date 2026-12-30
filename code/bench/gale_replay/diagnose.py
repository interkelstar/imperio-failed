"""Reproduce the two actual Gale retitles in a verified, isolated .26 Host."""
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


HERE = Path(__file__).resolve().parent
GALE = HERE.parent/'gale_holdout'
ARCHIVE = GALE/'evidence/trial'
sys.path[:0] = [str(HERE), str(GALE), str(HERE.parent/'estuary_replay')]
try:
    import trial as gale
    import replay as adapter
    from checkpoints import Checkpoints, operation
finally:
    del sys.path[:3]
from trial import HOST, PYTHON, LOCAL, check, digest, write

SEAL = '180da2aafba6c150a8bb7a9fa6b0d93e0fd6f041dd16e31668d0afc3e08210b0'
SOUND = '0ecabc2bfd0ca47ac8b3c352186ed568183cb1d6795add0131d80c54e00f9c18'
REFERENCE = '5a71a2d9deb5e04fc21bcd0996fd51adc5810f7d7d40062df23902ea751936ae'
PACKAGE = 'e83d1c4685fc233046b55cda02b5b2cd80ae626fe9818000718f5e9551ccda9c'
CASES = ('b941', 'b958')


def sources():
    return dict(adapter=adapter.sources(), diagnostics={
        name: digest(HERE/name) for name in ('diagnose.py', 'checkpoints.py')})


def read(path):
    return json.loads(path.read_bytes())


def baseline():
    suite = gale.verify(SEAL)
    journal = ARCHIVE/'receipts.jsonl'
    check(digest(journal) == REFERENCE and digest(gale.bank.BANK) == SOUND)
    check(adapter.sources() == {
        'replay.py': '8eb6642ea41550758613f247d22172108564fd6a1b9c8680622fdf954d708a91',
        'timeline.py': 'b0592c4978d584d2348331b8b3ebc3bd24188f8a464f314a6c8aa968ceaadb54'})
    summary = gale.review.read(ARCHIVE, suite, SEAL, check, digest)
    check(json.loads(json.dumps(summary)) == read(ARCHIVE/'summary.json')
          and summary['inventory'] == PACKAGE)
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()]
    retitled = {r['key']: r for r in rows if r.get('rename_observed')}
    failed_trips = [r['key'] for r in rows if r.get('document_route') and not r['ok']]
    check(tuple(retitled) == CASES and failed_trips == ['b958'] and retitled['b941']['ok'])
    check(all(not suite.fixture(k)['follows'] and k.startswith('b') for k in CASES))
    return suite, retitled


def compact(row):
    result = {k: row[k] for k in (
        'ok', 'full_audio', 'frames', 'peak_age_ms', 'peak_lag_ms', 'speech_end',
        'first_visible_ms', 'last_visible_ms', 'verified', 'retired_ms', 'release_ms',
        'attempt_count', 'early', 'extra', 'gesture_ok', 'timeout', 'identity_ok',
        'document_ok', 'rename_observed', 'uia_misses', 'uia_samples', 'max_observation_gap_ms')}
    order = row['before']['order']
    documents = {}

    def page(name):
        return order.index(name) if name in order else -1

    def route(names):
        return [page(n) if n in order else (n if n in ('end', 'start', 'fact') else 'other')
                for n in names]

    observed = []
    for start, end, state in row['uia_changes']:
        key, percent, height, _, _, versions, tabs, document, wrapped = state
        observed.append(dict(start_ms=start, end_ms=end, page=page(key), percent=percent,
                             height=height, versions=versions, wrapped=wrapped,
                             stable_tabs=list(tabs) == list(row['before']['tabs']),
                             document=documents.setdefault(document, len(documents))))
    result.update(uia=observed, labels=[(ms, page(key), v) for ms, (key, v) in row['labels']],
                  route=route(row['route']), document_route=route(row['document_route']),
                  changed_message=row['message'] == 'Окно изменилось',
                  done=row['outcome'] == 'done', reviews=len(row['reviews']),
                  blocked=len(row['blocked']), faults=len(row['faults']),
                  sent=[operation(op) for op in row['sent']],
                  execution_entries=[(ms, operation(op)) for ms, op in row['execution_entries']],
                  checks=[(operation(op), bool(ok)) for op, ok, _ in row['checks']])
    return result


def request(args):
    return dict(inventory=PACKAGE, seal=SEAL, audio=SOUND, reference=REFERENCE, sources=sources(),
                keys=args.keys, requested=args.backend)


def replay(args, output, suite, baseline_rows):
    identity = gale.inventory(args.inventory, PACKAGE, full=False)
    check(identity == read(ARCHIVE/'manifest.json')['subject'])
    check(read(output/'request.json') == request(args))
    sys.path.insert(0, str(gale.base.MARINA))
    import score as h
    check(h.HERE == gale.base.MARINA and h.APP == gale.APP and h.SUBJECT
          and h.c.initial == read(ARCHIVE/'manifest.json')['source'])
    cases = {case.key: case for case in suite.configure(h)}
    Browser, Record = gale.base.measured.observer(h, suite)
    ledger = output/'diagnostics.jsonl'
    meta = dict(request(args), subject=identity, host=Path(sys.executable).name,
                source=h.c.initial, services=[])

    def exclusive(engine=None):
        gale.service.inspect_service(engine, meta['services'])

    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x', encoding='utf8', newline='\n') as stream:
        exclusive()
        pcm, clips = gale.bank.make(suite, SEAL, write, False)
        exclusive()
        check(digest(gale.bank.BANK) == SOUND)
        for key, original in baseline_rows.items():
            check(clips[key] == original['clip'] and
                  sha256(pcm[key][0]).hexdigest() == original['pcm_sha256'] == clips[key]['sha256'])
        runner = adapter.navigation(h, stack, args.backend, output)
        engine = runner.engine
        exclusive(engine)
        meta.update(actual=engine.backend, model=engine.model)
        write(output/'startup.json', meta)
        for index, key in enumerate(args.keys):
            original = baseline_rows[key]
            with gale.base.fixture(h, suite, Browser, None, output, key) as (target, checksums):
                exclusive(engine)
                target.fact = suite.fixture(key)['topic']
                check(checksums == original['checksums'] and runner.host.pool.engine is engine
                      and engine.backend == meta['actual'])
                record = Record(cases[key], target, pcm[key])
                with patch.object(adapter, 'Timeline', Checkpoints):
                    row, timing = adapter.measure(record, runner, False, output)
                check(row['pcm_sha256'] == original['pcm_sha256'])
                receipt = dict(index=index, key=key, actual=meta['actual'], gesture=original['gesture'],
                               pcm=row['pcm_sha256'], html=list(checksums.values()),
                               result=compact(row), timing=timing)
                stream.write(json.dumps(receipt)+'\n')
                stream.flush()
                runner.host.panel.interrupt()
                exclusive(engine)
    exclusive()
    check(h.c.verify_imports() and sources() == meta['sources'])
    baseline()
    meta.update(complete=True, sha256=digest(ledger), loading=digest(output/'loading.json'))
    write(output/'manifest.json', meta)


def audit(output, reference):
    meta = read(output/'manifest.json')
    ledger = output/'diagnostics.jsonl'
    spec = read(output/'request.json')
    check(meta['complete'] and meta['sha256'] == digest(ledger)
          and meta['loading'] == digest(output/'loading.json')
          and meta['sources'] == sources() and meta['inventory'] == PACKAGE
          and meta['seal'] == SEAL and meta['audio'] == SOUND and meta['reference'] == REFERENCE
          and meta['source'] == read(ARCHIVE/'manifest.json')['source']
          and meta['subject'] == read(ARCHIVE/'manifest.json')['subject']
          and read(output/'inventory.json') == read(ARCHIVE/'inventory.json')
          and all(meta[k] == v for k, v in spec.items()))
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    check([r['key'] for r in rows] == spec['keys']
          and all(test['passed'] for test in meta['services'])
          and [test['phase'] for test in meta['services']] ==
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
    identity = gale.inventory(args.inventory, PACKAGE, full=True)
    check(identity == read(ARCHIVE/'inventory.json'))
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='gale-replay-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    write(output/'request.json', request(args))
    command = [HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', output,
               args.inventory.resolve(), PACKAGE, '--backend', args.backend, '--keys', *args.keys]
    child = subprocess.Popen(command, cwd=output)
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
        raise RuntimeError('Installed diagnostic failed')
    check(read(output/'request.json') == request(args))
    rows = audit(output, reference)
    events = [e for row in rows for e in row['timing']['events']]
    write(output/'aggregate.json', dict(bounds_ms=adapter.BOUNDS, histograms=adapter.summarize(events)))


def folder(path):
    output = path.resolve(strict=True)
    check(output.parent == LOCAL and re.fullmatch('gale-replay-[a-z0-9_]+', output.name))
    return output


def main(argv):
    check(sys.flags.isolated and sys.dont_write_bytecode and argv)
    mode, *argv = argv
    suite, reference = baseline()
    if mode == '--check':
        check(not argv)
        for key, original in reference.items():
            manifest = compact(original)
            check(manifest['rename_observed'] and manifest['uia'] and manifest['sent'] == ['tab'])
            print(key, original['pcm_sha256'], manifest['ok'], manifest['changed_message'])
        return
    if mode == '--audit':
        check(len(argv) == 1)
        audit(folder(Path(argv[0])), reference)
        return
    check(mode in ('--run', '--subject'))
    parser = argparse.ArgumentParser(description=__doc__)
    if mode == '--subject':
        parser.add_argument('output', type=Path)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('checksum', type=str.lower)
    parser.add_argument('--backend', required=True, choices=('cpu', 'auto', 'vulkan'))
    parser.add_argument('--keys', required=True, nargs='+', choices=CASES)
    args = parser.parse_args(argv)
    check(args.checksum == PACKAGE and Path(sys.executable).resolve() ==
          (HOST if mode == '--subject' else PYTHON))
    if mode == '--run':
        return supervise(args, reference)
    output = folder(args.output)
    try:
        replay(args, output, suite, reference)
    except Exception as exc:
        sites = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, sites])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
