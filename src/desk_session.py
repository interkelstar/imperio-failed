"""Continuous local gesture. Acoustic capture, decoding, planning and UIA are independent."""
import audioop
from dataclasses import dataclass, replace
from queue import Empty, Queue
from threading import Event, Thread
from time import monotonic as clock

import comtypes

from desk_access import Access, Window, Changed, Refused
from desk_actions import execute, Order, Action
from desk_ground import Memory, SCROLL, ground
from desk_intent import plan, context_for, corroborate
from desk_match import TabIndex, prefix
from next_audio import Ingress


@dataclass(frozen=True)
class Speech:
    revision: int = 0
    words: str = ''
    sealed: bool = False
    epoch: int = 0


# This veto can only *withdraw* permission for speculative work. All requests
# still go through the semantic model, including corrections and continuation.
def freeze(words):
    return not {'нет', 'не', 'стоп', 'стой', 'подожди', 'отмена', 'постой', 'погоди',
                'отмени', 'хотя', 'передумал', 'вместо', 'перестань', 'если', 'бы',
                'сказал', 'скажи', 'слова', 'напиши', 'напечатай', 'пример'}.isdisjoint(
                    word.strip('.,?!—«»"') for word in words.casefold().split())


def extension(old, new):
    """The ASR may finish a subword before presenting another word."""
    return new.startswith(old) and any(ch.isspace() for ch in new[len(old):])


def automatic_text(words):
    # Acoustic punctuation can insert quotation marks around a second
    # imperative or a correction. Quotation is a semantic property of speech.
    return ' '.join(words.translate(str.maketrans('','', '"«»„“”')).split())


EARLY = frozenset((*SCROLL, 'next', 'previous', 'first', 'last'))


