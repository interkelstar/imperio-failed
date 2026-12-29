"""Inert timing and scoring checks. No application import or synthesizer."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
from queue import Queue
import sys
from threading import Event
from time import monotonic
from types import SimpleNamespace as Stub
import unittest


sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay as h
from replay import ref


@dataclass(frozen=True)
class Reading:
    words: str = 'test'
    revision: int = 1
    epoch: int = 1
    sealed: bool = False
    lost_guard: bool = False

    @property
    def key(self):
        return (self.words,self.epoch,self.lost_guard)


class Fixture:
    def __init__(self, window, worker, intelligence, report):
        self.worker, self.report = worker, report
        self.threads = []
        self.sent = self.count = self.captured_samples = self._decoded_samples = 0
        self.epoch = 1
        self.done, self.wake, self.released, self.spoke = (Event() for _ in range(4))
        self.frames, self.jobs = Queue(), Queue()
        self.draft = None
        self.speech = Reading('')

    def _safe(self, fn):
        fn()

    def feed(self, token):
        self.captured_samples += 640
        self.frames.put(token)

    def release(self):
        self.released.set()
        self.frames.put(None)

    def _listen(self):
        while token := self.frames.get(timeout=1):
            self.report('audio',dict(age_ms=1,depth=1))
            self.worker.exchange(len(token),token)
            self._decoded_samples += 640
            self.speech = Reading()
            self.spoke.set()
        for _ in range(4):
            self.worker.exchange(h.FRAME,bytes(h.FRAME))
        self.speech = replace(self.speech,sealed=True)
        self.flushed.set()
        self.wake.set()

    def _infer(self):
        self.spoke.wait(1)
        self.draft = Stub(source=self.speech,complete=True,indirect=False,orders=[Stub(op='next')])
        self.wake.set()

    def cancel(self):
        self.done.set()

    def join(self):
        for thread in self.threads:
            thread.join(2)
            assert not thread.is_alive()

    def discard(self):
        pass


class ReplayChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.suite, cls.info = ref.archive()
        h.stamp()
        api = Stub(Session=Fixture,context_for=lambda _: 'controls',clock=monotonic)
        access = Stub(Window=lambda *a:a,Item=lambda *a:a,Scene=lambda *a:a)
        worker = Stub(exchange=lambda *_: ('abc',0,3))
        data = bytes([0x42])*h.FRAME*3
        clip = dict(duration_ms=110,sha256=sha256(data).hexdigest())
        row = h.present(api,access,worker,None,None,False,data,clip)
        cls.row = json.loads(json.dumps(dict(row,key='b2101')))

    def test_pacing_identity_and_padding(self):
        r = self.row
        self.assertEqual((r['expected_sha'],4,3),(r['decoded_sha'],r['padding'],len(r['audio'])))
        self.assertGreaterEqual(r['release'],120)
        self.assertGreaterEqual(r['flushed'],r['release'])
        self.assertGreaterEqual(min(r['lag']),0)
        self.assertEqual(r['sent']+r['count'],0)
        self.assertTrue(r['empty_jobs'])

    def test_transfer_requires_same_key_and_fence(self):
        r = self.row
        p = dict(r['proposals'][0],ms=60,released=False,sealed=False)
        result = ref.score(dict(r,proposals=[p]),self.suite)
        self.assertTrue(result['early_complete_shape'] and result['reused'])
        self.assertEqual(result['ready_ms'],r['flushed'])
        for changed in (dict(key=['other']),dict(complete=False)):
            self.assertIsNone(ref.score(dict(r,proposals=[p|changed]),self.suite)['final'])
        for changed in (dict(epoch=2),dict(timeout=True),dict(flushed=None),dict(faults=['bad'])):
            self.assertIsNone(ref.score(r|changed,self.suite)['final'])
        self.assertFalse(ref.score(dict(r,proposals=[p|dict(ms=110)]), self.suite)['early_active'])

    def test_labels_and_missing_outputs(self):
        self.assertEqual(ref.reference('q2117',self.suite)[1],['uncheck','check'])
        self.assertEqual(ref.reference('q2113',self.suite)[1],['press','select'])
        self.assertEqual(ref.reference('b2107',self.suite)[0],'dependent')
        self.assertEqual(ref.reference('b2118',self.suite)[0],'missing')
        self.assertEqual(ref.reference('b2123',self.suite)[0],'negative')
        r = dict(self.row,key='b2123')
        self.assertTrue(ref.score(r,self.suite)['final_active'])
        self.assertIsNone(ref.score(r,self.suite)['exact_shape'])
        self.assertIsNone(ref.score(dict(r,speech=[],proposals=[]),self.suite)['ready_ms'])

    def test_denominators_and_complete_delivery(self):
        rows = []
        for key in self.suite.TASKS:
            clip = self.info[key]
            n = ref.ceil(clip['duration_ms']/40)
            rows.append(dict(self.row,key=key,decoded_sha=clip['sha256'],expected_sha=clip['sha256'],
                             frames=n,samples=640*n,decoded=640*n,release=40*n,
                             duration=clip['duration_ms'],lag=[0]*n,audio=[dict(age_ms=0)]*n,
                             proposals=[],speech=[]))
        summary = ref.summarize(rows,self.suite,self.info)
        self.assertEqual(summary['frames'],2527)
        self.assertEqual(summary['all']['shapes'],20)
        self.assertEqual(len(summary['all']['missing_final']),24)
        self.assertEqual(summary['all']['ready_ms'],dict(n=0))
        rows[0]['decoded'] -= 640
        with self.assertRaises(RuntimeError):
            ref.summarize(rows,self.suite,self.info)


if __name__ == '__main__':
    unittest.main()
