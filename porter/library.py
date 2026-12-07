# The game library: the one-file ports (.nx2a) a player downloaded on the phone, usually with the Quark app (its downloads land in
# /sdcard/Download/QuarkDownloads or QuarkCloudDrive). The PC lists them and installs one: the file is pulled, unpacked beside the cache and
# passed to porter/install.py, which writes the app and the data over adb. The phone's own apps cannot do that step themselves: Android keeps
# every app out of another app's Android/data, All files access or not.
import shlex
from pathlib import Path

from porter import bundle, install
from porter.adb import AdbError
from porter.upstream import BuildError, PROG

EXT = '.nx2a'
FOLDERS = ('/sdcard/Download/QuarkDownloads', '/sdcard/Download/QuarkCloudDrive', '/sdcard/Download')


def scan(adb, folders=FOLDERS):
    """The .nx2a files directly in the folders that exist: [{'name', 'path', 'bytes'}], one row per name (the first folder's copy wins)."""
    found, seen = [], set()
    for folder in folders:
        folder = folder.rstrip('/') or '/'
        q = shlex.quote(folder)
        # toybox on Android 11+ has find -printf; Android 10 falls back to stat (porter/adb.py remote_sizes does the same)
        out = adb.shell(f"[ -d {q} ] || exit 0; cd {q} && if find /dev/null -printf '' 2>/dev/null; then find . -maxdepth 1 -type f -name '*{EXT}' -printf '%s %p\\n' 2>/dev/null; "
                        f"else find . -maxdepth 1 -type f -name '*{EXT}' -exec stat -c '%s %n' {{}} + 2>/dev/null; fi; true", check=False)
        for ln in out.splitlines():
            size, _, rel = ln.partition(' ')
            rel = rel[2:] if rel.startswith('./') else rel
            name = rel.rsplit('/', 1)[-1]
            if not size.isdigit() or not rel.endswith(EXT) or not name or name in seen: continue
            seen.add(name); found.append({'name': name, 'path': f'{folder}/{rel}', 'bytes': int(size)})
    return sorted(found, key=lambda r: r['name'].lower())


def install_item(adb, remote, cache, *, device=None, replace_signer=False, romfs_at=None, romfs_push=False):
    """Pull remote (a .nx2a on the device) into cache, unpack it and install it. The pulled file is removed after a successful install; the source
    stays on the phone, so a reinstall pulls it again. cache must be on the same volume as the unpacked copy (bundle.unpack puts it beside the file)."""
    remote = str(remote).rstrip('/'); name = remote.rsplit('/', 1)[-1]
    if not name.endswith(EXT): raise BuildError(f'not a one-file port ({EXT}): {remote}')
    cache = Path(cache); cache.mkdir(parents=True, exist_ok=True); local = cache / name
    try: remote_size = int(adb.shell(f'stat -c %s {shlex.quote(remote)} 2>/dev/null; true').strip() or 0)
    except (ValueError, AdbError): remote_size = 0
    if not (local.is_file() and bundle.is_bundle(local) and (not remote_size or local.stat().st_size == remote_size)):
        PROG.stage('pull', step=f'pulling {name} from the device')
        try: adb.run('pull', remote, local, timeout=6 * 3600)
        except AdbError as e: raise BuildError(f'cannot pull {remote}: {e}') from e
        PROG.end(f'{local.stat().st_size / 2**30:.1f} GB')
    man = bundle.read_manifest(local)
    if man is None: raise BuildError(f'not a one-file port (no {bundle.MANIFEST}): {local}')
    PROG.stage('unpack', step=f'unpacking {name}', done=0, total=man.get('bytes', 0) + man.get('apk_bytes', 0), unit='B')
    ok = False
    try:
        with bundle.unpack(local, progress=lambda d, t: PROG.set(done=d, total=t, unit='B')) as (apk, data):
            install.install(apk, data, adb.exe, device or adb.serial, replace_signer=replace_signer, romfs_at=romfs_at, romfs_push=romfs_push)
        ok = True
    finally:
        if ok: local.unlink(missing_ok=True)
