"""Small synthetic cabinets only. Never enumerate or open a genuine release."""
from contextlib import ExitStack, redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
from random import Random
from struct import pack
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).absolute().parent))
import cab_delta as cd


def cabinet(folders, width=32768, deduplicate=False):
    """Uncompressed, non-spanned fixture. Record checksums are opaque to the codec."""
    directory = bytearray()
    payloads = []
    files = 0
    for members in folders:
        body = bytearray()
        offsets = {}
        for name, value in members:
            if not deduplicate or value not in offsets:
                offsets[value] = len(body)
                body += value
            directory += pack('<IIHHHH', len(value), offsets[value], len(payloads), 0, 0, 0)
            directory += name.encode('ascii')+b'\0'
            files += 1
        records = []
        for p in range(0, len(body), width):
            part = body[p:p+width]
            records.append(pack('<IHH', zlib.crc32(part), len(part), len(part))+part)
        payloads.append(records)
    table = 36+8*len(folders)
    offset = table+len(directory)
    headers = bytearray()
    for parts in payloads:
        headers += pack('<IHH', offset, len(parts), 0)
        offset += sum(map(len, parts))
    return (pack('<4sIIIII6H', b'MSCF', 0, offset, 0, table, 0, 0x103, len(folders), files, 0, 0, 0)
            +headers+directory+b''.join(row for parts in payloads for row in parts))