class Session:
    def __init__(self, window, worker, intelligence, mic='', memory=None, report=None):
        self.window, self.worker = window, worker
        self.intelligence = intelligence
        self.mic = mic
        self.report = report or (lambda *a: None)
        self.memory = replace(memory) if (memory and memory.window == window and
                                         clock()-memory.when < 50) else Memory()
        self.done, self.released, self.flushed = Event(), Event(), Event()
        self.frames = Ingress(self)
        self.jobs, self.wake = Queue(1), Event()
        self.speech, self.scene, self.prompt = Speech(), None, None
        self.tabs = None
        self.seen_scene = Event()
        self.threads = []
        self.level = 0.
        self.start_time = self.last_frame = clock()
        self.last_voice, self.epoch, self.onset = 0, 0, 0
        self.busy = self.transitioning = self.opaque = False
        self.message = self.detail = ''
        self.outcome = 'idle'
        self.count, self.sent = 0, 0
        self._stop_time = None

    def begin(self):
        self.start_time = self.last_frame = clock()
        for work in (self._listen, self._observe, self._decide, self._watch, self._prepare):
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
        self.scene = self.tabs = self.intelligence = self.prompt = None
        self.speech = Speech()
        self.message = self.detail = ''
        self.frames.discard()
        self.report = lambda *a: None
        while not self.jobs.empty():
            self.jobs.get_nowait()

    def feed(self, pcm):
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
                    self.wake.set()
                self.last_voice = now
        self.frames.put(pcm)

    def release(self):
        if not self.released.is_set():
            self._stop_time = clock()
            self.released.set()
            self.wake.set()

    def cancel(self, reason=''):
        if not self.done.is_set():
            self.message = reason
            self.outcome = 'error' if reason else 'idle'
            self._end()

    def _end(self):
        self.done.set()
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

    def _publish(self, words, sealed, epoch):
        if not words or self.done.is_set():
            return
        old = self.speech
        if words == old.words and sealed == old.sealed and epoch == old.epoch:
            return
        self.speech = Speech(old.revision+1, words, sealed, epoch)
        self.report('speech', (words, sealed))
        self.wake.set()

    def _listen(self):
        prefix, active, quiet, samples, stamp = '', False, 0, 0, -1
        with self.worker.decoding(self.done, self.report) as fresh:
            decoder = fresh()
            while not self.done.is_set():
                try:
                    received, pcm = self.frames.get(timeout=.012)
                except Empty:
                    if not self.released.is_set() or not self.frames.empty():
                        continue
                    pcm = None
                if pcm:
                    samples += len(pcm)
                    if audioop.rms(pcm, 2) > 150:
                        # Never let a slow decoder carry a previous final
                        # across a new acoustic onset at the capture boundary.
                        stamp = self.epoch if received >= self.onset else -1
                        active, quiet = True, 0
                    elif active:
                        quiet += len(pcm)
                    text = decoder.feed(pcm)
                    if active and text:
                        self._publish(automatic_text(prefix+' '+text), False, stamp)
                    if quiet < 540*32 and samples < 32000*30:
                        continue
                final = decoder.feed(None)
                if active and final:
                    prefix = automatic_text(prefix+' '+final)
                    self._publish(prefix, True, stamp)
                if pcm is None:
                    self.flushed.set()
                    self.wake.set()
                    return
                decoder = fresh()
                active, quiet, samples = False, 0, 0

    def _observe(self):
        comtypes.CoInitializeEx(0)
        try:
            try:
                self._apartment(Access())
            except Refused as exc:
                self.cancel(str(exc))
            except Exception as exc:
                self.report('fault', ('observation', type(exc).__name__))
                self.cancel('Окно не отвечает')
        finally:
            comtypes.CoUninitialize()

    def _prepare(self):
        # Never populate a slot from an idle or background window. The
        # foreground check in _apply is still required on every cache hit.
        if not self.seen_scene.wait(.6) or self.done.is_set() or self.speech.words:
            return
        scene = self.scene
        if not scene.tabs or scene.private or scene.incomplete:
            return
        def current():
            return (not self.done.is_set() and not self.released.is_set() and self.focused() and
                    self.scene.window == scene.window and self.scene.tabs == scene.tabs)
        try:
            engine, retrieval = self.intelligence()
            if not self.speech.words and current():
                engine.prepare(prefix(scene, self.memory), current)
            if current():
                self.tabs = TabIndex.create(scene, retrieval, current)
        except Exception as e:
            self.report('preparation', type(e).__name__)

    def _apartment(self, access):
        misses = 0
        while not self.done.is_set():
            try:
                work, reply = self.jobs.get(timeout=.025 if not self.scene else .16)
            except Empty:
                if self.opaque:
                    continue
                try:
                    self.scene = access.snapshot(self.window)
                    self.seen_scene.set()
                    self.wake.set()
                    misses = 0
                except Refused:
                    raise
                except Exception:
                    misses += 1
                    if misses >= 3:
                        raise Refused('Окно не отвечает') from None
                continue
            try:
                result = work(access)
                self.scene = result.scene
                self.window = result.scene.window
                self.opaque = not self.scene.items and not self.scene.title
                reply.put(result)
            except InterruptedError:
                reply.put(None)
            except Refused as e:
                reply.put(Refused(str(e)))
            except Exception as e:
                self.report('fault', ('execute', type(e).__name__))
                reply.put(Refused('Не удалось проверить результат'))
            finally:
                self.transitioning = False

    def _approve(self, action, current):
        answers = Queue()
        text = {'invoke': 'Нажать', 'toggle': 'Включить' if action.value == '1' else 'Выключить',
                'choose': 'Выбрать'}[action.op]
        self.prompt = (self.window.app, f'{text} «{action.item.name}»', answers.put)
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
        if action.review and not self._approve(action, current):
            if current():
                raise Refused('Действие отменено')
            raise InterruptedError
        def issued():
            self.sent += 1
            self.report('sent', action.op)
        def work(access):
            return execute(access, before, action, current, lambda: not self.done.is_set(),
                           approved=action.review, transition=lambda v: setattr(self, 'transitioning', v),
                           issued=issued)
        if not current():
            raise InterruptedError
        reply = Queue()
        self.jobs.put((work, reply))
        while not self.done.is_set():
            try:
                result = reply.get(timeout=.025)
            except Empty:
                continue
            if result is None:
                raise InterruptedError
            if isinstance(result, Refused):
                raise result
            return result
        raise InterruptedError

    def _decide(self):
        previous, completed, history = None, [], ()
        if self.memory.last:
            history = (Order(self.memory.last),)
        seen = None
        final_error = ''
        context = None
        early_tab = None
        while not self.done.is_set():
            self.wake.wait(.045)
            self.wake.clear()
            speech = self.speech
            if not speech.words or speech == seen or speech.epoch != self.epoch:
                if self.flushed.is_set() and self.speech == speech:
                    self.outcome = ('error' if final_error else 'done' if self.count else 'idle')
                    self.message = final_error or self.detail
                    self._end()
                continue
            if not self.scene or not speech.sealed and len(speech.words) < 5:
                continue
            seen = speech
            self.busy = True
            try:
                engine, retrieval = self.intelligence()
                def alive():
                    return not self.done.is_set()
                def useful():
                    fresh = self.speech
                    return (alive() and speech.epoch == self.epoch and
                            (fresh.words == speech.words or (not fresh.sealed and not speech.sealed and fresh.words.startswith(speech.words)
                             and len(fresh.words)-len(speech.words) < 48 and not freeze(fresh.words))))
                if context is None:
                    context = context_for(self.scene)
                stable = (previous[1] if previous and previous[0].epoch == speech.epoch and
                          extension(previous[0].words, speech.words) else ())

                def preview(orders):
                    nonlocal early_tab
                    # The first complete tool token is available while later
                    # steps are still being decoded on the accelerator.
                    bound = self.speech
                    named = orders[0].op == 'tab' and self.tabs is not None
                    if (completed or (not named and (
                            not stable or orders[0] != stable[0] or orders[0].op not in EARLY))
                            or bound.sealed or self.released.is_set() or not useful()
                            or freeze(bound.words) or not bound.words.startswith(speech.words)):
                        return
                    before = self.scene
                    def valid():
                        return (alive() and self.speech == bound and self.epoch == bound.epoch
                                and not self.released.is_set())
                    try:
                        if named:
                            if not extension(speech.words, bound.words) and not stable:
                                return
                            target = self.tabs.early_match(before, speech.words, bound.words)
                            if not target:
                                return
                            action = Action('tab', target)
                        else:
                            action = ground(engine, retrieval, valid, bound.words, orders[0], before, self.memory)
                        result = self._apply(action, before, valid)
                    except (Refused, InterruptedError):
                        if self.sent > self.count:
                            raise
                        return
                    self.memory.remember(before, orders[0], result, action)
                    if named:
                        early_tab = (before, target, bound.words)
                    self.report('observed', (orders[0].op, result.verified, result.detail))
                    self.count += 1
                    completed.append(orders[0])

                commands = plan(engine, speech.words, history, useful, preview, context=context)
                if not useful():
                    continue
                self.report('plan', tuple(map(str, commands)))
                previous = (speech, commands)
                preview(commands)
                bound = self.speech
                def current():
                    return (alive() and self.speech == bound and self.epoch == bound.epoch and
                            (not self.released.is_set() or self.flushed.is_set() and bound.sealed))
                # Never commit an old final or transfer a late decision across
                # a cut. A growing prefix needs independent agreement.
                final = bound.sealed and bound.words == speech.words
                if final and self.released.is_set() and not self.flushed.is_set():
                    if not self.flushed.wait(.08):
                        seen = None
                        continue
                if not current() or bound.sealed and not final:
                    continue
                if final:
                    seen = bound
                    final_error = ''
                if not final:
                    continue
                if any(c.op == 'stop' for c in commands):
                    cut = max(i for i, c in enumerate(commands) if c.op == 'stop')
                    commands = commands[cut:]
                    completed.clear()
                    early_tab = None
                effects = [o for o in commands if o.op not in ('wait', 'stop')]
                if final and effects and (
                        freeze(bound.words) or any(o.op in ('new', 'minimize', 'open', 'switch', 'settings')
                                                   for o in effects) or '«' in bound.words):
                    if not corroborate(engine, bound.words, commands, current):
                        raise Refused('Уточни просьбу')
                shared = 0
                for a, b in zip(commands, completed):
                    if a != b:
                        break
                    shared += 1
                if shared and early_tab and commands[0].op == 'tab':
                    old_scene, old_target, anchor = early_tab
                    if bound.words != anchor:
                        # The complete request can replace an already visible
                        # topic. A match of tool names alone is insufficient.
                        revised = ground(engine, retrieval, current, bound.words, commands[0],
                                         old_scene, Memory(), commands=commands)
                        if revised.item.uid != old_target.uid:
                            if not self.scene.by_id(revised.item.uid):
                                raise Changed()
                            completed.clear()
                            shared = 0
                    early_tab = None
                if shared < len(completed):
                    if not final:
                        continue
                    # Revisions may replace an already observed result. Never
                    # replay any prior effect or roll it back implicitly.
                    if any(c in completed for c in commands[shared:]):
                        raise Refused('Уточни продолжение')
                for i, order in enumerate(commands[shared:], shared):
                    if not current():
                        raise InterruptedError
                    if order.op in ('stop', 'wait'):
                        if final and order.op == 'wait' and not completed:
                            final_error = 'Уточни просьбу'
                        if order.op == 'stop':
                            self.detail = 'Остановлено'
                        continue
                    if self.count >= 12:
                        raise Refused('Слишком много действий')
                    before = self.scene
                    if before.window.browser and not before.documents and order.op in ('find', 'read', *SCROLL):
                        until = clock()+.75
                        while current() and not before.documents and clock() < until:
                            self.wake.wait(.05)
                            self.wake.clear()
                            before = self.scene
                    action = ground(engine, retrieval, current, bound.words, order, before, self.memory,
                                    commands=commands, index=i)
                    result = self._apply(action, before, current)
                    self.report('observed', (order.op, result.verified, result.detail))
                    if not result.verified:
                        raise Refused(result.detail)
                    self.memory.remember(before, order, result, action)
                    self.count += 1
                    completed.append(order)
                    if result.detail:
                        self.detail = result.detail
                    if final:
                        final_error = ''
            except InterruptedError:
                if self.released.is_set() and self.speech.sealed and not self.done.is_set():
                    seen = None
                continue
            except Refused as e:
                if self.sent > self.count:
                    self.cancel(str(e))
                    return
                if self.speech.sealed and self.speech.words == speech.words:
                    final_error = str(e)
            except (ValueError, KeyError):
                if self.speech.sealed and self.speech.words == speech.words:
                    final_error = 'Не удалось понять просьбу'
            finally:
                self.busy = False
                self.wake.set()
