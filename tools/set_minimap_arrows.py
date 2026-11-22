"""Set the minimap arrow style inside the VCCC-Minimap mod folder (the installer's "Arrows" pick).

  Standard  today's look: chunky shaded chevron (squat, fat arms, notch at the back), current sizes, solid colours
  Snake     the Tuesday-night look (build 712f019): flat chevron fading white -> silver at the arms (the game tints it,
            so friends get a violet gradient), Tuesday sizes (x1.3235 on every player's second scale step), and every
            chevron a bit see-through so a convoy in a line reads as one snake and you can slide in

Colour rules stay: you amber, friends and convoy bright violet, everyone else light grey (no dot under it any more). The arrow sprite is
shared by every player icon (and the pause map), so all of them change together.

Edits: MapIncludeHudVehicles.xml inside mediapc/UI.zip (six TransformScale values, four alphas; repacked with
fzip_repack.py so everything else stays byte for byte) and the two loose ForteMapIconSheet.swatchbin files (rebuilt
with make_car_arrow.py's drawing + splice, which reproduce the committed Standard sheets byte for byte).

python -I tools/set_minimap_arrows.py mods/VCCC-Minimap Snake
python -I tools/set_minimap_arrows.py mods/VCCC-Minimap --show
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'

# (Standard, Snake): second-step scales, in the order they sit in the file
SCALES = [('0.18326', '0.24255'),      # you
          ('0.377778', '0.5'),         # drivatars
          ('0.256605', '0.339625'),    # dot under everyone else's arrow (colour none now)
          ('0.311668', '0.4125'),      # everyone else (2x since v4.9y)
          ('0.255664', '0.338379'),    # friend rim (colour none)
          ('0.409062', '0.541406')]    # friends / convoy (2x since v4.9y)
# alpha edits: (regex with the alpha as group 2, Standard, Snake)
ALPHAS = [(r'(<Resource Key="vccc_col_pink" r="201" g="166" b="255" a=")(\d+)(")', '255', '200'),
          (r'(<Resource Key="vccc_col_violet" r="166" g="107" b="255" a=")(\d+)(")', '255', '200'),
          (r'(<Resource Key="vccc_col_grey" r="\d+" g="\d+" b="\d+" a=")(\d+)(")', '230', '190'),   # light grey, mint since v4.9w
          (r'(<Resource Key="vccc_col_smoke" r="0" g="0" b="0" a=")(\d+)(")', '150', '125'),
          (r'(<ColourPrimary r="255" g="176" b="0" a=")(\d+)(" /> <!-- you: amber -->)', '0', '0')]   # see-through since v4.9u (the HUD draws my arrow)
PICKS = {'Standard': 0, 'Snake': 1}
FAR = re.compile(r'(<Symbolizer name="vccc_you_far_\d+"[^>]*> <!-- v4\.9s: bigger copy for distance ~(\d+) -->\s*'
                 r'<TransformScale order="100"[^>]*/>\s*<TransformScale order="101" value=")[^"]+')
SHAPE = {'Standard': 'chevron_fold', 'Snake': 'chevron'}


def state(t):
    vals = re.findall(r'<TransformScale order="101" value="([^"]+)"', t)
    al = []
    for pat, *_ in ALPHAS:
        m = re.findall(pat, t)
        if not m or len({x[1] for x in m}) != 1:   # your arrow has a copy per zoom layer (v4.9s): all must agree
            raise SystemExit(f'{ENTRY}: arrow colour line found {len(m)} times or differing ({pat[:40]}...)')
        al.append(m[0][1])
    for pick, i in PICKS.items():
        want = [s[i] for s in SCALES]
        # the six scales must appear in this order among the order=101 steps
        it = iter(vals)
        if all(any(v == w for v in it) for w in want) and al == [a[1 + i] for a in ALPHAS]:
            return pick
    return None


# the sheets each style produces from today's stock map icon sheets (cell size -> sha256); a match skips the slow redraw
KNOWN = {'Standard': {128: '3fb158e62844eb491481dacd9fecd02a4d27c466ea52bdbe7bcaf220a35d0aad',
                      256: '7c51522546b6d29e7548188444aeafe0fdea5926b089fff57f6c226c8629d8d0'},
         'Snake': {128: '3d63ecc0a7ea74e5585d124b305bbd1bf4ce9ebbf463a63047ec72c47c6fa052',
                   256: 'cc6bd4d4921de56f8408cf4a4135c00b9b6afff2043e2f8a530dbbde2a94f03f'}}
REL = {128: os.path.join('mediapc', 'UI', 'Textures', 'data_bound', 'Horizon_Map', 'icons', 'MapIcons', 'ForteMapIconSheet.swatchbin'),
       256: os.path.join('mediapc', 'UI', 'Textures', 'HiRes', 'data_bound', 'Horizon_Map', 'icons', 'MapIcons', 'ForteMapIconSheet.swatchbin')}


def sprites_ok(mod, pick):
    import hashlib
    for size, h in KNOWN[pick].items():
        p = os.path.join(mod, REL[size])
        if not os.path.exists(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != h:
            return False
    return True


def sprites(mod, pick):
    if sprites_ok(mod, pick):
        return 0
    import make_car_arrow as m
    drawer = {'chevron_fold': m.draw_chevron_fold, 'chevron_bold': m.draw_chevron_bold, 'chevron3d': m.draw_chevron3d, 'chevron': m.draw_chevron}[SHAPE[pick]]
    changed = 0
    for zpath, rel, size in m.SHEETS:
        stock = zipfile.ZipFile(zpath).read(m.ENTRY)
        stock = stock[:140] + b''.join(m.bc7.grey_block(stock[i:i + 16]) for i in range(140, len(stock), 16))
        data, _ = m.splice(stock, drawer(size), size)
        dst = os.path.join(mod, rel)
        if not os.path.exists(dst) or open(dst, 'rb').read() != data:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
            changed += 1
    return changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    mod = args[0]
    zpath = os.path.join(mod, 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if 'vccc_col_violet' not in t:      # vanilla player file (v4.9zb): no arrow styles to switch
        print('arrows: n/a (vanilla player file)')
        return
    cur = state(t)
    if '--show' in sys.argv:
        print(f'arrows: {cur or "unknown (hand edited)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit(f'pick one of: {", ".join(PICKS)}')
    if cur is None:
        raise SystemExit('arrow values match no pick (hand edited?)')
    n = sprites(mod, pick)
    if cur == pick:
        print(f'arrows already {pick}' + (f' (sprite fixed: {n} file(s))' if n else ''))
        return
    i, j = PICKS[cur], PICKS[pick]
    for s in SCALES:
        a = f'<TransformScale order="101" value="{s[i]}"'
        if t.count(a) != 1:
            raise SystemExit(f'scale {s[i]} found {t.count(a)} times')
        t = t.replace(a, f'<TransformScale order="101" value="{s[j]}"')
    for pat, *vals in ALPHAS:
        t = re.sub(pat, lambda m_: m_.group(1) + vals[j] + m_.group(3), t)
    # the bigger zoomed-out copies of your arrow (v4.9s) follow your arrow's size
    t = FAR.sub(lambda m_: m_.group(1) + f'{float(SCALES[0][j]) * int(m_.group(2)) / 170:.5f}', t)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'arrows {cur} -> {pick} ({n} sprite file(s))')


if __name__ == '__main__':
    main()
