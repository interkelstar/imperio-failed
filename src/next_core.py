"""A bounded voice session. Qt, providers and capture do not own execution authority."""
from dataclasses import dataclass
from contextlib import contextmanager
from queue import Empty, Full, Queue
import audioop
from threading import Event, Lock, Thread
from time import monotonic as clock

from next_intent import read, tokens, STOP, CANCEL, REVISE, DENY, paired_motion, DIRECTION
from speech import Model, Decoder, ROOT
from open_speech import Revision


class Models:
    def __init__(self, giga=False):
        from next_giga import Worker
        self.stream = Model('ru')
        self.revision = Revision(ROOT / '.local/small')
        self.worker = Worker() if giga else None
        self.lock = Lock()
        self.busy = Event()

    def close(self):
        if self.worker:
            self.worker.close()

    @contextmanager
    def decoding(self):
        if not self.worker:
            yield lambda: Decoder(self.stream, True)
            return
        from next_giga import Stream
        with self.worker.lock:
            def fresh():
                self.worker.exchange(-1)
                return Stream(self.worker)
            try:
                yield fresh
            finally:
                if self.worker.proc.poll() is None:
                    self.worker.exchange(-1)

    def review(self, pcm):
        self.busy.set()
        try:
            return self.revision.decode(pcm, 'ru', beam=2, preview=True)
        finally:
            self.busy.clear()


@dataclass(frozen=True)
class Draft:
    steps: tuple = ()
    brake: bool = False
    corrected: bool = False
    changed: tuple = ()
    unclear: bool = False


TABS = ('new', 'previous')
SETS = ('on', 'off')
MOTION = ('up', 'down', 'more')
CONFIRM = TABS + SETS


