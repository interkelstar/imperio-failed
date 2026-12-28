"""Optional, single-use WinRT text reader for a caller-supplied RGB buffer.

Run on an MTA worker. No capture, coordinate output, persistent state or logs.
Readings are untrusted observations. The caller owns focus and revision checks.
"""
from dataclasses import dataclass, field
from threading import Event
from time import monotonic, sleep


@dataclass(frozen=True, slots=True)
class Reading:
    status: str
    language: str = ""
    lines: tuple[str, ...] = field(default=(), repr=False)


def _buffer(rgb, pixels):
    from winrt.windows.storage.streams import Buffer

    # WinRT needs BGRA. Contiguous bytearray slicing is faster here than
    # strided assignments into a native memoryview, even with one extra copy.
    bgra = bytearray(pixels * 4)
    bgra[0::4] = rgb[2::3]
    bgra[1::4] = rgb[1::3]
    bgra[2::4] = rgb[0::3]
    bgra[3::4] = b"\xff" * pixels
    buf = Buffer(len(bgra))
    buf.length = len(bgra)
    with memoryview(buf) as view:
        view[:] = bgra
    return buf


def _text(lines, language):
    cleaned = []
    length = 0
    for line in lines:
        text = " ".join("".join(c if c.isprintable() else " " for c in line.text).split())
        if text:
            length += len(text)
            if length > 8192 or len(cleaned) >= 128:
                # Never turn a truncated phrase into a positive observation.
                return Reading("overflow")
            cleaned.append(text)
    return Reading("ok" if cleaned else "empty", language, tuple(cleaned))


def _recognize(engine, bitmap, revoked, expired):
    from winrt.windows.foundation import AsyncStatus

    op = engine.recognize_async(bitmap)
    aborted = None
    try:
        while op.status == AsyncStatus.STARTED:
            if aborted is None:
                aborted = expired()
                if aborted:
                    try:
                        op.cancel()
                    except OSError:
                        # The operation may have finished between polls.
                        pass
                    continue
            # Windows cancellation is advisory. Drain even after revocation
            # before releasing the bitmap, operation and apartment in order.
            if aborted:
                sleep(.002)
            else:
                revoked.wait(.002)
        if stop := aborted or expired():
            return stop
        if op.status != AsyncStatus.COMPLETED:
            return Reading("error")
        return _text(op.get_results().lines, engine.recognizer_language.language_tag)
    finally:
        op.close()


def _read(rgb, width, height, language, revoked, expired):
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine

    if max(width, height) > OcrEngine.max_image_dimension:
        return Reading("invalid")
    engine = OcrEngine.try_create_from_language(Language(language))
    if engine is None:
        return Reading("unavailable")
    if stop := expired():
        return stop
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        _buffer(rgb, width * height), BitmapPixelFormat.BGRA8, width, height, BitmapAlphaMode.IGNORE
    )
    try:
        return expired() or _recognize(engine, bitmap, revoked, expired)
    finally:
        bitmap.close()


def read_rgb(rgb: bytes, width: int, height: int, language: str,
             revoked: Event, deadline: float) -> Reading:
    """Read tightly packed RGB24 on a worker with an absolute monotonic deadline.

    Keep the revocation event set once cancelled. A deadline rejects late
    observations but does not guarantee a hard bound on the native call.
    """
    def expired():
        if revoked.is_set():
            return Reading("cancelled")
        if not monotonic() < deadline:
            return Reading("timeout")
        return None

    if stop := expired():
        return stop
    if (type(width) is not int or type(height) is not int or not isinstance(rgb, bytes)
            or min(width, height) <= 0 or width * height > 3840 * 2160
            or len(rgb) != 3 * width * height or language not in ("ru-RU", "en-US", "en-GB")):
        return Reading("invalid")
    try:
        from winrt.runtime import ApartmentType, init_apartment, uninit_apartment
        init_apartment(ApartmentType.MULTI_THREADED)
    except (ImportError, OSError, RuntimeError):
        return expired() or Reading("unavailable")
    try:
        result = expired() or _read(rgb, width, height, language, revoked, expired)
    except ImportError:
        result = Reading("unavailable")
    except Exception:
        # Drop tracebacks holding WinRT objects before MTA teardown.
        result = Reading("error")
    finally:
        uninit_apartment()
    return expired() or result
