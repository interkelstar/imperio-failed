"""Recount the frozen distributions with standard Python only."""
from ast import literal_eval
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
ORDER = ['A','X','R','AA','XA','AX']
GROUP = {'plain':{'A'}, 'cancel':{'X'}, 'report':{'R'}, 'add':{'AA'}, 'repair':{'XA','AX'}}
HELD = 'f6535d12c4f5cd3de3104d15a9d79a0fc059fd559ad20395ae3f999f68e2f920'
RUNS = {
    'mini': ('a8etydis','3f598c53ba612b3e315e59200e47c0cf78a5a492e6a2142999341c09de1221ed',
             'mini35','2a771f641aebd5dc6577ba2984dce78ba6856b517cac385ca0f74d3105181ff1'),
    'russian': ('0l4ujifd','f30e2b240f90526a95c94550ca1874376775bfe1085f88469c49b693f6ab19b6',
                'ru35','4e92597e987160843cfe9a2eeedcacf17dd87a2ef6b8e5947f0d2530db0806fe'),
}
BANKS = ['bench/revision_roles/train_a.jsonl','bench/revision_roles/train_b.jsonl',
         'bench/clause/train_c.jsonl','bench/clause/train_d.jsonl']
SOURCES = ['bench/clause/sequence.py','bench/revision_roles/tag.py',
           'bench/actors/roles.py','bench/clause/protocol.md']


def read(name, pin):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    raw = p.read_bytes()
    assert sha256(raw).hexdigest() == pin, name
    return raw


def lines(name, pin):
    return list(map(json.loads, read(name,pin).splitlines()))


def words(text):
    return tuple(re.findall(r'[^\W_]+',text.casefold()))


def parse(text, group):
    # Span offsets count normalized words in the preceding unmarked text.
    plain = re.sub(r'</?[ax]>','',text)
    lexical = words(plain)
    spans = []
    for m in re.finditer(r'<([ax])>([^<>]+)</\1>',text):
        begin = len(words(re.sub(r'</?[ax]>','',text[:m.start()])))
        body = words(m[2])
        assert body and lexical[begin:begin+len(body)] == body
        spans.append((m[1].upper(),begin,begin+len(body)))
    code = ''.join(k for k,_,_ in spans) or 'R'
    assert code in GROUP[group] and text.count('<') == text.count('>') == 2*len(spans)
    lo,hi = (spans[0][2],spans[1][1]) if len(spans)==2 else (0,0)
    assert 0 <= lo <= hi < len(lexical)
    return lexical, code, lo, hi


def sources(pins):
    assert set(pins)==set(BANKS+SOURCES)
    for path in SOURCES:
        read(path,pins[path])
    fit = []
    for path in BANKS:
        bank = lines(path,pins[path])
        assert len(bank)==48 and all(row.keys()==GROUP.keys() for row in bank)
        fit.extend(parse(text,g) for row in bank for g,text in row.items())
    assert len({r[0] for r in fit})==960
    assert Counter(r[1] for r in fit)==dict(A=192,X=192,R=192,AA=192,XA=118,AX=74)
    held = lines('bench/clause_holdout/held.jsonl',HELD)
    assert [r['id'] for r in held]==list(range(1,101))
    refs = [parse(r['text'],r['group']) for r in held]
    assert Counter(r[1] for r in refs)==dict(A=20,X=20,R=20,AA=20,XA=15,AX=5)
    keys = {r[0] for r in refs}
    assert len(keys)==100 and keys.isdisjoint(r[0] for r in fit)
    strata = lines('bench/strata/held.jsonl',
                   '3981dd69c1015c2f7efb0593c0a3b769af45809a94b8ae74994141b237142a33')
    journal = lines('.local/strata-1798529568483382500/rows.jsonl',
                    '906ec745d1d8c63a276b1907dd5c56b8cbe738c6f71e4472f7f5477ab171ab22')
    replay = []
    for i,(r,j) in enumerate(zip(strata,journal,strict=True),1):
        last = j['speech'][-1]['value']
        assert r['id']==i and int(j['key'][1:])==i and last['sealed']
        replay.append((words(last['words']),r['group']))
    assert len(replay)==24 and keys.isdisjoint(t for t,_ in replay)
    return refs,replay


