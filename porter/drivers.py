# The Vulkan drivers a port can pack (--vulkan-driver): one folder per driver under devtools/drivers (<name>/ with a lib*.so and its release's meta.json), and the
# Android phones each is for (devices.tsv: phone<TAB>GPU<TAB>driver<TAB>note). `porter drivers` lists them, and the Port tab offers them by phone instead of a path.
import json, sys
from dataclasses import dataclass, field
from pathlib import Path

META = 'meta.json'
DEVICES = 'devices.tsv'


def folder(configured=''):
    """The drivers folder: the `drivers` setting, else this checkout's devtools/drivers, else tools/drivers, else the bundle's own drivers/ (packaging/build_bundle.py copies them there)"""
    if configured: return Path(configured).expanduser()
    repo = Path(__file__).resolve().parent.parent
    app = Path(sys.executable).resolve().parent   # a PyInstaller bundle's folder (…/nx2android), which carries drivers/
    for d in (repo / 'devtools' / 'drivers', repo / 'tools' / 'drivers', app / 'drivers', app / 'tools' / 'drivers'):
        if d.is_dir(): return d
    return repo / 'devtools' / 'drivers'


@dataclass(frozen=True)
class Driver:
    name: str                 # the folder's name: turnip-a8xx
    folder: Path
    library: Path             # the .so

    title: str                # meta.json's name without "Mesa ": Turnip v27.0.0-20261206-A8xx
    meta: dict = field(default_factory=dict, compare=False)
    phones: tuple = ()        # the devices.tsv rows (phone, GPU, driver, note) naming this driver

    def label(self, phone=None):
        """The Port tab's line: the driver and the phones it is for (phone: only that phone's line, '' when it is not listed)"""
        models = [p[0] for p in self.phones if not phone or phone == p[0]]
        if phone: return self.title + (f' — {phone}' if models else '')
        return self.title + (f' — {", ".join(models)}' if models else '')

    def as_dict(self):
        return {'name': self.name, 'folder': str(self.folder), 'library': str(self.library), 'title': self.title,
                'driver_version': str(self.meta.get('driverVersion', '')), 'phones': [{'phone': p[0], 'gpu': p[1], 'note': p[3]} for p in self.phones]}


def _library(d):
    """The driver's meta.json and library: the libraryName file, else the folder's one .so"""
    try: meta = json.loads((d / META).read_text(encoding='utf-8'))
    except (OSError, ValueError): meta = {}
    lib = meta.get('libraryName') or ''
    if lib and (d / lib).is_file(): return meta, d / lib
    so = sorted(d.glob('*.so'))
    return meta, (so[0] if so else None)


def _phones(root):
    """devices.tsv's rows: (phone, GPU, driver, note); blank lines, comments and rows without a phone, GPU or driver are skipped"""
    try: text = (Path(root) / DEVICES).read_text(encoding='utf-8')
    except OSError: return []
    rows = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith('#'): continue
        f = [x.strip() for x in ln.split('\t')]
        if len(f) >= 3 and all(f[:3]): rows.append((f[0], f[1], f[2], f[3] if len(f) > 3 else ''))
    return rows


def scan(root=None):
    """The drivers in root (default: folder()): each folder holding a library, with the phones devices.tsv gives it"""
    root = Path(root) if root else folder()
    if not root.is_dir(): return []
    phones = _phones(root)
    out = []
    for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith('.')):
        meta, lib = _library(d)
        if not lib: continue
        title = str(meta.get('name') or d.name)
        out.append(Driver(d.name, d, lib, title[5:] if title.startswith('Mesa ') else title, meta, tuple(p for p in phones if p[2] == d.name)))
    return out


def library(value, configured=''):
    """The library --vulkan-driver names: a .so path, a driver's name (turnip-a8xx), or a driver's folder. A value that is none of them is returned as
    given, so the caller reports it (porter/pipeline.py: not a .so library, nor a driver)"""
    v = Path(value).expanduser()
    if v.suffix == '.so': return v
    for d in ((v,) if v.is_dir() else (folder(configured) / v.name,)):
        if d.is_dir():
            lib = _library(d)[1]
            if lib: return lib
    return v
