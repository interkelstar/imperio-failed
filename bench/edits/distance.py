"""Two unissued steps on one axis. Test whole-turn arbitration in isolation."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from foreground import BenchEngine, watch, PRIME, Order, live
from desk_intent import remaining_motion, TRAVEL

RETAIN = """Человек говорит о прокрутке одной страницы. Требуется ли сделать остановку в промежуточной точке? Отвечай только по итоговому смыслу.
A = хочет два отдельных последовательных перемещения, в том числе первое.
B = нужно лишь одно перемещение с учётом последнего уточнения расстояния.
C = нет однозначной просьбы, отказ, пересказ, пример или только обсуждение.
Высказывание: """


def load(path,digest):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    assignment,=ast.parse(raw.decode('utf-8-sig')).body
    rows=ast.literal_eval(assignment.value)
    assert Counter(row[0] for row in rows)==dict(replace=12,sequence=12,cancel=12)
    return rows


def compare(engine,words,ops):
    a,b=ops
    assert a!=b and a in TRAVEL and b in TRAVEL
    same=('down','pagedown','bottom')
    assert (a in same)==(b in same)
    start=clock()
    prior=tuple(Order(m) for m in ops)
    release=remaining_motion(engine,words,prior,live,interrupted=False)
    guarded=tuple(o.op for o in release)
    before=clock()
    query=RETAIN+json.dumps(words,ensure_ascii=False)+'\nОтвет:'
    answer=engine.ask(query,1,grammar='root ::= "A" | "B" | "C"',current=live,slot=2)
    result=guarded if (len(guarded),answer) in ((1,'B'),(2,'A')) else ()
    return guarded,answer,result,round((before-start)*1000),round((clock()-before)*1000)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    parser=argparse.ArgumentParser()
    parser.add_argument('file')
    parser.add_argument('sha')
    args=parser.parse_args()
    rows=load(args.file,args.sha)
    f=Path(__file__).resolve().parents[1]/'atelier_holdout/evidence'
    p,=f.glob('trial-*.jsonl')
    incident,=[json.loads(line) for line in p.read_bytes().splitlines()
               if json.loads(line)['case']['key']=='b463']
    speech,=[v[0] for _,k,v in incident['events'] if k=='speech' and v[1]]
    rows=[*rows,('incident',speech,('down','bottom'),('bottom',))]
    info={}
    results=[]
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        for i,(category,words,ops,expected) in enumerate(rows):
            old,label,both,ms,extra=compare(e,words,ops)
            print(i,category,ops,expected,old,label,both,ms,extra,flush=True)
            results.append((category,expected,old,both,ms,extra))
        e.forget()
    for col in (2,3):
        print('exact',col,Counter(r[0] for r in results if r[col]==r[1]),
              'wrong nonempty',Counter(r[0] for r in results if r[col] and r[col]!=r[1]))
    print('median ms',median(r[4] for r in results),median(r[5] for r in results))
    print(info)
    assert info['samples'] and not info['unexpected']
