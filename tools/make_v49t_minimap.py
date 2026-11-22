"""v4.9t on the staged VCCC-Minimap UI.zip (or a zip passed in): your arrow's zoom layers (v4.9s) overlap, so it no
longer blinks out in estates. Refuses to run twice.

Seen in game: estates run their own speed zoom, so the camera distance keeps sliding while you drive, and v4.9s's
cross-fades left moments with no arrow at all. Now there are 9 layers in steps of 1.4x from free roam out to ~3500,
each with hard edges, and each one starts before the previous one ends. At any distance at least one copy is fully
drawn; in the small overlaps two copies (one ~1.4x the other) sit on top of each other and read as one arrow.

python -I tools/make_v49t_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_v49s_minimap as s  # noqa: E402

ENTRY = s.ENTRY
MARK = 'v4.9t'
FREE, BASE = s.FREE, s.BASE
STEP, FIRST, LAYERS, OVER = 1.4, 230.0, 9, 0.07   # first edge just past free roam (170); 7% overlap each side


def ranges():
    edges = [FIRST * STEP ** k for k in range(LAYERS - 1)]
    out = []
    for k in range(LAYERS):
        lo = 0 if k == 0 else round(edges[k - 1] * (1 - OVER))
        hi = 0 if k == LAYERS - 1 else round(edges[k] * (1 + OVER))
        mid = FREE if k == 0 else (edges[k - 1] * (edges[k] if k < LAYERS - 1 else edges[k - 1] * STEP)) ** 0.5
        out.append((lo, hi, mid))
    return out


RES_OLD = re.compile(r'( <!-- v4\.9s: your arrow layers by camera distance -->)((?:\s*<Resource key="vccc_you_range_\d" [^>]*/>)+)')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49t_minimap: already applied')
    if 'v4.9s' not in t:
        raise SystemExit('needs v4.9s first')
    rg = ranges()
    res = ''.join(f'\n        <Resource key="vccc_you_range_{i}" min_distance="{lo}" min_fade_distance="{lo + 1 if lo else 0}" '
                  f'max_distance="{hi}" max_fade_distance="0" />' for i, (lo, hi, _) in enumerate(rg))
    t, n = RES_OLD.subn(lambda m: f' <!-- {MARK}: your arrow layers by camera distance, overlapping -->' + res, t)
    if n != 1:
        raise SystemExit(f'v4.9s range block found {n} times')
    # the group: main arrow + vccc_you_far_1..4, all built from s.SYM_HEAD / s.SYM_REST
    a = t.index(s.SYM_HEAD)
    b = t.index('        <AndFilter>', a)        # keep the group's filter (it limits all this to your car)
    if b > t.index('</Group>', a):
        raise SystemExit('local arrow group has no filter')
    body = t[a:b]
    if body.count('<Symbolizer ') != 5 or body.count('vccc_you_far_') != 4:
        raise SystemExit('local arrow group is not the v4.9s layout')
    out = s.SYM_HEAD + f'            <VisibleRange resource_key="vccc_you_range_0"/> <!-- {MARK}: free-roam arrow -->\n' + s.SYM_REST
    for i, (lo, hi, mid) in enumerate(rg[1:], 1):
        out += (f'        <Symbolizer name="vccc_you_far_{i}" type="icon" sort_order="600"> <!-- v4.9s: bigger copy for distance ~{round(mid)} -->\n'
                f'            <TransformScale order="100" resource_key="vccc_player_size_4x4" />\n'
                f'            <TransformScale order="101" value="{BASE * round(mid) / FREE:.5f}" factor="1" />\n'
                f'            <VisibleRange resource_key="vccc_you_range_{i}"/>\n' + s.SYM_REST)
    t = t[:a] + out + t[b:]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: ' + ', '.join(f'[{lo}-{hi or "inf"}] x{mid / FREE:.1f}' for lo, hi, mid in rg))


if __name__ == '__main__':
    main()
