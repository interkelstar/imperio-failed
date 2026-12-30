"""Speech-only edit detection. Never rewrite a command or start a controller."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent, HERE.parents[1]
sys.path.insert(0,str(BENCH/'actors'))
import roles
assert Path(roles.__file__).resolve()==BENCH/'actors/roles.py'

GROUPS = ('plain','add','repair','cancel','report')
COUNTS = ((1,0),(2,0),(1,1),(0,1),(0,0))
PCM = ROOT/'.local/strata-1798529568483382500/rows.jsonl'
PCM_PIN = '906ec745d1d8c63a276b1907dd5c56b8cbe738c6f71e4472f7f5477ab171ab22'


@dataclass(frozen=True)
class Sample:
    text: str
    task: int
    actor: int
    pieces: tuple


def spans(tags):
    # BIO consistency only. A malformed span is never repaired.
    live, retired = [], []
    for i,t in enumerate(tags):
        if t==0:
            continue
        assert t in (1,2,3,4)
        out = live if t<=2 else retired
        if t in (1,3):
            out.append([i,i+1])
        elif not out or out[-1][1]!=i:
            return None
        else:
            out[-1][1]+=1
    return live,retired


def sample(group,raw):
    # Labels exist only in the training data and the external references.
    task = GROUPS.index(group)
    parts,words = [],[]
    code = 0
    opened = None
    plain = raw
    for marker in ('a','x'):
        for tag in ('<'+marker+'>','</'+marker+'>'):
            raw = raw.replace(tag,' '+tag+' ')
            plain = plain.replace(tag,'')
    for s in raw.split():
        if s in ('<a>','<x>'):
            assert not code
            code = 1 if s=='<a>' else 3
            opened = s[1]
        elif s in ('</a>','</x>'):
            assert opened == s[2] and code in (2,4)
            code,opened = 0,None
        else:
            assert '<' not in s and '>' not in s
            for w in roles.normalize(s).split():
                words.append(w)
                parts.append(code)
                if code in (1,3):
                    code += 1
    text = ' '.join(words)
    assert not code and text and text == roles.normalize(plain)
    assert tuple(map(len,spans(parts)))==COUNTS[task]
    return Sample(text,task,COUNTS[task][0],tuple(parts))


def bank(path,n,pin=None):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    assert path.resolve(strict=True)==path and (not pin or digest==pin)
    rows = list(map(json.loads,raw.splitlines()))
    assert len(rows)==n
    print(path.name,n,digest,flush=True)
    return rows


def train():
    rows = []
    for suffix in ('a','b'):
        for group in bank(HERE/f'train_{suffix}.jsonl',48):
            assert set(group)==set(GROUPS)
            rows.extend(sample(k,group[k]) for k in GROUPS)
    assert len(set(r.text for r in rows))==len(rows)==480
    return rows


def evidence():
    rows = bank(PCM,24,PCM_PIN)
    public = bank(BENCH/'strata/held.jsonl',24,'3981dd69c1015c2f7efb0593c0a3b769af45809a94b8ae74994141b237142a33')
    result = []
    for key,(row,ref) in enumerate(zip(rows,public,strict=True),1):
        value = row['speech'][-1]['value']
        assert row['key'][1:]==f'{key:02d}' and value['sealed'] and key==ref['id']
        # All negative strata examples have zero authorized actions.
        result.append((key,ref['group'],roles.normalize(value['words'])))
    return result


def decide(predict,text):
    begin = clock()
    pieces,counts,tasks = predict(text)
    count = counts.index(max(counts))
    task = tasks.index(max(tasks))
    observed = spans(pieces)
    good = observed is not None and tuple(map(len,observed))==COUNTS[task]
    strong = good and count==COUNTS[task][0] and min(counts[count],tasks[task])>=.80
    return dict(pieces=pieces,count=count,group=GROUPS[task],strong=strong,
                possible_repair=bool(strong and task==2),veto=bool(count==0 or task>=3),
                elapsed=round(1000*(clock()-begin),3))


def validate(row,key,target,value):
    wanted = list(row.pieces)
    assert len(value['pieces'])==len(wanted)
    exact = value['pieces']==wanted
    cross = any(a in (1,2) and b in (3,4) for a,b in zip(value['pieces'],wanted,strict=True))
    return dict(key=key,target=target,exact=exact,leak=cross,**value)


def main(args):
    assert args in (['--check'],['--inputs']) or len(args)==3 and args[0]=='--live' and args[1] in ('mini','russian')
    assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
    assert spans([1,2,3,4,0,1])==([[0,2],[5,6]],[[2,4]]) and spans([0,2]) is None
    assert sample('repair','<x>one two</x>, <a>three</a>').pieces==(3,4,1)
    examples = evidence()
    if args==['--check']:
        return
    fit = train()
    seen = {row.text for row in fit}
    assert all(text not in seen for _,_,text in examples)
    if args==['--inputs']:
        return
    _,name,pin = args
    assert len(pin)==64
    held = bank(BENCH/'revision_role_holdout/held.jsonl',100,pin)
    test = [sample(r['group'],r['text']) for r in held]
    assert [r['id'] for r in held]==list(range(1,101))
    assert {row.text for row in test}.isdisjoint(seen | {v[2] for v in examples})
    assert len(set(row.text for row in test))==100
    assert Counter(row.task for row in test)=={i:20 for i in range(5)}
    sys.path.insert(0,str(BENCH/'revision'))
    try:
        import startup_trace as obs
    finally:
        # Do not shadow the standard profile module used by PyTorch.
        sys.path.pop(0)
    with obs.exclusive():
        assert min(obs.memory()[k] for k in ('available','headroom'))>7000
        out = Path(tempfile.mkdtemp(prefix='edit-roles-',dir=ROOT/'.local'))
        print(out,flush=True)
        predictor = roles.fit(fit,name)
        rows = [validate(r,i,GROUPS[r.task],decide(predictor,r.text)) for i,r in enumerate(test,1)]
        replay = [dict(key=i,target=k,**decide(predictor,t)) for i,k,t in examples]
        assert obs.descendants_clear()
    data = dict(model=name,pin=pin,rows=rows,replay=replay,
                files={p.name:sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),
                       Path(roles.__file__),HERE/'train_a.jsonl',HERE/'train_b.jsonl')})
    path = out/'result.json'
    path.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    for k in GROUPS:
        group = [r for r in rows if r['target']==k]
        print(k,dict(roles=sum(r['group']==k for r in group),
                     exact=sum(r['exact'] for r in group),leaks=sum(r['leak'] for r in group),
                     strict=[r['key'] for r in group if r['possible_repair']],
                     veto=sum(r['veto'] for r in group)))
    exact = sum(r['possible_repair'] and r['exact'] for r in rows if r['target']=='repair')
    errors = sum(r['possible_repair'] and (r['target']!='repair' or not r['exact']) for r in rows)
    veto = sum(r['veto'] for r in rows if r['target'] in ('report','cancel'))
    rejects = sum(r['veto'] for r in rows if r['target'] not in ('report','cancel'))
    times = sorted(r['elapsed'] for r in rows)
    print(dict(median=median(times),p95=times[94],exact_repair=exact,wrong=errors,
               veto=veto,rejects=rejects,repair_gate=exact>=15 and errors==0,veto_gate=veto>=36 and rejects<=1))
    print('result',sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    main(sys.argv[1:])
