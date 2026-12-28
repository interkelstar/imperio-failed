"""Instrument named tab corroboration exclusively on the synthetic source regression."""
from pathlib import Path
import runpy
import sys
import time
from unittest.mock import patch

import desk_session as runtime
from desk_match import TabTracker

root = Path(__file__).resolve().parents[2]
assert Path(runtime.__file__).resolve().parent == root/'src'
planner = runtime.plan
matcher = TabTracker.match
preview = runtime.Session._preview
rank = runtime.Session._rank


def emit(kind,*args):
    print(round(time.monotonic()*1000),kind,*args,flush=True)


def timed(engine, words, history, valid, partial, **kw):
    before = time.monotonic()
    def report(orders):
        emit('tool',round(1000*(time.monotonic()-before)),len(words),*orders)
        partial(orders)
    return planner(engine,words,history,valid,report,**kw)


def match(self, scene, prior, latest):
    target = matcher(self,scene,prior,latest)
    snapshot = self._scores
    def status(phrase):
        if not snapshot or phrase not in snapshot[-1]:
            return 'absent'
        return 'match' if snapshot[-1][phrase] else 'rejected'
    emit('evidence',len(prior),len(latest),status(prior),status(latest),bool(target))
    return target


def check(session,draft,bound,completed):
    if (draft.orders and draft.orders[0].op=='tab' and bound.same_input(draft.source) and
            not completed):
        message = (len(bound.words), bound.quoted, runtime.freeze(bound.words),
                   draft.prior and (len(draft.prior.source.words), *map(str,draft.prior.orders)))
        if getattr(session,'announced',None)!=message:
            emit('live',*message)
            session.announced = message
    return preview(session,draft,bound,completed)


def track(session):
    previous = None
    def wake():
        nonlocal previous
        snapshot = session.tabs._scores
        if snapshot and (new := list(snapshot[-1])[-1]) != previous:
            emit('rank',len(new),bool(snapshot[-1][new]),session.speech.quoted)
            previous = new
        real_wake()
    real_wake = session.wake.set
    # Observe publications from the tracker only. Never log text or names.
    run = session.tabs.run
    with patch.object(session.tabs,'run',lambda scene, model, valid, _:
                      run(scene, model,valid,wake)):
        return rank(session)


if __name__ == '__main__':
    script = root/'.local/dev-flow/score.py'
    sys.argv = [str(script),'--trial']
    with patch.object(runtime,'plan',timed), patch.object(TabTracker,'match',match), \
            patch.object(runtime.Session,'_preview',check), patch.object(runtime.Session,'_rank',track):
        runpy.run_path(str(script),run_name='__main__')
