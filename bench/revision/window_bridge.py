"""Paired diagnosis of an external foreground veto, separate from acceptance.

Run the installed private python.exe with -I -B -X utf8 and this script
followed by --trial [rounds]. Each round uses four fresh pairs of inert
windows. Preserve the independent 9 ms monitor and the original scorer.
Only the additional active() predicate in the test adapter varies.
"""
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import traceback
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[2]
STUDY = ROOT/'bench/mailroom_holdout'
LOCAL = ROOT/'.local'
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
SUBJECT = sys.argv[1:2] == ['--subject']
KEYS = ('w263', 'w266')
ARCHIVE = STUDY/'evidence/trial-1798461367061540800.jsonl'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_study():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError('Use -I -B')
    expected = APP/('bin/Imperio.exe' if SUBJECT else '.local/py/python.exe')
    if Path(sys.executable).resolve() != expected:
        raise RuntimeError('Use the installed interpreter')
    manifest = ARCHIVE.with_suffix('.manifest.json')
    if digest(manifest) != 'b9b65421712e7badc2eabaab04629890e6e51c1f81d621b0d6bcb78159a2f23a':
        raise RuntimeError('Different reference manifest')
    reference = json.loads(manifest.read_bytes())
    if digest(ARCHIVE) != reference['sha256']:
        raise RuntimeError('Different reference receipts')
    for name, checksum in reference['harness'].items():
        file = STUDY/name
        if digest(file if file.is_file() else ROOT/'bench/acceptance'/name) != checksum:
            raise RuntimeError('Changed adapter')
    spec = importlib.util.spec_from_file_location('bridge_reference', STUDY/'score.py')
    study = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(study)
    if study.digest() != reference['harness']:
        raise RuntimeError('Changed test environment')
    return study, reference


if __name__ != '__main__' or sys.argv[1:2] not in (['--trial'], ['--subject']):
    raise SystemExit('Explicit --trial required')

h, REFERENCE = load_study()
from focus import matches


def audio():
    # Piper consumes its seeded stream in the original order, including
    # earlier requests. Discard all other cases before starting the host.
    seal = STUDY/'evidence/reservation.txt'
    if digest(seal) != 'a3f9fd9d2f2183510ca2b0bb19eb203289ae48850cf4cd0c85742ea7f19d6065':
        raise RuntimeError('Different test reservation')
    for line in seal.read_text('ascii').splitlines():
        if line.startswith('.local\\voice.onnx'):
            file, checksum = line.split()
            if digest(ROOT/file) != checksum:
                raise RuntimeError('Different synthesis inputs')
    clips = h.stimuli()
    chosen = {}
    for row in h.c.read_journal(ARCHIVE):
        key = row['case']['key']
        if key in KEYS:
            pcm, info = clips[key]
            if (sha256(pcm[0]).hexdigest() != row['pcm_sha256'] or info != row['clip_info']
                    or pcm[1:] != (row['first_end'], row['speech_end'])):
                raise RuntimeError('PCM differs from the original recording')
            chosen[key] = pcm
    if set(chosen) != set(KEYS):
        raise RuntimeError('Missing reference recording')
    return chosen


