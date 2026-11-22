"""v4.9y on the staged VCCC-Minimap UI.zip (or a zip passed in): friends/convoy and everyone else 2x bigger on the
minimap. Value edit only (their second scale step). Refuses to run twice.

In estates the game zooms out and tilts the view, and map icons are world-sized flat shapes, so other players shrank
to thin slivers that dropped out whenever they turned edge-on. Twice the size keeps them readable there; in free roam
they're bigger too. tools/set_minimap_arrows.py knows the new values (both arrow styles).

python -I tools/make_v49y_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'v4.9y'
# (old, new) second scale steps, Standard arrows: everyone else, friends / convoy
REPL = [('<TransformScale order="101" value="0.155834"', '<TransformScale order="101" value="0.311668"'),
        ('<TransformScale order="101" value="0.204531"', '<TransformScale order="101" value="0.409062"')]


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t or '0.311668' in t:
        sys.exit('make_v49y_minimap: already applied')
    for a, b in REPL:
        if t.count(a) != 1:
            raise SystemExit(f'{a} found {t.count(a)} times (arrows must be Standard)')
        t = t.replace(a, b)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: friends and everyone else 2x on the minimap')


if __name__ == '__main__':
    main()
