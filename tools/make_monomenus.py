r"""Build VCCC-MonoMenus: a loose Shared_TiledMenus.xaml that renders the tiled menus
(pause menu, car menus, ...) in greyscale.

How: the game already greys out locked tiles by giving them a copy of their material
preset with Saturation="0". This makes such a copy of every preset the tiles use and
points the whole file at the copies, so every tile state is drawn desaturated. Text keeps
its own colours (mostly white/black). Only this one file changes; it's loaded as a loose
override (mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml) on top of whatever UI.zip is in use.

Usage: python -I make_monomenus.py <UI.zip> <out.xaml>
"""
import re
import sys
import zipfile
import xml.dom.minidom

ENTRY = 'Resources/Anthem/Shared_TiledMenus.xaml'
# presets the tiles use -> greyscale copies (all FZMaterialPresetRoundtangle BasedOn the original,
# the same pattern as the game's own *_Desaturated presets)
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

    # 1. every use of those presets in this file -> the greyscale copy
    for k in PRESETS:
        old = '{StaticResource %s}' % k
        n = s.count(old)
        s = s.replace(old, '{StaticResource %s}' % mono(k))
        print(f'{n:2d} x {k}')

    # 2. plain tile backgrounds get their preset from Global_Material's FlatPanel_Tile style
    #    (H_Roundtangle_Outer_1px); set the greyscale copy on the tile background base style
    anchor = '<Style x:Key="A_Style_FZMaterial_TileBackground_Base"'
    i = s.index(anchor)
    j = s.index('>', i) + 1
    assert s.count(anchor) == 1
    s = s[:j] + nl + '        <Setter Property="Preset" Value="{StaticResource %s}" /> <!-- VCCC-MonoMenus -->' % mono(PRESETS[0]) + s[j:]

    # 3. the floating-icon preset is defined here: make it greyscale too
    fi = '<local:FZMaterialPresetRoundtangle x:Key="A_FZMaterialPresetroundtangle_FlatPanel_FloatingIcon"'
    assert s.count(fi) == 1
    s = s.replace(fi, fi + ' Saturation="0"')

    # 4. the greyscale copies, defined first so every StaticResource below can find them
    defs = [nl + '    <!-- VCCC-MonoMenus: greyscale copies of the tile presets (Saturation 0, like the game\'s own locked tiles) -->']
    defs += ['    <local:FZMaterialPresetRoundtangle x:Key="%s" BasedOn="{StaticResource %s}" Saturation="0"/>' % (mono(k), k) for k in PRESETS]
    root_end = s.index('>', s.index('<ResourceDictionary')) + 1
    s = s[:root_end] + nl.join(defs) + nl + s[root_end:]

    xml.dom.minidom.parseString(s.encode('utf-8'))      # must still be well-formed
    out = (b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8')
    open(sys.argv[2], 'wb').write(out)
    print(f'wrote {sys.argv[2]} ({len(out)} bytes, BOM={bom}, newline={"CRLF" if nl == chr(13) + chr(10) else "LF"})')


if __name__ == '__main__':
    main()