class Pair(h.Pair):
    """Keep actual foreground readings. Do not query or retain foreign identities."""
    def __init__(self, path, seed, mode):
        self.mode = mode
        self.local = threading.local()
        self.trace = []
        self.attempt = None
        self.arrived = False
        self.record = None
        self.read = h.c.user.GetForegroundWindow
        super().__init__(path, seed)
        # Pair.setup has already verified the foreground and both owners.
        self.dest = next(key for key, child in self.windows.items() if child.hwnd != self.hwnd)

    def log(self, event, **values):
        self.trace.append(dict(ms=self.record.now(), event=event, **values))

    def label(self, hwnd):
        if not hwnd:
            return 'empty'
        return next((k for k, child in self.windows.items() if hwnd == child.hwnd), 'outside')

    def GetForegroundWindow(self):
        # Called by the adapter only. Time both original reads without
        # inserting an extra foreground poll between them.
        hwnd = self.read()
        reads = getattr(self.local, 'reads', None)
        if reads is not None:
            reads.append((self.record.now(), self.label(hwnd)))
        return hwnd

    def foreground(self, hwnd, pid):
        # Same implementation as focus.foreground. Only the private
        # controller's alias is instrumented, never the application's.
        return matches(hwnd, pid, self.GetForegroundWindow())

    def current(self):
        if not getattr(self.local, 'monitor', False):
            return super().current()
        self.local.reads = []
        try:
            key = super().current()
            if key is None or key != getattr(self.local, 'last', None):
                self.log('monitor', key=key, reads=self.local.reads)
                self.local.last = key
            if self.attempt is not None and key == self.dest:
                self.arrived = True
            return key
        finally:
            self.local.reads = None

    def focused(self):
        # Before dispatch, during capture, on every independent monitor
        # tick, and on retirement the original predicate remains mandatory.
        if self.mode == 'original' or not getattr(self.local, 'checking', False):
            return super().focused()
        hwnd = self.GetForegroundWindow()
        key = self.label(hwnd)
        if hwnd:
            if key not in self.windows:
                return False
            member = self.windows[key]
            return member.proc.poll() is None and h.c.owner(hwnd) == member.pid
        # A null handle can only permit waiting for a receipt. It never
        # permits a new dispatch, retries, or a successful postcondition.
        # Allow it on the first post-attempt poll only, before the first
        # observed arrival. Both synthetic endpoints must still be alive.
        return (self.local.first and self.attempt is not None and not self.arrived
                and time.perf_counter_ns()-self.attempt <= 100_000_000
                and all(child.proc.poll() is None and h.c.owner(child.hwnd) == child.pid
                        and h.c.win32gui.IsWindowVisible(child.hwnd)
                        for child in self.windows.values()))

    def checked(self, active):
        self.local.reads = []
        self.local.checking = True
        try:
            allowed = active()
            reads = self.local.reads
            if allowed and reads and reads[-1][1] == self.dest:
                self.arrived = True
            self.log('active', reads=reads, allowed=bool(allowed),
                     veto=None if allowed else 'adapter' if reads else 'host')
            return allowed
        finally:
            self.local.checking = self.local.first = False
            self.local.reads = None


class Record(h.Record):
    def _monitor(self, session):
        self.target.local.monitor = True
        try:
            super()._monitor(session)
        finally:
            self.target.local.monitor = False

    def report(self, event, data):
        super().report(event, data)
        if event in ('sent', 'observed', 'fault'):
            self.target.log(event)


class Navigation(h.Navigation):
    def operate(self, access, before, action, valid, active, transition, issued, attempting):
        pair = self.record.target

        def dispatch():
            if pair.attempt is not None:
                return self.reject()
            attempting()
            pair.attempt = time.perf_counter_ns()
            pair.log('attempt')

        def current():
            ok = valid()
            if not ok:
                pair.log('source-veto')
            return ok

        pair.local.first = True
        try:
            # Delegate both switches through the unchanged Navigation.guarded
            # and Navigation.operate. The active argument here already includes
            # the controller's original "host active and pair focused" closure.
            result = super().operate(access, before, action, current,
                                     lambda: pair.checked(active), transition, issued, dispatch)
            pair.log('return', verified=result.verified)
            return result
        except Exception as exc:
            frame = traceback.extract_tb(exc.__traceback__)[-1]
            pair.log('raise', error=type(exc).__name__, site=frame.name, line=frame.lineno)
            raise


def experiment(runner, folder, case, pcm, mode):
    from desk_session import Session
    browser, seed, missing = h.scenario(case)
    if browser != 'Windows' or missing or case.follows:
        raise RuntimeError('Unexpected fixture')
    folder.mkdir()
    with ExitStack() as stack:
        pair = Pair(folder, seed, mode)
        stack.callback(pair.close)
        if case.transitions != (pair.dest,) or pair.current() == pair.dest:
            raise RuntimeError('Unexpected initial foreground')
        record = pair.record = Record(case, pair, pcm)
        if (record.before['hwnd'], record.before['pid']) != (pair.hwnd, pair.pid):
            raise RuntimeError('Source changed before activation')
        # Keep the application and its native calls untouched. Only trace
        # the controller's references to foreground and observe cancellation.
        stack.enter_context(patch.object(h.c, 'user', pair))
        stack.enter_context(patch.object(h.c, 'foreground', pair.foreground))
        cancel = Session.cancel

        def cancelled(session, *args, **kwargs):
            caller = sys._getframe(1)
            pair.log('cancel', site=caller.f_code.co_name, line=caller.f_lineno)
            return cancel(session, *args, **kwargs)

        stack.enter_context(patch.object(Session, 'cancel', cancelled))
        try:
            row = runner.run(record, keep_context=False)
        finally:
            # Preserve veto evidence on aborted runs too. No foreign HWND,
            # process details, captions, model output or speech in this trace.
            (folder/'trace.json').write_text(json.dumps(pair.trace, indent=2), encoding='ascii')
        row_summary = {name: row.get(name) for name in (
            'ok', 'session_score', 'kind', 'full_audio', 'peak_age_ms', 'before', 'after',
            'independent', 'route', 'times', 'attempt_count', 'verified', 'deliberate',
            'timeout', 'retired_ms', 'release_ms', 'foreground_events')}
        row_summary.update(key=case.key, mode=mode, seed=seed, outcome=record.status[0],
                           activation='hold' if case.key in h.HOLD else 'tap',
                           pcm_sha256=sha256(pcm[0]).hexdigest(), trace=pair.trace)
    if any(child.proc.poll() is None for child in pair.windows.values()):
        raise RuntimeError('Window fixture did not retire')
    return row_summary


