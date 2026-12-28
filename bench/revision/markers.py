"""Check decoder progress without models, or use --live for fixed synthetic PCM."""
from io import BytesIO
import json
from pathlib import Path
import sys
from threading import Event, Lock
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from next_giga import DesktopDecoder, Stream, Worker


PACKET = bytes(1280)


def channel(*responses, desktop=True):
    worker = Worker.__new__(Worker)
    worker.owner, worker.desktop, worker.lock = None, desktop, Lock()
    data = b''.join((json.dumps([1000, *r])+'\n').encode() for r in responses)
    worker.proc = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data))
    return worker


class Progress(unittest.TestCase):
    def test_refinement_never_claims_another_gesture(self):
        from next_giga import REDECODE
        worker = channel(('reset',0,0), ('part',640,0), ('reset',0,0))
        with worker.decoding(Event()) as fresh:
            old = fresh()
            old.feed(PACKET)
            with worker.decoding(Event()) as replace:
                new = replace()
                with self.assertRaises(InterruptedError):
                    old.request(REDECODE)
                self.assertIs(worker.owner,new.token)
                self.assertIsNone(old.refinement)
                worker.owner = None

    def test_cancel_during_final_redecode_discards_both_results(self):
        stop = Event()
        worker = channel(('reset',0,0), ('a',640,0), *[('ab',640,0)]*4,
                         ('abc',640,3,'revision'))
        decoder = Stream(worker,object(),stop)
        decoder.request(-1)
        decoder.feed(PACKET)
        decoder.report = lambda _,row: stop.set() if row['kind']=='finish' else None
        with self.assertRaises(InterruptedError):
            decoder.finish_window()
        self.assertIsNone(decoder.refinement)
        self.assertIsNone(worker.owner)

    def test_redecode_protocol_and_length_bounds(self):
        from next_giga import REDECODE, FINAL_CONTEXT_BYTES, Decoder
        for reply in [('a',0,1),('a',0,1,None),('a',0,1,1),('a',1,1,'b')]:
            with self.subTest(reply=reply), self.assertRaises(RuntimeError):
                Stream(channel(reply)).request(REDECODE)
        worker = channel(*[('word',640,0)]*4,('word.',640,5))
        decoder = Stream(worker)
        decoder._samples = FINAL_CONTEXT_BYTES//2+640
        self.assertEqual(decoder.finish_window(),'word.')
        self.assertIsNone(decoder.refinement)
        window = DesktopDecoder.__new__(DesktopDecoder)
        window._window = bytearray(FINAL_CONTEXT_BYTES)
        with patch.object(Decoder,'feed',return_value=''):
            for _ in range(5):
                window.feed(PACKET)
            self.assertIsNone(window._window)
            window.feed(PACKET)
            self.assertIsNone(window._window)

    def test_subwords_and_final_padding(self):
        # A fake SentencePiece token is its own ID for this fixture.
        state = SimpleNamespace(tokens=[], frames=[])
        tokens = SimpleNamespace(id_to_str=lambda token: token,
                                 decode=lambda ids: ''.join(ids).replace('▁', ' ').lstrip())
        model = SimpleNamespace(decodings={'e2e': SimpleNamespace(tokenizer=tokens)})
        stream = SimpleNamespace(_decoders={'raw': None, 'e2e': None}, model=model,
                                 decoder_states={'e2e': state}, _frame_ms=40,
                                 sample_rate=16000, _samples=0)
        with patch.dict(sys.modules, modeling_gigaam=SimpleNamespace(
                GigaAMStreaming=lambda *args: stream)):
            decoder = DesktopDecoder(model)
        self.assertEqual(list(stream._decoders), ['e2e'])
        self.assertEqual(decoder.markers(), (0, 0))

        def append(piece, frame, samples, expected):
            state.tokens.append(piece)
            state.frames.append(frame)
            stream._samples = samples
            decoder.text = tokens.decode(state.tokens)
            self.assertEqual(decoder.markers(), expected)

        append('▁Зи', 0, 2560, (640, 0))
        append('ма', 1, 2560, (1280, 0))
        append(',', 2, 2560, (1280, 0))
        append('▁', 3, 2560, (1280, 5))
        append('20', 4, 5120, (3200, 5))
        append(' ', 6, 5120, (3200, 8))
        append('▁лет', 8, 5200, (5200, 8))
        append('!', 8, 5200, (5200, 8))
        self.assertEqual(decoder.markers(final=True), (5200, len(decoder.text)))

    def test_reset_and_flush_are_stream_local(self):
        worker = channel(('reset', 0, 0), (' Я тут ', 640, 1),
                         ('Я тут.', 640, 6), ('reset', 0, 0), ('', 0, 0))
        with worker.decoding(Event()) as fresh:
            first = fresh()
            self.assertEqual(first.feed(PACKET), 'Я тут')
            self.assertEqual((first.lexical_samples, first.complete_chars), (640, 1))
            self.assertEqual(first.feed(None), 'Я тут.')
            second = fresh()
            self.assertEqual((second.lexical_samples, second.complete_chars), (0, 0))
            self.assertEqual(second.feed(None), '')
            self.assertEqual((first.lexical_samples, first.complete_chars), (640, 6))

    def test_late_reply_cannot_publish_new_marker(self):
        worker = channel(('reset', 0, 0), ('ab', 640, 0))
        cancelled = Event()
        feed = Stream(worker, object(), cancelled,
                      lambda _, row: cancelled.set() if row['kind'] == 'feed' else None)
        feed.request(-1)
        with self.assertRaises(InterruptedError):
            feed.feed(PACKET)
        self.assertEqual((feed.lexical_samples, feed.complete_chars), (0, 0))

    def test_invalid_markers(self):
        for reply in [('a', 641, 1), ('a', -1, 1), ('a', True, 1), ('a', 640, 2), ('a',)]:
            with self.subTest(reply=reply), self.assertRaises(RuntimeError):
                Stream(channel(reply)).feed(PACKET)
        stream = Stream(channel(('ab', 640, 0), ('ab', 639, 0)))
        stream.feed(PACKET)
        with self.assertRaises(RuntimeError):
            stream.feed(PACKET)

    def test_raw_protocol(self):
        worker = channel((' hello',), ('hello world',), desktop=False)
        stream = Stream(worker)
        self.assertEqual(stream.feed(PACKET), 'hello')
        self.assertEqual(stream.feed(None), 'hello world')
        self.assertIsNone(stream.lexical_samples)
        self.assertIsNone(stream.complete_chars)

    def test_right_context_cannot_advance_the_actual_audio_clock(self):
        channel_ = channel(('reset', 0, 0), ('part', 640, 0),
                           *[('partial', 1280, 0)]*4, ('partial.', 1920, 8, 'alternative.'))
        token = object()
        decoder = Stream(channel_, token, Event())
        decoder.request(-1)
        decoder.feed(PACKET)
        self.assertEqual('partial.', decoder.finish_window())
        self.assertEqual(decoder.lexical_samples, 640)
        self.assertEqual(decoder.complete_chars, 8)
        self.assertEqual(decoder.refinement, 'alternative.')
        self.assertEqual(decoder.padding_text, ('partial',)*4)
        self.assertIsNone(channel_.owner)

    def test_cancellation_inside_right_context_discards_flush(self):
        stop = Event()
        replies = channel(('reset', 0, 0), ('a', 640, 0), ('ab', 1280, 0))
        decoder = Stream(replies, object(), stop)
        decoder.request(-1)
        decoder.feed(PACKET)
        decoder.report = lambda *_: stop.set()
        with self.assertRaises(InterruptedError):
            decoder.finish_window()
        self.assertEqual(decoder.lexical_samples, 640)


def live():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'speech'))
    from compare import offline, packets
    sys.addaudithook(offline)
    cases = list(packets())[::5]
    worker = Worker(desktop=True)
    try:
        for clip, pcm, _, _ in cases:
            with worker.decoding(Event()) as fresh:
                stream = fresh()
                assert stream.lexical_samples == stream.complete_chars == 0
                partial = formed = 0
                previous = ''
                for offset in range(0, len(pcm), len(PACKET)):
                    text = stream.feed(pcm[offset:offset+len(PACKET)])
                    prefix = text[:stream.complete_chars]
                    assert text.startswith(previous)
                    partial += int(len(prefix) < len(text))
                    formed += int(prefix != previous)
                    previous = prefix
                text = stream.feed(None)
                assert text.startswith(previous) and stream.complete_chars == len(text)
                assert partial and formed and 0 < stream.lexical_samples <= len(pcm)//2
                print(clip.key, 'partial_packets', partial, 'boundaries', formed,
                      'last_sample', stream.lexical_samples, 'total_samples', len(pcm)//2, flush=True)
    finally:
        worker.close()


if __name__ == '__main__':
    if sys.argv[1:] == ['--live']:
        live()
    else:
        unittest.main()
