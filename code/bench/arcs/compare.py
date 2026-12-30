"""Score observed role binding separately from recognition and operation authority."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import material as data


def keys(model, titles):
    return model.encode(['passage: '+title for title in titles])


def match(matrix, query, whole, excluded, strict):
    if query is None:
        return None
    local = matrix @ query
    base = matrix @ whole
    scores = .75*local + .25*base
    top = int(scores.argmax())
    if strict:
        if int(local.argmax()) != top or int(base.argmax()) != top:
            return None
        if scores[top] < .80 or scores[top] - sorted(scores)[-2] < .025:
            return None
        if excluded is not None and int((matrix @ excluded).argmax()) == top:
            return None
    return top


def decide(pred, vectors, pages, body, strict):
    scope = pred['mode']
    candidate = None
    moved = scope == 'away' and (not strict or pred['away'] >= .80)
    if moved:
        candidate = match(pages, vectors.get(1), vectors[0], vectors.get(2), strict)
    evidence = None
    question, further = pred['need']
    if question and scope != 'none' and body is not None:
        evidence = match(body, vectors.get(3), vectors[0], None, strict)
    return candidate or None, question, further, evidence


def score(row, summary, choice, pred, missing, reordered):
    actual, answer = row['target'], row.get('answer')
    goal = row['goal']
    pick, question, motion, evidence = choice
    summary['rows'] += 1
    summary['reordered_mismatch'] += int(pick != reordered)
    if actual is not None:
        summary['requested'] += 1
        summary['right' if pick == actual else 'wrong' if pick else 'miss'] += 1
        summary['after_removal'] += int(missing is not None)
        if goal == 'answer':
            summary['questions'] += 1
            summary['detected'] += int(question)
            summary['source_with_question'] += int(question and pick == actual)
        elif goal == 'visit':
            summary['simple'] += 1
            summary['invented_question'] += int(question)
        else:
            summary['extra'] += 1
            summary['extra_detected'] += int(motion)
    else:
        summary['unwanted'] += int(pick is not None)
        summary['negative'] += 1
    if row.get('lines'):
        assert goal in ('answer','stay')
        summary[goal+'_rows'] += 1
        if answer is not None:
            summary[goal+'_present'] += 1
        interpreted = pred['mode'] == ('away' if actual else 'here')
        if interpreted and pick == actual and question and evidence == answer:
            summary[goal+'_joint'] += 1
            summary[goal+'_joint_present'] += int(answer is not None)
        if evidence is not None and evidence != answer:
            summary[goal+'_wrong_line'] += 1
        if answer is not None and evidence == answer:
            summary[goal+'_right_line'] += 1


def trials(model, heads, row, durations):
    import graph
    text = data.tokens(row['speech'])[0]
    pages = keys(model,row['tabs'])
    body = keys(model,row['lines']) if row.get('lines') else None
    for name, head in heads.items():
        start = time.perf_counter()
        x, = graph.encode(model,[text])
        pred = graph.predict(head,x)
        mark = time.perf_counter()
        words = text.split()
        queries = {0:text}
        for role in (1,2,3):
            selected = [w for w,y in zip(words,pred['roles'],strict=True) if y==role]
            if selected:
                queries[role] = ' '.join(selected)
        matrix = model.encode(['query: '+q for q in queries.values()])
        vec = dict(zip(queries,matrix,strict=True))
        end = time.perf_counter()
        durations[name+'_speech'].append((mark-start)*1000)
        durations[name+'_queries'].append((end-start)*1000)
        for full in (True,False):
            inputs = {k:vec[0] for k in (0,1,3)} if full else vec
            for strict in (False,True):
                label = name+('_whole' if full else '_roles')+('_strict' if strict else '_top')
                result = decide(pred, inputs, pages, body, strict)
                # Change the bank independently, retaining every intrinsic UID.
                removal = None
                if row['target'] is not None:
                    remaining = [k for k in range(len(pages)) if k!=row['target']]
                    if len(remaining) > 1:
                        removal = decide(pred, inputs, pages[remaining], None, strict)[0]
                order = [0]+list(reversed(range(1,len(pages))))
                reverse = decide(pred, inputs, pages[order], None, strict)[0]
                yield label, result, pred, removal, order[reverse] if reverse else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--fresh', help='SHA-256 of additional set')
    args = parser.parse_args()
    if args.fresh:
        p = data.HERE/'fresh.jsonl'
        assert sha256(p.read_bytes()).hexdigest() == args.fresh
    rows = list(data.questions(bool(args.fresh)))
    if not args.live:
        seen = {e[0] for e in data.examples()}
        assert seen.isdisjoint(data.tokens(r['speech'])[0] for _,r in rows)
        return
    import graph
    model, heads, seen = graph.train()
    assert seen.isdisjoint(data.tokens(r['speech'])[0] for _,r in rows)
    out = data.ROOT/'.local'/f'arcs-{time.time_ns()}.jsonl'
    print(out.name,flush=True)
    stats = defaultdict(Counter)
    costs = defaultdict(list)
    with out.open('x',encoding='utf8',newline='\n') as stream:
        for dataset, row in rows:
            for label, choice, pred, missing, reverse in trials(model, heads, row, costs):
                score(row,stats[dataset+' '+label],choice,pred,missing,reverse)
                stream.write(json.dumps(dict(dataset=dataset,key=row['id'],variant=label,choice=choice,
                                             pred=pred,missing=missing,reverse=reverse))+'\n')
            stream.flush()
    print(sha256(out.read_bytes()).hexdigest())
    for label, values in costs.items():
        print(label, len(values), 'ms median p95',round(statistics.median(values),3),
              round(sorted(values)[int(.95*len(values))],3))
    for label, counters in stats.items():
        print(label,json.dumps(counters,sort_keys=True))


if __name__ == '__main__':
    main()
