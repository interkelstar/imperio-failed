"""Instrument the speech proposal pipeline for timing only. Use synthetic fixtures."""
from pathlib import Path
import sys
from time import monotonic as clock
from functools import partial
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'continuous'))
import check
import desk_session
import desk_engine

project = desk_session.plan
publish = desk_session.Session._publish
start = clock()


def stamp(*args):
    print(round((clock()-start)*1000), *args, flush=True)


def observed(self, *args, **kwargs):
    global start
    old = self.speech
    publish(self, *args, **kwargs)
    if self.speech != old:
        if not old.words:
            start = clock()
        stamp('speech', self.speech.revision, self.speech.formed, round(1000*(clock()-self.last_voice)),
              'end' if self.speech.sealed else '',self.speech.words)


def timed(engine, words, history, valid, partial, **kw):
    before = clock()
    def report(orders):
        stamp('proposal',round(1000*(clock()-before)),*orders)
        partial(orders)
    stamp('start',words)
    try:
        result = project(engine, words, history, valid, report, **kw)
        stamp('complete',engine.ttft_ms,engine.ms,engine.usage.get('prompt_n'),*result)
        return result
    except InterruptedError:
        stamp('interrupted',round(1000*(clock()-before)))
        raise


if __name__ == '__main__':
    keys = sys.argv[1:]
    device = 'cpu' if '--cpu' in keys else 'auto'
    with patch.object(desk_session.Session, '_publish', observed), patch.object(desk_session,'plan', timed), \
            patch.object(desk_engine, 'Engine', partial(desk_engine.Engine, backend=device)):
        check.run(check.ROOT, 25319, [k for k in keys if k != '--cpu'])
