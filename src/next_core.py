"""Interruptible voice navigation. Nothing except the executor sends effects."""
import audioop
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from queue import Empty
from threading import Event, Lock, Thread
from time import monotonic as clock

from next_audio import Ingress
from next_browser import ScopeError
from next_giga import Worker
from next_intent import CANCEL, REVISE, STOP, ROLL, DIRECTION, tokens
from next_plan import Planner, Proposal


class Models:
    def __init__(self, giga=True):
        if not giga:
            raise ValueError('The Next host requires GigaAM')
        self.busy = Event()
        self.immediate_motion = True
        self.lock = Lock()
        with ThreadPoolExecutor(1) as pool:
            worker = pool.submit(Worker)
            try:
                self.planner = Planner()
            except Exception:
                worker.result().close()
                raise
            try:
                self.worker = worker.result()
            except Exception:
                self.planner.close()
                raise

    def close(self):
        self.worker.close()
        if self.planner:
            self.planner.close()


@dataclass(frozen=True)
class Effect:
    op: str
    target: str
    version: str


@dataclass(frozen=True)
class Request:
    epoch: int
    speech: str
    inside: bool = False


# Safety-only subset. A question word or an unfamiliar verb never gates search.
QUOTED = set('напиши напечатай набери введи запиши прочитай слово слова фразу например'.split())
MOTION = ('up', 'down', 'more')
# A short hesitation is often inside a question. Keep decoding it in the
# same context. These are PCM byte counts, independent of decoder latency.
ENDPOINT = 560 * 32
PREVIEW = 400 * 32


