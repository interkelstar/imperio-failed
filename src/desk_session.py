"""Continuous local gesture. Acoustic capture, decoding, planning and UIA are independent."""
import audioop
from dataclasses import dataclass, replace
from queue import Empty, Queue
from threading import Event, RLock, Thread
from time import monotonic as clock

import comtypes

from desk_access import Access, Window, Changed, FocusLost, Refused
from desk_actions import execute, Order, Action, guard, relevant, require_evidence, Result
from desk_actions import TabAnnotationChanged, annotation_changed, caption_frame, evidence_set
from desk_ground import (Memory, SCROLL, ground, bind_tabs, resolve, tab_rows, TAB_KIND, confirm_reference,
                         competing_title, strip_signature)
from desk_intent import (attribution_conflict, inquiry_conflict, plan, context_for, corroborate, remaining, reported,
                         requests_evidence, resolve_scope, different_distances, resolve_distances,
                         window_request, requires_list, WINDOW_STATES,
                         withdrawal_conflict,
                         research_scope, scroll_here, sequence, narrow_motion, passive_request,
                         source_permits, line_permits, single_evidence,
                         TRAVEL, visit_goal, visit_question, visit_position, remaining_motion)
from desk_match import EvidenceIndex, TabTracker, prefix, rival_source, tail_conflict
from desk_speaker import foreground_only, indirect, normalized
from desk_view import ViewWatch, confirm_view, shared_view
from desk_review import ReviewWatch
from next_audio import FRAME_SAMPLES, Ingress


@dataclass(frozen=True)
class Speech:
    revision: int = 0
    words: str = ''
    sealed: bool = False
    epoch: int = 0
    quoted: bool = False
    turn: int = 0
    formed: int | None = None
    lost_guard: bool = False
    revised: bool = False
    alternate: str = ''
    question_mark_only: bool = False
    chain: int = 0

    @property
    def key(self):
        # A terminal full stop can be appended by the acoustic flush.
        # Never erase questions, ellipses, quote changes or word revisions.
        text = self.words
        if text.endswith('.') and len(text)>1 and text[-2].isalpha():
            text = text[:-1]
        return (self.epoch, text, self.quoted, self.turn, self.lost_guard, self.revised, self.alternate,
                self.question_mark_only)

    def same_input(self, other):
        # A boundary marker can change while every input to the live
        # planner remains identical. This is not a second corroboration.
        return self.identity == other.identity

    @property
    def identity(self):
        return self.revision, self.words, self.sealed, self.chain, self.key


@dataclass(frozen=True)
class Proposal:
    source: Speech
    orders: tuple
    prior: object = None
    complete: bool = True
    indirect: bool = False

    def finish_identical(self, speech):
        """Only the live-to-final boundary changed. Never reuse votes or authority."""
        old = self.source
        if (self.complete and not old.sealed and speech.sealed
                and speech.revision == old.revision + 1 and not speech.lost_guard
                and replace(old, revision=speech.revision, sealed=True).same_input(speech)):
            return replace(self, source=speech, prior=None)


@dataclass(frozen=True)
class VisitContext:
    """Revalidate both readings after checking the cheap arrival invariants."""
    origin: Memory
    requested: tuple
    primary_checked: bool


class ObservationReply(Queue):
    """Make terminal UIA failures visible during a speech-only computation."""
    def __init__(self):
        super().__init__()
        self.failed = Event()

    def put(self, result, *args, **kwargs):
        if not isinstance(result, Result) or not result.verified:
            self.failed.set()
        return super().put(result, *args, **kwargs)


class VisitProbe:
    """One speech-only opinion while UIA confirms a final selection.

    The decision thread owns both producer and consumer. It must still
    consume the actual UIA result, even if language inference fails.
    """
    def __init__(self, request, check):
        self.request, self.check = request, check
        self.started = False
        self.reply = None

    def prepare(self, engine, current):
        if self.started:
            return
        self.started = True
        try:
            if current():
                reply = self.check(engine, self.request.words, current)
                if current():
                    self.reply = reply
        except Exception:
            # Do not transfer a traceback or retry a failed vote.
            self.reply = None

    def read(self, request, check, current):
        if not current():
            raise InterruptedError
        if (not self.started or self.reply is None or self.check is not check
                or not self.request.same_input(request)):
            raise Refused('Не удалось проверить продолжение')
        return self.reply


class Reading:
    """A read that must be presented before a subsequent effect."""
    def __init__(self, answer):
        self.answer = answer
        self.read, self.verified, self.hidden = Event(), Event(), Event()
        self.until = None  # GUI clock, starts only after a fully painted frame


# This veto can only *withdraw* permission for speculative work. All requests
# still go through the semantic model, including corrections and continuation.
def lexical(text):
    return ''.join(c if c.isalnum() else ' ' for c in text.casefold().replace('ё','е')).split()


def caution(words):
    return not {'нет', 'не', 'стоп', 'стой', 'подожди', 'отмена', 'постой', 'погоди',
                'отмени', 'хотя', 'передумал', 'вместо', 'перестань', 'если', 'бы',
                'сказал', 'скажи', 'слова', 'пример'}.isdisjoint(lexical(words))


def embedded_text(words):
    # A speech-only denial, never a dispatch rule. Imperio does not currently
    # provide text entry or dictation. A request to insert, quote or record
    # text must never transfer permission to the text itself.
    # Match complete tokens only. A partial homonym or the name of a
    # document is not by itself evidence that this is dictation.
    markers = {'диктую', 'продиктую', 'цитирую', 'процитируй', 'напечатай', 'печатай',
               'запиши', 'напиши', 'вставь', 'надиктую', 'набери'}
    return any(word.removesuffix('те') in markers for word in lexical(words))


def freeze(words):
    return caution(words) or embedded_text(words)


def lost_constraint(before, after):
    """An unfinished word can grow. During release no established veto can disappear."""
    if not freeze(before):
        return False
    tokens = lexical(after)
    return any(freeze(word) and (i >= len(tokens) or tokens[i] != word)
               for i,word in enumerate(lexical(before)))


def presentation(words):
    """A sentence boundary can introduce quoted instructions. It cannot grant an effect."""
    return any(separator in words for separator in ('. ', '… ', '! ', ': '))


def extension(old, new):
    """The ASR may finish a subword before presenting another word."""
    return new.startswith(old) and any(ch.isspace() for ch in new[len(old):])


def automatic_text(words):
    # Acoustic punctuation can insert quotation marks around a second
    # imperative or a correction. Quotation is a semantic property of speech.
    return ' '.join(words.translate(str.maketrans(dict.fromkeys('"«»„“”',' '))).split())


def quotation(text):
    return any(c in text for c in '"«»„“”') or ': ' in text


def reconcile(primary, refinement):
    """Keep punctuation-only stability. A new interpretation must replan.

    Neither reading can erase the other's negation, stop, quotation
    or question. Compare veto-bearing tokens without adding vocabulary.
    """
    before, after = lexical(primary), lexical(refinement)
    if not before or not after:
        return primary, True
    if (before != after and (freeze(primary) or freeze(refinement))
            or ('?' in primary and '?' not in refinement)):
        return primary, True
    if before == after and not ('?' in refinement and '?' not in primary):
        return primary, False
    return refinement, False


POSITION = frozenset(('tab', 'next', 'previous', 'first', 'last'))
EARLY = frozenset((*SCROLL, 'next', 'previous', 'first', 'last'))


def consecutive_motion(orders):
    # The next tool can still be partial. Repeat after a movement is
    # another movement even before the whole proposal is available.
    return any(a.op in TRAVEL and (b.op in TRAVEL or b.op == 'repeat')
               for a, b in zip(orders, orders[1:]))


def expand_repetitions(orders, history):
    """Make relative requests explicit before policy and prefix checks.

    Start from the verified receipt at turn onset, never a later preview.
    Within the turn a successor cannot run until its predecessor verifies.
    """
    if not any(step.op == 'repeat' for step in orders):
        return orders
    last = history[-1].op if history else ''
    resolved = []
    for step in orders:
        if step.op == 'repeat':
            if step.arg or last not in (*SCROLL, 'next', 'previous'):
                raise Refused('Уточни, что повторить')
            step = Order(last)
        resolved.append(step)
        last = step.op
    return tuple(resolved)


def feedback(action, result):
    """Describe the last verified effect only. The plan can omit part of a request."""
    if not result.verified or result.detail:
        return ''
    if not result.changed:
        return 'Без изменений'
    if action.op in SCROLL:
        return 'Прокрутил вниз' if action.op in ('bottom', 'down', 'pagedown') else 'Прокрутил вверх'
    return {
        'tab': 'Переключил вкладку',
        'new': 'Открыл новую вкладку',
        'switch': 'Переключил окно',
        'minimize': 'Свернул окно',
        'maximize': 'Развернул окно',
        'restore': 'Восстановил окно',
        'launch': 'Открыл окно',
        'toggle': 'Включил' if action.value == '1' else 'Выключил',
        'pick': 'Выделил элемент',
        'choose': 'Выбрал элемент',
        'expand': 'Раскрыл раздел',
        'collapse': 'Свернул раздел',
    }.get(action.op, '')


def agreement(proposal):
    """Keep one witness across subword updates agreeing on the same initial movement."""
    earlier = proposal.prior
    words = proposal.source
    if (proposal.orders and proposal.orders[0].op in EARLY and earlier
            and earlier.orders == proposal.orders
            and not any(op.op in ('stop', 'wait') for op in proposal.orders)
            and not (words.quoted or earlier.source.quoted or words.sealed or earlier.source.sealed)
            and words.epoch == earlier.source.epoch and words.turn == earlier.source.turn
            and words.chain == earlier.source.chain
            and not freeze(words.words) and not freeze(earlier.source.words)
            and '?' not in words.words and words.words.startswith(earlier.source.words)):
        return earlier
    return replace(proposal, prior=None)


