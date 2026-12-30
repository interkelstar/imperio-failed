"""Pure safety and ranking invariants. No browser, input or model substitutions."""
import unittest
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import psutil

from next_core import ENDPOINT, PREVIEW, Session
from next_browser import ScopeError, StripUnavailable
from next_clause import Clauses
from next_plan import Proposal, relevant
from next_relevance import clear_winner


class SpeechBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grammar = Clauses()

    def setUp(self):
        self.session = Session(None, SimpleNamespace(clauses=self.grammar))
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

    def test_incomplete_suffix_has_no_authority(self):
        s = self.session
        prefix = 'перейди на предыдущую вкладку'
        s._reading(s.epoch, prefix, False)
        draft = s.request
        self.assertIsNotNone(draft)
        for suffix in (' и', ' и пр', ' и прокрути'):
            s._reading(s.epoch, prefix+suffix, False)
            self.assertIs(draft, s.request)
            self.assertNotEqual(s.confirmed, s.epoch)
        s._reading(s.epoch, prefix+' и прокрути страницу', False)
        self.assertIs(draft, s.request)
        self.assertEqual(s.confirmed, s.epoch)
        self.assertIsNone(s.tail)
        s._reading(s.epoch, prefix+' и прокрути страницу нет', False)
        self.assertIsNone(s.request)
        self.assertNotEqual(s.confirmed, s.epoch)

    def test_coordination_of_two_nouns_preserves_question(self):
        s = self.session
        s._reading(s.epoch, 'покажи подробную карту и', False)
        self.assertIsNone(s.head)
        whole = 'покажи подробную карту и маршруты'
        s._reading(s.epoch, whole, True)
        self.assertEqual(s.request.speech, whole)

    def test_unfinished_decoder_cannot_borrow_queued_silence(self):
        s = self.session
        for _ in range(PREVIEW // 1280):
            s.feed(bytes(1280))
        s._reading(s.epoch, 'где можно почита', False, decoded_quiet=0)
        self.assertIsNone(s.request)

    def test_fragment_waits_for_flush_without_losing_names(self):
        s = self.session
        self.assertFalse(self.grammar.complete('покажи карту в'.split()))
        for _ in range(PREVIEW // 1280):
            s.feed(bytes(1280))
        s._reading(s.epoch, 'что посмотреть в', False, decoded_quiet=PREVIEW)
        self.assertIsNone(s.request)
        s._reading(s.epoch, 'что посмотреть в хбзтр', True)
        self.assertEqual(s.request.speech, 'что посмотреть в хбзтр')

    def test_morphology_only_supplies_cues(self):
        self.assertEqual(self.grammar.features('покажи пятую страницу'), (True, False))
        self.assertEqual(self.grammar.features('где можно починить часы'), (False, True))
        self.assertEqual(self.grammar.features('изменения курса'), (False, False))

    def test_title_support_requires_a_unique_complete_mention(self):
        titles = ('Лесная тропа', 'Мост')
        query = 'сколько идти по лесной тропе'
        self.assertTrue(self.grammar.corroborates(query, titles, 0))
        self.assertFalse(self.grammar.corroborates(query, titles, 1))
        self.assertFalse(self.grammar.corroborates(query+' до моста', titles, 0))
        self.assertFalse(self.grammar.corroborates(query, titles+('Тропа',), 0))
        self.assertFalse(self.grammar.corroborates('иду по тропе', titles, 0))

    def test_prepositional_complement_waits_for_a_boundary(self):
        s = self.session
        head = 'перейди на карту'
        s._reading(s.epoch, head, False)
        self.assertIsNone(s.request)
        s._reading(s.epoch, head+' и', False)
        self.assertEqual(s.request.speech, head)
        self.assertNotEqual(s.confirmed, s.epoch)
        s._reading(s.epoch, head+' и покажи начало', False)
        self.assertEqual(s.confirmed, s.epoch)

    def test_release_during_verified_operation_keeps_exact_continuation(self):
        s = self.session
        words = 'перейди на другую вкладку и прокрути страницу'
        s._reading(s.epoch, words, False)
        first = s.head
        self.assertIsNotNone(first)
        before = SimpleNamespace(selected='a', version='one')
        after = SimpleNamespace(selected='b', version='two')

        def finish(op, arg, snapshot, valid):
            self.assertTrue(valid())
            s.release()
            self.assertFalse(valid())  # No new dispatch while flushing.
            return after

        s.target = SimpleNamespace(perform=finish)
        s._send(Proposal('select', 'b'), first, before)
        self.assertEqual(s.status, 'act')
        self.assertEqual(len(s.history), 1)
        self.assertIsNone(s.tail)
        self.assertFalse(s.final.is_set())
        s._complete(first)
        self.assertIsNone(s.request)
        s._reading(s.epoch, words+' в самый низ', True)
        self.assertEqual(s.request.speech, 'прокрути страницу в самый низ')
        self.assertIs(s.scene, after)

    def test_revocation_during_verification_cannot_start_continuation(self):
        s = self.session
        words = 'перейди на другую вкладку и прокрути страницу'
        s._reading(s.epoch, words, False)
        first = s.head
        before = SimpleNamespace(selected='a', version='one')

        def finish(op, arg, snapshot, valid):
            self.assertTrue(valid())
            s._reading(s.epoch, words+' нет', False)
            self.assertFalse(valid())
            return SimpleNamespace(selected='b', version='two')

        s.target = SimpleNamespace(perform=finish)
        s._send(Proposal('select', 'b'), first, before)
        s._complete(first)
        s._reading(s.epoch, words+' нет', True)
        self.assertEqual(len(s.history), 1)
        self.assertEqual(s.status, 'blocked')
        self.assertIsNone(s.request)

    def test_no_tail_without_verified_head(self):
        s = self.session
        text = 'покажи другую вкладку и перейди в самый конец страницы'
        s._reading(s.epoch, text, True)
        self.assertEqual(s.head_state, 'pending')
        self.assertIs(s.request, s.head)
        self.assertIsNotNone(s.tail)
        s._advance()
        self.assertIs(s.request, s.head)
        s.head_state = 'verified'
        s._advance()
        self.assertEqual(s.request.speech, 'перейди в самый конец страницы')
        self.assertIsNone(s.tail)

    def test_no_clause_cut_across_veto_or_arbitrary_coordination(self):
        for phrase in ('перейди на вторую вкладку и не прокручивай страницу',
                       'перейди на вторую вкладку и прокрути страницу если получится',
                       'найди сведения о деревьях и растениях в лесу',
                       'напиши переключись на другую вкладку и покажи конец страницы'):
            self.assertIsNone(self.grammar.split(phrase.split(), True), phrase)


class Acquisition(unittest.TestCase):
    def setUp(self):
        self.target = Mock()
        self.target.focused.return_value = True
        self.session = Session(self.target, None)
        self.addCleanup(self.session.cancel)
        self.target.observe.side_effect = [StripUnavailable(), 'fresh', StripUnavailable()]

    def test_only_one_complete_reread(self):
        self.assertEqual(self.session._read_scene(), 'fresh')
        with self.assertRaises(StripUnavailable):
            self.session._read_scene()
        self.assertEqual(self.target.observe.call_count, 3)

    def test_missing_strip_with_pending_inference_cancels(self):
        self.session.request = object()
        self.session._observe()
        self.assertTrue(self.session.cancelled.is_set())
        self.assertIsNone(self.session.request)
        self.assertEqual(self.target.observe.call_count, 1)

    def test_focus_loss_stops_before_second_read(self):
        self.target.focused.side_effect = [True, False]
        self.session._observe()
        self.assertTrue(self.session.cancelled.is_set())
        self.assertEqual(self.target.observe.call_count, 1)

    def test_retry_cannot_adopt_changed_scene(self):
        self.session.scene = SimpleNamespace(version='one')
        self.target.observe.side_effect = [StripUnavailable(), SimpleNamespace(version='two')]
        self.session._observe()
        self.assertTrue(self.session.cancelled.is_set())
        self.assertEqual(self.session.scene.version, 'one')

    def test_other_scope_error_never_retries(self):
        self.target.observe.side_effect = ScopeError()
        self.session._observe()
        self.assertEqual(self.target.observe.call_count, 1)
        self.assertTrue(self.session.cancelled.is_set())


class Ranking(unittest.TestCase):
    def test_unrelated_prose_cannot_compete_with_any_source(self):
        self.assertFalse(relevant([.32, .35], [.80, .82], 1))
        self.assertTrue(relevant([.12, .35], [.72, .82], 1))
        self.assertTrue(relevant([.30, .32], [.80, .87], 1))
        self.assertTrue(relevant([.30, .52], [.83, .80], 1))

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
