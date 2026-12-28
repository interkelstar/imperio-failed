"""Development-only transport comparison with independent, isolated PCM browser scorers."""
import argparse
from collections import Counter
from contextlib import ExitStack, redirect_stdout
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import runpy
from statistics import median
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LONG = ROOT/'.local/dev-flow'
SHORT = ROOT/'.local/independent'
SUITE = HERE.parent/'acceptance'
sys.path[:0] = [str(HERE), str(SUITE), str(ROOT/'src')]
from abi import verify, require
from bridge import Serial
from monitor import observe

LONG_PINS = {
    'brochure.py': 'bc0e6e104f2fdfa6b4e2b3f3ac80f135cea2c574277c2b241679a913a4ebf177',
    'route.py': '0a5a0f1e9094b4d4d3c148288bf4f9885a6a0ecadfe6f93ef7d12debb6889175',
    'score.py': '39e13bb1337584b79d089d9337cc06db1155f253b4d6158f388296778677a737',
    'sound.py': 'b116e9aa9690beb1b44aef32ccd949c83442d3480b91860f57072223c071e3b3',
}


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def sources(suite):
    if suite == 'long':
        require({p.name: digest(p) for p in LONG.glob('*.py')} == LONG_PINS, 'Unknown dev-flow harness')
    files = [HERE/'runtime.sha256', HERE.parent/'continuous/check.py', HERE.parent/'latency/fresh.py']
    for directory in (HERE, ROOT/'src', SUITE):
        files.extend(directory.glob('*.py'))
    values = {str(f.relative_to(ROOT)): digest(f) for f in files}
    if suite == 'long':
        values.update(LONG_PINS)
    return sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


class Output:
    """Capture only the existing scorer's announced synthetic journal path."""
    def __init__(self, suite):
        self.parent = sys.stdout
        self.expected, self.pattern = ((LONG, r'trial-\d+\.jsonl') if suite == 'long'
                                       else (SHORT, r'continuous-\d+\.jsonl'))
        self.path = None

    def write(self, text):
        if self.path is None and text.startswith(str(self.expected)):
            p = Path(text.strip())
            if p.parent == self.expected and re.fullmatch(self.pattern, p.name):
                self.path = p
        return self.parent.write(text)

    def flush(self):
        self.parent.flush()


