"""Summarize transport.py event records. No prompt, response or key logging."""
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import median
import sys


def distribution(values):
    a = sorted(values)
    assert a and all(isfinite(x) for x in a)
    return [round(x,3) for x in (median(a), a[ceil(.95*len(a))-1], a[-1])]


def interval(row, a, b):
    elapsed = row['ns'][b] - row['ns'][a]
    assert elapsed >= 0, (a,b)
    return elapsed/1e6


def timing(rows, stream):
    spans = dict(connect=('connect','connected'), open_to_lookup=('connect','listen'),
                 listener=('listen','listened'), additional_peer_check=('connected','verified'),
                 request_to_headers=('request','headers'), send=('send','sent'),
                 sent_to_headers=('sent','headers'), total=('start','end'))
    if stream:
        spans.update(dispatch=('start','reader'), data_from_headers=('headers','data'),
                     first_from_data=('data','first'), first=('start','first'),
                     first_queue=('first','got_first'), owner_first=('start','got_first'),
                     metrics_from_first=('first','metrics'), metrics_queue=('metrics','got_metrics'),
                     owner_from_metrics=('metrics','end'))
    table = {k:distribution(interval(r,*points) for r in rows) for k,points in spans.items()}
    if stream:
        for key in ('prompt_ms','predicted_ms','prompt_n','cache_n','predicted_n'):
            table['worker_'+key] = distribution(r['usage'][key] for r in rows)
        # This residual also includes worker-side scheduling, model overhead,
        # sampling and streaming. It cannot be attributed to HTTP alone.
        table['outside_worker_timers'] = distribution(
            interval(r,'start','end') - r['usage']['prompt_ms'] - r['usage']['predicted_ms']
            for r in rows)
    return dict(n=len(rows), **table)


def summarize(record):
    rows = record['rows']
    pairs = record['pairs']
    assert not record['memory']['error'] and not record['watch']['unexpected']
    assert len(pairs) == 12
    result = dict(order='median, nearest-rank p95, maximum in ms except token counts',
                  resamples=sum(bool(r.get('resampled')) for r in rows))
    for mode in ('alone','checked'):
        tasks = [g for g in pairs if g['mode'] == mode]
        assert len(tasks) == 6 and len({g['index'] for g in tasks}) == 6
        series = {key:[] for key in ('active','reset','connect_active','listener_active',
                                     'connect_reset','listener_reset','active_listener_pct')}
        for task in tasks:
            group = f"{task['index']}-{mode}"
            calls = [r for r in rows if r['group'] == group]
            active = [r for r in calls if r['kind'] == 'stream']
            reset = [r for r in calls if r['kind'] == 'sync']
            assert [r['phase'] for r in active] == (
                ['plan','attribution','withdrawal'] if mode == 'checked' else ['plan'])
            assert reset and all(r['phase'] == 'reset' and r['ok'] for r in reset)
            series['active'].append((task['active_end']-task['start'])/1e6)
            series['reset'].append((task['end']-task['active_end'])/1e6)
            for kind, group_rows in (('active',active), ('reset',reset)):
                series['connect_'+kind].append(sum(interval(r,'connect','connected') for r in group_rows))
                series['listener_'+kind].append(sum(interval(r,'listen','listened') for r in group_rows))
            series['active_listener_pct'].append(100*series['listener_active'][-1]/series['active'][-1])
        result[mode] = {k:distribution(v) for k,v in series.items()}
    result['different_plans'] = []
    for i in range(6):
        copies = [r for r in rows if r['group'] in (f'{i}-checked', f'{i}-alone') and r['phase'] == 'plan']
        assert len(copies) == 2 and copies[0]['input'] == copies[1]['input']
        if copies[0]['answer'] != copies[1]['answer']:
            result['different_plans'].append(i)
    for phase in ('control','reset','plan','attribution','withdrawal','replacement'):
        samples = [r for r in rows if r['phase'] == phase]
        result[phase] = timing(samples, phase not in ('control','reset'))
    result['interrupt'] = {}
    for r in rows:
        if r['phase'] != 'interrupt':
            continue
        assert r['interrupted'] and 'answer' not in r
        ns = r['ns']
        start, end = r['revoke']['start'], r['revoke']['end']
        trigger = ns[r['group'].split('-')[-1]]
        assert trigger <= start <= min(ns['end'], ns['drained'], end)
        replacement, = [v for v in rows if v['group'] == r['group'] and v['phase'] == 'replacement']
        assert replacement['ns']['reader'] >= ns['drained']
        result['interrupt'][r['group']] = dict(
            scheduling=round((start-trigger)/1e6,3), signal=round((end-start)/1e6,3),
            return_to_caller=round((ns['end']-start)/1e6,3),
            reader_done=round((ns['drained']-start)/1e6,3),
            first_replacement=round((replacement['ns']['first']-start)/1e6,3))
    assert len(result['interrupt']) == 4
    return result


if __name__ == '__main__':
    parent = Path(__file__).resolve().parents[2]/'.local/engine-lab'
    source = Path(sys.argv[1]).resolve(strict=True)
    if (source.parent.parent != parent or not source.parent.name.startswith('transport-')
            or source.name != 'result.json'):
        raise SystemExit('Expected a local synthetic transport result')
    print(json.dumps(summarize(json.loads(source.read_bytes())), indent=2))
