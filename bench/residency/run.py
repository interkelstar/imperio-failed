"""Compare public policy residency using the signed E4B worker. No desktop or ASR."""
import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'engine')]
from workload import (ROOT, KEYS, PRIMARY, POLICIES, Order, current, digest, fingerprints,
                      history, layouts, public, schedules)

WORKLOAD = 'b435b039b07d8a4d2e2bab5a449eb95a779cd0935911ffc9c27aeb7a3e8bc1ae'


def ms(start):
    return round(1000*(clock()-start), 3)


def verify_launch(transport, size, args, kw):
    """Same worker and guard as memory_edge.verify, with arm-specific parallel count."""
    app = transport.APP
    assert args[:2] == [str(app), 'serve'] and transport.digest(app) == transport.EXPECTED
    for flag in ('--offline', '--log-disable', '--no-webui', '--no-agent', '--no-mmproj',
                 '--no-cache-idle-slots', '--no-context-shift', '--kv-unified', '--swa-full'):
        assert args.count(flag) == 1
    for flag, value in {'--model': str(transport.MODEL/transport.engine.MODELS['e4']),
                        '--host': '127.0.0.1', '--parallel': str(size),
                        '--ctx-size': '14336', '--ubatch-size': '128', '--fit': 'off',
                        '--kv-unified-per-slot': '4096', '--cache-ram': '0',
                        '--device': 'Vulkan0', '--gpu-layers': 'all'}.items():
        assert args.count(flag) == 1 and args[args.index(flag)+1] == value, flag
    assert not set(args).intersection(('--cache-type-k', '--cache-type-v', '--override-tensor'))
    assert kw['creationflags'] == subprocess.CREATE_NO_WINDOW and kw['cwd'] == app.parent
    assert kw['env']['LLAMA_API_KEY'] and kw['env']['HF_HUB_OFFLINE'] == '1'
    assert all(kw[key] == subprocess.DEVNULL for key in ('stdin', 'stdout', 'stderr'))


def profile(transport, api, checks, reuse=False):
    class Measured(transport.Profile):
        def _check_prefixes(self):
            return checks.copy()

        def _route(self, slot, formatted, limit):
            # Only the public scope prefix may be displaced. An earlier
            # request must already have paid for every byte of this one.
            if (reuse and slot == 2 and 15 in self._used
                    and not formatted.startswith(self._head+api.ATTRIBUTION)
                    and not any(formatted.startswith(self._head+s) for s in self._checks.values())
                    and len(formatted.encode())+limit+32 <= self._reserved[15]):
                slot = 15
            return super()._route(slot, formatted, limit)

        def prepare(self, prompt):
            self.logical = 1
            self.active = transport.LOCAL.caller = self.row('stream')
            try:
                return super().prepare(prompt, current)
            finally:
                del transport.LOCAL.caller

        def ask(self, prompt, *args, **kw):
            self.logical = kw.get('slot', 0)
            return super().ask(prompt, *args, **kw)

        def _request(self, conn, method, path, body):
            row = transport.LOCAL.row
            if path == '/completion':
                slot = body['id_slot']
                if body.get('stream'):
                    # Preserve every byte except the physical slot for paired equality.
                    row['request'] = digest(dict(body, id_slot=self.logical))
                    target = self.logical
                    if target in (1, 2) and body['n_predict']:
                        for k, prefix in checks.items():
                            if k >= 5 and body['prompt'].startswith(self._head + prefix):
                                target = k
                                break
                    if reuse and target == 2 and slot == 15:
                        assert self.phase in ('reported', 'proposal', 'purpose')
                        assert self.logical == 2 and self._reserved[15] > self._static[15]
                        assert len(body['prompt'].encode())+body['n_predict']+32 <= self._reserved[15]
                        target = 15
                    row.update(logical=self.logical, target=target, reserve=sum(self._reserved.values()))
                    assert row['reserve'] <= 6144 and (target == slot or slot == 1 and target >= 2)
                    assert slot not in checks or slot in self._used
                    assert slot != 1 or self._screen
                else:
                    instruction = {0: api.PRIME, 1: '', 2: api.ATTRIBUTION, **checks}[slot]
                    assert body['prompt'] == (self._head + instruction if instruction else '.')
                    assert body['cache_prompt'] == bool(instruction) and body['n_predict'] == 1
                    row['restore'] = slot
            if path == '/tokenize':
                assert body['content'] in {self._head+p for p in (api.ATTRIBUTION, *checks.values())}
            return super()._request(conn, method, path, body)

    return Measured


