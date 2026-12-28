"""Probe a speech-only veto between count and attribution. Synthetic text, no dispatch."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from distance import RETAIN, load, BenchEngine, PRIME, watch, Order, live, clock, json, Counter, median
from desk_intent import corroborate, _motion_projection, VIEW_STATES


def consider(engine, words, ops):
    prompt=RETAIN+json.dumps(words,ensure_ascii=False)+'\nОтвет:'
    answer=engine.ask(prompt,1,grammar='root ::= "A" | "B" | "C"',current=live,slot=2)
    if answer not in ('A','B'):
        return (),(),()
    plan=ops if answer=='A' else ops[-1:]
    commands=tuple(Order(m) for m in plan)
    if not corroborate(engine,words,commands,live):
        return plan,(),()
    if answer=='B' and VIEW_STATES.get(_motion_projection(engine,words,live))!=plan[0]:
        return plan,plan,()
    return plan,plan,plan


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
            start=clock()
            verdicts=consider(e,words,ops)
            ms=round(1000*(clock()-start))
            print(i,category,ops,expected,verdicts,ms,flush=True)
            results.append((category,expected,*verdicts,ms))
        e.forget()
    for col in (2,3,4):
        print('exact',col,Counter(r[0] for r in results if r[col]==r[1]),
              'wrong nonempty',Counter(r[0] for r in results if r[col] and r[col]!=r[1]))
    print('median ms',median(r[-1] for r in results))
    print(info)
    assert info['samples'] and not info['unexpected']
