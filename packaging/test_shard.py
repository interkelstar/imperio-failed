"""Use disposable data to check model publication, collisions and removal."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msi import MODELS, check_name, split
from shard import receipt, run


class Shards(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name)
        (self.app / 'src').mkdir()
        folder = self.app / MODELS
        folder.mkdir(parents=True)
        self.target = folder / 'example.gguf'
        self.marker = folder / 'example.gguf.owner'
        self.data = b'synthetic' * 33
        self.target.write_bytes(self.data)
        self.manifest = split(self.app, 100)
        self.assertEqual(len(self.manifest[self.target.name]['parts']), 3)
        self.target.unlink()

    def apply(self, operation):
        run(self.app, operation, self.manifest)

    def test_reserved_installer_names(self):
        for name in ('aux', 'CoN.txt', 'AUX.dll', 'LPT3', 'COM1', 'file.', 'end ', 'a:b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_name(name)
        for name in ('.local', 'support', 'auxfuncs.py', 'console.py'):
            check_name(name)

    def test_round_trip_and_repeated_install(self):
        self.apply('install')
        self.assertEqual(self.data, self.target.read_bytes())
        self.apply('install')
        self.apply('remove')
        self.assertFalse(list(self.target.parent.iterdir()))

    def lose_model(self):
        self.apply('install')
        # A repair gets fresh transport parts from the original media.
        self.assertEqual(self.manifest, split(self.app, 100))
        self.target.unlink()
        return self.marker.read_bytes()

    def test_repair_after_model_loss(self):
        self.lose_model()
        self.apply('install')
        self.assertEqual(self.target.read_bytes(), self.data)
        expected = receipt(self.target, self.manifest[self.target.name])
        self.assertEqual(self.marker.read_bytes(), expected.encode('ascii'))
        self.apply('remove')
        self.assertFalse(list(self.target.parent.iterdir()))

    def test_uninstall_after_model_loss(self):
        self.apply('install')
        self.target.unlink()
        self.apply('remove')
        self.assertFalse(list(self.target.parent.iterdir()))

    def test_incomplete_repair_keeps_receipt(self):
        original = self.lose_model()
        self.target.with_suffix('.gguf.imp-2').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.apply('install')
        self.assertEqual(self.marker.read_bytes(), original)
        self.assertFalse(self.target.exists())

    def test_foreign_receipt_survives_repair_and_removal(self):
        original = self.lose_model()
        signature, sha, size, number = original.splitlines()
        volume, inode = number.split(b':')
        for variant in (b'other', original+b'junk', original.replace(sha, b'0'*64),
                        original.replace(signature, b'Imperio GGUF 2'),
                        original.replace(b'\n'+size+b'\n', b'\n1\n'),
                        original.replace(number, str(int(volume)+1).encode()+b':'+inode),
                        original.replace(number, volume+b':0')):
            with self.subTest(variant=variant):
                self.marker.write_bytes(variant)
                with self.assertRaises(FileExistsError):
                    self.apply('install')
                self.apply('remove')
                self.assertEqual(self.marker.read_bytes(), variant)
                self.assertFalse(self.target.exists())

    def test_linked_receipt_survives_repair_and_removal(self):
        original = self.lose_model()
        alias = self.app / 'alias'
        alias.hardlink_to(self.marker)
        with self.assertRaises(FileExistsError):
            self.apply('install')
        self.apply('remove')
        self.assertEqual(self.marker.read_bytes(), original)
        self.assertEqual(alias.read_bytes(), original)

    def test_wrong_piece_is_not_published(self):
        self.target.with_suffix('.gguf.imp-2').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.apply('install')
        self.assertFalse(self.target.exists())
        self.assertEqual(len(list(self.target.parent.iterdir())), 3)

    def test_unowned_identical_file_is_never_claimed(self):
        self.target.write_bytes(self.data)
        with self.assertRaises(FileExistsError):
            self.apply('install')
        self.apply('remove')
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_same_size_edit_survives_removal(self):
        self.apply('install')
        self.target.write_bytes(b'X' * len(self.data))
        self.apply('remove')
        self.assertEqual(self.target.read_bytes(), b'X' * len(self.data))

    def test_identical_replacement_has_different_file_id(self):
        self.apply('install')
        replacement = self.target.with_suffix('.replacement')
        replacement.write_bytes(self.data)
        replacement.replace(self.target)
        self.apply('remove')
        self.assertEqual(self.target.read_bytes(), self.data)


if __name__ == '__main__':
    unittest.main()
