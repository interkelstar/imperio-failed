"""Compare function proposals with independent references, never authorizing them."""
from math import ceil

from panel import GROUPS, check, context
from references import active, words
from compare31 import edits, stats


def identity(event):
    v = event['value']
    return v['revision'], v['words'], v['sealed'], v['chain'], event['key']


def clip(row, d, audio):
    speech, drafts = row['speech'], row['proposals']
    end, release = audio['duration_ms'], row['release']
    second = audio['second_ms']
    target, initial = d['expected'], d['before']
    positive = bool(target)
    last = speech[-1] if speech else None
    sealed = bool(last and last['value']['sealed'])
    truth = words(' '.join(d['parts']))
    text = words(last['value']['words']) if sealed else []
    lost = bool(last and last['value']['lost_guard'])
    quoted = bool(last and last['value']['quoted'])
    drift = bool(last and last['value']['epoch'] != row['epoch'])
    known = {}
    for event in speech:
        rev = event['value']['revision']
        check(known.setdefault(rev, identity(event)) == identity(event))
    for p in drafts:
        rev, live = p['revision'], p['live_revision']
        check(known[rev][2] == p['sealed'] and known[rev][-1] == p['key'])
        check(p['current'] == (p['key'] == known[live][-1] and p['key'][0] == p['epoch']))
        check(p['exact'] == (p['current'] and rev == live))
    final = drafts[-1] if drafts else None
    usable = bool(sealed and not (lost or drift or row['timeout'] or row['faults'])
                  and row['flushed'] is not None and final and final['complete'] and final['exact']
                  and final['revision'] == last['value']['revision'] and final['sealed'])
    ops = final['ops'] if usable else None
    ready = max(last['ms'], final['ms'], row['flushed']) if usable else None
    eligible = usable and not (quoted or final['indirect'])
    match = eligible and positive and ops == target
    complete_first = eligible and positive and ops[:1] == target[:1]
    outcome = ('missing' if not usable else
               ('false_active' if active(ops) else 'abstain') if not positive else
               'match' if match else 'first_only' if complete_first else
               'wrong_first' if active(ops) else 'abstain')
    early = [p for p in drafts if p['ms'] < end and not p['released'] and active(p['ops'])]
    current = [p for p in early if p['exact']]
    relevant = [p for p in current if not (p['indirect'] or p['key'][2] or p['key'][4])]

    def life(p):
        bounds = [end,release]
        bounds.extend(s['ms'] for s in speech if s['value']['revision'] > p['revision'])
        bounds.extend(ms for ms,epoch in row['epochs'] if epoch > p['epoch'])
        return max(0.,min(bounds)-p['ms'])

    during = [p for p in relevant if second is not None and p['ms'] < second]
    later = [p for p in relevant if second is not None and p['ms'] >= second]
    suitable = [p for p in relevant if positive and p['ops'][:1] == target[:1]]
    exact = [p for p in suitable if p['complete'] and p['ops'] == target]
    counts = dict(speech=len(speech), drafts=len(drafts), early_active=len(early),
                  stale=len(early)-len(current), current=len(current), relevant=len(relevant),
                  matching_first=len(suitable), matching_complete=len(exact),
                  different_first=len(relevant)-len(suitable),
                  before_second=len(during), before_matching_initial=sum(p['ops']==initial for p in during),
                  after_second=len(later), after_matching_initial=sum(p['ops']==initial for p in later),
                  after_different_first=sum(not positive or p['ops'][:1]!=target[:1] for p in later))
    flags = dict(sealed=sealed, text_exact=truth==text, lost=lost, quoted=quoted, bad_epoch=drift,
                 available=usable, indirect=bool(usable and final['indirect']), first=complete_first,
                 match=match, negative_active=outcome=='false_active',
                 negative_abstain=not positive and outcome=='abstain',
                 early_full_150=any(life(p)>=150 for p in exact),
                 same_function_repair=d['group']=='repair' and initial==target)
    delays = dict(first_text=speech[0]['ms'] if speech else None,
                  first_live_match=suitable[0]['ms'] if suitable else None,
                  first_live_full=exact[0]['ms'] if exact else None,
                  longest_live_full=max(map(life,exact),default=None),
                  seal_after_end=last['ms']-end if sealed else None,
                  ready_after_end=ready-end if usable else None,
                  ready_after_release=ready-release if usable else None,
                  match_after_end=ready-end if match else None,
                  peak_age=max(a['age_ms'] for a in row['audio']), peak_lag=max(row['lag']))
    return dict(id=d['id'], group=d['group'], kind=d['kind'], split=second is not None,
                outcome=outcome, final=ops, expected=target, before=initial,
                errors=edits(truth,text), words=len(truth), flags=flags, counts=counts, ms=delays)


def summarize(deck, rows, info):
    check(list(deck) == list(info) == [r['key'] for r in rows])
    results = []
    for row in rows:
        key = row['key']
        d, audio = deck[key], info[key]
        frames = row['frames']
        check(row['context'] == context(d['kind']) and row['duration'] == audio['duration_ms']
              and audio['sha256'] == row['expected_sha'] == row['decoded_sha']
              and frames == ceil(row['duration']/40) == len(row['audio']) == len(row['lag'])
              and row['samples'] == row['decoded'] == frames*640
              and row['release'] >= frames*40 and row['flushed'] is not None
              and row['padding'] in (0,4) and row['wire'] and min(row['lag']) >= 0
              and max(a['age_ms'] for a in row['audio']) <= 850
              and not (row['sent'] or row['count'] or row['timeout'] or row['faults'])
              and row['empty_jobs'])
        results.append(clip(row,d,audio))

    def totals(part):
        nwords, errors = (sum(r[k] for r in part) for k in ('words','errors'))
        return dict(n=len(part), words=nwords, errors=errors, wer=errors/nwords,
                    outcomes={k:sum(r['outcome']==k for r in part) for k in
                              ('missing','false_active','abstain','match','first_only','wrong_first')},
                    flags={k:sum(r['flags'][k] for r in part) for k in part[0]['flags']},
                    counts={k:sum(r['counts'][k] for r in part) for k in part[0]['counts']},
                    clips_with={k:sum(r['counts'][k]>0 for r in part) for k in part[0]['counts']},
                    ms={k:stats(r['ms'][k] for r in part) for k in part[0]['ms']})
    groups = {k:totals([r for r in results if r['group']==k]) for k in GROUPS}
    groups.update(all=totals(results), positive=totals([r for r in results if r['expected']]),
                  split=totals([r for r in results if r['split']]),
                  whole=totals([r for r in results if not r['split']]))
    return dict(groups=groups, clips=results, frames=sum(r['frames'] for r in rows))
