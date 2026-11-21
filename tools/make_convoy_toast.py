"""The game's pop-up banner ("X Has Joined the Convoy", invites...) moves from top centre to just right of the
minimap, tucked into the map's bottom-right corner (clear of the compass), at 50% size.

It lives in Scenes/Anthem/A_NotificationLayer.xaml, a page of its own (not the HUD). That page spans the whole
screen (its root stretches), and its units come out at ~1 px each on a 3840-wide screen: the stock banner's
Margin 0,43 sat 42 px down, and my first try at top 635 landed ~650 px down (over the convoy list, not beside the
map). So the spot is in screen pixels / (width / 3840):
    3840x1600: text-only banner (the themes drop the profile picture) ~199 x 57 px at 50%, right edge 10 px inside
               the map (~466), bottom 10 px above the map bottom (map block now 19 up: ~1571); the 488,935 try
               landed ~10 px left / 17 px higher than aimed, so that's added back  ->  277, 1531
    16:9 (any size, 66% HUD scale): 403, 2058   (worked out the same way, not seen in game)
The installer bakes the pair per screen (Mod-Menu $ToastPos).

Every pop-up uses this spot, invites with a button prompt included. Only alignment, margin and a shrink change.

Writes a loose copy into VCCC-Minimap (the minimap's UI.zip carries the stock page; the loose file wins).

python -I tools/make_convoy_toast.py [--left 488] [--top 935] [--scale 0.75]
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
    ap.add_argument('--left', type=float, default=277, help='page units from the screen left (277 at 3840x1600, 403 on 16:9)')
    ap.add_argument('--top', type=float, default=1531, help='page units from the top (1531 at 3840x1600, 2058 on 16:9)')
    ap.add_argument('--scale', type=float, default=0.5)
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