def reset(e, api, *, initial=False):
    slots = ([1] if e._screen else []) + [0, 2, *sorted(e._used)]
    index = len(e.record['rows'])
    start = clock()
    if initial:
        e.prime(api.PRIME)
    else:
        e.forget()
    elapsed = ms(start)
    rows = e.record['rows'][index:]
    assert [r['restore'] for r in rows] == slots and all(r['ok'] for r in rows)
    assert not e._screen and not e._used and e._reserved == e._static
    assert e._socket is None and (not e._reader or not e._reader.is_alive())
    return dict(ms=elapsed, slots=slots)


def ledger(engine, designs, fixed):
    """Dry capacity checks only. The real worker measures all public sizes itself."""
    for arm, checks in designs.items():
        e = object.__new__(engine.Engine)
        e._checks, e._head = checks, '<|turn>user\n'
        for name, prefix in fixed.items():
            e._reserved = {k: 64 for k in range(2, 3+len(checks))}
            prompt = e._head + prefix + '"fixture"'
            target = next((k for k,v in checks.items() if v == prefix), 2)
            assert (target > 2) == (arm in 'CD' or arm in 'BE' and name == 'scope')
            assert e._route(2, prompt, 84) == target
            before = e._reserved.copy()
            assert e._route(2, prompt, 1) == target and e._reserved == before
            # Fill the other checks up to the exact shared ceiling.
            for other in e._reserved:
                if other != target:
                    e._reserved[other] += min(4096-e._reserved[other], 6144-sum(e._reserved.values()))
            assert sum(e._reserved.values()) == 6144
            full = e._reserved.copy()
            assert e._route(2, prompt+'x', 84) == 1 and e._reserved == full


def trial(e, api, recipe):
    e.group, e.phase = recipe['key'], 'prepare'
    start = clock()
    assert e.prepare(recipe['prepare'])
    prepare = ms(start)
    signature = [(e.active['request'], None)]
    active = clock()
    calls = []
    for i, (name, prompt, limit, kw) in enumerate(recipe['calls'], 1):
        e.phase = name
        begin = clock()
        e.ask(prompt, limit, current=current, **kw)
        row = e.active
        elapsed = ms(begin)
        if i == recipe['boundary']:
            first = ms(active)
        assert {'prompt_n', 'cache_n', 'predicted_n', 'prompt_ms'} <= row['usage'].keys()
        signature.append((row['request'], row['answer']))
        calls.append(dict(name=name, ms=elapsed, **{k: row[k] for k in (
            'logical', 'target', 'slot', 'reserve', 'ttft', 'usage', 'request', 'answer')}))
    duration = ms(active)
    e.phase = 'forget'
    cleared = reset(e, api)
    return dict(key=e.group, prepare=prepare, gate=first, active=duration,
                reset=cleared['ms'], restored=cleared['slots'], cycle=ms(start),
                policy=round(sum(r['ms'] for r in calls if r['name'] in POLICIES), 3),
                fresh=sum(r['usage']['prompt_n'] for r in calls),
                cache=sum(r['usage']['cache_n'] for r in calls),
                spill=[r['name'] for r in calls if r['target'] != r['slot']],
                high_water=max(r['reserve'] for r in calls), calls=calls, signature=digest(signature))


def revoke(e, api, recipe):
    """Cancel each candidate family after its first token. Never retry that request."""
    results = {}
    for name, prompt, limit, kw in recipe['calls']:
        if name not in POLICIES:
            continue
        e.group, e.phase = 'revocation', name
        seen = []
        def stop(_):
            seen.append(clock())
            e.cancel()
        try:
            e.ask(prompt, limit, on_token=stop, current=current, **kw)
            raise AssertionError('Cancelled result escaped')
        except InterruptedError:
            assert len(seen) == 1
        elapsed = ms(seen[0])
        slot = e.active['slot']
        assert slot == 2 or slot in e._used or slot == 1 and e._screen
        e.phase = 'forget'
        cleared = reset(e, api)
        assert slot in cleared['slots']
        results[name] = dict(slot=slot, cancel_ms=elapsed, reset=cleared)
    assert tuple(results) == POLICIES
    return results


def run_arm(transport, api, directory, arm, checks, tasks):
    size = 3 + len(checks)
    record = dict(arm=arm, watch={}, rows=[], cases=[], prefixes={k: digest(v) for k,v in checks.items()})
    def verify(args, kw):
        verify_launch(transport, size, args, kw)
    try:
        start = clock()
        with patch.object(transport, 'verify', verify), patch.object(
                transport, 'Profile', profile(transport, api, checks, arm=='E')), transport.worker(record, directory) as (e, guard):
            record['load'] = ms(start)
            assert e._checks == checks and e._public == '' and e._used == set(checks)
            assert set(e._static) == set(range(2, size)) and sum(e._static.values()) <= 6144
            record['static'] = e._static.copy()
            e.phase = 'prime'
            record['prime'] = reset(e, api, initial=True)['ms']
            assert [r['n_ctx'] for r in e._post('GET', '/slots')] == [4096]*size
            print(arm, 'load', record['load'], 'prime', record['prime'],
                  'reserved', sum(e._static.values()), flush=True)
            for task in tasks:
                guard.phase = task['key']
                row = trial(e, api, task)
                record['cases'].append(row)
                print(arm, row['key'], 'gate', row['gate'], 'cycle', row['cycle'],
                      'reserve', row['high_water'], 'spills', row['spill'], flush=True)
            for prev, following in zip(record['cases'], record['cases'][1:]):
                prev['next_ttft'] = prev['reset'] + following['prepare'] + following['calls'][0]['ttft']
            guard.phase = 'cancel'
            record['revoke'] = revoke(e, api, tasks[0])
            transport.lightweight()
        record['complete'] = True
    finally:
        write(directory/'profile.json', record)
    return record


