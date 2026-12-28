"""Trace published Lantern PCM through the real desktop speech listener only.

Use the development or installed .local/py/python.exe with -I -B -X utf8,
then this file and --run [--both-voices] [--repeat 2] [--probe]. Output:
JSON lines on stdout. No user-supplied PCM, session.begin, planner, windows,
devices or actions. This diagnostic is not an installed acceptance run.
"""
import argparse
import audioop
from base64 import b64decode
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
from time import monotonic, sleep


ROOT = Path(__file__).resolve().parents[2]
LANTERN = ROOT/'bench/lantern_holdout'
DEV = ROOT/'.local/py/python.exe'
APP = Path(sys.executable).resolve().parents[2]
FRAME = 1280
PINS = {
    'reserve/deck.json': '797b645c6b9af938d884de783d7cb058ba455092ec306e29a98d5c28f30addc3',
    'sound.py': 'ad5941c7c7b3b0186205010ac6263275b13e2d83eb27e3c06edc78eabcdea23b',
    'evidence/trial/receipts.jsonl': '8835cf6949e8dd34ef7647765ac0862a71495b627131f5a83b2f7d5c028dafef',
    'evidence/trial/sound.json': '4bfb9ff82ecc6d5cfd9b23b3b15d1cbd6974a56cd1bf785427ab2c6210024ab5',
    'evidence/trial/manifest.json': '458e3d83129cf2a169d8085e80531ff2d57c136d6354a0919c8a7588b181dc01',
}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def emit(kind, **row):
    print(json.dumps(dict(kind=kind, **row), ensure_ascii=False), flush=True)


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def published():
    data = {}
    for name, expected in PINS.items():
        raw = (LANTERN/name).read_bytes().replace(b'\r\n', b'\n')
        require(sha256(raw).hexdigest() == expected, 'Changed Lantern archive')
        data[Path(name).name] = raw
    trial = {x['key']: x for x in map(json.loads, data['receipts.jsonl'].splitlines())}
    return (json.loads(data['deck.json'])['requests'], trial, json.loads(data['sound.json']),
            json.loads(data['manifest.json']))


@contextmanager
def exclusive():
    import pywin32_bootstrap
    import win32api
    import win32event
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Imperio is active')
        yield
    finally:
        mutex.Close()


def idle():
    import psutil
    blocked = ('imperio.exe', 'llama-app.exe', 'llama-server.exe')
    require(not any((p.info['name'] or '').casefold() in blocked
                    for p in psutil.process_iter(['name'])), 'Concurrent host or inference service')


def inventory(manifest):
    expected = json.loads((ROOT/'packaging/weights.json').read_bytes())
    weights = {k: digest(APP/'.local'/k) for k in expected if k.startswith('next-giga/')}
    require(len(weights) == 5 and all(v == expected[k] for k, v in weights.items()),
            'Unexpected GigaAM assets')
    source = {name: digest(APP/'src'/name) for name in
              ('desk_session.py', 'next_audio.py', 'next_giga.py', 'next_child.py')}
    emit('runtime', installed_tree=APP != ROOT, weights=weights, source=source,
         trial_version=manifest['subject']['version'],
         changed_since_trial=[k for k in source if source[k] != manifest['source'].get(k)])
    return source