def decode(item, index, length):
    p, cells = item['probs'],item['gaps']
    assert item['key']==index and len(cells)==length-1 and len(p)==6
    assert all(len(row)==3 for row in cells)
    assert all(0<=v<=1 for row in [p,*cells] for v in row)
    assert math.isfinite(item['ms']) and item['ms']>0
    probs = p[:3]+[math.fsum(row[k] for row in cells) for k in range(3)]
    delta = max(abs(a-b) for a,b in zip(probs,p))
    assert delta<=1e-6 and abs(math.fsum(probs)-1)<=1e-6
    best = max(range(6),key=probs.__getitem__)
    answer = ORDER[best]
    gap = 0 if best<3 else max(range(length-1),key=lambda j:cells[j][best-3])+1
    strong = answer in GROUP['repair'] and probs[best]>=.85
    veto = probs[1]+probs[2]>=.85
    assert (answer,gap,strong,veto)==tuple(item[k] for k in ('answer','gap','repair','veto'))
    return answer,gap,strong,veto,delta


def audit(name, data, log, refs, replay):
    assert data['model']==name and data['pin']==HELD and data['labels']==ORDER
    matrix, comparisons, times, deltas = Counter(),[],[],[]
    failures = []
    correct = 0
    for i,(r,(lex,gold,lo,hi)) in enumerate(zip(data['rows'],refs,strict=True),1):
        guess,gap,strong,veto,delta = decode(r,i,len(lex))
        deltas.append(delta)
        assert (r['target'],r['lo'],r['hi'])==(gold,lo,hi)
        hit = gold==guess and lo<=gap<=hi
        assert hit==r['correct']
        if not hit and (strong or gold==guess):
            failures.append((i,gold,lo,hi,guess,gap,round(max(r['probs']),6)))
        matrix[gold,guess]+=1
        comparisons.append((i,gold,guess,hit,strong,veto))
        correct+=hit
        times.append(r['ms'])
    times.sort()
    print(name,ORDER)
    for gold in ORDER:
        row = [matrix[gold,k] for k in ORDER]
        print(gold,row)
        group = [r for r in comparisons if r[1]==gold]
        counts = dict(roles=matrix[gold,gold],exact=sum(r[3] for r in group),
                      strong=[r[0] for r in group if r[4]],veto=sum(r[5] for r in group))
        assert gold+' '+str(counts) in log
    hits = [i for i,_,_,ok,s,_ in comparisons if s and ok]
    wrong = [i for i,_,_,ok,s,_ in comparisons if s and not ok]
    blocks = [i for i,t,_,_,_,v in comparisons if v and t in ('X','R')]
    rejects = [i for i,t,_,_,_,v in comparisons if v and t not in ('X','R')]
    missed = [i for i,t,_,_,_,v in comparisons if not v and t in ('X','R')]
    gaps = [i for i,t,p,ok,_,_ in comparisons if t==p and not ok]
    summary = dict(correct=correct,exact_repair=len(hits),wrong=len(wrong),veto=len(blocks),
                   rejects=len(rejects),median=median(times),p95=times[94],
                   repair_gate=len(hits)>=15 and not wrong,veto_gate=len(blocks)>=36 and len(rejects)<=1,
                   time_gate=median(times)<120 and times[94]<160)
    assert summary == data['summary'] == literal_eval(log[-2])
    print(summary,'gap errors',gaps,'repair errors',wrong,'false vetoes',rejects,'missed holds',missed)
    print('strong correct',hits)
    print('wrong strong repair or missed interval (id, expected, lo, hi, predicted, gap, mass)',failures)
    by_group = {k:Counter() for k in ('plain','compound','repair','negative')}
    flagged, stopped, lost = [],[],[]
    for i,(r,(lex,group)) in enumerate(zip(data['replay'],replay,strict=True),1):
        assert r['target']==group
        guess,_,strong,veto,delta = decode(r,i,len(lex))
        deltas.append(delta)
        by_group[group][guess]+=1
        if strong:
            flagged.append(i)
        if veto:
            (stopped if group=='negative' else lost).append(i)
        print('Strata',i,group,guess,'repair' if strong else 'veto' if veto else '-')
    print('Strata raw',by_group)
    print('Strata strong',flagged,'negative vetoes',stopped,'positive vetoes',lost)
    print('max marginal deviation',max(deltas))


def main():
    pins = None
    for name,(folder,sha,console,checksum) in RUNS.items():
        data = json.loads(read(f'.local/clause-{folder}/result.json',sha))
        log = read(f'.local/independent/clause35a/{console}.txt',checksum).decode('utf8').splitlines()
        assert log[-1]=='result '+sha and sum(s.startswith('epoch ') for s in log)==9
        if pins is None:
            pins = data['files']
            refs,replay = sources(pins)
        assert pins==data['files']
        audit(name,data,log,refs,replay)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
