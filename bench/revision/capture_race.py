"""Inert capture interleavings. No PortAudio, COM, windows or model workers."""
from contextlib import nullcontext
import sys
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


class Device:
    """PortAudio starts initialized on sounddevice import, once per process."""
    _initialized = 1
    fail_next = False

    class CallbackAbort(Exception):
        pass

    class PortAudioError(Exception):
        pass

    def _terminate(self):
        self.require_ready()
        self._initialized -= 1

    def _initialize(self):
        if self.fail_next:
            self.fail_next = False
            raise self.PortAudioError('Transient initialization failure')
        self._initialized += 1

    def require_ready(self):
        if not self._initialized:
            raise self.PortAudioError('Uninitialized')

    def query_hostapis(self):
        self.require_ready()
        return [dict(name='Windows WASAPI', devices=[4], default_input_device=4)]

    def query_devices(self, index):
        self.require_ready()
        return dict(name='Fixture', max_input_channels=int(index == 4))


def subjects(device):
    dependencies = ('comtypes', 'desk_access', 'desk_actions', 'desk_ground',
                    'desk_intent', 'desk_match', 'desk_speaker', 'desk_view')
    stubs = {name: Mock() for name in dependencies}
    stubs['desk_ground'].SCROLL = ()
    with patch.dict(sys.modules, stubs, sounddevice=device):
        for name in ('desk_audio', 'desk_session'):
            sys.modules.pop(name, None)
        import desk_audio
        import desk_session
        return desk_audio, desk_session


class Capture(unittest.TestCase):
    def test_last_callback_races_release_escape_and_focus_loss(self):
        for stop in ('release', 'cancel', '_watch'):
            with self.subTest(stop=stop):
                self.interleave(stop)

    def interleave(self, stop):
        sd = Device()
        opened, heard, entering, resume, stopping = (Event() for _ in range(5))
        stream = Mock(active=True)
        stream.start.side_effect = opened.set
        sd.RawInputStream, sd.WasapiSettings = Mock(return_value=stream), Mock()
        audio, subject = subjects(sd)
        subject.clock = lambda: 10.  # Both voiced blocks belong to the same onset.
        first, last, late = (bytes((0, value))*640 for value in (4, 5, 6))
        decoded, metadata, errors, threads = [], [], [], []

        def decode(pcm):
            if session.done.is_set():
                raise InterruptedError
            decoded.append(pcm)
            if pcm:
                metadata.append((session.captured_samples, session.boundary))
            heard.set()
            return ''

        worker = SimpleNamespace(decoding=lambda *_: nullcontext(lambda: SimpleNamespace(feed=decode)))
        session = subject.Session(SimpleNamespace(valid=lambda: False), worker, None)
        enqueue = session.frames.put

        def paused(pcm, *args, **kwargs):
            if pcm == last:
                # This callback has already entered Session.feed. A release
                # here must never silently turn only its prefix into a final.
                entering.set()
                if not resume.wait(4):
                    raise TimeoutError('Packet barrier')
            return enqueue(pcm, *args, **kwargs)

        def deliver(pcm):
            try:
                callback(pcm, 640, None, 0)
            except sd.CallbackAbort:
                pass

        def end():
            stopping.set()
            getattr(session, stop)()

        def start(fn, *args):
            def run():
                try:
                    fn(*args)
                except BaseException as exc:
                    errors.append(exc)
            t = Thread(target=run, daemon=True)
            threads.append(t)
            t.start()

        session.frames.put = paused
        try:
            start(audio.record, session)
            self.assertTrue(opened.wait(2))
            callback = sd.RawInputStream.call_args.kwargs['callback']
            start(session._safe, session._listen)
            deliver(first)
            self.assertTrue(heard.wait(2))
            start(deliver, last)
            self.assertTrue(entering.wait(2))
            start(end)
            self.assertTrue(stopping.wait(2))
            if stop == 'release':
                # Also allow a release serialized behind the short enqueue.
                session.released.wait(.25)
            else:
                # Esc and the focus watchdog must not wait on a callback.
                self.assertTrue(session.done.wait(1))
                self.assertTrue(session.released.wait(1))
            resume.set()
            self.assertTrue(session.released.wait(2))
            for thread in threads:
                thread.join(2)
                self.assertFalse(thread.is_alive())
            if errors:
                raise errors[0]
            before = session.captured_samples, session.boundary
            deliver(late)
            self.assertEqual((session.captured_samples, session.boundary), before)
            self.assertTrue(session.frames.empty())
            stream.close.assert_called_once()
            self.assertEqual(metadata[0], (640, (1, 0)))
            if stop != 'release':
                self.assertTrue(session.done.is_set())
                self.assertEqual(decoded, [first])
            elif session.done.is_set():
                self.assertTrue(session.audio_fault and session.outcome == 'error')
                self.assertFalse(session.flushed.is_set())
            else:
                self.assertTrue(session.flushed.is_set())
                self.assertEqual(decoded, [first, last, None])
                self.assertEqual(before, (1280, (1, 0)))
                self.assertEqual(metadata[1], before)
        finally:
            resume.set()
            session.cancel()
            for thread in threads:
                thread.join(2)

    def test_refresh_recovers_from_failed_reinitialization(self):
        sd = Device()
        audio, _ = subjects(sd)
        expected = [(4, 'Fixture', True)]
        self.assertEqual(audio.inputs(), expected)
        sd.fail_next = True
        try:
            # A bounded immediate retry or an error followed by manual
            # refresh can both recover from this one transient failure.
            self.assertEqual(audio.inputs(refresh=True), expected)
        except (sd.PortAudioError, RuntimeError):
            pass
        self.assertFalse(sd.fail_next)
        self.assertEqual(audio.inputs(refresh=True), expected)
        self.assertEqual(sd._initialized, 1)


if __name__ == '__main__':
    unittest.main()
