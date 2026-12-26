"""Gesture ownership shared by all prototype shortcuts, independent of actions."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path


STORE = Path(__file__).resolve().parents[1] / '.local' / 'next.json'
HOLD_MS = 350
F8 = 119
# Raw Input cannot reserve a key. Avoid common browser shortcuts and Copilot.
KEYS = (F8, F8 + 1, *range(124, 134), 135)
CHORDS = {0: '', 2: 'Ctrl + ', 4: 'Shift + ', 6: 'Ctrl + Shift + '}
MOD = {16: 4, 17: 2, 18: 1, 91: 8, 92: 8, 160: 4, 161: 4, 162: 2, 163: 2, 164: 1, 165: 1}


def label(key, mods):
    return CHORDS[mods] + f'F{key - 111}'


@dataclass(frozen=True)
class Choices:
    shortcuts: tuple[tuple[int, int], ...] = ((F8, 0),)
    activation: str = 'both'
    position: str = 'capsule'

    def __post_init__(self):
        if self.activation not in ('tap', 'hold', 'both') or self.position not in ('capsule', 'top'):
            raise ValueError('Invalid preference')
        if type(self.shortcuts) is not tuple or not 1 <= len(self.shortcuts) <= 4:
            raise ValueError('Invalid shortcuts')
        for pair in self.shortcuts:
            if (type(pair) is not tuple or len(pair) != 2 or any(type(n) is not int for n in pair)
                    or pair[0] not in KEYS or pair[1] not in CHORDS):
                raise ValueError('Unsupported shortcut')
        if len(set(self.shortcuts)) != len(self.shortcuts):
            raise ValueError('Duplicate shortcut')

    @classmethod
    def load(cls, path=STORE):
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding='utf-8'))
        data['shortcuts'] = tuple(tuple(item) for item in data['shortcuts'])
        return cls(**data)

    def save(self, path=STORE):
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(asdict(self)), encoding='utf-8')
        tmp.replace(path)


class Gestures:
    """Track only activation keys and modifiers. Never consume events."""
    def __init__(self):
        self.held = set()
        self.modifiers = set()
        self.finish()

    def finish(self):
        # Retain physical key-down state to reject auto-repeat after Esc.
        self.owner = None
        self.listening = False

    def feed(self, choices, key, down, ms, enabled):
        if key == 27 and down:
            return 'cancel'
        if key in MOD:
            (self.modifiers.add if down else self.modifiers.discard)(key)
            mask = 0
            for code in self.modifiers:
                mask |= MOD[code]
            if down and not any(mods & mask == mask for _, mods in choices.shortcuts):
                return 'cancel'
            return
        if key not in KEYS:
            return 'cancel' if down else None
        if not down:
            self.held.discard(key)
            if self.owner and self.owner[0] == key:
                duration = (ms - self.owner[1]) & 0xFFFFFFFF  # WM_INPUT timestamp wraps
                self.owner = None
                if choices.activation == 'hold' or (choices.activation == 'both' and duration >= HOLD_MS):
                    self.listening = False
                    return 'release'
            return
        if key in self.held:
            return
        self.held.add(key)
        mods = 0
        for code in self.modifiers:
            mods |= MOD[code]
        if (key, mods) not in choices.shortcuts:
            return 'cancel'
        if not enabled or self.owner:
            return
        if self.listening:
            self.finish()
            return 'release'
        self.listening = True
        self.owner = (key, ms)
        return 'start'
