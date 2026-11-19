"""One black in DarkMode's palette: the near-blacks the menus use as "black" become #000000, each keeping its
own transparency. Every theme built from DarkMode (Dim, Silver, Glass, Tint, Neon) gets it from here.

    A_Color_Astra_Black               #FF1C1C1C -> #FF000000
    A_Color_GlossyBlack               #FF212121 -> #FF000000
    A_Color_InactiveTitle_Background  #D0212121 -> #D0000000
    A_Color_Tile_TintedPanel          #BF050505 -> #BF000000   (Global_Theme_Default.xaml)

Left alone on purpose: A_Color_Bar_Text (#FF212121, dark text on light bars) and the floating tile icon
(#FF1A1A1A), which are text / icon colours, not backgrounds.

Edits VCCC-DarkMode's loose copies in place (safe to rerun). Run before tools/make_darkmode_dim.ps1.

python -I tools/make_darkmode_blackwhite.py
"""
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Resources', 'Anthem')
EDITS = {
    'Global_Colors.xaml': ['A_Color_Astra_Black', 'A_Color_GlossyBlack', 'A_Color_InactiveTitle_Background'],
    'Global_Theme_Default.xaml': ['A_Color_Tile_TintedPanel'],
}


def main():
    for name, keys in EDITS.items():
        p = os.path.join(RES, name)
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        for k in keys:
            t, n = re.subn(r'(x:Key="' + k + r'">#)([0-9A-Fa-f]{2})[0-9A-Fa-f]{6}(</Color>)', r'\g<1>\g<2>000000\g<3>', t)
            if n != 1:
                raise SystemExit(f'{k}: found {n}')
        data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
        xml.dom.minidom.parseString(data)
        open(p, 'wb').write(data)
        print(f'{name}: {len(keys)} black(s) set to #000000')


if __name__ == '__main__':
    main()
