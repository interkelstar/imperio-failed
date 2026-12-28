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


def verify(root, inventory, registration):
    root = root.resolve()
    if registration:
        version = ctypes.create_unicode_buffer(64)
        size = ctypes.c_uint(len(version))
        code = ctypes.windll.msi.MsiGetProductInfoW(inventory['product'], 'VersionString',
                                                     version, ctypes.byref(size))
        if code or version.value != inventory['version']:
            raise ValueError('Windows Installer registration mismatch')
        # Only read the expected per-user Start shortcut. Never enumerate it.
        programs = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 2, None, 0, programs):
            raise OSError('Start menu unavailable')
        path = Path(programs.value) / 'Imperio.lnk'
        if not path.is_file():
            raise FileNotFoundError('Start menu shortcut is missing')
        from comtypes.client import CreateObject
        link = CreateObject('WScript.Shell', dynamic=True).CreateShortcut(str(path))
        args = f'-I -B -X utf8 "{root / "src/imperio_desktop.py"}"'
        if Path(link.TargetPath) != root / 'bin/Imperio.exe' or link.Arguments != args:
            raise ValueError('Start menu target mismatch')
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
    parser.add_argument('--fixture', type=Path, help='disposable root, skip shell and MSI registration')
    args = parser.parse_args()
    metadata = json.loads((args.release / 'installed.json').read_text('utf-8'))
    verify(args.fixture or Path(os.environ['LOCALAPPDATA']) / 'Programs/Imperio',
           metadata, not args.fixture)
