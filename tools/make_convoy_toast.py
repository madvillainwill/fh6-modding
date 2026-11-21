"""The game's pop-up banner ("X Has Left the Convoy", invites...) moves from top centre to just right of the
minimap, level with the map's top edge, at 75% size.

It lives in Scenes/Anthem/A_NotificationLayer.xaml, a page of its own (not the HUD), drawn in the game's 16:9
box. Only its own alignment, margin and a shrink change, so it never leaves that box: on 3840x1600 the box's left
edge sits ~27 page units right of the map, which is exactly where it lands with --left 0. On a 16:9 screen
there's no spare room each side, so the installer bakes --left 321 there (map 7 + 460 HUD units at 66% HUD scale
= ~309 page units, plus a gap). The top is the same on every screen: the map top is ~672 HUD units up = 445 page
units, 1080 - 445 = 635.

Every pop-up uses this spot, invites with a button prompt included.

Writes a loose copy into VCCC-Minimap (the minimap's UI.zip carries the stock page; the loose file wins).

python -I tools/make_convoy_toast.py [--left 0] [--top 635] [--scale 0.75]
"""
import argparse
import os
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
ENTRY = 'Scenes/Anthem/A_NotificationLayer.xaml'
OUT = os.path.join(MOD, 'mediapc', 'UI', *ENTRY.split('/'))
MARK = 'vibeLiNK toast'

STOCK = '''            <local:NotificationPopupControl HUDData.Type="HUDStatusNotificationPopup"
                                            HorizontalAlignment="Center"
                                            VerticalAlignment="Top"
                                             Margin="0,43,0,0"
                                             Style="{StaticResource A_Style_FrameworkElement_NotificationPopupControl}" />'''


def new(left, top, scale):
    return (f'''            <!-- {MARK}: beside the minimap, level with its top, smaller (tools\\make_convoy_toast.py) -->
            <local:NotificationPopupControl HUDData.Type="HUDStatusNotificationPopup"
                                            HorizontalAlignment="Left"
                                            VerticalAlignment="Top"
                                             Margin="{left:g},{top:g},0,0"
                                             RenderTransformOrigin="0,0"
                                             Style="{{StaticResource A_Style_FrameworkElement_NotificationPopupControl}}">
                <local:NotificationPopupControl.RenderTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}"/></local:NotificationPopupControl.RenderTransform>
            </local:NotificationPopupControl>''')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--left', type=float, default=0, help='page units from the 16:9 box left edge (0 on 21:9, 321 on 16:9)')
    ap.add_argument('--top', type=float, default=635, help='page units from the top (635 = level with the map top)')
    ap.add_argument('--scale', type=float, default=0.75)
    a = ap.parse_args()
    raw = zipfile.ZipFile(os.path.join(MOD, 'mediapc', 'UI.zip')).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if t.count(STOCK) != 1:
        raise SystemExit('stock pop-up element not found (game update?)')
    t = t.replace(STOCK, new(a.left, a.top, a.scale))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {os.path.relpath(OUT, ROOT)}: left {a.left:g}, top {a.top:g}, scale {a.scale:g}')


if __name__ == '__main__':
    main()
