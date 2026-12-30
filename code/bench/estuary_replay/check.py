"""Inert protocol checks using only stand-ins. No installed imports or synthesis."""
from collections import deque
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path
import sys
from time import perf_counter, perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from replay import schedule
    from timeline import Timeline, histogram, overlap
finally:
    sys.path.pop(0)


def verify():
    assert schedule(['b858']*3)[1] == [['b858']]*3
    assert schedule(['b842', 'b843'])[1] == [['b842', 'b843']]
    try:
        schedule(['b843'])
    except RuntimeError as error:
        assert 'predecessor' in str(error)
    else:
        raise AssertionError('Orphan return accepted')
    assert histogram([40, 40.1, 850, 850.1])['bins'][4:6] == [1, 1]
    assert overlap(dict(start_ms=5, end_ms=35), [
        dict(start_ms=0, end_ms=20), dict(start_ms=10, end_ms=25),
        dict(start_ms=31, end_ms=40)]) == 24
    received = []
    record = SimpleNamespace(report=lambda *args: received.append(args))

    class Ingress:
        def __init__(self):
            self._queue = deque([(0, perf_counter()-1, b'')])

        def get(self):
            record.report('audio', dict(age_ms=14, depth=2))

        def fail(self, why):
            record.report('audio_fault', why)

    @dataclass
    class Item:
        uid: tuple = (1,)
        name: str = 'never retained'
        role: str = 'TabItem'
        box = ops = framework = view = scroll = toggle = None
        enabled = selected = visible = complete_name = True

    entry = Item()

    class Session:
        anchor = (None, (1,), (2,))
        arrival = ((), ('synthetic', ('never retained', ('a', 'b', (entry,)))))

        @staticmethod
        def _named_source(scene):
            return ('new', ('a', 'c', (replace(entry, name='new'),)))

        def _visit_strip(self):
            self._named_source(None)
            return (), True

        def feed(self, pcm):
            if pcm:
                Ingress().fail('stale')

        def _publish(self):
            pass

    class Worker:
        def exchange(self, size):
            record.report('decoder', dict(giga_ms=7, ipc_ms=1, lock_ms=.3))
            return size

    class Stream:
        def feed(self, data):
            return Worker().exchange(len(data))

        def finish_window(self):
            self.feed(b'padding')
            return Worker().exchange(-2)

    class Engine:
        def ask(self, prompt):
            self._receive(dict(id_slot=3, n_predict=1))
            raise InterruptedError

        def prepare(self):
            pass

        def _receive(self, body):
            pass

    class Refused(Exception):
        pass

    standins = dict(desk_session=SimpleNamespace(Session=Session, visit_goal=lambda _: 'answer',
                                                visit_question=lambda _: False),
                    desk_access=SimpleNamespace(Refused=Refused),
                    desk_engine=SimpleNamespace(Engine=Engine),
                    next_audio=SimpleNamespace(Ingress=Ingress, MAX_AGE=.85),
                    next_giga=SimpleNamespace(Worker=Worker, Stream=Stream))
    with patch.dict(sys.modules, standins), ExitStack() as stack:
        trace = Timeline()
        trace.attach(stack, record)
        t0 = perf_counter_ns()
        assert str(Refused('never retained')) == 'never retained'
        assert Session()._visit_strip() == ((), True)
        assert standins['desk_session'].visit_goal(None) == 'answer'
        assert not standins['desk_session'].visit_question(None)
        Session().feed(b'')
        Ingress().get()
        assert Stream().feed(b'pcm') == 3
        Ingress().get()
        assert Stream().finish_window() == -2
        Session().feed(b'stale')
        try:
            Engine().ask('never retained')
        except InterruptedError:
            pass
        else:
            raise AssertionError('Call outcome changed')
        snapshot = trace.export(t0)
    events = snapshot['events']
    assert len(received) == 6 and 'never retained' not in str(snapshot)
    assert [r['phase'] for r in events if r['op'] == 'exchange'] == ['pcm', 'pad', 'rescore']
    values = {r['op']: r for r in events}
    assert values['refusal']['sites'] == []
    assert values['compare_source']['fields'] == [('TabItem', 'name', 1)]
    assert values['compare_source']['caption'] and values['compare_source']['label']
    assert not values['compare_source']['frame']
    assert values['visit_goal']['expects_answer'] and not values['visit_question']['expects_answer']
    assert all(values['visit'][n] for n in ('rebound','named','anchor','receipt'))
    assert values['ingress_failure']['side'] == 'put' and values['ingress_failure']['oldest_ms'] >= 850
    assert values['ask']['exception'] == 'InterruptedError' and values['receive']['slot'] == 3
    assert values['feed']['before_feed_ms'] >= 0 and values['feed']['after_feed_ms'] >= 0
    assert snapshot['histograms']['exchange.pcm.giga_ms']['maximum'] == 7
    print('Passed inert replay checks')


if __name__ == '__main__':
    verify()
