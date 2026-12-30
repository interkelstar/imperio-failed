"""Speech-in, visible-state-out. Only generated 16 kHz PCM and an isolated foreground."""
import audioop
from contextlib import ExitStack
from time import sleep, monotonic
from threading import Thread
from unittest.mock import patch
import sys
import json

from check_desktop_browser import Browser
from next_giga import Worker
from desk_resident import screen_models
from desk_engine import Engine
from desk_intent import PRIME
from desk_session import Session
import desk_session


def sound(text, pause=0, rate=1.):
    from next_clips import phrase, voiced_end
    def generate(words):
        data = phrase(words)
        end = voiced_end(data)
        start = next(i for i in range(0, end, 10) if audioop.rms(data[i*32:(i+10)*32], 2) > 100)
        trimmed = data[start*32:end*32]
        return audioop.ratecv(trimmed, 2, 1, int(16000*rate), 16000, None)[0]
    return bytes(32*100) + bytes(32*pause).join(map(generate, text.split('|'))) + bytes(32*60)


def trial(b, worker, intelligence, pcm, memory=None, stop=None):
    baseline, peak, events = monotonic(), 0, []
    def report(name, data):
        nonlocal peak
        if name == 'audio':
            peak = max(peak, data['age_ms'])
        elif name != 'decoder':
            events.append((round(1000*(monotonic()-baseline)), name, data))
    if not b.window.valid():
        raise RuntimeError('Test focus lost')
    s = Session(b.window, worker, intelligence, memory=memory, report=report)
    def watch():
        last = ''
        while not s.done.is_set() or monotonic()-baseline < len(pcm)/32000:
            title = b.title()
            if title != last:
                report('visible', title)
                last = title
            sleep(.008)
        sleep(.25)
        if b.title() != last:
            report('visible', b.title())
    t = Thread(target=watch)
    t.start()
    execute = desk_session.execute
    def scoped(access, before, action, *args, **kwargs):
        if (before.window != b.window or action.op not in
                ('tab', 'new', 'up', 'down', 'bottom', 'top', 'pageup', 'pagedown', 'reveal', 'inspect')):
            raise RuntimeError('Out of test scope')
        return execute(access, before, action, *args, **kwargs)
    scope = ExitStack()
    scope.enter_context(patch.object(desk_session, 'execute', scoped))
    scope.enter_context(patch('desk_ground.inventory', return_value=[]))
    s.begin()
    try:
        for i in range(0, len(pcm), 1280):
            if s.done.is_set():
                break
            if stop and i//32 >= stop:
                s.cancel()
                break
            s.feed(pcm[i:i+1280])
            sleep(max(0., baseline+(i+1280)/32000-monotonic()))
        s.release()
        active = (i+10 for i in range(0, len(pcm)//32, 10)
                  if audioop.rms(pcm[i*32:(i+10)*32], 2) > 100)
        report('end', max(active, default=0))
        if not s.done.wait(timeout=31):
            raise TimeoutError
    finally:
        s.cancel()
        s.join()
        scope.close()
        t.join()
    print(json.dumps([s.outcome, s.message, round(peak), events], ensure_ascii=False), flush=True)
    return s


def main():
    voices = sys.argv[1:] or [
        'перейди на следующую вкладку и промотай до самого конца',
        'поднимись в начало страницы',
        'открой новую вкладку|вернись на предыдущую',
        'перейди на вторую вкладку нет на третью',
        'не надо открывать новую вкладку',
        'покажи вкладку про полевые цветы',
    ]
    clips = [sound(text, pause=100) for text in voices]
    with ExitStack() as stack:
        worker = Worker(desktop=True)
        stack.callback(worker.close)
        retrieval = screen_models()
        engine = stack.enter_context(Engine())
        engine.prime(PRIME)
        b = stack.enter_context(Browser())
        memory = None
        for clip in clips:
            result = trial(b, worker, lambda: (engine, retrieval), clip, memory)
            memory = result.memory
            engine.forget()


if __name__ == '__main__':
    main()
