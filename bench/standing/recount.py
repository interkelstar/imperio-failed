"""Recount decisions from the reserved strings and raw scores. No model import."""
import collections
import hashlib
import json
from pathlib import Path
import statistics

root = Path(__file__).resolve().parents[2]
p = root/'.local/standing-ne8wm_k7/result.json'
assert __debug__ and hashlib.sha256(p.read_bytes()).hexdigest()==(
    'fb55b92293de57231c2f921ac4a755519a3e2d54b159307eb73d80d9eb49976a')
r=json.loads(p.read_bytes())
for name,h in r['files'].items(): assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h
bank=list(map(json.loads,(root/'bench/standing_holdout/held.jsonl').read_bytes().splitlines()))
table=collections.defaultdict(collections.Counter)
times=[]
for a,b in zip(bank,r['rows'],strict=True):
    assert a['id']==b['key'] and a['group']==b['group']
    tags=[s[:1] for s in a['text'].split('<')[1:] if s.startswith(('a>','x>'))]
    assert [s=='a' for s in tags]==[u['live'] for u in b['items']]
    decisions=['a' if k['prob']>=.85 else 'x' if k['prob']<=.15 else '?' for k in b['items']]
    raw=['a' if k['prob']>=.5 else 'x' for k in b['items']]
    times.extend(u['ms'] for u in b['items'])
    for k in [b['group'],'all']:
        c=table[k]
        c['turn']+=1
        c['pairs']+=len(tags)
        c['raw']+=tags==raw
        c['strong']+=tags==decisions
        c['wrong']+=any(i!=j and j!='?' for i,j in zip(tags,decisions))
        c['hold']+=any(i=='a' and j=='x' for i,j in zip(tags,decisions))
        for i,j,v in zip(tags,decisions,raw):
            c[i+j]+=1
            c['raw_pair']+=v==i
print(hashlib.sha256(p.read_bytes()).hexdigest())
median_value = statistics.median(times)
print(sorted(times)[132],median_value)
for k,v in sorted(table.items()):print(k,dict(v))
print([e for e in r['secondary'] if len(e['items'])])
assert table['all']['turn']==100 and table['all']['pairs']==140
assert table['all']['ax']+table['all']['xa']==r['summary']['wrong']
assert table['all']['aa']+table['all']['xx']==r['summary']['strong']
assert table['all']['hold']==r['summary']['false_veto']
assert table['all']['raw_pair']==r['summary']['raw']
assert sorted(times)[132]==r['summary']['p95'] and median_value==r['summary']['median']
for group,stats in r['summary']['groups'].items():
    assert all(stats[k]==table[group][k] for k in ('raw','strong'))
    assert len(stats['false'])==table[group]['wrong']
