"""Pause menu: the button hints (Enter Select / Esc Back / Reset Car Position / Convoy / Series Update) centred under
the tile grid instead of hanging off the left edge.

The hint row is the game's ButtonBar (Shared_Bars.xaml A_ControlTemplate_ButtonBar): it sits in the 1920x1080 page
box, left-aligned with a 72-unit margin, 51 up from the bottom. The pause page gets its own copy of that template
with the row centred and capped at the tile grid's width (H_Width_5TileMenu, 1440; the tiles are centred in the same
box), same 51 up, so it stays right under the tiles. The stock Viewbox (DownOnly) still shrinks the row if it ever
gets wider than the tiles. Only this page changes; every other menu keeps the stock bar.

Edits A_PauseMenu.xaml in VCCC-DarkMode (run before make_darkmode_dim.ps1, the other themes copy it) or with
--themes also the live theme folders in place. Safe to rerun.

python -I tools/make_pause_hints.py [--themes]
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']   # the live ones
PAGE = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_PauseMenu.xaml')
BARS = os.path.join('mediapc', 'UI', 'Resources', 'Anthem', 'Shared_Bars.xaml')
MARK = 'vibeLiNK pause hints'
KEY = 'VCCC_ControlTemplate_PauseButtonBar'
INNER = ('<Grid Margin="{StaticResource A_Thickness_Margin_ButtonBar}"\n'
         '                  VerticalAlignment="Bottom"\n'
         '                  HorizontalAlignment="Left">')
BAR = ('        <ContentControl Style="{StaticResource A_Style_ButtonBar}"\n'
       '                        x:Name="BottomBar">')


def read(p):
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    return t.replace('\r\n', '\n'), bom, nl


def template(mod):
    """The theme's own ButtonBar template, centred and capped at the tiles' width."""
    t, _, _ = read(os.path.join(ROOT, 'mods', mod, BARS))
    s = t.index('<ControlTemplate x:Key="A_ControlTemplate_ButtonBar"')
    e = t.index('</ControlTemplate>', s) + len('</ControlTemplate>')
    tpl = t[s:e]
    m = re.findall(r'<Thickness x:Key="A_Thickness_Margin_ButtonBar">[\d.]+,[\d.]+,[\d.]+,([\d.]+)</Thickness>', t)
    if tpl.count(INNER) != 1 or len(m) != 1:
        raise SystemExit(f'{mod}: ButtonBar template looks different (game update?)')
    tpl = tpl.replace('x:Key="A_ControlTemplate_ButtonBar"', f'x:Key="{KEY}"')
    tpl = tpl.replace(INNER, f'<Grid Margin="0,0,0,{m[0]}"\n'
                             '                  VerticalAlignment="Bottom"\n'
                             '                  HorizontalAlignment="Center"\n'
                             '                  MaxWidth="{StaticResource H_Width_5TileMenu}"> <!-- centred under the tiles, never wider -->')
    lines = tpl.split('\n')
    return '\n'.join(['        ' + lines[0]] + ['    ' + x if x else x for x in lines[1:]])


def patch(mod):
    p = os.path.join(ROOT, 'mods', mod, PAGE)
    t, bom, nl = read(p)
    t = re.sub(r'\n *<!-- ' + MARK + r'.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    t = t.replace(f'\n                        Template="{{StaticResource {KEY}}}"', '')
    end = '        </ResourceDictionary>\n    </Page.Resources>\n'     # the page's resources are one ResourceDictionary
    if t.count(end) != 1 or t.count(BAR) != 1:
        raise SystemExit(f'{mod}: page resources or BottomBar not found')
    block = (f'            <!-- {MARK}: the hint row centred under the tile grid (tools\\make_pause_hints.py) -->\n'
             + '\n'.join('    ' + x if x else x for x in template(mod).split('\n')) + f' <!-- /{MARK} -->\n')
    t = t.replace(end, block + end, 1)
    t = t.replace(BAR, BAR[:-1] + f'\n                        Template="{{StaticResource {KEY}}}">', 1)
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(p, 'wb').write(data)
    print(f'{mod}: pause hints centred')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--themes', action='store_true', help='also patch the live theme folders in place')
    a = ap.parse_args()
    for mod in ['VCCC-DarkMode'] + (THEMES if a.themes else []):
        patch(mod)


if __name__ == '__main__':
    main()
