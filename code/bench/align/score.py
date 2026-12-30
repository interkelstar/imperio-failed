"""Evaluate without directions, current state, prior state, or an oracle count."""
from collections import Counter
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit


def readout(output):
    import numpy as np
    rank,state,length = map(np.array,output)
    count = int(length.argmax())
    order = rank.argmax(1)
    value = state.argmax(1)
    items = sorted((int(k),i) for i,k in enumerate(order) if k)
    if not items or [k for k,_ in items]!=list(range(1,count+1)):
        return []
    if not np.array_equal(order>0,value>0):
        return []
    return [[i,int(value[i])-1] for _,i in items]


def score(name):
    rows = [json.loads(v) for v in (fit.HERE.parent/'binding/held.jsonl').read_text('utf8').splitlines()]
    assert len(rows)==24
    seen = {fit.roles.normalize(v['speech']) for v in fit.corpus()}
    assert not any(fit.roles.normalize(r['text']) in seen for r in rows)
    predict = fit.fit(name)
    import numpy as np
    stats = Counter()
    costs = []
    for i,r in enumerate(rows):
        gold = [[k,v] for k,v in zip(r['targets'],r['orders'],strict=True)]
        valid = None not in r['targets']
        labels = r['labels']
        variants = []
        start = time.perf_counter()
        for ids in (list(range(5)),list(reversed(range(5))),[4,1,3,0,2]):
            decision = predict(r['text'],[labels[k] for k in ids])
            variants.append([[ids[k],bit] for k,bit in readout(decision)])
        costs.append((time.perf_counter()-start)*1000)
        only = variants[0]
        accepted = only if variants.count(only)==len(variants) else []
        gone = []
        if accepted and accepted==gold:
            for index,_ in gold:
                remaining = [v for k,v in enumerate(labels) if k!=index]
                gone.append(readout(predict(r['text'],remaining)))
        stats.update(raw_exact=int(only==gold),raw_wrong=int(bool(only) and only!=gold),
                     accepted=int(bool(accepted)),correct=int(gold==accepted),
                     wrong=int(bool(accepted) and gold!=accepted),
                     blocked=int(not accepted and not valid),
                     removed=int(any(gone)))
        print(i,variants,gone,flush=True)
    print(dict(stats))
    print('three_order_ms',np.percentile(costs,[50,95,100]))


if __name__ == '__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    score(*sys.argv[1:])
