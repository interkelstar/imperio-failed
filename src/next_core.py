"""Interruptible voice navigation. Nothing except the executor sends effects."""
import audioop
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from queue import Empty
from threading import Event, Lock, Thread
from time import monotonic as clock

from next_audio import Ingress
from next_browser import ScopeError, StripUnavailable
from next_clause import Clauses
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
                self.clauses = Clauses()
                self.planner = Planner(self.clauses)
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
    source: str = ''


@dataclass(frozen=True)
class Request:
    epoch: int
    speech: str
    inside: bool = False


# Safety-only subset. A question word or an unfamiliar verb never gates search.
QUOTED = set('напиши напечатай набери введи запиши прочитай слово слова фразу например'.split())
MOTION = ('up', 'down', 'more')
# Retain a whole question across hesitations. A complete imperative may
# start work even while voice is present. Neither draft authorizes dispatch.
ENDPOINT = 560 * 32
PREVIEW = 240 * 32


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
        self.threads = []
        self.head = self.tail = None
        self.head_state = ''
        self.index = None
        self._strip_retried = False

    def begin(self):
        self.until = clock()+120
        self.last_frame = clock()
        for worker in (self._watch, self._observe, self._listen, self._execute):
            thread = Thread(target=self._run, args=(worker,), name=worker.__name__, daemon=True)
            self.threads.append(thread)
            thread.start()

    @property
    def running(self):
        return any(thread.is_alive() for thread in self.threads)

    def join(self):
        for thread in self.threads:
            thread.join()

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
                    self.head = self.tail = None
                    self.head_state = ''
                    self.notice = ''
                    self.status = 'wait'
                elif self.quiet >= PREVIEW and self.head is None:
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

    def _read_scene(self):
        try:
            return self.target.observe()
        except StripUnavailable as exc:
            # Only during acquisition, never on a dispatch or postcondition.
            if (self._strip_retried or self.history or self.request or self.head or self.confirmed
                    or self.motion or self.released.is_set() or not self.target.focused()):
                raise
            self._strip_retried = True
            self.report('strip_retry', str(exc))
        if self.done.wait(.04):
            raise InterruptedError
        if not self.target.focused():
            raise ScopeError('Focus changed during acquisition')
        return self.target.observe()

    def _observe(self):
        while not self.done.is_set():
            with self.guard:
                try:
                    new = self._read_scene()
                except ScopeError as exc:
                    # Invalidate outstanding proposals before releasing the
                    # same lock the executor needs to enter dispatch.
                    if not self.done.is_set():
                        self.report('error', ('_observe', type(exc).__name__, str(exc)))
                        self.cancel('Не удалось проверить действие')
                    return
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
                        active = True
                        quiet = 0
                    elif active:
                        quiet += len(frame)
                    text = decoder.feed(frame)
                    if text and text != last:
                        self.words = (prefix+' '+text).strip()
                        last = text
                        if active and epoch == self.epoch:
                            self._reading(epoch, text, False, quiet)
                        self.report('speech', self.words)
                    elif (active and epoch == self.epoch and quiet == 320*32
                          and self.request is None and self.head is None and text
                          and self.models.clauses.plausible_end(tokens(text))):
                        # One whole streaming context since the last voiced
                        # packet, even when the CPU trails capture.
                        self._submit(epoch, text, preview=True)
                    if not active or quiet < ENDPOINT:
                        continue
                text = decoder.feed(None)
                if active and epoch == self.epoch:
                    self.words = (prefix+' '+text).strip()
                    self._reading(epoch, text, True)
                if frame is None:
                    self.final.set()
                    return
                prefix = self.words
                decoder = fresh()
                active, last = False, ''

    def _reading(self, epoch, text, final, decoded_quiet=0):
        """Only append-only continuations of a sealed clause preserve its identity."""
        parts = tokens(text)
        if (set(parts) & (STOP | CANCEL | QUOTED) or
                (set(parts) & REVISE and (self.head is not None or not final))):
            self.motion = self.request = None
            self.confirmed = 0
        grammar = self.models.clauses
        settled = min(decoded_quiet, self.quiet) >= PREVIEW and grammar.plausible_end(parts)
        split = grammar.split(parts, final)
        if epoch != self.epoch or self.done.is_set():
            return
        if split and not set(parts) & QUOTED:
            first, rest = split
            if self.head is None:
                self._submit(epoch, ' '.join(first), preview=True, streaming=True)
                if rest is None:
                    return
                self.head = self.request
            if self.head and first == self.head.speech.split():
                if rest and not self.head_state:
                    self.head_state = 'pending'
                    self.report('sealed', self.head.speech)
                    self.confirmed = epoch
                if final and rest:
                    if self.head_state == 'revoked':
                        self.status, self.notice = 'blocked', 'Уточни, пожалуйста'
                        return
                    self.tail = Request(epoch, ' '.join(rest))
                    self._advance()
                elif rest and self.head_state == 'verified':
                    # The verified first operation supplies the new scene.
                    # Its confirmation cannot authorize a draft of the tail.
                    self.confirmed = 0
                    if grammar.complete(rest) or settled:
                        self._submit(epoch, ' '.join(rest), preview=True, streaming=True)
                    else:
                        self.request = None
                return
        if self.head is not None:
            # A correction or condition revokes both halves, including
            # a result waiting on CDP. Never replay a completed prefix.
            if self.head_state != 'verified' or final:
                self.head_state = 'revoked'
            self.request = self.tail = None
            self.confirmed = 0
            if final:
                self.status, self.notice = 'blocked', 'Уточни, пожалуйста'
                self.report('decision', dict(stage='safety', status=self.status, options=[],
                                             speech=text, choice=self.status, ms=0))
            return
        if final:
            self._submit(epoch, text)
        elif len(parts) >= 2 and (grammar.complete(parts) or settled):
            self._submit(epoch, text, preview=True, streaming=True)
        else:
            self.request = None

    def _advance(self):
        if self.head_state == 'verified' and self.tail and self.tail.epoch == self.epoch:
            if self.request != self.tail:
                self.request = self.tail
            self.tail = None
            self.head_state = 'consumed'
            self.confirmed = self.epoch

    def _submit(self, epoch, text, preview=False, streaming=False):
        if (epoch != self.epoch or self.done.is_set() or
                (preview and not streaming and (self.released.is_set() or self.quiet < PREVIEW))):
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
            if preview:
                self.report('draft', candidate.speech)
        if not preview:
            self.confirmed = epoch

    def _execute(self):
        # A stale preview may still be inside a blocking local model call.
        # Keep the one effect owner responsive to the final motion request.
        with ThreadPoolExecutor(1) as pool, ThreadPoolExecutor(1) as prep:
            self._dispatch(pool, prep)
        self.index = None

    def _infer(self, planner, request, before, history, current, index):
        with self.models.lock:
            if not current():
                raise InterruptedError
            self.models.busy.set()
            try:
                return planner.decide(request.speech, before, history, request.inside,
                                      current, self.report, index)
            finally:
                self.models.busy.clear()

    def _dispatch(self, pool, prep):
        pending = None
        while not self.done.wait(.012):
            request, before = self.request, self.scene
            planner = self.models.planner
            if (before and planner and (self.index is None or request is not None)
                    and (self.index is None or self.index[0] != before.version)):
                # Prepare embeddings once, concurrently with recognition and
                # speech-only inference. Never queue obsolete scene builds.
                if self.index is None or self.index[1].done():
                    self.index = (before.version, prep.submit(planner.prepare, before, self.done))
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
                    if self.index[0] != before.version:
                        continue
                    pending = (current, pool.submit(self._infer, planner, request, before, history,
                                                    current, self.index[1]))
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
            while current() and (self.confirmed != request.epoch or
                                 (self.released.is_set() and self.head is request and not self.final.is_set())):
                self.done.wait(.01)
            with self.guard:
                if not current():
                    continue
                if self.head is request and self.released.is_set() and not self.final.is_set():
                    continue
                if self.head is request and (result.topic or result.op not in
                        ('select', 'previous', 'top', 'bottom', 'nudge-up', 'nudge-down')):
                    self.status, self.notice = 'ask', 'Уточни первое действие'
                elif result.op in ('ask', 'absent', 'blocked', 'unavailable', 'wait'):
                    self.status, self.notice = result.op, result.notice
                elif self._send(result, request, before) is False:
                    continue
                self._complete(request)

    def _complete(self, request):
        if self.request is request:
            self.request = None
            if self.head is request:
                self.head_state = 'verified' if self.status in ('act', 'done') else 'failed'
                self._advance()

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
        if (op == 'select' and arg == before.selected or
                op == 'reveal' and any(e.id == arg and e.visible for e in before.elements) or
                op == 'bottom' and before.y == before.max_y or op == 'top' and before.y == 0):
            if self.target.observe() != before:
                raise ScopeError('Changed before acknowledgment')
            if self.request is not request or self.done.is_set():
                return
        if op == 'select' and arg == before.selected:
            if result.topic and not request.inside:
                self.request = Request(request.epoch, request.speech, True)
            else:
                self.status, self.notice = 'done', 'Эта вкладка уже открыта'
            return
        if op == 'reveal' and any(e.id == arg and e.visible for e in before.elements):
            self.status, self.notice = 'done', 'Фрагмент уже виден'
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

        def current():
            return (not self.cancelled.is_set() and not self.done.is_set() and self.epoch == request.epoch
                    and self.request is request and self.confirmed == request.epoch
                    and (not continuous or not self.released.is_set()))

        def valid():
            return (current() and not (self.head is request and self.released.is_set()
                                       and not self.final.is_set()))

        try:
            after = self.target.perform(operation, delta, before, valid)
        except ScopeError:
            if not valid():
                return False
            raise
        self.scene = after
        if after == before:
            self.status, self.notice = 'done', 'Дальше некуда'
            return
        self.history += (Effect(op, str(arg), after.version, before.version),)
        self.report('effect', op)
        # Release can race postcondition verification. It blocks starting
        # the prefix during flush, but cannot erase a verified one-shot.
        # A correction or cancellation still disqualifies the continuation.
        if not current():
            return
        self.status, self.notice = 'act', result.notice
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
