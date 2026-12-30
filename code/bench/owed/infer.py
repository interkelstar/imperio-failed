"""Evaluation of the post-visit obligation alone on new whole synthetic audio."""
from collections import Counter
import json
from hashlib import sha256
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture
sys.path.insert(0,str(capture.HERE.parent/'actors'))
import roles
import score


def run(pin,filename,digest,name):
    sys.addaudithook(capture.offline)
    data = capture.ROOT/'.local'
    assert filename==Path(filename).name and filename.startswith('owed-')
    blob = (data/filename).read_bytes()
    assert sha256(blob).hexdigest()==digest
    rows = [json.loads(v) for v in blob.splitlines()]
    assert len(rows)==48
    index = {v.text for v in roles.training()}
    for line in (capture.HERE.parent/'mission/independent.jsonl').read_text('utf8').splitlines():
        index.add(roles.normalize(json.loads(line)['text']))
    for row in roles.groups(json.loads(r) for r in (roles.HERE/'held.jsonl').read_bytes().splitlines()):
        index.update(v.text for v in row.values())
    plan = capture.jobs(pin)
    assert len({roles.normalize(v[1]) for v in plan})==48
    assert index.isdisjoint(roles.normalize(v[1]) for v in plan)
    if name in ('mini','russian'):
        predict = roles.fit(roles.training(),name)
    else:
        sys.path.insert(0,str(data/'lab'))
        from ort import load
        predict = load(name)
    import numpy as np
    stats = {k:Counter() for k in capture.KINDS}
    costs = []
    for row,(i,text,kind,rate) in zip(rows,plan,strict=True):
        assert (i,pin,rate)==(row['index'],row['pin'],row['rate'])
        count = stats[kind]
        count.update(n=1,exact=int(roles.normalize(text)==roles.normalize(row['text'])),
                     guard=int(row['blocked']),unsealed=int(not row['ready']))
        decisions = []
        for words in [row['text'],row['other']]:
            if not roles.normalize(words):
                continue
            start = time.perf_counter()
            d = score.decode(predict,roles.normalize(words))
            costs.append(1000*(time.perf_counter()-start))
            decisions.append(d)
        eligible = row['ready'] and not row['blocked'] and bool(decisions)
        count['eligible'] += int(eligible)
        for key in ('pending','strong'):
            votes = [d[key] for d in decisions]
            count['primary_'+key] += int(bool(votes) and votes[0])
            count['either_'+key] += int(eligible and any(votes))
            count['both_'+key] += int(eligible and all(votes))
        count['task'] += int(bool(decisions) and decisions[0]['task']==roles.LABELS.index(kind))
    print('packets',sum(v['frames'] for v in rows),'peak_age_ms',max(v['peak'] for v in rows),
          'max_feed_lag_ms',max(v['lag'] for v in rows))
    for k,row in stats.items():
        print(k,json.dumps(row,sort_keys=True))
    print('inference_ms',len(costs),np.percentile(costs,[50,95,100]))


if __name__ == '__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    run(*sys.argv[1:])
