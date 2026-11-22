"""Builds mods/VCCC-DarkMode-Glass: DarkMode-Silver with the picture tiles turned into dark glass.

Dim / Silver lay a plain black layer over the bright tile art (pause menu: world map, convoy, festival pass,
featured live tiles, sync & exit; garage / upgrade tile screens). Here that layer becomes the same frosted glass
DarkMode's text tiles use (GlassRoundtangle, medium blur, black tint), a little darker, so every tile on the pause
screen reads as one family of dark glass. Square tiles get square glass. The selected tile is a touch lighter.
Pause screen backdrop: the paused world stays sharp (no blur) under a flat dark tint (--backdrop), instead of the
stock blurred / masked layer, so you see your car; the glass tiles blur that darker picture.
Same files and colours as Silver otherwise (monochrome).

Only the Preset and Color of our own layer styles change; the glass preset is the game's own (DarkMode already uses
it on every text tile), no Saturation or other effects. Rerun after tools/make_darkmode_silver.py.

python -I tools/make_darkmode_glass.py [--tint 8C] [--tint-focused 66] [--backdrop 8C]
python -I tools/make_darkmode_glass.py --light   (VCCC-DarkMode-Glass-Light)
python -I tools/make_darkmode_glass.py --tinted   (VCCC-DarkMode-Tint, D0 / B3)
python -I tools/make_darkmode_glass.py --tinted --tint BF --tint-focused A6 --out VCCC-DarkMode-Tint75   (flat tint test variants: 99/80, BF/A6, D9/C0)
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


def glass(t, key, tint, focused, keep_preset=False):
    m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
    if not m:
        raise SystemExit(f'{key} not found')
    b = m.group(0)
    b, n = re.subn(r'(<Setter Property="Preset" Value=")([^"]*)(" />)',
                   lambda p: p.group(0) if keep_preset else p.group(1) + (ROUND if 'CornerRadius=8' in p.group(2) else SQUARE) + p.group(3), b)
    cols = re.findall(r'<Setter Property="Color" Value="#[0-9A-Fa-f]{8}" />', b)
    if n != 1 or len(cols) != 2:
        raise SystemExit(f'{key}: preset {n}, colours {len(cols)}')
    b = b.replace(cols[0], f'<Setter Property="Color" Value="#{tint}000000" />', 1)
    i = b.rindex(cols[1])
    b = b[:i] + f'<Setter Property="Color" Value="#{focused}000000" />' + b[i + len(cols[1]):]
    note = 'heavy black tint, the tile art faintly through it' if keep_preset else 'frosted dark glass instead of a flat black layer'
    b = b.replace(f'<Style x:Key="{key}"', f'<!-- VCCC-DarkMode-Glass: {note} -->\n    <Style x:Key="{key}"', 1)
    return t[:m.start()] + b + t[m.end():]


BOM, CR, LF = b'\xef\xbb\xbf', chr(13), chr(10)
PAUSE = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_PauseMenu.xaml')
STOCK_BG = '<Control Style="{StaticResource A_Style_Control_ScreenBackground}" />'


def pause_backdrop(tint):
    """The pause screen gets its own backdrop: the paused world stays sharp under a flat dark tint (no blur), and the
    glass capture right after it means the glass tiles blur that darker picture. Stock picks the backdrop style in code
    (blurred / masked dark layer); this only touches the pause screen."""
    p = os.path.join(DST, PAUSE)
    raw = open(p, 'rb').read()
    bom = raw.startswith(BOM)
    t = raw.decode('utf-8-sig')
    if t.count(STOCK_BG) != 1:
        raise SystemExit('pause backdrop anchor not found')
    i = t.index(STOCK_BG)
    ind = t[t.rindex(LF, 0, i) + 1:i]
    nl = CR + LF if CR + LF in t else LF
    new = (f'<!-- VCCC-DarkMode-Glass: own backdrop, the paused world sharp under a dark tint; tiles blur this. The game\'s own backdrop stays underneath, invisible, since the mouse may need it -->{nl}'
           f'{ind}{STOCK_BG[:-3]} Opacity="0" />{nl}'
           f'{ind}<Grid IsHitTestVisible="False">{nl}'
           f'{ind}    <FZMaterial Color="#{tint}000000" />{nl}'
           f'{ind}    <FZMaterialGlassCapture />{nl}'
           f'{ind}</Grid>')
    t = t.replace(STOCK_BG, new)
    data = (BOM if bom else b'') + t.encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(p, 'wb').write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tint', help='tile tint, hex alpha (Glass 8C, Glass-Light 66, Tint D0; DarkMode text tiles: 66)')
    ap.add_argument('--tint-focused', help='tint on the selected tile (Glass 66, Glass-Light 4D, Tint B3)')
    ap.add_argument('--out', help='mod folder name to build into (e.g. VCCC-DarkMode-Tint75), instead of the mode default')
    ap.add_argument('--backdrop', default='8C', help='pause screen: dark tint over the sharp paused world, hex alpha (00 = none)')
    ap.add_argument('--light', action='store_true', help='build VCCC-DarkMode-Glass-Light instead: lighter tiles and backdrop (66 / 4D / 59)')
    ap.add_argument('--tinted', action='store_true', help='build VCCC-DarkMode-Tint instead: the tile art stays, under a heavy black tint (D0 / B3), same pause backdrop')
    a = ap.parse_args()
    global DST
    # each mode has its own levels; --tint / --tint-focused override them, --tinted included
    if a.light:
        DST = DST + '-Light'
        tint, focused, a.backdrop = '66', '4D', '59'
    elif a.tinted:
        DST = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Tint')
        tint, focused = 'D0', 'B3'
    else:
        tint, focused = '8C', '66'
    a.tint, a.tint_focused = a.tint or tint, a.tint_focused or focused
    if a.out:
        DST = os.path.join(ROOT, 'mods', a.out)
    # Black Ice now puts a black base under the tile pictures (picture on top), dims the pause world and darkens the
    # menu panels. Glass still expects the old picture-then-layer order, so stop here instead of building a mess.
    if 'VCCC_Style_Art_TileDim' in open(os.path.join(SRC, 'UI', 'Resources', 'Anthem', 'Global_KitParts.xaml'), encoding='utf-8-sig').read():
        raise SystemExit('Silver has the flipped tiles now; Glass (and GlassArt after it) needs updating for that first')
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
            t = glass(t, k, a.tint, a.tint_focused, keep_preset=a.tinted)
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
    pause_backdrop(a.backdrop)
    meta = os.path.join(DST, 'mod.json')
    if not os.path.exists(meta):
        title = os.path.basename(DST)
        pct = round(int(a.tint, 16) / 255 * 100)
        summary = ('Glass, lighter: thinner tint on the tiles and the pause backdrop.' if a.light else
                   f'Pause tiles keep their picture under a flat {pct}% black tint, there from the first frame; pause screen over your dimmed car.' if a.tinted and a.out else
                   'Silver with the tile pictures kept, very muted under a heavy black tint; pause screen over your dimmed car.' if a.tinted else
                   'Silver, with the pause screen in frosted dark glass: glass tiles over your sharp, dimmed car.')
        meta_d = {'order': 10, 'variantOf': 'VCCC-DarkMode', 'title': title, 'summary': summary}
        if a.tinted:
            meta_d['experimental'] = True
        json.dump(meta_d, open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'Built {DST}: {sum(len(v) for v in STYLES.values())} tile layers -> {"tint" if a.tinted else "glass"} (#{a.tint} / #{a.tint_focused} focused); pause backdrop sharp, tint #{a.backdrop}')


if __name__ == '__main__':
    main()
