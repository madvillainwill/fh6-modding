"""v4.2 on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

- Zoom stays put: the distance was already fixed (170 near and far), but the game's own speed zoom still opened the
  view up to A_Double_MiniMap_MaxiumProjectionSize (614, left over from the speed-zoom builds) and came back in when
  you slowed down. That cap goes to 242 (the standing-still view at 170: 184 -> 262 in builds 23-29, same ratio), the
  speed thresholds go out of reach (999 / 1000 m/s), so nothing blends any more.
- Tag sparks stay inside the map: they rise ~35% less (41 -> 27) and their box is clipped to the strip between the
  map's top edge and the bottom of the tag.

python -I tools/make_navi_v42.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'navi v4.2'
PROJ = 242
RISE = 0.65


def sub1(pat, rep, t, what):
    t, n = re.subn(pat, rep, t)
    if n != 1:
        raise SystemExit(f'{what}: {n}')
    return t


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v42: already applied')
    t = sub1(r'(<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">)614(</System:Double>)',
             rf'\g<1>{PROJ}\g<2> <!-- {MARK}: zoom-out cap = the standing-still view, so speed can\'t open it up -->', t, 'projection cap')
    t = sub1(r'(<System:Double x:Key="A_Double_MiniMap_MinSpeed">)29\.06(</System:Double>)', rf'\g<1>999\g<2> <!-- {MARK}: out of reach -->', t, 'min speed')
    t = sub1(r'(<System:Double x:Key="A_Double_MiniMap_MaxSpeed">)35\.76(</System:Double>)', rf'\g<1>1000\g<2> <!-- {MARK}: out of reach -->', t, 'max speed')
    # sparks: shorter rise
    def rise(m):
        s = m.group(0)
        def scale(a):
            return re.sub(r'Value="(-?[\d.]+)"', lambda v: f'Value="{float(v.group(1)) * RISE:g}"', a.group(0))
        return re.sub(r'TranslateTransform\.Y\)">.*?</DoubleAnimationUsingKeyFrames>', scale, s, flags=re.S)
    t, n = re.subn(r'<Style x:Key="VCCC_Style_Spark\d+".*?</Style>', rise, t, flags=re.S)
    if n != 18:
        raise SystemExit(f'spark styles: {n}')
    # sparks: clipped between the map top (10 above the tag's box) and the tag bottom
    t = sub1(r'(<!-- VCCC 29: the rising sparks are back -->\s*<Grid Width="190") Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">',
             rf'\g<1> Height="30" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,-10,0,0" ClipToBounds="True"> <!-- {MARK}: sparks stay inside the map -->',
             t, 'spark box')
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'))
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v4.2 applied: zoom locked, sparks inside the map')


if __name__ == '__main__':
    main()
