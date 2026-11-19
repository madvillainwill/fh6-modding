"""Hands every minimap version the same loose HUD textures the standard one ships.

The map's opacity masks, its border and the LINK list rows (HUD/ANNA, normal + hires) live loose in
mods/VCCC-Minimap, because the edited copies can't go back into Anthem.zip. NorthUp and Silver carry them
too, but CarSprite, Hidden and Classic only ever got a UI.zip, so they'd draw with the stock masks and rows.
This copies the set over. The bunny (NorthIndicator) is make_boot_logo.py's job and only goes to the
43-based versions; Classic (build 35) doesn't use it, so it never gets one.

Rerun after the minimap textures change (or after make_boot_logo.py, which is fine either way round).

python -I tools/sync_minimap_textures.py
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI', 'Textures')
DIRS = [os.path.join('Anthem', 'HUD', 'ANNA'), os.path.join('HiRes', 'Anthem', 'HUD', 'ANNA')]
TARGETS = ['VCCC-Minimap-NorthUp', 'VCCC-Minimap-Silver', 'VCCC-Minimap-CarSprite', 'VCCC-Minimap-Hidden', 'VCCC-Minimap-Classic']
BUNNY = 'northindicator.swatchbin'


def main():
    for mod in TARGETS:
        if not os.path.isdir(os.path.join(ROOT, 'mods', mod)):
            continue
        n = 0
        for d in DIRS:
            src = os.path.join(SRC, d)
            dst = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI', 'Textures', d)
            for f in sorted(os.listdir(src)):
                if f.lower() == BUNNY:
                    continue        # make_boot_logo.py decides who gets the bunny
                os.makedirs(dst, exist_ok=True)
                a, b = os.path.join(src, f), os.path.join(dst, f)
                if not os.path.exists(b) or open(a, 'rb').read() != open(b, 'rb').read():
                    shutil.copyfile(a, b)
                    n += 1
        print(f'{mod}: {n} texture(s) copied')


if __name__ == '__main__':
    main()
