"""v4.9e on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

- Pause / world map: random players (not friends, not convoy) are mint green now instead of light grey. Friends and
  convoy stay violet. Colour values only, the groups and filters don't change. Minimap untouched.
- Idle screen (SIGNAL RECALIBRATING): each screen plays 1.25x faster. Only the bits inside a screen get squeezed
  (on, dip, cursor blink, the ten segments, fade out), the start times stay put, so the schedule between screens is
  the same 19:31 loop. The GPS / COMMS dropouts and the red OFFLINE pulse on every other screen get squeezed the same
  way, so they still line up with the shorter screen.
- Estates: the map no longer listens to the game's map view context (ViewContextDataSource on the map and the
  edge-arrow layer). That's what zoomed the map way out in estates; VCCC-Minimap-EstateTest proved it in game, so
  it's in the regular build now and the test variant is retired.
- The N that orbits the compass ring moves up with the ring (tools/make_radar.py RING_BOTTOM): the FPS counter sits
  under the ring now (tools/make_convoy_toast.py).

After a rebuild run this after make_v49d_minimap.py. set_minimap_roads / set_minimap_arrows still find every line
they read.

python -I tools/make_v49e_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_radar as mr  # noqa: E402  (where the compass ring sits)

P = 'MapProfiles/MapIncludes/'
ANNA = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9e'
SPEED = 1.25            # idle screens play this much faster
MINT = (120, 255, 200, 255)
IDLE_STYLES = (['VCCC_Style_Recal', 'VCCC_Style_RecalCursor'] + [f'VCCC_Style_RecalSeg{i}' for i in range(10)]
               + ['VCCC_Style_SigOnline', 'VCCC_Style_SigOnlineComms', 'VCCC_Style_SigOffline', 'VCCC_Style_SigDrop'])

MAIN_EDITS = [
    ('<Resource Key="vccc_pm_grey" r="200" g="204" b="210" a="230" /> <!-- v4.9c: randoms light grey -->',
     f'<Resource Key="vccc_pm_mint" r="{MINT[0]}" g="{MINT[1]}" b="{MINT[2]}" a="{MINT[3]}" /> <!-- {MARK}: randoms mint green -->', 1),
    ('<DefaultValue resource_key="vccc_pm_grey" />', '<DefaultValue resource_key="vccc_pm_mint" />', 1),
    ('<!-- friends and convoy violet, everyone else light grey -->', '<!-- friends and convoy violet, everyone else mint -->', 1),
    ('violet or light grey -->', 'violet or mint -->', 2),
]

VCD = 'ViewContextDataSource="{Binding MapViewContextDataSource}"/>'
VCD_NEW = f'/> <!-- {MARK}: no game view context, so estates keep our zoom -->'


def cs(kt):
    m = re.fullmatch(r'0:(\d+):(\d\d)\.(\d\d)', kt)
    if not m:
        raise SystemExit(f'{ANNA}: odd KeyTime {kt}')
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))


def kt(c):
    return f'0:{c // 6000}:{c % 6000 // 100:02d}.{c % 100:02d}'


def style_span(t, key):
    if t.count(f'<Style x:Key="{key}"') != 1:
        raise SystemExit(f'{ANNA}: style {key} found {t.count(chr(34) + key + chr(34))} times')
    s = t.index(f'<Style x:Key="{key}"')
    return s, t.index('</Style>', s) + len('</Style>')


def idle_faster(t):
    """Squeeze every key inside an idle screen towards that screen's start; 0 and the loop end stay."""
    s, e = style_span(t, 'VCCC_Style_Recal')
    keys = re.findall(r'KeyTime="([^"]+)" Value="([\d.]+)"', t[s:e])
    starts, prev = [], None
    for k, v in keys:
        if v == '1' and prev == '0':
            starts.append(cs(k))
        prev = v
    period = cs(keys[-1][0])
    if len(starts) != 16 or period != 117100:
        raise SystemExit(f'{ANNA}: idle schedule looks different ({len(starts)} screens, loop {kt(period)})')
    total = 0
    for key in IDLE_STYLES:
        s, e = style_span(t, key)
        blk = t[s:e]
        old = [cs(k) for k in re.findall(r'KeyTime="([^"]+)"', blk)]

        def move(c):
            if c in (0, period):
                return c
            st = max((x for x in starts if x <= c), default=None)
            if st is None or c - st >= 400:
                raise SystemExit(f'{key}: key {kt(c)} is not inside an idle screen')
            return st + round((c - st) / SPEED)

        new = [move(c) for c in old]
        for a, b, x, y in zip(old, old[1:], new, new[1:]):
            if (b > a and y <= x) or (b == a and y != x):
                raise SystemExit(f'{key}: keys {kt(a)} / {kt(b)} would collapse')
        blk = re.sub(r'KeyTime="([^"]+)"', lambda m: f'KeyTime="{kt(move(cs(m.group(1))))}"', blk)
        t = t[:s] + blk + t[e:]
        total += len(old)
    s, _ = style_span(t, 'VCCC_Style_Recal')
    s = t.rindex('\n', 0, s) + 1
    t = t[:s] + f'            <!-- {MARK}: every idle screen plays {SPEED:g}x faster, the gaps between them stay -->\n' + t[s:]
    for old, new in (('<!-- online pieces step aside on every other idle screen, for 1.6 s -->',
                      '<!-- online pieces step aside on every other idle screen, for 1.28 s -->'),
                     ('<!-- OFFLINE (red) on every other idle screen: one slow pulse, 1.6 s -->',
                      '<!-- OFFLINE (red) on every other idle screen: one slow pulse, 1.28 s -->')):
        if t.count(old) != 1:
            raise SystemExit(f'{ANNA}: comment "{old[:40]}" not found')
        t = t.replace(old, new)
    return t, total