class Session:
    def __init__(self, window, worker, intelligence, mic='', memory=None, report=None, *,
                 list_observer=None):
        self.window, self.worker = window, worker
        self.intelligence = intelligence
        # A disclosure needs an independently validated provider contract.
        # The desktop host has no such integration yet. A model or document
        # can never enable one by suggesting an invocation.
        self._list_observer = list_observer
        self.mic = mic
        self.report = report or (lambda *a: None)
        self.memory = replace(memory) if (memory and memory.window == window and
                                         clock()-memory.when < 50) else Memory()
        self.done, self.released, self.flushed = Event(), Event(), Event()
        # Serialize just packet acceptance and normal release. Never take
        # this lock when cancelling, flushing, decoding or stopping a device.
        self.capture_lock = RLock()
        # A separate, short exchange between the ASR and planning threads.
        # No packet callback, model call, report, UIA operation or wait here.
        self._publication = RLock()
        self.frames = Ingress(self)
        self.jobs, self.wake = Queue(1), Event()
        self.speech, self.scene, self.prompt = Speech(), None, None
        self.tabs = TabTracker(deny=indirect)
        self.evidence = EvidenceIndex()
        self.intent = Event()
        self.draft = None
        self.checkpoint = None
        self.checked_source = None
        self.checked_strip = None
        self.checked_report = None
        self.checked_attribution = None
        self._checking_tab = self._read_ticket = None
        self.checked_visit = None
        self.checked_position = None
        self._on_attempt = None
        self.anchor = None
        self.initial_view = self.visible_source = None
        self.arrival = None
        self.answer = None
        self.before_answer = None
        self.intermediate = None
        self.arm_answer, self.answer_armed = Event(), Event()
        self.turn = 0
        self.seen_scene = Event()
        self.threads = []
        self.level = 0.
        self.start_time = self.last_frame = clock()
        self.last_voice, self.epoch, self.onset = 0, 0, 0
        self.captured_samples = self._decoded_samples = 0
        self.boundary = (0, 0)
        self.busy = self.transitioning = self.opaque = False
        self.message = self.detail = self.feedback = ''
        self.outcome = 'idle'
        self.count, self.sent = 0, 0
        self._stop_time = None

    def begin(self):
        self.start_time = self.last_frame = clock()
        for work in (self._listen, self._observe, self._decide, self._watch,
                     self._prepare, self._rank, self._infer):
            t = Thread(target=self._safe, args=(work,), name='Imperio '+work.__name__)
            self.threads.append(t)
            t.start()
        return self

    def _safe(self, work):
        try:
            work()
        except InterruptedError:
            if not self.done.is_set():
                self.cancel()
        except Refused as e:
            self.cancel(str(e))
        except Exception as e:
            self.report('fault', (work.__name__, type(e).__name__))
            self.cancel('Не удалось продолжить')

    def join(self):
        for t in self.threads:
            t.join()

    def discard(self):
        """Only after all owners retire. Break callbacks and drop transient data."""
        self.evidence = None
        self.checked_source = None
        self.checked_strip = None
        self.checked_report = None
        self.checked_attribution = None
        self._checking_tab = self._read_ticket = None
        self.checked_visit = None
        self.checked_position = None
        self._on_attempt = None
        self.anchor = None
        self.initial_view = self.visible_source = None
        self.arrival = None
        self.answer = None
        self.before_answer = None
        self.intermediate = None
        self.scene = self.tabs = self.intelligence = self.prompt = self.draft = self.checkpoint = None
        self.speech = Speech()
        self.message = self.detail = self.feedback = ''
        self.frames.discard()
        self.report = lambda *a: None
        while not self.jobs.empty():
            self.jobs.get_nowait()

    def feed(self, pcm):
        with self.capture_lock:
            self._accept_packet(pcm)

    def _accept_packet(self, pcm):
        if self.done.is_set() or self.released.is_set():
            return
        now = self.last_frame = clock()
        if pcm and len(pcm) % 2 == 0:
            level = audioop.rms(pcm, 2)
            self.level = min(1., level/3000.)
            if level > 150:
                if now-self.last_voice > .36:
                    self.onset = now
                    self.epoch += 1
                    self.boundary = self.epoch, self.captured_samples
                    self.wake.set()
                self.last_voice = now
            self.captured_samples += len(pcm)//2
        self.frames.put(pcm)

    def release(self):
        with self.capture_lock:
            if not self.released.is_set():
                self._stop_time = clock()
                self.released.set()
                self.intent.set()
                self.wake.set()

    def cancel(self, reason=''):
        if not self.done.is_set():
            self.message = reason
            self.outcome = 'error' if reason else 'idle'
            self._end()

    def _end(self):
        self.done.set()
        self.seen_scene.set()
        self.intent.set()
        self.released.set()
        self.frames.discard()
        self.wake.set()

    def focused(self):
        return self.transitioning or self.window.valid()

    def _watch(self):
        while not self.done.wait(.018):
            now = clock()
            if not self.focused():
                self.cancel()
            elif now-self.start_time > 180:
                self.cancel('Сеанс завершён')
            elif self._stop_time and now-self._stop_time > 30:
                self.cancel('Время ожидания истекло')
            elif not self.released.is_set() and now-self.last_frame > 2.5:
                self.frames.fail('device')

    def _publish(self, transcript, sealed, epoch, formed=None, *, refinement=None, padding=()):
        primary = transcript
        conflict = False
        if refinement is not None:
            if not sealed:
                raise ValueError('A live hypothesis cannot use final audio')
            transcript, conflict = reconcile(primary, refinement)
            formed = len(automatic_text(transcript))
        words = automatic_text(transcript)
        revised = transcript != primary
        quoted = quotation(primary) or quotation(refinement or '')
        if not words or self.done.is_set():
            return
        old = self.speech
        # A partial word can grow into an ordinary word during speech.
        # The flush itself, however, cannot erase the last live veto and
        # acquire permission. Include the drain of already captured PCM.
        lost = (conflict or any(lost_constraint(text, primary) for text in padding)
                or old.turn == self.turn and (old.lost_guard or (
                    (sealed or self.released.is_set()) and not old.sealed
                    and lost_constraint(old.words, primary))))
        # A bidirectional rewrite must not drop an attribution present in
        # another complete interpretation of these exact samples. No short
        # partials, report callback or previous utterance enter this pair.
        alternate = ''
        if refinement is not None and not lost:
            other = automatic_text(primary if revised else refinement)
            if normalized(other) != normalized(words):
                alternate = other
        # A decoder may supply only a terminal question mark on flush.
        # Preserve its revision and the full vetoes. Distinguish this case
        # from a changed word for the non-actuating reader alone.
        punctuation = (sealed and revised and not (lost or quoted or alternate)
                       and '?' not in primary and words == automatic_text(primary).removesuffix('.')+'?')
        update = Speech(old.revision, words, sealed, epoch, quoted, self.turn, formed,
                        lost, revised, alternate, punctuation, old.chain)
        if update == old:
            return
        # Record discontinuities at the producer. The inference thread
        # can skip multiple revisions while the user corrects a prefix
        # and returns to the original words. Pure extensions can coalesce.
        if (old.words and not update.same_input(old)
                and (old.sealed or old.epoch != epoch or old.turn != self.turn
                     or old.quoted != quoted or old.lost_guard != lost
                     or not words.startswith(old.words)
                     or words != old.words and (freeze(old.words) or '?' in old.words))):
            update = replace(update, chain=old.chain+1)
        if not update.same_input(old):
            update = replace(update, revision=old.revision+1)
        with self._publication:
            self.speech = update
        if (old.epoch, old.turn, old.chain) != (epoch, self.turn, self.speech.chain):
            self.tabs.offer('')
        self._offer_tabs(self.speech)
        self.intent.set()
        self.report('speech', (words, sealed))
        self.wake.set()

    def _offer_tabs(self, speech):
        words = speech.words
        # A new acoustic epoch, an interruption or indirect speech cannot
        # extend target evidence established by the previous request.
        self.tabs.offer('' if speech.lost_guard or speech.quoted or '?' in words or presentation(words)
                        or freeze(words) else words)

    def _behind(self):
        # Count even the frame inside the synchronous recognizer. One
        # streaming window can normally arrive during a decoder call.
        # This is only a scheduling signal, independent of packet expiry.
        return self.captured_samples - self._decoded_samples > 4*FRAME_SAMPLES

    def _listen(self):
        prefix, active, quiet, samples, stamp = '', False, 0, 0, -1
        edge = consumed = 0
        with self.worker.decoding(self.done, self.report) as fresh:
            decoder = fresh()
            def recognized(text, sealed):
                # Speech on either side of an interruption can belong to
                # one decoder. Tokens stamped before the new sound must
                # never acquire its permission, even on an acoustic flush.
                lexical = getattr(decoder, 'lexical_samples', None)
                epoch = stamp if lexical is None or lexical > edge else -1
                boundary = getattr(decoder, 'complete_chars', None)
                formed = None if boundary is None else len(automatic_text(prefix+' '+text[:boundary]))
                alternative = getattr(decoder,'refinement',None) if sealed and not prefix else None
                padding = getattr(decoder,'padding_text',()) if sealed and not prefix else ()
                self._publish(prefix+' '+text, sealed, epoch, formed, refinement=alternative, padding=padding)
            while not self.done.is_set():
                try:
                    _, pcm = self.frames.get(timeout=.012)
                except Empty:
                    if self.done.is_set():
                        return
                    if not self.released.is_set() or not self.frames.empty():
                        continue
                    pcm = None
                if pcm:
                    position = consumed
                    consumed += len(pcm)//2
                    samples += len(pcm)
                    if audioop.rms(pcm, 2) > 150:
                        if not active and prefix and self.checkpoint == self.speech:
                            # Only retire a sentence whose work completed before
                            # the next onset. Overlapping repairs keep the whole
                            # transcript. Keep navigational memory in either case.
                            prefix = ''
                            self.turn += 1
                        # Never let a slow decoder carry a previous final
                        # across a new acoustic onset at the capture boundary.
                        generation, onset = self.boundary
                        incoming = generation if position >= onset else -1
                        if incoming != stamp:
                            edge = (samples-len(pcm))//2
                            stamp = incoming
                        active, quiet = True, 0
                    elif active:
                        quiet += len(pcm)
                    text = decoder.feed(pcm)
                    if active and text:
                        recognized(text, False)
                    delayed = self._behind()
                    self._decoded_samples = consumed
                    if delayed and not self._behind():
                        # The newest speech may have arrived while the other
                        # workers were yielding, even without a text change.
                        self.intent.set()
                        self.wake.set()
                    if quiet < 540*32 and samples < 32000*30:
                        continue
                # Only a final release can request the extra right context.
                # An intra-stream change of acoustic authority must first be
                # attributable to a real lexical frame beyond the new onset.
                finish = getattr(decoder, 'finish_window', None)
                if (pcm is None and active and quiet < 160*32 and not prefix
                        and (not edge or stamp == 1)
                        and (getattr(decoder, 'lexical_samples', None) or 0) > edge
                        and self.epoch == stamp and finish is not None):
                    final = finish()
                else:
                    final = decoder.feed(None)
                if active and final:
                    recognized(final, True)
                    prefix = (prefix+' '+final).strip()
                if pcm is None:
                    self.flushed.set()
                    self.intent.set()
                    self.wake.set()
                    return
                decoder = fresh()
                active, quiet, samples, stamp, edge = False, 0, 0, -1, 0

    def _observe(self):
        comtypes.CoInitializeEx(0)
        access = None
        try:
            try:
                access = Access()
                access.cancelled = self.done.is_set
                self._apartment(access)
            except InterruptedError:
                self.cancel()
            except Refused as exc:
                self.cancel(str(exc))
            except Exception as exc:
                self.report('fault', ('observation', type(exc).__name__))
                self.cancel('Окно не отвечает')
        finally:
            # Drop the original page providers in their observing apartment.
            if getattr(access, 'view_watch', None) is not None:
                access.view_watch.invalidate()
            if access is not None:
                access.review_watch = None
                access.list_ticket = None
            access = None
            comtypes.CoUninitialize()

    def _prepare(self):
        # This worker exists only inside an active gesture. Warm the catalog
        # on the initial surface, then the open-set page candidates. Never
        # give a vector or a cached prompt permission to dispatch.
        while not self.done.is_set() and not self.released.is_set():
            if self.seen_scene.wait(.1):
                break
        visited = set()
        while not self.done.is_set() and not self.released.is_set():
            scene = self.scene
            if (self._behind() or not scene or scene.private or scene.incomplete or scene.surface in visited
                    or not scene.tabs and not scene.documents):
                self.done.wait(.09)
                continue
            def current():
                return (not self.done.is_set() and not self.released.is_set() and not self._behind()
                        and self.focused()
                        and not self.scene.private and not self.scene.incomplete
                        and self.scene.surface == scene.surface)
            try:
                engine, retrieval = self.intelligence()
                if not current():
                    continue
                if not visited and not self.speech.words and scene.tabs:
                    engine.prepare(prefix(scene, self.memory), current)
                if current():
                    self.evidence.prepare(scene, retrieval, current)
            except Exception as e:
                self.report('preparation', type(e).__name__)
                return
            visited.add(scene.surface)
            if len(visited) >= 8:
                return

    def _rank(self):
        last = None
        while not self.done.is_set() and not self.released.is_set():
            scene = self.scene
            items = scene.tabs if scene else ()
            key = (scene.window, items) if items and not scene.private and not scene.incomplete else None
            if self._behind():
                last = None
                self.done.wait(.04)
                continue
            if not key or key == last:
                last = key
                self.done.wait(.055)
                continue
            last = key
            def current():
                nonlocal last
                if self._behind():
                    # Permit rebuilding on the same surface when caught up.
                    last = None
                    return False
                live = self.scene
                return (not self.done.is_set() and not self.released.is_set()
                        and not live.private and not live.incomplete
                        and (live.window, live.tabs) == key)
            try:
                _, retrieval = self.intelligence()
                # The previous worker retires its scores on a surface change.
                # Replay only current speech against the new set of candidates.
                self._offer_tabs(self.speech)
                self.tabs.run(scene, retrieval, current, self.wake.set)
            except Exception as exc:
                self.report('ranking', type(exc).__name__)

    def _begin_scope(self, scene):
        """Bind active speech and retained history before publishing the first view."""
        if not scene.window.browser:
            return
        selected = scene.selected
        doc = scene.documents[0].uid if scene.documents else None
        if self.memory.window:
            previous = self.memory.page
            if (previous and selected and selected.uid == previous[0]
                    and (not previous[1] or doc != previous[1] or not self.memory.document(scene))):
                # The browser can publish a previously hidden tree after
                # an apparently successful arrival. Forget instructions,
                # never the exclusion attached to this same selected tab.
                self.memory = Memory(departed=self.memory.departed, framed=self.memory.framed,
                                     sources=self.memory.sources)
            elif not previous or not selected or selected.uid != previous[0]:
                # Another tab or a new document in the same HWND is a new
                # task. Do not apply a relative continuation to it.
                self.memory = Memory()
        if selected:
            self.anchor = (scene.window, selected.uid, self.memory.document(scene))

    def _apartment(self, access):
        misses = 0
        access.review_watch = None
        access.list_ticket = None
        while not self.done.is_set():
            try:
                work, reply = self.jobs.get(timeout=.025 if not self.scene else .16)
            except Empty:
                if self.done.is_set():
                    return
                if self.opaque:
                    continue
                try:
                    # A concurrent full read may supply the initial view of
                    # one pending tab action. Never share provider references
                    # across threads or reuse a read from before the decision.
                    self._read_ticket = None
                    ticket = self._checking_tab
                    scene = access.snapshot(self.window)
                    if self.done.is_set():
                        return
                    watch = access.review_watch
                    if watch is not None:
                        watch.observe(access, scene)
                        if watch.revoked.is_set():
                            access.review_watch = None
                        del watch
                    if access.list_ticket is not None:
                        proof, list_current = access.list_ticket
                        proof.observe(access, scene, list_current)
                        del proof, list_current
                    # The normal, active-session UIA observation can catch
                    # a text node edit even when no WinEvent signals it.
                    reading = self.intermediate
                    if reading is not None:
                        item = self._answer_item(scene, reading.answer)
                        if self.visible_source is not None:
                            confirm_view(access, scene, item)
                    if self.scene is None:
                        # Do this before _begin_scope can clear old history.
                        # An ambiguous arrival can never take the initial-read path.
                        if self.memory == Memory() and self.before_answer:
                            view = shared_view(scene)
                            if view:
                                access.view_watch = ViewWatch(access, view)
                                self.initial_view = view
                        self._begin_scope(scene)
                    self.scene = scene
                    self._read_ticket = ticket
                    self.seen_scene.set()
                    self.wake.set()
                    misses = 0
                except (Refused, InterruptedError):
                    raise
                except Exception:
                    if access.list_ticket is not None:
                        access.list_ticket[0].invalidate()
                        raise Changed() from None
                    if access.review_watch is not None:
                        access.review_watch.revoked.set()
                        access.review_watch = None
                    if getattr(access, 'view_watch', None) is not None:
                        access.view_watch.invalidate()
                        if self.intermediate is not None:
                            raise Changed() from None
                    misses += 1
                    if misses >= 3:
                        raise Refused('Окно не отвечает') from None
                continue
            try:
                if self.done.is_set():
                    return
                result = work(access)
                if self.done.is_set():
                    return
                self.scene = result.scene
                self.window = result.scene.window
                self.opaque = not self.scene.items and not self.scene.title
                reply.put(result)
            except InterruptedError:
                reply.put(None)
            except TabAnnotationChanged:
                reply.put(TabAnnotationChanged())
            except FocusLost as exc:
                # Foreground loss is terminal even when it lasts less than
                # one watchdog tick. A preview must not retry on refocus.
                self.cancel(str(exc))
                reply.put(None)
                return
            except Refused as e:
                reply.put(Refused(str(e)))
            except Exception as e:
                self.report('fault', ('execute', type(e).__name__))
                reply.put(Refused('Не удалось проверить результат'))
            finally:
                self._read_ticket = None
                self.transitioning = False

    def _approve(self, action, current):
        answers = Queue()
        if action.op in WINDOW_STATES:
            if action.window != self.window or action.item is not None:
                raise Changed()
            description = {'minimize':'Свернуть только это окно',
                           'restore':'Вернуть обычный размер этого окна',
                           'maximize':'Развернуть только это окно'}[action.op]
        else:
            if not action.item or not action.item.complete_name:
                raise Refused('Не могу проверить подпись целиком')
            text = {'invoke': 'Нажать', 'toggle': 'Включить' if action.value == '1' else 'Выключить',
                    'choose': 'Выбрать', 'pick': 'Щёлкнуть для выбора',
                    'expand': 'Раскрыть', 'collapse': 'Свернуть раздел'}[action.op]
            description = f'{text} «{action.item.name}»'
        if action.op == 'pick':
            description += '. Элемент может открыться'
        if action.list_step and action.op == 'invoke':
            description += ' и проверить появление списка'
        self.prompt = (self.window.app, description, answers.put)
        try:
            deadline = clock()+11
            while current() and clock() < deadline:
                try:
                    return answers.get(timeout=.03) and current()
                except Empty:
                    pass
            return False
        finally:
            self.prompt = None

    def _apply(self, action, before, current):
        # All paths, including early navigation and passive reads, must pass
        # this last speech-only veto before a prompt or a native request.
        bound = self.speech
        def exact():
            return current() and bound.same_input(self.speech)
        if not exact() or not bound.words or bound.lost_guard:
            raise InterruptedError
        if (before.window.browser and action.op == 'tab' and not action.value
                and action.item and not action.item.selected):
            self._checking_tab = object()
        try:
            return self._checked_action(action, before, bound, exact)
        finally:
            self._checking_tab = None

    def _checked_action(self, action, before, bound, exact):
        # A visible factual answer is not a request to operate Windows.
        # The executor independently rejects any movement, including a
        # passage that has gone off screen since the original observation.
        passive = action.op == 'inspect' and action.value == 'visible-only'
        conflict = inquiry_conflict if passive else attribution_conflict
        check = self.checked_attribution
        if not check or not check[0].same_input(bound) or check[2] != passive:
            engine, _ = self.intelligence()
            denied = True
            for words in (bound.words, bound.alternate):
                if not words:
                    continue
                if not exact():
                    raise InterruptedError
                denied = conflict(engine, words, exact)
                if not exact():
                    raise InterruptedError
                if not passive and not denied:
                    denied = withdrawal_conflict(engine, words, exact)
                    if not exact():
                        raise InterruptedError
                if denied:
                    break
            check = self.checked_attribution = bound, denied, passive
        if not exact():
            raise InterruptedError
        if check[1]:
            raise Refused('Уточни вопрос' if passive else 'Уточни, нужно ли выполнить действие')
        # A general lookup may have been authorized to reveal a passage.
        # Once the selected text is in view, discard that authority. Do
        # this after the original attribution and withdrawal checks, so
        # narrowing the tool cannot switch which speech vetoes apply.
        item = action.item
        if (action.op in ('inspect', 'reveal') and before.window.browser
                and item and item.visible and item.role == 'Text' and item in before.body):
            action = replace(action, op='inspect', value='visible-only')
        return self._dispatch(action, before, exact)

    def _dispatch(self, action, before, current):
        if action.list_step:
            if self._list_observer is None:
                raise Refused('Не могу проверить выбор из этого списка')
            from desk_reveal import RevealWatch
            if self._list_observer is not RevealWatch:
                raise Changed()
        if (action.op in SCROLL and not action.value
                and self.checked_strip == (self.speech.identity, before.window, before.tabs)):
            action = replace(action,value='source-check')
        if action.review:
            revoked = Event()
            def valid():
                return current() and not revoked.is_set()
            def inspect(access):
                guard(valid, before.window)
                now = access.snapshot(before.window)
                if action.op in WINDOW_STATES:
                    from desk_review import SizeWatch
                    access.review_watch = SizeWatch(access, before, now, action, revoked)
                else:
                    access.review_watch = ReviewWatch(access, before, now, action, revoked)
                pending = getattr(access, 'list_ticket', None)
                if isinstance(pending, tuple):
                    if not action.list_step or action.op != 'choose' or not pending[1]():
                        raise Changed()
                    pending[0].verify_choice(access, now, access.review_watch, valid)
                elif action.list_step:
                    if action.op != 'invoke':
                        raise Changed()
                    # The review event expires after this step. Keep only the
                    # original speech and session predicate through the gap.
                    access.list_ticket = self._list_observer(access, access.review_watch, valid), current
                guard(valid, now.window)
                return Result(now, changed=False)
            try:
                self._submit(inspect, current)
                if not valid() or not self._approve(action, valid):
                    if not current():
                        raise InterruptedError
                    if revoked.is_set():
                        raise Changed()
                    raise Refused('Действие отменено')
                return self._issue(action, before, current, revoked)
            finally:
                revoked.set()
        return self._issue(action, before, current)

    def _issue(self, action, before, current, review=None):
        if action.review != (review is not None):
            raise Changed()
        dispatched = Event()
        def issued():
            # The observer can itself delay or revoke a pending dispatch.
            self.report('sent', action.op)
        def attempting():
            dispatched.set()
            self.sent += 1
        def work(access):
            prepared = None
            extra = {}
            if review is not None:
                watch = access.review_watch
                access.review_watch = None
                if (review.is_set() or watch is None or watch.revoked is not review
                        or watch.action is not action):
                    raise Changed()
                extra['review_watch'] = watch
            if self._checking_tab is not None and self._read_ticket is self._checking_tab:
                prepared = self.scene
            exact = action.list_step or action.op in ('pick','expand','collapse',*WINDOW_STATES)
            keep_list = False
            try:
                result = execute(access, before, action, current, lambda: not self.done.is_set(),
                                 approved=action if exact else review is not None,
                                 transition=lambda v: setattr(self, 'transitioning', v),
                                 issued=issued, attempting=attempting, prepared=prepared, **extra)
                keep_list = (action.list_step and action.op == 'invoke' and result.verified
                             and result.changed and bool(result.disclosed) and current())
                return result
            finally:
                if action.list_step and not keep_list and access.list_ticket is not None:
                    access.list_ticket[0].invalidate()
                    access.list_ticket = None
        return self._submit(work, current, dispatched)

    def _submit(self, work, current, dispatched=None):
        if not current():
            raise InterruptedError
        reply = ObservationReply()
        self.jobs.put((work, reply))
        while not self.done.is_set():
            try:
                result = reply.get(timeout=.025)
            except Empty:
                # This is the waiting caller, never the observing apartment.
                # Do not overlap the native preflight, or a verified no-op.
                if dispatched is not None and dispatched.is_set() and self._on_attempt:
                    check, self._on_attempt = self._on_attempt, None
                    check(lambda: not reply.failed.is_set() and current())
                continue
            if dispatched is not None and dispatched.is_set() and (result is None or isinstance(result, Refused)):
                # A previous no-op can have a verified result without a send.
                # Only this particular dispatch matters for replay safety.
                self.cancel(str(result) if result else 'Не удалось проверить результат')
                raise InterruptedError
            if result is None:
                raise InterruptedError
            if isinstance(result, Refused):
                raise result
            return result
        raise InterruptedError

    def _offer_draft(self, proposal):
        """Publish only against the exact live ASR revision, including a flush."""
        source = proposal.source
        with self._publication:
            if (self.done.is_set() or source.epoch != self.epoch or source.lost_guard
                    or (self.released.is_set() and not source.sealed)
                    or not source.same_input(self.speech)):
                return False
            self.draft = proposal
        self.wake.set()
        return True

    def _infer(self):
        """One producer. An incomplete JSON stream can never block observation."""
        previous = context = seen = segment = None
        history = (Order(self.memory.last),) if self.memory.last else ()
        while not self.done.is_set():
            self.intent.wait(.04)
            self.intent.clear()
            speech = self.speech
            key = speech.key
            identity = speech.identity
            # Draining the recognizer may still publish interim text.
            # It cannot dispatch after release. Leave the inference lease
            # free for the full reading and retire any partial witness.
            if not speech.sealed and self.released.is_set():
                previous = None
                if not (self.draft and self.draft.complete and self.draft.source.same_input(speech)):
                    seen = None
                continue
            if (self.done.is_set() or self._behind() or not self.scene or not speech.words or speech.lost_guard
                    or identity == seen or speech.epoch != self.epoch
                    or not speech.sealed and (speech.formed == 0 or len(speech.words) < 5)):
                continue
            if segment != speech.turn:
                # The speech projection always describes the entire turn, from
                # its original scope. Ground each step on the post-action scene.
                context = context_for(self.scene)
                location = 'tab' if self.memory.tabs else 'window' if self.memory.previous else 'none'
                segment = speech.turn
                turn_start = self.count
                history = (Order(self.memory.last),) if self.memory.last else ()
                previous = None
            elif (speech.sealed and self.released.is_set() and previous
                    and speech.revision != previous.source.revision+1):
                # The final text can overtake intervening drain updates
                # before this worker wakes. Never bridge a skipped revision.
                previous = None
            seen = identity
            # A normalized key is useful for ranking, but does not detect
            # skipped corrections or prove that a prompt was byte-identical.
            finished = self.draft and self.draft.finish_identical(speech)
            if finished:
                previous = None
                self._offer_draft(finished)
                continue
            if previous and (previous.source.key == key or previous.source.chain != speech.chain):
                previous = None

            def compatible():
                fresh = self.speech
                return (not self.done.is_set() and not self._behind()
                        and (speech.sealed or not self.released.is_set())
                        and not fresh.lost_guard and speech.epoch == self.epoch
                        and speech.turn == fresh.turn and speech.chain == fresh.chain and
                        (speech.same_input(fresh) or (
                            not fresh.sealed and not speech.sealed
                            and fresh.quoted == speech.quoted
                            and fresh.words.startswith(speech.words)
                            and 0 < len(fresh.words)-len(speech.words) < 48
                            and not freeze(fresh.words[len(speech.words):]))))

            streamed = None

            def useful():
                # If a replacement arrived between the first complete tool
                # and the decoder's closing tokens, yield immediately.
                latest = self.speech
                if not compatible():
                    return False
                if latest.key == key:
                    return True
                # The first response to an older transcript may still
                # corroborate the current one. Once we have that witness,
                # do not spend a third prefill on an obsolete revision.
                if (previous and self.count == turn_start and previous.orders
                        and (previous.orders[0].op in EARLY
                             or previous.orders[0].op == 'tab' and self.scene
                             and self.tabs.match(self.scene, previous.source.words, latest.words))
                        and previous.source.epoch == latest.epoch
                        and previous.source.turn == latest.turn
                        and not previous.source.sealed and not previous.source.quoted
                        and not any(op.op in ('stop', 'wait') for op in previous.orders)
                        and extension(previous.source.words, latest.words)
                        and not freeze(previous.source.words)):
                    return False
                # When the recognizer has closed a phrase, or is catching up
                # with a quiet input packet, spend prefill on that revision.
                # This scheduling hint cannot authorize an effect.
                if (latest.formed and (latest.words.endswith(('.', '!', '?'))
                                      or self.level <= .05 and latest.formed != speech.formed)):
                    return False
                return not (streamed and len(streamed.orders) > self.count-turn_start)

            def publish(orders, complete=False, *, denied=False):
                nonlocal streamed
                if useful():
                    # A compatible extension can corroborate an operation.
                    # Keep its older witness on this producer alone. It must
                    # not become the current plan or wake the decision worker.
                    streamed = Proposal(speech, orders, previous, complete, denied)
                    self._offer_draft(streamed)
                    # The grammar already determines an entire tool name.
                    # If the user has said more, spend the next token budget
                    # on the new speech instead of decoding this old tail.
                    if (not complete and self.speech.key != key
                            and len(orders) > self.count - turn_start):
                        raise InterruptedError

            veto = False
            try:
                engine, retrieval = self.intelligence()
                if not useful():
                    raise InterruptedError
                # Check the whole revision before even a partial proposal can
                # become a witness. Never transfer this result to a longer text.
                veto = retrieval is not None and indirect(retrieval, speech.words)
                if retrieval is not None and not veto and speech.alternate:
                    if not useful():
                        raise InterruptedError
                    veto = indirect(retrieval, speech.alternate)
                if veto:
                    previous = None
                    commands = ()
                else:
                    if not useful():
                        raise InterruptedError
                    commands = plan(engine, speech.words, history, useful, publish,
                                    context=context, location=location)
            except InterruptedError:
                if not compatible():
                    previous = None
                elif streamed:
                    previous = agreement(streamed)
                seen = None
                continue
            except (ValueError, KeyError):
                commands = ()
            if useful():
                if speech.same_input(self.speech):
                    self.report('plan', tuple(map(str, commands)))
                publish(commands, True, denied=veto)
                previous = None if veto else agreement(Proposal(speech, commands, previous))
            if speech.same_input(self.speech) and not (self.draft and self.draft.complete
                                                       and self.draft.source.same_input(speech)):
                # The last token can arrive while a decoder call is late.
                # Catch-up need not change the transcript, so allow a retry.
                seen = None
                previous = None

    def _remember(self, before, order, result, action, bound=None):
        view_read = action.visible_source is not None and action.op == 'inspect'
        if not view_read:
            self.memory.remember(before, order, result, action)
        self.visible_source = action.visible_source if view_read else None
        self.initial_view = None
        self.feedback = feedback(action, result)
        scene = result.scene
        self.anchor = None
        self.arrival = None
        self.answer = None
        if action.op in ('inspect', 'reveal') and result.detail:
            self.answer = (scene.surface, action.item.uid, action.item.role, evidence_set(scene),
                           bound or self.speech)
        if scene.window.browser and scene.selected:
            if view_read:
                # Read only. Never store this ambiguous title as a confirmed
                # visit, an operand for a repeat, or an earlier destination.
                self.anchor = scene.window, scene.selected.uid, scene.documents[0].uid
                return
            # A selected tab can briefly expose the departing page.
            doc = self.memory.document(scene)
            self.anchor = (scene.window, scene.selected.uid, doc)
            if (doc and action.op == 'tab' and order.op in POSITION and result.verified and result.changed
                    and action.item and scene.selected.uid == action.item.uid):
                # Only retain the destination within the current gesture.
                try:
                    initial = strip_signature(before)
                    self._same_neighbours(initial, scene, action.item)
                    evidence = evidence_set(scene)
                    ids = [row[0] for row in evidence]
                    if evidence and all(ids) and len(ids) == len(set(ids)) and all(row[3] for row in evidence):
                        named = None
                        if order.op == 'tab':
                            # The first verified frame has to establish the
                            # original name and content together. No inference
                            # can recover a missing arrival observation.
                            if not bound or not bound.sealed or strip_signature(scene) != initial:
                                return
                            named = bound, self._named_source(scene)
                        self.arrival = evidence, named
                except Refused:
                    pass

    @staticmethod
    def _same_neighbours(initial, scene, target):
        live = strip_signature(scene)
        expected = tuple((uid, scene.selected.name if uid == target.uid else label)
                         for uid, label in initial[1])
        if scene.selected.uid != target.uid or live != (initial[0], expected):
            raise Changed()

    @staticmethod
    def _named_source(scene):
        """Only factor out a single synchronized change of the document caption."""
        selected = scene.selected
        if (scene.private or scene.incomplete or not selected or len(scene.documents) != 1
                or not scene.window.browser):
            raise Changed()
        doc = scene.documents[0]
        frame = caption_frame(selected.name, doc.name)
        if (not doc.uid or not doc.name or not doc.complete_name or scene.title.count(doc.name) != 1
                or not selected.complete_name or not frame):
            raise Changed()
        body = scene.body
        if not body or not all(i.uid and i.complete_name for i in body):
            raise Changed()
        identities = {i.uid for i in (*scene.tabs, doc, *body)}
        if (scene.duplicates.intersection(identities) or scene.items[0].uid in scene.duplicates
                or len(identities) != len(scene.tabs)+1+len(body)
                or sum(i.uid in identities for i in scene.items) != len(identities)):
            raise Changed()
        # A navigation can reuse document IDs and identical page text.
        # Keep all other observable state, including browser controls,
        # off-screen alternatives, geometry and viewport.
        rows = tuple(replace(i, name='') if i is selected or i is doc else i
                     for i in scene.items)
        return doc.name, (scene.title.partition(doc.name)[::2], frame, rows)

    @staticmethod
    def _mirrored_frame(first, latest, scene):
        """A top-level browser pane can echo the entire native title."""
        old, (shell, label, rows) = first
        new, (native, current, fresh) = latest
        if (not rows or not fresh or old == new or shell != native or rows[1:] != fresh[1:]
                or not scene.selected or len(scene.documents) != 1):
            return False
        pane = rows[0]
        if (pane.role != 'Pane' or not pane.visible or not pane.complete_name
                or not scene.unique(pane.uid) or pane.name != old.join(shell)
                or fresh[0] != replace(pane, name=new.join(shell))
                or not pane.contains(scene.documents[0].center)
                or not pane.contains(scene.selected.center)):
            return False
        # A plain tab may acquire a quoted annotation as the active
        # provider settles. Never drop or replace an earlier annotation.
        return label == current or (label == ('', '') and bool(current[0] and current[1]))

    def _pin_visit(self, settled, latest, current):
        if not current():
            raise InterruptedError
        self._scope(latest)
        if (latest.private or latest.incomplete or latest.window != settled.window
                or latest.duplicates != settled.duplicates
                or latest.title != settled.title or latest.items != settled.items):
            raise Changed()

    def _confirm_remaining(self, scene, bound, context, current):
        """A speech refinement can only retain an already authorized suffix.

        A new caption needs fresh speech checks on both complete readings,
        as well as the two catalog checks and the exact operand comparison.
        No use of title or document data when validating the plan.
        """
        if (not bound.alternate or not bound.sealed or bound.lost_guard or bound.quoted
                or freeze(bound.words) or freeze(bound.alternate)):
            raise Changed()
        self._pin_visit(scene, self.scene, current)
        engine, _ = self.intelligence()
        for index, text in enumerate((bound.words, bound.alternate)):
            if not index and context.primary_checked:
                # This same invocation just corroborated this exact plan.
                continue
            if presentation(text) and (reported(engine, text, current) if index
                                       else self._reported(engine, bound, current)):
                raise Changed()
            if not corroborate(engine, text, context.requested, current):
                raise Changed()
            self._pin_visit(scene, self.scene, current)
        return context.origin

    def _refresh_ordered_tabs(self, engine, proposed, catalog, arrival, scene, commands,
                              index, bound, memory, current):
        """A verified selection can expose a newly settled page name.

        Recompute all operands from the original point of view. The only
        candidate allowed a new name is the one we just reached. Nothing
        can change between that receipt and the fresh proposal.
        """
        if (arrival is None or not index or commands[index-1].op != 'tab'
                or not bound.words or not bound.sealed or bound.quoted or freeze(bound.words)
                or not scene.selected or not scene.documents
                or not self.memory.document(scene)
                or self.anchor != (scene.window, scene.selected.uid, scene.documents[0].uid)
                or proposed.signature != strip_signature(catalog)):
            raise Changed()
        self._pin_visit(arrival, scene, current)
        previous = next((uid for at, _, uid in proposed.moves if at == index-1), None)
        if previous != scene.selected.uid or not catalog.unique(previous):
            raise Changed()
        self._same_neighbours(proposed.signature, scene, scene.selected)
        self._named_source(scene)
        fresh = replace(catalog, items=tuple(
            replace(row, name=scene.selected.name) if row.uid == previous else row
            for row in catalog.items))
        if strip_signature(fresh) != strip_signature(scene):
            raise Changed()
        for words in (bound.words, bound.alternate):
            if not words:
                continue
            self._pin_visit(arrival, self.scene, current)
            choice = bind_tabs(engine, current, words, commands, fresh, memory)
            if not choice or choice.moves != proposed.moves:
                raise Changed()
        self._pin_visit(arrival, self.scene, current)
        return choice, fresh

    def _visit_strip(self, first_tab, scene, commands, completed, bound, interrupted, current, memory,
                     previous=None):
        """A newly selected page can retitle itself when it becomes visible."""
        origin, target, request = first_tab
        initial = strip_signature(origin)
        live = strip_signature(scene)
        if initial == live:
            return live, False
        named = commands[0].op == 'tab'
        if (len(commands) != 2 or commands[0] != completed[0] or commands[0].op not in POSITION
                or not (commands[1].op in SCROLL or named and commands[1].op in ('read', 'find'))
                or interrupted or bound.quoted or freeze(bound.words)
                or request.epoch != bound.epoch or request.turn != bound.turn
                or not bound.words.startswith(request.words)
                or not self.arrival or not self.anchor or not self.anchor[2]
                or not scene.window.browser or scene.window != origin.window
                or not scene.documents or scene.selected.uid != target.uid):
            raise Changed()
        doc = scene.documents[0]
        if (self.anchor != (scene.window, target.uid, doc.uid) or doc.uid in self.memory.departed
                or not doc.name or not doc.complete_name or doc.name not in scene.title
                or not caption_frame(scene.selected.name, doc.name) or self.arrival[0] != evidence_set(scene)):
            raise Changed()
        self._same_neighbours(initial, scene, target)
        if named:
            receipt = self.arrival[1]
            if (memory is None or not receipt or not request.same_input(bound)
                    or not receipt[0].same_input(bound)):
                raise Changed()
            old_name, original = receipt[1]
            new_name, fresh = self._named_source(scene)
            if (old_name == new_name
                    or original != fresh and not self._mirrored_frame(receipt[1], (new_name, fresh), scene)
                    or previous is not None and self._named_source(previous) != receipt[1]):
                raise Changed()
            # Recreate the first decision with every current title, but
            # preserve the original active marker and history. Our own
            # selection cannot count as evidence for choosing this tab.
            catalog = replace(origin, items=tuple(
                replace(i, name=scene.selected.name) if i == target else i for i in origin.items))
            if strip_signature(catalog) != live:
                raise Changed()
            self._pin_visit(scene, self.scene, current)
            if isinstance(memory, VisitContext):
                memory = self._confirm_remaining(scene, bound, memory, current)
            engine, retrieval = self.intelligence()
            choice = ground(engine, self.evidence.for_request(retrieval), current, bound.words,
                            commands[0], catalog, memory, commands=commands)
            self._pin_visit(scene, self.scene, current)
            if choice != Action('tab', replace(target, name=scene.selected.name)):
                raise Changed()
            # The reverse vote must also use the pre-visit active marker.
            # Our own success cannot turn a new title into a better match.
            self._confirm_visit(bound, catalog, choice.item, current, memory)
            self._pin_visit(scene, self.scene, current)
        return live, True

    def _answer_item(self, scene, answer):
        surface, uid, role, candidates, _ = answer
        self._scope(scene)
        item = scene.by_id(uid)
        if (scene.surface != surface or not item or not item.visible
                or item.role != role or item.name != self.detail or evidence_set(scene) != candidates):
            raise Changed()
        require_evidence(scene, item)
        return item

    def _verify_answer(self, bound, *, arm=True):
        # A hold can keep a previously verified result pending for seconds.
        # Re-read it on the owning apartment before handing it to the UI.
        answer = self.answer
        surface, _, _, _, request = answer
        if not request.same_input(bound):
            raise Changed()
        def current():
            return (not self.done.is_set() and self.speech == bound
                    and self.epoch == bound.epoch and self.flushed.is_set())
        def check(access):
            guard(current, surface[0])
            scene = access.snapshot(surface[0])
            item = self._answer_item(scene, answer)
            access.require_document(scene, item)
            if self.visible_source is not None:
                if self.visible_source != item:
                    raise Changed()
                confirm_view(access, scene, item)
            guard(current, scene.window)
            return Result(scene, changed=False)
        if arm and self.before_answer:
            self.before_answer(self)
        self._submit(check, current)
        if not current():
            raise InterruptedError

    def _wait_display(self, transfer, event):
        while not event.wait(.02):
            if self.done.is_set() or self.intermediate is not transfer:
                raise InterruptedError

    def _read_before_leaving(self, bound, current):
        # While listening, keep the overlay available for live speech.
        # No next operation may overtake an undelivered answer.
        if not self.before_answer or not self.detail:
            raise Refused('Не удалось показать ответ')
        while not self.flushed.wait(.02):
            if self.done.is_set() or self.speech != bound or self.epoch != bound.epoch:
                raise InterruptedError
        if not current():
            raise InterruptedError
        try:
            self._verify_answer(bound)
            transfer = self.intermediate = Reading(self.answer)
            self._wait_display(transfer, transfer.read)
            if not current():
                raise InterruptedError
            # Keep the original subscription active through a second
            # evidence check. The GUI hides the text before acknowledging.
            self._verify_answer(bound, arm=False)
            transfer.verified.set()
            self._wait_display(transfer, transfer.hidden)
            if not current():
                raise InterruptedError
            self.answer = None
            self.detail = ''
        except InterruptedError:
            # The sealed capture is immutable. A dispatch interruption
            # here must never retry the display or the following effect.
            self.cancel()
            raise

    def _scope(self, scene):
        """A focus check alone cannot detect another tab in the same window."""
        if self.anchor:
            window, selected, doc = self.anchor
            if (scene.window != window or not scene.selected or scene.selected.uid != selected
                    or not scene.unique(selected)
                    or doc and (not scene.documents or scene.documents[0].uid != doc
                                or not scene.unique(doc))):
                raise Changed()

    def _document(self, scene, valid, *, wait):
        """Do not act on the departing tab's still-visible document."""
        if not scene.window.browser:
            return scene
        selected = scene.selected
        deadline = clock()+1.5
        while valid():
            if self.memory.document(scene):
                return scene
            if not wait:
                raise InterruptedError
            if clock() >= deadline:
                raise Refused('Не удалось проверить содержимое вкладки')
            self.wake.wait(.045)
            self.wake.clear()
            latest = self.scene
            if (latest.window != scene.window or selected and
                    (not latest.selected or latest.selected.uid != selected.uid)):
                raise Changed()
            scene = latest
        raise InterruptedError

    def _initial_read(self, before, bound, draft, commands):
        """Only an unambiguous reading of the page already exposed at activation."""
        return (self.initial_view is not None and not self.count and not self.sent
                and self.before_answer and self.released.is_set() and self.flushed.is_set()
                and bound.sealed and not bound.quoted and not bound.lost_guard
                and not bound.revised and not bound.alternate and not freeze(bound.words)
                and not presentation(bound.words) and draft.complete and draft.source.same_input(bound)
                and commands == draft.orders and 1 <= len(commands) <= 2 and commands[0] == Order('read')
                and all(o.op in POSITION - {'tab'} for o in commands[1:])
                and self.initial_view == shared_view(before))

    def _check_source(self, before, bound, valid, *, single=True):
        # A proposed first scroll might omit a required trip to a different
        # page. The answer can veto motion, never supply a missing step.
        # A longer decoder output for the same speech cannot clear a veto.
        # Only ask a new question for a single proposed movement. The check
        # cannot distinguish later navigation from a prerequisite.
        check = self.checked_source
        known = check and check[0].same_input(bound)
        if check and not check[1] and check[0].key == bound.key:
            raise Refused('Уточни, на какой странице прокрутить')
        if not before.window.browser or len(before.tabs) < 2:
            return
        if single and not known:
            engine, _ = self.intelligence()
            check = bound, scroll_here(engine, bound.words, valid)
            if not valid():
                raise InterruptedError
            self.checked_source = check
            if not check[1]:
                raise Refused('Уточни, на какой странице прокрутить')
        # A separate, negative-only catalog check. A refusal cannot be
        # erased by a title update while the same speech is in flight.
        key = (bound.identity, before.window, before.tabs)
        if self.checked_strip == key:
            return
        engine, retrieval = self.intelligence()
        denied = rival_source(engine, retrieval, bound.words, before.tabs, valid)
        if not valid():
            raise InterruptedError
        if denied:
            self.checked_source = bound, False
            raise Refused('Уточни, на какой странице прокрутить')
        self.checked_strip = key

    def _reported(self, engine, bound, current):
        check = self.checked_report
        if not check or not check[0].same_input(bound):
            check = bound, reported(engine, bound.words, current)
            if not current():
                raise InterruptedError
            self.checked_report = check
        return check[1]

    def _after_visit(self, engine, bound, current, probe=None):
        # A speech-only judgment. Do not retain a target, a passage or
        # permission to move. The selected tab is checked separately.
        check = self.checked_visit
        if not check or not check[0].same_input(bound):
            check = bound, (probe.read(bound, visit_goal, current) if probe and probe.started
                            else visit_goal(engine, bound.words, current))
            if not current():
                raise InterruptedError
            self.checked_visit = check
        return check[1]

    def _question_after_selection(self, engine, bound, current, allow_lookup, probe=None):
        """A speech risk can block a missing step. It cannot prove the step unnecessary."""
        readings = [bound.words]
        if bound.alternate:
            readings.append(bound.alternate)
        pending = []
        for words in readings:
            if not current():
                raise InterruptedError
            self._scope(self.scene)
            if not pending and probe and probe.started:
                pending.append(probe.read(bound, visit_question, current))
            else:
                pending.append(visit_question(engine, words, current))
        if not current():
            raise InterruptedError
        self._scope(self.scene)
        if not any(pending):
            return False
        if (not allow_lookup or not all(pending)
                or self._after_visit(engine, bound, current) != 'answer'
                or bound.alternate and visit_goal(engine, bound.alternate, current) != 'answer'):
            raise Refused('Вкладка открыта, но ответ не подтверждён')
        return True

    def _confirm_visit(self, bound, scene, target, current, memory=None):
        engine, retrieval = self.intelligence()
        for words in (bound.words, bound.alternate):
            if not words:
                continue
            if tail_conflict(retrieval, lexical(words), scene.tabs, target, current):
                raise Refused('Уточни, на какую вкладку перейти')
            confirm_reference(engine, words, scene, target, current, memory or self.memory)

    def _check_travel(self, bound, current, commands, i, probe=None):
        # A longer decoder suffix cannot erase a veto on the same prefix.
        if (i != 1 or commands[0].op not in POSITION
                or not self.scene.window.browser or commands[i].op not in TRAVEL):
            return
        engine, _ = self.intelligence()
        movement = commands[i].op
        if TRAVEL[movement] == 'partial':
            agree = self._after_visit(engine, bound, current, probe) == 'partial'
        else:
            # A whole screen or an absolute jump must match direction as
            # well as magnitude. Never use a disagreement to redirect.
            check = self.checked_position
            if not check or not check[0].same_input(bound):
                check = bound, (probe.read(bound, visit_position, current) if probe and probe.started
                                else visit_position(engine, bound.words, current))
                if not current():
                    raise InterruptedError
                self.checked_position = check
            agree = check[1] == movement
        # Two complete decodes can agree on the source but request
        # different travel on it. Magnitude alone cannot prove direction.
        if agree and bound.alternate:
            if not current():
                raise InterruptedError
            if TRAVEL[movement] == 'partial':
                agree = visit_position(engine, bound.words, current) == movement
            if agree and current():
                agree = visit_position(engine, bound.alternate, current) == movement
            if not current():
                raise InterruptedError
        if not agree:
            raise Refused('Уточни, как прокрутить')

    def _visit_probe(self, bound, draft, commands, before, action):
        if (not self.released.is_set() or not self.flushed.is_set()
                or not bound.sealed or bound.lost_guard or not draft.complete
                or not draft.source.same_input(bound) or draft.orders != commands
                or not before.window.browser or action.op != 'tab' or not action.item
                or action.item.selected or commands[0].op not in POSITION):
            return None
        if len(commands) == 1:
            return VisitProbe(bound, visit_question)
        if (len(commands) == 2 and commands[0].op != 'tab'
                and commands[1].op in TRAVEL):
            partial = TRAVEL[commands[1].op] == 'partial'
            cached = self.checked_visit if partial else self.checked_position
            if not cached or not cached[0].same_input(bound):
                return VisitProbe(bound, visit_goal if partial else visit_position)
        return None

    def _preview(self, draft, bound, completed, first_tab=None):
        """Perform at most one corroborated reversible operation, outside inference."""
        source, prior, ops = draft.source, draft.prior, draft.orders
        k = len(completed)
        # A growing transcript may still retain the entire old command when
        # the speaker has already replaced it. Cached proposals are useful
        # as corroboration, but only the exact current revision can act.
        if (len(ops) <= k or tuple(completed) != ops[:k] or self.count >= 12 or
                not source.same_input(bound) or bound.lost_guard or bound.revised or bound.quoted
                or '?' in bound.words or freeze(bound.words)
                or presentation(bound.words) and (
                    not prior or not prior.complete or presentation(prior.source.words))
                or any(c.op in ('stop', 'wait') for c in ops)):
            return
        # A first step proposed during capture can be revalidated against
        # the exact flushed speech while the rest of the plan is decoding.
        # This cannot start an additional step or a new operation on release.
        if bound.sealed and (k or draft.complete or not prior or prior.source.sealed):
            return
        # A named tab is an operand, not just a tool type. A later plan may
        # still say "select, scroll" but now refer to a different document.
        # Rebind against the original strip in the full decision below.
        if k and completed[0].op in POSITION and (not first_tab or not first_tab[2].same_input(bound)):
            return
        # A later named target or a reviewed control has no independent
        # preview binding. Only the full reconciler can validate that prefix.
        if any(c.op not in EARLY and not (i == 0 and c.op == 'tab' and first_tab)
               for i, c in enumerate(completed)):
            return
        before = self.scene
        self._scope(before)
        def valid():
            latest = self.draft
            return (not self.done.is_set() and not self._behind()
                    and self.speech.same_input(bound) and self.epoch == bound.epoch
                    and (not self.released.is_set() or bound.sealed and self.flushed.is_set())
                    and latest and latest.source.same_input(bound)
                    and latest.orders[:k+1] == ops[:k+1]
                    # A second step can arrive during source inference
                    # or the final UIA preflight without a speech revision.
                    and not consecutive_motion(latest.orders)
                    and all(c.op not in ('stop', 'wait') for c in latest.orders))
        if not valid():
            return
        stable = (prior and prior.source.epoch == bound.epoch and prior.source.turn == bound.turn
                  and prior.source.chain == bound.chain
                  and not prior.source.quoted and not freeze(prior.source.words)
                  and all(c.op not in ('stop', 'wait') for c in prior.orders)
                  and prior.orders[:k+1] == ops[:k+1] and extension(prior.source.words, source.words))
        order = ops[k]
        # A multi-scroll hypothesis needs the whole-turn check. In
        # particular do not deliver its tail during reconciliation.
        if consecutive_motion(ops):
            return
        if stable and presentation(bound.words):
            engine, _ = self.intelligence()
            if self._reported(engine, bound, valid):
                return
        if order.op == 'tab' and not k and stable and not bound.sealed:
            target = self.tabs.match(before, prior.source.words, bound.words)
            if not target or competing_title(bound.words, before.tabs, target):
                return
            action = Action('tab', target)
        elif order.op in EARLY and stable:
            if order.op == 'previous' and any(o.op in ('first', 'last', 'next', 'previous', 'tab', 'back')
                                              for o in completed):
                # The final history check can change this to Back. A speculative
                # move would rewrite the history that it must use.
                return
            if order.op in SCROLL:
                self._check_travel(bound, valid, ops, k)
                before = self._document(before, valid, wait=False)
                if not k:
                    self._check_source(before, bound, valid, single=len(ops) == 1)
            action = ground(None, None, valid, bound.words, order, before, self.memory)
            if k == 1 and completed[0].op in POSITION and action.op in SCROLL:
                if strip_signature(first_tab[0]) != strip_signature(before):
                    raise Changed()
                action = replace(action, value='source-check')
        else:
            return
        if not valid():
            return
        result = self._apply(action, before, valid)
        self.report('observed', (order.op, result.verified, result.detail))
        if not result.verified:
            self.cancel(result.detail)
            return
        self._remember(before, order, result, action, bound)
        self.detail = result.detail
        self.count += 1
        completed.append(order)
        if action.op == 'tab' and k == 0:
            return before, action.item, bound

    def _decide(self):
        completed = []
        bindings = {}
        seen = first_tab = segment = disclosure = None
        final_error = ''
        while not self.done.is_set():
            self.wake.wait(.045)
            self.wake.clear()
            bound, draft = self.speech, self.draft
            if (self.flushed.is_set() and self.speech == bound and bound.words
                    and not bound.sealed):
                # The last decoder flush did not confirm the live text.
                self.cancel('Не расслышал окончание')
                return
            if self.answer and not self.answer[-1].same_input(bound):
                # Speech can change while an issued reveal is being
                # verified, including a revision that drops the question.
                self.answer = None
                self.detail = ''
            if not bound.words or bound == seen or bound.epoch != self.epoch:
                if self.flushed.is_set() and self.speech == bound:
                    if bound.words and bound.epoch != self.epoch:
                        final_error = 'Не расслышал продолжение'
                    elif not bound.words and self.epoch and not self.count:
                        # The stream had an acoustic onset but no lexical
                        # evidence. An empty flush must never trigger input.
                        final_error = 'Не удалось разобрать речь'
                    if self.answer and not final_error and self.detail:
                        try:
                            self._verify_answer(bound)
                        except Refused as exc:
                            final_error = str(exc)
                        except InterruptedError:
                            continue
                    if self.done.is_set():
                        return
                    self.outcome = ('error' if final_error else 'done' if self.count else 'idle')
                    self.message = final_error or self.detail
                    self._end()
                continue
            if bound.lost_guard:
                # Retire this segment without waiting for any model reply.
                # A later, separate onset can start a fresh turn.
                self.answer = None
                self.detail = self.feedback = ''
                seen = bound
                if bound.sealed:
                    self.checkpoint = bound
                final_error = 'Уточни просьбу'
                continue
            if not self.scene or not draft:
                continue
            if draft.source.turn != bound.turn:
                continue
            if segment != bound.turn:
                completed.clear()
                bindings.clear()
                segment = bound.turn
                origin = self.scene.window
                original_memory = replace(self.memory)
                location = 'tab' if self.memory.tabs else 'window' if self.memory.previous else 'none'
                history = (Order(self.memory.last),) if self.memory.last else ()
                self.detail = self.feedback = final_error = ''
                self.answer = None
                first_tab = None
                disclosure = None
            if not bound.sealed or not draft.complete:
                try:
                    first_tab = self._preview(draft, bound, completed, first_tab) or first_tab
                except FocusLost as exc:
                    self.cancel(str(exc))
                    return
                except (Refused, InterruptedError):
                    pass
                continue
            if embedded_text(bound.words):
                final_error = 'Диктовка текста недоступна'
                seen = bound
                continue
            source = draft.source
            if not draft.complete or not source.same_input(bound):
                continue
            if self.released.is_set() and not self.flushed.wait(.04):
                continue
            def current():
                return (not self.done.is_set() and self.speech == bound and self.epoch == bound.epoch
                        and (not self.released.is_set() or self.flushed.is_set()))
            if not current():
                continue
            self.busy = True
            seen, commands, final_error = bound, draft.orders, ''
            corrected = None
            try:
                # A different second reading of the same captured samples
                # cannot replace an already executed step with another one.
                if bound.revised and completed:
                    self.detail = self.feedback = ''
                    self.answer = None
                    raise Refused('Уточни продолжение')
                if draft.indirect:
                    raise Refused('Уточни, нужно ли выполнить действие')
                if not commands:
                    raise Refused('Не удалось понять просьбу')
                engine, retrieval = self.intelligence()
                retrieval = self.evidence.for_request(retrieval)
                if origin.browser:
                    commands = resolve_scope(engine, bound.words, history, location, commands, current)
                    if not commands:
                        raise Refused('Уточни, где выполнить действие')
                # Resolving a disputed launch to an existing tab narrows the
                # scope but cannot waive the original speech checks. Verify
                # the user's purpose and the revised proposal before binding.
                disputed = commands != draft.orders
                scoped = commands
                replaced = False
                if (not completed and not bound.quoted and '?' not in bound.words
                        and freeze(bound.words) and len(commands) == 2):
                    commands = remaining(engine, bound.words, commands, current)
                    if not commands:
                        raise Refused('Уточни просьбу')
                    replaced = len(commands) == 1
                interrupted = any(c.op == 'stop' for c in commands)
                if interrupted:
                    cut = max(i for i, c in enumerate(commands) if c.op == 'stop')
                    commands = commands[cut+1:]
                    if not commands:
                        self.detail = 'Остановлено'
                        self.answer = None
                        self.checkpoint = bound
                        continue
                    if bound.quoted or commands[0].op == 'repeat':
                        raise Refused('Уточни продолжение')
                    # A movement on the withdrawn side can neither pay for
                    # the resumed step nor be replayed as if it were unsent.
                    # Named first tabs are rebound by identity below.
                    if (completed and commands[0] == completed[0]
                            and not (first_tab and commands[0].op == 'tab' and len(completed) == 1)):
                        raise Refused('Уточни продолжение')
                initial_count = len(commands)
                commands = sequence(engine, bound.words, commands, current)
                reduced = len(commands) < initial_count
                if reduced and len(commands) == 1 and not interrupted:
                    replaced = True
                commands = expand_repetitions(commands, history)
                # The action planner can abstain on a factual question. Allow
                # a separate reader to show evidence without any native input.
                passive = (commands == draft.orders == (Order('wait'),)
                           and origin.browser and not completed and not interrupted
                           and not disputed and not bound.quoted
                           and not freeze(bound.words) and not presentation(bound.words)
                           and passive_request(engine, bound.words, current))
                if passive:
                    commands = (Order('read'),)
                if any(c.op == 'wait' for c in commands):
                    raise Refused('Уточни просьбу')
                # Creating an empty page cannot supply source material
                # for a following search. Reject before changing anything.
                if any(step.op == 'new' and following.op in ('read', 'find', *SCROLL)
                       for step, following in zip(commands, commands[1:])):
                    raise Refused('Уточни, на какой странице искать')
                effects = [o for o in commands if o.op not in ('wait', 'stop')]
                multiple_moves = consecutive_motion(commands)
                if (effects and (multiple_moves or disputed or reduced or bound.quoted or caution(bound.words)
                                 or presentation(bound.words))
                        and self._reported(engine, bound, current)):
                    raise Refused('Не выполняю действия из цитат')
                if (not completed and len(commands) == 1 and commands[0].op in SCROLL
                        and (interrupted or freeze(bound.words))):
                    movement = narrow_motion(engine, bound.words, commands[0].op, current)
                    if not movement:
                        raise Refused('Уточни, как прокрутить')
                    commands = (movement,)
                # The read tool asks for an answer even if acoustic
                # punctuation is absent. Never reduce proof requirements
                # based on a decoder's choice of terminal punctuation.
                local_pair = (origin.browser and self.scene.window == origin and not completed
                              and not (interrupted or reduced or replaced) and commands == scoped
                              and commands == (Order('find'), Order('read')))
                question = local_pair or (len(commands) == 1 and self.scene.window.browser
                            and (commands[0].op == 'read'
                                 or commands[0].op == 'find' and '?' in bound.words))
                if question:
                    if not requests_evidence(engine, bound.words, current):
                        raise Refused('Уточни вопрос')
                    other = bound.alternate
                    if other and (freeze(other) or presentation(other)
                                  or not passive_request(engine, other, current)
                                  or not requests_evidence(engine, other, current)
                                  or research_scope(engine, other, current)):
                        raise Refused('Уточни вопрос')
                # With a speech caution the action planner cannot authorize
                # movement from a factual question. Decide whether this is
                # purely an inquiry *before* looking at the page. A positive
                # decision buys only an already visible answer, never a
                # revealed passage or a fallback to the operational tool.
                local_only = (question and not passive and freeze(bound.words)
                              and not (self.count or self.sent or completed or disputed
                                       or interrupted or reduced or replaced or bound.quoted
                                       or bound.revised and not bound.question_mark_only
                                       or bound.alternate or presentation(bound.words))
                              and bound.sealed and source.same_input(bound) and commands == draft.orders
                              and self.flushed.is_set() and self.released.is_set())
                if local_only:
                    if (not passive_request(engine, bound.words, current)
                            or withdrawal_conflict(engine, bound.words, current)):
                        raise Refused('Уточни вопрос')
                    if not current():
                        raise InterruptedError
                corroborated = None
                states = tuple(o.op for o in effects if o.op in WINDOW_STATES)
                sections = any(o.op in ('expand','collapse') for o in effects)
                if sections and (origin.browser or interrupted or reduced or replaced or disputed
                                 or bound.quoted or not source.same_input(bound)):
                    raise Refused('Уточни, какой раздел изменить')
                if sections:
                    # Every expansion produces one verified set of children.
                    # Only another expansion can replace that set. A leaf
                    # operation consumes the binding, so reject an unbound
                    # tail *before* opening the first section.
                    for pos, part in enumerate(commands):
                        if part.op == 'expand':
                            tail = commands[pos+1:]
                            if (any(o.op != 'expand' for o in tail[:-1])
                                    or tail and tail[-1].op not in ('expand','check','uncheck','select')):
                                raise Refused('Уточни действие в разделе')
                            break
                if sections and bound.alternate:
                    if (not current() or freeze(bound.alternate)
                            or plan(engine, bound.alternate, history, current,
                                    context='outline', location=location) != commands
                            or not corroborate(engine, bound.alternate, commands, current)):
                        raise Refused('Уточни, какой раздел изменить')
                if states:
                    # The target of a requested change can be an element
                    # inside the window. Never promote it to a window action.
                    if (len(states) != 1 or commands[0].op != states[0]
                            or self.scene.window != origin):
                        raise Refused('Уточни, какое окно изменить')
                    for reading in (bound.words, bound.alternate):
                        if not current():
                            raise InterruptedError
                        if reading and (window_request(engine, reading, current) != states
                                        or not foreground_only(engine, reading, current)):
                            raise Refused('Уточни, нужно ли изменить само окно')
                if effects and not local_only and (
                        disputed or interrupted or reduced or freeze(bound.words) or ('?' in bound.words and not question)
                        or states or sections or any(o.op in ('new', 'open', 'switch', 'settings')
                                                   for o in effects) or bound.quoted):
                    if not corroborate(engine, bound.words, commands, current,
                                       interrupted=interrupted, replaced=replaced):
                        raise Refused('Уточни просьбу')
                    corroborated = commands
                collision = multiple_moves and different_distances(commands)
                if multiple_moves and (collision or interrupted or freeze(bound.words)):
                    if completed or not all(o.op in TRAVEL for o in commands):
                        # A prior effect may already be visible. Never infer
                        # whether a replacement should be relative to it.
                        raise Refused('Уточни продолжение')
                    if collision:
                        commands = resolve_distances(engine, (bound.words, bound.alternate),
                                                     commands, current, interrupted=interrupted)
                    else:
                        commands = remaining_motion(engine, bound.words, commands, current,
                                                    interrupted=interrupted)
                    if not commands:
                        raise Refused('Уточни, как прокрутить')
                if passive and not question:
                    raise Changed()
                if (commands[0].op in ('read', 'find') and self.scene.window.browser
                        and (question or len(self.scene.tabs) > 1) and
                        research_scope(engine, bound.words, current)):
                    if question:
                        # The evidence check itself cannot authorize changing tabs.
                        raise Refused('Уточни, на какую вкладку перейти')
                    expanded = (Order('tab'), *commands)
                    if not corroborate(engine, bound.words, expanded, current, interrupted=interrupted):
                        raise Refused('Уточни, на какую вкладку перейти')
                    commands = expanded
                settled = self.scene
                self._scope(settled)
                # Retrieval itself returns the verified passage. Never
                # reveal it again merely to display the same answer. The
                # full plan has already passed the speech checks. Require
                # proof of one complete answer before its first display.
                joint_evidence = (origin.browser and settled.window == origin and not completed and bound.sealed
                                  and commands == scoped and not interrupted and not reduced
                                  and not replaced and commands[-2:] == (Order('find'), Order('read'))
                                  and all(c.op in POSITION or c.op in SCROLL for c in commands[:-2]))
                full_request = commands
                if local_pair and not joint_evidence:
                    raise Changed()
                if joint_evidence:
                    commands = commands[:-1]
                # Count destinations rather than tools. Appending a read or
                # movement must never waive a dispute about its source.
                changed_request = (interrupted or replaced or reduced or bound.quoted
                                   or bound.revised or bound.alternate or freeze(bound.words)
                                   or presentation(bound.words))
                disputed_name = (sum(c.op == 'tab' for c in commands) == 1
                                 and (changed_request or disputed))
                # resolve_scope can narrow a proposed operation to a named
                # resource in this browser. That still requires corroboration
                # and both bindings before the first dispatch. If the sole
                # change was scope, the same sealed request may re-prove the
                # same destination from scratch after a verified retitle.
                original_visit = (bound.sealed and draft.complete and draft.source.same_input(bound)
                                  and not (interrupted or replaced or reduced)
                                  and len(commands) == 2 and commands[0] == Order('tab')
                                  and full_request == scoped
                                  and scoped[1:] == draft.orders[1:])
                scope_only = disputed and not changed_request and original_visit
                shared = 0
                initial_strip = None
                retitled = False
                def check_visit(frame, previous=None):
                    context = original_memory if not disputed_name or scope_only else None
                    if context is None and original_visit and bound.alternate:
                        context = VisitContext(original_memory, full_request, corroborated == full_request)
                    return self._visit_strip(first_tab, frame, commands, completed, bound,
                                             interrupted, current, context, previous)
                if (first_tab and len(completed) == 1 and commands[0].op in POSITION
                        and (not first_tab[2].same_input(bound) or len(commands) > 1)):
                    initial_strip, retitled = check_visit(settled)
                for a, b in zip(commands, completed):
                    if a != b:
                        break
                    shared += 1
                if (not shared and first_tab and completed and commands[0].op in POSITION
                        and completed[0].op in POSITION):
                    # An adjacent step is relative to the original tab. Never
                    # reapply it relative to the destination we just reached.
                    old_scene, target, _ = first_tab
                    if (len(completed) != 1 or old_scene.window != self.scene.window
                            or not self.scene.selected or self.scene.selected.uid != target.uid):
                        raise Changed()
                    chosen = ground(engine, retrieval, current, bound.words, Order('tab'),
                                    old_scene, original_memory, commands=commands)
                    if chosen.item.uid == target.uid:
                        shared = 1
                        completed[0] = commands[0]
                        first_tab = old_scene, target, bound
                    elif commands[0].op in ('previous', 'next'):
                        raise Refused('Уточни, на какую вкладку перейти')
                    else:
                        corrected = chosen.item.uid
                if shared and first_tab and commands[0].op == 'tab':
                    old_scene, old_target, anchor = first_tab
                    if not anchor.same_input(bound):
                        # The complete request can replace an already visible
                        # topic. A match of tool names alone is insufficient.
                        revised = ground(engine, retrieval, current, bound.words, commands[0],
                                         old_scene, original_memory, commands=commands)
                        if revised.item.uid != old_target.uid:
                            if (len(completed) != 1 or self.scene.window != old_scene.window
                                    or not self.scene.by_id(revised.item.uid)
                                    or not self.scene.selected or self.scene.selected.uid != old_target.uid):
                                raise Changed()
                            corrected = revised.item.uid
                            shared = 0
                    if corrected is None:
                        if disputed_name and old_scene.window.browser:
                            # A match to our own earlier selection is not a
                            # second opinion on a new spoken destination.
                            self._confirm_visit(bound, old_scene, old_target, current, original_memory)
                            if not current():
                                raise InterruptedError
                            self._scope(self.scene)
                            if strip_signature(old_scene) != strip_signature(self.scene):
                                raise Changed()
                        first_tab = old_scene, old_target, bound
                for number in range(shared):
                    if number not in bindings or bindings[number].same_input(bound):
                        continue
                    # A read-only answer can be looked up again against the
                    # current page. Never transfer an old approval or report
                    # an old operand as success for different speech.
                    self.detail = ''
                    if (number == len(completed)-1
                            and commands[number].op in ('read', 'find')):
                        completed.pop()
                        bindings.pop(number)
                        shared -= 1
                        break
                    raise Refused('Уточни продолжение')
                if corrected is None and shared < len(completed):
                    # Revisions may replace an already observed result. Never
                    # replay any prior effect or roll it back implicitly.
                    if any(c in completed or c.op in ('back', 'repeat') for c in commands[shared:]):
                        raise Refused('Уточни продолжение')
                proposed = arrival = None
                catalog = self.scene
                joint_origin = not completed
                if not completed or corrected is not None:
                    proposed = bind_tabs(engine, current, bound.words, commands, catalog, self.memory)
                if (bound.alternate and origin.browser
                        and sum(step.op == 'tab' for step in commands) > 1):
                    # The grammar for assigning destinations forces an array
                    # of the requested length. First require the other reading
                    # to request that same sequence without seeing the plan.
                    # This cannot resolve an interrupted or partly sent visit.
                    if not current():
                        raise InterruptedError
                    if (not proposed or completed or full_request != draft.orders
                            or not draft.source.same_input(bound)
                            or plan(engine, bound.alternate, history, current,
                                    context=context_for(settled), location=location) != full_request
                            or sequence(engine, bound.alternate, full_request, current) != full_request):
                        raise Refused('Уточни порядок переходов')
                    other = bind_tabs(engine, current, bound.alternate, commands, settled, original_memory)
                    if (not other or other.signature != proposed.signature
                            or other.moves != proposed.moves):
                        raise Refused('Уточни порядок переходов')
                    if not current():
                        raise InterruptedError
                # Only after an independently verified visit may a second
                # reading of speech recover a dropped factual question.
                # Do not change the first target or infer any navigation.
                allow_lookup = (commands == draft.orders == (Order('tab'),)
                                and not interrupted and not disputed and not bound.quoted
                                and not any(freeze(w) or presentation(w)
                                            for w in (bound.words, bound.alternate)))
                revisit = origin.browser and len(commands) == 1 and commands[0].op in POSITION
                probe = None
                for i in range(shared, len(commands)+int(revisit)):
                    if not current():
                        raise InterruptedError
                    supplement = i == len(commands)
                    if supplement:
                        if completed != list(commands):
                            break
                        allow_lookup = bool(allow_lookup and first_tab and self.anchor
                                            and first_tab[2].same_input(bound))
                        self._scope(self.scene)
                        if not self._question_after_selection(engine, bound, current, allow_lookup, probe):
                            break
                        self._scope(self.scene)
                        commands += (Order('find'),)
                        question = True
                    order = commands[i]
                    if self.count >= 12:
                        raise Refused('Слишком много действий')
                    if self.answer:
                        self._read_before_leaving(bound, current)
                    if (i == 1 and not initial_strip and first_tab and len(completed) == 1
                            and commands[0].op in POSITION and order.op in (*SCROLL, 'read', 'find')
                            and first_tab[0].window.browser):
                        # A single sealed plan may have selected the page
                        # inside this very loop. Reapply the same catalog
                        # check as for a visit observed during capture.
                        settled = self.scene
                        self._scope(settled)
                        initial_strip, retitled = check_visit(settled)
                    self._check_travel(bound, current, commands, i, probe)
                    before = self.scene
                    reconfirmed = False
                    movement = order.op in SCROLL
                    view_read = not i and self._initial_read(before, bound, draft, commands)
                    if not i and order.op == 'read' and self.initial_view is not None:
                        if not view_read:
                            raise Changed()
                        if len(commands) > 1 and not corroborate(engine, bound.words, commands, current):
                            raise Refused('Уточни продолжение')
                    if not view_read and (movement or order.op in ('find', 'read', 'check', 'uncheck', 'select', 'press')):
                        before = self._document(before, current, wait=True)
                    self._scope(before)
                    if initial_strip and i <= 1 and strip_signature(before) != initial_strip:
                        if retitled or i != 1 or commands[0].op != 'tab':
                            raise Changed()
                        initial_strip, retitled = check_visit(before, settled)
                        settled = before
                    if retitled and i == 1 and commands[0].op == 'tab':
                        self._pin_visit(settled, before, current)
                    if supplement and (before.window != origin or not before.selected
                                       or before.private or before.incomplete
                                       or before.selected.uid != first_tab[1].uid):
                        raise Changed()
                    if not i and movement:
                        self._check_source(before, bound, current, single=len(commands) == 1)
                    # Source constraints also apply to declarative requests
                    # and to speech where punctuation was lost in decoding.
                    check_page = (not i and before.window.browser and order.op in ('read', 'find'))
                    if check_page:
                        documents = before.documents
                        if (before.window != origin or not before.selected or before.private
                                or before.incomplete or len(documents) != 1
                                or not documents[0].name or not documents[0].complete_name):
                            raise Refused('Не вижу ответа на экране')
                        title = documents[0].name
                        for reading in (bound.words, bound.alternate):
                            if reading and not source_permits(engine, reading, title, current):
                                raise Refused('Уточни источник')
                        if not current():
                            raise InterruptedError
                    if proposed is not None and order.op == 'tab':
                        if i and strip_signature(before) != proposed.signature:
                            if (not joint_origin or not draft.source.same_input(bound) or full_request != draft.orders
                                    or interrupted or not proposed.current()):
                                raise Changed()
                            proposed, catalog = self._refresh_ordered_tabs(
                                engine, proposed, catalog, arrival, before, commands,
                                i, bound, original_memory, current)
                        target = proposed.target(before, i)
                        # Reapply duplicate and competitor checks using the current
                        # choice set. A changed origin invalidates the entire tail.
                        resolve(engine, retrieval, current, bound.words, order, TAB_KIND,
                                tab_rows(before.tabs, self.memory), proposed=target)
                        if freeze(bound.words) or interrupted or bound.quoted:
                            independent = ground(engine, retrieval, current, bound.words, order,
                                                 before, self.memory, commands=commands, index=i)
                            if independent.item != target:
                                raise Refused('Уточни, на какую вкладку перейти')
                        action = Action('tab', target)
                    else:
                        action = ground(engine, retrieval, current, bound.words, order, before, self.memory,
                                        commands=commands, index=i)
                        # The browser may annotate the active tab while the model
                        # selects another one. Re-resolve the updated catalog once.
                        # No dispatch has taken place. Never transfer a selection
                        # or retry an input after a failed execution.
                        latest = self.scene
                        if (order.op == 'tab' and action.item and not action.item.selected
                                and annotation_changed(before, latest)):
                            self._scope(latest)
                            if not current():
                                raise InterruptedError
                            confirm = ground(engine, retrieval, current, bound.words, order, latest, self.memory,
                                             commands=commands, index=i)
                            if confirm != action:
                                raise Changed()
                            before = latest
                            reconfirmed = True
                    if corrected is not None and not i:
                        # Rebinding on the destination must confirm the same
                        # correction we saw against the original alternatives.
                        if action.op != 'tab' or not action.item or action.item.uid != corrected:
                            raise Changed()
                        if initial_strip and strip_signature(before) != initial_strip:
                            raise Changed()
                    if (initial_strip and i == 1 and commands[0].op == 'tab'
                            and order.op in (*SCROLL, 'read', 'find')):
                        latest = self.scene
                        if not retitled and strip_signature(latest) != initial_strip:
                            # The page can rename itself during retrieval.
                            # No input has been issued. Bind the second
                            # operand again and require exact agreement.
                            self._pin_visit(settled, before, current)
                            initial_strip, retitled = check_visit(latest, before)
                            settled = latest
                            if not retitled or ground(engine, retrieval, current, bound.words, order,
                                                     latest, self.memory, commands=commands, index=i) != action:
                                raise Changed()
                            before = latest
                        if retitled:
                            self._pin_visit(settled, self.scene, current)
                    if (bound.alternate and before.window.browser
                            and order.op in ('read', 'find') and action.op in ('inspect', 'reveal')):
                        # Neither the source nor the tool determines the
                        # requested fact, even on the first visible page.
                        # A single local question already passed both
                        # purpose checks above. A supplement has not.
                        self._pin_visit(before, self.scene, current)
                        if i or not question:
                            for reading in (bound.words, bound.alternate):
                                if not requests_evidence(engine, reading, current):
                                    raise Refused('Уточни вопрос')
                        other = ground(engine, retrieval, current, bound.alternate, order,
                                       before, self.memory, commands=commands, index=i)
                        self._pin_visit(before, self.scene, current)
                        if other != action:
                            raise Refused('Уточни вопрос')
                    if joint_evidence and i == len(commands)-1:
                        target = action.item
                        if (action.op != 'reveal' or not target or target.role != 'Text'
                                or not target.complete_name or target not in before.body
                                or len(before.documents) != 1 or not before.documents[0].name
                                or not before.documents[0].complete_name):
                            raise Refused('Не вижу подтверждения в тексте')
                        for reading in (bound.words, bound.alternate):
                            if reading and not single_evidence(engine, reading, before.documents[0].name,
                                                               target.name, current):
                                raise Refused('Не вижу подтверждения в тексте')
                        self._pin_visit(before, self.scene, current)
                    if initial_strip and i == 1 and action.op in SCROLL:
                        if retitled and (not before.documents or before.documents[0] != action.item
                                         or before.surface != settled.surface
                                         or self.arrival[0] != evidence_set(before)):
                            raise Changed()
                        if (commands[0].op in POSITION - {'tab'} and len(commands) == 2
                                and first_tab and first_tab[1].uid == before.selected.uid
                                and not changed_request and commands == draft.orders and bound.sealed
                                and self.arrival and self.arrival[1] is None
                                and self.arrival[0] == evidence_set(before)
                                and self.anchor == (before.window, before.selected.uid, action.item.uid)
                                and before.selected.name == action.item.name):
                            # The page and evidence were observed on arrival.
                            # An adjacent or absolute position did not use
                            # the active tab label to choose this document.
                            action = replace(action, value='position-check')
                        elif retitled:
                            action = replace(action, value='arrival-check')
                        else:
                            action = replace(action, value='source-check')
                    if question:
                        target = action.item
                        if action.op not in ('inspect', 'reveal') or not target:
                            raise Refused('Не вижу ответа на экране')
                        if supplement:
                            if action.op != 'reveal' or target.role != 'Text' or target not in before.body:
                                raise Refused('Не вижу ответа на экране')
                            if target.visible:
                                action = replace(action, op='inspect', value='visible-only')
                            elif not requests_evidence(engine, bound.words, current):
                                raise Refused('Уточни вопрос')
                        if passive or local_only:
                            if (not check_page or action.op != ('reveal' if order.op=='find' else 'inspect')
                                    or not target.visible or not target.complete_name
                                    or target.role != 'Text' or target not in before.body):
                                raise Refused('Не вижу ответа на экране')
                            action = replace(action, op='inspect', value='visible-only')
                        elif (not i and target.visible and target.role == 'Text'
                              and target in before.body and before.selected and not before.incomplete):
                            # The evidence and source checks have already
                            # established a factual question. Reduce the
                            # operation to an inspection on this very page.
                            action = replace(action, op='inspect', value='visible-only')
                        if not target.visible and not (
                                order.op == 'find' and action.op == 'reveal'
                                and target.role == 'Text' and 'ScrollItem' in target.ops
                                and target in before.body and not before.incomplete):
                            raise Refused('Не вижу ответа на экране')
                        if check_page and target.visible:
                            for reading in (bound.words, bound.alternate):
                                if reading and not line_permits(engine, reading, title, target.name, current):
                                    raise Refused('Не вижу подтверждения в тексте')
                    if view_read:
                        item = action.item
                        if (not check_page or action.op != 'inspect' or not item or not item.visible
                                or not item.complete_name or item.role != 'Text' or item not in before.body):
                            raise Changed()
                        if not question and not line_permits(engine, bound.words, title, item.name, current):
                            raise Refused('Не вижу подтверждения в тексте')
                        action = replace(action, visible_source=item)
                    elif self.visible_source is not None:
                        # A previously planned positional move can run only
                        # after the verified answer was hidden, on that page.
                        if (self.answer or i != 1 or action.op != 'tab' or order.op not in POSITION - {'tab'}
                                or commands != draft.orders or not draft.source.same_input(bound)):
                            raise Changed()
                        action = replace(action, visible_source=self.visible_source)
                    if initial_strip and i == 1 and action.op in ('inspect', 'reveal'):
                        action = replace(action, after_visit=True)
                    if action.op in WINDOW_STATES:
                        if (before.window != origin or i or states != (action.op,)
                                or order.op != action.op or action.window is not None):
                            raise Changed()
                        action = replace(action, window=origin)
                    # A general Invoke has no verifiable postcondition. The
                    # only supported continuation is a separately requested
                    # choice on the very list controlled by this provider.
                    opens_list = action.op == 'invoke' and i+1 < len(commands) and not before.window.browser
                    if (not opens_list and not before.window.browser and order.op == 'press'
                            and i+1 < len(commands) and commands[i+1].op == 'select'):
                        # The generic control resolver may have proposed a
                        # toggle or row instead of a disclosure. Neither can
                        # replace a requested list-opening operation.
                        for reading in (bound.words, bound.alternate):
                            if reading and (not current() or requires_list(engine, reading, current)):
                                raise Refused('Не вижу, как открыть этот список')
                    if opens_list:
                        if (i or order.op != 'press' or commands[i+1:] != (Order('select'),)
                                or not bound.sealed or bound.quoted or not source.same_input(bound)
                                or draft.orders != commands or interrupted or reduced or replaced
                                or disputed or before.window != origin or not self.released.is_set()
                                or not self.flushed.is_set()):
                            raise Refused('Не могу проверить результат нажатия')
                        for reading in (bound.words, bound.alternate):
                            if reading and (not current() or not requires_list(engine, reading, current)):
                                raise Refused('Уточни, нужно ли показать список и выбрать пункт')
                        if bound.alternate and (freeze(bound.alternate)
                                or plan(engine, bound.alternate, history, current,
                                        context=context_for(before), location=location) != commands
                                or not corroborate(engine, bound.alternate, commands, current)):
                            raise Refused('Уточни, какой список открыть')
                    if (order.op in ('expand','collapse') or disclosure or opens_list) and bound.alternate:
                        if not current():
                            raise InterruptedError
                        other = ground(engine, retrieval, current, bound.alternate, order,
                                       before, self.memory, commands=commands, index=i)
                        if other != action:
                            raise Refused('Уточни элемент')
                    if opens_list:
                        action = replace(action, list_step=True)
                    if disclosure:
                        frame, parent, children, request = disclosure
                        if (not request.same_input(bound) or action.op not in ('choose','toggle','expand')
                                or not action.review or not action.item or action.item.uid not in children):
                            raise Refused('Не вижу нужный элемент раздела')
                        self._pin_visit(frame, before, current)
                        if parent is None:
                            if action.op != 'choose' or order.op != 'select' or action.item.selected:
                                raise Changed()
                            before = frame
                            action = replace(action, list_step=True)
                        else:
                            action = replace(action, parent=parent)
                    disputed_visit = order.op == 'tab' and before.window.browser and disputed_name
                    if disputed_visit:
                        self._confirm_visit(bound, before, action.item, current)
                    if not i:
                        probe = self._visit_probe(bound, draft, commands, before, action)
                        if probe:
                            self._on_attempt = lambda valid: probe.prepare(engine, valid)
                    try:
                        result = self._apply(action, before, current)
                    except TabAnnotationChanged:
                        # The annotation can first appear in the apartment's
                        # preflight. There has been no native attempt. Never
                        # handle a general Changed or a postcondition here.
                        if (proposed is not None or order.op != 'tab' or reconfirmed
                                or initial_strip is not None):
                            raise
                        def reread(access):
                            guard(current, before.window)
                            latest = access.snapshot(before.window)
                            if not annotation_changed(before, latest):
                                raise Changed()
                            guard(current, before.window)
                            return Result(latest, changed=False)
                        latest = self._submit(reread, current).scene
                        confirm = ground(engine, retrieval, current, bound.words, order, latest, self.memory,
                                         commands=commands, index=i)
                        if confirm != action:
                            raise Changed()
                        before = latest
                        if disputed_visit:
                            self._confirm_visit(bound, before, action.item, current)
                        result = self._apply(action, before, current)
                    finally:
                        self._on_attempt = None
                    self.report('observed', (order.op, result.verified, result.detail))
                    if not result.verified:
                        self.cancel(result.detail)
                        return
                    # A correction can arrive during verification, before the
                    # turn retires. Preserve the actual target even if the
                    # proposal was sealed when dispatch started.
                    if corrected is not None and not i:
                        # Commit a replacement only after its effect was
                        # observed. Until then retain the original prefix
                        # and source scene, including across interruptions.
                        completed.clear()
                        bindings.clear()
                        corrected = None
                    if order.op in POSITION and not completed:
                        first_tab = before, action.item, bound
                    elif order.op in ('tab', 'switch', 'open', 'settings', 'find', 'read',
                                      'select', 'press', 'check', 'uncheck', 'expand', 'collapse'):
                        bindings[len(completed)] = bound
                    disclosure = None
                    if action.op == 'expand':
                        parent = result.scene.by_id(action.item.uid)
                        if not result.disclosed or not parent or parent.expanded != 1:
                            raise Changed()
                        disclosure = result.scene, parent, result.disclosed, bound
                    elif opens_list:
                        if not result.changed or not result.disclosed:
                            raise Changed()
                        disclosure = result.scene, None, result.disclosed, bound
                    self._remember(before, order, result, action, bound)
                    arrival = (result.scene if proposed and order.op == 'tab' and result.changed
                               and action.item and result.scene.selected
                               and action.item.uid == result.scene.selected.uid else None)
                    self.count += 1
                    completed.append(order)
                    # Do not carry private evidence from one surface onto
                    # another window after a subsequent verified action.
                    self.detail = result.detail
                    final_error = ''
                if current() and not final_error:
                    self.checkpoint = bound
            except InterruptedError:
                if corrected is not None and self.speech == bound:
                    # The second opinion was interrupted. Trying again
                    # could silently replace the first choice on release.
                    final_error = 'Уточни, на какую вкладку перейти'
                elif self.released.is_set() and self.speech.sealed and not self.done.is_set():
                    seen = None
                continue
            except FocusLost as exc:
                self.cancel(str(exc))
                return
            except Refused as e:
                if self.speech == bound:
                    final_error = str(e)
            except (ValueError, KeyError):
                if self.speech == bound:
                    final_error = 'Не удалось понять просьбу'
            finally:
                self.busy = False
                self.wake.set()
