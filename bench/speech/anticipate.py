"""Compute a speech-only prediction ahead of ASR on synthetic development PCM.

The prediction has no path to a proposal outside a second, normal invocation
of the speech planner with exactly that input. Never alter the real ASR text,
authority epochs, ranking, focus, history, gesture, policy or verification.
"""
from pathlib import Path
import sys
import json
from threading import local
from time import monotonic
from unittest.mock import patch
import subprocess
import runpy

import next_giga

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))


class Draft(next_giga.DesktopDecoder):
    def feed(self, pcm):
        from forecast import branch
        if not self.stream._samples:
            self.started = monotonic()
        text = super().feed(pcm)
        preview = ''
        # A late serial branch would slow the actual recognizer. Use the
        # original packet rate to drop work, never to mark speech complete.
        eligible = not relay or monotonic()-self.started < self.stream._samples/16000
        if eligible and self.stream._samples >= 5120 and self.stream._samples % 2560 == 0:
            preview = branch(self)
        # Only the test reader unwraps this response. The actual text and
        # complete word offsets are always those of the unmodified decoder.
        return json.dumps([text,preview], ensure_ascii=False)


relay = '--relay' in sys.argv
if __name__ == '__main__' and sys.argv[1:2] == ['--desktop']:
    next_giga.DesktopDecoder = Draft
    next_giga.serve(True)
    raise SystemExit


import desk_session as runtime
from desk_intent import BROWSER

state = local()
raw = next_giga.Stream
normal = runtime.plan
original = runtime.Session._infer
publish = runtime.Session._publish
launch = subprocess.Popen
counts = dict(probe=0, hit=0, reject=0, superseded=0, pending=0)


class Reader(raw):
    def _accept(self, size, reply):
        state.span = None
        if size > 0:
            text, preview = json.loads(reply[0])
            state.span = text.strip(), preview.strip()
            reply = text.strip(), *reply[1:]
        return super()._accept(size,reply)


def open_child(argv, *args, **kw):
    if (isinstance(argv,list) and argv[-2:] == [str(Path(next_giga.__file__).resolve()),'--desktop']):
        argv = [*argv[:-2],str(Path(__file__).resolve()),'--desktop']
        if relay:
            argv.append('--relay')
    return launch(argv,*args,**kw)


def speech(s, text, sealed, epoch, formed=None):
    span = getattr(state,'span',None)
    if span and not sealed and span[0] and span[0] == text.strip() and (
            span[1].startswith(span[0]) and len(span[1])>len(span[0])):
        s.ahead = (epoch, s.turn, runtime.automatic_text(text), span[1])
    elif relay and not sealed and span and getattr(s,'ahead',None) and (
            s.ahead[:2] == (epoch,s.turn) and s.ahead[3].startswith(text.strip())
            and len(text.strip()) < len(s.ahead[3]) and text.strip().startswith(s.ahead[2])):
        # A partial word can bridge two snapshots of the same spoken prefix.
        # It may schedule a new computation but never consume a partial hit.
        s.ahead = (epoch,s.turn,runtime.automatic_text(text),s.ahead[3])
    elif (sealed or not span or not getattr(s,'ahead',None)
          or s.ahead[:3] != (epoch,s.turn,runtime.automatic_text(text))):
        s.ahead = None
    publish(s,text,sealed,epoch,formed)


def infer(s):
    """Use a single lease to precompute only the very first tool."""
    state.session = s
    try:
        original(s)
    finally:
        state.session = None


def schedule(engine, words, history, valid, partial, *, context='', location=None):
    s = state.session
    first = s.speech
    def fallback():
        return normal(engine,words,history,valid,partial,context=context,location=location)
    if (first.words!=words or first.sealed or s.count or context!=BROWSER or first.quoted
            or s.released.is_set() or runtime.freeze(words) or '?' in words or not valid()):
        return fallback()
    key = first.epoch,first.turn,words,history,context,location
    cached = getattr(s,'cached',None)
    if cached and cached[0]==key:
        s.cached = None
        if s.speech.same_input(first) and valid() and not s.released.is_set():
            counts['hit'] += 1
            partial(cached[1])
            # This was one complete initial tool, never a complete plan.
            # Let the normal producer keep it only as a past witness.
            raise InterruptedError
    future = getattr(s,'ahead',None)
    if (not future or future[:3]!=key[:3] or getattr(s,'tried',None)==future):
        return fallback()
    projected = future[-1]
    if (not projected.startswith(words) or runtime.freeze(projected)
            or any(c in projected for c in '?«»"“”„') or ': ' in projected):
        return fallback()
    s.tried = future
    counts['probe'] += 1
    def useful():
        latest = s.speech
        return (not s.done.is_set() and not s.released.is_set() and not s.count
                and s.epoch == first.epoch == latest.epoch and first.turn == latest.turn
                and not latest.sealed and not latest.quoted and not runtime.freeze(latest.words)
                and latest.words.startswith(words) and projected.startswith(latest.words))
    def remember(orders):
        if useful() and orders:
            if orders[0].op in (*runtime.EARLY,'tab'):
                s.cached = ((first.epoch,first.turn,projected,history,context,location),orders[:1])
                counts['pending'] += 1
            else:
                counts['reject'] += 1
        raise InterruptedError
    try:
        normal(engine,projected,history,useful,remember,context=context,location=location)
    except InterruptedError:
        if not useful():
            counts['superseded'] += 1
    raise InterruptedError


if __name__ == '__main__':
    assert Path(runtime.__file__).resolve().parent == ROOT/'src'
    if sys.argv[-1:] == ['--relay']:
        relay = True
        sys.argv.pop()
    assert sys.argv[1:] in (['short'],['long'])
    try:
        with patch.object(next_giga,'Stream',Reader), patch.object(subprocess,'Popen',open_child), \
                patch.object(runtime.Session,'_publish',speech), patch.object(runtime.Session,'_infer',infer), \
                patch.object(runtime,'plan',schedule):
            if sys.argv[1]=='short':
                sys.path.insert(0,str(ROOT/'bench/continuous'))
                import check
                raise SystemExit(0 if check.run(check.ROOT,260158,[]) else 1)
            script = ROOT/'.local/dev-flow/score.py'
            sys.argv = [str(script),'--trial']
            runpy.run_path(str(script),run_name='__main__')
    finally:
        print('forecast counts',counts,flush=True)
