"""Observe partial proposals on a disclosed, isolated installed regression only.

No action, ASR result or judgment is replaced. Do not use this observer for
daily sessions. No transcript, caption or spoken answer in the sidecar.
"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
TEST = ROOT/'bench/flow_holdout'
WORK = ROOT/'.local/flow_holdout'


def require(condition):
    if not condition:
        raise RuntimeError('Unexpected trial input or incomplete observation')


def files(folder):
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in folder.glob('*.py')}


def record_trial(coordinator):
    import desk_session as d
    import desk_match as dm
    require(Path(d.__file__).resolve() == APP/'src/desk_session.py')
    require(Path(dm.__file__).resolve() == APP/'src/desk_match.py')
    original = coordinator.Direct.run
    infer, plan = d.Session._infer, d.plan
    publish, preview = d.Session._publish, d.Session._preview
    match, apply = dm.TabTracker.match, d.Session._apply
    rank = dm.TabIndex.rank
    source = d.Session._check_source
    result = {}

    def record(driver, trial, memory):
        points = []
        def mark(kind, **fields):
            points.append(dict(t=trial.now(), kind=kind, **fields))

        def speak(session, *args, **kwargs):
            old = session.speech
            publish(session, *args, **kwargs)
            now = session.speech
            if now != old:
                mark('asr', revision=now.revision, epoch=now.epoch, sealed=now.sealed,
                     formed=now.formed, turn=now.turn, quoted=now.quoted,
                     veto=d.freeze(now.words) or '?' in now.words)

        def producer(session):
            def probe(engine, words, history, valid, partial, **kwargs):
                sample = session.speech
                revision = sample.revision if words == sample.words else None
                mark('begin', revision=revision)
                def announce(orders):
                    # Only the first uniquely resolved tool for this call.
                    nonlocal announced
                    if not announced:
                        announced = True
                        fresh = session.speech
                        mark('tool', op=orders[0].op, revision=revision,
                             live=revision is not None and sample.same_input(fresh)
                             and sample.epoch == session.epoch, latest=fresh.revision)
                    return partial(orders)
                announced = False
                try:
                    output = plan(engine, words, history, valid, announce, **kwargs)
                except InterruptedError:
                    mark('cancel', revision=revision, latest=session.speech.revision)
                    raise
                mark('complete', revision=revision, latest=session.speech.revision)
                return output
            with patch.object(d, 'plan', probe):
                return infer(session)

        def lookup(index, parts, current, retain=None):
            ready = rank(index, parts, current, retain)
            mark('ranking', returned=len(ready), winners=sum(bool(v) for v in ready.values()))
            return ready

        def binding(tracker, *args, **kwargs):
            value = match(tracker,*args,**kwargs)
            mark('binding', found=bool(value))
            return value

        seen = set()
        def proposal(session, draft, bound, completed, *args):
            prior = draft.prior
            step = len(completed)
            if draft.source.same_input(bound) and len(draft.orders)>step:
                key = (bound.revision,step,draft.orders,draft.complete)
                if key not in seen:
                    seen.add(key)
                    agrees = bool(prior and prior.source.turn == bound.turn
                                  and prior.source.epoch == bound.epoch
                                  and prior.orders[:step+1] == draft.orders[:step+1]
                                  and d.extension(prior.source.words, bound.words))
                    mark('preview', revision=bound.revision, number=step, op=draft.orders[step].op,
                         agrees=agrees, complete=draft.complete, sealed=bound.sealed)
            return preview(session,draft,bound,completed,*args)

        def scoped(session, before, bound, valid, **kwargs):
            mark('source', revision=bound.revision)
            return source(session, before, bound, valid, **kwargs)

        def act(session, action, before, current):
            mark('apply', op=action.op, revision=session.speech.revision)
            return apply(session, action, before, current)

        with ExitStack() as stack:
            for owner, name, fun in ((d.Session,'_publish',speak), (d.Session,'_infer',producer),
                                     (d.Session,'_preview',proposal), (d.Session,'_check_source',scoped),
                                     (d.Session,'_apply',act), (dm.TabTracker,'match',binding),
                                     (dm.TabIndex,'rank',lookup)):
                stack.enter_context(patch.object(owner,name,fun))
            row, previous = original(driver, trial, memory)
        require(trial.case.key not in result and row.get('full_audio'))
        result[trial.case.key] = sorted(points, key=lambda p:p['t'])
        return row, previous
    return patch.object(coordinator.Direct,'run',record), result


def summarize(row, points):
    live = [p for p in points if p['t'] < row['speech_end']]
    tools = [p for p in live if p['kind']=='tool']
    exact = [p for p in tools if p['live']]
    pairs = [p for p in live if p['kind']=='preview' and p['agrees'] and not p['number']]
    return dict(pre_end=dict(Counter(p['kind'] for p in live)),
                tools=dict(Counter(p['op'] for p in tools)), exact=dict(Counter(p['op'] for p in exact)),
                pairs=sorted({(p['revision'],p['op']) for p in pairs}),
                ranked=sum(p['winners'] for p in live if p['kind']=='ranking'),
                matches=sum(p['found'] for p in live if p['kind']=='binding'),
                early=row['early'], ok=row['ok'])


def main():
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    require(Path(sys.executable).resolve()==APP/'.local/py/python.exe')
    expected = files(TEST)
    # The independent offline reviewer is deliberately outside the runtime.
    expected.pop('review.py')
    require(WORK.resolve()==WORK and files(WORK)==expected)
    require(sys.argv[1:] in (['--check'], ['--live']))
    code = runpy.run_path(str(WORK/'score.py'))
    coordinator = code['c']
    require(Path(coordinator.__file__).resolve()==ROOT/'bench/acceptance/controller.py')
    patcher, records = record_trial(coordinator)
    if sys.argv[1:] == ['--check']:
        require(coordinator.verify_imports())
        print('Ready to observe the installed synthetic regression')
        return
    before = set(WORK.glob('trial-*.jsonl'))
    with patcher:
        code['run']()
    journal, = set(WORK.glob('trial-*.jsonl'))-before
    manifest = json.loads(journal.with_suffix('.manifest.json').read_bytes())
    raw = journal.read_bytes()
    require(manifest['packaged'] and manifest['complete'] and manifest['sha256']==sha256(raw).hexdigest())
    rows = [json.loads(line) for line in raw.splitlines()]
    require(list(records)==manifest['cases']==[r['case']['key'] for r in rows])
    summary = {}
    for key, row in zip(records, rows):
        summary[key] = summarize(row,records[key])
        print(key, json.dumps(summary[key]))
    target = ROOT/'.local/timeline'
    target.mkdir(exist_ok=True)
    with (target/(journal.stem+'.json')).open('x',encoding='utf-8') as stream:
        json.dump(dict(observer=sha256(Path(__file__).read_bytes()).hexdigest(),
                       journal=manifest['sha256'], summary=summary, records=records), stream)
    print(journal)


if __name__ == '__main__':
    main()
