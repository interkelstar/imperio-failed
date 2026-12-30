r"""Reversible sidecars for Imperio's uncompressed external Windows cabinets.

Run with .local\py\python.exe -I -B -X utf8 packaging\cab_delta.py.
Pass explicit .local\delivery\release-...\setup\impN.cab paths to pack,
or explicit impN.cab.delta paths to verify and restore. Keep both releases'
SHA256SUMS.txt and the raw reference CABs. A delta alone is insufficient.

pack writes a new adjacent sidecar only after verifying the reconstructed
stream. verify never materializes it. restore creates absent CABs beside
their sidecars or in an existing empty release setup directory (--dest).
No command retires originals. Keep the two original manifests independently.
"""
import argparse
from bisect import bisect_right
from contextlib import contextmanager, ExitStack
import ctypes
from ctypes import wintypes as w
from hashlib import sha256
from itertools import groupby
import json
import mmap
import msvcrt
import os
from pathlib import Path
import re
import stat
from struct import Struct
import tempfile
import zlib


DELIVERY = Path(__file__).absolute().parents[1]/'.local/delivery'
DEFAULT = DELIVERY/'release-htcwrq7r/setup'
MAX = 2**31-1
BATCH = 1024**2
HEADER = Struct('<8sII32s32s')
MAGIC = b'IMPCAB01'
PAIR = Struct('<II')
LITERAL = 0xffffffff
FOLDER = Struct('<IHH')
FILE = Struct('<IIH6x')
DATA = Struct('<IHH')


def require(value, message):
    if not value:
        raise ValueError(message)


def bounds(image):
    """Return original header bytes and physical CFDATA records with file spans.

    Only the non-spanned, uncompressed format emitted by msi.py is supported.
    Never decode filenames to paths, recompute checksums or rewrite metadata.
    """
    require(44 <= len(image) <= MAX and image[:4] == b'MSCF', 'Not an Imperio cabinet')
    size, table, version, folders, files, flags = Struct('<8xI4xI4xHHHH').unpack_from(image)
    require(size == len(image) and version == 0x103 and not flags and folders
            and table == 36+folders*8 <= size, 'Unsupported cabinet header')
    directory = [FOLDER.unpack_from(image, 36+i*8) for i in range(folders)]
    start = directory[0][0]
    require(table <= start <= min(size, 16*BATCH), 'Invalid folder table')
    members = [[] for _ in directory]
    for _ in range(files):
        require(table+FILE.size < start, 'Truncated file entry')
        length, logical, folder = FILE.unpack_from(image, table)
        table += FILE.size
        end = image.find(b'\0', table, start)
        require(folder < folders and table < end, 'Invalid file entry')
        if length:
            members[folder].append((logical, logical+length, image[table:end]))
        table = end+1
    require(table == start, 'Unexpected cabinet metadata')
    yield 0, start, ()
    for (offset, count, compression), rows in zip(directory, members):
        require(not compression and offset == start, 'Unsupported folder layout')
        # WiX can store the same payload once for several file IDs. Leave all
        # CFFILE entries in the literal header. Walk each identical physical
        # extent just once per folder, with a deterministic ID for matching.
        rows = [next(group) for _, group in groupby(sorted(rows), key=lambda row: row[:2])]
        require(all(left == (rows[i-1][1] if i else 0) for i, (left, _, _) in enumerate(rows)),
                'Gap or partial overlap in folder extents')
        cursor = member = 0
        for _ in range(count):
            require(start+DATA.size <= size, 'Truncated CFDATA')
            _, length, plain = DATA.unpack_from(image, start)
            body = start+DATA.size
            end = body+length
            require(length == plain <= 32768 and end <= size, 'Invalid CFDATA')
            spans = []
            while body < end:
                require(member < len(rows), 'Unowned CFDATA')
                left, right, name = rows[member]
                require(left <= cursor < right, 'Non-contiguous file data')
                amount = min(end-body, right-cursor)
                spans.append((name, cursor-left, body, amount))
                cursor += amount
                body += amount
                if cursor == right:
                    member += 1
            yield start, end, spans
            start = end
        require(member == len(rows), 'Incomplete folder')
    require(start == size, 'Trailing cabinet data')


