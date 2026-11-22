"""v4.9v on the staged VCCC-Minimap UI.zip (or a zip passed in): free roam a touch closer and my HUD arrow bigger.
Refuses to run twice.

After v4.9u the free-roam view read a bit far out with a small arrow. Camera distance 170 -> 150 (zoom cap 242 -> 213,
same 1.42x rule), and the HUD chevron 26x18 -> 34x24 inside a 56 glow (same centre). The estate picture fade
(220-280) still sits well above free roam.

python -I tools/make_v49v_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9v'
REPL = [
    ('<System:Double x:Key="A_Double_MiniMap_MinDistance">170</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MinDistance">150</System:Double>'),
    ('<System:Double x:Key="A_Double_MiniMap_MaxDistance">170</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxDistance">150</System:Double>'),
    ('<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">242</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">213</System:Double>'),
    ('Margin="0,470,0,0" Width="44" Height="44" IsHitTestVisible="False">', 'Margin="0,464,0,0" Width="56" Height="56" IsHitTestVisible="False">'),
    ('<local:FZMaterial Preset="{Roundtangle CornerRadius=22}" Width="44" Height="44" Color="#14FFB000"/>',
     '<local:FZMaterial Preset="{Roundtangle CornerRadius=28}" Width="56" Height="56" Color="#14FFB000"/>'),
    ('<local:FZMaterial Preset="{Roundtangle CornerRadius=16}" Width="32" Height="32" Color="#1CFFB000"/>',
     '<local:FZMaterial Preset="{Roundtangle CornerRadius=20}" Width="40" Height="40" Color="#1CFFB000"/>'),
    ('<Grid Width="26" Height="18" HorizontalAlignment="Center" VerticalAlignment="Center">',
     f'<Grid Width="34" Height="24" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- {MARK}: bigger -->'),
    ('<Path Data="M0,18 L13,0 L13,12 Z" Fill="#FFFFC233"/>', '<Path Data="M0,24 L17,0 L17,16 Z" Fill="#FFFFC233"/>'),
    ('<Path Data="M13,0 L26,18 L13,12 Z" Fill="#FFDB9600"/>', '<Path Data="M17,0 L34,24 L17,16 Z" Fill="#FFDB9600"/>'),
    ('<Path Data="M0,18 L13,0 L26,18 L13,12 Z" Stroke="#B3000000" StrokeThickness="1.2" StrokeLineJoin="Round"/>',
     '<Path Data="M0,24 L17,0 L34,24 L17,16 Z" Stroke="#B3000000" StrokeThickness="1.4" StrokeLineJoin="Round"/>'),
]


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49v_minimap: already applied')
    for a, b in REPL:
        if t.count(a) != 1:
            raise SystemExit(f'found {t.count(a)} times: {a[:70]}')
        t = t.replace(a, b)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: camera 150 (cap 213), HUD arrow 34x24 in a 56 glow')


if __name__ == '__main__':
    main()
