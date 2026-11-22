"""The notification layer (Scenes/Anthem/A_NotificationLayer.xaml), two things on it:

- Pop-up banner ("X Has Joined the Convoy", invites...): flush in the minimap's bottom-right corner, the mirror image
  of the bottom-left one (FPS counter, compass ring above it): same 21-unit corner inset from the map's right and
  bottom edges (make_radar.CORNER, the ring's left inset). 0.6x (was 0.5, a bit small to read). The themes' banner
  keeps an empty 35-unit row under the body for the auto-drive warning, so the box drops by that row and the body's
  bottom sits on the inset. It's right-aligned in a box that ends at that spot, so a long name grows the banner to the
  left, into the map; MaxWidth stops it 7 short of the ring, so it never covers the ring or the N. A soft violet glow
  round it (DropShadowEffect, static: the show / hide storyboards live in the themes' template and only animate
  opacity and the 3D flip, no known-safe way to pulse an effect from there).
- FPS counter (the game's own, VideoStats.FPS; stock top-right in Horizon D): in the minimap's bottom-left corner,
  under the compass ring, at the same 21 inset as the ring's left edge (make_radar moves the ring up to make room).
  It sits in a box exactly the map's size and spot, so it follows the map if that ever moves or grows. Small and
  readable: Horizon A cap 10, tracking 0.08 like the wordmark, white at 90%, same thin black edge, no box.

The page's root stretches over the whole screen like the HUD's, so its units are HUD units from the screen's corners
(the stock banner's 43 down sat 42 px down at 3840x1600, 66% UI). That's why these spots hold on any screen: the map
is anchored bottom-left. The installer still re-bakes the banner's spot per screen
(Mod-Menu $ToastPos) so a measured nudge can go in later without a rebuild.

Writes a loose copy into VCCC-Minimap (the minimap's UI.zip carries the stock page; the loose file wins). Reads the
map's size and spot from that zip and the ring from tools/make_radar.py.

python -I tools/make_convoy_toast.py [--scale N] [--fps-cap 10]
"""
import argparse
import os
import re
import sys
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_radar import RING_LEFT, CORNER, FPS_CAP, MAP_LEFT, SCALE as RADAR_SCALE  # noqa: E402

MOD = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
ENTRY = 'Scenes/Anthem/A_NotificationLayer.xaml'
OUT = os.path.join(MOD, 'mediapc', 'UI', *ENTRY.split('/'))
MARK = 'vibeLiNK toast'

RADAR_SIZE = 186        # A_Radar_Size (stock HUDProximityBlindspotControl)
BANNER_MIN_W = 380      # A_Double_NotificationPopup_MinWidth (NotificationPopupControl, stock and themes)
BANNER_SCALE = 0.6      # 0.5 was readable but small
WARN_ROW = 35           # the themes' empty auto-drive warning row under the banner body
RING_GAP = 7            # how close a long banner may get to the ring
FPS_LEFT = 44.5          # 24.4 (the map's visible left edge) + 20.1 (the telemetry table's label inset)
FPS_BOTTOM_INSET = 23    # inside the map, just under the telemetry's E-BRAKE row (which sits 20.1 up) so they never overlap
EDGE = '<DropShadowEffect ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'
GLOW = '<DropShadowEffect ShadowDepth="0" BlurRadius="16" Color="#59C9A6FF"/>'   # soft light violet, low alpha

STOCK = '''            <local:NotificationPopupControl HUDData.Type="HUDStatusNotificationPopup"
                                            HorizontalAlignment="Center"
                                            VerticalAlignment="Top"
                                             Margin="0,43,0,0"
                                             Style="{StaticResource A_Style_FrameworkElement_NotificationPopupControl}" />'''

# built line by line: the stock lines end in a space, and editors like to eat those
STOCK_FPS = '\n'.join([
    '            <local:FZTextBlock ',
    '                Visibility="{Binding VideoStats.Visible, Converter={StaticResource A_FZBooleanToVisibilityConverter}, FallbackValue=Collapsed}"',
    '                Text="{Binding VideoStats.FPS}" ',
    '                Style="{StaticResource A_Style_Text_Dialogue}"',
    '                Margin="5"',
    '                VerticalAlignment="Top" ',
    '                HorizontalAlignment="Right"',
    '                FontFamily="Horizon_D_tf" />'])


