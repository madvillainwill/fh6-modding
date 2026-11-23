"""Set the minimap road width inside a minimap UI.zip (the installer's "Road width" pick).

Road line widths on the map are in world metres, while the player arrows stay a fixed size on screen, so with the
close fixed zoom the stock 11.5 m roads (plus a 16 m soft shadow) read way too fat next to your arrow. This scales
every line/dot Size and CapSize in MapIncludeHudRoads.xml (the HUD minimap's roads; Eliminator and Hide & Seek HUDs
read it too) from the stock values:

  Stock     1.0   the game's widths
  Snug      0.75  a bit slimmer, crisp (no soft shadow: shadow = core width)
  Balanced  0.5   about the old Snake-era road-to-arrow look at the current zoom, crisp
  Thin      0.3   Google style: thin crisp roads, no soft shadow (shadow = core width)

Nothing goes under 1 m (hairlines shimmer). Values are always worked out from the stock list below, so picks can be
switched back and forth; a file with widths that match none of the picks is refused (somebody edited it by hand).
The zip is rebuilt with fzip_repack.py so everything else stays byte for byte.

python -I tools/set_minimap_roads.py mods/VCCC-Minimap/mediapc/UI.zip Thin
python -I tools/set_minimap_roads.py mods/VCCC-Minimap/mediapc/UI.zip --show
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudRoads.xml'
PICKS = {'Stock': (1.0, True), 'Snug': (0.75, False), 'Balanced': (0.5, False), 'Thin': (0.3, False)}   # factor, keep the soft shadow
FLOOR = 1.0
SIZE = re.compile(r'(<(Size|CapSize) value=")([^"]+)("\s*/>)')
GROUP = re.compile(r'<Group name="([^"]+)"')
SYM = re.compile(r'<Symbolizer type="([^"]+)"')


def read(zf):
    raw = zf.read(ENTRY)
    return raw.startswith(b'\xef\xbb\xbf'), raw.decode('utf-8-sig')


def slots(t):
    """Every Size/CapSize in order with its group and symbolizer type."""
    out = []
    group = sym = ''
    marks = sorted([(m.start(), 'g', m.group(1)) for m in GROUP.finditer(t)] +
                   [(m.start(), 's', m.group(1)) for m in SYM.finditer(t)] +
                   [(m.start(), 'v', m) for m in SIZE.finditer(t)], key=lambda x: x[0])
    for _, kind, x in marks:
        if kind == 'g':
            group = x
        elif kind == 's':
            sym = x
        else:
            out.append({'group': group, 'sym': sym, 'tag': x.group(2), 'value': float(x.group(3)), 'm': x})
    return out


# stock widths in document order (MapIncludeHudRoads.xml as the game ships it)
STOCK = [5, 5, 5, 16, 11.5, 11.5, 16, 11.5, 11.5, 16, 11.5, 11.5, 12, 12, 10, 10, 6, 6, 5, 11.5, 11.5, 16, 11.5, 11.5,
         4, 4, 4, 7, 5, 16, 30, 7, 5, 14, 20, 2]


def target(sl, pick):
    f, halo = PICKS[pick]
    vals = [max(FLOOR, s * f) if f != 1.0 else float(s) for s in STOCK]
    if not halo:
        # soft shadow (the *_fade_lr* pass) drops to the group's core width
        for i, s in enumerate(sl):
            if '_fade_lr' in s['sym']:
                core = [vals[j] for j, o in enumerate(sl) if o['group'] == s['group'] and j != i and o['tag'] == 'Size'
                        and '_fade_lr' not in o['sym'] and 'outline' not in o['sym']]
                if core:
                    vals[i] = min(core)
    return [round(v, 3) for v in vals]


def fmt(v):
    return f'{v:g}'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    show = '--show' in sys.argv[1:]
    zpath = args[0]
    zf = zipfile.ZipFile(zpath)
    bom, t = read(zf)
    zf.close()
    sl = slots(t)
    if len(sl) != len(STOCK):
        raise SystemExit(f'{ENTRY}: {len(sl)} widths, expected {len(STOCK)} (game update? recheck STOCK)')
    now = [s['value'] for s in sl]
    current = next((p for p in PICKS if all(abs(a - b) < 1e-3 for a, b in zip(now, target(sl, p)))), None)
    if show:
        print(f'road width: {current or "unknown (hand edited)"}')
        for s, v in zip(sl, now):
            print(f'  {s["group"]:<18} {s["sym"]:<34} {s["tag"]:<7} {fmt(v)}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit(f'pick one of: {", ".join(PICKS)}')
    if current is None:
        raise SystemExit('road widths match no pick (hand edited?); put the stock file back first')
    if current == pick:
        print(f'road width already {pick}')
        return
    want = target(sl, pick)
    parts, last = [], 0
    for s, v in zip(sl, want):
        m = s['m']
        parts.append(t[last:m.start(3)] + fmt(v))
        last = m.end(3)
    parts.append(t[last:])
    t2 = ''.join(parts)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudRoads.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t2.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fzip_repack.py')
    r = subprocess.run([sys.executable, '-I', tool, zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
    shutil.move(out, zpath)   # temp is often on C: and the repo on D:, so not os.replace
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'road width {current} -> {pick}')


if __name__ == '__main__':
    main()
