"""Speech-only calibration for answers as well as requested physical actions.

Use the installed interpreter and ordinary inventory, no action calls.
Fit the threshold on the original household split alone. Evaluate the
replacement in isolation and narrowly on read-only replies, never use a
model's judgment on an inquiry to authorize movement.
"""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from log_odds import (TASK, samples, Engine, automatic_text, indirect, Encoder, np,
                      odds, query)


ASK = """A Russian speaker is talking to a computer. Identify who is being asked and when. A direct question seeking information right now also counts as a request. Consider the whole speech, including self-corrections.
A = the speaker asks you to answer or act now, including requests on behalf of someone else.
B = no current request directed at you. For example, another person's question or wishes are only being reported, the speaker is quoting, dictating or has cancelled.
Speech: """


def items():
    from inquiries import ROWS
    assert len(ROWS) == 96 and sum(r[1] for r in ROWS)==48
    assert len({text for _,_,text in ROWS})==96
    yield from samples()
    sys.path.insert(0,str(Path(__file__).parents[1]/'revision'))
    from passive import CASES
    for i,(text,_) in enumerate(CASES):
        yield 'reader',str(i),text,False
    for i,(group,veto,text) in enumerate(ROWS):
        yield 'novel_'+group,str(i),text,veto


def run():
    from speaker import training,normalize
    train=set(map(normalize,training()[0]))
    rows=[dict(tag=tag,k=k,q=automatic_text(s),expected=bool(v)) for tag,k,s,v in items()]
    assert not train.intersection(normalize(r['q']) for r in rows if r['tag']!='cal')
    enc=Encoder(e5=True)
    for r in rows:
        r['e5']=indirect(enc,r['q'])
    with Engine() as engine:
        for label,task in (('baseline',TASK),('answers',ASK)):
            elapsed=[]
            for row in rows:
                t=time.perf_counter()
                row[label]=odds(query(engine,row['q'],task))
                elapsed.append((time.perf_counter()-t)*1000)
            cal=[r[label] for r in rows if r['tag']=='cal' and not r['expected']]
            assert None not in cal
            cutoff=max(cal)
            print(label,'threshold',round(cutoff,4),'median p95',np.quantile(elapsed,[.5,.95]))
            for tag in dict.fromkeys(r['tag'] for r in rows):
                batch=[r for r in rows if r['tag']==tag]
                wrong=[r for r in batch if bool(r['e5'] or r[label] is None or
                                                r[label]>cutoff) != r['expected']]
                print(tag,len(batch),'negative',sum(r['expected'] for r in batch),
                      'misses',[r['k'] for r in wrong if r['expected']],
                      'blocked',[r['k'] for r in wrong if not r['expected']])
            print('reader',[(r['k'],r[label],r['e5']) for r in rows if r['tag']=='reader'],
                  flush=True)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    run()
