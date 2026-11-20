"""Minimap build 40 (option VCCC-Minimap-CarSprite): now on build 43 (42 + closer zoom, distance top-left, chip boot line) plus a GTA-style car sprite for you at close zoom.

- Your arrow stays exactly as in 39 and always shows (so you can't vanish); the sprite (tools/make_car_sprite.py:
  top-down, cel-shaded, monochrome with a pink stripe) is drawn on top of it while the map is zoomed in, i.e. at
  lower speeds. When speed zoom pulls the camera out it fades away and the arrow is left.
- Camera range: speed zoom runs 700 (slow) -> 1000 (fast, ~100 mph); the sprite shows up to ~860 and is gone by
  ~900 (about 70 mph). VisibleRange numbers follow the pattern build 17 confirmed for min_* (hidden edge, then
  full edge); the max_* side is the same idea mirrored, so if it reads the other way round the sprite only fades
  differently; the arrow is unaffected.
- The sprite image replaces the game's small car-pack advert icon (see make_car_sprite.py), shipped loose in the
  same mod folder. Option of VCCC-Minimap, so the standard map stays one key away.

python -I tools/make_minimap_40.py   (needs builds/minimap/UI_36base_wide*.zip; then make_car_sprite.py)
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_39 as m39  # noqa: E402
import make_minimap_41 as m41  # noqa: E402
import make_minimap_42 as m42  # noqa: E402
import make_minimap_43 as m43  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b40')
SRC, DST = 'UI_43base_small.zip', 'UI_40_carsprite.zip'
MOD = os.path.join(ROOT, 'mods', 'VCCC-Minimap-CarSprite')
S12 = ' ' * 12
SPRITE = 0.55 * m43.COMP # vs the stock 4x4 icon size (build 43 camera: no compensation)
RANGE = (300, 330)       # fully shown up to 300, gone by 330 (build 43 camera: 260 slow -> 520 fast)


def vehicles(t):
    t = m43.vehicles(t)   # 42: friends white; 43: no white rim on other players
    res = (f'        <Resource key="vccc_car_sprite_range" min_distance="0" min_fade_distance="0" max_distance="{RANGE[1]}" max_fade_distance="{RANGE[0]}" />'
           ' <!-- VCCC 40: car sprite only at close zoom -->\n')
    sprite = (f'        <Symbolizer type="icon" sort_order="601" > <!-- VCCC 40: GTA-style car sprite over your arrow at close zoom -->\n'
              f'{S12}<TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />\n'
              f'{S12}<TransformScale order="101" value="{SPRITE:g}" factor="1" />\n'
              f'{S12}<TransformIconOrientation order="150" />\n{S12}<TransformIconPosition order="10000"/>\n'
              f'{S12}<TextureAtlas resource_key="pos_car_pack_upsell_car"/>\n'
              f'{S12}<ColourPrimary r="255" g="255" b="255" a="255" />\n{S12}<ColourSecondary r="255" g="255" b="255" a="255" />\n'
              f'{S12}<VisibleRange resource_key="vccc_car_sprite_range"/>\n'
              '        </Symbolizer>\n')
    anchor_res = '    </ResourceGroup>\n\n    <Group name="vehicle_player_local_plain">'
    i = t.index('<Group name="vehicle_player_local_plain">')
    j = t.index('        </Symbolizer>\n', i) + len('        </Symbolizer>\n')
    if t.count(anchor_res) != 1:
        raise SystemExit('local group anchor not found')
    t = t[:j] + sprite + t[j:]
    return t.replace(anchor_res, res + anchor_res)


def main():
    m43.configure()
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * m43.COMP, 0.4 * m43.COMP, m43.OTHER_DOT * m43.COMP
    m37.YOU = m37.YOU * m43.COMP
    m37.YOU = m37.YOU * m43.YOU_SIZE
    m35.YOU = m35.YOU * m43.YOU_SIZE
    m37.FRIEND_ARROW = m37.YOU * 0.75 * m43.FRIEND_GROW
    m37.YOU = m37.YOU * m43.YOU_GROW
    m35.YOU = m35.YOU * m43.YOU_GROW
    os.makedirs(W, exist_ok=True)
    zf = os.path.join(B, SRC)
    args = []
    for entry, fn in [(m34.ENTRY, m43.hud_full), (m34.VEH, vehicles), (m43.MAIN_VEH, m43.main_vehicles), (m41.BRIO, m41.brio)] + m43.map_edits(zf):   # 42: stock undiscovered roads; 43: icons 50%, thin routes
        p = os.path.join(W, entry.split('/')[-1])
        open(p, 'wb').write(m34.rewrite(zf, entry, fn))
        args.append(f'{entry}={p}')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, DST)] + args,
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'repack failed:\n{r.stdout}\n{r.stderr}')
    os.makedirs(os.path.join(MOD, 'mediapc'), exist_ok=True)
    shutil.copyfile(os.path.join(B, DST), os.path.join(MOD, 'mediapc', 'UI.zip'))
    print(f'{DST}: parse OK, {r.stdout.strip().splitlines()[-1]}; staged in {MOD}')


if __name__ == '__main__':
    main()
