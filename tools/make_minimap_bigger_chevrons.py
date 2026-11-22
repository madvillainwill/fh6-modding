"""Bigger-chevron versions of the standard minimap (build 416+), for when the estate zoom makes players small. Only
the chevron size value changes (22 -> 33 / 44); camera, player rules and everything else are byte-for-byte the
committed standard minimap. Payload: mods/VCCC-Minimap-Chevrons15 and -Chevrons20 (versions of the Minimap row).

python -I tools/make_minimap_bigger_chevrons.py
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

OLD = '<TransformScale order="100" value="22" factor="1"/> <!-- chevrons test: one size for everyone -->'


def build(name, title, size):
    z = mv.fresh(name, {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': title,
                        'summary': f'The standard minimap with other players\' chevrons at {size} instead of 22 (bigger when the game zooms out).'})
    import zipfile
    with zipfile.ZipFile(z) as f:
        def bigger(t):
            if t.count(OLD) != 1:
                raise SystemExit(f'chevron size line found {t.count(OLD)} times')
            return t.replace(OLD, OLD.replace('value="22"', f'value="{size}"').replace('chevrons test: one size for everyone', f'chevrons {size} (bigger version)'))
        veh = mv.edit(f, mv.VEH, bigger)
    mv.repack(z, z, {mv.VEH: veh})
    print(f'built mods/{name} (chevrons {size})')


if __name__ == '__main__':
    build('VCCC-Minimap-Chevrons15', 'Minimap - Chevrons 1.5x', 33)
    build('VCCC-Minimap-Chevrons20', 'Minimap - Chevrons 2x', 44)
