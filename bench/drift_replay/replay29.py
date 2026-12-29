"""Diagnostic replay of the three disclosed Drift visits on installed 0.2.29."""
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
from time import perf_counter_ns
import traceback
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
HERE = SCRIPT.parent
STUDY = HERE.parent/'drift_holdout'
ARCHIVE = STUDY/'evidence/trial'
SEAL = '1fa1b1716dd45b21570b09c155c019fc7009a410f77b2960caa1bdac30cecef9'
BANK = 'd0700140fed12c45f4c68836388ac4fdd9f2276943055d5ee2efb5ca4cdd30ae'
REFERENCE = '6bf0b2e8cc528bf404fba238862327d41221a95854ab4fdb3276ca07d4daa8f3'
MANIFEST = '2c153cfa6faa935329b17ee68ee279893a68052bc5c4c493d77cad8610015313'
PACKAGE = '6d2a40e157ac7014022701417bd7f3a848b0e544c50d17b5556eab6166525ed4'
CASES = ('b2710', 'b2714', 'b2724')
PINS = {
    'gale_replay/checkpoints.py':'38a6e62327af90be92ee2c9e693c132511c556f182b22d50edc66aa693a4980d',
    'estuary_replay/timeline.py':'b0592c4978d584d2348331b8b3ebc3bd24188f8a464f314a6c8aa968ceaadb54',
}
if any(sha256((HERE.parent/p).read_bytes()).hexdigest() != v for p,v in PINS.items()):
    raise RuntimeError('Changed timing instrumentation')
sys.path[:0] = [str(HERE), str(STUDY), str(HERE.parent/'gale_replay'), str(HERE.parent/'estuary_replay')]
try:
    import drift
    from visits import Visits, operation
    from timeline import Timeline, BOUNDS, summarize
finally:
    del sys.path[:4]
from drift import LOCAL, bank, base, check, common, digest, review, write
from cirrus import APP, HOST, service, tap


def read(path):
    return json.loads(path.read_bytes())


def baseline():
    suite = drift.verify(SEAL)
    ledger = ARCHIVE/'receipts.jsonl'
    check(digest(ledger) == REFERENCE and digest(bank.BANK) == BANK
          and digest(ARCHIVE/'manifest.json') == MANIFEST)
    summary = drift.read(ARCHIVE, suite, SEAL, check, digest)
    check(summary == read(ARCHIVE/'summary.json') and summary['inventory'] == PACKAGE)
    rows = {r['key']:r for r in map(json.loads, ledger.read_bytes().splitlines()) if r['key'] in CASES}
    check(tuple(rows) == CASES and all(not suite.fixture(k)['follows'] for k in CASES))
    check([k for k,r in rows.items() if r['ok']] == ['b2724'])
    check(all(rows[k]['rename_observed'] and rows[k]['sent'] == ['tab']
              and rows[k]['message'] == 'Окно изменилось' for k in CASES[:2]))
    return suite, rows


def request(keys, backend):
    check(keys and set(keys) <= set(CASES) and backend in ('auto', 'vulkan', 'cpu'))
    return dict(inventory=PACKAGE, seal=SEAL, bank=BANK, reference=REFERENCE, manifest=MANIFEST,
                keys=keys, requested=backend, probes=PINS,
                replay={path.name:digest(path) for path in (SCRIPT, HERE/'visits.py')})


def navigation(h, stack, backend, output):
    import imperio_desktop
    from desk_engine import Engine
    host = imperio_desktop.Host

    def create(*args, **kwargs):
        kwargs['prefs'] = replace(kwargs['prefs'], backend=backend)
        return host(*args, **kwargs)

    trace, start = Timeline(), perf_counter_ns()
    try:
        with patch.object(imperio_desktop, 'Host', create), ExitStack() as loading:
            trace.watch(loading, Engine, '_launch', 'launch')
            trace.watch(loading, Engine, '_restore', 'restore')
            runner = h.Navigation(stack)
    finally:
        write(output/'loading.json', trace.export(start))
    check(runner.host.backend == runner.host.panel.prefs.backend == backend
          and runner.host.pool.worker.desktop and not runner.host.panel.persist
          and (backend == 'auto' or backend == runner.engine.backend))
    return runner


def measure(runner, record, output):
    trace = Visits()
    try:
        with ExitStack() as stack:
            trace.attach(stack, record)
            row = runner.run(record, keep_context=False)
            check(row.get('kind') != 'scope', 'Lost isolated foreground')
            check(row['frames'][1:] == [trace.produced, trace.consumed], 'Telemetry mismatch')
    except Exception:
        write(output/'interrupted.json', dict(key=record.case.key,
              timing=trace.export(getattr(record, 't0', perf_counter_ns()))))
        raise
    return row, trace.export(record.t0)


