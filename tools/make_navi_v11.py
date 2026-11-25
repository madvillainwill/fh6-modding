"""Navi v11.

  title    VIBELINK// back on Horizon_C (the game's wide face). The DG* faces in Fonts.zip only carry a gear display's
           glyphs (space " , - . / 0-9 : D N P R), so v10's pixel face drew just the N and the //. Normal width stays.
  map      everyone who isn't a friend or in your convoy is grey (minimap, main map, edge arrows / compass dots);
           friends and convoy stay cyan

Run on the committed minimap zip (after make_navi_v10.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v11.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v11'
MINT = 'r="120" g="255" b="200"'
GREY = 'r="170" g="174" b="180"'
INC = 'MapProfiles/MapIncludes/'
PAIRS = {
    INC + 'MapIncludeHudVehicles.xml': [(f'<Resource Key="vccc_chev_mint" {MINT} a="255" /> <!-- mint again (11-25) -->',
                                         f'<Resource Key="vccc_chev_mint" {GREY} a="255" /> <!-- {MARK}: grey (name kept) -->'),
                                        ('everyone else mint (pause map colours)', 'everyone else grey')],
    INC + 'MapIncludeMainVehicles.xml': [(f'<Resource Key="vccc_pm_mint" {MINT} a="255" /> <!-- everyone else mint -->',
                                          f'<Resource Key="vccc_pm_mint" {GREY} a="255" /> <!-- {MARK}: everyone else grey (name kept) -->')],
    INC + 'MapIncludeSharedResources.xml': [(f'<Resource Key="vccc_edge_grey" {MINT} a="230" /> <!-- mint (name kept) -->',
                                             f'<Resource Key="vccc_edge_grey" {GREY} a="230" /> <!-- {MARK}: grey -->'),
                                            ('<!-- edge arrows: convoy cyan, everyone else mint -->', '<!-- edge arrows: convoy cyan, everyone else grey -->')],
}


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:100]}')
    return t.replace(a, b)


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v10' not in t:
        raise SystemExit('needs make_navi_v10.py first')
    n = t.count('Text="VIBELINK//" FontFamily="DG4_PF_Ronda_Seven"')
    if n < 2:
        raise SystemExit(f'expected the pixel-face title copies, got {n}')
    t = t.replace('Text="VIBELINK//" FontFamily="DG4_PF_Ronda_Seven"', 'Text="VIBELINK//" FontFamily="Horizon_C"')
    t = once(t, '<!-- vibeLiNK navi v10: pixel face at its own width -->', f'<!-- {MARK}: Horizon_C at its own width -->')
    print('title copies back on Horizon_C:', n)
    return t


def grey(pairs):
    def f(t):
        if MARK in t:
            raise SystemExit('already applied')
        for a, b in pairs:
            t = once(t, a, b)
        return t
    return f


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {mv.HUD: mv.edit(f, mv.HUD, hud)}
        for name, pairs in PAIRS.items():
            data[name] = mv.edit(f, name, grey(pairs))
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('navi v11 done:', z)


if __name__ == '__main__':
    main()
