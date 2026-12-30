"""Reconcile the pinned synthetic witness log with its ASR journal.

Word length identifies revisions only because it is unique within each of
these cases. A positive rank does not record item identity or the ranking
chain. The eight-entry calculation assumes those checks would pass. It is
an optimistic diagnostic on logged positives, never execution evidence.
The tool timer ends before the callback can reject its own stale output.
It excludes waiting for the engine, ranking, UI checks and dispatch.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

LOCAL = Path(__file__).resolve().parents[2]/'.local'


def lines(file, expected):
    data = (LOCAL/file).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError('Synthetic input changed')
    return data.decode('utf-8-sig').splitlines()


def witness():
    cases, events = {}, []
    for line in lines('engine-lab/retained-witness.txt',
                      '80b202b6761e726902498bd33bb04c275828b290e4bc52e5b8059e4d2d312488'):
        parts = line.split()
        if parts and parts[0].isdigit():
            events.append(parts)
        elif parts and parts[0].startswith('b') and parts[0][1:].isdigit():
            cases[parts[0]], events = events, []
    return cases


def extends(old, new):
    suffix = new[len(old):].lstrip('.,!?…:;')
    return new.startswith(old) and suffix[:1].isspace() and any(c.isalnum() for c in suffix)


def opportunities(row, log):
    end = row['speech_end']
    speech = []
    for t, kind, args in row['events']:
        if (kind == 'speech' and not args[1] and t < end
                and (not speech or args[0] != speech[-1][1])):
            speech.append((t, args[0]))
    lengths = [len(text) for _, text in speech]
    if len(set(lengths)) != len(lengths) or not row['full_audio']:
        raise ValueError('Cannot join by text length')
    ranked = {int(n) for _, e, n, status, *_ in log if e == 'rank' and status == 'True'}
    tools = {int(n): (int(ms), tool) for _, e, ms, n, tool, *more in log if e == 'tool' and not more}
    for i, (t, text) in enumerate(speech):
        if len(text) not in ranked:
            continue
        earlier = [old for _, old in speech[max(0, i-7):i]
                   if len(old) in ranked and extends(old, text)]
        if not earlier:
            continue
        interval = (speech[i+1][0] if i+1 < len(speech) else end)-t
        ms, op = tools.get(len(text), (None, None))
        yield dict(key=row['case']['key'], length=len(text), window=round(interval, 2),
                   tool=op, ms=ms, fits=ms is not None and ms < interval)


def main():
    logs = witness()
    rows = [json.loads(line) for line in lines(
        'dev-flow/trial-1798440728759961100.jsonl',
        '3c43e8a4485cd0835fe46fe182b4c5c52ffa4ce76b5c4e559dc34aae98e42b36')]
    if list(logs) != [r['case']['key'] for r in rows]:
        raise ValueError('Mismatched executions')
    pairs = [p for row in rows for p in opportunities(row, logs[row['case']['key']])]
    for pair in pairs:
        print(json.dumps(pair))
    print(json.dumps(dict(episodes=len(rows), pairs=len(pairs), per_case=Counter(p['key'] for p in pairs),
                          median_ms=round(median(p['window'] for p in pairs), 2),
                          over_200=sum(p['window'] > 200 for p in pairs),
                          median_service_ms=median(p['ms'] for p in pairs if p['ms'] is not None),
                          tools=Counter(p['tool'] for p in pairs if p['tool']),
                          fits=Counter(p['tool'] for p in pairs if p['fits']))))


if __name__ == '__main__':
    main()