def render(keys, requests, trial, sounds):
    clips = {}
    # Reconstruct each independent RNG stream in the original order, including
    # every preceding attempt. None of the four requests used q917's second seed.
    for voice in sorted({sounds[k]['voice'] for k in keys}):
        rows = [(k, words, rate) for k, _, _, words, _, _, _, rate, v in requests if v == voice]
        result = subprocess.run([DEV, '-I', '-B', '-X', 'utf8', LANTERN/'sound.py', '--render', voice],
                                input=json.dumps(rows).encode(), capture_output=True, check=True,
                                creationflags=subprocess.CREATE_NO_WINDOW, timeout=160)
        items = json.loads(result.stdout)
        require(list(items) == [r[0] for r in rows], 'Changed synthesis order')
        for key in keys:
            if sounds[key]['voice'] != voice:
                continue
            encoded, attempts = items[key]
            raw = b64decode(encoded, validate=True)
            pcm = raw + bytes(-len(raw) % FRAME)
            row, clip = trial[key], sounds[key]
            require(row['clip'] == clip and attempts == clip['attempts']
                    and sha256(raw).hexdigest() == attempts[-1]['sha256']
                    and len(raw)/32 == clip['duration_ms'] == row['speech_end']
                    and sha256(pcm).hexdigest() == clip['sha256'] == row['pcm_sha256']
                    and row['frames'] == [len(pcm)//FRAME]*3, 'Changed synthetic PCM')
            clips[key] = pcm
            emit('archive', key=key, voice=voice, raw_sha256=attempts[-1]['sha256'],
                 pcm_sha256=clip['sha256'], frames=row['frames'], age_ms=row['peak_age_ms'],
                 release_ms=row['release_ms'], outcome=row['outcome'], gesture=row['gesture'],
                 speech=[e for e in row['events'] if e[1] == 'speech'], blocked=row['blocked'])
    return clips


class Trace:
    """Observe real packet dispatch and decoder replies, including right context."""

    def __init__(self, worker):
        self.worker = worker
        self.audio, self.exchanges, self.changes, self.faults = [], [], [], []
        self.decoded = sha256()
        self.frames = 0

    def now(self):
        return round(1000*(monotonic()-self.start), 3)

    def report(self, event, data):
        if event == 'audio':
            self.audio.append(dict(ms=self.now(), **data))
        elif event == 'decoder':
            self.timing = data
        elif event == 'speech':
            self.changes.append(dict(ms=self.now(), **asdict(self.session.speech)))
        elif event in ('fault', 'audio_fault'):
            self.faults.append([event, data])

    @contextmanager
    def decoding(self, done, report):
        with self.worker.decoding(done, report) as create:
            def fresh():
                stream = create()
                original = stream.request

                def request(size, data=b''):
                    kind = 'flush' if size == 0 else 'rescore' if size < 0 else 'padding'
                    if size > 0 and self.frames < len(self.audio):
                        kind = 'pcm'
                        self.frames += 1
                        self.decoded.update(data)
                    text = original(size, data)
                    self.exchanges.append(dict(
                        ms=self.now(), kind=kind, frame=self.frames, text=text,
                        lexical_samples=stream.lexical_samples, complete_chars=stream.complete_chars,
                        refinement=stream.refinement, released=self.session.released.is_set(),
                        boundary=self.session.boundary, timing=self.timing))
                    return text

                stream.request = request
                return stream

            yield fresh

    def run(self, key, iteration, pcm, release_ms):
        from desk_session import Session
        # Session.__init__ allocates queues and state only. No observation or
        # decision thread exists and neither a window nor a planner is supplied.
        s = self.session = Session(None, self, None, report=self.report)
        listener = Thread(target=s._safe, args=(s._listen,))
        arrivals = []
        self.start = monotonic()
        listener.start()
        try:
            for offset in range(0, len(pcm), FRAME):
                due = (offset+FRAME)/32
                sleep(max(0, (due-self.now())/1000))
                if s.done.is_set() or s.released.is_set():
                    break
                block = pcm[offset:offset+FRAME]
                received = self.now()
                s.feed(block)
                arrivals.append(dict(ms=received, lag_ms=received-due, rms=audioop.rms(block, 2),
                                     boundary=s.boundary, samples=s.captured_samples))
            sleep(max(0, (release_ms-self.now())/1000))
            released = self.now()
            s.release()
            listener.join(8)
            elapsed = self.now()
            complete = not listener.is_alive() and s.flushed.is_set() and not s.done.is_set()
        finally:
            if listener.is_alive():
                s.cancel()
                self.worker.interrupt()
                listener.join(4)
        match = self.decoded.hexdigest() == sha256(pcm).hexdigest()
        emit('listener', key=key, iteration=iteration, pcm_match=match,
             decoder_sha256=self.decoded.hexdigest(), release_ms=released, elapsed_ms=elapsed,
             counts=[len(arrivals), len(self.audio), self.frames], faults=self.faults,
             complete=complete, captured_samples=s.captured_samples, epoch=s.epoch,
             peak_age_ms=max((x['age_ms'] for x in self.audio), default=None),
             arrivals=arrivals, audio=self.audio, decoder=self.exchanges, revisions=self.changes,
             speech=asdict(s.speech))
        require(complete and match and not self.faults
                and self.frames == len(arrivals) == len(self.audio) == len(pcm)//FRAME,
                'Incomplete speech transport')


def probe(worker, key, pcm):
    # Independent decoder-only controls. Neither result reaches a Session.
    for finish in ('flush', 'finish_window'):
        with worker.decoding(Event()) as fresh:
            stream = fresh()
            for offset in range(0, len(pcm), FRAME):
                live = stream.feed(pcm[offset:offset+FRAME])
            before = stream.lexical_samples
            final = stream.feed(None) if finish == 'flush' else stream.finish_window()
            emit('decoder_only', key=key, finish=finish, live=live, lexical_before=before,
                 lexical_after=stream.lexical_samples, final=final,
                 padding=stream.padding_text, refinement=stream.refinement)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', required=True)
    parser.add_argument('--both-voices', action='store_true')
    parser.add_argument('--repeat', type=int, choices=range(1, 4), default=1)
    parser.add_argument('--probe', action='store_true')
    args = parser.parse_args()
    installed = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode
            and APP in (ROOT, installed) and Path(sys.executable).resolve() == APP/'.local/py/python.exe'
            and all(Path(p).resolve().is_relative_to(APP) for p in sys.path),
            'Use the local embedded interpreter with -I -B -X utf8')
    keys = ('q912', 'q927') + (('q914', 'q929') if args.both_voices else ())
    requests, trial, sounds, manifest = published()
    with exclusive():
        idle()
        source = inventory(manifest)
        clips = render(keys, requests, trial, sounds)
        idle()
        from next_giga import Worker
        worker = Worker(desktop=True)
        try:
            for iteration in range(1, args.repeat+1):
                for key in keys if iteration % 2 else reversed(keys):
                    idle()
                    Trace(worker).run(key, iteration, clips[key], trial[key]['release_ms'])
            if args.probe:
                for key in keys:
                    idle()
                    probe(worker, key, clips[key])
        finally:
            worker.close()
            require(worker.proc.poll() is not None, 'Speech worker still running')
        idle()
        require(all(digest(APP/'src'/k) == v for k, v in source.items()), 'Source changed during run')
        emit('closed', worker=True, unchanged=True)


if __name__ == '__main__':
    main()
