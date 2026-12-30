"""Whole-turn shadow evaluation. No model output is eligible for dispatch."""
import json
from collections import Counter,defaultdict
from hashlib import file_digest,sha256
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from roles import HERE, ROOT, AGENT, LABELS, groups, fit, training, normalize


def retrieval():
    pins = json.loads((ROOT/'packaging/weights.json').read_bytes())
    for name in ('next-e5/tokenizer.json','next-e5/model.onnx'):
        with (ROOT/'.local'/name).open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest() == pins[name]
    from next_relevance import Retrieval
    return Retrieval()


def decode(predict,text):
    roles,ap,tp = predict(text)
    task = max(range(5),key=tp.__getitem__)
    actor = max(range(3),key=ap.__getitem__)
    requested = task in AGENT
    # Return an extracted argument to retrieval. Never rewrite a command.
    def phrase(wanted):
        return ' '.join(x for x,r in zip(text.split(),roles,strict=True) if r in wanted)
    source = phrase((1,))
    query = phrase(AGENT)
    strong = requested and actor==2 and bool(query) and min(ap[2],sum(tp[3:]))>.8
    return dict(task=task,actor=actor,source=source,query=query,parts=roles,
                pending=requested,strong=strong,weight=1-tp[0])


def match(matrix,queries,decision,strict):
    if not decision['task'] or not decision['source']:
        return None
    rank = matrix @ queries.T
    combined = .75*rank[:,0]+.25*rank[:,1]
    top = int(combined.argmax())
    if not top:
        return None
    if strict and (decision['weight'] < .8 or top != rank[:,0].argmax()
                   or top != rank[:,1].argmax() or combined[top] < .8
                   or combined[top]-sorted(combined)[-2] < .025):
        return None
    return top


def known(predict,seen):
    labels = {'only':1,'motive':2,'question':3,'lookup':4}
    totals = defaultdict(Counter)
    path = HERE.parent/'mission/independent.jsonl'
    for line in path.read_text('utf8').splitlines():
        row = json.loads(line)
        text = normalize(row['text'])
        assert text not in seen
        key = row['kind']
        d = decode(predict,text)
        totals[key].update(n=1,exact=int(d['task']==labels[key]),pending=int(d['pending']),
                           strong=int(d['strong']))
    print('earlier',dict(totals),flush=True)


def held(predict,seen,pin):
    from numpy import percentile
    encoder = retrieval()
    raw = (HERE/'held.jsonl').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==pin
    scenes = [json.loads(s) for s in raw.splitlines()]
    assert len(scenes)==16
    speech,extra = [],[]
    totals,bindings = defaultdict(Counter),defaultdict(Counter)
    log = ROOT/'.local'/f'actors-{time.time_ns()}.jsonl'
    with log.open('x',encoding='utf8',newline='\n') as stream:
        for i,(scene,row) in enumerate(zip(scenes,groups(scenes),strict=True)):
            titles = scene['titles']
            assert len(titles)==len(set(titles))==6 and 1<=scene['target']<=5
            matrix = encoder.encode(['passage: '+s for s in titles])
            for key,req in row.items():
                assert req.text not in seen
                at = time.perf_counter()
                d = decode(predict,req.text)
                split = time.perf_counter()
                queries = encoder.encode(['query: '+(d['source'] or req.text),'query: '+req.text])
                speech.append((split-at)*1000)
                extra.append((time.perf_counter()-split)*1000)
                measures = totals[key]
                measures.update(n=1,task=int(d['task']==req.task),actor=int(d['actor']==req.actor),
                                pending=int(d['pending']),strong=int(d['strong']),
                                source_span=int(all((x==1)==(y==1) for x,y in
                                                    zip(d['parts'],req.pieces,strict=True))),
                                all_spans=int(tuple(d['parts'])==req.pieces))
                full = {}
                for strict in (False,True):
                    expected = scene['target'] if req.task else None
                    selected = match(matrix,queries,d,strict)
                    reverse = [0,5,4,3,2,1]
                    other = match(matrix[reverse],queries,d,strict)
                    absent = None
                    if req.task:
                        ids = [j for j in range(6) if j!=expected]
                        absent = match(matrix[ids],queries,d,strict)
                    binding = bindings['strict' if strict else 'top']
                    binding.update(correct=int(selected==expected and bool(expected)),
                                   wrong=int(bool(selected) and selected!=expected and bool(expected)),
                                   unwanted=int(bool(selected) and not req.task),
                                   reordered=int(selected!=(reverse[other] if other else None)),
                                   removed=int(bool(absent)),joint=int(bool(expected) and selected==expected
                                             and d['task']==req.task and d['actor']==req.actor),
                                   stable=int(bool(expected) and selected==expected and not absent
                                              and d['task']==req.task and d['actor']==req.actor and other
                                              and reverse[other]==selected or False))
                    full[str(strict)] = [selected,other,absent]
                print(json.dumps(dict(scene=i,key=key,choice=full,decision=d)),file=stream)
    print('file',log.name,sha256(log.read_bytes()).hexdigest())
    print('tasks',dict(totals))
    print('binding',dict(bindings))
    print('speech_ms',percentile(speech,[50,95,100]),'queries_ms',percentile(extra,[50,95,100]))


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    rows = training()
    seen = {v.text for v in rows}
    assert len(seen)==360
    print('training',len(seen),flush=True)
    name,*suffix = sys.argv[1:]
    predict = fit(rows,name)
    known(predict,seen)
    if suffix:
        held(predict,seen,*suffix)
