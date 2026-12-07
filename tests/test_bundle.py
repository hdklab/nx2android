# Unit tests of the one-file port (porter/bundle.py): no game files, toolchains or device.
import json, os, shutil, sys, tempfile, unittest, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
os.environ.setdefault('NX2A_HOME', tempfile.mkdtemp(prefix='nx2a_test_home_'))

from porter import bundle                     # noqa: E402
from porter.upstream import BuildError        # noqa: E402


class OneFilePort(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='nx2a_bundle_'))
        self.data = self.root / 'TestGame-data'
        (self.data / 'RomFS' / 'sub').mkdir(parents=True)
        (self.data / 'mods').mkdir()
        (self.data / 'RomFS' / 'sub' / 'a.bin').write_bytes(b'romfs-a')
        (self.data / 'mods' / 'main.nso').write_bytes(b'code')
        (self.data / 'env.txt').write_text('DM_LANG=en-US\n', encoding='utf-8')
        (self.data / 'nx2a-data.json').write_text(json.dumps(dict(title_id='0100000000AAAA00', name='Test Game', package='org.nx2a.test',
                                                                    version='v0', display='1.0.0', language='en-US', files=3, bytes=11)), encoding='utf-8')
        self.apk = self.root / 'TestGame.apk'
        self.apk.write_bytes(b'PK\x03\x04 fake apk')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_make_and_read(self):
        out = self.root / 'TestGame.nx2a'
        man = bundle.make(self.apk, self.data, out)
        self.assertTrue(bundle.is_bundle(out))
        self.assertEqual((man['apk'], man['data'], man['package']), ('TestGame.apk', 'TestGame-data', 'org.nx2a.test'))
        files = [p for p in self.data.rglob('*') if p.is_file()]
        self.assertEqual(man['files'], len(files))
        self.assertEqual(man['bytes'], sum(p.stat().st_size for p in files))
        with zipfile.ZipFile(out) as z:
            names = set(z.namelist())
        self.assertIn('TestGame.apk', names)
        self.assertIn('TestGame-data/RomFS/sub/a.bin', names)
        self.assertIn('TestGame-data/mods/main.nso', names)
        self.assertIn(bundle.MANIFEST, names)

    def test_extract_round_trips(self):
        out = self.root / 'TestGame.nx2a'
        bundle.make(self.apk, self.data, out)
        dest = self.root / 'unpacked'
        apk, data = bundle.extract(out, dest)
        self.assertEqual(apk.read_bytes(), self.apk.read_bytes())
        self.assertEqual((data / 'RomFS' / 'sub' / 'a.bin').read_bytes(), b'romfs-a')
        self.assertEqual((data / 'mods' / 'main.nso').read_bytes(), b'code')

    def test_unpack_removes_its_temporary_folder(self):
        out = self.root / 'TestGame.nx2a'
        bundle.make(self.apk, self.data, out)
        with bundle.unpack(out) as (apk, data):
            self.assertTrue(apk.is_file())
            tmp = data.parent
            self.assertEqual(tmp.parent.resolve(), self.root.resolve())
        self.assertFalse(tmp.exists())

    def test_a_plain_file_is_not_a_port(self):
        p = self.root / 'not-a-port.nx2a'
        p.write_bytes(b'hello')
        self.assertFalse(bundle.is_bundle(p))
        self.assertIsNone(bundle.read_manifest(p))
        with self.assertRaises(BuildError):
            bundle.extract(p, self.root / 'out')

    def test_members_cannot_escape_the_destination(self):
        out = self.root / 'evil.nx2a'
        with zipfile.ZipFile(out, 'w') as z:
            z.writestr(bundle.MANIFEST, json.dumps({'apk': 'TestGame.apk', 'data': 'TestGame-data'}))
            z.writestr('../escape.bin', b'x')
            z.writestr('TestGame.apk', b'apk')
        with self.assertRaises(BuildError):
            bundle.extract(out, self.root / 'out')
        self.assertFalse((self.root / 'escape.bin').exists())

    def test_install_reads_a_one_file_port(self):
        from types import SimpleNamespace
        from unittest import mock
        from porter import cli, install, toolchain
        out = self.root / 'TestGame.nx2a'
        bundle.make(self.apk, self.data, out)
        seen = {}
        def fake(apk, data, *a, **kw):
            seen['apk'], seen['romfs'] = apk.read_bytes(), (data / 'RomFS' / 'sub' / 'a.bin').read_bytes()
        args = SimpleNamespace(data=str(out), apk=None, device='', replace_signer=False, romfs_at=None, romfs_push=False, progress='off')
        with mock.patch.object(toolchain, 'find_adb', return_value='/bin/true'), mock.patch.object(install, 'install', side_effect=fake):
            cli.cmd_install(args)
        self.assertEqual(seen['apk'], self.apk.read_bytes())
        self.assertEqual(seen['romfs'], b'romfs-a')

    def test_bundle_command(self):
        from types import SimpleNamespace
        from porter import cli
        out = self.root / 'cli.nx2a'
        args = SimpleNamespace(apk=str(self.apk), data=str(self.data), out=str(out), progress='off')
        self.assertEqual(cli.cmd_bundle(args), 0)
        self.assertTrue(bundle.is_bundle(out))

    def test_make_refuses_a_folder_that_is_not_a_data_pack(self):
        empty = self.root / 'empty'; empty.mkdir()
        with self.assertRaises(BuildError):
            bundle.make(self.apk, empty, self.root / 'x.nx2a')


if __name__ == '__main__':
    unittest.main()