def compact(suite, key, row, original):
    task = suite.fixture(key)
    row['key'] = key
    check(row['pcm_sha256'] == original['pcm_sha256'] and row['speech_end'] == original['speech_end'])
    check(row['role'] == original['role'] and row['role_proof'] == drift.role_proof(suite,key,row)
          and row['ok'] == bool(row['base_ok'] and row['role_proof']))
    if row['ok']:
        review.prior.positive_proof(row, task, suite, check)
        check(not task['rename'] or row['rename_required'] and row['rename_observed'])
    result = {k:row[k] for k in (
        'ok','base_ok','role','role_proof','full_audio','frames','peak_age_ms','peak_lag_ms',
        'speech_end','first_visible_ms','last_visible_ms','retired_ms','release_ms','verified',
        'attempt_count','early','extra','gesture_ok','timeout','identity_ok','document_ok',
        'rename_observed','uia_misses','uia_samples','max_observation_gap_ms','first_matching_answer')}
    order = row['before']['order']
    check(order == original['before']['order'])
    documents = {}

    def page(name):
        return order.index(name) if name in order else -1

    def last(record):
        return next((d[0] for _,e,d in reversed(record['events']) if e == 'speech' and d[1]), None)

    samples = []
    for start, end, frame in row['uia_changes']:
        name, percent, height, visible, centre, versions, tabs, document, wrapped = frame
        samples.append(dict(start_ms=start, end_ms=end, page=page(name), percent=percent, height=height,
                            versions=versions, wrapped=wrapped, text_visible=visible, centre=centre,
                            stable_tabs=list(tabs) == list(row['before']['tabs']),
                            document=documents.setdefault(document, len(documents))))
    result.update(uia=samples, labels=[(ms, page(n), v) for ms,(n,v) in row['labels']],
                  target=page(task['route'][0]), final_matches_baseline=last(row) == last(original),
                  flags=review.prior.flags(row,task), changed_message=row['message'] == 'Окно изменилось',
                  done=row['outcome'] == 'done', reviews=len(row['reviews']), blocked=len(row['blocked']),
                  sent=[operation(op) for op in row['sent']],
                  execution_entries=[(ms,operation(op)) for ms,op in row['execution_entries']],
                  checks=[(operation(op),bool(ok)) for op,ok,_ in row['checks']])
    return result


def replay(args, output, suite, reference):
    identity = common.inventory(args.inventory, PACKAGE, full=False)
    initial = read(ARCHIVE/'manifest.json')
    spec = request(args.keys, args.backend)
    check(read(output/'request.json') == spec and identity == initial['subject']
          and read(output/'inventory.json') == read(ARCHIVE/'inventory.json'))
    sys.path.insert(0,str(base.MARINA))
    import score as h
    check(h.HERE == base.MARINA and h.APP == APP and h.SUBJECT and h.c.initial == initial['source'])
    cases = {case.key:case for case in suite.configure(h)}
    Browser, Record = base.measured.observer(h,suite)
    ledger = output/'receipts.jsonl'
    meta = dict(spec, subject=identity, host=Path(sys.executable).name, source=h.c.initial, services=[])

    def exclusive(engine=None):
        service.inspect_service(engine, meta['services'])

    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x',encoding='utf8',newline='\n') as stream:
        exclusive()
        pcm, clips = bank.make(suite, SEAL, write, False)
        exclusive()
        check(digest(bank.BANK) == BANK and clips == read(ARCHIVE/'sound.json'))
        for key, original in reference.items():
            check(clips[key] == original['clip'] and
                  sha256(pcm[key][0]).hexdigest() == original['pcm_sha256'] == clips[key]['sha256'])
        runner = navigation(h,stack,args.backend,output)
        engine = runner.engine
        exclusive(engine)
        meta.update(actual=engine.backend, model=engine.model)
        write(output/'startup.json', meta)
        for index,key in enumerate(args.keys):
            original = reference[key]
            with base.fixture(h,suite,Browser,None,output,key) as (target,checksums):
                exclusive(engine)
                target.fact = suite.fixture(key)['topic']
                check(checksums == original['checksums'] and runner.host.pool.engine is engine
                      and engine.backend == meta['actual'])
                row, timing = measure(runner, Record(cases[key],target,pcm[key]), output)
                result = compact(suite,key,row,original)
                receipt = dict(index=index,key=key,pcm=row['pcm_sha256'],html=checksums,
                               gesture=original['gesture'],chord=row['chord'],result=result,timing=timing)
                stream.write(json.dumps(receipt)+'\n')
                stream.flush()
                exclusive(engine)
                runner.host.panel.interrupt()
    exclusive()
    check(h.c.verify_imports() and request(args.keys,args.backend) == spec)
    baseline()
    write(output/'tap.json', dict(adapter=digest(Path(tap.__file__)),bank=BANK,taps=suite.taps))
    meta.update(complete=True,sha256=digest(ledger),loading=digest(output/'loading.json'),
                callbacks=digest(output/'tap.json'))
    write(output/'manifest.json',meta)


