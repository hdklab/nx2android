# Unit tests of the game library (porter/library.py): no game files, toolchains or device.
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
os.environ.setdefault('NX2A_HOME', tempfile.mkdtemp(prefix='nx2a_test_home_'))

from porter import bundle, library             # noqa: E402
from porter.upstream import BuildError, PROG   # noqa: E402


class FakeAdb:
    exe, serial = '/bin/true', 'test'
    def __init__(self, outputs=()): self.outputs, self.calls = list(outputs), []
    def shell(self, script, **kw): self.calls.append(script); return self.outputs.pop(0) if self.outputs else ''
    def run(self, *a, **kw): self.calls.append(a); return ''


def pack(root):
    """A minimal valid data pack and APK, as bundle.make needs."""
    data = root / 'TestGame-data'; (data / 'RomFS' / 'sub').mkdir(parents=True); (data / 'mods').mkdir()
    (data / 'RomFS' / 'sub' / 'a.bin').write_bytes(b'romfs-a'); (data / 'mods' / 'main.nso').write_bytes(b'code')
    (data / 'env.txt').write_text('DM_LANG=en-US\n', encoding='utf-8')
    (data / 'nx2a-data.json').write_text(json.dumps(dict(title_id='0100000000AAAA00', name='Test Game', package='org.nx2a.test', version='v0', display='1.0.0')), encoding='utf-8')
    apk = root / 'TestGame.apk'; apk.write_bytes(b'PK\x03\x04 fake apk')
    return apk, data


class Scan(unittest.TestCase):
    def test_parses_dedupes_and_ignores_other_files(self):
        adb = FakeAdb(['100 ./A.nx2a\n300 ./C.nx2a\n5 ./notes.txt\n', '999 ./A.nx2a\n200 ./B.nx2a\n'])
        rows = library.scan(adb, ('/sdcard/Download/QuarkDownloads', '/sdcard/Download/QuarkCloudDrive'))
        self.assertEqual([r['name'] for r in rows], ['A.nx2a', 'B.nx2a', 'C.nx2a'])
        self.assertEqual((rows[0]['path'], rows[0]['bytes']), ('/sdcard/Download/QuarkDownloads/A.nx2a', 100))   # the first folder's copy wins
        self.assertEqual(rows[1]['path'], '/sdcard/Download/QuarkCloudDrive/B.nx2a')

    def test_empty(self):
        self.assertEqual(library.scan(FakeAdb(['', '']), ('/a', '/b')), [])


class Install(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='nx2a_library_')); self.apk, self.data = pack(self.root)
        self.cache = self.root / 'cache'
        self.nx = self.cache / 'TestGame.nx2a'; self.cache.mkdir(); bundle.make(self.apk, self.data, self.nx)
        self.mode = PROG.mode; PROG.mode = 'off'

    def tearDown(self):
        PROG.mode = self.mode; shutil.rmtree(self.root, ignore_errors=True)

    def test_installs_a_cached_one_file_port_and_removes_it(self):
        adb, seen = FakeAdb(), {}
        def fake_install(apk, data, *a, **kw):
            seen['apk'], seen['romfs'], seen['adb'] = apk.read_bytes(), (data / 'RomFS' / 'sub' / 'a.bin').read_bytes(), (a[0] if a else kw.get('exe'))
        with mock.patch('porter.library.install.install', side_effect=fake_install):
            library.install_item(adb, '/sdcard/Download/QuarkDownloads/TestGame.nx2a', self.cache)
        self.assertEqual(seen['apk'], self.apk.read_bytes())
        self.assertEqual(seen['romfs'], b'romfs-a')
        self.assertFalse(self.nx.exists())   # pulled/cached file removed after a successful install
        self.assertFalse(any(isinstance(c, tuple) and c and c[0] == 'pull' for c in adb.calls))   # the valid cache needed no pull

    def test_refuses_a_file_that_is_not_a_one_file_port(self):
        with self.assertRaises(BuildError): library.install_item(FakeAdb(), '/sdcard/Download/QuarkDownloads/x.apk', self.cache)


if __name__ == '__main__':
    unittest.main()
