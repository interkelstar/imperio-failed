"""Reproduce the activation series using real models, gestures and isolated Chrome.

Only the speech source is synthetic. No microphone, keyboard injection, shell
actions, substituted planner results or test-only target operations.
"""
from collections import Counter, defaultdict
from pathlib import Path
from time import time_ns
from math import ceil
from threading import Event, Thread
from time import perf_counter as clock, sleep
import json
import sys

from next_browser import Browser
from next_clips import phrase, voiced_end
from next_core import Models, Session
from next_keys import F8, Choices, Gestures


CASES = (
    ('other', 'Переключись на другую вкладку'),
    ('bottom', 'Прокрути страницу в самый низ'),
    ('bottom', 'Прокрути в самый низ'),
    ('top', 'Вернись к началу страницы'),
    ('still', 'Не открывай вкладку'),
    ('previous', 'Переключись на предыдущую вкладку'),
    ('bottom', 'Прокрути до конца страницы'),
    ('top', 'Прокрути в самый верх'),
    ('down', 'Немного ниже'),
    ('bottom', 'Пожалуйста, мне хотелось бы посмотреть, что находится в самом низу этой страницы'),
    ('still', 'Не переключай вкладку'),
    ('top', 'Покажи начало страницы'),
    ('second', 'Переключись на вторую вкладку'),
    ('still', 'Покажи расписание полётов на Марс'),
    ('bottom', 'В самый низ'),
    ('bottom', 'Прокрути страницу в самый низ'),
    ('top', 'Прокрути страницу в самый верх'),
    ('down', 'Покажи, что там ниже'),
    ('other', 'Переключи на другую вкладку'),
    ('bottom', 'Мне нужно добраться до конца этой страницы, пожалуйста, прокрути её до самого низа'),
    ('top', 'Наверх'),
    ('bottom', 'Прокрути в самый низ'),
)


LOG = Path(__file__).resolve().parents[1]/'.local'/f'next-stress-{time_ns()}.jsonl'


def emit(**row):
    with LOG.open('a', encoding='utf-8') as output:
        print(json.dumps(row, ensure_ascii=False), file=output)
    if 'outcome' in row:
        print(row.get('n'), row['outcome'], row['heard'], row['status'], flush=True)
    else:
        print(row, flush=True)


def read(browser):
    for attempt in range(25):
        try:
            sample = browser.oracle()
            if sample.y is not None and sample.max_y:
                return sample
        except Exception:
            if not browser.focused():
                raise
        sleep(.05)
    raise RuntimeError('No independent scroll reading')


def correct(goal, before, after, previous=None):
    if after.count != before.count:
        return False
    if goal == 'other':
        return before.count == 2 and after.selected != before.selected
    if goal == 'previous':
        return previous is not None and after.selected == previous
    if goal == 'second':
        return after.selected == 1
    if after.selected != before.selected:
        return False
    # Chrome's title reports the independently measured position even on
    # systems where UIA exposes no vertical ScrollPattern for the document.
    percentages = before.percent is not None and after.percent is not None
    if goal == 'bottom':
        return abs(after.y - after.max_y) <= 1 and (after.percent is None or after.percent >= 99.9)
    if goal == 'top':
        return after.y <= 1 and (after.percent is None or after.percent <= .1)
    if goal == 'down':
        return (before.y < after.y < after.max_y and abs(after.y-before.y-112) <= 1
                and (not percentages or after.percent > before.percent))
    return after.y == before.y and (not percentages or abs(after.percent-before.percent) < .01)


