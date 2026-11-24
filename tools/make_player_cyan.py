"""Player icons: friends and convoy cyan, everyone else white (the user's pick, 2026-11-24; violet sank into dark glass
and dark terrain, especially zoomed out in estates). Your own marker stays amber.

Value edits only (the player map files stay the vanilla structure: changing filters made players pop in and out):
  minimap      MapIncludeHudVehicles.xml   vccc_chev_violet -> cyan 95,246,255   vccc_chev_mint -> white
  main map     MapIncludeMainVehicles.xml  vccc_pm_violet   -> cyan              vccc_pm_mint   -> white
  edge arrows  MapIncludeSharedResources   vccc_edge_violet -> cyan (a 230)      vccc_edge_grey -> white (a 230)
  name tags    VCCC-NameTags / -Box        the friend / convoy pointer colour    -> #FF5FF6FF
The arrow sprite is the folded two-tone chevron with a black rim, so the tint gives a lit face (#5FF6FF) and a shaded one
by itself. The resource keys keep their old names (renaming touches the references); only values and comments change.

Run on the committed minimap zip, then set_minimap_layout.py Standard and set_brand.py. Refuses twice.
python -I tools/make_player_cyan.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

CYAN = 'r="95" g="246" b="255"'
WHITE = 'r="255" g="255" b="255"'
INC = 'MapProfiles/MapIncludes/'
EDITS = {
    INC + 'MapIncludeHudVehicles.xml': [
        ('<!-- chevrons test: friends and convoy violet, everyone else mint (pause map colours) -->',
         '<!-- chevrons: friends and convoy cyan, everyone else white (pause map colours) -->'),
        ('<Resource Key="vccc_chev_violet" r="166" g="107" b="255" a="255" />', f'<Resource Key="vccc_chev_violet" {CYAN} a="255" /> <!-- cyan now (name kept) -->'),
        ('<Resource Key="vccc_chev_mint" r="120" g="255" b="200" a="255" />', f'<Resource Key="vccc_chev_mint" {WHITE} a="255" /> <!-- white now (name kept) -->'),
    ],
    INC + 'MapIncludeMainVehicles.xml': [
        ('<Resource Key="vccc_pm_mint" r="120" g="255" b="200" a="255" /> <!-- v4.9e: randoms mint green -->',
         f'<Resource Key="vccc_pm_mint" {WHITE} a="255" /> <!-- everyone else white (name kept) -->'),
        ('<Resource Key="vccc_pm_violet" r="166" g="107" b="255" a="255" />', f'<Resource Key="vccc_pm_violet" {CYAN} a="255" /> <!-- cyan now (name kept) -->'),
        ('<!-- friends and convoy violet, everyone else mint -->', '<!-- friends and convoy cyan, everyone else white -->'),
    ],
    INC + 'MapIncludeSharedResources.xml': [
        ('<Resource Key="vccc_edge_violet" r="166" g="107" b="255" a="230" /> <!-- v4.9c -->', f'<Resource Key="vccc_edge_violet" {CYAN} a="230" /> <!-- cyan now (name kept) -->'),
        ('<Resource Key="vccc_edge_grey" r="120" g="125" b="132" a="230" />', f'<Resource Key="vccc_edge_grey" {WHITE} a="230" /> <!-- white now (name kept) -->'),
        ('<!-- edge arrows: convoy violet, everyone else grey -->', '<!-- edge arrows: convoy cyan, everyone else white -->'),
    ],
}
TAGS = {
    'VCCC-NameTags': ('<Setter Property="Color" Value="#FF8A2BE2"/></DataTrigger>', 2),
    'VCCC-NameTags-Box': ('<Setter Property="Color" Value="#FFC9A6FF"/></DataTrigger>', 2),
}
TAG_FILE = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'AR_OpponentLabel.xaml')


def fix(name):
    def f(t):
        nl = '\r\n' if '\r\n' in t else '\n'
        t = t.replace('\r\n', '\n')
        for a, b in EDITS[name]:
            if t.count(a) != 1:
                raise SystemExit(f'{name}: not found once ({t.count(a)}): {a[:80]}  (already applied?)')
            t = t.replace(a, b)
        t = t.replace('violet or mint', 'cyan or white')   # the main map's comments
        return t.replace('\n', nl)
    return f


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as zf:
        data = {n: mv.edit(zf, n, fix(n)) for n in EDITS}
    tags = []
    for mod, (old, n) in TAGS.items():
        p = os.path.join(ROOT, 'mods', mod, TAG_FILE)
        raw = open(p, 'rb').read()
        if raw.count(old.encode()) != n:
            raise SystemExit(f'{mod}: pointer colour not found {n} times (already applied?)')
        tags.append((p, raw.replace(old.encode(), b'<Setter Property="Color" Value="#FF5FF6FF"/></DataTrigger>')))
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    for p, raw in tags:
        open(p, 'wb').write(raw)
    print('players: friends/convoy cyan, everyone else white:', z)


if __name__ == '__main__':
    main()
