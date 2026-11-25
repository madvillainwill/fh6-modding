"""Builds mods/VCCC-DarkMode-Silver (Black Ice): DarkMode-Dim in monochrome. Silver, steel and black.

Same files as VCCC-DarkMode-Dim (dark glass, dimmed picture tiles, player list on the left,
white sliders), with the palette recoloured in Global_Colors.xaml:
- accent colours used for text, icons, outlines and spinners (pink, lime, yellow, cyan,
  the orange tile highlight, teal titles...) become bright silver;
- coloured highlight *backgrounds* that carry white text (selected tile, title icons,
  acrylic headers...) become dark steel, so the text stays readable;
- colours that mean something stay: car classes, team colours, stat up/down, auction
  status, seasons, the expansion and partner branding.
Plain colour swaps only, no Saturation or other effects (that's what crashed Options once).

Picture tiles (pause menu, image/video tiles, Store, the code-built ones) keep Dim's flat black layer over the
picture, set to --tile-tint (E6) and --tile-focused (D0) on the picked tile. No clicks, no extra grids. I tried
GlassArt's flip (black base, picture on top in a see-through Grid) once and it wrecked the pause menu mouse, so no.
Menu panels (--menu-darken): every see-through black DarkMode added on a menu page loses a quarter of what's left of
its transparency (#66 -> #8C, #B3 -> #C6). HUD files, the map and the telemetry page are left alone.
Pause screen (--pause-dim, B3 = 70%): a flat black layer right after the game's own backdrop (that one stays
untouched), behind the tiles, no clicks, there from the first frame.
Rerun after tools/make_darkmode_dim.ps1.

python -I tools/make_darkmode_silver.py [--tile-tint E6] [--tile-focused D0] [--menu-darken 0.25] [--pause-dim B3]
python -I tools/make_darkmode_silver.py --tiles-only   (just the tile layers, in the Silver folder as it is)
python -I tools/make_darkmode_silver.py --in-place     (tiles + menu panels + pause dim on the folder as it is, keeps
                                                         the installer's stamps; safe to rerun, panels darken once)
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
import make_darkmode_glassart as glassart  # noqa: E402  (just its read/write)
from fh6check import stock  # noqa: E402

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


TILE_LAYERS = {   # file -> flat dark layer styles over picture tiles (a colour + one when picked)
    'Global_KitParts.xaml': ['VCCC_Style_TileDim'],
    'Shared_FeaturedLiveTile.xaml': ['VCCC_Style_FeaturedDim', 'VCCC_Style_FeaturedItemDim'],
    'Shared_TiledMenus.xaml': ['VCCC_Style_TiledDim'],
}
MENU_MARK = '<!-- Black Ice: menu panels darkened -->'
MENU_SKIP = {'A_Hud.xaml', 'A_Telemetry.xaml', 'A_PauseMenu.xaml', 'Shared_Map.xaml'}   # HUD, telemetry, map: not menus
PAUSE_DIM_NOTE = "<!-- pause dim: the world behind the menu darker; the game's backdrop above stays as it is -->"
STOCK_BG = '<Control Style="{StaticResource A_Style_Control_ScreenBackground}" />'


def tiles_tint(alpha, focused):
    """Every tile layer to #<alpha>000000, #<focused>000000 when picked."""
    for rel, keys in TILE_LAYERS.items():
        def fix(t, keys=keys):
            for key in keys:
                m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
                if not m:
                    raise SystemExit(f'{key} not found')
                cols = re.findall(r'<Setter Property="Color" Value="#[0-9A-Fa-f]{8}" />', m.group(0))
                if len(cols) != 2:
                    raise SystemExit(f'{key}: {len(cols)} colours')
                b = m.group(0).replace(cols[0], f'<Setter Property="Color" Value="#{alpha}000000" />', 1)
                i = b.rindex(cols[1])
                b = b[:i] + f'<Setter Property="Color" Value="#{focused}000000" />' + b[i + len(cols[1]):]
                t = t[:m.start()] + b + t[m.end():]
            return t
        _rw(rel, fix)


def _darker(alpha, frac):
    a = int(alpha, 16)
    return '%02X' % min(0xFF, round(a + (0xFF - a) * frac))