class Reference:
    """Prefer whole raw records, then align individual files across shifted block boundaries."""
    def __init__(self, image):
        self.image = image
        self.records, self.files = {}, {}
        for start, _, spans in bounds(image):
            if start:
                self.records.setdefault(image[start:start+8], start)
            for name, offset, raw, count in spans:
                chunks = self.files.setdefault(name, [])
                require(not chunks or chunks[-1][0] < offset, 'Duplicate file identity')
                chunks.append((offset, raw, count))

    def align(self, chunks, target, offset, raw, count, drift):
        """Recover from short insertions inside an otherwise unchanged large file."""
        def locate(at):
            number = bisect_right(chunks, (at, MAX))-1
            if number >= 0:
                logical, physical, length = chunks[number]
                skip = at-logical
                if skip < length:
                    return physical+skip, min(count, length-skip)
            return LITERAL, count
        pos, n = locate(offset+drift)
        if pos != LITERAL and self.image[pos:pos+n] == target[raw:raw+n]:
            return pos, n, drift
        if count >= 96:
            # Use an interior anchor so even a one-byte shift at a record
            # boundary has a chance to match. Never trust the anchor alone.
            anchor = target[raw+64:raw+96]
            i = bisect_right(chunks, (offset+drift, MAX))-1
            for logical, physical, length in chunks[max(0, i-1):i+2]:
                match = self.image.find(anchor, physical, physical+length)
                if match >= 0:
                    adjusted = logical+match-physical-64
                    candidate, take = locate(adjusted)
                    if candidate != LITERAL and self.image[candidate:candidate+take] == target[raw:raw+take]:
                        return candidate, take, adjusted-offset
        return LITERAL, n, drift

    def parts(self, target):
        """Yield (base offset or LITERAL, target offset, byte count)."""
        shifts = {}
        for start, end, spans in bounds(target):
            if start == 0:
                yield LITERAL, 0, end
                continue
            pos = self.records.get(target[start:start+8])
            # Cabinet checksums are hints only. Compare every referenced byte.
            if pos is not None and self.image[pos:pos+end-start] == target[start:end]:
                yield pos, start, end-start
                continue
            yield LITERAL, start, 8
            for name, offset, raw, count in spans:
                chunks = self.files.get(name, ())
                while count:
                    pos, n, shifts[name] = self.align(chunks, target, offset, raw, count, shifts.get(name, 0))
                    yield pos, raw, n
                    offset += n
                    raw += n
                    count -= n


def merged(parts):
    previous = None
    for pos, raw, n in parts:
        while n:
            if previous:
                start, loc, size = previous
                if size < BATCH and (pos == start == LITERAL or start+size == pos):
                    take = min(n, BATCH-size)
                    previous = start, loc, size+take
                else:
                    yield previous
                    previous = None
                    continue
            else:
                take = min(n, BATCH)
                previous = pos, raw, take
            raw += take
            n -= take
            if pos != LITERAL:
                pos += take
    if previous:
        yield previous


def encode(out, base, image, old, new):
    """Frame a bounded sequence of literal bytes and exact raw range copies."""
    integrity = sha256()
    def write(data):
        integrity.update(data)
        out.write(data)
    buffer = bytearray()
    def flush():
        payload = zlib.compress(buffer, 4)
        write(PAIR.pack(len(buffer), len(payload)))
        write(payload)
        buffer.clear()
    write(HEADER.pack(MAGIC, len(base.image), len(image), old, new))
    parts = [(0, 0, len(image))] if old == new else base.parts(image)
    for pos, raw, count in merged(parts):
        if len(buffer)+8+(count if pos == LITERAL else 0) > BATCH+8:
            flush()
        buffer.extend(PAIR.pack(pos, count))
        if pos == LITERAL:
            buffer.extend(image[raw:raw+count])
    if buffer:
        flush()
    write(PAIR.pack(0, 0))
    out.write(integrity.digest())


