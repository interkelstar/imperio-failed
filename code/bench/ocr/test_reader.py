"""Contract and native lifetime checks. Every pixel is synthetic."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Event
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import Card, LOCALES, cards, render
import reader


class Contract(unittest.TestCase):
    def test_bad_input_never_reaches_bitmap(self):
        with patch.object(reader, "_read") as read:
            for args in (
                (b"", 1000, 1000, "ru-RU"),
                (b"", 0, 23, "ru-RU"),
                (b"", 5000, 5000, "en-US"),
                (bytearray(3), 1, 1, "ru-RU"),
                (bytes(3), 1, 1, "unknown"),
            ):
                result = reader.read_rgb(*args, Event(), monotonic() + 1)
                self.assertEqual(result.status, "invalid")
                self.assertFalse(result.lines)
            read.assert_not_called()

    def test_revocation_and_deadline_precede_winrt(self):
        stop = Event()
        args = bytes(12), 2, 2, "en-US", stop
        with patch.object(reader, "_read") as read:
            self.assertEqual(reader.read_rgb(*args, monotonic()).status, "timeout")
            stop.set()
            self.assertEqual(reader.read_rgb(*args, monotonic() + 1).status, "cancelled")
            read.assert_not_called()

    def test_dependencies_are_optional(self):
        with patch.dict(sys.modules, {"winrt.runtime": None}):
            result = reader.read_rgb(bytes(12), 2, 2, "ru-RU", Event(), monotonic() + 1)
            self.assertEqual(result.status, "unavailable")

    def test_bounded_plain_text_or_no_partial_output(self):
        line = SimpleNamespace(text="  synthetic\u202e\x00  text  ")
        result = reader._text([line], "en-US")
        self.assertEqual(result.lines, ("synthetic text",))
        self.assertNotIn("synthetic", repr(result))
        for rows in ([line] * 129, [SimpleNamespace(text="x" * 8193)]):
            self.assertEqual(reader._text(rows, "en-US"), reader.Reading("overflow"))


class RevokeOnPoll(Event):
    """Revoke at the first wait after a native asynchronous call has started."""
    def wait(self, timeout=None):
        self.set()
        return True


class Native(unittest.TestCase):
    def run_read(self, pool, card, rgb, stop):
        return pool.submit(
            reader.read_rgb, rgb, *card.size, card.lang, stop, monotonic() + 5
        ).result(timeout=10)

    def test_existing_sta_is_left_alone(self):
        def sta():
            from winrt.runtime import ApartmentType, init_apartment, uninit_apartment
            init_apartment(ApartmentType.SINGLE_THREADED)
            try:
                return reader.read_rgb(bytes(4800), 40, 40, "ru-RU", Event(), monotonic() + 2)
            finally:
                uninit_apartment()

        with ThreadPoolExecutor(1) as pool:
            self.assertEqual(pool.submit(sta).result(), reader.Reading("unavailable"))

    def test_cancel_pending_native_then_recover(self):
        card = next(c for c in cards() if c.name == "full-hd")
        rgb = render(card)
        with ThreadPoolExecutor(1) as pool:
            stop = RevokeOnPoll()
            result = self.run_read(pool, card, rgb, stop)
            self.assertTrue(stop.is_set(), "Operation completed before cancellation could be tested")
            self.assertEqual(result, reader.Reading("cancelled"))
            result = self.run_read(pool, card, rgb, Event())
            self.assertEqual(result.status, "ok")
            self.assertIn("19:42", " ".join(result.lines))

    def test_stale_after_completion_and_repeated_apartments(self):
        for lang, rows in LOCALES:
            card = Card("sample", lang, (748, 242), 22, rows)
            rgb = render(card)
            with ThreadPoolExecutor(1) as pool:
                stop = Event()
                original = reader._text

                def revoke(*args):
                    result = original(*args)
                    stop.set()
                    return result

                with patch.object(reader, "_text", revoke):
                    self.assertEqual(self.run_read(pool, card, rgb, stop), reader.Reading("cancelled"))
                for _ in range(3):
                    result = self.run_read(pool, card, rgb, Event())
                    self.assertEqual(result.status, "ok")
                    self.assertTrue(result.lines)


if __name__ == "__main__":
    unittest.main()
