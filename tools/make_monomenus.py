r"""Build VCCC-MonoMenus: a loose Shared_TiledMenus.xaml that draws the tiled menus
(pause menu, car menus, ...) in greyscale. The mod is retired now; it was one of the
greyscale mods installed around the 2026-11-15 Options crashes.

The trick is borrowed from the game, which greys out locked tiles by handing them a copy
of their material preset with Saturation="0". So: make that kind of copy of every preset
the tiles use and point the whole file at the copies, and every tile state comes out
desaturated. Text keeps its own colours (mostly white/black anyway). Only this one file
changes, loaded as a loose override (mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml)
on top of whichever UI.zip is in use.

Usage: python -I make_monomenus.py <UI.zip> <out.xaml>
"""
import re
import sys
import zipfile
import xml.dom.minidom

ENTRY = 'Resources/Anthem/Shared_TiledMenus.xaml'
# presets the tiles use. Each gets a greyscale copy: an FZMaterialPresetRoundtangle BasedOn the
# original, which is exactly how the game builds its own *_Desaturated presets.
PRESETS = ['H_Roundtangle_Outer_1px', 'A_FZMaterialPreset_FlatPanel_Base',
           'A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll', 'A_FZMaterialPresetRoundtangle_FlatPanel_OuterTopOnly',
           'A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll', 'A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly',
           'A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly', 'A_FZMaterialPresetRoundtangle_GradientHighlight']
mono = lambda k: 'VCCC_Mono_' + k


def main():
    raw = zipfile.ZipFile(sys.argv[1]).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'

    # 1. point every use of those presets in this file at the greyscale copy
    for k in PRESETS:
        old = '{StaticResource %s}' % k
        n = s.count(old)
        s = s.replace(old, '{StaticResource %s}' % mono(k))
        print(f'{n:2d} x {k}')

    # 2. plain tile backgrounds never name a preset in this file: they inherit
    #    H_Roundtangle_Outer_1px from Global_Material's FlatPanel_Tile style. So step 1 misses
    #    them, and the greyscale copy goes straight onto the tile-background base style.
    anchor = '<Style x:Key="A_Style_FZMaterial_TileBackground_Base"'
    i = s.index(anchor)
    j = s.index('>', i) + 1
    assert s.count(anchor) == 1
    s = s[:j] + nl + '        <Setter Property="Preset" Value="{StaticResource %s}" /> <!-- VCCC-MonoMenus -->' % mono(PRESETS[0]) + s[j:]

    # 3. the floating-icon preset is defined in this file, so desaturate it in place
    #    (lowercase "roundtangle" in the key is the game's spelling, not ours)
    fi = '<local:FZMaterialPresetRoundtangle x:Key="A_FZMaterialPresetroundtangle_FlatPanel_FloatingIcon"'
    assert s.count(fi) == 1
    s = s.replace(fi, fi + ' Saturation="0"')

    # 4. the copies themselves, right after the root tag: a StaticResource can't see anything
    #    defined further down, so they have to come before every use
    defs = [nl + '    <!-- VCCC-MonoMenus: greyscale copies of the tile presets (Saturation 0, like the game\'s own locked tiles) -->']
    defs += ['    <local:FZMaterialPresetRoundtangle x:Key="%s" BasedOn="{StaticResource %s}" Saturation="0"/>' % (mono(k), k) for k in PRESETS]
    root_end = s.index('>', s.index('<ResourceDictionary')) + 1
    s = s[:root_end] + nl.join(defs) + nl + s[root_end:]

    xml.dom.minidom.parseString(s.encode('utf-8'))      # still has to be well-formed XML
    out = (b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8')
    open(sys.argv[2], 'wb').write(out)
    print(f'wrote {sys.argv[2]} ({len(out)} bytes, BOM={bom}, newline={"CRLF" if nl == chr(13) + chr(10) else "LF"})')


if __name__ == '__main__':
    main()
