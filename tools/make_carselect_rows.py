"""More rows on the car select screen (VCCC-DarkMode's loose A_CarSelect.xaml), safe to rerun.

The stock carousel fits Height / ItemHeight rows (759 / 252 = 3). This shrinks the slots and wraps the stock tile
template in a Decorator with a LayoutTransform scale, so the tile's own fixed sizes scale with it and the shared
template (also used by the garage display) stays untouched. The scale is the same both ways, so the car photo keeps
its shape (wide 332 x 252 tiles, no stretching). Rebuild DarkMode-Dim and -Silver afterwards, or use --themes to edit
the live theme folders in place (they all ship the same A_CarSelect).

python -I tools/make_carselect_rows.py [--scale 0.98] [--rows 4] [--themes]
  --rows sets the list's own height to rows x slot height (the stock 759 only fits 759 / slot rows), so bigger
  tiles still get 4 rows. 0 = stock height (then 0.75 = 4 rows, 0.6 = 5 rows).

How big is too big (page box units, UI scale 66%, where the box has a 278-unit band above and below it): the list
starts at 252 (frame 96 + title 50 + make tabs 98 + 8), the button hints start 96 above the screen bottom
(51 margin + 45 tall) = 1262. The picked tile grows 1.2x from its middle, so the bottom row reaches 10% of a tile
past its slot. 0.98 = 247-unit rows, list bottom 1240, picked tile 1256, 6 clear of the hints. 1.0+ starts to touch them.
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_CarSelect.xaml')
P = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', REL)
THEMES = ['VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']   # the live ones
MARK = 'VCCC rows:'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=float, default=0.98)
    ap.add_argument('--rows', type=int, default=4, help='rows on screen; sets the list height (0 = stock height)')
    ap.add_argument('--tab-width', type=int, default=190, help='make tab width (stock 261; 0 = stock)')
    ap.add_argument('--themes', action='store_true', help='also edit the live theme folders in place')
    a = ap.parse_args()
    for path in [P] + ([os.path.join(ROOT, 'mods', m, REL) for m in THEMES] if a.themes else []):
        build(path, a)


def build(P, a):
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # undo a previous run
    t = re.sub(r'\n *<local:WrapListBox\.ItemTemplate><DataTemplate> <!-- ' + MARK + r'.*?</DataTemplate></local:WrapListBox\.ItemTemplate>', '', t, flags=re.S)
    t = re.sub(r'(<local:WrapListBox Style="\{StaticResource H_Style_FullScreenCarousel\}"\n( *))ItemWidth="\d+"\n *ItemHeight="\d+"(?:\n *Height="\d+")?(?: <!-- ' + MARK + '[^>]*-->)?',
               r'\1ItemTemplate="{StaticResource A_DataTemplate_CarSelectCarouselItem}"', t)
    head = re.search(r'<local:WrapListBox Style="\{StaticResource H_Style_FullScreenCarousel\}"\n( *)ItemTemplate="\{StaticResource A_DataTemplate_CarSelectCarouselItem\}"', t)
    if not head:
        raise SystemExit('car carousel header not found')
    ind = head.group(1)
    w, h = round(332 * a.scale), round(252 * a.scale)
    t = (t[:head.start()] + '<local:WrapListBox Style="{StaticResource H_Style_FullScreenCarousel}"\n'
         + f'{ind}ItemWidth="{w}"\n{ind}ItemHeight="{h}"' + (f'\n{ind}Height="{a.rows * h}"' if a.rows else '') + t[head.end():])   # no comment here: still inside the start tag
    anchor = t.index('<local:WrapListBox.ItemContainerStyle>', head.start())
    lead = t[t.rindex('\n', 0, anchor) + 1:anchor]
    tmpl = (f'<local:WrapListBox.ItemTemplate><DataTemplate> <!-- {MARK} stock tile, scaled {a.scale:g} -->\n'
            f'{lead}    <Decorator Width="332" Height="252" HorizontalAlignment="Left" VerticalAlignment="Top">\n'
            f'{lead}        <Decorator.LayoutTransform><ScaleTransform ScaleX="{a.scale:g}" ScaleY="{a.scale:g}" /></Decorator.LayoutTransform>\n'
            f'{lead}        <ContentControl Content="{{Binding}}" Focusable="False" ContentTemplate="{{StaticResource A_DataTemplate_CarSelectCarouselItem}}" />\n'
            f'{lead}    </Decorator></DataTemplate></local:WrapListBox.ItemTemplate>\n{lead}')
    t = t[:anchor] + tmpl + t[anchor:]
    # narrower make tabs (more makes visible at once): a local ItemsPanel on the manufacturer tab bar only
    t = re.sub(r'\n *<FZButtonsSelector\.ItemsPanel> <!-- ' + MARK + r'.*?</FZButtonsSelector\.ItemsPanel>', '', t, flags=re.S)
    if a.tab_width:
        sel = t.index('<FZButtonsSelector x:Name="PART_ManufacturerItemsSelector"')
        anchor2 = t.index('<FZButtonsSelector.ItemContainerStyle>', sel)
        lead2 = t[t.rindex('\n', 0, anchor2) + 1:anchor2]
        panel = (f'<FZButtonsSelector.ItemsPanel> <!-- {MARK} narrower make tabs -->\n'
                 f'{lead2}    <ItemsPanelTemplate><VirtualizingScrollPanel Style="{{StaticResource H_Style_MotionBlurScrollPanel_TabBar}}" '
                 f'ItemWidth="{a.tab_width}" Padding="{a.tab_width},0,0,0" x:Name="PART_MenuGroups" /></ItemsPanelTemplate>\n'
                 f'{lead2}</FZButtonsSelector.ItemsPanel>\n{lead2}')
        t = t[:anchor2] + panel + t[anchor2:]
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(P, 'wb').write(data)
    print(f'{P}: slots {w}x{h} (scale {a.scale:g})' + (f', list height {a.rows * h} ({a.rows} rows)' if a.rows else ''))


if __name__ == '__main__':
    main()
