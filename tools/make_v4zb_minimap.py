"""v4.9zb on the staged VCCC-Minimap UI.zip (or a zip passed in): the minimap's player file goes back to the game's
own (vanilla MapIncludeHudVehicles.xml from media/UI.zip). The only change on top: the vanilla arrow for your car is
see-through, since the HUD draws yours (v4.9u). Refuses to run twice.

Vanilla shows other players steadily inside estates (user's screenshots, 2026-11-22); ours, with its rewritten player
rules, kept dropping them. So the rules go back to vanilla word for word and other players draw as the game's own dots.
Frame, chips, compass, zoom and every other map file stay ours.

python -I tools/make_v4zb_minimap.py [zip] [--stock <game media UI.zip>]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'v4.9zb'
LOCAL_OLD = b'''            <AtlasPos resource_key="pos_local_player" />
            <Texture resource_key="atlas_texture" />
            <animation event="hide" animation="ghost" />'''
LOCAL_NEW = b'''            <AtlasPos resource_key="pos_local_player" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="0" /> <!-- v4.9zb: see-through, the HUD draws my arrow -->
            <animation event="hide" animation="ghost" />'''


def main():
    args = sys.argv[1:]
    stock = None
    if '--stock' in args:
        stock = args[args.index('--stock') + 1]
        del args[args.index('--stock'):args.index('--stock') + 2]
    if stock is None:
        import game_path
        stock = game_path.media('UI.zip')
    zpath = args[0] if args else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        cur = z.read(ENTRY)
    if MARK.encode() in cur:
        sys.exit('make_v4zb_minimap: already applied')
    with zipfile.ZipFile(stock) as z:
        veh = z.read(ENTRY)
    lo = veh.replace(b'\r\n', b'\n')
    if lo.count(LOCAL_OLD) != 1:
        raise SystemExit(f'vanilla local arrow block found {lo.count(LOCAL_OLD)} times')
    crlf = b'\r\n' in veh
    veh = lo.replace(LOCAL_OLD, LOCAL_NEW)
    if crlf:
        veh = veh.replace(b'\n', b'\r\n')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write(veh)
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: vanilla player file, your vanilla arrow see-through')


if __name__ == '__main__':
    main()
