"""Measure word-only and raw candidate agreement before any early UIA operation.

Only published synthetic data. The numbers are an independent perturbation of
each title, not a reconstruction of actual provider labels or dispatch timing.
"""
from pathlib import Path
import json
import sys
from itertools import combinations

ROOT = Path(__file__).resolve().parents[2]
for folder in ('flow_holdout', 'acceptance','portability','continuity_holdout'):
    sys.path.insert(0,str(ROOT/'bench'/folder))
import brochure
import sea
import pages
import atelier
from desk_resident import screen_models
from next_relevance import clear_winner
from desk_session import freeze


def words(label):
    return ' '.join(s for s in label.split() if any(ch.isalpha() for ch in s))


def confidence(a, b, best):
    return clear_winner(a, best, .40, .12) and (clear_winner(b, best, .84, .04)
            or clear_winner(a, best, .55, .25) and clear_winner(b, best, .80, .03))


def scores(encoder, texts, labels):
    m = encoder.comparison
    a = m.encode(texts) @ m.encode(labels).T
    b = encoder.encode(['query: '+v for v in texts]) @ encoder.encode(
        ['passage: '+n for n in labels]).T
    return list(zip(a,b))


def samples(group, file, titles, encoder):
    for line in file.read_bytes().splitlines():
        r = json.loads(line)
        if 'before' not in r or not r['case']['key'].startswith('b'):
            continue
        order = r['before']['order']
        if not set(order)<=titles.keys():
            print('Unknown label set', group)
            return
        names = [titles[t][0] for t in order]
        target = next(iter(r['case']['transitions']),None)
        texts = [e[2][0] for e in r['events'] if e[1]=='speech' and not e[2][1]]
        if not texts:
            continue
        stamps = [e[0] for e in r['events'] if e[1]=='speech' and not e[2][1]]
        for kind, labels in [('suffix',[n+' – '+str(117*(i+3))+' / '+str(8236-61*i) for i,n in enumerate(names)]),
                             ('plain',names)]:
            base = scores(encoder, texts, labels)
            lexical = scores(encoder, texts, [words(n) for n in labels])
            for method in ('raw','together'):
                points = []
                for i, ((a,b),(x,y)) in enumerate(zip(base,lexical)):
                    best = int(a.argmax())
                    if not best or freeze(texts[i]) or '?' in texts[i]:
                        continue
                    if confidence(a,b,best) or (method=='together' and best==int(b.argmax())
                            and confidence(x,y,best)):
                        points.append((i, best))
                for (i,u),(j,v) in combinations(points,2):
                    if (u==v and texts[j].startswith(texts[i]) and texts[j][len(texts[i]):].lstrip('.,!?…:;')[:1].isspace()):
                        print(group, r['case']['key'], kind, method, 'match' if target==order[v] else 'mistake',
                              round(r['speech_end']-stamps[j]), flush=True)
                        break


if __name__ == '__main__':
    e = screen_models()
    for group, source in [('flow_holdout',brochure),('portability',pages),('continuity_holdout',atelier)]:
        path = next((ROOT/'bench'/group/'evidence').glob('trial-*.jsonl'))
        samples(group, path, source.PAGES, e)
    samples('original', ROOT/'.local/independent/trial-1798428938114465300.jsonl', sea.PAGES, e)