def subject(folder, rounds):
    if (folder.parent != LOCAL or not re.fullmatch(r'window-bridge-\d+', folder.name)
            or not folder.is_dir() or any(folder.iterdir())):
        raise RuntimeError('New isolated output directory required')
    cases = {case.key: case for case in h.CASES if case.key in KEYS}
    out = folder/'result.jsonl'
    with h.c.trial_owner(), ExitStack() as stack:
        clips = audio()
        runner = Navigation(stack)
        metadata = dict(exe=digest(h.WINDOWED), source=h.c.initial, adapter=digest(SCRIPT),
                        same_source=h.c.initial == REFERENCE['source'], harness=h.digest(),
                        backend=runner.engine.backend, model=runner.engine.model, rounds=rounds)
        for n in range(rounds):
            for index, key in enumerate(KEYS):
                modes = ('original', 'single')
                if (index+n) % 2:
                    modes = modes[::-1]
                for mode in modes:
                    row = experiment(runner, folder/f'{n}-{key}-{mode}', cases[key], clips[key], mode)
                    with out.open('a', encoding='ascii') as file:
                        file.write(json.dumps(dict(row, round=n))+'\n')
                    if row['kind'] == 'scope':
                        raise RuntimeError('Independent observation interrupted')
    if (not h.c.verify_imports() or h.digest() != REFERENCE['harness']
            or metadata['exe'] != digest(h.WINDOWED) or metadata['adapter'] != digest(SCRIPT)):
        raise RuntimeError('Test environment changed')
    metadata.update(sha256=digest(out), complete=True)
    (folder/'manifest.json').write_text(json.dumps(metadata, indent=2), encoding='ascii')


def supervise(rounds):
    folder = LOCAL/f'window-bridge-{time.time_ns()}'
    folder.mkdir()
    print(folder, flush=True)
    proc = subprocess.Popen([h.WINDOWED, '-I', '-B', '-X', 'utf8', SCRIPT,
                             '--subject', folder, str(rounds)], cwd=folder)
    job = None
    try:
        job = h.c.keep_child_local(proc)
        proc.wait(timeout=300+rounds*330)
    finally:
        if job:
            job.Close()
        elif proc.poll() is None:
            proc.terminate()
        proc.wait(10)
    out = folder/'result.jsonl'
    rows = h.c.read_journal(out)
    for row in rows:
        checks = [e for e in row['trace'] if e['event'] == 'active']
        print(row['round'], row['key'], row['mode'], row['outcome'], row['route'],
              'scorer', row['ok'], 'active', checks[:2], flush=True)
    if proc.returncode:
        raise RuntimeError(f'Subject exit {proc.returncode}. Inspect the isolated trace.')
    meta = json.loads((folder/'manifest.json').read_bytes())
    if (not meta['complete'] or len(rows) != rounds*4 or digest(out) != meta['sha256']
            or meta['source'] != h.c.initial or meta['harness'] != h.digest()):
        raise RuntimeError('Incomplete series')
    print('Same source as original trial:', meta['same_source'])


if SUBJECT:
    directory = Path(sys.argv[2]).resolve(strict=True)
    try:
        number = int(sys.argv[3])
        if len(sys.argv) != 4 or not 1 <= number <= 6:
            raise ValueError('Invalid rounds')
        subject(directory, number)
    except Exception as exc:
        if directory.parent == LOCAL and re.fullmatch(r'window-bridge-\d+', directory.name):
            with (directory/'error.json').open('x', encoding='ascii') as file:
                json.dump([type(exc).__name__, [(f.name, f.lineno) for f in
                           traceback.extract_tb(exc.__traceback__)]], file)
        raise SystemExit(1)
else:
    count = int(sys.argv[2]) if len(sys.argv) == 3 else 1
    if len(sys.argv) > 3 or not 1 <= count <= 6:
        raise SystemExit('--trial [1..6]')
    supervise(count)
