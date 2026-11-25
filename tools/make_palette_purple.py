"""Palette: white and purple only. Every violet and hot-pink accent we added becomes purple #9B30FF, and the lighter
violet / pink tints become the matching white-to-purple mix, so fades stay fades. Alpha stays as it was.

Covers the navi screen (minimap zip), the notification layer, the themes (telemetry, convoy, pop-up, menu logo, kit
parts, theme accents), the skill score and the speedos. Leaves alone: the game's own data colours (car class, rarity,
season...), and the map content picked on purpose (amber own marker / route, cyan friends, white others).

Run on the committed files (minimap zip first restored from HEAD), then set_brand.py. Refuses twice.
python -I tools/make_palette_purple.py
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

PURPLE = (0x9B, 0x30, 0xFF)


def mix(t):
    """t = 0 white .. 1 purple."""
    t = max(0.0, min(1.0, t))
    return ''.join(f'{round(255 + (c - 255) * t):02X}' for c in PURPLE)


# old accent -> new (purple, or the white-to-purple mix at the same lightness)
MAP = {
    'C9A6FF': mix(1), 'A66BFF': mix(1), 'B892FF': mix(1), 'FF2BD6': mix(1), 'FF0088': mix(1),
    'E2D3FF': mix((255 - 0xD3) / (255 - 0xA6)), 'CDB3FF': mix((255 - 0xB3) / (255 - 0xA6)),
    'FF8AEA': mix((255 - 0x8A) / (255 - 0x2B)),
}
HEX = re.compile(r'#([0-9A-Fa-f]{2})?(' + '|'.join(MAP) + r')\b', re.I)
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
OTHERS = ['VCCC-SkillHUD', 'VCCC-Speedo', 'VCCC-Speedo-Neon', 'VCCC-Speedo-Minimal']
LOOSE_MINIMAP = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_NotificationLayer.xaml')
MARK = 'vibeLiNK palette: white + purple'


def swap(t):
    return HEX.sub(lambda m: '#' + (m.group(1) or '') + MAP[m.group(2).upper()], t)


def files():
    out = [LOOSE_MINIMAP]
    for mod in THEMES + OTHERS:
        base = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI')
        for dp, _, fn in os.walk(base):
            out += [os.path.join(dp, f) for f in fn if f.endswith('.xaml')]
    return [p for p in out if os.path.exists(p)]


def main():
    zpath = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        hud = z.read(mv.HUD).decode('utf-8-sig')
    if MARK in hud:
        raise SystemExit('already applied')
    n = 0
    for p in files():
        raw = open(p, 'rb').read()
        t = raw.decode('utf-8-sig')
        t2 = swap(t)
        if t2 != t:
            n += len(HEX.findall(t))
            open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.encode('utf-8'))
            print('loose:', os.path.relpath(p, ROOT), len(HEX.findall(t)))

    def edit(t):
        k = len(HEX.findall(t))
        t = swap(t)
        nl = '\r\n' if '\r\n' in t else '\n'
        i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
        print('minimap HUDAnnaControl:', k)
        return t[:i] + nl + f'        <!-- {MARK} (tools/make_palette_purple.py) -->' + t[i:]
    with zipfile.ZipFile(zpath) as z:
        data = mv.edit(z, mv.HUD, edit)
    mv.repack(zpath, zpath + '.new', {mv.HUD: data})
    os.replace(zpath + '.new', zpath)
    print('map:', MAP)


if __name__ == '__main__':
    main()