class Session:
    def __init__(self, target, models, report=None):
        self.target, self.models = target, models
        self.report = report or (lambda event, detail: None)
        self.released, self.cancelled, self.done = Event(), Event(), Event()
        self.frames = Queue(30)
        self.final = Event()
        self.words = self.error = ''
        self.draft = Draft()
        self.history = ()
        self.level = 0.
        self.scene = self.expected = None
        self.pending = None
        self.check = None
        self.generation = 0
        self.motion = None
        self.direction = None
        self.until = self.close_by = float('inf')
        self.last_frame = 0
        self.review_at = 0
        self.delivered = 0

    def begin(self):
        self.until = clock() + 120
        self.last_frame = clock()
        # A focus watchdog must not wait on a provider or decoder lock.
        for worker in (self._watch, self._observe, self._listen, self._execute):
            Thread(target=self._run, args=(worker,), daemon=True).start()

    def _run(self, worker):
        try:
            worker()
        except Exception as exc:
            if not self.done.is_set():
                self.report('error', (worker.__name__, type(exc).__name__, str(exc)))
                self.cancel('Не удалось проверить действие' if worker != self._listen else 'Ошибка распознавания')

    def feed(self, pcm):
        if self.released.is_set() or self.done.is_set():
            return
        try:
            self.frames.put_nowait((clock(), pcm))
        except Full:
            self.cancel('Звук поступает с задержкой')

    def release(self):
        if not self.released.is_set():
            self.close_by = clock() + 2.4
            self.released.set()
            self.motion = None
            self.level = 0.

    def cancel(self, reason=''):
        self.cancelled.set()
        self.released.set()
        self.error = reason
        self.motion = None
        self.level = 0.
        self.done.set()

    def _watch(self):
        while not self.done.wait(.012):
            if not self.target.focused():
                self.cancel('Окно сменилось')
            elif clock() >= min(self.close_by, self.until):
                self.cancel('Время вышло')
            elif not self.released.is_set() and clock()-self.last_frame > 2.5:
                self.cancel('Нет сигнала')

    def _observe(self):
        while not self.done.is_set():
            self.scene = self.target.observe()
            if self.done.wait(.11):
                return

    def _publish(self, words, pcm=None):
        if self.done.is_set():
            return
        self.words = words
        heard = read(words, self.history)
        if (self.models.worker and heard.unclear and not heard.brake and pcm and
                len(pcm) <= 32000 * 4 and len(parts := tokens(words)) == 2 and parts[1] in DIRECTION):
            # Keep the actual live transcript on the overlay. A damaged
            # ending can only be repaired by an independent open decoder.
            second = Decoder(self.models.stream, True)
            other = second.feed(bytes(pcm))
            heard = read(paired_motion(words, other), self.history)
        old = self.draft
        now = clock()
        changed = tuple(old.changed[i] if old.steps[:i+1] == heard.steps[:i+1] else now
                        for i in range(len(heard.steps)))
        self.draft = Draft(heard.steps, heard.brake, heard.corrected, changed, heard.unclear)
        self.report('speech', (words, tuple(a.op for a in heard.steps)))
        if heard.brake or heard.steps[:len(self.history)] != self.history:
            self.motion = None

    def _listen(self):
        with self.models.decoding() as fresh:
            if not self.done.is_set():
                self._decode(fresh)

    def _decode(self, fresh):
        decoder = fresh()
        pcm = bytearray()
        last = ''
        while not self.done.is_set():
            try:
                received, frame = self.frames.get(timeout=.018)
            except Empty:
                if not self.released.is_set() or not self.frames.empty():
                    continue
                words = decoder.feed(None)
                self._publish(words, pcm)
                self._request(pcm, final=True)
                self.final.set()
                return
            self.last_frame = received
            if clock() - received > .85:
                self.cancel('Звук поступает с задержкой')
                return
            self.level = min(1., audioop.rms(frame, 2)/4000)
            pcm.extend(frame)
            words = decoder.feed(frame)
            if words != last:
                self._publish(words, pcm)
                last = words
            self._request(pcm)
            # Bound acoustic history. Only rotate on quiet, completed
            # boundaries. Keep the last scroll direction in this window.
            if len(pcm) > 32000*12 and self.level < .016 and not self.motion and not self.pending:
                if self.history == self.draft.steps and self.history:
                    self.generation += 1
                    self.history, self.draft, self.check = (), Draft(), None
                    decoder = fresh()
                    pcm.clear()
                    last = ''
            if len(pcm) > 32000*24:
                self.cancel('Сделай паузу и повтори')

    def _request(self, pcm, final=False):
        index = len(self.history)
        d = self.draft
        if self.pending or index >= len(d.steps) or d.steps[index].op not in CONFIRM:
            return
        key = (self.generation, self.history, d.steps[index], d.corrected)
        if self.check == key or (not final and clock() < self.review_at):
            return
        if self.done.is_set() or len(pcm) > 32000*15:
            return
        # A single speculative acoustic check. It can corroborate an explicit
        # command, never introduce one. A new generation ignores a late reply.
        self.pending = key
        self.review_at = clock() + .42
        Thread(target=self._verify_words, args=(key, bytes(pcm)), daemon=True).start()

    def _verify_words(self, key, audio):
        try:
            with self.models.lock:
                if self.done.is_set():
                    return
                text = self.models.review(audio)
            if self.done.is_set():
                return
            self.report('review', text)
            generation, prefix, action, corrected = key
            candidate = read(text, prefix)
            n = len(prefix)
            # The independent acoustic pass can end mid-word in the NEXT
            # clause. It need only corroborate the complete streaming prefix.
            # Never trim a veto, a correction or a quoted command.
            parts = tokens(text)
            if (action.op in TABS and candidate.unclear and not corrected and
                    not set(parts) & (STOP | CANCEL | REVISE | DENY)):
                for end in range(len(parts)-1, max(0, len(parts)-6), -1):
                    partial = read(' '.join(parts[:end]), prefix)
                    if not partial.unclear and partial.steps == prefix + (action,):
                        candidate = partial
                        break
            if (generation == self.generation and self.history == prefix and
                    candidate.steps[:n+1] == prefix + (action,) and not candidate.brake and
                    corrected == candidate.corrected and self.draft.steps[:n+1] == prefix + (action,)):
                self.check = key
        except Exception:
            self.cancel('Ошибка проверки речи')
        finally:
            self.pending = None

    def _valid(self):
        return (not self.done.is_set() and not self.cancelled.is_set() and
                clock() < min(self.until, self.close_by) and self.target.focused())

    def _next(self):
        d, prefix = self.draft, self.history
        n = len(prefix)
        if d.steps[:n] != prefix or n >= len(d.steps):
            return None
        action = d.steps[n]
        op = action.op
        if op == 'stop':
            return action
        if d.brake:
            return None
        if op in CONFIRM:
            if self.check != (self.generation, prefix, action, d.corrected):
                return None
            if op in SETS and not self.final.is_set():
                return None
        if self.released.is_set() and (op in MOTION or not self.final.is_set()):
            return None
        # Leave time for a spoken repair. A second complete intent can
        # stabilize the first, without waiting for the whole recording.
        stable = clock()-d.changed[n]
        grace = .65 if op in TABS else .14
        if not self.final.is_set() and stable < grace and n+1 == len(d.steps):
            return None
        return action

    def _send(self, op, delta, authorized):
        if not authorized():
            return False
        before = self.expected
        if before is None:
            return False
        try:
            after = self.target.perform(op, delta, before, authorized)
        except Exception:
            if not authorized():
                return False
            raise
        self.expected = after
        return True

    def _execute(self):
        while not self.done.wait(.012):
            if not self._valid():
                self.cancel()
                return
            if self.expected is None:
                self.expected = self.scene
                continue
            action = self._next()
            if action:
                if self.delivered >= 24:
                    self.cancel('Слишком много действий')
                    return
                self._step(action)
            elif self.motion:
                self._tick()
            elif self.final.is_set() and not self.pending:
                self.done.set()
                return

    def _step(self, action):
        op = action.op
        prefix = self.history
        valid = lambda: self._valid() and prefix == self.history and self._next() == action
        self.motion = None
        if op in TABS:
            if not self._send(op, 0, valid):
                return
            self.direction = None
        elif op in MOTION or op in ('nudge-up','nudge-down'):
            sign = self.direction if op == 'more' else (-1 if op.endswith('up') else 1)
            if not sign:
                self.cancel('Сначала укажи направление')
                return
            small = op.startswith('nudge')
            delta = sign * (112 if small else 52 if op == 'more' else 36)
            if not self._send('scroll', delta, valid):
                return
            self.direction = sign
            if not small and not self.released.is_set():
                self.motion = (delta, clock()+4., clock()+.05)
        elif op in SETS:
            if not self._send('set', action, valid):
                return
        elif op != 'stop':
            self.cancel('Команда недоступна')
            return
        self.history = prefix + (action,)
        self.delivered += 1
        self.report('effect', op)
        if op == 'stop':
            self._publish(self.words)

    def _tick(self):
        current = self.motion
        if not current:
            return
        delta, until, due = current
        if clock() < due:
            return
        def valid():
            d = self.draft
            return (self._valid() and not self.released.is_set() and self.motion is current
                    and not d.brake and d.steps[:len(self.history)] == self.history and clock() < until)
        if not valid():
            self.motion = None
            return
        if self._send('scroll', delta, valid) and self.motion is current:
            self.motion = (delta, until, clock()+.05)
            self.report('tick', delta)