def replay(stream, image, old, new, out=None):
    """Bound all reads, inflate sizes, references and the reconstructed stream."""
    integrity = sha256()
    def read(n):
        data = stream.read(n)
        require(len(data) == n, 'Truncated sidecar')
        integrity.update(data)
        return data
    magic, size, wanted, base, target = HEADER.unpack(read(HEADER.size))
    require((magic, size, base, target) == (MAGIC, len(image), old, new)
            and 44 <= wanted <= MAX, 'Wrong base or target')
    total, restored = 0, sha256()
    while True:
        length, packed = PAIR.unpack(read(8))
        if not (length or packed):
            break
        require(8 <= length <= BATCH+8 and 0 < packed <= 2*BATCH, 'Invalid frame size')
        codec = zlib.decompressobj()
        data = codec.decompress(read(packed), length+1)
        require(len(data) == length and codec.eof and not codec.unused_data, 'Invalid frame')
        offset = 0
        while offset < length:
            require(offset+8 <= length, 'Truncated instruction')
            pos, count = PAIR.unpack_from(data, offset)
            offset += 8
            require(0 < count <= BATCH and total+count <= wanted, 'Invalid instruction size')
            if pos == LITERAL:
                require(offset+count <= length, 'Truncated literal')
                block = data[offset:offset+count]
                offset += count
            else:
                require(pos+count <= size, 'Reference beyond base')
                block = image[pos:pos+count]
            restored.update(block)
            if out is not None:
                require(out.write(block) == count, 'Incomplete write')
            total += count
    trailer = stream.read(33)
    require(trailer == integrity.digest(), 'Sidecar checksum or trailing data')
    require(total == wanted and restored.digest() == new, 'Restored SHA-256 mismatch')
    integrity.update(trailer)
    return total, integrity.hexdigest()


def path_of(value, suffix=''):
    path = Path(value)
    require('..' not in path.parts and (path.is_absolute() or not path.anchor), 'Unsafe relative path')
    path = path.absolute()
    parts = path.relative_to(DELIVERY).parts
    require(len(parts) == (2 if suffix is None else 3)
            and re.fullmatch(r'release-[A-Za-z0-9_-]+', parts[0]) and parts[1] == 'setup'
            and (suffix is None or re.fullmatch(r'imp[1-6]\.cab'+re.escape(suffix), parts[2])),
            'Expected an explicit generated release path')
    return path


def safe(path, directory=False):
    info = path.lstat()
    require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (stat.S_ISDIR(info.st_mode) if directory else
                 stat.S_ISREG(info.st_mode) and info.st_nlink == 1), 'Redirected or invalid path')
    return info


kernel = ctypes.WinDLL('kernel32', use_last_error=True)
open_file = kernel.CreateFileW
open_file.argtypes = w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE
open_file.restype = w.HANDLE
kernel.CloseHandle.argtypes = (w.HANDLE,)


