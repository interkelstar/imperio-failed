"""Pure safety and ranking invariants. No browser, input or model substitutions."""
import unittest
import subprocess
import sys

import psutil

from next_core import ENDPOINT, PREVIEW, Session
from next_relevance import clear_winner


class SpeechBoundary(unittest.TestCase):
    def setUp(self):
        self.session = Session(None, None)
        self.addCleanup(self.session.cancel)
        self.voice = b'\x00\x04' * 640
        self.session.feed(self.voice)

    def test_exact_preview_survives_only_unchanged_final(self):
        s = self.session
        for _ in range(PREVIEW // 1280):
            s.feed(bytes(1280))
        s._submit(s.epoch, 'Покажи карту', preview=True)
        proposal = s.request
        self.assertIsNotNone(proposal)
        self.assertNotEqual(s.confirmed, s.epoch)
        s._submit(s.epoch, 'Покажи карту.')
        self.assertIs(proposal, s.request)
        self.assertEqual(s.confirmed, s.epoch)

    def test_prohibition_wins_even_with_later_correction(self):
        s = self.session
        for _ in range(PREVIEW // 1280):
            s.feed(bytes(1280))
        s._submit(s.epoch, 'Покажи карту', preview=True)
        s._submit(s.epoch, 'Не показывай карту, нет, открой другую')
        self.assertIsNone(s.request)
        self.assertEqual(s.status, 'blocked')

    def test_conditional_and_comparative_are_not_cut(self):
        for text in ('где лучше припарковаться', 'как добраться если нет машины'):
            self.session._submit(self.session.epoch, text)
            self.assertEqual(self.session.request.speech, text)

    def test_renewed_voice_revokes_before_next_transcript(self):
        s = self.session
        epoch = s.epoch
        s._submit(epoch, 'Покажи карту')
        for _ in range(ENDPOINT // 1280):
            s.feed(bytes(1280))
        s.feed(self.voice)
        self.assertIsNone(s.request)
        self.assertNotEqual(s.epoch, epoch)
        self.assertNotEqual(s.confirmed, s.epoch)
        s._submit(epoch, 'Покажи карту')
        self.assertIsNone(s.request)
        s._submit(s.epoch, 'Нет, покажи адрес')
        self.assertEqual(s.request.speech, 'покажи адрес')

    def test_hesitation_keeps_one_epoch(self):
        s = self.session
        epoch = s.epoch
        for _ in range(ENDPOINT // 1280 - 1):
            s.feed(bytes(1280))
        s._submit(epoch, 'Покажи', preview=True)
        self.assertIsNotNone(s.request)
        s.feed(self.voice)
        self.assertIsNone(s.request)
        self.assertEqual(s.epoch, epoch)

    def test_release_closes_ingress(self):
        s = self.session
        s.release()
        s.frames.get(timeout=0)
        s.feed(self.voice)
        self.assertTrue(s.frames.empty())


class Ranking(unittest.TestCase):
    def test_order_does_not_break_ties(self):
        for scores in ([.91, .9, .8], [.8, .91, .9], [.91, .91], [.79]):
            self.assertFalse(any(clear_winner(scores, i, .84, .04) for i in range(len(scores))))
        self.assertTrue(clear_winner([.79, .92, .85], 1, .84, .04))


class HelperLifetime(unittest.TestCase):
    def test_abrupt_parent_exit(self):
        # Neither the parent nor its helper has an input device or model.
        script = """
import os, subprocess, sys
from next_child import keep_child_local
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(10)'],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
job = keep_child_local(child)
print(child.pid, flush=True)
sys.stdin.readline()
os._exit(0)
"""
        with subprocess.Popen([sys.executable, '-B', '-c', script], text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              creationflags=subprocess.CREATE_NO_WINDOW) as parent:
            pid = parent.stdout.readline().strip()
            self.assertTrue(pid.isdigit())
            helper = psutil.Process(int(pid))
            self.assertEqual(helper.ppid(), parent.pid)
            parent.communicate('exit\n', timeout=4)
            self.assertEqual(parent.returncode, 0)
            helper.wait(timeout=3)
            self.assertFalse(helper.is_running())


if __name__ == '__main__':
    unittest.main()
