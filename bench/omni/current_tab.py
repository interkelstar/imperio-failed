"""Causal CPU intent and live dual ranking, with or without a Gemma witness.

Synthetic PCM only. No observation, activation, real HWND, decision loop
or actuator. A virtual tab strip uses the supplied names verbatim. Counts
are upper bounds before UIA, application policy or effects. No answer,
action or training label can be supplied by the observations.
"""
from pathlib import Path
from contextlib import closing
from collections import Counter
import json
from statistics import median
import sys
import time
from threading import Thread
from unittest.mock import patch

import desk_session as d
from desk_access import Scene, Item, Window
from desk_resident import Engine, screen_models, Worker
from desk_intent import PRIME
sys.path.insert(0,str(Path(__file__).parent))


def material(group):
    if group == 'named':
        from fresh import samples
        yield from samples('named')
    else:
        import grounded
        for series in grounded.PINS:
            yield from grounded.audio(series,[s for s in grounded.cases(series) if s.cuts])


def trial(spec, wave, worker, engine, retrieval, head):
    items = tuple(Item((i,), 'TabItem', name, (90*i, 1, 90*i+85, 32),
                       True, True, frozenset({'SelectionItem'}), selected=i==spec.active)
                  for i,name in enumerate(spec.titles))
    win = Window(0, 0, 'chrome.exe', 'Chrome_WidgetWin_1')
    scene = Scene(win, '', items, time.monotonic())
    assert scene.tabs == items and spec.active < len(items)
    def now():
        return round((time.monotonic()-start)*1000,2)

    ages, faults, witnesses, marks, publications = [],[],[],[],{}
    def record(event, data):
        if event == 'audio':
            ages.append(data['age_ms'])
        if event in ('fault','audio_fault','ranking'):
            faults.append((event,str(data)))
        if event == 'speech':
            publications[session.speech.revision]=now()

    session=d.Session(win,worker,lambda:(engine,retrieval),report=record)
    session.scene=scene
    normal=d.plan

    def trace(model,words,history,valid,partial,**kwargs):
        source=session.speech
        announced=False
        def emit(orders):
            nonlocal announced
            if (not announced and source.words==words and valid() and not source.sealed):
                announced=True
                witnesses.append((now(),source,orders[0].op))
            return partial(orders)
        return normal(model,words,history,valid,emit,**kwargs)

    def monitor():
        # Latest-only intent worker. No queue of CPU tasks. A stale
        # computation cannot supply even the previous CPU witness.
        last=None
        recent=[]
        counted=set()
        while not session.released.is_set():
            session.wake.wait(.004)
            session.wake.clear()
            view=session.speech
            if not view.words or view.sealed or view.quoted or view.lost_guard or view.epoch!=session.epoch:
                last=None
                recent.clear()
                continue
            if last!=view:
                if (not last or last.turn!=view.turn or last.epoch!=view.epoch
                        or last.revision+1!=view.revision or not view.words.startswith(last.words)):
                    recent.clear()
                last=view
                if (not head.clear(view.words) or head(view.words)<=0
                        or session.speech!=view or view.epoch!=session.epoch):
                    recent.clear()
                    continue
                recent=[*recent[-7:],view]
            if not recent or recent[-1]!=view:
                continue
            for old in reversed(recent[:-1]):
                if not d.extension(old.words,view.words):
                    continue
                item=session.tabs.match(scene,old.words,view.words)
                if not item:
                    continue
                # A GPU request is a corroborator only. It may have finished
                # after its own text changed but must predate the use of
                # the current independently classified, still-live revision.
                support=[p for p in witnesses if p[1] in recent[:-1] and
                         d.extension(p[1].words,view.words)]
                paired=bool(support and support[-1][2]=='tab' and
                            session.tabs.match(scene,support[-1][1].words,view.words)==item)
                if (session.speech!=view or view.epoch!=session.epoch or session.released.is_set()):
                    break
                key=(view.revision,paired)
                if key not in counted:
                    counted.add(key)
                    marks.append((now(),view.revision,item.uid[0],paired))
                if paired:
                    break

    threads=[Thread(target=session._safe,args=(work,)) for work in
             (session._listen, session._rank, session._infer, monitor)]
    pcm=wave+bytes(-len(wave)%1280)
    with patch.object(d,'plan',trace):
        start=time.monotonic()
        try:
            for t in threads:
                t.start()
            for at in range(0,len(pcm),1280):
                time.sleep(max(0,(at+1280)/32000-(time.monotonic()-start)))
                session.feed(pcm[at:at+1280])
            session.release()
            if not session.flushed.wait(4):
                raise RuntimeError(('flush',faults))
        finally:
            session.cancel()
            for t in threads:
                t.join(10)
                assert not t.is_alive()
    assert not session.sent and not faults and len(ages)==len(pcm)//1280 and max(ages)<=850, (ages,faults)
    windows=[(round(spec.end-at,1),round(min(spec.end,publications.get(rev+1,spec.end))-at,2),tab,pair)
             for at,rev,tab,pair in marks if at<spec.end and at<publications.get(rev+1,spec.end)]
    row=dict(key=spec.key,group=spec.kind,expected=spec.target,age=round(max(ages),1),frames=len(ages),
             available=windows,tools=Counter(p[2] for p in witnesses if p[0]<spec.end),digest=spec.digest)
    session.discard()
    engine.forget()
    return row


def report(rows):
    for pair in (False,True):
        counts=Counter()
        risk=[]
        slack=[]
        for r in rows:
            expected=r['expected']
            counts['stay' if expected is None else 'visit']+=1
            samples=[p for p in r['available'] if not pair or p[-1]]
            if any(p[2]!=expected for p in samples):
                risk.append(r['key'])
                counts['risk_'+r['group']]+=1
            elif samples:
                counts['clean']+=1
                counts['room100']+=max(p[1] for p in samples)>100
                slack.append(samples[0][1])
        print('summary',pair,dict(counts),risk,'slack',median(slack) if slack else None,flush=True)


if __name__ == '__main__':
    assert sys.argv[1:] in (['named'],['prior'])
    assert sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode
    from fresh import Head
    from win32api import GetLastError
    import win32event
    owner=win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    assert GetLastError()!=183
    try:
        clips=list(material(sys.argv[1]))
        assert len(clips)==(48 if sys.argv[1]=='named' else 29)
        head=Head()
        retrieval=screen_models()
        with closing(Worker(desktop=True)) as worker, Engine() as engine:
            engine.prime(PRIME)
            rows=[]
            for spec,pcm in clips:
                row=trial(spec,pcm,worker,engine,retrieval,head)
                rows.append(row)
                print(json.dumps(row),flush=True)
            report(rows)
    finally:
        owner.Close()