def audit(output, suite, reference):
    spec = read(output/'request.json')
    meta = read(output/'manifest.json')
    initial = read(ARCHIVE/'manifest.json')
    ledger = output/'receipts.jsonl'
    check(meta['complete'] and meta['sha256'] == digest(ledger)
          and meta['loading'] == digest(output/'loading.json') and meta['callbacks'] == digest(output/'tap.json')
          and spec == request(spec['keys'],spec['requested']) and all(meta[k] == v for k,v in spec.items())
          and meta['source'] == initial['source'] and meta['subject'] == initial['subject']
          and meta['host'] == HOST.name and read(output/'inventory.json') == read(ARCHIVE/'inventory.json'))
    with patch.object(tap,'BANK',BANK), patch.object(tap,'PACKAGE',PACKAGE):
        tap.audit(output, suite)
    rows = list(map(json.loads, ledger.read_bytes().splitlines()))
    check([r['key'] for r in rows] == spec['keys'] and all(t['passed'] for t in meta['services'])
          and [t['phase'] for t in meta['services']] == ['empty']*2 + ['owned']*(1+2*len(rows)) + ['empty'])
    print('index key backend same_final ok changed renamed sent frames age_ms visit refusal_sites')
    for i, row in enumerate(rows):
        original = reference[row['key']]
        result,timing = row['result'],row['timing']
        check(i == row['index'] and row['pcm'] == original['pcm_sha256']
              and row['html'] == original['checksums'] and row['gesture'] == original['gesture']
              and result['role'] == original['role'] and result['speech_end'] == original['speech_end'])
        events = timing['events']
        sites = [e['sites'] for e in events if e['op'] == 'refusal']
        visits = [e.get('exception',e.get('rebound')) for e in events if e['op'] == 'visit_strip']
        print(i, row['key'], meta['actual'], result['final_matches_baseline'], result['ok'],
              result['changed_message'],result['rename_observed'],result['sent'],result['frames'],
              result['peak_age_ms'],visits,sites)
        check('profile_error' not in timing and 'analysis_error' not in timing
              and not any(e.get('probe_error') for e in events)
              and any(e['op'] == 'snapshot' for e in events)
              and len(visits) == sum(e['op'] == 'inputs' for e in events)
              and (not result['sent'] or timing['profiles']), 'Incomplete instrumentation')
    return rows


def supervise(args, suite, reference):
    service.inspect_service(None,[])
    identity = common.inventory(args.inventory, PACKAGE, full=True)
    check(identity == read(ARCHIVE/'inventory.json'))
    output = Path(tempfile.mkdtemp(dir=LOCAL,prefix='drift-replay-'))
    print(output,flush=True)
    write(output/'inventory.json', identity)
    write(output/'request.json', request(args.keys,args.backend))
    child = subprocess.Popen([HOST,'-I','-B','-X','utf8',SCRIPT,'--subject',output,
                              args.inventory,PACKAGE,'--backend',args.backend,'--keys',*args.keys],cwd=output)
    try:
        child.wait(timeout=350+75*len(args.keys))
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
        service.inspect_service(None,[])
        check(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if child.returncode:
        if (output/'error.json').is_file():
            print(read(output/'error.json'))
        raise RuntimeError(f'Installed replay exited {child.returncode}')
    check(read(output/'request.json') == request(args.keys,args.backend))
    rows = audit(output,suite,reference)
    events = [e for row in rows for e in row['timing']['events']]
    write(output/'aggregate.json',dict(bounds_ms=BOUNDS,histograms=summarize(events)))


def folder(path):
    output = path.resolve(strict=True)
    check(output.parent == LOCAL and re.fullmatch('drift-replay-[a-z0-9_]+',output.name))
    return output


def main(args):
    check(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode and args)
    mode, *argv = args
    suite,reference = baseline()
    if mode == '--check':
        check(not argv)
        for key, original in reference.items():
            result = compact(suite,key,original,original)
            print(key,original['pcm_sha256'],result['ok'],result['changed_message'])
        return
    if mode == '--audit':
        check(len(argv) == 1)
        return audit(folder(Path(argv[0])),suite,reference)
    check(mode in ('--run','--subject') and
          Path(sys.executable).resolve() == (HOST if mode == '--subject' else base.PYTHON))
    parser = argparse.ArgumentParser(description=__doc__)
    if mode == '--subject':
        parser.add_argument('output',type=Path)
    parser.add_argument('inventory',type=Path)
    parser.add_argument('checksum',type=str.lower)
    parser.add_argument('--backend',default='auto',choices=('auto','vulkan','cpu'))
    parser.add_argument('--keys',required=True,nargs='+',choices=CASES)
    args = parser.parse_args(argv)
    args.inventory = args.inventory.resolve(strict=True)
    check(args.checksum == PACKAGE and args.inventory.parent.parent == LOCAL/'delivery'
          and args.inventory.name == 'installed.json' and digest(args.inventory) == PACKAGE)
    if mode == '--run':
        return supervise(args,suite,reference)
    output = folder(args.output)
    try:
        check(Path.cwd() == APP == HOST.parents[1])
        replay(args,output,suite,reference)
    except Exception as exc:
        sites = [(Path(frame.filename).name,frame.lineno) for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json',[type(exc).__name__,sites])
        raise SystemExit(1)


if __name__ == '__main__':
    with patch.object(common,'version',drift.version), patch.object(bank,'BANK',STUDY/'audio.json'):
        main(sys.argv[1:])