def compare(records):
    reference = next(record for record in records if record['arm'] == 'A')
    assert [r['key'] for r in reference['cases']] == list(KEYS)
    result = []
    for record in records:
        diffs = []
        for a,b in zip(reference['cases'], record['cases'], strict=True):
            assert a['key'] == b['key']
            changed = [i for i,(x,y) in enumerate(zip(a['calls'], b['calls'], strict=True))
                       if x['request'] != y['request'] or x['answer'] != y['answer']]
            deltas = {k:round(b[k]-a[k], 2) for k in
                      ('prepare','gate','active','policy','reset','cycle','fresh','cache','next_ttft') if k in a}
            diffs.append(dict(key=a['key'], same=a['signature'] == b['signature'], changed=changed, **deltas))
        mem = record['memory']['timeline']
        result.append(dict(arm=record['arm'], same=all(d['same'] for d in diffs), pairs=diffs,
                           min_commit_spare=min(r['headroom'] for r in mem),
                           min_ram=min(r['available'] for r in mem), peak=max(r['peak_commit'] for r in mem),
                           prime=record['prime'], load=record['load'],
                           spills=sum(len(r['spill']) for r in record['cases']),
                           total=round(sum(r['cycle'] for r in record['cases']),2),
                           primary={k:round(median(d[k] for d in diffs if d['key'] in PRIMARY), 2)
                                    for k in ('gate','policy','reset','cycle')}))
    return result


def write(path, data):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(data, f, allow_nan=False, indent=2)
        f.write('\n')


def exercise(transport, api, order, designs, tasks):
    assert transport.digest(transport.APP) == transport.EXPECTED
    for i, expected in enumerate(transport.WEIGHTS, start=1):
        path = transport.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf'
        assert transport.digest(path) == expected
    home = Path(tempfile.mkdtemp(dir=transport.LAB, prefix='residency-'))
    assert home.resolve(strict=True) == home
    print(home, flush=True)
    records = []
    for i, arm in enumerate(order):
        directory = home/f'{i}-{arm}'
        directory.mkdir()
        records.append(run_arm(transport, api, directory, arm, designs[arm], tasks))
    summary = compare(records)
    mirror = compare(records[len(order)//2:]) if order in ('ABCDDCBA','AEEA') else []
    same = all(r['same'] for r in summary)
    write(home/'summary.json', dict(order=order, same=same, delta_vs_first_A=summary, reverse=mirror))
    for row in summary:
        print({k:v for k,v in row.items() if k != 'pairs'}, flush=True)
    if not same:
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--order', choices=('AB','AC','AD','ABC','ABCD','DCBA','ABCDDCBA','AEEA'), default='ABCD')
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B')
    fingerprints()
    print(json.dumps(history()))
    assert 'desk_intent' not in sys.modules and 'desk_actions' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=Order)}):
        import desk_intent as api
        import desk_engine as engine
        assert all(Path(m.__file__).resolve() == ROOT/'src'/(m.__name__+'.py') for m in (api, engine))
        assert engine.CONTEXT == 4096 and engine.CHECK_BUDGET == 6144
        tasks = list(schedules(api))
        fixed = public(api)
        designs = layouts(api, engine.Engine._check_prefixes())
        designs['E'] = designs['B'].copy()
        assert designs['E'][15] == api.SCOPE_PRIME
        ledger(engine, designs, fixed)
        assert digest(tasks) == WORKLOAD
        assert [len(t['calls']) for t in tasks] == [15,10,13,2,7,13]
        for task in tasks:
            for name, prompt, _, kw in task['calls']:
                if name in fixed:
                    assert prompt.startswith(fixed[name]) and kw['slot'] == 2
        print('workload', digest(tasks), 'slots', {k:3+len(v) for k,v in designs.items()}, flush=True)
        if not args.live:
            return
        import transport
        assert transport.engine is engine and transport.APP == engine.SERVER
        transport.lightweight()
        with transport.owner():
            exercise(transport, api, args.order, designs, tasks)


if __name__ == '__main__':
    main()