class Cabins(unittest.TestCase):
    def setUp(self):
        cd.safe(cd.DELIVERY, True)
        stack = ExitStack()
        self.addCleanup(stack.close)
        def directory():
            path = stack.enter_context(tempfile.TemporaryDirectory(
                dir=cd.DELIVERY, prefix='release-cabtest-'))
            setup = Path(path)/'setup'
            setup.mkdir()
            return setup
        self.base = directory()/'imp1.cab'
        self.target = directory()/'imp1.cab'
        self.dest = directory()
        self.sidecar = self.target.with_suffix('.cab.delta')
        shared = Random(87).randbytes(180_000)
        self.first = cabinet([[('first', b'before'), ('file', shared)], [('empty', b''), ('last', b'end')]])
        self.second = cabinet([[('new', b'x'*374), ('file', shared), ('other', b'B'*451)]], 11473)
        self.write(self.base, self.first)
        self.write(self.target, self.second)

    @staticmethod
    def write(path, data):
        path.write_bytes(data)
        path.with_name('SHA256SUMS.txt').write_text(sha256(data).hexdigest()+'  '+path.name+'\n', 'ascii')

    def perform(self, mode, *extra):
        with redirect_stdout(io.StringIO()):
            cd.run([mode, str(self.target if mode == 'pack' else self.sidecar),
                    '--base', str(self.base), *map(str, extra)])

    def test_shifted_file_data_and_uneven_blocks(self):
        self.perform('pack')
        self.assertLess(self.sidecar.stat().st_size, 2000)
        self.perform('verify')
        self.perform('restore', '--dest', self.dest)
        self.assertEqual((self.dest/'imp1.cab').read_bytes(), self.second)
        self.assertEqual(self.target.read_bytes(), self.second)
        self.assertEqual(self.base.read_bytes(), self.first)
        for action in ('pack', 'restore'):
            with self.assertRaises(FileExistsError):
                self.perform(action)
        with self.assertRaises(ValueError):
            self.perform('restore', '--dest', self.dest)

    def test_restore_when_cabinet_absent(self):
        self.perform('pack')
        self.target.rename(self.target.with_name('synthetic-original'))
        self.perform('verify')
        self.perform('restore')
        self.assertEqual(self.target.read_bytes(), self.second)

    def test_batch_and_same_number_only(self):
        another = self.dest/'imp1.cab'
        self.write(another, self.first)
        paths = [str(x) for x in (self.target, another)]
        with redirect_stdout(io.StringIO()), patch.object(cd, 'DEFAULT', self.base.parent):
            cd.run(['pack', *paths])
            cd.run(['verify', *(p+'.delta' for p in paths)])
        self.assertLess(another.with_suffix('.cab.delta').stat().st_size, 200)
        with self.assertRaisesRegex(ValueError, 'matching base'):
            cd.run(['verify', str(self.sidecar), '--base', str(self.base.with_name('imp2.cab'))])

    def test_shift_inside_a_member(self):
        data = Random(6).randbytes(300_000)
        a = cabinet([[('model', data)]])
        for b in (cabinet([[('model', b'x'+data)]]), cabinet([[('model', data[241:])]])):
            stream = io.BytesIO()
            old, new = sha256(a).digest(), sha256(b).digest()
            cd.encode(stream, cd.Reference(a), b, old, new)
            self.assertLess(stream.tell(), 35000)
            stream.seek(0)
            cd.replay(stream, a, old, new)

    def test_multiple_file_ids_share_one_extent_in_each_folder(self):
        body = Random(31).randbytes(120400)
        tiny = [(f'copy-{i}', b'tiny') for i in range(25)]
        sibling = [('sibling-'+name, data) for name, data in tiny]
        rows = [*tiny, ('one', body), ('after', b'more'), ('two', body)]
        original = cabinet([rows, list(reversed(sibling))], deduplicate=True)
        changed = cabinet([[('extra', b'shift'), *rows], sibling], 8123, deduplicate=True)
        self.write(self.base, original)
        self.write(self.target, changed)
        self.perform('pack')
        self.perform('verify')
        self.perform('restore', '--dest', self.dest)
        self.assertLess(self.sidecar.stat().st_size, 2000)
        self.assertEqual((self.dest/'imp1.cab').read_bytes(), changed)

    def test_partial_overlap_and_gap_are_not_aliases(self):
        for offset in (3, 5):
            image = bytearray(cabinet([[('a', b'1234'), ('b', b'5678')]]))
            second = 44+16+2
            image[second+4:second+8] = pack('<I', offset)
            with self.assertRaisesRegex(ValueError, 'partial overlap'):
                cd.Reference(image)

    def test_identical_multiple_frames_and_different_bytes(self):
        data = Random(3).randbytes(cd.BATCH+78222)
        a = cabinet([[('same', data)]])
        for b in (a, cabinet([[('different', data)]]),
                  cabinet([[('new', Random(4).randbytes(cd.BATCH+67))]])):
            blob = io.BytesIO()
            old, new = sha256(a).digest(), sha256(b).digest()
            cd.encode(blob, cd.Reference(a), b, old, new)
            out = io.BytesIO()
            blob.seek(0)
            self.assertEqual(cd.replay(blob, a, old, new, out), (len(b), sha256(blob.getvalue()).hexdigest()))
            self.assertEqual(out.getvalue(), b)
            if a == b:
                self.assertLess(blob.tell(), 300)

    def test_sha_mismatch_on_either_input(self):
        for path in (self.base, self.target):
            saved = path.read_bytes()
            path.write_bytes(saved[:-1]+bytes([saved[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                self.perform('pack')
            self.assertFalse(self.sidecar.exists())
            path.write_bytes(saved)
        self.perform('pack')
        self.write(self.base, self.second)
        with self.assertRaisesRegex(ValueError, 'Wrong base'):
            self.perform('verify')

    def test_corruption_truncation_and_surplus(self):
        self.perform('pack')
        raw = self.sidecar.read_bytes()
        for invalid in (raw[:-1], raw+b'\0', raw[:100], raw[:-3]+b'bad',
                        raw[:5]+bytes([raw[5] ^ 8])+raw[6:]):
            self.sidecar.write_bytes(invalid)
            with self.assertRaises((ValueError, zlib.error)):
                self.perform('restore', '--dest', self.dest)
            self.assertEqual(list(self.dest.iterdir()), [])
        self.assertEqual(self.target.read_bytes(), self.second)

    def test_reconstructed_digest_independent_of_container_checksum(self):
        stream = io.BytesIO()
        old, new = sha256(self.first).digest(), sha256(b'not the target').digest()
        cd.encode(stream, cd.Reference(self.first), self.second, old, new)
        stream.seek(0)
        with self.assertRaisesRegex(ValueError, 'Restored SHA-256'):
            cd.replay(stream, self.first, old, new)

    def test_reject_unsupported_layout(self):
        broken = bytearray(self.second)
        broken[42] = 1
        self.write(self.target, broken)
        with self.assertRaisesRegex(ValueError, 'folder layout'):
            self.perform('pack')
        self.assertFalse(self.sidecar.exists())

    def test_scope_and_links(self):
        for path in (self.target.parent/'imp8.cab', self.target.parent/'imp*.cab',
                     self.target.parent/'..'/'setup'/'imp1.cab', self.target.parent.parent/'imp1.cab',
                     cd.DELIVERY/'other/setup/imp1.cab', self.target.parent/'imp1.cab:ads'):
            with self.assertRaises(ValueError):
                cd.path_of(path)
        real = Path.lstat
        def redirected(path):
            info = real(path)
            if path == self.target.parent:
                return type('Redirect', (), dict(st_file_attributes=cd.stat.FILE_ATTRIBUTE_REPARSE_POINT))
            return info
        with patch.object(Path, 'lstat', redirected), self.assertRaises(ValueError):
            self.perform('pack')
        (self.target.parent/'alias').hardlink_to(self.target)
        with self.assertRaises(ValueError):
            self.perform('pack')
        self.assertFalse(self.sidecar.exists())


if __name__ == '__main__':
    unittest.main()
