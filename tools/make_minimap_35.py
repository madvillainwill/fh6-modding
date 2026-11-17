"""Minimap build 35: build 34's GPS look on a taller map, with new dot sizes and hot-pink friends.

- Map 442x720 (34: 560): taller, still clear of the ForzaLink menu slot, LINK row, convoy list
  (make_hud_layout.py --bottom 960) and the top-left skills area at a 66% HUD.
- You: arrow at half size, see-through black.
- Friends / convoy: hot pink (the accent colour), 75% of your arrow's size, thin white rim.
- Everyone else: light grey at a quarter of the stock dot size, thin white rim.
- Same rule as 34: stock player filters untouched. The size / colour split is done inside the one stock group:
  each class has its own symbolizer set whose colour is see-through for the other class.
- Base: tools/make_minimap_31.py --height 720 --tag 35base_tall (build 33's recipe, taller).

python -I tools/make_minimap_31.py --height 720 --tag 35base_tall && python -I tools/make_minimap_35.py
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b35')
JOBS = [('UI_35base_tall.zip', 'UI_35_pink.zip'), ('UI_35basen_tall_northup.zip', 'UI_35n_pink_northup.zip')]
S12 = ' ' * 12
YOU = 0.5          # your arrow vs stock
FRIEND = 0.75      # friend dot vs the stock remote dot (stock remote dots are the 2x2 size, half the 4x4 arrow): 0.75 * 0.5 = 75% of you
OTHER = 0.25       # everyone else vs the stock remote dot
RIM = 1.3


def symb(order, factor, colour, note=''):
    return (f'        <Symbolizer type="icon" sort_order="{order}" >{note}\n'
            f'{S12}<TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>\n'
            f'{S12}<TransformScale order="101" value="{factor:g}" factor="1" /> <!-- VCCC 35: second scale step = size multiplier -->\n'
            f'{S12}<TransformViewOrientation />\n{S12}<TransformIconPosition order="10000"/>\n'
            f'{S12}<AtlasSlots resource_key="remote_player_plain_atlas_slots" />\n{S12}<Texture resource_key="atlas_texture" />\n'
            f'{S12}<AtlasPos resource_key="remote_player_plain_pos"/>\n'
            f'{S12}<ColourPrimary resource_key="{colour}" />\n{S12}<ColourSecondary resource_key="{colour}" />\n'
            f'{S12}<animation event="hide" animation="fade_out" />\n{S12}<animation event="show" animation="fade_in" />\n'
            '        </Symbolizer>\n')


FRIENDS = ('                <OrFilter>\n'
           '                    <Filter tag="friend_state" value="friends" />\n'
           '                    <Filter tag="car_state" value="convoy" />\n'
           '                </OrFilter>\n')


def pick(key, default, friend):
    return (f'        <Resource key="{key}">\n'
            f'            <DefaultValue resource_key="{default}" />\n'
            f'            <Value resource_key="{friend}">\n{FRIENDS}            </Value>\n'
            '        </Resource>\n')


def vehicles(t):
    res = ('        <!-- VCCC 35: dot colours; each class has its own symbolizers, see-through for the other class -->\n'
           '        <Resource Key="vccc_col_pink" r="255" g="43" b="214" a="255" />\n'
           '        <Resource Key="vccc_col_grey" r="205" g="208" b="213" a="255" />\n'
           '        <Resource Key="vccc_col_white" r="255" g="255" b="255" a="255" />\n'
           '        <Resource Key="vccc_col_none" r="0" g="0" b="0" a="0" />\n'
           + pick('vccc_friend_fill', 'vccc_col_none', 'vccc_col_pink')
           + pick('vccc_friend_rim', 'vccc_col_none', 'vccc_col_white')
           + pick('vccc_other_fill', 'vccc_col_grey', 'vccc_col_none')
           + pick('vccc_other_rim', 'vccc_col_white', 'vccc_col_none'))
    stock_remote = ('    <Group name="vehicle_player_remote_plain">\n        <Symbolizer type="icon" sort_order="180" >\n'
                    f'{S12}<TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>\n'
                    f'{S12}<TransformViewOrientation />\n{S12}<TransformIconPosition order="10000"/>\n'
                    f'{S12}<AtlasSlots resource_key="remote_player_plain_atlas_slots" />\n{S12}<Texture resource_key="atlas_texture" />\n'
                    f'{S12}<AtlasPos resource_key="remote_player_plain_pos"/>\n'
                    f'{S12}<ColourPrimary r="255" g="255" b="255" a="255" />\n{S12}<ColourSecondary r="255" g="255" b="255" a="255" />\n'
                    f'{S12}<animation event="hide" animation="fade_out" />\n{S12}<animation event="show" animation="fade_in" />\n'
                    '        </Symbolizer>\n')
    new_remote = ('    <Group name="vehicle_player_remote_plain">\n'
                  + symb(176, OTHER * RIM, 'vccc_other_rim', ' <!-- VCCC 35: everyone else, white rim -->')
                  + symb(177, OTHER, 'vccc_other_fill', ' <!-- VCCC 35: everyone else, light grey, small -->')
                  + symb(178, FRIEND * RIM, 'vccc_friend_rim', ' <!-- VCCC 35: friends / convoy, white rim -->')
                  + symb(180, FRIEND, 'vccc_friend_fill', ' <!-- VCCC 35: friends / convoy, hot pink -->'))
    reps = [
        ('    </ResourceGroup>\n\n    <Group name="vehicle_player_local_plain">',
         res + '    </ResourceGroup>\n\n    <Group name="vehicle_player_local_plain">'),
        (f'{S12}<TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />\n{S12}<TransformIconOrientation order="150" />\n'
         f'{S12}<TransformIconPosition order="10000"/>\n{S12}<AtlasSlots resource_key="atlas_4x4" />\n'
         f'{S12}<AtlasPos resource_key="pos_local_player" />\n{S12}<Texture resource_key="atlas_texture" />\n',
         f'{S12}<TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />\n'
         f'{S12}<TransformScale order="101" value="{YOU:g}" factor="1" /> <!-- VCCC 35: half size (second scale step) -->\n'
         f'{S12}<TransformIconOrientation order="150" />\n'
         f'{S12}<TransformIconPosition order="10000"/>\n{S12}<AtlasSlots resource_key="atlas_4x4" />\n'
         f'{S12}<AtlasPos resource_key="pos_local_player" />\n{S12}<Texture resource_key="atlas_texture" />\n'
         f'{S12}<ColourPrimary r="0" g="0" b="0" a="150" /> <!-- VCCC 35: you, see-through black -->\n'
         f'{S12}<ColourSecondary r="0" g="0" b="0" a="150" />\n'),
        (stock_remote, new_remote),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'vehicles: expected once, found {t.count(old)}: {old.strip()[:70]!r}')
        t = t.replace(old, new)
    return t


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m34.ENTRY, m34.edit), (m34.VEH, vehicles)):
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
