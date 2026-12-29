"""Fixed verifier output parity on known synthetic text. No action path."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0,str(BENCH/'effects'))
try:
    import runtime
finally:
    sys.path.pop(0)
assert Path(runtime.__file__).resolve()==BENCH/'effects/runtime.py'
DECK = BENCH/'page_reader_holdout/held.jsonl'
PIN = '308603e0ba4fc4167de63ea54943f19f0709ea1bd4aeafccf50a90368199db6a'


def branch(reply,labels):
    if (type(reply) is not str or not reply or
            len(set(s[0] for s in labels))!=len(labels)):
        raise ValueError('Not a disjoint choice')
    result, = [s for s in labels if s.startswith(reply)]
    return result


class Trace:
    def __init__(self,e,api,short):
        self.engine,self.api,self.short = e,api,short
        self.calls = []

    def ask(self,prompt,limit=96,*,grammar,current,slot):
        api = self.api
        alternatives = (api.ANSWER_TARGETS,tuple(api.DEMANDS),('YES','NO'),('HERE','SOURCE'),
                        ('information','other'),tuple(str(i) for i in range(6)),('yes','no'))
        labels, = [x for x in alternatives if grammar=='root ::= '+api.choices(x)]
        identity = sha256(json.dumps([prompt,limit,grammar,slot]).encode()).hexdigest()
        actual = []
        send = self.engine._request
        def monitor(conn,method,path,body):
            assert path=='/completion' and body['grammar']==grammar
            actual.append(body['id_slot'])
            return send(conn,method,path,body)
        start = clock()
        with patch.object(self.engine,'_request',monitor):
            reply = self.engine.ask(prompt,1 if self.short else limit,grammar=grammar,
                                    current=current,slot=slot)
        elapsed = round(1000*(clock()-start),3)
        assert current() and len(actual)==1
        meta = self.engine.usage
        assert meta.get('predicted_n',0)>0 and (not self.short or meta['predicted_n']==1)
        result = branch(reply,labels) if self.short else reply
        assert result in labels
        self.calls.append(dict(request=identity,slot=actual[0],ms=elapsed,tokens=meta['predicted_n'],
                               cache=meta.get('cache_n'),prompt=meta.get('prompt_n'),
                               raw=reply,decision=result))
        return result


def compare(e,current,scene,short):
    import desk_intent as api
    import desk_ground as g
    trace = Trace(e,api,short)
    words = scene['speech']
    start = clock()
    for check in (api.visible_question,api.requests_evidence,api.research_scope,
                  api.visit_question,api.visit_goal):
        check(trace,words,current)
    page = g.OnPage(words,scene['title'])
    try:
        index,verify = page.choose(trace,scene['lines'],current)
    except g.Refused:
        assert trace.calls[-1]['decision']=='0'
        index = 0
        verify = page.listing(scene['lines'])+'\nCheck this first passage for support: '
    trace.ask(verify+json.dumps(scene['lines'][index],ensure_ascii=False),5,
              grammar='root ::= "yes" | "no"',slot=1,current=current)
    elapsed = round(1000*(clock()-start),3)
    e.forget()
    assert not e._changed and not e._used and not e._screen and current()
    return dict(active=elapsed,cycle=round(1000*(clock()-start),3),calls=trace.calls)


def main(args):
    assert args in (['--check'],['--smoke'],['--run']) and __debug__
    assert runtime.digest(DECK)==PIN
    rows = list(map(json.loads,DECK.read_bytes().splitlines()))
    assert len(rows)==60 and all(len(r['lines'])==5 for r in rows)
    assert branch('о',('one','один'))=='один'
    for text,options in (('',('a','b')),('a',('aa','ab')),('aaa',('a','b'))):
        try:
            branch(text,options)
        except ValueError:
            continue
        raise AssertionError
    if args==['--check']:
        return
    if args==['--smoke']:
        rows = rows[:2]
    arms = [[],[]]
    diffs = []
    with runtime.worker(True) as (engine,current):
        for i,r in enumerate(rows):
            for mode in ((False,True) if i%2==0 else (True,False)):
                trial = compare(engine,current,r,mode)
                arms[int(mode)].append(trial)
                print(json.dumps(dict(id=r['id'],short=mode,**trial)),flush=True)
            a,b = (x[-1] for x in arms)
            for j,(u,v) in enumerate(zip(a['calls'],b['calls'],strict=True)):
                if u['decision']!=v['decision'] or u['request']!=v['request']:
                    diffs.append((r['id'],j))
    for arm in arms:
        print(dict(ms=median(r['active'] for r in arm),cycle=median(r['cycle'] for r in arm),
                   calls=[median(r['calls'][i]['ms'] for r in arm) for i in range(7)]))
    print('Mismatches',diffs)
    if diffs:
        raise SystemExit(2)


if __name__=='__main__':
    main(sys.argv[1:])
