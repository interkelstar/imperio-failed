"""Immutable application choices and user-requested Windows sign-in integration."""
from dataclasses import asdict, dataclass
import ctypes
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from desk_keys import COPILOT, F8, allowed


ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ['LOCALAPPDATA']) / 'Imperio' / 'Desktop' / 'settings.json'
EXECUTABLE = ROOT / 'bin' / 'Imperio.exe'
BACKGROUND = f'-I -B -X utf8 "{ROOT / "src" / "imperio_desktop.py"}" --background'
IDLE = {90: 'Через 90 секунд', 300: 'Через 5 минут', 900: 'Через 15 минут', 0: 'Не выгружать'}


def startup_link():
    # CSIDL_STARTUP resolves the user's redirected folder, never common startup.
    path = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 7, None, 0, path) or not path.value:
        raise OSError('Startup folder unavailable')
    return Path(path.value) / 'Imperio Desktop.lnk'


def _shortcut(path):
    from comtypes.client import CreateObject
    return CreateObject('WScript.Shell', dynamic=True).CreateShortcut(str(path))


def own_link(path):
    link = _shortcut(path)
    return Path(link.TargetPath) == EXECUTABLE and link.Arguments == BACKGROUND


def sign_in(enabled):
    """Create on request and never overwrite another startup item."""
    path = startup_link()
    if path.exists():
        if not own_link(path):
            raise PermissionError('Unrecognized sign-in entry')
        if not enabled:
            path.unlink()
            return True
        return False
    if not enabled:
        return False
    if not EXECUTABLE.is_file():
        raise FileNotFoundError('Install Imperio before enabling sign-in')
    temp = path.with_name(uuid4().hex + '.lnk')
    try:
        link = _shortcut(temp)
        link.TargetPath = str(EXECUTABLE)
        link.Arguments = BACKGROUND
        link.WorkingDirectory = str(ROOT)
        link.IconLocation = str(ROOT / 'assets' / 'imperio.ico') + ',0'
        link.Save()
        if not own_link(temp):
            raise OSError('Failed to verify sign-in entry')
        temp.rename(path)
        return True
    finally:
        temp.unlink(missing_ok=True)


def starts_at_sign_in():
    try:
        path = startup_link()
        return path.is_file() and own_link(path)
    except Exception:
        return False


@dataclass(frozen=True)
class Choices:
    shortcuts: tuple[tuple[int, int], ...] = ((F8, 0),)
    activation: str = 'both'
    position: str = 'capsule'
    mic: str = ''
    warm: bool = True
    standby: int = 300
    autorun: bool = False
    backend: str = 'auto'

    def __post_init__(self):
        if self.activation not in ('tap', 'hold', 'both') or self.position not in ('top', 'capsule'):
            raise ValueError('Invalid mode')
        if type(self.warm) is not bool or type(self.autorun) is not bool:
            raise ValueError('Invalid startup choice')
        if type(self.mic) is not str or len(self.mic) > 512 or any(ord(c) < 32 for c in self.mic):
            raise ValueError('Invalid input name')
        if type(self.standby) is not int or self.standby not in IDLE:
            raise ValueError('Invalid standby interval')
        if type(self.backend) is not str or self.backend not in ('auto', 'cpu', 'vulkan'):
            raise ValueError('Invalid acceleration choice')
        if type(self.shortcuts) is not tuple or not 1 <= len(self.shortcuts) <= 4:
            raise ValueError('Invalid shortcut count')
        for pair in self.shortcuts:
            if (type(pair) is not tuple or len(pair) != 2 or any(type(n) is not int for n in pair)
                    or not allowed(*pair)):
                raise ValueError('Unsupported shortcut')
        if (len(set(self.shortcuts)) != len(self.shortcuts) or
                sum(k == COPILOT for k, _ in self.shortcuts) > 1):
            raise ValueError('Duplicate shortcut')

    @classmethod
    def load(cls, path=STORE, *, required=False):
        # A failed existence probe must never silently select the default
        # microphone and activation key. Only a genuinely new store may do so.
        try:
            contents = path.read_text(encoding='utf-8')
        except FileNotFoundError:
            if required or path.is_symlink():
                raise
            return cls()
        data = json.loads(contents)
        if not isinstance(data, dict):
            raise ValueError('Unexpected settings')
        # Older desktop settings had no device selector. Retain every other
        # field exactly, without changing the file until the next user edit.
        data.setdefault('backend', 'auto')
        if set(data) != set(asdict(cls())):
            raise ValueError('Unexpected settings')
        data['shortcuts'] = tuple(tuple(item) for item in data['shortcuts'])
        return cls(**data)

    def save(self, path=STORE, *, previous=None):
        """Perform the optional sign-in operation only for a deliberate toggle."""
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        changed = False
        try:
            with NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump(asdict(self), file, ensure_ascii=False)
            if previous is not None and previous.autorun != self.autorun:
                changed = sign_in(self.autorun)
            temporary.replace(path)
        except BaseException:
            if changed:
                sign_in(not self.autorun)
            raise
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
