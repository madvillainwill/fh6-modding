"""v4.9w on the staged VCCC-Minimap UI.zip (or a zip passed in): everyone who isn't a friend or in your convoy is mint
green on the minimap, same as on the pause map (vccc_pm_mint 120,255,200). Value edit only. Refuses to run twice.

python -I tools/make_v49w_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'v4.9w'
OLD = re.compile(r'<Resource Key="vccc_col_grey" r="200" g="204" b="210" a="(\d+)" /> <!-- everyone else: light grey -->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49w_minimap: already applied')
    t, n = OLD.subn(lambda m: f'<Resource Key="vccc_col_grey" r="120" g="255" b="200" a="{m.group(1)}" /> '
                              f'<!-- everyone else: mint, like the pause map ({MARK}) -->', t)
    if n != 1:
        raise SystemExit(f'grey colour line found {n} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: other players mint on the minimap')


if __name__ == '__main__':
    main()
