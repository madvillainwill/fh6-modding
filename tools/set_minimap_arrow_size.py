"""Player arrow size on the minimap (the installer's pick), baked into a minimap UI.zip. Value edits only.

  normal  friends / convoy 15.6, everyone else 6.24 (40%), friend glow 26.4: the committed sizes (1.2x the old ones)
  large   1.4x all three (test): easier to spot zoomed out in an estate, bigger in free roam too

The game only zooms the minimap out inside estates and sends no estate tag on players, so the size can't be switched
just for estates; this is one size for everywhere.

python -I tools/set_minimap_arrow_size.py <zip> normal|large        (--show prints the current one)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
KEYS = {'vccc_chev_size_friend': 15.6, 'vccc_chev_size_other': 6.24, 'vccc_glow_size_on': 26.4}   # 1.2x the old 13 / 10.4 / 22 (11-25); non-friends half size (map v15)
SIZES = {'normal': 1.0, 'large': 1.4}
VAL = re.compile(r'(<Resource key="(vccc_chev_size_friend|vccc_chev_size_other|vccc_glow_size_on)" value=")([\d.]+)(")')


def g(v):
    return f'{round(v, 3):g}'


def main():
    zpath = sys.argv[1]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(ENTRY)
    t = raw.decode('utf-8-sig')
    found = {m.group(2): float(m.group(3)) for m in VAL.finditer(t)}
    if set(found) != set(KEYS) or len(VAL.findall(t)) != 3:
        raise SystemExit('arrow size values not found once each')
    now = next((n for n, k in SIZES.items() if all(abs(found[key] - KEYS[key] * k) < 0.001 for key in KEYS)), 'custom')
    if '--show' in sys.argv:
        print(f'arrow size: {now}')
        return
    pick = (sys.argv[2] if len(sys.argv) > 2 else '').lower()
    if pick not in SIZES:
        raise SystemExit('pick normal or large')
    if now == pick:
        print(f'arrow size already {pick}')
        return
    t2 = VAL.sub(lambda m: m.group(1) + g(KEYS[m.group(2)] * SIZES[pick]) + m.group(4), t)
    bom = raw.startswith(b'\xef\xbb\xbf')
    mv.repack(zpath, zpath, {ENTRY: (b'\xef\xbb\xbf' if bom else b'') + t2.encode('utf-8')})
    print(f'arrow size {now} -> {pick}')


if __name__ == '__main__':
    main()