def banner(right, bottom, scale, max_w):
    # Mod-Menu's Update-ScreenLayout rewrites Width/Margin on the Grid line right under the comment: keep them together
    return (f'''            <!-- {MARK}: flush in the minimap's bottom-right corner, mirrors the bottom-left (tools\\make_convoy_toast.py) -->
            <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="{right:g}" Margin="0,0,0,{bottom:g}">
                <local:NotificationPopupControl HUDData.Type="HUDStatusNotificationPopup"
                                                HorizontalAlignment="Right"
                                                VerticalAlignment="Bottom"
                                                MaxWidth="{max_w:g}"
                                                Style="{{StaticResource A_Style_FrameworkElement_NotificationPopupControl}}">
                    <local:NotificationPopupControl.LayoutTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}"/></local:NotificationPopupControl.LayoutTransform>
                    <local:NotificationPopupControl.Effect>{GLOW}</local:NotificationPopupControl.Effect>
                </local:NotificationPopupControl>
            </Grid>''')


def fps(left, bottom, w, h, cap):
    # inside the map's bottom-left, lined up with the telemetry's labels and just under their last row (E-BRAKE):
    # this layer has no HUD frame, so the map's visible left edge is 24.4 and the labels sit 20.1 further in
    return (f"""            <!-- vibeLiNK fps: the minimap's bottom-left, just under where E-BRAKE sits on the telemetry page (tools\\make_convoy_toast.py) -->
            <local:FZTextBlock
                Visibility="{{Binding VideoStats.Visible, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}, FallbackValue=Collapsed}}"
                Text="{{Binding VideoStats.FPS}}"
                Style="{{StaticResource A_Style_Text_Dialogue}}"
                Margin="{FPS_LEFT:g},0,0,{FPS_BOTTOM_INSET:g}"
                VerticalAlignment="Bottom"
                HorizontalAlignment="Left"
                IsHitTestVisible="False"
                FontFamily="Horizon_A" CapHeight="{cap:g}" TrackingAdjust="0.08" Color="#E6FFFFFF">
                <local:FZTextBlock.Effect>{EDGE}</local:FZTextBlock.Effect>
            </local:FZTextBlock>""")


def map_box(zf):
    t = zf.read('Controls/HUDAnnaControl.xaml').decode('utf-8-sig')
    w = re.findall(r'<System:Double x:Key="A_Double_Map_Width">([\d.]+)<', t)
    h = re.findall(r'<System:Double x:Key="A_Double_Map_Height">([\d.]+)<', t)
    m = re.findall(r'x:Name="UserControl"\s+HorizontalAlignment="Left"\s+VerticalAlignment="Bottom"\s+Margin="([\d.]+),0,0,([\d.]+)"', t)
    if len(w) != 1 or len(h) != 1 or len(m) != 1:
        raise SystemExit(f'minimap size / root margin not found ({len(w)}, {len(h)}, {len(m)})')
    return float(m[0][0]), float(m[0][1]), float(w[0]), float(h[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=float, default=BANNER_SCALE, help='banner size')
    ap.add_argument('--fps-cap', type=float, default=FPS_CAP, help='FPS text cap height in units (make_radar leaves room for this)')
    a = ap.parse_args()
    zf = zipfile.ZipFile(os.path.join(MOD, 'mediapc', 'UI.zip'))
    map_left, map_bottom, map_w, map_h = map_box(zf)
    ring = RADAR_SIZE * RADAR_SCALE
    if map_left != MAP_LEFT:
        raise SystemExit(f'map left {map_left:g} in the zip, make_radar assumes {MAP_LEFT:g}')
    right = round(map_left + map_w - CORNER, 1)                             # banner's right edge, from the screen left
    scale = a.scale
    bottom = round(map_bottom + CORNER - WARN_ROW * scale, 1)               # the body's bottom, not the empty row's
    max_w = int((right - (RING_LEFT + ring) - RING_GAP) / scale)            # full-size units, before the scale

    raw = zf.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    for old, what in ((STOCK, 'pop-up'), (STOCK_FPS, 'FPS counter')):
        if t.count(old) != 1:
            raise SystemExit(f'stock {what} element not found (game update?)')
    t = t.replace(STOCK, banner(right, bottom, scale, max_w)).replace(STOCK_FPS, fps(map_left, map_bottom, map_w, map_h, a.fps_cap))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {os.path.relpath(OUT, ROOT)}: banner right edge {right:g}, bottom {bottom:g}, scale {scale:g} '
          f'(ring {ring:.1f}, banner {BANNER_MIN_W * scale:.1f}-{max_w * scale:.1f} wide); FPS in the map bottom-left ({map_w:g}x{map_h:g} at {map_left:g},{map_bottom:g}), inset {CORNER:g}, cap {a.fps_cap:g}')


if __name__ == '__main__':
    main()
