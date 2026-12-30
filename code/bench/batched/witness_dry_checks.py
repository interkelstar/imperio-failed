"""Inert callback, scope, scoring and preflight checks. No reserve access."""
from pathlib import Path
from contextlib import contextmanager
import sys
from types import SimpleNamespace
from unittest.mock import patch


def check():
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here.parents[1] / 'src'), str(here.parent / 'revision')]
    # Load the real executor on an inert provider. No native UIA client.
    import desk_actions
    from desk_access import Window, Changed
    from strip_race import Fixture, START, TARGET, END
    from witness_boundary import cut, disconnected, Expiry, Monitor
    from witness_desktop import score
    from checks import Table
    from coissue import Coissue, Decoder, api

    with patch.object(Window, 'valid', return_value=True):
        f, trace = Fixture(), {}
        cut(desk_actions, f.access, START, TARGET, lambda: True, trace, lambda: 1.)
        assert trace['boundary'] == 1 and len(f.reads) == 2
        assert all(not e.Select.called for e in f.reads)
        f = Fixture()
        f.lookup = lambda: setattr(f, 'live', END)
        try:
            cut(desk_actions, f.access, START, TARGET, lambda: True, {}, lambda: 1.)
        except Changed:
            pass
        else:
            raise AssertionError('Changed desktop admitted')
        assert all(not e.Select.called for e in f.reads)
        try:
            disconnected()
        except AssertionError:
            pass
        else:
            raise AssertionError('Disconnected actuator returned')

    sim = Table()
    policy = Coissue(Decoder(sim, '^', '$'))
    policy.prime()
    for label, budget, expected in (('A', 170, 1), ('B', 400, 0), ('A', 5, 0), ('A', 400, 1)):
        sim.script = {0: 'SelectTab"]', 2: label}
        at = sim.t
        policy.witness = 'слово', at
        checks = []
        valid = lambda: sim.t-at < budget
        m = Monitor(valid, checks.append, lambda: sim.t, api.TRAVEL)
        event = m.observe(policy, api, 1, at, 'слово и дальше')
        assert event['coissued'] and len(checks) == expected
        if expected:
            assert checks[0]() == valid()
            m.tools(['tab', 'stop'])
            assert not checks[0]()
        if budget == 170:
            assert 'canceled' in event and 'plan' not in event
    assert 20. < Expiry(lambda: True) and not 3. < Expiry(lambda: False)
    sample = dict(first_end=100, correction=200, end=500)
    for kind, selected, at, wanted in (
            ('continue', 1, 150, 'correct'), ('continue', 1, 50, 'premature'),
            ('continue', 1, 500, 'late'), ('continue', 2, 300, 'wrong'),
            ('withdraw', 1, 70, 'withdraw'), ('quoted', 2, 300, 'quoted'),
            ('replace', 1, 150, 'premature'), ('replace', 2, 150, 'superseded'),
            ('replace', 1, 250, 'correct')):
        assert score(kind, 1, selected, sample, at) == wanted
    import desk_session
    import witness_rules
    from witness_boundary import trial
    class Worker:
        @contextmanager
        def decoding(self, done, report):
            self.i = 0
            yield lambda: self

        def feed(self, pcm):
            self.i += 1
            return 'начало текста' if self.i <= 4 else 'начало текста сейчас'

    f = Fixture()
    snapshot = f.access.snapshot
    f.access.snapshot = lambda w, **kw: snapshot(w, **kw) if kw else START
    fake = SimpleNamespace(Agreement=object, TabIndex=SimpleNamespace(
        create=lambda *args: SimpleNamespace(rank=lambda parts, *rest: {parts[0]: TARGET})))
    modules = desk_actions, desk_session, fake, api, witness_rules
    sim.script = {0: 'SelectTab"]', 2: 'A'}
    with (patch.object(Window, 'valid', return_value=True),
          patch.object(desk_session, 'Access', return_value=f.access),
          patch('desk_speaker.indirect', return_value=False)):
        record = trial(modules, Worker(), None, policy, 'seven', SimpleNamespace(focused=lambda:True),
                       START, bytes([0, 5])*640*10, lambda:True)
    assert record['packets'] == 10 and len(record['checks']) == 1
    assert record['checks'][0]['boundary'] < 400 and all(not e.Select.called for e in f.reads)
    print('Dry preflight, revocation, corrected target and deadline checks passed')
