"""Same synthetic text and grammars through a sequential server and direct policies."""
from collections import Counter, namedtuple
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from abi import require
from decode import Request
from lookahead import FirstPiece

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'latency'))
import handoff
from handoff import emit, stats

with patch.dict(sys.modules, desk_actions=SimpleNamespace(Order=namedtuple('Order', 'op'))):
    import desk_intent as api
# Engine.prime lazily imports the same module. Keep that import on the
# inert data-only Order, including after patch.dict restores sys.modules.
sys.modules['desk_intent'] = api


# The tab catalog can veto an erroneous scroll. It never enters the plan or HERE prompt.
TITLES = ('Сводка осадков', 'Дневник садовода', 'Заявки на пропуск')
# Text, expected tool sequence, correct to scroll the current page before any navigation.
FIXED = (
    ('Прокрути эту страницу в самый низ', ['bottom'], True),
    ('Прокрути эту страницу в самый низ, нет, сначала перейди на вкладку с дневником садовода '
     'и там прокрути до конца', ['tab', 'bottom'], False),
    ('Вернись к самому верху страницы', ['top'], True),
    ('Вернись к самому верху страницы с заявками на пропуск, сначала открой эту вкладку',
     ['tab', 'top'], False),
    ('Немножко сдвинь страницу вниз', ['down'], True),
    ('Немножко сдвинь страницу вниз, а потом переключись на вкладку про сад', ['down', 'tab'], True),
    ('На вкладке с заявками на пропуск покажи самый низ страницы', ['tab', 'bottom'], False),
    ('Переключись на вкладку про сад и поднимись там в самое начало', ['tab', 'top'], False),
)
SCROLL = {'up', 'down', 'pagedown', 'pageup', 'top', 'bottom'}
LIVE = SCROLL | {'tab', 'next', 'previous', 'first', 'last'}


def source_prompts(speech, catalog):
    requests = []

    def capture(prompt, limit, *, slot, grammar, **options):
        requests.append(Request(slot, prompt, grammar, limit))
        return {4: 'HERE', 1: 'SILENT'}[slot]

    engine = SimpleNamespace(ask=capture)
    api.scroll_here(engine, speech, lambda: True)
    if catalog:
        api.wrong_source(engine, speech, TITLES, 0, lambda: True)
    return requests


def now():
    return time.perf_counter_ns()/1e6