class Session:
    def __init__(self, target, models, report=None):
        self.target, self.models = target, models
        self.report = report or (lambda event, detail: None)
        self.released, self.cancelled, self.done, self.final = Event(), Event(), Event(), Event()
        self.frames = Ingress(self)
        self.words = self.error = self.notice = ''
        self.history = ()
        self.level = 0.
        self.status = 'wait'
        self.scene = self.request = self.motion = None
        self.epoch = self.direction = 0
        self.onset = self.confirmed = 0
        self.guard = Lock()
        self.close_by = float('inf')
        self.last_frame = clock()
        self.voiced = False
        self.quiet = 0

    def begin(self):
        self.until = clock()+120
        self.last_frame = clock()
        for worker in (self._watch, self._observe, self._listen, self._execute):
            Thread(target=self._run, args=(worker,), daemon=True).start()

    def _run(self, worker):
        try:
            worker()
        except Exception as exc:
            if not self.done.is_set():
                self.report('error', (worker.__name__, type(exc).__name__, str(exc)))
                self.cancel('Ошибка распознавания' if worker == self._listen
                            else 'Не удалось проверить действие')

    def feed(self, pcm):
        if self.done.is_set() or self.released.is_set():
            return
        self.last_frame = clock()
        if len(pcm) and not len(pcm) % 2:
            level = audioop.rms(pcm, 2)
            self.level = min(1., level/2300.)
            if level > 150:
                if not self.voiced:
                    # Revoke an unfinished proposal at acoustic onset, before
                    # the recognizer knows if the user will correct it.
                    self.onset = self.last_frame
                    self.epoch += 1
                    self.request = self.motion = None
                    self.notice = ''
                    self.status = 'wait'
                elif self.quiet >= PREVIEW:
                    # The pause ended inside the same sentence. Invalidate
                    # its draft immediately, without splitting the audio.
                    self.request = None
                self.voiced = True
                self.quiet = 0
            elif self.voiced:
                self.quiet += len(pcm)
                if self.quiet >= ENDPOINT:
                    self.voiced = False
        self.frames.put(pcm)

    def release(self):
        if not self.released.is_set():
            self.close_by = clock()+8
            self.released.set()
            self.motion = None
            self.level = 0.

    def cancel(self, reason=''):
        self.cancelled.set()
        self.released.set()
        self.error = reason
        self.request = self.motion = None
        self.level = 0.
        self.done.set()
        self.frames.discard()

    def _watch(self):
        while not self.done.wait(.012):
            if not self.target.focused():
                self.cancel('Окно сменилось')
            elif clock() >= min(self.close_by, self.until):
                self.cancel('Время вышло')
            elif not self.released.is_set() and clock()-self.last_frame > 2.5:
                self.frames.fail('device')

    def _observe(self):
        while not self.done.is_set():
            with self.guard:
                new = self.target.observe()
                if self.scene is not None and new.version != self.scene.version:
                    self.cancel('Содержимое окна изменилось')
                    return
                self.scene = new
            self.done.wait(.11)

    def _listen(self):
        with self.models.worker.decoding(self.done, self.report) as fresh:
            decoder = fresh()
            prefix, last = '', ''
            active = False
            quiet = 0
            while not self.done.is_set():
                try:
                    received, frame = self.frames.get(timeout=.012)
                except Empty:
                    if not self.released.is_set() or not self.frames.empty():
                        continue
                    frame = None
                if frame is not None:
                    if audioop.rms(frame, 2) > 150:
                        if not active:
                            epoch = self.epoch if received >= self.onset else -1
                            previewed = False
                        active = True
                        quiet = 0
                    elif active:
                        quiet += len(frame)
                    text = decoder.feed(frame)
                    if text and text != last:
                        self.request = None
                        self.words = (prefix+' '+text).strip()
                        last = text
                        self.report('speech', self.words)
                        if set(tokens(text)) & (STOP | CANCEL | REVISE):
                            self.motion = None
                    if (active and not previewed and epoch == self.epoch and quiet >= PREVIEW
                            and text and len(text.split()[-1]) > 1):
                        previewed = True
                        self._submit(epoch, text, preview=True)
                    if not active or quiet < ENDPOINT:
                        continue
                text = decoder.feed(None)
                if active and epoch == self.epoch:
                    self.words = (prefix+' '+text).strip()
                    self._submit(epoch, text)
                if frame is None:
                    self.final.set()
                    return
                prefix = self.words
                decoder = fresh()
                active, last = False, ''

    def _submit(self, epoch, text, preview=False):
        if (epoch != self.epoch or self.done.is_set() or
                (preview and (self.released.is_set() or self.quiet < PREVIEW))):
            return
        parts = tokens(text)
        # Never erase a veto by cutting at an ambiguous word inside the
        # sentence. Only a clause-initial correction is a safe boundary.
        blocked = bool(set(parts) & (QUOTED | CANCEL | STOP))
        if not blocked:
            while parts and parts[0] in REVISE:
                parts = parts[1:]
        if not parts or blocked:
            self.request = None
            if preview:
                return
            self.status = 'blocked' if parts else 'wait'
            self.notice = 'Действие отменено' if text else 'Не слышу голос'
            self.report('decision', dict(stage='safety', status=self.status, options=[],
                                         speech=text, choice=self.status, ms=0))
            return
        candidate = Request(epoch, ' '.join(parts))
        if self.request != candidate:
            self.request = candidate
        if not preview:
            self.confirmed = epoch

    def _execute(self):
        # A stale preview may still be inside a blocking local model call.
        # Keep the one effect owner responsive to the final motion request.
        with ThreadPoolExecutor(1) as pool:
            self._dispatch(pool)

    def _infer(self, planner, request, before, history, current):
        with self.models.lock:
            if not current():
                raise InterruptedError
            self.models.busy.set()
            try:
                return planner.decide(request.speech, before, history, request.inside,
                                      current, self.report)
            finally:
                self.models.busy.clear()

    def _dispatch(self, pool):
        pending = None
        while not self.done.wait(.012):
            request, before = self.request, self.scene
            if request is None:
                if self.final.is_set() and self.request is None:
                    self.done.set()
                    return
                if self.motion:
                    self._tick()
                continue
            if before is None:
                continue
            if request.epoch != self.epoch:
                if self.request is request:
                    self.request = None
                continue
            history = self.history

            # Bind this iteration's immutable objects for the lifetime of
            # the inference, even after the dispatcher moves to a new draft.
            def current(request=request, before=before, history=history):
                return (not self.cancelled.is_set() and not self.done.is_set() and self.epoch == request.epoch
                        and self.request is request and self.history is history
                        and self.scene.version == before.version and self.target.focused())

            planner = self.models.planner
            parts = request.speech.split()
            if planner is None:
                result = Proposal('unavailable', notice='Модель недоступна')
            elif (self.models.immediate_motion and not request.inside and
                  len(parts) == 2 and parts[0] in ROLL and parts[1] in DIRECTION):
                # Only a complete, explicit continuous scroll. Reuse the
                # existing motion shortcut without admitting other effects.
                result = Proposal(DIRECTION[parts[1]])
                self.report('decision', dict(stage='motion', speech=request.speech,
                                             choice=result.op, status='proposal', options=[], ms=0))
            else:
                if pending is None:
                    pending = (current, pool.submit(self._infer, planner, request, before, history, current))
                    continue
                valid, future = pending
                if not future.done():
                    continue
                pending = None
                if not valid():
                    continue
                try:
                    result = future.result()
                except InterruptedError:
                    continue
            # Exact reuse only. A preview must survive the final GigaAM
            # reading of this clause, including a possible negation.
            while current() and self.confirmed != request.epoch:
                self.done.wait(.01)
            with self.guard:
                if not current():
                    continue
                self.request = None
                self.status, self.notice = result.op, result.notice
                if result.op in ('ask', 'absent', 'blocked', 'unavailable', 'wait'):
                    continue
                self._send(result, request, before)

    def _send(self, result, request, before):
        op, arg = result.op, result.target
        continuous = op in MOTION
        direction = self.direction if op == 'more' else (-1 if op.endswith('up') else 1)
        if continuous and (not direction or self.released.is_set()):
            self.status, self.notice = 'blocked', 'Прокрутка остановлена'
            return
        if len(self.history) >= 10:
            self.cancel('Предел действий за одно нажатие')
            return
        if op == 'select' and arg == before.selected:
            if result.topic and not request.inside:
                self.request = Request(request.epoch, request.speech, True)
            else:
                self.status, self.notice = 'done', 'Эта вкладка уже открыта'
            return
        if op == 'reveal' and any(e.id == arg and e.visible for e in before.elements):
            self.status, self.notice = 'done', 'Раздел уже виден'
            return
        if (op == 'bottom' and before.y == before.max_y) or (op == 'top' and before.y == 0):
            self.status, self.notice = 'done', 'Уже внизу' if op == 'bottom' else 'Уже вверху'
            return
        operation, delta = op, arg or 0
        if continuous or op in ('nudge-down','nudge-up'):
            operation, delta = 'scroll', direction * (64 if continuous else 112)
        elif op not in ('select', 'previous', 'new', 'top', 'bottom', 'reveal'):
            self.status, self.notice = 'blocked', 'Действие недоступно'
            return

        def valid():
            return (not self.cancelled.is_set() and not self.done.is_set() and self.epoch == request.epoch
                    and (not continuous or not self.released.is_set()))

        try:
            after = self.target.perform(operation, delta, before, valid)
        except ScopeError:
            if not valid():
                return
            raise
        self.scene = after
        if after == before:
            self.status, self.notice = 'done', 'Дальше некуда'
            return
        self.history += (Effect(op, str(arg), after.version),)
        self.report('effect', op)
        if not valid():
            return
        self.status, self.notice = 'act', ''
        if continuous:
            self.direction = direction
            self.motion = (request.epoch, clock()+10, clock()+.065)
            self.report('tick', delta)
        elif result.topic and not request.inside:
            self.request = Request(request.epoch, request.speech, True)

    def _tick(self):
        with self.guard:
            if not self.motion:
                return
            epoch, until, due = self.motion
            if clock() < due:
                return

            def valid():
                return (self.motion is not None and not self.done.is_set() and not self.cancelled.is_set() and
                        not self.released.is_set() and epoch == self.epoch and clock() < until)

            if not valid():
                self.motion = None
                return
            before, delta = self.scene, self.direction*26
            try:
                self.scene = self.target.perform('scroll', delta, before, valid)
            except ScopeError:
                if not valid():
                    return
                raise
            self.report('tick', delta)
            if self.scene == before or not valid():
                self.motion = None
            else:
                self.motion = (epoch, until, clock()+.065)
