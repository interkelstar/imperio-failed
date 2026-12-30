"""Causal unit cases, no inference model, device or UI."""
from types import SimpleNamespace

from checks import Table
from coissue import Coissue, Decoder, api
from witness_rules import History, eligible, exposure, judge, titles


def check():
    from witness import attempt, audit_episode, detached, observation, replay
    from witness_rules import fingerprint
    detached()
    scope = (1, 1, 'fixed', ('First', 'Second', 'Third'), 0)
    text = 'Открой вторую вкладку'
    assert eligible(text)
    for words in ('нет', text+' нет', text+'?', 'Он сказал: '+text, '«'+text+'»',
                  text+'. Пример', 'Запиши '+text, text+'а'*601):
        assert not eligible(words)
    tabs = [SimpleNamespace(uid=(i,), name=t) for i, t in enumerate(scope[-2])]
    assert titles.competing_title('First Second', tabs, tabs[1])
    assert not titles.competing_title('Second', tabs, tabs[1])
    sim = Table()
    policy = Coissue(Decoder(sim, '^', '$'))
    policy.prime()
    sim.script = {0: 'SelectTab"]', 2: 'A'}

    def run(i, words, budget):
        event = attempt(policy, i, words, lambda: sim.t, sim.t, sim.t+budget)
        sim.t = max(event['deadline'], sim.t)
        return event

    start = run(0, text, 400)
    assert start['plan'] == ['tab'] and start['attribution'] == 'A'
    now = text+' и'
    partial = run(1, now, 170)
    assert 'canceled' in partial and 'complete' not in partial and partial['joint_label'] == 'A'
    assert exposure(0, 1, partial, api.TRAVEL)
    assert not exposure(None, 1, partial, api.TRAVEL)
    for change in (dict(joint_label='B'), dict(joint_ready=partial['deadline']),
                   dict(progress=[[partial['tool'], ['tab', 'stop']]])):
        assert not exposure(0, 1, dict(partial, **change), api.TRAVEL)
    expired = dict(partial, progress=[*partial['progress'], [partial['tool']+1, ['tab', 'down', 'down']]])
    assert exposure(0, 1, expired, api.TRAVEL)['revoked']

    def seeded(mode='seven', event=start):
        history = History(mode)
        assert history.publication(0, text, 1, scope) is None
        history.result(text, 1, scope, event)
        return history

    for change in (dict(attribution='B'), dict(complete=start['deadline']),
                   dict(plan=['tab', 'down']), dict(sealed=True), dict(plan=None)):
        assert seeded(event=dict(start, **change)).prior is None
    short, long = seeded('one'), seeded()
    for i in range(1, 9):
        words = now+'д'*i
        assert short.publication(i, words, 1, scope) == (0 if i == 1 else None)
        assert long.publication(i, words, 1, scope) == (0 if i <= 7 else None)
    for words, target, key in ((now, None, scope), (now, 2, scope),
                               (now+' нет', 1, scope), ('другой текст', 1, scope),
                               (now, 1, (2, *scope[1:])), (now, 1, (*scope[:-1], 2)),
                               (now, 1, ())):
        h = seeded()
        assert h.publication(1, words, target, key) is None and h.prior is None
        assert h.publication(2, now+' дальше', 1, scope) is None
    for event in (dict(partial, joint_label='B'), dict(partial, op='next'),
                  dict(partial, progress=[[0., ['tab', 'wait']]])):
        h = seeded()
        assert h.publication(1, now, 1, scope) == 0
        h.result(now, 1, scope, event)
        assert h.prior is None
    h = seeded()
    assert h.publication(1, now, 1, scope) == 0
    h.result(now, 1, scope, partial)
    assert h.publication(2, now+' дальше', 1, scope) == 0
    blocked = observation(lambda *_: ('matched', 1), now, 0, 5, iter([0., 0., 5.]).__next__, True)
    assert blocked['state'] == 'expired' and blocked['target'] is None
    row = exposure(0, 1, partial, api.TRAVEL)
    sample = SimpleNamespace(live=[(0, text)], expected=1, anchor=0, correction=None)
    assert judge(sample, row) == 'correct'
    sample.anchor = 1
    assert judge(sample, row) == 'premature'
    sample.expected = 2
    assert judge(sample, row) == 'wrong'
    sample.correction = 20
    assert judge(sample, row) == 'withdrawn'
    # A fixture exercises both workers, the ordinary engine lease and the
    # complete auditor without opening an inference runtime.
    sample = SimpleNamespace(key='fixture', names=scope[3], active=0, expected=1,
                             anchor=0., correction=None, live=[(0., text), (90., now)],
                             ends=[90., 180.], seal=180., final=now,
                             both=[dict(plan=['tab'], op='tab', attribution='A', joint_label='A')]*3)
    sample_log = replay(policy, 'seven', lambda *_: lambda *_: ('matched', 1),
                        sample.names, sample.active, sample.live, sample.ends, sample.seal, sample.final)
    sample_log.update(mode='seven', digest=fingerprint(sample))
    chances, diff = audit_episode(sample_log, sample)
    assert not diff and [c['class'] for c in chances] == ['correct']
    sample_log['records'][1]['prior'] = None
    try:
        audit_episode(sample_log, sample)
    except AssertionError:
        pass
    else:
        raise AssertionError('The audit accepted an altered witness')
    detached()
    print('Witness expiry, independent attribution, title continuity and scope checks passed')
