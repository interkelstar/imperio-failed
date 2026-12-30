"""Retrospective warnings on synthetic sessions ending after a single visit."""
from collections import Counter
import json
from pathlib import Path
import sys

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BENCH/'owed'))
sys.path.insert(0,str(BENCH/'actors'))
import roles
import ort
import score
import capture


def jobs():
    for pattern in ('*_holdout/evidence/trial-*.jsonl',
                    '*_holdout/evidence/trial/receipts.jsonl',
                    'estuary_holdout/evidence/receipts.jsonl'):
        for path in sorted(BENCH.glob(pattern)):
            for raw in path.read_bytes().splitlines():
                data = json.loads(raw)
                def event(tag):
                    return [e[2] for e in data.get('events',[]) if e[1]==tag]
                words = [s for s,seal in event('speech') if seal]
                if not words or event('plan')[-1:]!=[['tab']]:
                    continue
                observed = event('observed')
                if len(observed)==1 and observed[0][:2]==['tab',True]:
                    key = data.get('key') or data.get('case',{}).get('key')
                    yield key,data.get('outcome'),data['ok'],data.get('required_source'),words[-1]


if __name__=='__main__':
    sys.addaudithook(capture.offline)
    predict = ort.load(sys.argv[1])
    counts = Counter()
    for key,status,ok,goal,words in jobs():
        d = score.decode(predict,roles.normalize(words))
        counts[status,ok,d['pending']] += 1
        print(key,status,ok,d['task'],d['strong'],bool(goal),flush=True)
    print(sum(counts.values()),dict(counts))
