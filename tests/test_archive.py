"""Small in-memory fixtures for the installer's ZIP selection rules."""
import hashlib
import io
import json
import stat
import unittest
import zipfile
from unittest.mock import patch

import M2PortKit as kit


class ArchiveTests(unittest.TestCase):
    def inspect(self, path='example', size=3, link=False, extra=False):
        prefix = 'outer/folder/'
        manifest = json.dumps({'files': [[path, size]]}).encode()
        hashes = {'data/manifest.json': hashlib.sha256(manifest).hexdigest(),
                  kit.ENGINE: 'fixture'}
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z:
            z.writestr(prefix + kit.ENGINE, b'fixture')
            z.writestr(prefix + 'data/manifest.json', manifest)
            z.writestr(prefix + 'unrelated.txt', b'ignore')
            entry = zipfile.ZipInfo(prefix + 'data/' + path)
            if link:
                entry.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(entry, b'abc')
            if extra:
                z.writestr(kit.ENGINE, b'other')
        with zipfile.ZipFile(stream) as z, patch.object(kit, 'HASH', hashes):
            return kit.inspect_zip(z)

    def test_nested_zip_selects_only_required_files(self):
        items, prefix = self.inspect()
        self.assertEqual(prefix, 'outer/folder/')
        self.assertEqual({e.filename[len(prefix):] for e in items},
                         {kit.ENGINE, 'data/manifest.json', 'data/example'})

    def test_rejects_wrong_size(self):
        with self.assertRaisesRegex(ValueError, 'wrong size'):
            self.inspect(size=40)

    def test_rejects_ambiguous_root(self):
        with self.assertRaisesRegex(ValueError, 'Choose one ZIP'):
            self.inspect(extra=True)

    def test_rejects_unsafe_paths_and_links(self):
        for path, link in [('../outside', False), ('example', True), ('a//b', False)]:
            with self.subTest(path=path, link=link), self.assertRaisesRegex(ValueError, 'Invalid file'):
                self.inspect(path=path, link=link)
