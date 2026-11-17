"""Minimap build 41: as crisp as the game's data allows. Dark glass map with crisp vector roads, no stretch.

- Dark glass: a dark layer under the map and the map picture dimmed to a faint texture (art layer alpha ~55%,
  the extra faint copy off), so the game's vector roads (always razor sharp) carry the map, like a real GPS.
- No stretch: camera 700 -> 950 standing still (1000 -> 1150 at speed), so one map-art pixel is about one screen
  pixel instead of ~1.4x. The game's player icons grow with camera distance, so our size multipliers shrink by the
  same 700/950 to keep the icons looking as they did in 39.
- Everything else as 39 (boot screen, alerts, ROUTE SET, NOW ENTERING, pink undiscovered roads, friend arrows).

python -I tools/make_minimap_41.py   (needs builds/minimap/UI_36base_wide*.zip)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_39 as m39  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b41')
JOBS = [('UI_36base_wide.zip', 'UI_41_crisp.zip'), ('UI_36basen_wide_northup.zip', 'UI_41n_crisp_northup.zip')]
DIST = (950, 1150)
COMP = 700 / 950            # icon size compensation for the further camera
ART_ALPHA = 140             # map picture strength over the dark glass (255 = full)
GLASS = '#F0050508'
BRIO = 'MapProfiles/MapProfileBrioHud.xml'


def hud(t):
    t = m39.hud(t)
    proj = round(262 * DIST[1] / 184)
    reps = [('A_Double_MiniMap_MinDistance">700<', f'A_Double_MiniMap_MinDistance">{DIST[0]}<'),
            ('A_Double_MiniMap_MaxDistance">1000<', f'A_Double_MiniMap_MaxDistance">{DIST[1]}<'),
            (f'A_Double_MiniMap_MaxiumProjectionSize">{round(262 * 1000 / 184)}<', f'A_Double_MiniMap_MaxiumProjectionSize">{proj}<'),
            ('<Grid Opacity="0.7"> <!-- VCCC 30: the map is a little see-through -->\n',
             '<Grid Opacity="0.7"> <!-- VCCC 30: the map is a little see-through -->\n'
             f'                        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="{GLASS}"/> <!-- VCCC 41: dark glass under the map -->\n')]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'41 edit: expected once, found {t.count(old)}: {old.strip()[:70]!r}')
        t = t.replace(old, new)
    return t


def brio(t):
    reps = [('<Symbolizer type="tiles_fow" sort_order="0"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="110"/>',
             '<Symbolizer type="tiles_fow" sort_order="0"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="0"/> <!-- VCCC 41: extra faint copy off -->'),
            ('<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3"/><VisibleRange resource_key="vccc_tiles_visible_range"/>',
             f'<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="{ART_ALPHA}"/><VisibleRange resource_key="vccc_tiles_visible_range"/> <!-- VCCC 41: map picture dimmed under the vector roads -->')]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'brio edit: expected once, found {t.count(old)}: {old[:70]!r}')
        t = t.replace(old, new)
    return t


def main():
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * COMP, 0.4 * COMP, 0.25 * COMP
    m37.YOU = m37.YOU * COMP
    m37.FRIEND_ARROW = m37.YOU * 0.75
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        entries = [(m34.ENTRY, hud), (m34.VEH, m37.vehicles), (BRIO, brio)] + [(e, m39.roads_fn(o, al)) for e, o, al in m39.ROADS]
        for entry, fn in entries:
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
