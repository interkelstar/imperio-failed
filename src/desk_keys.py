"""Physical input ownership. No hooks, suppression, reservations or remapping."""
import ctypes as c
from ctypes import wintypes as w

from PySide6.QtCore import QAbstractNativeEventFilter

user = c.windll.user32
user.GetForegroundWindow.restype = w.HWND
INPUT_TAG = 0x494D504F
F8, COPILOT, ESC = 119, 134, 27
HOLD_MS = 350
LEFT_DOWN, LEFT_UP = 1, 2
MOD = {16: 4, 17: 2, 18: 1, 91: 8, 92: 8, 160: 4, 161: 4, 162: 2, 163: 2, 164: 1, 165: 1}


def allowed(code, mods):
    if code == COPILOT:
        return mods in (0, 12)  # Actual make/break from the user's probe.
    if mods not in (0, 2, 4, 6):
        return False
    return (112 <= code <= 135 and code != 123 or
            mods == 6 and (65 <= code <= 90 or 48 <= code <= 57))


def label(code, mods):
    if code == COPILOT:
        return 'Copilot'
    name = f'F{code-111}' if code >= 112 else chr(code)
    return ('Ctrl + ' if mods & 2 else '') + ('Shift + ' if mods & 4 else '') + name


class Gestures:
    """Track only modifiers and activation keys, never a sequence of typed characters."""
    def __init__(self):
        self.held = set()
        self.unreleased = set()
        self.modifiers = set()
        self.finish()

    def finish(self):
        self.owner = None
        self.listening = False

    def mask(self):
        bits = 0
        for key in self.modifiers:
            bits |= MOD[key]
        return bits

    def reconcile(self, prefs, pressed):
        """A primary already held at registration or reset has no new make."""
        configured = {key for key, _ in prefs.shortcuts}
        self.unreleased.intersection_update(configured)
        self.unreleased.update(key for key in configured if pressed(key))

    def uncertain_break(self, key):
        # A watchdog sample can cancel, but cannot prove a Raw Input
        # break. The next make could just be a queued repeat.
        self.held.discard(key)
        self.unreleased.add(key)

    def feed(self, prefs, key, down, ms, enabled):
        if key in MOD:
            if down and key in self.modifiers:
                return
            (self.modifiers.add if down else self.modifiers.discard)(key)
            mask = self.mask()
            if down and (self.owner or not any(mods & mask == mask for _, mods in prefs.shortcuts)):
                return 'cancel'
            # Breaking a held chord ends the hold, even if the primary
            # key is still down. A lost chord must never silently latch.
            if self.owner and self.owner[2] & mask != self.owner[2]:
                if prefs.activation == 'tap' and self.owner[0] != COPILOT:
                    # A toggle has no hold to release. Still require the
                    # primary break so repeats and the watchdog keep working.
                    return
                self.finish()
                return 'release'
            return
        if not down:
            self.held.discard(key)
            self.unreleased.discard(key)
            if self.owner and self.owner[0] == key:
                dt = (ms - self.owner[1]) & 0xFFFFFFFF
                self.owner = None
                if prefs.activation == 'hold' or (prefs.activation == 'both' and dt >= HOLD_MS):
                    self.finish()
                    return 'release'
            return
        if key in self.unreleased:
            # A missing break must not mask ordinary typing during
            # another gesture. Never turn this make into an activation.
            return 'cancel'
        if key in self.held:
            return
        # A first make with the wrong modifiers is still a physical
        # press. No repeat may qualify it when the chord later changes.
        # Record only configured primaries, never arbitrary typing.
        if not any(primary == key for primary, _ in prefs.shortcuts):
            return 'cancel'
        mask = self.mask()
        if (key, mask) not in prefs.shortcuts:
            self.unreleased.add(key)
            return 'cancel'
        if not enabled:
            self.unreleased.add(key)
            return
        self.held.add(key)
        if self.owner:
            return 'cancel'
        if self.listening:
            self.finish()
            return 'release'
        self.listening = True
        self.owner = key, ms, mask
        return 'start'


