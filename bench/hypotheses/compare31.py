"""Paired Cirrus publication metrics. Only archived synthetic records are read."""
from math import ceil
from statistics import median

from references import active, check, score, words


def edits(left, right):
    previous = list(range(len(right)+1))
    for i, a in enumerate(left, 1):
        row = [i]
        for j, b in enumerate(right, 1):
            row.append(min(row[-1]+1, previous[j]+1, previous[j-1]+(a != b)))
        previous = row
    return previous[-1]


def stats(values):
    seq = sorted(x for x in values if x is not None)
    if not seq:
        return dict(n=0)
    return dict(n=len(seq), median=median(seq), p90=seq[ceil(.90*len(seq))-1],
                p95=seq[ceil(.95*len(seq))-1], maximum=seq[-1])


def clip(row, suite):
    s = score(row, suite)
    speech, drafts, wire = row['speech'], row['proposals'], row['wire']
    key, cohort, end = s['key'], s['cohort'], row['duration']
    positive = cohort in ('independent', 'dependent')
    expected = s['expected'] if positive else []
    truth = words(suite.TASKS[key]['words'])
    check(truth and wire and row['decoded_sha'] == row['expected_sha']
          and not (row['timeout'] or row['faults']))
    text = words(speech[-1]['value']['words']) if s['sealed'] else []
    # Formed may change without advancing a revision. The words, key,
    # seal and (where present) chain must be unique for each revision.
    by_rev = {}
    for event in speech:
        v = event['value']
        identity = (event['key'], v['words'], v['sealed'], v.get('chain'))
        check(by_rev.setdefault(v['revision'], identity) == identity)
    for p in drafts:
        source = by_rev[p['revision']]
        check(source[0] == p['key'] and source[2] == p['sealed'])
        check(not p['current'] or p['key'] == by_rev[p['live_revision']][0])

    def early(p):
        return p['ms'] < end and not p['released']

    def current(p):
        return p['current'] and p['revision'] == p['live_revision']

    def first(p):
        return positive and p['ops'][:1] == expected[:1]

    def usable(p):
        return (current(p) and active(p['ops']) and not p['indirect']
                and not p['key'][2] and not p['key'][4]
                and (p['sealed'] or not p['released']))

    early_all = [p for p in drafts if early(p)]
    early_active = [p for p in early_all if active(p['ops'])]
    exact = [p for p in early_active if current(p)]
    suitable = [p for p in drafts if usable(p) and first(p)]
    complete = [p for p in suitable if p['complete']]
    full = [p for p in complete if p['ops'] == expected]
    stale = [p for p in drafts if not current(p)]
    # Preserve the frozen .30 key-only scores too. A key collision or a
    # waiting unsealed draft must not earn credit for a final decision here.
    final = drafts[-1] if drafts else None
    available = bool(s['ready_ms'] is not None and current(final) and final['sealed']
                     and final['revision'] == speech[-1]['value']['revision'])
    first_ready = bool(available and usable(final) and first(final))
    match = bool(first_ready and final['ops'] == expected)
    counts = dict(speech=len(speech), drafts=len(drafts), stale=len(stale),
                  stale_active=sum(active(p['ops']) for p in stale),
                  early=len(early_all), early_active=len(early_active),
                  early_key_active=sum(p['current'] for p in early_active),
                  early_stale_key=sum(not p['current'] for p in early_active),
                  early_stale_active=len(early_active)-len(exact),
                  early_current_active=len(exact),
                  early_current_complete=sum(p['complete'] for p in exact),
                  early_stale_full=sum(not current(p) and p['complete'] and p['ops'] == expected
                                       for p in early_active),
                  early_wrong_first=sum(positive and not first(p) for p in exact),
                  early_suitable=sum(early(p) for p in suitable),
                  early_complete_first=sum(early(p) for p in complete),
                  early_complete_route=sum(early(p) for p in full))
    flags = dict(exact_text=s['exact_text'], sealed=s['sealed'], lost_guard=s['lost_guard'],
                 bad_epoch=s['bad_epoch'], indirect=s['indirect'], available=available,
                 final_active=available and s['final_active'], frozen_match=s['exact_shape'] is True,
                 match=match, read_match=match and 'read' in expected,
                 first_active_right=next((first(p) for p in drafts if usable(p)), False),
                 final_first=first_ready,
                 lag_one_frame=s['max_lag_ms'] >= 40)
    delays = {field:s[field] for field in ('first_text_ms','first_any_ms','sealed_after_end_ms',
                                          'peak_age_ms','max_lag_ms')}
    delays.update(
        first_wire_ms=next((w['ms'] for w in wire if w['size'] > 0 and w['text']), None),
        first_formed_ms=next((x['ms'] for x in speech if x['value']['formed']), None),
        first_active_ms=next((p['ms'] for p in drafts if current(p) and active(p['ops'])), None),
        first_stale_active_ms=next((p['ms'] for p in stale if active(p['ops'])), None),
        first_suitable_ms=suitable[0]['ms'] if suitable else None,
        first_suitable_vs_end_ms=suitable[0]['ms']-end if suitable else None,
        first_complete_first_ms=complete[0]['ms'] if complete else None,
        first_complete_route_ms=full[0]['ms'] if full else None,
        release_after_end_ms=row['release']-end,
        ready_after_release_ms=s['after_release_ms'] if available else None,
        ready_after_end_ms=s['after_end_ms'] if available else None,
        ready_since_seal_ms=s['since_seal_ms'] if available else None,
        first_ready_after_end_ms=s['after_end_ms'] if first_ready else None,
        match_after_end_ms=s['after_end_ms'] if match else None)
    return dict(key=key, cohort=cohort, expected=s['expected'], final=s['final'] if available else None,
                reference_words=len(truth), errors=edits(truth, text),
                counts=counts, flags=flags, delays=delays)


