"""World map: one arrow per player. Two groups in MapIncludeMainVehicles both draw remote players as arrows
(vehicle_player_remote and vehicle_player_remote_pg_main_map), and the game's icon snapping pushes the two copies apart,
so everyone showed up twice (one cyan, one mint, side by side). The pg_main_map arrow goes see-through; the
vehicle_player_remote one (free roam, races, out-of-shard, hide & seek) stays. Value edits only.

Run on the committed minimap zip, then set_brand.py. Refuses twice.  python -I tools/make_map_single.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

ENTRY = 'MapProfiles/MapIncludes/MapIncludeMainVehicles.xml'
MARK = 'vibeLiNK one arrow per player'
OLD = '<ColourPrimary resource_key="vccc_pm_tint" /><ColourSecondary resource_key="vccc_pm_tint" /> <!-- cyan or white -->'
NEW = f'<ColourPrimary r="0" g="0" b="0" a="0" /><ColourSecondary r="0" g="0" b="0" a="0" /> <!-- {MARK}: vehicle_player_remote draws them -->'


def fix(t):
    if MARK in t:
        raise SystemExit('already applied')
    s = t.index('<Group name="vehicle_player_remote_pg_main_map">')
    e = t.index('</Group>', s)
    seg = t[s:e]
    if seg.count(OLD) != 1:
        raise SystemExit('pg_main_map arrow colour not found once')
    return t[:s] + seg.replace(OLD, NEW) + t[e:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, fix)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('one arrow per player:', z)


if __name__ == '__main__':
    main()
