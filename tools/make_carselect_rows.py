"""More rows on the car select screen (VCCC-DarkMode's loose A_CarSelect.xaml), safe to rerun.

The stock carousel fits Height / ItemHeight rows (759 / 252 = 3). This shrinks the slots and wraps the stock tile
template in a Decorator with a LayoutTransform scale, so the tile's own fixed sizes scale with it and the shared
template (also used by the garage display) stays untouched. Rebuild DarkMode-Dim and -Silver afterwards.

python -I tools/make_carselect_rows.py [--scale 0.75]     (0.75 = 4 rows, ~22 cars; 0.6 = 5 rows, text gets small)
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_CarSelect.xaml')
MARK = 'VCCC rows:'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=float, default=0.75)
    a = ap.parse_args()
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # undo a previous run
    t = re.sub(r'\n *<local:WrapListBox\.ItemTemplate><DataTemplate> <!-- ' + MARK + r'.*?</DataTemplate></local:WrapListBox\.ItemTemplate>', '', t, flags=re.S)
    t = re.sub(r'(<local:WrapListBox Style="\{StaticResource H_Style_FullScreenCarousel\}"\n( *))ItemWidth="\d+"\n *ItemHeight="\d+"(?: <!-- ' + MARK + '[^>]*-->)?',
               r'\1ItemTemplate="{StaticResource A_DataTemplate_CarSelectCarouselItem}"', t)
    head = re.search(r'<local:WrapListBox Style="\{StaticResource H_Style_FullScreenCarousel\}"\n( *)ItemTemplate="\{StaticResource A_DataTemplate_CarSelectCarouselItem\}"', t)
    if not head:
        raise SystemExit('car carousel header not found')
    ind = head.group(1)
    w, h = round(332 * a.scale), round(252 * a.scale)
    t = (t[:head.start()] + '<local:WrapListBox Style="{StaticResource H_Style_FullScreenCarousel}"\n'
         + f'{ind}ItemWidth="{w}"\n{ind}ItemHeight="{h}"' + t[head.end():])   # no comment here: still inside the start tag
    anchor = t.index('<local:WrapListBox.ItemContainerStyle>', head.start())
    lead = t[t.rindex('\n', 0, anchor) + 1:anchor]
    tmpl = (f'<local:WrapListBox.ItemTemplate><DataTemplate> <!-- {MARK} stock tile, scaled {a.scale:g} -->\n'
            f'{lead}    <Decorator Width="332" Height="252" HorizontalAlignment="Left" VerticalAlignment="Top">\n'
            f'{lead}        <Decorator.LayoutTransform><ScaleTransform ScaleX="{a.scale:g}" ScaleY="{a.scale:g}" /></Decorator.LayoutTransform>\n'
            f'{lead}        <ContentControl Content="{{Binding}}" Focusable="False" ContentTemplate="{{StaticResource A_DataTemplate_CarSelectCarouselItem}}" />\n'
            f'{lead}    </Decorator></DataTemplate></local:WrapListBox.ItemTemplate>\n{lead}')
    t = t[:anchor] + tmpl + t[anchor:]
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(P, 'wb').write(data)
    print(f'{P}: slots {w}x{h} (scale {a.scale:g})')


if __name__ == '__main__':
    main()