def trial(args, details):
    path = Path(os.environ['ProgramFiles'])/'Google/Chrome/Application'
    require(digest(path/'chrome.exe') == '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4'
            and digest(path/'159.0.8154.113/chrome.dll') ==
            'c573f213989e4ebe4528090ced8d92e2766324aebf94026682d246ab30de0c96', 'Unexpected Chrome build')
    import controller
    import desk_engine
    import desk_session

    require(Path(controller.__file__).resolve() == SUITE/'controller.py', 'Unexpected trial coordinator')
    controller.app = ROOT
    controller.initial = controller.source_files(ROOT)
    require(controller.verify_imports(), 'Expected desktop recognizer')
    original = desk_engine.Engine
    invoke = controller.Direct.run
    approval = desk_session.Session._approve
    calls = {}
    attempted = []

    def make():
        if not args.http:
            return Serial(original, details, one=args.one)
        engine = original('vulkan', 'e4')
        try:
            monitor = observe(engine.proc.pid, engine.port, emit=lambda **v: details.update(counters=v))
            monitor.__enter__()
        except BaseException:
            engine.close()
            raise
        close = engine.close

        def finish():
            try:
                monitor.__exit__(None, None, None)
            finally:
                close()
        engine.close = finish
        return engine

    def watch_request(driver, record, memory):
        key = record.case.key
        require(key not in calls, 'Repeated trial key')
        attempted.clear()
        if not args.http:
            driver.engine.calls.clear()
        answer = invoke(driver, record, memory)
        entries = []
        if not args.http:
            for stamp in driver.engine.calls:
                entries.append({k.removesuffix('_ns')+'_ms': round((v-record.t0)/1e6, 3)
                                for k,v in stamp.items() if k.endswith('_ns')} |
                               {k:v for k,v in stamp.items() if not k.endswith('_ns')})
        calls[key] = dict(attempted=len(attempted), inference=entries)
        return answer

    def watch_approval(*params, **kwargs):
        attempted.append(True)
        return approval(*params, **kwargs)

    output = Output(args.suite)
    with ExitStack() as stack:
        # Keep the independent controller's dispatch guards and input ownership.
        stack.enter_context(patch.object(desk_engine, 'Engine', make))
        stack.enter_context(patch.object(controller.Direct, 'run', watch_request))
        stack.enter_context(patch.object(desk_session.Session, '_approve', watch_approval))
        if args.fresh:
            sys.path.insert(0, str(HERE.parent/'latency'))
            import fresh
            stack.enter_context(patch.object(desk_session.Session, '_infer', fresh.infer))
        stack.enter_context(redirect_stdout(output))
        if args.suite == 'short':
            sys.path.insert(0, str(HERE.parent/'continuous'))
            import check
            check.run(ROOT, 260158, [])
        else:
            script = LONG/'score.py'
            sys.argv = [str(script), '--trial']
            runpy.run_path(str(script), run_name='__main__')
    require(controller.verify_imports(), 'Controller origin check failed')
    require(output.path is not None, 'Missing result journal')
    rows = [json.loads(line) for line in output.path.read_bytes().splitlines()]
    require(len(rows) == len(calls) and [r['case']['key'] for r in rows] == list(calls),
            'Result identity failure')
    if args.suite == 'long':
        manifest = json.loads(output.path.with_suffix('.manifest.json').read_bytes())
        require(manifest['complete'] and manifest['sha256'] == digest(output.path), 'Long scorer changed')
        expected = manifest['cases']
    else:
        expected = [task.key for task in check.TASKS]
    require(expected and list(calls) == expected, 'Missing test cases')
    for row in rows:
        meta = calls[row['case']['key']]
        faults = [q for q in meta['inference'] if q['state'] == 'fault']
        meta.update(passed=bool(row['ok'] and row['full_audio'] and not faults and not row['reviews']
                                and not meta['attempted'] and not row['blocked'] and not row['extra']),
                    early=row['early'], positive=bool(row['case']['transitions']),
                    pcm_sha256=row['pcm_sha256'], first_after_part=row['first_visible_ms'],
                    first_after_end=row['times'][0]-row['speech_end'] if row['times'] else None,
                    last_after_end=row['last_visible_ms'])
    successes = [d for d in calls.values() if d['passed']]
    completed = [d for d in successes if d['positive']]
    times = {key: median(t) if (t := [r[key] for r in completed if r[key] is not None]) else None
             for key in ('first_after_part', 'first_after_end', 'last_after_end')}
    cost = sum((Counter(r.get('cost', {})) for d in calls.values() for r in d['inference']), Counter())
    stats = dict(**times, peak_age_ms=max(row['peak_age_ms'] or 0 for row in rows),
                 extras=sum(row['extra'] for row in rows), approvals=sum(d['attempted'] for d in calls.values()),
                 denied=sum(bool(row['blocked']) for row in rows),
                 failures=sum(bool(row['faults']) or row['timeout'] or not row['full_audio'] for row in rows),
                 **{k: cost[k] for k in ('browser', 'sampled_first', 'ambiguous', 'eligible',
                                         'lookahead', 'same_id', 'second_row', 'mismatch')})
    details.update(journal=str(output.path.relative_to(ROOT)), sha256=digest(output.path),
                   cases=calls, totals=stats, passed=len(successes), positive=len(completed),
                   early=sum(c['early'] and c['positive'] for c in successes))
    print(json.dumps(stats))
    print('All, successful positives, early successful positives:',
          len(successes), details['positive'], details['early'])
    return len(successes) == len(calls)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices=('short','long'))
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--live', action='store_true')
    parser.add_argument('--fresh', action='store_true', help='Withdraw planning at any key replacement')
    transport = parser.add_mutually_exclusive_group()
    transport.add_argument('--http', action='store_true', help='Use the regular private Engine as control')
    transport.add_argument('--one', action='store_true', help='Verify one ambiguous first ID in a causal batch')
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode and __debug__ and
            Path(sys.executable).resolve() == ROOT/'.local/py/python.exe', 'Use the local -I -B -X utf8 Python')
    before = sources(args.suite)
    abi = verify(weights=args.live)
    if args.check:
        from source_checks import check
        check()
        print('Inert bridge tests passed', before, abi)
        return 0
    sidecar = ROOT/'.local/batched'/f'{args.suite}-{time.time_ns()}.json'
    sidecar.parent.mkdir(exist_ok=True)
    info = dict(complete=False, source=before, abi=abi, **vars(args))
    print('Transport timings:', sidecar, flush=True)
    try:
        ok = trial(args, info)
        require(sources(args.suite) == before, 'Trial sources changed')
        info['complete'] = True
        return 0 if ok else 1
    finally:
        sidecar.write_text(json.dumps(info, indent=2), encoding='utf-8')


if __name__ == '__main__':
    raise SystemExit(main())
