"""LINK row -> "[V] FORZALiNK: ACTiVE" on minimap zips (refuses to run twice): the key glyph moves in front of the text,
shrunk to the size of the GPS/COMMS rows' little square (6 stack units), and the row reads FORZALiNK: ACTiVE,
left-aligned with the same insets as the rows above. Layout only; the button and its command are untouched.

python -I tools/make_forzalink_row.py <zip> [<zip> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK forzalink'
ROW_SCALE = 0.6216          # the LINK row's LayoutTransform
SQUARE = 6                  # GPS/COMMS square, stack units
GLYPH = 25                  # the key glyph's box in the row
INSET = round(7 / ROW_SCALE, 1)      # square sits 7 stack units into the box, text 7 after it
GLYPH_SCALE = round(SQUARE / ROW_SCALE / GLYPH, 3)

OPEN = '''                                    <StackPanel Orientation="Horizontal"
                                                HorizontalAlignment="Center"
                                                VerticalAlignment="Center"
                                                Margin="8,0"
    									        Style="{StaticResource A_Style_FrameworkElement_QuickChat_Container}" >
'''
TEXT = '''                                        <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_QuickChat}"
                                                           local:BindingProxy.A="{Binding IsValid, ElementName=ControllerButtonControl_QuickChat}"/>
                                        <Decorator Width="6"/>
'''


def grid_end(t, start):
    depth, i = 0, start
    while True:
        o = t.find('<Grid', i)
        c = t.find('</Grid>', i)
        if o != -1 and o < c:
            depth += 1
            i = o + 5
        else:
            depth -= 1
            i = c + len('</Grid>')
            if depth == 0:
                return i


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        raise SystemExit('already applied')
    for s in (OPEN, TEXT):
        if t.count(s) != 1:
            raise SystemExit(f'LINK row block found {t.count(s)} times')
    a = t.index(TEXT)
    g = t.index('<Grid VerticalAlignment="Center">', a)
    e = grid_end(t, g)
    glyph = t[g:e]
    glyph = glyph.replace('<Grid VerticalAlignment="Center">',
                          f'<Grid VerticalAlignment="Center"> <!-- {MARK}: key glyph the size of the GPS square -->\n'
                          f'                                            <Grid.LayoutTransform><ScaleTransform ScaleX="{GLYPH_SCALE}" ScaleY="{GLYPH_SCALE}"/></Grid.LayoutTransform>', 1)
    text = ('                                        <Decorator Width="' + f'{INSET:g}' + '"/>\n'
            '                                        <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_QuickChat}" Text="FORZALiNK: ACTiVE"\n'
            '                                                           local:BindingProxy.A="{Binding IsValid, ElementName=ControllerButtonControl_QuickChat}"/>\n')
    t = t[:a] + glyph + '\n' + text + t[e:]
    t = t.replace(OPEN, OPEN.replace('HorizontalAlignment="Center"', 'HorizontalAlignment="Left"').replace('Margin="8,0"', f'Margin="{INSET:g},0,0,0"'), 1)
    return t.replace('\n', nl)


def main():
    import zipfile
    for z in sys.argv[1:]:
        with zipfile.ZipFile(z) as f:
            hud = mv.edit(f, mv.HUD, fix)
        mv.repack(z, z, {mv.HUD: hud})
        print(f'{MARK}: {z}')


if __name__ == '__main__':
    main()
