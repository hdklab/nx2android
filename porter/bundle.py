# The one-file port: <App>.nx2a holds the APK, the data pack and a manifest in one stored ZIP, so a port is copied, kept and handed over as one file
#   <App>.apk                 the app (the NATIVE host)
#   <App>-data/...            the data pack (porter/datapack.py), unchanged
#   nx2a-port.json            what the file is: the names above, the game, the package, the version, the pack's file and byte counts
# `porter install <App>.nx2a` unpacks it beside the file, installs the port and removes the unpacked copy (porter/cli.py). The APK is the installed app and
# the data pack has to be in the app's files folder, which a single APK cannot carry: Android's package installer reads a ZIP with 32-bit offsets and refuses
# an APK of more than 4 GB (libziparchive), while a port's data pack is several GB (Fire Emblem Engage: 13.6 GB).
import contextlib, json, shutil, tempfile, time, zipfile
from pathlib import Path, PurePosixPath

from porter.upstream import BuildError

MANIFEST = 'nx2a-port.json'
SUFFIX = '.nx2a'
PACK_MANIFEST = 'nx2a-data.json'   # porter/datapack.py MANIFEST (not imported: datapack imports upstream, and this module stays a leaf)


def read_manifest(p):
    """The manifest of a one-file port, or None when p is not one."""
    try:
        with zipfile.ZipFile(p) as z:
            m = json.loads(z.read(MANIFEST).decode('utf-8'))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return None
    return m if isinstance(m, dict) and m.get('apk') and m.get('data') else None


def is_bundle(p): return read_manifest(p) is not None


def _files(data):
    return sorted(p for p in Path(data).rglob('*') if p.is_file())


def make(apk, data, out=None, progress=None):
    """Write the one-file port to out (default: <out of the port>/<App>.nx2a, computed by the caller). apk: the APK file; data: the data pack folder.
    progress: (done, total) in bytes. Returns the manifest. A .partial file is built first, so an interrupted write never leaves a file that reads as a port."""
    apk, data = Path(apk), Path(data)
    if not apk.is_file(): raise BuildError(f'no APK: {apk}')
    try: pack = json.loads((data / PACK_MANIFEST).read_text(encoding='utf-8'))
    except (OSError, ValueError): raise BuildError(f'not a data pack (no {PACK_MANIFEST}): {data}')
    out = Path(out) if out else data.with_name(apk.stem + SUFFIX)
    out.parent.mkdir(parents=True, exist_ok=True)
    files = _files(data)
    total = apk.stat().st_size + sum(p.stat().st_size for p in files)
    tmp = out.with_name(out.name + '.partial'); tmp.unlink(missing_ok=True)
    done = 0
    try:
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as z:
            z.write(apk, apk.name); done += apk.stat().st_size
            if progress: progress(done, total)
            for p in files:
                z.write(p, f'{data.name}/{p.relative_to(data).as_posix()}')
                done += p.stat().st_size
                if progress: progress(done, total)
            man = dict(title_id=pack.get('title_id'), name=pack.get('name'), package=pack.get('package'), version=pack.get('version'),
                       display=pack.get('display'), language=pack.get('language'), apk=apk.name, data=data.name,
                       files=len(files), bytes=sum(p.stat().st_size for p in files), apk_bytes=apk.stat().st_size, made=time.strftime('%Y-%m-%d %H:%M:%S'))
            z.writestr(MANIFEST, json.dumps(man, indent=2))
    except BaseException:
        tmp.unlink(missing_ok=True); raise
    tmp.replace(out)
    return man


def _safe(name):
    p = PurePosixPath(name.replace('\\', '/'))
    if p.is_absolute() or '..' in p.parts or not p.parts: raise BuildError(f'{name}: a one-file port holds no path outside its folder')
    return p


def extract(bundle, dest, progress=None):
    """Unpack bundle into dest (created). Returns (the APK, the data pack folder). Members are checked: a hand-made file cannot write outside dest."""
    bundle, dest = Path(bundle), Path(dest)
    if read_manifest(bundle) is None: raise BuildError(f'not a one-file port (no {MANIFEST}): {bundle}')
    dest.mkdir(parents=True, exist_ok=True)
    apk = data = None
    with zipfile.ZipFile(bundle) as z:
        infos = z.infolist()
        total = sum(i.file_size for i in infos if i.filename != MANIFEST)
        done = 0
        for i in infos:
            if i.is_dir() or i.filename == MANIFEST: continue
            p = _safe(i.filename); target = dest.joinpath(*p.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as src, open(target, 'wb') as dst: shutil.copyfileobj(src, dst, 1 << 20)
            done += i.file_size
            if progress: progress(done, total)
    man = read_manifest(bundle)
    apk, data = dest / man['apk'], dest / man['data']
    if not apk.is_file(): raise BuildError(f'the one-file port has no {man["apk"]}: {bundle}')
    if not (data / PACK_MANIFEST).is_file(): raise BuildError(f'the one-file port has no {man["data"]}/{PACK_MANIFEST}: {bundle}')
    return apk, data


@contextlib.contextmanager
def unpack(bundle, progress=None):
    """Unpack bundle into a temporary folder beside it, for porter install (a pack of several GB is not extracted again into the system's temp folder):
    yields (the APK, the data pack) and removes the folder at the end. Refuses when the volume has no room for the unpacked copy."""
    bundle = Path(bundle).resolve()
    man = read_manifest(bundle)
    if man is None: raise BuildError(f'not a one-file port (no {MANIFEST}): {bundle}')
    need = man.get('bytes', 0) + man.get('apk_bytes', 0)
    free = shutil.disk_usage(bundle.parent).free
    if need and free < need: raise BuildError(f'{bundle.name} needs {need / 2**30:.1f} GB unpacked beside it ({bundle.parent}: {free / 2**30:.1f} GB free)')
    tmp = Path(tempfile.mkdtemp(prefix=f'.{bundle.stem}.', suffix='.unpack', dir=bundle.parent))
    try:
        apk, data = extract(bundle, tmp, progress)
        yield apk, data
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
