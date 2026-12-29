"""Audit synthetic receipts, continuation identity and internal RMS silence."""
from collections import Counter
from hashlib import sha256
import json
from statistics import median

import audit as prior
import bank
import panel


def distributions(rows):
    observed = [r for r in rows if r.get('times') and r['ok']]
    def summary(values):
        return dict(n=len(values),median=median(values),maximum=max(values)) if values else dict(n=0)
    return dict(n=len(rows),passed=sum(r['ok'] for r in rows),
                speech_ms=summary([r['speech_end'] for r in rows if 'speech_end' in r]),
                first_ms=summary([r['times'][0] for r in observed]),
                after_end_ms=summary([r['times'][0]-r['speech_end'] for r in observed]),
                early=[r['key'] for r in observed if r['times'][0]<r['speech_end']],
                during_plan=[r['key'] for r in rows if any(t<r['speech_end'] and event=='plan'
                             for t,event,_ in r.get('events',[]))])


def approvals(row, board, route, check):
    state = dict(legend=board['expanded'],checked=set(board['on']),route=board['selected'])
    for i,(_,text,accepted) in enumerate(row['reviews']):
        if not accepted:
            check(not row['ok'])
            break
        check(i<len(route))
        step = route[i]
        allowed = panel.permits(board,state,step)
        check(text in allowed)
        if i<len(row['execution_entries']):
            check(row['execution_entries'][i][1]==allowed[text][0])
        if step=='legend+':
            state['legend'] = True
        elif step in board['choices']:
            state['route'] = step
        else:
            state['checked'].symmetric_difference_update([step[:-1]])
    if row['ok']:
        check(row['after']['route']==state['route'] and row['after']['legend']==state['legend']
              and set(row['after']['checked'])==state['checked'])


def read(directory, suite, reservation, check, digest):
    meta = json.loads((directory/'manifest.json').read_bytes())
    inventory = json.loads((directory/'inventory.json').read_bytes())
    ledger = directory/'receipts.jsonl'
    check(meta['complete'] and meta['reservation']==reservation and digest(ledger)==meta['sha256']
          and meta['host'].lower()=='imperio.exe' and meta['subject']['version']=='0.2.27'
          and all(meta['subject'][k]==inventory[k] for k in ('host','product','version','inventory','service')))
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    keys = [r['key'] for r in rows]
    phases = [item['phase'] for item in meta['services']]
    check(keys==meta['keys'] and all(s['passed'] for s in meta['services']))
    summary = dict(inventory=inventory['inventory'],keys=keys,passed=sum(bool(r['ok']) for r in rows),
                   probe=meta['probe'],sha256=meta['sha256'])
    if meta['probe']:
        check(len(rows)==5 and all(r['ok'] for r in rows) and phases==['empty']*13
              and len({(k[0],suite.fixture(k)['site']) for k in keys})==5)
        return summary
    check(keys==list(suite.TASKS) and meta['native'] and meta['bank']==digest(bank.BANK)
          and phases==['empty']*2+['owned']*(1+2*len(keys))+['empty'])
    audio = bank.audit(suite,reservation)
    check(json.loads((directory/'sound.json').read_bytes())==audio)
    tags,pauses = {},{}
    strata = {}
    for i,row in enumerate(rows):
        key = row['key']
        task, clip = suite.fixture(key),audio[key]
        check(clip==row['clip'] and row['seed']==suite.seed(key)
              and all(row[k]==task[k] for k in ('group','voice','gesture')))
        if key[0]=='b':
            check(row['checksums']==suite.identities(suite.build(key)[2]))
        else:
            board = suite.data['boards'][task['site']]
            check(row['checksums']['board']==sha256(json.dumps(board).encode()).hexdigest())
        goal = 'negative' if not task['route'] else 'simple' if len(task['route'])==1 else 'compound'
        length = 'long' if len(task['words'].split())>=16 else 'shorter'
        quiet = pauses[key] = max((ms for _,ms in clip['quiet']),default=0)
        bin_name = ('none' if not quiet else '10-90' if quiet<100 else
                    '100-190' if quiet<200 else '200-300')
        for group in ('chrome' if key[0]=='b' else 'qt','voice_'+task['voice'],task['group'],task['gesture'],length,goal,
                      length+'_'+goal,'rename' if task['rename'] else 'static',
                      'quiet_'+bin_name,'continued' if task['follows'] else 'fresh'):
            strata.setdefault(group,[]).append(row)
        for group in ('unnamed','revision'):
            if key in suite.data[group]:
                strata.setdefault(group,[]).append(row)
        if row.get('kind')=='dependency':
            check(task['follows'] and not row['ok'] and not rows[i-1]['ok']
                  and rows[i-1]['key']==row['blocked_by']==task['follows'])
            tags[key] = ['dependency']
            continue
        check(clip['duration_ms']==row['speech_end'] and row['pcm_sha256']==clip['sha256'])
        if task['follows']:
            last = rows[i-1]
            check(last['ok'] and last['key']==task['follows'] and last['origin']==row['origin'])
            fields = ('key','order','y','documents','tabs','versions')
            check(row['continued']==all(last['after'][k]==row['before'][k] for k in fields))
        tags[key] = prior.flags(row,task)
        if key[0]=='q':
            approvals(row,board,task['route'],check)
        if row['ok']:
            prior.positive_proof(row,task,suite,check)
            if task['follows']:
                check(row['continued'] and rows[i-1]['ok'] and rows[i-1]['origin']==row['origin'])
            if task['rename']:
                check(row['rename_required'] and row['rename_observed'])
    summary.update(tags=tags,quiet_ms=pauses,presented=sum(r.get('kind')!='dependency' for r in rows),
                   counts=dict(Counter(tag for group in tags.values() for tag in group)),
                   approvals=[r['key'] for r in rows if any(a[2] for a in r.get('reviews',[]))],
                   all=distributions(rows),groups={k:distributions(v) for k,v in strata.items()})
    return summary
