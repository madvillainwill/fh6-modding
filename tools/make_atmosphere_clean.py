"""Atmosphere, cleaned up: bloom off, and the extra fog layers back to stock. Run after tools/make_atmosphere_calm.py.

For both VCCC-Atmosphere (mods\\AtmosphereMax) and VCCC-Atmosphere-Lite, in tracks\\DefaultTrackSettings.xml:
- Bloom off (the user wants no bloom at all): bloomEnable / cockpitBloomEnable 0, bloomScale / cockpitBloomScale 0,
  bloomPersist / cockpitBloomPersist 0, bloomWeights 0. The same seven lines the original "Bloom Off" add-on changed.
  RosySunsets' TimeOfDay still carries a time-of-day bloom curve; with the track bloom switched off it has nothing
  to scale.
- Fog: the seven extra fog layers (Settings1-7) and the patchy fog (64 identical patches stacked at the map origin)
  go back to the game's own blocks, which have them switched off. They are the prime suspect for a hard horizontal
  edge halfway down the screen. The main fog layer (Settings0: denser near/far/height fog) keeps the mod's look.

python -I tools/make_atmosphere_clean.py ["E:\\XBOX\\Forza Horizon 6\\Content"]
"""
import os
import re
import sys
import xml.dom.minidom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = sys.argv[1] if len(sys.argv) > 1 else game_path.content()
TS = os.path.join('media', 'tracks', 'DefaultTrackSettings.xml')
BLOOM_OFF = [
    (r'<bloomEnable value="[^"]*"/>', '<bloomEnable value="0"/>'),
    (r'<bloomScale value="[^"]*"/>', '<bloomScale value="0.000000"/>'),
    (r'<bloomPersist value="[^"]*"/>(\s*<!-- Bloom_LargeBlurCutoff -->)', r'<bloomPersist value="0.000000"/>\1'),
    (r'<bloomWeights x="[^"]*" y="[^"]*" z="[^"]*" w="[^"]*"/>', '<bloomWeights x="0.000000" y="0.000000" z="0.000000" w="0.000000"/>'),
    (r'<cockpitBloomEnable value="[^"]*"/>', '<cockpitBloomEnable value="0"/>'),
    (r'<cockpitBloomScale value="[^"]*"/>', '<cockpitBloomScale value="0.000000"/>'),
    (r'<cockpitBloomPersist value="[^"]*"/>', '<cockpitBloomPersist value="0.000000"/>'),
]
FOG_BLOCKS = [rf'<Settings{i}>.*?</Settings{i}>' for i in range(1, 8)] + [r'<PatchyFog\b.*?</PatchyFog>']


def read(p):
    raw = open(p, 'rb').read()
    return raw.startswith(b'\xef\xbb\xbf'), raw.decode('utf-8-sig')


def main():
    # stock copy: the vanilla backup while an Atmosphere is installed, else the game's own file
    van = os.path.join(ROOT, 'backups', 'vanilla', TS)
    _, stock = read(van if os.path.exists(van) else os.path.join(GAME, TS))
    for mod in ('AtmosphereMax', 'AtmosphereMax-Lite'):
        p = os.path.join(ROOT, 'mods', mod, TS)
        bom, t = read(p)
        for pat, new in BLOOM_OFF:
            t, n = re.subn(pat, new, t)
            if n != 1:
                raise SystemExit(f'{mod}: bloom line {pat[:30]} found {n}')
        for pat in FOG_BLOCKS:
            sm = re.findall(pat, stock, re.S)
            mm = list(re.finditer(pat, t, re.S))
            if len(sm) != 1 or len(mm) != 1:
                raise SystemExit(f'{mod}: fog block {pat[:20]} stock {len(sm)} / mod {len(mm)}')
            t = t[:mm[0].start()] + sm[0] + t[mm[0].end():]
        data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
        xml.dom.minidom.parseString(data)
        open(p, 'wb').write(data)
        print(f'{mod}: bloom off, fog layers 1-7 + patchy fog back to stock')


if __name__ == '__main__':
    main()
