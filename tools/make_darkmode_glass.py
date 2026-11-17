"""Builds mods/VCCC-DarkMode-Glass: DarkMode-Silver with the picture tiles turned into dark glass.

Dim / Silver lay a plain black layer over the bright tile art (pause menu: world map, convoy, festival pass,
featured live tiles, sync & exit; garage / upgrade tile screens). Here that layer becomes the same frosted glass
DarkMode's text tiles use (GlassRoundtangle, medium blur, black tint), a little darker, so every tile on the pause
screen reads as one family of dark glass. Square tiles get square glass. Selected tile: slightly lighter, as before.
Same files and colours as Silver otherwise (monochrome).

Only the Preset and Color of our own layer styles change; the glass preset is the game's own (DarkMode already uses
it on every text tile), no Saturation or other effects. Rerun after tools/make_darkmode_silver.py.

python -I tools/make_darkmode_glass.py [--tint 8C] [--tint-focused 66]
"""
import argparse
import json
import os
import re
import shutil
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Silver', 'mediapc')
DST = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Glass')
RES = os.path.join('mediapc', 'UI', 'Resources', 'Anthem')
ROUND = '{GlassRoundtangle CornerRadius=8, BlurAmount=Medium}'
SQUARE = '{GlassRoundtangle CornerRadius=0, BlurAmount=Medium}'
STYLES = {  # file -> our layer styles in it
    'Global_KitParts.xaml': ['VCCC_Style_TileDim'],
    'Shared_FeaturedLiveTile.xaml': ['VCCC_Style_FeaturedDim', 'VCCC_Style_FeaturedItemDim'],
    'Shared_TiledMenus.xaml': ['VCCC_Style_TiledDim'],
}


def glass(t, key, tint, focused):
    m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
    if not m:
        raise SystemExit(f'{key} not found')
    b = m.group(0)
    b, n = re.subn(r'(<Setter Property="Preset" Value=")([^"]*)(" />)',
                   lambda p: p.group(1) + (ROUND if 'CornerRadius=8' in p.group(2) else SQUARE) + p.group(3), b)
    cols = re.findall(r'<Setter Property="Color" Value="#[0-9A-Fa-f]{8}" />', b)
    if n != 1 or len(cols) != 2:
        raise SystemExit(f'{key}: preset {n}, colours {len(cols)}')
    b = b.replace(cols[0], f'<Setter Property="Color" Value="#{tint}000000" />', 1)
    i = b.rindex(cols[1])
    b = b[:i] + f'<Setter Property="Color" Value="#{focused}000000" />' + b[i + len(cols[1]):]
    b = b.replace(f'<Style x:Key="{key}"', f'<!-- VCCC-DarkMode-Glass: frosted dark glass instead of a flat black layer -->\n    <Style x:Key="{key}"', 1)
    return t[:m.start()] + b + t[m.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tint', default='8C', help='glass black tint, hex alpha (DarkMode text tiles: 66)')
    ap.add_argument('--tint-focused', default='66', help='tint on the selected tile')
    a = ap.parse_args()
    keep = {'README.md', 'mod.json'}
    if os.path.isdir(DST):
        for n in os.listdir(DST):
            if n not in keep:
                p = os.path.join(DST, n)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(DST)
    shutil.copytree(SRC, os.path.join(DST, 'mediapc'))
    for f, keys in STYLES.items():
        p = os.path.join(DST, RES, f)
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        for k in keys:
            t = glass(t, k, a.tint, a.tint_focused)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
        try:
            xml.dom.minidom.parseString(data)
        except Exception:
            try:
                xml.dom.minidom.parseString(raw)
            except Exception:
                pass   # stock copy isn't strict XML either
            else:
                raise
        open(p, 'wb').write(data)
    meta = os.path.join(DST, 'mod.json')
    if not os.path.exists(meta):
        json.dump({'order': 10, 'variantOf': 'VCCC-DarkMode', 'title': 'VCCC-DarkMode-Glass',
                   'summary': 'Silver, with every picture tile on the pause screen turned into frosted dark glass.'},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'Built {DST}: {sum(len(v) for v in STYLES.values())} tile layers -> glass (#{a.tint} / #{a.tint_focused} focused)')


if __name__ == '__main__':
    main()