def menus_darker(frac):
    """Menu panels: each see-through black on a line DarkMode added (vs the game's own file) gets darker by frac of
    its remaining transparency. Once per file (MENU_MARK)."""
    import difflib
    lit = re.compile(r'#([0-9A-Fa-f]{2})000000(?![0-9A-Fa-f])')
    files = lines_done = 0
    for sub in (('Resources', 'Anthem'), ('Scenes', 'Anthem')):
        folder = os.path.join(DST, 'mediapc', 'UI', *sub)
        for f in sorted(os.listdir(folder)):
            if not f.endswith('.xaml') or f in MENU_SKIP:
                continue
            rel = '/'.join(('mediapc', 'UI') + sub + (f,))
            p = os.path.join(folder, f)
            raw = open(p, 'rb').read()
            t = raw.decode('utf-8-sig')
            if MENU_MARK in t:
                continue
            ref, why = stock.find_stock(DST, rel)
            if ref is None:
                raise SystemExit(f'{rel}: no stock copy ({why})')
            mine = t.split('\n')
            theirs = ref.decode('utf-8-sig', 'replace').replace('\r\n', '\n').split('\n')
            plain = [x.rstrip('\r') for x in mine]
            changed = 0
            for op, _, _, j1, j2 in difflib.SequenceMatcher(None, theirs, plain, autojunk=False).get_opcodes():
                if op not in ('replace', 'insert'):
                    continue
                for j in range(j1, j2):
                    line = mine[j]
                    if 'Shadow' in line or 'CornerRadius=4.5' in line:   # text shadows, slider outlines
                        continue
                    new = lit.sub(lambda m: m.group(0) if m.group(1).upper() in ('00', 'FF')
                                  else '#' + _darker(m.group(1), frac) + '000000', line)
                    if new != line:
                        mine[j] = new
                        changed += 1
            if not changed:
                continue
            t = '\n'.join(mine)
            m = re.search(r'<(?![?!])[A-Za-z][^>]*>', t)   # end of the root element's start tag
            nl = '\r\n' if '\r\n' in t else '\n'
            t = t[:m.end()] + nl + '    ' + MENU_MARK + t[m.end():]
            data = (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t.encode('utf-8')
            try:
                xml.dom.minidom.parseString(data)
            except Exception:
                try:
                    xml.dom.minidom.parseString(raw)
                except Exception:
                    pass    # wasn't strict XML before either (the stock copy isn't)
                else:
                    raise
            open(p, 'wb').write(data)
            files += 1
            lines_done += changed
    return files, lines_done


def pause_dim(alpha):
    """Flat black layer right after the game's pause backdrop, behind the bars and tiles. Added once; reruns set the level."""
    rel = os.path.join('Scenes', 'Anthem', 'A_PauseMenu.xaml')
    raw, t = glassart.read(DST, rel)
    line = f'<FZMaterial Color="#{alpha}000000" IsHitTestVisible="False" /> {PAUSE_DIM_NOTE}'
    have = re.findall(r'<FZMaterial Color="#[0-9A-Fa-f]{8}" IsHitTestVisible="False" /> ' + re.escape(PAUSE_DIM_NOTE), t)
    if have:
        t = t.replace(have[0], line)
    else:
        if t.count(STOCK_BG) != 1:
            raise SystemExit('pause backdrop anchor not found')
        i = t.index(STOCK_BG)
        ind = t[t.rindex('\n', 0, i) + 1:i]
        t = t.replace(STOCK_BG, STOCK_BG + '\n' + ind + line)
    glassart.write(DST, rel, raw, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tile-tint', default='E6', help='black over picture tiles, hex alpha (E6 = 90%%: as dark as it goes with the art still showing)')
    ap.add_argument('--tile-focused', default='D0', help='the same on the picked tile, hex alpha (D0 = 82%%)')
    ap.add_argument('--menu-darken', type=float, default=0.25, help='menu panels: share of their remaining transparency to take away')
    ap.add_argument('--pause-dim', default='B3', help='black over the world behind the pause menu, hex alpha')
    ap.add_argument('--tiles-only', action='store_true', help='only set the tile layers, in place')
    ap.add_argument('--in-place', action='store_true', help='tiles, menu panels and pause dim on the folder as it is')
    a = ap.parse_args()
    for v in (a.tile_tint, a.tile_focused, a.pause_dim):
        if not re.fullmatch(r'[0-9A-Fa-f]{2}', v):
            raise SystemExit(f'{v}: two hex digits')
    tint, focused, dim = a.tile_tint.upper(), a.tile_focused.upper(), a.pause_dim.upper()

    def finish():
        files, lines = (0, 0) if a.tiles_only else menus_darker(a.menu_darken)   # before the tiles: they set absolute levels
        tiles_tint(tint, focused)
        msg = f'tiles #{tint} / #{focused}'
        if not a.tiles_only:
            pause_dim(dim)
            msg += f'; menu panels: {lines} line(s) in {files} file(s); pause dim #{dim}'
        print(f'{DST}: {msg}')

    if a.tiles_only or a.in_place:
        finish()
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
    finish()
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
