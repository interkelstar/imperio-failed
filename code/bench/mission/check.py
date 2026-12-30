"""Paired CPU-only diagnostic for a negative vote. No execution tools."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import time
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = '4d323371c2a521db40c4546aa48411ed4a47ecce63a1ff7a23722af823914021'
KINDS = ('only', 'motive', 'question', 'lookup')


def offline(event, args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


def check(pin):
    sys.addaudithook(offline)
    os.environ.update(OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1',
                      TOKENIZERS_PARALLELISM='false')
    sys.path[:0] = [str(HERE), str(HERE.parent/'arcs'), str(ROOT/'src')]
    from material import tokens, examples
    from next_relevance import Retrieval
    from veto import Veto

    model = Veto.load(ROOT/'.local/mission-dev/veto.npy', pin)
    bank = (HERE/'independent.jsonl').read_bytes().replace(b'\r\n', b'\n')
    assert hashlib.sha256(bank).hexdigest() == PIN
    rows = [json.loads(line) for line in bank.splitlines()]
    assert Counter(row['kind'] for row in rows) == {k:25 for k in KINDS}
    assert sorted(row['id'] for row in rows) == list(range(1,101))
    training = {row[0] for row in examples()}
    inputs = [tokens(row['text'])[0] for row in rows]
    print('distinct', len(set(inputs)), 'training overlap', len(training.intersection(inputs)))
    assert len(set(inputs)) == len(rows) and not training.intersection(inputs)
    weights = json.loads((ROOT/'packaging/weights.json').read_bytes())
    for name in ('next-e5/tokenizer.json', 'next-e5/model.onnx'):
        with (ROOT/'.local'/name).open('rb') as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == weights[name]
    retrieval = Retrieval()
    runs = []
    for case in ('verbatim', 'normalized'):
        decisions, times = {}, []
        totals = Counter()
        for row, clean in zip(rows, inputs, strict=True):
            text = row['text'] if case == 'verbatim' else clean
            start = time.perf_counter()
            try:
                result = model.predict(retrieval, text)
            except ValueError:
                result = None
            times.append(1000*(time.perf_counter()-start))
            decisions[row['id']] = result
            totals[row['kind'],result] += 1
        runs.append(decisions)
        print(case, 'median_ms', round(statistics.median(times), 3),
              'p95_ms', round(sorted(times)[94], 3), 'peak', round(max(times), 3))
        for kind in KINDS:
            print(kind, 'yes no missing', *(totals[kind,r] for r in (True,False,None)))
        print('positive ids', sorted(i for i, vote in decisions.items() if vote))
    print('paired changes', sum(runs[0][i] != vote for i,vote in runs[1].items()))
    assert not {'torch', 'desk_actions', 'desk_session'} & sys.modules.keys()


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    check(sys.argv[1])
