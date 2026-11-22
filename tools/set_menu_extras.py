"""Two small switches the stock UI already has, flipped in every live theme (DarkMode, Black Ice, GlassArt, Chase):

- menu motion blur off: A_Int32_EnableMotionBlur 1 -> 0 in Global_KitParts.xaml (tile buttons and the sliding
  wrap-panel lists stop smearing; other blur uses in announcements / post-race ignore this switch).
- golden-ratio photo guide: the game ships A_Photomode_Overlay_GoldenRatio (1080p + 4K) and never uses it. The guide
  list is fixed by code, so it takes over the Crop2 slot in A_PhotoMode.xaml.

Safe to rerun (already-set files are left alone). Run it after any theme rebuild.

python -I tools/set_menu_extras.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
EDITS = [
    ('Resources/Anthem/Global_KitParts.xaml',
     'x:Key="A_Int32_EnableMotionBlur">1</Int32>',
     'x:Key="A_Int32_EnableMotionBlur">0</Int32> <!-- menu motion blur off (tools/set_menu_extras.py) -->'),
    ('Scenes/Anthem/A_PhotoMode.xaml',
     'ImageSource="/ForzaUI;component/Textures/Anthem/A_Photomode_Overlay_Crop2.png"',
     'ImageSource="/ForzaUI;component/Textures/Anthem/A_Photomode_Overlay_GoldenRatio.png"'),
]


def main():
    bad = 0
    for mod in THEMES:
        for rel, old, new in EDITS:
            p = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI', *rel.split('/'))
            raw = open(p, 'rb').read()
            bom = raw.startswith(b'\xef\xbb\xbf')
            t = raw.decode('utf-8-sig')
            if new in t:
                continue
            if t.count(old) != 1:
                print(f'{mod}: {rel}: line found {t.count(old)} times, want 1')
                bad += 1
                continue
            t = t.replace(old, new)
            open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
            print(f'{mod}: {rel} set')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
