"""Atmosphere without the glare: stock bloom and stock lens flares, everything else kept.

Run after tools/make_atmospheremax.py / make_atmospheremax_lite.py. For both
VCCC-Atmosphere (mods\\AtmosphereMax) and VCCC-Atmosphere-Lite:
- every bloom line in tracks\\DefaultTrackSettings.xml goes back to the game's own value
  (the original ran bloom at ~2.4x with 2-3x heavier weights: the washed-out glow), and so do
  LensFlareIntensity / CockpitLensFlareIntensity (original 1.0 / 0.9, stock 0.4);
- lensflare\\LensFlares.xml is dropped, so the game's flares are back (the original pushed
  flare brightness ~2x and anamorphic streaks up to 4.7x: the solar-flare look).
God rays (lightRays enabled=0) and lens flares (intensity 0) are switched off entirely.
Grass, fog, rain, dust and the rest stay as they are.

python -I tools/make_atmosphere_calm.py ["E:\\XBOX\\Forza Horizon 6\\Content"]
"""
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = sys.argv[1] if len(sys.argv) > 1 else game_path.content()
TS = os.path.join('media', 'tracks', 'DefaultTrackSettings.xml')
LF = os.path.join('media', 'lensflare', 'LensFlares.xml')
TAG = re.compile(r'^\s*<((?:[Cc]ockpit)?(?:[Bb]loom\w*|LensFlareIntensity))\b')   # bloom + overall flare strength


def read(p):
    raw = open(p, 'rb').read()
    return raw.startswith(b'\xef\xbb\xbf'), raw.decode('utf-8-sig')


def main():
    # the game copy is AtmosphereMax's own file while it's installed: prefer the vanilla backup
    van = os.path.join(ROOT, 'backups', 'vanilla', TS)
    _, stock = read(van if os.path.exists(van) else os.path.join(GAME, TS))
    stock_lines = [l for l in stock.split('\n') if TAG.match(l)]
    for mod in ('AtmosphereMax', 'AtmosphereMax-Lite'):
        p = os.path.join(ROOT, 'mods', mod, TS)
        bom, t = read(p)
        lines = t.split('\n')
        mine = [i for i, l in enumerate(lines) if TAG.match(l)]
        if len(mine) != len(stock_lines) or any(TAG.match(lines[i]).group(1) != TAG.match(s).group(1) for i, s in zip(mine, stock_lines)):
            raise SystemExit(f'{mod}: bloom lines don\'t line up with the stock file')
        changed = 0
        for i, s in zip(mine, stock_lines):
            if lines[i] != s:
                lines[i] = s
                changed += 1
        t = '\n'.join(lines)
        # no god rays, no lens flares at all. I'm driving, not shooting a music video
        t, n1 = re.subn(r'(<lightRays>\s*<color [^>]*/>\s*<params [^>]*?)enabled="1"', r'\1enabled="0"', t)
        t, n2 = re.subn(r'(<(?:Cockpit)?LensFlareIntensity value=")[0-9.]+(")', r'\g<1>0.000000\2', t)
        if n2 != 2 or n1 > 1 or 'enabled="1"' in t[t.find('<lightRays>'):t.find('</lightRays>')]:
            raise SystemExit(f'{mod}: light rays / flare lines not found as expected ({n1}, {n2})')
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
        lf = os.path.join(ROOT, 'mods', mod, LF)
        gone = os.path.exists(lf)
        if gone:
            os.remove(lf)
            try:
                os.rmdir(os.path.dirname(lf))
            except OSError:
                pass
        print(f'{mod}: {changed} bloom / flare-strength line(s) back to stock; lens flares {"dropped" if gone else "already stock"}')


if __name__ == '__main__':
    main()
