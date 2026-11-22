"""v4.9za on the staged VCCC-Minimap UI.zip (or a zip passed in): other players' arrows ignore the game's hide/show
signals. Refuses to run twice.

Inside estates the game seems to send other players a 'hide' signal, and the arrows' hide -> fade_out reaction parked
them at alpha 0 until a 'show' came (brief pop-ins). Stock's pause-map player group has no hide/show reaction at all;
this does the same for vehicle_player_remote_plain (every symbolizer's event="hide"/"show" lines go; the link-skill
reactions stay). Players who actually leave the map still vanish, just instantly instead of a 0.3 s fade.

python -I tools/make_v4a0_minimap.py [zip]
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
MARK = 'v4.9za'
HEAD = '<Group name="vehicle_player_remote_plain">'
ANIM = re.compile(r'[ \t]*<animation event="(?:hide|show)" animation="[^"]+" />\r?\n')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v4a0_minimap: already applied')
    if t.count(HEAD) != 1:
        raise SystemExit(f'group found {t.count(HEAD)} times')
    a = t.index(HEAD)
    b = t.index('</Group>', a)
    g, n = ANIM.subn('', t[a:b])
    if n < 2:
        raise SystemExit(f'only {n} hide/show lines found')
    g = g.replace(HEAD, HEAD + f' <!-- {MARK}: no hide/show reactions (estates sent hide and parked players at alpha 0) -->', 1)
    t = t[:a] + g + t[b:]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: removed {n} hide/show reactions from other players\' arrows')


if __name__ == '__main__':
    main()
