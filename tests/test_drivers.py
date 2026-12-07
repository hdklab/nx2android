import json, tempfile, unittest
from pathlib import Path

from porter import drivers


def make(root, name='turnip-x', meta=None, phones=''):
    d = Path(root) / name; d.mkdir(parents=True)
    (d / 'libvulkan_freedreno.so').write_bytes(b'\x7fELF')
    (d / 'meta.json').write_text(json.dumps(meta if meta is not None else
        {'name': 'Mesa Turnip v9', 'libraryName': 'libvulkan_freedreno.so', 'driverVersion': 'Vulkan 1.4.368'}), encoding='utf-8')
    if phones: (Path(root) / 'devices.tsv').write_text(phones, encoding='utf-8')
    return d


class DriversTest(unittest.TestCase):
    def test_scan_reads_a_folder_with_its_phones(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, phones='# phone\tGPU\tdriver\tnote\niQOO 13\tAdreno 830\tturnip-x\ttested\n\nnot a row\n')
            rows = drivers.scan(t)
        self.assertEqual(len(rows), 1); d = rows[0]
        self.assertEqual((d.name, d.title), ('turnip-x', 'Turnip v9'))
        self.assertEqual(d.phones, (('iQOO 13', 'Adreno 830', 'turnip-x', 'tested'),))
        self.assertEqual(d.label(), 'Turnip v9 — iQOO 13')
        self.assertEqual(d.as_dict()['phones'][0], {'phone': 'iQOO 13', 'gpu': 'Adreno 830', 'note': 'tested'})

    def test_a_phone_belongs_to_the_driver_its_row_names(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, 'one'); make(t, 'two', phones='iQOO 13\tAdreno 830\ttwo\n')
            rows = {d.name: d for d in drivers.scan(t)}
        self.assertEqual(rows['one'].phones, ())
        self.assertEqual([p[0] for p in rows['two'].phones], ['iQOO 13'])
        self.assertEqual(rows['one'].label(), 'Turnip v9')
        self.assertEqual(rows['one'].label('iQOO 13'), 'Turnip v9')

    def test_a_folder_with_a_note_and_no_driver_row_keeps_the_note(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, phones='iQOO 13\tAdreno 830\tturnip-x\n')
            rows = drivers.scan(t)
        self.assertEqual(rows[0].phones, (('iQOO 13', 'Adreno 830', 'turnip-x', ''),))

    def test_scan_skips_a_folder_without_a_library(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'notes').mkdir(); (Path(t) / 'notes' / 'meta.json').write_text('{}', encoding='utf-8')
            self.assertEqual(drivers.scan(t), [])
            self.assertEqual(drivers.scan(Path(t) / 'nope'), [])

    def test_library_takes_a_name_a_folder_or_a_so(self):
        with tempfile.TemporaryDirectory() as t:
            d = make(t)
            envc = {'configured': t}
            self.assertEqual(drivers.library('turnip-x', t), d / 'libvulkan_freedreno.so')
            self.assertEqual(drivers.library(str(d), t), d / 'libvulkan_freedreno.so')
            so = d / 'libvulkan_freedreno.so'
            self.assertEqual(drivers.library(str(so), t), so)
            self.assertEqual(drivers.library('other', t), Path('other'))

    def test_the_meta_name_loses_its_mesa_prefix_only(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, name='p', meta={'name': 'Turnip v1', 'libraryName': 'libvulkan_freedreno.so'})
            self.assertEqual(drivers.scan(t)[0].title, 'Turnip v1')

    def test_folder_prefers_the_setting(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(drivers.folder(t), Path(t))
