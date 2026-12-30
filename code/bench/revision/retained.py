"""Bounded evidence retention, with no change of candidate or dispatch authority.

Require a prior raw match that was completed on a word boundary. Re-evaluate
every extension on its full text. Require the exact same winner under both
mean rankings, both contrastive views and both MaxSim views, and the original
distance and separation policy on both contrastive scores. The earlier raw
hypothesis can establish a boundary only within an unbroken run of these
agreements. Compare with retaining all such hypotheses in the last eight.
"""
from pathlib import Path
import sys
import json
from time import perf_counter as clock
sys.path.insert(0,str(Path(__file__).parent))
import late_match as lm
from desk_session import freeze, presentation


def boundary(prior, newer):
    if not newer.startswith(prior):
        return False
    extra = newer[len(prior):].lstrip('.,!?…:;')
    return extra and extra[0].isspace() and any(ch.isalnum() for ch in extra)


def trial(encoder, tabs, windows, final):
    scene = lm.Scene(tabs)
    started = clock()
    index = lm.TabIndex.create(scene, encoder, lambda:True)
    base_prep = 1000*(clock()-started)
    views = lm.Local(index.mini,index.names),lm.Local(index.retrieval,index.topics)
    prep = 1000*(clock()-started)
    traces = [lm.Replay() for _ in lm.METHODS]
    times = []
    anchors = {}
    keep = []
    for text, window in [*windows, (final,None)]:
        started = clock()
        base = index.rank([text],lambda:True)[text]
        base_ms = 1000*(clock()-started)
        _,both,_ = lm.supplement(index,views,base)
        if freeze(text) or presentation(text) or '?' in text:
            both = base = None
            anchors.clear()
        if keep and not text.startswith(keep[-1]):
            anchors.clear()
            keep.clear()
        keep.append(text)
        if len(keep)>8:
            anchors.pop(keep.pop(0),None)
        if base:
            anchors[text]=base,True
        for anchor,(goal, valid) in tuple(anchors.items()):
            anchors[anchor]=goal,valid and goal==both
        def extend(strict):
            return base or (both if any(boundary(words,text) and candidate==both and (valid or not strict)
                                       for words,(candidate,valid) in anchors.items()) else None)
        choices = base, both, extend(False), extend(True)
        total = 1000*(clock()-started)
        if window is None:
            break
        times.append((base_ms,total))
        for i,(tracker,item) in enumerate(zip(traces,choices)):
            tracker.push(scene,text,item,window,total if i else base_ms)
    return traces, choices, times, (base_prep,prep)


if __name__ == '__main__':
    lm.METHODS = 'raw','extended','bounded','continuous'
    lm.trial = trial
    lm.main()