def pin(path, directory=False):
    # OPEN_EXISTING | OPEN_REPARSE_POINT. Deny rename/delete until publication,
    # and deny other writers to input files. No directory handle crosses a process.
    safe(path, directory)
    handle = open_file(str(path), 0 if directory else 0x80000000, 3 if directory else 1,
                       None, 3, 0x00200000 | (0x02000000 if directory else 0), None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return handle


@contextmanager
def locked(path):
    before = safe(path)
    handle = pin(path)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    with os.fdopen(fd, 'rb') as stream:
        require(os.path.samestat(before, os.fstat(fd)), 'Changed input identity')
        yield stream


def expected(cab):
    with locked(cab.with_name('SHA256SUMS.txt')) as stream:
        data = stream.read(16385)
    require(len(data) <= 16384, 'Oversized checksum inventory')
    hashes = {}
    for line in data.decode('ascii').splitlines():
        digest, sep, name = line.partition('  ')
        require(sep and re.fullmatch('[a-fA-F0-9]{64}', digest) and name
                and name.lower() not in hashes, 'Invalid checksum inventory')
        hashes[name.lower()] = bytes.fromhex(digest)
    require(cab.name in hashes, 'Missing cabinet SHA-256')
    return hashes[cab.name]


@contextmanager
def mapped(cab, checksum):
    with locked(cab) as stream:
        require(44 <= os.fstat(stream.fileno()).st_size <= MAX, 'Invalid cabinet size')
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as image:
            require(sha256(image).digest() == checksum, 'CAB SHA-256 mismatch: '+str(cab))
            yield image


def vacant(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise FileExistsError(path)


@contextmanager
def publish(path):
    """Only our own fresh temporary file can be discarded after an error."""
    vacant(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='imp-', suffix='.partial',
                                     delete=False) as out:
        part = Path(out.name)
        identity = os.fstat(out.fileno())
        try:
            yield out
            out.flush()
            os.fsync(out.fileno())
            out.close()
            require(os.path.samestat(safe(part), identity), 'Temporary file changed')
            vacant(path)
            part.rename(path)  # On Windows rename cannot replace an existing path.
        finally:
            out.close()
            try:
                if os.path.samestat(safe(part), identity):
                    part.unlink()
            except FileNotFoundError:
                pass


def process(mode, source, base, reference, old, dest):
    cab = source if mode == 'pack' else source.with_suffix('')
    sidecar = cab.with_suffix('.cab.delta')
    new = expected(cab)
    if mode == 'pack':
        with mapped(cab, new) as image, publish(sidecar) as out:
            encode(out, reference, image, old, new)
            out.flush()
            out.seek(0)
            size, checksum = replay(out, reference.image, old, new)
    else:
        with locked(sidecar) as stream, ExitStack() as stack:
            out = None
            if mode == 'restore':
                out = stack.enter_context(publish((dest or cab.parent)/cab.name))
            size, checksum = replay(stream, reference, old, new, out)
            if out:
                out.flush()
                out.seek(0)
                require(sha256_file(out) == new, 'Restored file readback mismatch')
    print(json.dumps(dict(mode=mode, base=str(base), sidecar=str(sidecar), bytes=size,
                          cabinet=str((dest or cab.parent)/cab.name), delta_sha256=checksum,
                          delta_bytes=safe(sidecar).st_size, sha256=new.hex(),
                          base_sha256=old.hex(), verified=True)), flush=True)


def sha256_file(stream):
    digest = sha256()
    while block := stream.read(BATCH):
        digest.update(block)
    return digest.digest()


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=('pack', 'verify', 'restore'))
    parser.add_argument('inputs', nargs='+')
    parser.add_argument('--base', help='Explicit raw CAB of the same number for every input')
    parser.add_argument('--dest', help='Existing empty release setup directory for restore only')
    args = parser.parse_args(argv)
    require(not args.dest or args.mode == 'restore', '--dest is for restore only')
    dest = path_of(args.dest, None) if args.dest else None
    paths = [path_of(p, '' if args.mode == 'pack' else '.delta') for p in args.inputs]
    require(len(set(paths)) == len(paths), 'Duplicate input')
    jobs = []
    for path in paths:
        name = path.name.removesuffix('.delta')
        base = path_of(args.base) if args.base else DEFAULT/name
        require(base.name == name and base.parent != path.parent, 'Expected a separate matching base')
        jobs.append((base, path))
    with ExitStack() as pins:
        directories = {p.parent for job in jobs for p in job}
        if dest:
            directories.add(dest)
        for folder in sorted({p for d in directories for p in (*d.parents, d)}, key=lambda p: len(p.parts)):
            before = safe(folder, True)
            if folder.is_relative_to(DELIVERY):
                pins.callback(kernel.CloseHandle, pin(folder, True))
                require(os.path.samestat(before, safe(folder, True)), 'Changed directory')
        require(not dest or not any(dest.iterdir()), 'Destination is not empty')
        for base, path in jobs:
            safe(base)
            safe(path)
            if args.mode == 'pack':
                vacant(path.with_suffix('.cab.delta'))
            if args.mode == 'restore':
                vacant((dest or path.parent)/base.name)
        require(not dest or len({b.name for b, _ in jobs}) == len(jobs), 'Conflicting restore targets')
        for base, group in groupby(sorted(jobs), key=lambda job: job[0]):
            old = expected(base)
            with mapped(base, old) as image:
                reference = Reference(image) if args.mode == 'pack' else image
                for _, source in group:
                    process(args.mode, source, base, reference, old, dest)


if __name__ == '__main__':
    run()