class Bench:
    def __init__(self, browser, models):
        self.browser, self.models = browser, models
        self.keys = Gestures()
        self.prefs = Choices()
        self.stats = defaultdict(list)
        self.results = Counter()
        self.last = self.previous = None

    def key(self, down, expected=None, code=F8):
        actual = self.keys.feed(self.prefs, code, down, int(clock()*1000), True)
        if actual != expected:
            raise RuntimeError(f'Gesture mismatch: expected {expected}, got {actual}')

    def begin(self, report):
        self.key(True, 'start')
        if self.last and not self.last.done.is_set():
            self.last.cancel()
        self.last = Session(self.browser, self.models, report)
        self.last.begin()
        return self.last

    def pending(self, text, pcm):
        """Release a complete request and press again while inference is in flight."""
        evidence = dict(request=text, effects=[], late=[], faults=[])

        def report(event, detail):
            if event == 'effect':
                evidence['effects'].append(detail)
            elif event == 'audio_fault':
                evidence['faults'].append(detail)
            elif event == 'decision' and session.cancelled.is_set():
                evidence['late'].append(detail.get('status'))

        started = clock()
        session = self.begin(report)
        pcm += bytes(-len(pcm) % 1280)
        for offset in range(0, len(pcm), 1280):
            sleep(max(0., started+(offset+1280)/32000-clock()))
            session.feed(pcm[offset:offset+1280])
        self.key(False, 'release')
        session.release()
        deadline = clock()+5
        while clock() < deadline and not session.done.is_set():
            if session.final.is_set() and self.models.busy.is_set():
                break
            sleep(.005)
        evidence.update(heard=session.words,
                        busy=self.models.busy.is_set() and session.final.is_set()
                        and not session.done.is_set())
        return session, evidence

    def trial(self, index, goal, text, pcm, group='ordinary', replace=None):
        before = read(self.browser)
        effects, decisions, observed, timings = [], [], [], defaultdict(list)
        stop = Event()
        tap = index % 2 == 0
        end = voiced_end(pcm)
        pcm += bytes(32 * (120 if index % 3 == 0 else 520))
        pcm += bytes(-len(pcm) % 1280)

        def watch():
            import comtypes
            comtypes.CoInitializeEx(0)
            try:
                while not stop.is_set():
                    try:
                        item = self.browser.oracle()
                        point = (item.selected, item.count, item.y)
                        if not observed or observed[-1][1] != point:
                            observed.append((round((clock()-start)*1000), point))
                    except Exception:
                        pass  # An inconclusive sample cannot count as success.
                    stop.wait(.07)
            finally:
                comtypes.CoUninitialize()

        def report(event, detail):
            if event in ('audio','decoder'):
                for key, value in detail.items():
                    if key == 'kind':
                        continue
                    if detail.get('kind') == 'reset' and key != 'lock_ms':
                        continue
                    timings[key].append(value)
            elif event == 'whisper_ms':
                timings[event].append(detail)
            elif event == 'effect':
                effects.append((round((clock()-start)*1000), detail))
            elif event == 'decision':
                decisions.append({key: detail.get(key) for key in ('status','choice','ms')})

        start = clock()
        prior = superseded = None
        monitor = Thread(target=watch, daemon=True)
        monitor.start()
        try:
            if replace:
                prior, superseded = self.pending(*replace)
            pressed = clock()
            session = self.begin(report)
            # Gesture timestamps are supplied by the same clock as the PCM.
            if tap:
                self.key(False)
            for offset in range(0,len(pcm),1280):
                sleep(max(0., pressed+(offset+1280)/32000-clock()))
                if offset == 1280*12 and not tap:
                    self.key(True)  # physical auto-repeat simulation
                session.feed(pcm[offset:offset+1280])
            if tap:
                self.key(True, 'release')
                self.key(False)
            else:
                self.key(False, 'release')
            session.release()
            complete = session.done.wait(9)
            if not complete:
                session.cancel()
            sleep(.4)  # Chrome coalesces title updates.
        finally:
            stop.set()
            monitor.join(2)
            if self.last and not self.last.done.is_set():
                self.last.cancel()
            if monitor.is_alive():
                raise TimeoutError('Independent observer did not finish')
        after = read(self.browser)
        origin = before.selected, before.count, before.y
        observed.append((round((clock()-start)*1000), (after.selected, after.count, after.y)))
        changed = [(ms,p) for ms,p in observed
                   if p[:2] != origin[:2] or p[2] is not None and p[2] != origin[2]]
        already = correct(goal, before, before, self.previous)
        success = correct(goal, before, after, self.previous)
        if before.selected != after.selected:
            self.previous = before.selected
        fault = getattr(session, 'audio_fault', '')
        if prior:
            superseded.update(cancelled=prior.cancelled.is_set(), error=prior.error,
                              replacement_ms=round((pressed-start)*1000))
        if fault or session.error or not complete:
            outcome = 'audio_fault' if fault else 'interrupted'
        elif prior and (prior.audio_fault or prior.error):
            outcome = 'audio_fault' if prior.audio_fault else 'interrupted'
        elif prior and (superseded['effects'] or any(p[:2] != origin[:2] for _, p in observed)):
            outcome = 'wrong'
        elif prior and (already or not superseded['busy'] or not superseded['cancelled']
                        or not superseded['heard'] or 'stale' not in superseded['late']):
            outcome = 'replacement_unverified'
        elif (already and (changed or effects)) or len(effects) > 1:
            outcome = 'wrong'
        elif success and not already and (len(effects) != 1 or
                                          goal == 'down' and effects[0][1] != 'nudge-down'):
            outcome = 'wrong'
        elif success and already and goal != 'still' and session.status != 'done':
            outcome = 'miss'
        elif goal == 'still' and (not session.words or session.status not in ('ask', 'absent', 'blocked')):
            outcome = 'miss'
        elif success:
            outcome = 'correct'
        elif changed or effects:
            outcome = 'wrong'
        else:
            outcome = 'miss'
        for key, values in timings.items():
            self.stats[key].extend(values)
        self.results[group+'_'+outcome] += 1
        self.results['status_'+str(session.status)] += 1
        emit(group=group, n=index, mode='tap' if tap else 'hold', request=text,
             heard=session.words, voiced_end_ms=end, status=session.status,
             target=goal, already=already, outcome=outcome, error=session.error, fault=fault,
             before=origin, after=(after.selected, after.count, after.y), max_y=after.max_y,
             percent=after.percent, first_visible_after_voice_ms=(
                 changed[0][0]-round((pressed-start)*1000)-end if changed else None),
             effects=effects, decisions=decisions, superseded=superseded,
             maxima={k:round(max(v),3) for k,v in timings.items() if v})

    def fault(self, code):
        before = read(self.browser)
        # Deliberately hold the real transport lock to simulate overload.
        # No model result, selected target or browser effect is supplied.
        if not self.models.worker.lock.acquire(timeout=5):
            raise TimeoutError('Speech worker did not become available for the fault test')
        try:
            session = self.begin(lambda *args: None)
            if code == 'overflow':
                for _ in range(32):
                    session.feed(bytes(1280))
            elif code == 'stale':
                for _ in range(24):
                    session.feed(bytes(1280))
                    sleep(.04)
            else:
                session.frames.fail('device')
            self.keys.finish()
            self.key(False)
        finally:
            self.models.worker.lock.release()
        sleep(.35)
        after = read(self.browser)
        ok = session.cancelled.is_set() and session.audio_fault == code and correct('still', before, after)
        emit(group='fault', injected=code, detected=session.audio_fault, passed=ok)
        if not ok:
            self.results['fault_test_failure'] += 1
            session.cancel()

    def rapid(self, pcm):
        before = read(self.browser)
        prior, waits = [], []
        def report(event, data):
            if event == 'decoder':
                waits.append(data['lock_ms'])
        for _ in range(5):
            session = self.begin(report)
            prior.append(session)
            for i in range(6):
                sleep(.04)
                session.feed(pcm[i*1280:(i+1)*1280])
            self.key(True, 'cancel', 27)
            session.cancel()
            self.keys.finish()
            self.key(False)
        sleep(.4)
        after = read(self.browser)
        ok = correct('still',before,after) and all(s.cancelled.is_set() and not s.audio_fault for s in prior)
        emit(group='rapid', presses=len(prior), lock_ms_max=round(max(waits,default=0),3), passed=ok)
        if not ok:
            self.results['rapid_test_failure'] += 1