def summarize(items):
    errors = sum(x['errors'] for x in items)
    nwords = sum(x['reference_words'] for x in items)
    counts = {k:sum(x['counts'][k] for x in items) for k in items[0]['counts']}
    denom = counts['early_active']
    return dict(n=len(items), errors=errors, words=nwords, wer=errors/nwords,
                early_stale_share=counts['early_stale_active']/denom if denom else None,
                publications=counts,
                clips_with={k:sum(x['counts'][k]>0 for x in items) for k in counts},
                flags={k:sum(x['flags'][k] for x in items) for k in items[0]['flags']},
                delays={k:stats(x['delays'][k] for x in items) for k in items[0]['delays']})


def differences(a, b):
    def wire(row):
        return [{k:v for k,v in x.items() if k not in ('ms','start')} for x in row['wire']]
    def speech(row):
        return [{k:v for k,v in x['value'].items() if k != 'chain'} for x in row['speech']]
    def sealed(row):
        return next((x['words'] for x in reversed(speech(row)) if x['sealed']), None)
    check(all(a[k] == b[k] for k in ('key','context','duration','expected_sha','decoded_sha','frames')))
    return dict(decoder_changed=wire(a) != wire(b), publications_changed=speech(a) != speech(b),
                seal_changed=sealed(a) != sealed(b))


def compare(original, candidate, suite):
    pairs = [dict(key=a['key'], old=clip(a,suite), new=clip(b,suite), **differences(a,b))
             for a,b in zip(original,candidate,strict=True)]
    groups = {}
    for group in ('all','positive','independent','dependent','negative','missing','independent_read'):
        def include(old):
            if group == 'positive':
                return old['cohort'] in ('independent','dependent')
            if group == 'independent_read':
                return old['cohort']=='independent' and 'read' in old['expected']
            return group == 'all' or group == old['cohort']
        part = [p for p in pairs if include(p['old'])]
        old, new = ([p[side] for p in part] for side in ('old','new'))
        deltas = {}
        for k in old[0]['delays']:
            shared, lost, gained = [], [], []
            for a,b in zip(old,new,strict=True):
                x,y = a['delays'][k],b['delays'][k]
                if x is not None and y is not None:
                    shared.append(y-x)
                elif x is not None:
                    lost.append(a['key'])
                elif y is not None:
                    gained.append(a['key'])
            deltas[k] = dict(**stats(shared), faster=sum(x<0 for x in shared), lost=lost, gained=gained)
        groups[group] = dict(old=summarize(old), new=summarize(new), paired_ms=deltas)
    return dict(groups=groups, pairs=pairs)
