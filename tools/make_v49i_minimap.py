"""v4.9i on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

Estate zoom, second try. Our camera values are all constants and the view context is already unhooked (v4.9e), but
the estate / building HUD still hands the minimap something else to follow: ElementToTrack="prop_placement_camera"
(A_PropPlacementHud; the helicopter HUD does the same). Following a camera floating above the estate reads as the map
zooming way out. Both map views stop taking ElementToTrack from the host, so the minimap always follows my car with
our locked zoom. Trade-off: while placing props, the minimap stays on the car instead of the build camera.

python -I tools/make_v49i_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9i'
OLD = 'ElementToTrack="{Binding ElementToTrack, RelativeSource={RelativeSource FindAncestor, AncestorType={x:Type local:HUDAnnaControl}}}"'
NEW = 'Tag="always follow my car (v4.9i: the host\'s ElementToTrack is ignored)"'


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49i_minimap: already applied')
    if t.count(OLD) != 2:
        raise SystemExit(f'ElementToTrack binding found {t.count(OLD)} times, want 2 (map + edge arrows)')
    t = t.replace(OLD, NEW)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: both map views follow the car, ElementToTrack ignored')


if __name__ == '__main__':
    main()
