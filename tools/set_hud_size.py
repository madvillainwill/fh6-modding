"""Bake the game's User Interface Scale into our HUD pieces (the holders tools/make_hud_size.py added).

Every holder gets 66 / <pct>, so at any UI scale the minimap, radar, convoy list, XP popup, speedo, telemetry panel,
convoy pop-up and FPS line sit exactly where and as big as they do at 66%. The game's own pieces still follow the
setting. 66 writes 1 (the committed state).

python -I tools/set_hud_size.py <mod folder> <pct>     pct 50-100 (the number in the game's setting)
python -I tools/set_hud_size.py <mod folder> --show
"""
import os
import re
import sys

BASE = 66
FILES = ('A_Hud.xaml', 'A_Telemetry.xaml', 'A_NotificationLayer.xaml')
HOLD = re.compile(r'<ScaleTransform ScaleY="([\d.]+)" ScaleX="([\d.]+)"/>')


def fmt(v):
    return f'{round(v, 4):g}'


def files(mod):
    d = os.path.join(mod, 'mediapc', 'UI', 'Scenes', 'Anthem')
    return [os.path.join(d, f) for f in FILES if os.path.exists(os.path.join(d, f))]


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    mod, pick = sys.argv[1], sys.argv[2]
    found = []
    for p in files(mod):
        raw = open(p, 'rb').read()
        t = raw.decode('utf-8-sig')
        if HOLD.search(t):
            found.append((p, raw, t))
    if not found:
        print('no UI scale holders here: nothing to do')
        return
    if pick == '--show':
        vals = {m.group(1) for _, _, t in found for m in HOLD.finditer(t)}
        print('UI scale: ' + ', '.join(f'{BASE / float(v):.0f}%' for v in sorted(vals)))
        return
    try:
        pct = float(pick)
    except ValueError:
        raise SystemExit('UI scale must be a number (50-100)')
    if not 40 <= pct <= 120:
        raise SystemExit('UI scale out of range (50-100)')
    f = fmt(BASE / pct)
    for p, raw, t in found:
        t2 = HOLD.sub(f'<ScaleTransform ScaleY="{f}" ScaleX="{f}"/>', t)
        if t2 != t:
            open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.encode('utf-8'))
    print(f'UI scale {pick}%: holders at {f} in {len(found)} file(s)')


if __name__ == '__main__':
    main()
