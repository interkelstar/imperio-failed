"""Verify a private installation against the build's independent cabinet inventory."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shard import receipt


def registered(product, name):
    """Query this product in the current user's unmanaged MSI context only."""
    data = ctypes.create_unicode_buffer(2048)
    size = ctypes.c_uint(len(data))
    result = ctypes.windll.msi.MsiGetProductInfoExW(product, None, 2, name, data, ctypes.byref(size))
    if result:
        raise OSError(result, f'Windows Installer could not read {name}')
    return data.value


def check_icon(link, root, product):
    """Verify both the registered product icon and the Start menu resource."""
    icon, _, index = link.IconLocation.rpartition(',')
    icon = Path(icon.strip().strip('"'))
    if not icon.is_absolute() or index.strip() != '0' or icon.parent.name.upper() != product.upper():
        raise ValueError('Unexpected shortcut icon location')
    if icon.drive.startswith('\\') or Path(os.path.expandvars(registered(product, 'ProductIcon'))) != icon:
        raise ValueError('Registered icon mismatch')
    expected = root / 'assets/imperio.ico'
    if not expected.is_file() or icon.read_bytes() != expected.read_bytes():
        raise ValueError('Start menu artwork mismatch')
    user = ctypes.windll.user32
    user.LoadImageW.restype = ctypes.c_void_p
    for px in (16, 32, 48):
        handle = user.LoadImageW(None, str(icon), 1, px, px, 0x10)
        if not handle:
            raise ValueError('Windows could not load the application icon')
        user.DestroyIcon(ctypes.c_void_p(handle))


def check_registration(root, inventory):
    """Read MSI state and a single Start shortcut without activating or repairing it."""
    product = inventory['product']
    properties = dict(InstalledProductName='Imperio', Publisher='Imperio', AssignmentType='0',
                      State='5', VersionString=inventory['version'])
    for name, value in properties.items():
        if registered(product, name) != value:
            raise ValueError(f'Windows Installer registration mismatch: {name}')
    # Only read the expected per-user Start shortcut. Never enumerate it.
    programs = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 2, None, 0, programs):
        raise OSError('Start menu unavailable')
    path = Path(programs.value) / 'Imperio.lnk'
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError('Start menu shortcut is missing or redirected')
    from comtypes.client import CreateObject
    link = CreateObject('WScript.Shell', dynamic=True).CreateShortcut(str(path))
    host, entry = root / 'bin/Imperio.exe', root / 'src/imperio_desktop.py'
    if (Path(link.TargetPath) != host or link.Arguments != f'-I -B -X utf8 "{entry}"'
            or Path(link.WorkingDirectory) != root or link.Hotkey or not host.is_file() or not entry.is_file()):
        raise ValueError('Start menu target mismatch')
    check_icon(link, root, product)
    print('Verified per-user registration, Start shortcut and icon for Imperio',
          inventory['version'], product)


def verify(root, inventory, registration, registration_only=False):
    root = root.resolve()
    if registration:
        check_registration(root, inventory)
        if registration_only:
            return
    total = 0
    for relative, expected in inventory['files'].items():
        file = root / relative
        if not file.resolve().is_relative_to(root) or file.is_symlink():
            raise ValueError(f'Unexpected path: {relative}')
        with file.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                raise ValueError(f'File mismatch: {relative}')
        total += file.stat().st_size
        spec = inventory['shards'].get(file.name)
        if spec:
            marker = file.with_name(file.name + '.owner')
            if marker.is_symlink() or marker.read_bytes() != receipt(file, spec).encode('ascii'):
                raise ValueError(f'Ownership receipt mismatch: {relative}')
            for n in range(len(spec['parts'])):
                if file.with_name(file.name + f'.imp-{n}').exists():
                    raise ValueError('A transport part was left behind')
    print('Verified', inventory['product'], len(inventory['files']), 'files,', total, 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path, help='release directory containing installed.json')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--fixture', type=Path, help='disposable root, skip shell and MSI registration')
    mode.add_argument('--registration-only', action='store_true',
                      help='check MSI and Start metadata only, skip installed payload hashes')
    args = parser.parse_args()
    metadata = json.loads((args.release / 'installed.json').read_text('utf-8'))
    verify(args.fixture or Path(os.environ['LOCALAPPDATA']) / 'Programs/Imperio',
           metadata, not args.fixture, args.registration_only)