class Probe:
    """Short-lived settings-only shortcut capture, disjoint from activation."""
    def __init__(self):
        self.modifiers = set()
        self.down = None

    def feed(self, key, pressed):
        if key in MOD:
            (self.modifiers.add if pressed else self.modifiers.discard)(key)
            return
        if pressed:
            mask = 0
            for modifier in self.modifiers:
                mask |= MOD[modifier]
            if self.down and self.down[0] == key:
                return
            if not self.down and allowed(key, mask):
                self.down = key, mask
                return
            self.down = None
            return False
        if self.down and self.down[0] == key:
            pair, self.down = self.down, None
            return pair


class Device(c.Structure):
    _fields_ = [('page', w.WORD), ('usage', w.WORD), ('flags', w.DWORD), ('target', w.HWND)]


class ClickGate:
    """One prompt, one physical left click and one corresponding Qt click."""
    def __init__(self, shown):
        self.shown = shown
        self.down = self.up = self.clicked = None
        self.finished = False

    def event(self, kind, now, *, device=None, stamp=None):
        # WM_INPUT and Qt's release callback can arrive in either order.
        # Keep no pointer location. A zero device is valid for a touchpad.
        if self.finished:
            return False
        self.finished = True
        elapsed = lambda start: (now - start) & 0xffffffff
        if kind != 'clicked' and (stamp is None or elapsed(stamp) > min(250, elapsed(self.shown))):
            return False
        if self.down is None:
            if kind != LEFT_DOWN:
                return False
            self.down = device, stamp
        elif elapsed(self.down[1]) > 2000:
            return False
        elif kind == LEFT_UP and self.up is None and device == self.down[0]:
            if elapsed(stamp) > elapsed(self.down[1]):
                return False
            self.up = stamp
        elif kind == 'clicked' and self.clicked is None:
            self.clicked = now
        else:
            return False
        if self.up is not None and self.clicked is not None:
            return max(elapsed(self.up), elapsed(self.clicked)) <= 250
        self.finished = False
        return None


class Input(QAbstractNativeEventFilter):
    """Read x64 RAWINPUT packets on the Qt thread and pass all events through."""
    def __init__(self, window, handler, mouse, reset):
        super().__init__()
        self.handler, self.mouse, self.reset = handler, mouse, reset
        self._register(0x100, window)

    @staticmethod
    def _register(flags, hwnd):
        devices = (Device * 2)(Device(1, 6, flags, hwnd), Device(1, 2, flags, hwnd))
        if not user.RegisterRawInputDevices(devices, 2, c.sizeof(Device)):
            raise c.WinError()

    def shutdown(self):
        self._register(1, None)  # RIDEV_REMOVE, scoped to this process.

    def nativeEventFilter(self, kind, message):
        msg = w.MSG.from_address(int(message))
        if (msg.message == 0x218 and msg.wParam in (4, 7, 18) or
                msg.message == 0x219 and msg.wParam == 7):
            self.reset()
        if msg.message == 0xff:
            data = c.create_string_buffer(128)
            size = w.UINT(128)
            n = user.GetRawInputData(w.HANDLE(msg.lParam), 0x10000003, data, c.byref(size), 24)
            if not 40 <= n <= 128:
                self.reset()
            else:
                device = c.c_uint.from_buffer(data).value
                if device == 1 and c.c_uint.from_buffer(data, 36).value != INPUT_TAG:
                    self.handler(c.c_ushort.from_buffer(data, 30).value,
                                 not (c.c_ushort.from_buffer(data, 26).value & 1))
                elif device == 0 and n < 48:
                    self.reset()
                elif device == 0 and c.c_uint.from_buffer(data, 44).value != INPUT_TAG:
                    flags = c.c_ushort.from_buffer(data, 28).value
                    if flags:
                        self.mouse(flags, c.c_void_p.from_buffer(data, 8).value or 0)
        return False, 0
