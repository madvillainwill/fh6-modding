"""Brand on the minimap: the version tag next to ViBELiNK and the boot screen title.

The tag reads "v<VERSION> (build <n>)" in small upright terminal-style caps, sized to sit under the FPS line; the boot
screen reads "ViBELiNK v<VERSION>". <n> is the repo's commit count + 1 (the commit this lands in), or --build N.
The first run turns the old three-layer glitch version text into the terminal tag; later runs just update the text.

Refuses a zip that still carries a per-PC minimap angle bake (the installer's pick, e.g. Google 50 + faint art), so
that never gets committed: put it back with set_minimap_angle.py <zip> 75 first, or pass --any-angle. Same for the
road width pick (set_minimap_roads.py <zip> Stock) and the arrow style (set_minimap_arrows.py <mod> Standard).

python -I tools/set_brand.py [zip] [--build N] [--any-angle]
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
MARK = 'brand: terminal tag'


def tag_xaml(ind, text):
    return (f'<Grid VerticalAlignment="Bottom" Margin="7,0,0,1" RenderTransformOrigin="0,1"> <!-- {MARK} (tools/set_brand.py) -->\n'
            f'{ind}    <Grid.RenderTransform><SkewTransform AngleX="12"/></Grid.RenderTransform> <!-- undoes the tag\'s italic slant: upright like a terminal -->\n'
            f'{ind}    <StackPanel Orientation="Horizontal">\n'
            f'{ind}        <local:FZTextBlock x:Name="VCCC_BrandText" Text="{text}" FontFamily="Horizon_A" CapHeight="6.5" TrackingAdjust="0.06" Color="#B3FFFFFF" VerticalAlignment="Bottom" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
            f'{ind}    </StackPanel>\n'
            f'{ind}</Grid>')


def close_tag(t, start, tag):
    depth = 0
    for m in re.finditer(r'<' + tag + r'(?=[\s/>])[^>]*?(/?)>|</' + tag + r'>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def apply(t, ver, build):
    text = f'v{ver}, build {build}'   # navi v6: lowercase, under the name
    if MARK in t:
        t, n = re.subn(r'(x:Name="VCCC_BrandText" (?:Style="[^"]*" )?Text=")[^"]*(")', rf'\g<1>{text}\g<2>', t)
        assert n == 1, 'brand text'
    else:
        m = re.search(r'<Grid VerticalAlignment="Top" Height="18" Margin="5,0,0,0">\s*<local:FZTextBlock Text="v[0-9.]+"', t)
        if not m:
            raise SystemExit('old version text not found')
        s = m.start()
        ind = t[t.rindex('\n', 0, s) + 1:s]
        e = close_tag(t, s, 'Grid')
        t = t[:s] + tag_xaml(ind, text) + t[e:]
    t, n = re.subn(r'Text="(?:ViBELiNK|VIBELINK) [vV][0-9.]+"', f'Text="VIBELINK V{ver}"', t)
    assert n == 1, f'boot title {n}'
    return t, text


def main():
    args = [a for a in sys.argv[1:]]
    build = None
    if '--build' in args:
        i = args.index('--build')
        build = int(args[i + 1])
        del args[i:i + 2]
    any_angle = '--any-angle' in args
    args = [a for a in args if a != '--any-angle']
    zpath = args[0] if args else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    if not any_angle:
        zf = zipfile.ZipFile(zpath)
        h = zf.read(HUD).decode('utf-8-sig')
        prof = zf.read('MapProfiles/MapProfileBrioHud.xml').decode('utf-8-sig')
        zf.close()
        elev = re.findall(r'x:Key="A_Double_MiniMap_M(?:in|ax)Elevation">([0-9.]+)<', h)
        art = re.findall(r'sort_order="1"><Texture resource_key="background_textures_3"/><ColourPrimary r="\d+" g="\d+" b="\d+" a="(\d+)"', prof)
        if set(elev) != {'75'} or set(art) - {'255'}:
            raise SystemExit(f'{zpath} has a per-PC angle baked in (elevation {elev}, map art alpha {art}); '
                             'run set_minimap_angle.py <zip> 75 first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_roads.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode or not r.stdout.startswith('road width: Stock'):
            raise SystemExit(f'{zpath} has a per-PC road width baked in ({r.stdout.splitlines()[0] if r.stdout else r.stderr.strip()}); '
                             'run set_minimap_roads.py <zip> Stock first, or pass --any-angle')
        mod = os.path.dirname(os.path.dirname(os.path.abspath(zpath)))
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_arrows.py'), mod, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith(('arrows: Standard', 'arrows: n/a')):
            raise SystemExit(f'{zpath} has a per-PC arrow style baked in ({r.stdout.strip()}); '
                             'run set_minimap_arrows.py <mod folder> Standard first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_marker.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith(('marker: Chevron', 'marker: legacy')):
            raise SystemExit(f'{zpath} has a per-PC marker baked in ({r.stdout.strip()}); '
                             'run set_minimap_marker.py <zip> Chevron first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_layout.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith('layout: Standard'):
            raise SystemExit(f'{zpath} has a per-PC layout baked in ({r.stdout.strip()}); '
                             'run set_minimap_layout.py <zip> Standard first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_night.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith('night map: off'):
            raise SystemExit(f'{zpath} has the map at night switch baked on ({r.stdout.strip()}); '
                             'run set_minimap_night.py <zip> off first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_arrow_size.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith('arrow size: normal'):
            raise SystemExit(f'{zpath} has a per-PC arrow size baked in ({r.stdout.strip()}); '
                             'run set_minimap_arrow_size.py <zip> normal first, or pass --any-angle')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'set_minimap_compass.py'), zpath, '--show'], capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith('compass: off'):
            raise SystemExit(f'{zpath} has the compass baked on ({r.stdout.strip()}); '
                             'run set_minimap_compass.py <zip> off first, or pass --any-angle')
    ver = open(os.path.join(ROOT, 'VERSION')).read().strip()
    if build is None:
        build = int(subprocess.run(['git', '-C', ROOT, 'rev-list', '--count', 'HEAD'], capture_output=True, text=True).stdout.strip()) + 1
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out, text = apply(t.replace('\r\n', '\n'), ver, build)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'brand: {text}')


if __name__ == '__main__':
    main()
