"""Publish oversized GGUF files from MSI parts in the current user's installation."""
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
import tempfile


BLOCK = 4 * 1024**2


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def receipt(file, spec):
    stat = file.stat()
    return f"Imperio GGUF 1\n{spec['sha256']}\n{spec['size']}\n{stat.st_dev}:{stat.st_ino}\n"


def owned(file, marker, spec):
    return (file.is_file() and not file.is_symlink() and file.stat().st_size == spec['size']
            and marker.is_file() and not marker.is_symlink() and marker.stat().st_size < 200
            and marker.read_bytes() == receipt(file, spec).encode('ascii')
            and digest(file) == spec['sha256'])


def missing(path):
    """A dangling link or a denied lookup is not a missing file."""
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def remove_orphan(file, marker, spec):
    """Recover a missing model without claiming an existing unowned file."""
    if not missing(file) or missing(marker):
        return
    entry = marker.lstat()
    if (not stat.S_ISREG(entry.st_mode) or entry.st_nlink != 1 or entry.st_size >= 200
            or entry.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return
    # Version 1 receipts record the volume and a Windows file ID. The old
    # file ID is no longer available once the user loses the model itself.
    prefix = f"Imperio GGUF 1\n{spec['sha256']}\n{spec['size']}\n{entry.st_dev}:".encode('ascii')
    data = marker.read_bytes()
    suffix = data[len(prefix):]
    if (not data.startswith(prefix) or not re.fullmatch(rb'[1-9][0-9]{0,38}\n', suffix)
            or int(suffix) >= 1 << 128 or int(suffix) == entry.st_ino):
        return
    current = marker.lstat()
    if (missing(file) and current.st_dev == entry.st_dev and current.st_ino == entry.st_ino
            and current.st_mtime_ns == entry.st_mtime_ns and current.st_nlink == 1
            and current.st_size == entry.st_size):
        marker.unlink()


def unpack(file, marker, spec):
    existing = not missing(file)
    if existing and not owned(file, marker, spec):
        raise FileExistsError('Refusing to overwrite an unrecognized model')
    identity = {}
    out = tempfile.NamedTemporaryFile(dir=file.parent, prefix='imp-', delete=False)
    temp = Path(out.name)
    try:
        total = hashlib.sha256()
        with out:
            for n, expected in enumerate(spec['parts']):
                part = file.with_name(file.name + f'.imp-{n}')
                if part.is_symlink():
                    raise ValueError('Redirected model part')
                if existing and not part.exists():
                    continue
                identity[part] = part.stat()
                checksum = hashlib.sha256()
                with part.open('rb') as source:
                    while block := source.read(BLOCK):
                        checksum.update(block)
                        if not existing:
                            total.update(block)
                            out.write(block)
                if checksum.hexdigest() != expected:
                    raise ValueError('Unexpected model part')
        if not existing:
            if temp.stat().st_size != spec['size'] or total.hexdigest() != spec['sha256']:
                raise ValueError('Incomplete model')
            # Only retire a stranded receipt after all replacement bytes pass.
            remove_orphan(file, marker, spec)
            # Exclusive create and Windows rename both refuse existing files.
            with marker.open('xb') as claim:
                claim.write(receipt(temp, spec).encode('ascii'))
            try:
                temp.rename(file)
            except BaseException:
                marker.unlink()
                raise
        for part, previous in identity.items():
            current = part.stat()
            if (not part.is_symlink() and current.st_ino == previous.st_ino
                    and current.st_size == previous.st_size and current.st_mtime_ns == previous.st_mtime_ns):
                part.unlink()
    finally:
        temp.unlink(missing_ok=True)


def run(app, operation, manifest):
    models = app / '.local/desk-engine/models'
    if models.resolve() != app.resolve() / '.local/desk-engine/models':
        raise ValueError('Redirected model directory')
    for name, spec in manifest.items():
        if not re.fullmatch(r'[A-Za-z0-9_.-]+\.gguf', name):
            raise ValueError('Invalid model filename')
        file = models / name
        marker = models / (name + '.owner')
        if operation == 'install':
            unpack(file, marker, spec)
        elif operation == 'remove':
            if owned(file, marker, spec):
                file.unlink()
            remove_orphan(file, marker, spec)
        else:
            raise ValueError('Unknown setup operation')


if __name__ == '__main__':
    script = Path(__file__).resolve()
    run(script.parents[1], sys.argv[1], json.loads(script.with_name('shards.json').read_text('utf-8')))
