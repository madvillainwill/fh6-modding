"""Minimap build 37: build 36 with friends as tiny arrows (a convoy reads as a snake of arrows) and speed zoom back.

- Friends / convoy: small hot-pink arrows (the same arrow as yours, VCCC-CarArrow), turned the way each car is going,
  at ~75% of your arrow, white rim. Everyone else: small light-grey pellet dots with a white rim (as 36).
- Speed zoom: the game's own zoom-out at speed is back: camera 700 standing still, opening out to 1000 between
  ~8 and 45 m/s (about 18-100 mph); the zoom-out limit is scaled to match.
- Same rule as 33-36: the stock player filters are untouched.

python -I tools/make_minimap_37.py   (needs builds/minimap/UI_36base_wide*.zip from make_minimap_31.py)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_36 as m36  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b37')
JOBS = [('UI_36base_wide.zip', 'UI_37_snake.zip'), ('UI_36basen_wide_northup.zip', 'UI_37n_snake_northup.zip')]
S12 = ' ' * 12
YOU = 0.35
FRIEND_ARROW = YOU * 0.75     # same arrow sprite as yours, so this is directly 75% of you
SPEED = (8, 45)
DIST = (700, 1000)


def arrow_symb(order, factor, colour, note=''):
    return (f'        <Symbolizer type="icon" sort_order="{order}" >{note}\n'
            f'{S12}<TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />\n'
            f'{S12}<TransformScale order="101" value="{factor:g}" factor="1" />\n'
            f'{S12}<TransformIconOrientation order="150" />\n{S12}<TransformIconPosition order="10000"/>\n'
            f'{S12}<AtlasSlots resource_key="atlas_4x4" />\n{S12}<AtlasPos resource_key="pos_local_player" />\n'
            f'{S12}<Texture resource_key="atlas_texture" />\n'
            f'{S12}<ColourPrimary resource_key="{colour}" />\n{S12}<ColourSecondary resource_key="{colour}" />\n'
            f'{S12}<animation event="hide" animation="fade_out" />\n{S12}<animation event="show" animation="fade_in" />\n'
            '        </Symbolizer>\n')


def vehicles(t):
    t = m35.vehicles(t)
    old_rim = m35.symb(178, m35.FRIEND * m35.RIM, 'vccc_friend_rim', ' <!-- VCCC 35: friends / convoy, white rim -->')
    old_fill = m35.symb(180, m35.FRIEND, 'vccc_friend_fill', ' <!-- VCCC 35: friends / convoy, hot pink -->')
    if t.count(old_rim) != 1 or t.count(old_fill) != 1:
        raise SystemExit('friend symbolizers not found')
    t = t.replace(old_rim, arrow_symb(178, FRIEND_ARROW * 1.25, 'vccc_friend_rim', ' <!-- VCCC 37: friends / convoy, white rim arrow -->'))
    t = t.replace(old_fill, arrow_symb(180, FRIEND_ARROW, 'vccc_friend_fill', ' <!-- VCCC 37: friends / convoy, small hot-pink arrow facing their way -->'))
    return t


def hud(t):
    t = m36.edit(t)
    proj = round(262 * DIST[1] / 184)
    reps = [('A_Double_MiniMap_MinSpeed">999<', f'A_Double_MiniMap_MinSpeed">{SPEED[0]}<'),
            ('A_Double_MiniMap_MaxSpeed">1000<', f'A_Double_MiniMap_MaxSpeed">{SPEED[1]}<'),
            (f'A_Double_MiniMap_MaxDistance">{DIST[0]}<', f'A_Double_MiniMap_MaxDistance">{DIST[1]}<'),
            ('A_Double_MiniMap_MaxiumProjectionSize">997<', f'A_Double_MiniMap_MaxiumProjectionSize">{proj}<')]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'zoom key: {old} x{t.count(old)}')
        t = t.replace(old, new)
    return t


def main():
    m35.YOU, m35.FRIEND, m35.OTHER = YOU, 0.4, 0.25
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m34.ENTRY, hud), (m34.VEH, vehicles)):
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
