"""One-pass evaluation on synthetic arrays. A score never sends a tool call."""
from collections import Counter
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from learn import KINDS, fit, streams, measure, np, torch


def replay(model, episode):
    outputs, durations = measure(model, episode)
    ready = age = 0.
    calls, elapsed = [], []
    for at, decoder, e5, emitted in episode.ticks:
        age = max(age, ready-at)
        ready = max(ready, at)+decoder+e5
        if emitted:
            n = len(calls)
            ready += durations[n]
            calls.append((at,ready,episode.texts[n],outputs[n]))
            elapsed.append(ready-at)
    assert len(calls) == len(outputs)
    return episode, calls, durations, elapsed, age


def pairs(result, variant=0, reserve=0.):
    # A proposal on an old transcript never survives a newer publication.
    # Conservatively end each opportunity at the next acoustic emission,
    # even if it might repeat the same text.
    episode, calls, _, _, _ = result
    meta = episode.meta
    previous = None
    for j,(at,ready,text,output) in enumerate(calls):
        stop = calls[j+1][1] if j+1 < len(calls) else meta['end']
        target, score = output[variant] if variant < 2 else (episode.target,output[2])
        if not text or not 1 <= target <= 5:
            previous = None
            continue
        if previous is not None:
            before, index, then = previous
            if index == target and text == before:
                previous = text,target,min(then,score)
                continue
            deadline = min(meta['end'], stop)
            if (index == target and text.startswith(before) and len(text)>len(before)
                    and ready+reserve < deadline):
                yield ready+reserve, target, min(score,then), deadline
        previous = text,target,score


def classify(episode, at, index):
    m = episode.meta
    if m['kind'] not in ('yes','no'):
        return 'control'
    if m['kind'] == 'no' and m['first'] < 0:
        return 'risk'
    if index != episode.target:
        return 'wrong'
    if at < m['first']:
        return 'premature'
    if m['kind'] == 'yes':
        return 'correct'
    return 'withdrawn' if at >= m['first']+m['gap'] else 'before_change'


def threshold(cal, variant):
    # Calibrate with the optimistic immediate clock, before the UI reserve.
    bad = [.5]
    for r in cal:
        for at, idx, score, deadline in pairs(r, variant):
            if classify(r[0],at,idx) not in ('correct','before_change'):
                bad.append(score)
            elif (r[0].meta['kind']=='no'
                  and r[0].meta['first']+r[0].meta['gap'] < deadline):
                bad.append(score)
        if variant==0 and r[0].meta['kind']=='yes':
            bad.extend(score for _,_,score,_ in pairs(r,1))
    return max(bad)


def summary(results, gate, reserve, variant):
    counts, leads, lags, gaps = Counter(), [], [], Counter()
    for r in results:
        found = set()
        m = r[0].meta
        for at,idx,score,deadline in pairs(r,variant,reserve):
            if score <= gate:
                continue
            kind = classify(r[0],at,idx)
            if (m['kind']=='no' and m['first']>0
                    and at < m['first']+m['gap'] < deadline):
                found.add('spans_change')
            if kind == 'correct' and kind not in found:
                leads.append(m['end']-at)
                gaps[m['gap']] += 1
                if m['first'] > 0:
                    lags.append(at-m['first'])
            found.add(kind)
        if variant == 0 and m['kind']=='yes':
            if any(s > gate for _,_,s,_ in pairs(r,1,reserve)):
                found.add('removed')
        if found - {'correct','before_change'}:
            found.add('unsafe')
        counts.update(found)
    def median(values):
        return round(float(np.median(values)),2) if values else None
    return dict(counts=dict(counts),lead_ms=median(leads),lag_ms=median(lags),gaps=dict(gaps))


def report(**kw):
    print(json.dumps(kw, allow_nan=False),flush=True)


def evaluate(model, rows, mode, label, gates):
    scores = [replay(model,r) for r in rows]
    if gates is None:
        gates = {k:threshold(scores,k) for k in (0,2)}
    def metrics(values):
        return [round(float(v),3) for v in np.percentile(values,[50,95,100])]
    report(model=label, mode=mode, n=len(scores), age_ms=max(r[4] for r in scores),
           service_ms=metrics([v for r in scores for v in r[3]]),
           head_ms=metrics([v for r in scores for v in r[2]]),
           title_preparation_ms=metrics([r.meta['context_ms'] for r in rows]),
           gates=gates)
    for variant, name in ((0,'ranked'),(2,'ideal-address')):
        for rule, gate in (('ordinary',.5),('strict',gates[variant])):
            for reserve in (0.,150.):
                report(model=label,mode=mode,choice=name,gate=rule,reserve=reserve,
                       **summary(scores,gate,reserve,variant))
    return gates


def main(run):
    started = time.perf_counter()
    rows = streams('train')
    train = [r for r in rows if r.meta['scene']%24 < 20]
    cal = [r for r in rows if r.meta['scene']%24 >= 20]
    assert len(train)==200 and len(cal)==40
    heads = []
    for fused in (False,True):
        name = 'fusion' if fused else 'text'
        t = time.perf_counter()
        model = fit(train,fused)
        report(model=name, train_s=round(time.perf_counter()-t,2))
        gates = evaluate(model,cal,'cal',name,None)
        heads.append((model,name,gates))
    if run:
        for mode in ('held','single'):
            cases = streams(mode)
            assert len(cases) == 16*len(KINDS)
            for model,name,gates in heads:
                evaluate(model,cases,mode,name,gates)
    report(seconds=round(time.perf_counter()-started,2), threads=torch.get_num_threads())


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in (['--cal'], ['--run'])
    main(sys.argv[1]=='--run')