class Policy:
    def __init__(self, mode, backend, *, attribution=False):
        self.mode, self.backend = mode, backend
        self.attribution = attribution
        self.http = mode == 'http'
        self.predicted = None
        if not self.http:
            backend.first = (FirstPiece(api.BROWSER_RULE, api.BROWSER_TOOLS, mode == 'one')
                             if mode in ('serial', 'one') else None)

    def prime(self):
        self.predicted = None
        if self.http:
            self.backend.prime(api.PRIME)
        else:
            self.backend.reset({0: api.PRIME, 2: getattr(api, 'ATTRIBUTION', api.SCOPE_PRIME),
                                3: api.AFTER_VISIT, 4: api.SCROLL_SOURCE})

    def attempt(self, text, clock, onset, deadline=None, *, fixed=False):
        stamp = dict(onset=onset, deadline=deadline, started=clock(), sealed=deadline is None)
        accounting = Counter()
        answers = {}

        def current():
            return deadline is None or clock() < deadline

        def progress(orders):
            if not current():
                raise InterruptedError
            if 'tool' not in stamp:
                self.predicted = orders[0].op
                stamp.update(tool=clock(), op=self.predicted, pieces=stamp['chunks'])

        def ask(prompt, limit, *, grammar, prefix, on_token, **unused):
            request = Request(0, prompt, grammar, limit, prefix)

            def piece(slot, chunk):
                if slot == 0:
                    stamp.setdefault('token', clock())
                    stamp['chunks'] = stamp.get('chunks', 0) + 1
                    on_token(chunk)

            def done(slot, value):
                require(slot not in answers, 'Repeated answer on one revision')
                answers[slot] = value
                if slot == 0:
                    stamp['plan_done'] = clock()
                elif slot == 2:
                    require(value in ('A', 'B'), 'Invalid attribution reply')
                    stamp.update(attribution=value, attributed=clock())
                elif slot == 4:
                    require(value in ('HERE', 'OTHER'), 'Invalid source reply')
                    stamp.update(here=value, source=clock())
                elif slot == 1:
                    require(value in ('VETO', 'SILENT'), 'Invalid catalog reply')
                    stamp.update(catalog=value, strip=clock())

            def submit(batch):
                if self.http:
                    for q in batch:
                        reply = self.backend.ask(q.prompt, q.limit, grammar=q.grammar, prefix=q.prefix,
                                                 current=current, slot=q.slot,
                                                 **({'attribution': True} if q.attribution else {}),
                                                 on_token=(lambda value: piece(0, value))
                                                 if q.slot == 0 else None)
                        done(q.slot, reply)
                else:
                    self.backend.run(batch, self.mode in ('draft', 'fused'), current, piece, done,
                                     accounting)

            # No condition on the retrospective reference. Fixed probes always
            # pay for both checks. In replay speculate only after a scroll tool.
            together = self.mode == 'fused' and (fixed or self.predicted in SCROLL)
            stamp['joint'] = together
            submit([request] + (source_prompts(text, fixed) if together else []))
            if not together and (fixed or stamp.get('op') in SCROLL):
                for question in source_prompts(text, fixed):
                    submit([question])
            if self.attribution and (fixed or stamp.get('op') in LIVE):
                # Session must wait until the sole lease is free, even when
                # the planner identifies the first operation before its tail.
                # Probe every eligible type without pretending a valid target.
                def check(prompt, limit, *, slot, grammar, attribution, **options):
                    require(slot == 2 and attribution, 'Missing attribution check')
                    stamp['checking'] = clock()
                    submit([Request(slot, prompt, grammar, limit, attribution=True)])
                    return answers[slot]
                api.attribution_conflict(SimpleNamespace(ask=check), text, current)
            return answers[0]

        try:
            proposal = api.plan(SimpleNamespace(ask=ask), text, current=current, progress=progress,
                                context=api.BROWSER, location='none')
            stamp.update(plan=[o.op for o in proposal], complete=clock())
            require(stamp.get('op') == stamp['plan'][0], 'Inconsistent streamed prefix')
        except InterruptedError:
            require(not current(), 'Unexpected interruption')
            stamp['canceled'] = clock()
        stamp['cost'] = dict(accounting)
        stamp['fresh'] = 'tool' in stamp and (deadline is None or stamp['tool'] < deadline)
        if 'tool' in stamp:
            if stamp['op'] not in SCROLL:
                stamp['checked'] = stamp['tool']
            elif stamp.get('here') == 'HERE':
                stamp['checked'] = max(stamp['tool'], stamp['source'])
            if stamp.get('attribution') == 'A' and 'checked' in stamp and stamp['op'] in LIVE:
                stamp['after_veto'] = max(stamp['checked'], stamp['attributed'])
        return stamp


def probes(policy, count):
    policy.prime()
    rows = []
    for i, (text, wanted, here) in enumerate(FIXED[:count]):
        start = now()
        record = policy.attempt(text, lambda: now()-start, 0, fixed=True)
        record.update(id=i, plan_ok=record['plan'] == wanted,
                      here_ok=(record['here'] == 'HERE') == here,
                      veto_ok=(record['catalog'] == 'SILENT') == here,
                      missed_both=not here and record['here'] == 'HERE' and record['catalog'] == 'SILENT',
                      false_block=here and (record['here'] == 'OTHER' or record['catalog'] == 'VETO'))
        record['checks_done'] = max(record['source'], record['strip'], record['tool'])
        rows.append(record)
        emit(mode=policy.mode, group='probe', **record)
    return rows


def replay(policy, episode, timer=now, pause=time.sleep):
    policy.prime()
    start = timer()-episode.live[0][0]
    clock = lambda: timer()-start
    rows = []
    for i, (onset, text) in enumerate(episode.live + [(episode.seal, episode.final)]):
        deadline = (episode.live[i+1][0] if i+1 < len(episode.live)
                    else episode.end if i < len(episode.live) else None)
        while (wait := onset-clock()) > 1e-6:
            pause(wait/1000)
        if deadline is None or clock() < deadline:
            rows.append(dict(index=i, **policy.attempt(text, clock, onset, deadline)))
    return rows


