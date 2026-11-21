"""Builds mods/VCCC-DarkMode-Silver: DarkMode-Dim in monochrome. Silver, steel and black.

Same files as VCCC-DarkMode-Dim (dark glass, dimmed picture tiles, player list on the left,
white sliders), with the palette recoloured in Global_Colors.xaml:
- accent colours used for text, icons, outlines and spinners (pink, lime, yellow, cyan,
  the orange tile highlight, teal titles...) become bright silver;
- coloured highlight *backgrounds* that carry white text (selected tile, title icons,
  acrylic headers...) become dark steel, so the text stays readable;
- colours that mean something stay: car classes, team colours, stat up/down, auction
  status, seasons, the expansion and partner branding.
Plain colour swaps only, no Saturation or other effects (that's what crashed Options once).
Picture tiles (pause menu, garage, Store, the code-built ones) sit under one flat black layer, the same 50% whether
the tile is picked or not; Dim's layers were 45% / 35%, which still read as full colour on the pause screen. It's a
plain fixed colour on a layer that's in the tile from the start (no animation) and lets the mouse through.
Rerun after tools/make_darkmode_dim.ps1.

python -I tools/make_darkmode_silver.py [--tile-tint 80]
python -I tools/make_darkmode_silver.py --tiles-only   (just the tile layers, in the Silver folder as it is)
"""
import argparse
import json
import os
import re
import shutil
import xml.dom.minidom

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_radar  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Dim', 'mediapc')
DST = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Silver')
COLORS = os.path.join('mediapc', 'UI', 'Resources', 'Anthem', 'Global_Colors.xaml')

SILVER = 'D8DCE1'        # bright silver: text, icons, outlines, spinners
SILVER_MID = 'A3AAB3'    # mid silver: edges, secondary accents
STEEL = '4E545C'         # dark steel: highlight backgrounds under white text
STEEL_DEEP = '2B2F34'    # near-black steel: the old dark blue / purple base tones

MAP = {
    SILVER: ['H_Color_Primary_Pink', 'H_Color_Primary_Yellow', 'H_Color_Primary_LightBlue', 'H_Color_Primary_Green',
             'H_Color_Secondary_Positive', 'A_Color_Tile_LiveText', 'A_Color_HUD_AlternateText', 'A_Color_HUD_RadioAlternateText',
             'A_Color_PostRace_ARUI_Title', 'A_Color_Bucketlist_Text', 'A_Color_Cutscene_Subtitle_Foreground', 'A_Color_DNF_Foreground',
             'A_Color_Tile_Text_Alternate', 'A_Color_Fans_Text', 'A_Color_QuickChat_Activated', 'A_Color_LoadingSpinner_Default',
             'A_Color_LoadingSpinner_Dark', 'A_Color_Tile_Text_Alternate_Eliminator', 'A_Color_SmallTile_Icon', 'A_Color_Accessibility'],
    SILVER_MID: ['A_Color_Acrylic_HighlightEdge', 'A_Color_Acrylic_PostRaceEdge', 'A_Color_Acrylic_HeaderPanelEdge',
                 'A_Color_ScreenTitle_Background', 'A_Color_Acrylic_Fans'],
    STEEL: ['A_Color_ScreenTitle_IconBackground', 'A_Color_Infographics_Background', 'A_Color_Tile_FloatingIcon_Background',
            'A_Color_Tile_Selected', 'A_Color_TileSelected_Background', 'A_Color_Opaque_Highlight', 'A_Color_Acrylic_Highlight',
            'A_Color_Tile_AlternateBackground', 'A_Color_Acrylic_PostRace', 'A_Color_Acrylic_HeaderPanel',
            'A_Color_SeasonEvent_IncompleteBackground', 'A_Color_AuctionHouse_CarInGarageBackground', 'A_Color_Interaction_Activated'],
    STEEL_DEEP: ['H_Color_Primary_Blue', 'H_Color_Primary_Purple'],
}


def recolour(t):
    done = []
    for rgb, keys in MAP.items():
        for k in keys:
            pat = re.compile(r'(<Color\s+x:Key="' + re.escape(k) + r'">#)([0-9A-Fa-f]{2})?([0-9A-Fa-f]{6})(</Color>)')
            m = pat.search(t)
            if not m:
                raise SystemExit(f'{k} not found in Global_Colors')
            alpha = m.group(2) or ''
            t = t[:m.start()] + m.group(1) + alpha + rgb + m.group(4) + t[m.end():]
            done.append(k)
    return t, done


