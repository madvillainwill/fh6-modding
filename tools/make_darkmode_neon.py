"""Builds mods/VCCC-DarkMode-Neon: "neon nights", the installer's look in the game's menus.

Black where the menus use dark blue / grey, white text, hot pink for highlights and the selected tile.
Same base as Silver (DarkMode-Dim: dark glass, player list left, white sliders) and the same kind of edit:
plain colour swaps in Global_Colors.xaml, nothing else touched. The picture tiles get a heavy black tint
(the Dim layer, darker), the pause screen shows your car under a dark tint, class badges keep their pink-to-teal ramp, the radar keeps its pink.
Pairs with the standard VCCC-Minimap (its accents are already pink). Rerun after tools/make_darkmode_dim.ps1.

python -I tools/make_darkmode_neon.py
"""
import json
import os
import re
import shutil
import sys
import xml.dom.minidom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_darkmode_glass as glass  # noqa: E402
import make_radar  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Dim', 'mediapc')
DST = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Neon')
COLORS = os.path.join('mediapc', 'UI', 'Resources', 'Anthem', 'Global_Colors.xaml')

WHITE = 'FFFFFF'          # text and icons: one white everywhere
PINK = 'FF2BD6'           # edges and accents
PINK_DEEP = 'C8189F'      # selected tile and other highlight backgrounds: white text still reads on it
BLACK = '000000'          # the old dark blue / purple / grey base tones

MAP = {
    WHITE: ['H_Color_Primary_Yellow', 'H_Color_Primary_LightBlue', 'H_Color_Primary_Green', 'H_Color_Secondary_Positive',
            'A_Color_Tile_LiveText', 'A_Color_HUD_AlternateText', 'A_Color_HUD_RadioAlternateText', 'A_Color_PostRace_ARUI_Title',
            'A_Color_Bucketlist_Text', 'A_Color_Cutscene_Subtitle_Foreground', 'A_Color_DNF_Foreground', 'A_Color_Tile_Text_Alternate',
            'A_Color_Fans_Text', 'A_Color_Tile_Text_Alternate_Eliminator', 'A_Color_SmallTile_Icon', 'A_Color_Accessibility'],
    PINK: ['H_Color_Primary_Pink', 'A_Color_QuickChat_Activated', 'A_Color_LoadingSpinner_Default', 'A_Color_LoadingSpinner_Dark',
           'A_Color_Acrylic_HighlightEdge', 'A_Color_Acrylic_PostRaceEdge', 'A_Color_Acrylic_HeaderPanelEdge',
           'A_Color_ScreenTitle_Background', 'A_Color_Acrylic_Fans'],
    PINK_DEEP: ['A_Color_ScreenTitle_IconBackground', 'A_Color_Infographics_Background', 'A_Color_Tile_FloatingIcon_Background',
                'A_Color_Tile_Selected', 'A_Color_TileSelected_Background', 'A_Color_Opaque_Highlight', 'A_Color_Acrylic_Highlight',
                'A_Color_Tile_AlternateBackground', 'A_Color_Acrylic_PostRace', 'A_Color_Acrylic_HeaderPanel',
                'A_Color_SeasonEvent_IncompleteBackground', 'A_Color_AuctionHouse_CarInGarageBackground', 'A_Color_Interaction_Activated'],
    BLACK: ['H_Color_Primary_Blue', 'H_Color_Primary_Purple', 'A_Color_Description_Background', 'A_Color_InactiveTitle_Background',
            'A_Color_InactiveDescription_Background'],
}
TILE_TINT, TILE_TINT_FOCUSED = 'C0', 'A0'   # the black layer over picture tiles (Dim: 73 / 59)
THEME = {   # car tile bars: rarity strip under white text (near-black greys), Forza Edition gradient pink to black
    'A_Color_Rarity_Common': '1A1A1F', 'A_Color_Rarity_Rare': '26262D', 'A_Color_Rarity_Epic': '33333C',
    'A_Color_Rarity_Legendary': '40404B', 'A_Color_HorizonEditionGradientA': 'FFFF2BD6', 'A_Color_HorizonEditionGradientB': 'FF000000',
}


def recolour(t):
    n = 0
    for rgb, keys in MAP.items():
        for k in keys:
            pat = re.compile(r'(<Color\s+x:Key="' + re.escape(k) + r'">#)([0-9A-Fa-f]{2})?([0-9A-Fa-f]{6})(</Color>)')
            m = pat.search(t)
            if not m:
                raise SystemExit(f'{k} not found in Global_Colors')
            t = t[:m.start()] + m.group(1) + (m.group(2) or '') + rgb + m.group(4) + t[m.end():]
            n += 1
    return t, n


def rw(rel, fn):
    p = os.path.join(DST, 'mediapc', 'UI', 'Resources', 'Anthem', rel)
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = fn(raw.decode('utf-8-sig'))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            pass    # the stock copy isn't strict XML either
        else:
            raise
    open(p, 'wb').write(data)


def main():
    keep = {'README.md', 'mod.json'}
    if os.path.isdir(DST):
        for n in os.listdir(DST):
            if n not in keep:
                p = os.path.join(DST, n)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(DST)
    shutil.copytree(SRC, os.path.join(DST, 'mediapc'))
    done = [0]

    def colours(t):
        t, done[0] = recolour(t)
        return t

    def theme(t):
        for k, v in THEME.items():
            t, c = re.subn(r'(x:Key="' + k + r'">#)[0-9A-Fa-f]{6,8}(</Color>)', r'\g<1>' + v + r'\g<2>', t)
            if c != 1:
                raise SystemExit(f'{k}: found {c}')
        return t

    rw('Global_Colors.xaml', colours)
    rw('Global_Theme_Default.xaml', theme)
    for f, keys in glass.STYLES.items():
        rw(f, lambda t, keys=keys: _tint(t, keys))
    glass.DST = DST
    glass.pause_backdrop('8C')            # the pause screen: your car, sharp, under a dark tint (as Glass / Tint)
    make_radar.apply(DST)                  # radar on top of the Neon copy of A_Hud
    meta = os.path.join(DST, 'mod.json')
    if not os.path.exists(meta):
        json.dump({'order': 10, 'variantOf': 'VCCC-DarkMode', 'title': 'VCCC-DarkMode-Neon', 'experimental': True,
                   'summary': 'Neon nights: black menus, white text, hot pink highlights. Pair with the standard minimap.'},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'Built {DST}: {done[0]} colours recoloured, tile tint #{TILE_TINT} / #{TILE_TINT_FOCUSED}')


def _tint(t, keys):
    for k in keys:
        t = glass.glass(t, k, TILE_TINT, TILE_TINT_FOCUSED, keep_preset=True)
    return t.replace('VCCC-DarkMode-Glass: heavy black tint', 'VCCC-DarkMode-Neon: heavy black tint')


if __name__ == '__main__':
    main()