def uninterrupted(policy, episode):
    """Run every identical input to completion, outside wall-clock scheduling.

    These exhaustive pairs cannot establish that the combination would still
    be current on an actual timeline. Keep them out of replay statistics.
    """
    policy.prime()
    rows = []
    for i, (_, text) in enumerate(episode.live + [(episode.seal, episode.final)]):
        start = now()
        r = policy.attempt(text, lambda: now()-start, 0)
        rows.append(dict(index=i, **r))
    emit(group='uninterrupted', mode=policy.mode, case=episode.key, events=rows)


def gated(records, gate='checked'):
    """Apply the exact-revision HERE completion requirement to current scroll witnesses."""
    output = []
    for r in records:
        current = (gate in r and (r['sealed'] or r[gate] < r['deadline']))
        v = dict(r, fresh=current)
        if current:
            v['tool'] = r[gate]
        output.append(v)
    return output


def after_veto(episode, records):
    """Keep earlier raw witnesses. Only the current action needs the final veto."""
    counts = Counter()
    before = 0
    for i, row in enumerate(records[:-1]):
        paired = handoff.score(episode, records[:i+1]+records[-1:])['paired']
        if paired > before and row.get('after_veto', float('inf')) < row['deadline']:
            counts['paired'] += 1
            counts['spare_100'] += int(row['deadline']-row['after_veto'] > 100)
        before = paired
    return counts


def latency(records, start, *fields):
    return {start+'_to_'+k: stats(r[k]-r[start] for r in records if k in r and start in r)
            for k in fields}


def compare(mode, tests, traces, baseline, details):
    reference, reference_traces = baseline
    for field in ('plan', 'here', 'catalog'):
        changed = [r['id'] for r, b in zip(tests, reference, strict=True) if r[field] != b[field]]
        emit(mode=mode, group='probe_difference', field=field, from_http=changed)
    emit(mode=mode, group='fixed', n=len(tests),
         **{k: sum(r[k] for r in tests)
            for k in ('plan_ok', 'here_ok', 'veto_ok', 'missed_both', 'false_block')},
         **latency(tests, 'onset', 'token', 'tool', 'source', 'checks_done', 'complete'))
    live, successors, seals, changed = [], [], [], []
    paired = Counter()
    for (episode, records), (_, base) in zip(traces, reference_traces, strict=True):
        raw = handoff.score(episode, records)
        checked = handoff.score(episode, gated(records))
        after = after_veto(episode, records)
        emit(mode=mode, group='episode', **raw, checked_pairs=checked['paired'],
             checked_spare_100=checked['spare_100'],
             after_veto_pairs=after['paired'], after_veto_spare_100=after['spare_100'],
             **({'events': records} if details else {}))
        for kind, score in (('raw', raw), ('checked', checked)):
            if score['paired']:
                paired[kind+('_withdrawn_cases' if episode.revoked else '_compound_cases')] += 1
        if raw['final'] != base[-1]['plan']:
            changed.append(episode.key)
        seals.append(records[-1])
        live.extend(records[:-1])
        for a, b in zip(records, records[1:]):
            if 'canceled' in a and not b['sealed']:
                successors.append(dict(b, expiry=a['deadline']))
    emit(mode=mode, group='live', n=len(live), fresh=sum(r['fresh'] for r in live),
         missed_token=sum('token' not in r for r in live), canceled=sum('canceled' in r for r in live),
         successors=len(successors), paired_cases=paired, different_final=changed,
         **latency(live, 'onset', 'token', 'tool', 'source', 'complete'),
         **latency(live, 'deadline', 'canceled'),
         **latency(successors, 'expiry', 'started', 'token', 'tool', 'checked'))
    emit(mode=mode, group='sealed', **latency(seals, 'onset', 'tool', 'complete'))
    emit(mode=mode, group='direct_cost', **sum((Counter(r['cost']) for r in tests+live+seals), Counter()))
