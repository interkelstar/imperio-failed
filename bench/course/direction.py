"""Shadow prediction of an initial movement and its endpoint in growing speech."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'actors'))
import roles

OPS = ('left','right','first','last','up','down','top','bottom')
NEG = ('source','subject','magnitude','other','mention','denied','question','ambiguous')


@dataclass(frozen=True)
class Example:
    text:str
    task:int
    actor:int
    pieces:tuple


def samples(author):
    for stem,n,keys in (('teach',16,OPS),('avoid',20,NEG)):
        path = HERE/f'{stem}_{author}.jsonl'
        rows = [json.loads(v) for v in path.read_text('utf8').splitlines()]
        assert len(rows)==n
        for i,row in enumerate(rows):
            assert row.keys()==set(keys)
            for k,raw in row.items():
                target = k if k in OPS else None
                assert raw.count('|')==int(bool(target))
                text = roles.normalize(raw.replace('|',' '))
                edge = len(roles.normalize(raw.split('|')[0]).split()) if target else None
                assert text and (not target or edge)
                yield text,edge,target,i>=n-2


def row(text,goal,edge):
    words = text.split()
    if not goal or len(words)<edge:
        return Example(text,0,0,(4 if goal else 0,)*len(words))
    i = OPS.index(goal)
    return Example(text,i//2+1,i%2+1,tuple(1 if k<edge else 2 if k==edge else 3
                                            for k in range(1,len(words)+1)))


def split():
    train,cal = {},{}
    conflict = set()
    for author in ('a','b'):
        for text,edge,target,held in samples(author):
            words = text.split()
            if held:
                cal[text] = target,edge
            else:
                counts = {len(words)}
                if target:
                    counts.update([edge,max(1,edge-1),(edge+len(words))//2])
                else:
                    counts.add(max(1,len(words)-1))
                for n in counts:
                    item = row(' '.join(words[:n]),target,edge)
                    if item.text in train and train[item.text]!=item:
                        conflict.add(item.text)
                    train[item.text] = item
    for v in list(train):
        if v in conflict or any((' '+t+' ').startswith(' '+v+' ') for t in cal):
            del train[v]
    return list(train.values()),cal


def decision(predict,text):
    tags,side,family = predict(text)
    group = max(range(5),key=family.__getitem__)
    direction = max(range(3),key=side.__getitem__)
    p = min(family[group],side[direction])
    if not group or not direction or tags.count(2)!=1:
        return None
    end = tags.index(2)+1
    if tuple(tags) != (1,)*(end-1)+(2,)+(3,)*(len(tags)-end):
        return None
    return OPS[2*(group-1)+direction-1],tuple(text.split()[:end]),p


def calibrate(predict,cal):
    wrong = []
    counts = Counter()
    for text,(goal,edge) in cal.items():
        words = text.split()
        for n in range(1,len(words)+1):
            vote = decision(predict,' '.join(words[:n]))
            counts['seen']+=1
            if vote and vote[0]==goal and len(vote[1])==edge:
                counts['hit']+=1
            elif vote:
                wrong.append(vote[-1])
    limit = max([.8,*wrong])
    print('calibration',dict(counts),len(wrong),limit,flush=True)
    return limit


def fit(name):
    rows,cal = split()
    print('train',len(rows),'groups',len(cal),Counter(v.task for v in rows),flush=True)
    if name=='mini':
        predict = roles.fit(rows,name)
        calibrate(predict,cal)
        return
    directory = roles.ROOT/'.local'/f'frames-{time.time_ns()}'
    packages = roles.ROOT/'.local/actors-graph'
    assert packages.is_dir() and name=='russian'
    sys.path.append(str(packages))
    directory.mkdir()
    def write(module,frame,batch):
        import portable
        print(directory,flush=True)
        portable.export(module,frame,batch,directory)
    roles.fit(rows,name,export=write)
    print(directory.name,sha256((directory/'report.json').read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    fit(*sys.argv[1:])