def main():
    cases = [(goal,text,phrase(text)) for goal,text in CASES]
    started = clock()
    models = Models(giga=True)
    emit(cold_models_ms=round((clock()-started)*1000))
    try:
        browser = Browser()
        try:
            bench = Bench(browser, models)
            for index, case in enumerate(cases,1):
                bench.trial(index,*case)
            bench.rapid(cases[0][2])
            for i, code in enumerate(('overflow','stale','device')):
                bench.fault(code)
                bench.trial(i+1, *cases[7 if i%2 == 0 else 1], group='recovery')
            # A new press must invalidate an actual pending tab change. The
            # replacement must move the original page to its opposite boundary.
            target = cases[1] if read(browser).y == 0 else cases[7]
            bench.trial(1, *target, group='replacement', replace=cases[0][1:])
            summary = {}
            for key, values in bench.stats.items():
                values = sorted(values)
                summary[key] = [round(values[ceil(len(values)*p)-1], 3) for p in (.5,.95,1)]
            emit(counts=dict(bench.results), samples={k:len(v) for k,v in bench.stats.items()},
                 p50_p95_max=summary)
            return int(bench.results['ordinary_correct'] != len(cases) or
                       bench.results['recovery_correct'] != 3 or
                       bench.results['replacement_correct'] != 1 or
                       bench.results['fault_test_failure'] or bench.results['rapid_test_failure'])
        finally:
            browser.close()
    finally:
        models.close()


if __name__ == '__main__':
    from next_trial import trial_owner
    with trial_owner():
        sys.exit(main())