THEME_MONO = {   # car tile bars: rarity strip (white text on top, so dark greys), Forza Edition gradient
    'A_Color_Rarity_Common': '2B2F34', 'A_Color_Rarity_Rare': '3D4249', 'A_Color_Rarity_Epic': '50565E',
    'A_Color_Rarity_Legendary': '656B74', 'A_Color_HorizonEditionGradientA': 'FFA3AAB3', 'A_Color_HorizonEditionGradientB': 'FF4E545C',
}


def _rw(rel, fn):
    p = os.path.join(DST, 'mediapc', 'UI', 'Resources', 'Anthem', rel)
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = fn(raw.decode('utf-8-sig'))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(p, 'wb').write(data)


def tiles_mono():
    """Monochrome car tiles too: rarity and Forza Edition colours (Theme), class badge colour (KitParts) -> greys."""
    def theme(t):
        for k, v in THEME_MONO.items():
            t, n = re.subn(r'(x:Key="' + k + r'">#)[0-9A-Fa-f]{6,8}(</Color>)', r'\g<1>' + v + r'\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k}: found {n}')
        return t

    def kit(t):
        old = 'Value="{Binding (BindingProxy.B), ConverterParameter=color, FallbackValue={StaticResource H_Color_CarClassBadge_Unknown}, RelativeSource={RelativeSource AncestorType=Control}, Converter={CarClassConverter AllowInvalidClassID=True}}" />'
        if t.count(old) != 1:
            raise SystemExit(f'class badge colour: found {t.count(old)}')
        return t.replace(old, 'Value="#FF4E545C" /> <!-- Silver: class badge steel grey (was the class colour) -->')

    _rw('Global_Theme_Default.xaml', theme)
    _rw('Global_KitParts.xaml', kit)


TILE_LAYERS = {   # file -> the dark layer styles over picture tiles (each: a colour + a lighter one when picked)
    'Global_KitParts.xaml': ['VCCC_Style_TileDim'],
    'Shared_FeaturedLiveTile.xaml': ['VCCC_Style_FeaturedDim', 'VCCC_Style_FeaturedItemDim'],
    'Shared_TiledMenus.xaml': ['VCCC_Style_TiledDim'],
}


def tiles_tint(alpha):
    """Every tile layer to one flat #<alpha>000000, picked or not. Keeps both colour setters (Glass rewrites them)."""
    for rel, keys in TILE_LAYERS.items():
        def fix(t, keys=keys):
            for key in keys:
                m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
                if not m:
                    raise SystemExit(f'{key} not found')
                b, n = re.subn(r'(<Setter Property="Color" Value=")#[0-9A-Fa-f]{8}(" />)', r'\g<1>#' + alpha + r'000000\g<2>', m.group(0))
                if n != 2:
                    raise SystemExit(f'{key}: {n} colours')
                t = t[:m.start()] + b + t[m.end():]
            return t
        _rw(rel, fix)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tile-tint', default='80', help='black layer over picture tiles, hex alpha (80 = 50%%)')
    ap.add_argument('--tiles-only', action='store_true', help='only set the tile layers, in place')
    a = ap.parse_args()
    if not re.fullmatch(r'[0-9A-Fa-f]{2}', a.tile_tint):
        raise SystemExit('--tile-tint: two hex digits')
    if a.tiles_only:
        tiles_tint(a.tile_tint.upper())
        print(f'{DST}: tile layers #{a.tile_tint.upper()}000000')
        return
    keep = {'README.md', 'mod.json'}
    if os.path.isdir(DST):
        for n in os.listdir(DST):
            if n not in keep:
                p = os.path.join(DST, n)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(DST)
    shutil.copytree(SRC, os.path.join(DST, 'mediapc'))
    p = os.path.join(DST, COLORS)
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t, done = recolour(raw.decode('utf-8-sig'))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(p, 'wb').write(data)
    tiles_mono()
    tiles_tint(a.tile_tint.upper())
    make_radar.apply(DST)   # radar on top of the Silver copy of A_Hud (its colours are the same in every theme)
    meta = os.path.join(DST, 'mod.json')
    if not os.path.exists(meta):
        json.dump({'order': 10, 'variantOf': 'VCCC-DarkMode', 'title': 'VCCC-DarkMode-Silver',
                   'summary': 'Monochrome: silver accents on black glass, dim tiles. Class and team colours kept.'},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    n = sum(len(fs) for _, _, fs in os.walk(os.path.join(DST, 'mediapc')))
    print(f'Built {DST} ({n} files; {len(done)} colours recoloured)')


if __name__ == '__main__':
    main()