def ring(t):
    """The orbiting N's box sits exactly on the compass ring, which moved up."""
    m = re.findall(r'x:Name="UserControl"\s+HorizontalAlignment="Left"\s+VerticalAlignment="Bottom"\s+Margin="([\d.]+),0,0,([\d.]+)"', t)
    if len(m) != 1:
        raise SystemExit(f'{ANNA}: root margin not found')
    left, bottom = mr.RING_LEFT - float(m[0][0]), mr.RING_BOTTOM - float(m[0][1])
    pat = r'(<Grid Width="160\.7" Height="160\.7" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")([\d.]+),0,0,([\d.]+)(" IsHitTestVisible="False" ZPanel\.ZIndex="7">)'
    if len(re.findall(pat, t)) != 1:
        raise SystemExit(f'{ANNA}: N ring box not found')
    t = re.sub(pat, lambda g: f'{g.group(1)}{left:g},0,0,{bottom:g}{g.group(4)} <!-- {MARK}: up with the ring, FPS lives under it -->', t)
    return t, (left, bottom)


def load(zf, names, f):
    name = names[f.lower()]
    raw = zf.read(name)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    return name, bom, nl, t.replace('\r\n', '\n')


def apply(t, edits, f):
    for old, new, n in edits:
        if t.count(old) != n:
            raise SystemExit(f'{f}: "{old.strip()[:70]}" found {t.count(old)} times, want {n}')
        t = t.replace(old, new)
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    tmp = tempfile.mkdtemp()
    args, notes = [], []
    for f in (ANNA, P + 'MapIncludeMainVehicles.xml'):
        name, bom, nl, t = load(zf, names, f)
        if MARK in t:
            sys.exit(f'make_v49e_minimap: already applied ({f})')
        if f == ANNA:
            t, n = idle_faster(t)
            notes.append(f'{n} idle keys squeezed')
            if t.count(VCD) != 2:
                raise SystemExit(f'{f}: view context binding found {t.count(VCD)} times, want 2 (map + edge arrows)')
            t = t.replace(VCD, VCD_NEW)
            t, (l, b) = ring(t)
            notes.append(f'N ring box at {l:g},{b:g}')
        else:
            t = apply(t, MAIN_EDITS, f)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        out = os.path.join(tmp, os.path.basename(f))
        open(out, 'wb').write(data)
        args.append(f'{name}={out}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {len(args)} files updated in {zpath}; ' + '; '.join(notes))


if __name__ == '__main__':
    main()
