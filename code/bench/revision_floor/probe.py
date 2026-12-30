"""Cost the serial decoder when all three exact prompts are known in advance."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from queue import SimpleQueue
from statistics import median
import sys
import tempfile
from threading import Event
from time import perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ledger

for name in ledger.PINS:
    ledger.pin(name)
sys.path.insert(0, str(HERE.parent/'retire_slots'))
import run as stock
from run import digest, ms, write

BASE = stock.measured
SLOTS = (0, 2, 5)
MARKER = '.'
PREFILL_RULE = 'root ::= '+json.dumps(MARKER)


def current():
    return True


def plan(api, engine, words, progress=None):
    return api.plan(engine, words, current=current, context=api.BROWSER,
                    location='none', progress=progress)


def queries(api, e, words):
    """Derive prompt strings only. No output of a measured inference is supplied."""
    jobs = {}

    class Capture:
        def ask(self, prompt, limit, **kw):
            slot = SLOTS[len(jobs)]
            logical = kw.get('slot', 0)
            assert kw['current']() and '<|' not in prompt and '|>' not in prompt
            assert logical == {0:0, 2:2, 5:1}[slot]
            assert kw['grammar'] == (api.BROWSER_RULE if slot == 0 else 'root ::= "A" | "B"')
            assert kw.get('attribution', False) == (slot == 2)
            assert kw.get('withdrawal', False) == (slot == 5)
            jobs[slot] = logical, e._head+prompt+e._tail+kw.get('prefix',''), limit
            return {0:'["Wait"]', 2:'B', 5:'A'}[slot]

    c = Capture()
    plan(api, c, words)
    assert api.attribution_conflict(c, words, current)
    assert api.withdrawal_conflict(c, words, current)
    assert tuple(jobs) == SLOTS
    return jobs


def receipt(frame, slot, counts):
    """Keep only validated counts and booleans, even on a rejected prefill."""
    counts['frames'] += 1
    terminal = frame.get('stop')
    assigned = frame.get('id_slot')
    counts['assigned'] = type(assigned) is int and (assigned == slot or terminal is False and assigned == -1)
    counts['text'] |= frame.get('content') != ''
    counts['terminal'] = terminal is True
    tokens = frame.get('tokens')
    predicted = frame.get('tokens_predicted')
    assert counts['assigned'] and type(terminal) is bool
    assert not counts['text'] and not frame.get('error') and not frame.get('truncated')
    assert type(predicted) is int and predicted in (0, 1)
    assert isinstance(tokens, list) and counts['frames'] <= 3
    if terminal:
        counts['stop_match'] = frame.get('stop_type') == 'word' and frame.get('stopping_word') == MARKER
        counts['sampled'] = predicted
        assert not tokens and counts['tokens'] == predicted and (not predicted or counts['stop_match'])
        reported = frame.get('timings', {}).get('predicted_n')
        assert type(reported) is int and reported == predicted
    elif predicted:
        # b13219 still includes the token ID in the partial after stripping
        # the stop word. Keep the count only and require terminal proof.
        assert not counts['tokens'] and len(tokens) == 1 and type(tokens[0]) is int and tokens[0] >= 0
        counts['tokens'] += 1
    else:
        assert counts['frames'] == 1 and not tokens


def measured(t, base, backend, api, arm):
    assert arm == 'A' and base is t.engine.Engine

    class Profile(BASE(t, base, backend, api, arm)):
        def _request(self, conn, method, path, body):
            if path != '/completion' or not body.get('stream'):
                return super()._request(conn, method, path, body)
            slot = body['id_slot']
            _, formatted, limit = self.expected[slot]
            assert formatted == body['prompt'] and body['n_predict'] in (0, limit)
            if body['n_predict']:
                assert body.get('logit_bias') == {0:None, 2:[['A',4.596]], 5:[['B',4.596]]}[slot]
                assert body['grammar'] == (api.BROWSER_RULE if slot == 0 else 'root ::= "A" | "B"')
            else:
                assert body['grammar'] == PREFILL_RULE and body['stop'] == [MARKER]
                assert 'logit_bias' not in body
                counts = t.LOCAL.row['receipt'] = dict(frames=0, text=False, tokens=0, terminal=False)
            stream = super()._request(conn, method, path, body)

            @contextmanager
            def bind():
                with stream as response:
                    def read(size):
                        data = response.readline(size)
                        if data.startswith(b'data:'):
                            frame = json.loads(data[5:])
                            if not body['n_predict']:
                                receipt(frame, slot, counts)
                            else:
                                assert (frame['id_slot'] == slot or
                                        not frame['stop'] and frame['id_slot'] == -1)
                        return data
                    yield SimpleNamespace(readline=read)
            return bind()

        def oracle(self):
            """Sequential only, with the original authenticated stream and KV ledger."""
            with self._lease:
                assert not self._demand and not self._stopping() and not self._pristine
                assert not self._reader or not self._reader.is_alive()
                for slot, (logical, formatted, limit) in self.expected.items():
                    # Preserve the high water for the entire forthcoming request.
                    assert self._route(logical, formatted, limit) == slot
                    if slot in self._checks:
                        self._used.add(slot)
                    self.phase = f'prefill-{slot}'
                    self.active = self.row('stream')
                    # The pinned server samples once before testing n_predict.
                    # Constrain that sample to a fixed stop marker. Never
                    # generate a prospective tool, speaker or withdrawal vote.
                    body = dict(prompt=formatted, temperature=0, n_predict=0,
                                grammar=PREFILL_RULE, stop=[MARKER],
                                stream=True, id_slot=slot, cache_prompt=True, seed=0)
                    output = SimpleQueue()
                    # No other caller or reader exists during this synchronous
                    # prefill. The client must see only a terminal receipt.
                    self._receive(body, self._epoch, output, Event())
                    result = output.get_nowait()
                    proof = self.active.get('receipt', {})
                    assert isinstance(result, dict) and output.empty() and self._socket is None, proof
                    assert proof['terminal'] and proof['sampled'] == result['predicted_n'], proof
                    self.active['usage'] = result
                    self.active['ns']['end'] = tick()

    return Profile


def sample(e, api, key, words, mode):
    e.group = key+'-'+mode
    e.expected = queries(api, e, words)
    records = e.record['rows']
    first = len(records)
    setup = tick()
    if mode == 'ideal':
        e.oracle()
    before = len(records)
    progress = []
    e.phase = 'plan'
    start = tick()
    orders = plan(api, e, words, lambda ops: progress.append((tick(), ops[0].op)))
    planned = tick()
    e.phase = 'speaker'
    speaker = api.attribution_conflict(e, words, current)
    checked = tick()
    # Measure both even after Wait or a veto, exactly as in dispatch_batch.
    e.phase = 'withdrawal'
    withdrawal = api.withdrawal_conflict(e, words, current)
    end = tick()
    assert progress and progress[0][1] == orders[0].op
    rows = records[before:]
    assert [r['slot'] for r in rows] == list(SLOTS) and e._used == {5} and not e._screen
    assert [r['slot'] for r in records[first:before]] == (list(SLOTS) if mode == 'ideal' else [])
    for r in rows:
        assert all(type(r['usage'][k]) is int and r['usage'][k] >= 0 for k in ('prompt_n','cache_n'))
    assert rows[1]['answer'] == t_hash('B' if speaker else 'A')
    assert rows[2]['answer'] == t_hash('A' if withdrawal else 'B')
    cleanup = stock.reset(e, api, first)
    assert cleanup['slots'] == [0,2,5]
    return dict(mode=mode, orders=[o.op for o in orders], speaker=speaker, withdrawal=withdrawal,
                first=ms(start,progress[0][0]), plan=ms(start,planned), elapsed=(end-start)/1e6,
                speaker_ms=ms(planned,checked), withdrawal_ms=ms(checked,end),
                prefill=ms(setup,start), erase=cleanup['elapsed'],
                signatures=[digest((r['signature'],r['answer'])) for r in rows],
                fresh=[r['usage']['prompt_n'] for r in rows],
                reused=[r['usage']['cache_n'] for r in rows])


def t_hash(answer):
    return ledger.sha256(answer.encode()).hexdigest()


def evaluate(cases, clocks):
    summary = {}
    for mode in ('ordinary','ideal'):
        values = {r['key']:r[mode] for r in cases}
        fastest = min(v['elapsed'] for v in values.values())
        summary[mode] = dict(minimum=fastest, timing=ledger.summarize(clocks, values, fastest),
                             medians={k:round(median(r[k] for r in values.values()), 3)
                                      for k in ('prefill','first','plan','speaker_ms','withdrawal_ms','elapsed')})
    summary['differences'] = {r['key']:r['different'] for r in cases if r['different']}
    summary['partial'] = [r['key'] for r in cases if not r['warm']]
    summary['paired_ms'] = round(median(r['ideal']['elapsed']-r['ordinary']['elapsed'] for r in cases),3)
    return summary


def pair(e, api, key, words, reverse):
    order = ['ordinary','ideal']
    row = dict(key=key)
    for mode in order[::-1] if reverse else order:
        row[mode] = sample(e, api, key, words, mode)
    a,b = row['ordinary'], row['ideal']
    row['different'] = [k for k,x,y in zip(SLOTS,a['signatures'],b['signatures'],strict=True) if x != y]
    totals = lambda v: [a+b for a,b in zip(v['fresh'],v['reused'],strict=True)]
    row['warm'] = (totals(a) == totals(b) and max(b['fresh']) <= 1 and min(b['reused']) > 0)
    return row


def live(t, api, prompts, clocks, args):
    assert t.APP == t.engine.SERVER and t.digest(t.APP) == t.EXPECTED
    for i, expected in enumerate(t.WEIGHTS, start=1):
        assert t.digest(t.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == expected
    path = Path(tempfile.mkdtemp(dir=t.LAB, prefix='revision-floor-'))
    assert path.resolve(strict=True) == path
    print(path, flush=True)
    record = dict(arm='A', backend=args.backend, app=t.EXPECTED, full=args.full, reverse=args.reverse,
                  pins={**stock.PINS, **ledger.PINS, ledger.JOURNAL:ledger.COMPASS},
                  workloads=digest(prompts), rows=[], watch={}, cases=[])
    try:
        with patch.object(stock, 'measured', measured), stock.worker(
                t, path, record, t.engine.Engine, api) as (e, guard):
            record['initial'] = stock.reset(e, api, 0, initial=True)
            assert [r['n_ctx'] for r in e._post('GET', '/slots')] == [4096]*15
            record['settle'] = stock.reset(e, api, len(record['rows']))
            jobs = list(enumerate(prompts.items()))
            for index, (key, words) in reversed(jobs) if args.reverse else jobs:
                guard.phase = key
                row = pair(e, api, key, words, bool(index % 2) != args.reverse)
                record['cases'].append(row)
                print(key, row['ordinary']['elapsed'], row['ideal']['elapsed'],
                      row['ideal']['fresh'], row['different'], flush=True)
            t.lightweight()
        summary = evaluate(record['cases'], clocks)
        write(path/'summary.json', summary)
        record['complete'] = True
        for mode in ('ordinary','ideal'):
            r = summary[mode]
            print(mode, r['minimum'], r['medians'])
            for label, totals in r['timing'].items():
                print(label, totals['episodes'], totals['counts'])
        print('ideal minus ordinary', summary['paired_ms'], 'differences', summary['differences'],
              'partial', summary['partial'], flush=True)
        if summary['differences'] or summary['partial']:
            raise SystemExit(2)
    finally:
        write(path/'profile.json', record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--full', action='store_true', help='Measure all Cirrus second readings')
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--backend', choices=('cpu','vulkan'), default='vulkan')
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == ledger.ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B')
    for name in stock.PINS:
        stock.pin(name)
    prompts, clocks = ledger.workload(args.full)
    assert digest(prompts) == ('d2df21a948a32af56be505b0bcd95d33588929ba35a22d1759323e326513116d'
                               if args.full else 'b23de68f6ff160e790853f9cdc381f4c2c734629642277a26ab67ec8d9d089ea')
    print('cases', len(prompts), 'workload', digest(prompts), flush=True)
    assert 'desk_intent' not in sys.modules and 'desk_actions' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=stock.Order)}):
        import desk_intent as api
        import transport as t
        assert Path(api.__file__).resolve() == ledger.ROOT/'src/desk_intent.py'
        assert Path(t.engine.__file__).resolve() == ledger.ROOT/'src/desk_engine.py'
        t.lightweight()
        if args.check:
            import dryrun
            dryrun.check(t, api, measured, pair, prompts, clocks, evaluate)
        else:
            with t.owner():
                live(t, api, prompts, clocks, args)


if __name__ == '__main__':
    main()
