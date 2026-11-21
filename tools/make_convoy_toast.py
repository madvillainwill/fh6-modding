"""The notification layer (Scenes/Anthem/A_NotificationLayer.xaml), two things on it:

- Pop-up banner ("X Has Joined the Convoy", invites...): tucked into the minimap's bottom-right corner, the mirror
  image of the compass ring in the bottom-left. Same 21-unit inset from the map's right and bottom edges as the ring
  has from the left and bottom. Half size (any smaller and the text gets hard to read; at half size it's a bit wider
  than the ring, 190 vs 161). The themes' banner keeps an empty 35-unit row under the body for the auto-drive
  warning, so the box drops by that row and the body's bottom lines up with the ring's. It's right-aligned in a box
  that ends at that spot, so a long name grows the banner to the left, into the map; MaxWidth stops it 7 short of the
  ring, so it never covers the ring or the N.
- FPS counter (the game's own, VideoStats.FPS; stock top-right in Horizon D): bottom-right, on the same 19-unit
  baseline as the minimap's bottom, 7 units left of whatever is widest there: the speedo (even the electric dial) or
  the telemetry table (the HUD hides while telemetry is open, this page doesn't). Smaller, Horizon A with the LINK
  lettering's tracking, white at 60% with a thin black edge, no box.

The page's root stretches over the whole screen like the HUD's, so its units are HUD units from the screen's corners
(the stock banner's 43 down sat 42 px down at 3840x1600, 66% UI). That's why these spots hold on any screen: the map
is anchored bottom-left, the speedo bottom-right. The installer still re-bakes the banner's spot per screen
(Mod-Menu $ToastPos) so a measured nudge can go in later without a rebuild.

Writes a loose copy into VCCC-Minimap (the minimap's UI.zip carries the stock page; the loose file wins). Reads the
map's size from that zip, the ring from tools/make_radar.py and the speedo scale from VCCC-DarkMode's A_Hud.xaml.

python -I tools/make_convoy_toast.py [--scale N] [--fps-cap 11] [--fps-gap 7]
"""
import argparse
import math
import os
import re
import sys
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_radar import RING_LEFT, RING_BOTTOM, SCALE as RADAR_SCALE  # noqa: E402
from make_telemetry import WIDTH as TELE_W, PAD as TELE_PAD  # noqa: E402

MOD = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
ENTRY = 'Scenes/Anthem/A_NotificationLayer.xaml'
OUT = os.path.join(MOD, 'mediapc', 'UI', *ENTRY.split('/'))
HUD = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
TELE = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
MARK = 'vibeLiNK toast'

RADAR_SIZE = 186        # A_Radar_Size (stock HUDProximityBlindspotControl)
BANNER_MIN_W = 380      # A_Double_NotificationPopup_MinWidth (NotificationPopupControl, stock and themes)
BANNER_SCALE = 0.5      # smallest size the banner text still reads at
WARN_ROW = 35           # the themes' empty auto-drive warning row under the banner body
RING_GAP = 7            # how close a long banner may get to the ring
TELE_GRID_RIGHT = 82    # telemetry page grid's right margin; the table's own margin goes on top of it
ELECTRIC_W = 345        # A_Double_Speedo_Electric_Width, the widest speedo (analog is 288)
FPS_BOTTOM = 19         # the minimap's bottom inset
EDGE = '<DropShadowEffect ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'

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
    return (f'''            <!-- {MARK}: mirrors the compass ring in the minimap's bottom-right corner (tools\\make_convoy_toast.py) -->
            <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="{right:g}" Margin="0,0,0,{bottom:g}">
                <local:NotificationPopupControl HUDData.Type="HUDStatusNotificationPopup"
                                                HorizontalAlignment="Right"
                                                VerticalAlignment="Bottom"
                                                MaxWidth="{max_w:g}"
                                                Style="{{StaticResource A_Style_FrameworkElement_NotificationPopupControl}}">
                    <local:NotificationPopupControl.LayoutTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}"/></local:NotificationPopupControl.LayoutTransform>
                </local:NotificationPopupControl>
            </Grid>''')


def fps(right, cap):
    return (f'''            <!-- vibeLiNK fps: bottom-right on the map's baseline, left of the speedo (tools\\make_convoy_toast.py) -->
            <local:FZTextBlock
                Visibility="{{Binding VideoStats.Visible, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}, FallbackValue=Collapsed}}"
                Text="{{Binding VideoStats.FPS}}"
                Style="{{StaticResource A_Style_Text_Dialogue}}"
                Margin="0,0,{right:g},{FPS_BOTTOM}"
                VerticalAlignment="Bottom"
                HorizontalAlignment="Right"
                FontFamily="Horizon_A" CapHeight="{cap:g}" TrackingAdjust="0.24" Color="#FFFFFFFF" Opacity="0.6">
                <local:FZTextBlock.Effect>{EDGE}</local:FZTextBlock.Effect>
            </local:FZTextBlock>''')


def map_box(zf):
    t = zf.read('Controls/HUDAnnaControl.xaml').decode('utf-8-sig')
    w = re.findall(r'<System:Double x:Key="A_Double_Map_Width">([\d.]+)<', t)
    m = re.findall(r'x:Name="UserControl"\s+HorizontalAlignment="Left"\s+VerticalAlignment="Bottom"\s+Margin="([\d.]+),0,0,([\d.]+)"', t)
    if len(w) != 1 or len(m) != 1:
        raise SystemExit(f'minimap size / root margin not found ({len(w)}, {len(m)})')
    return float(m[0][0]), float(m[0][1]), float(w[0])


def speedo_scale():
    try:
        t = open(HUD, encoding='utf-8-sig').read()
    except OSError:
        return 1.2
    s = re.findall(r'<ScaleTransform ScaleX="([\d.]+)" ScaleY="[\d.]+"/></local:HUDSpeedometerControl\.RenderTransform>', t)
    return float(s[0]) if len(s) == 1 else 1.2


def telemetry_box():
    """right inset + width of the telemetry table, in units (falls back to make_telemetry's defaults)"""
    inset, scale = 7, 1.5625
    try:
        t = open(TELE, encoding='utf-8-sig').read()
        m = re.search(r'<!-- vibeLiNK telemetry: one table[^\n]*\n\s*<Grid HorizontalAlignment="Right" VerticalAlignment="Bottom" '
                      r'Margin="0,0,(-?[\d.]+),-?[\d.]+".*?<ScaleTransform ScaleX="([\d.]+)"', t, re.S)
        if m:
            inset, scale = TELE_GRID_RIGHT + float(m.group(1)), float(m.group(2))
    except OSError:
        pass
    return inset + (TELE_W + 2 * TELE_PAD) * scale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=float, default=BANNER_SCALE, help='banner size')
    ap.add_argument('--fps-cap', type=float, default=11, help='FPS text cap height in units')
    ap.add_argument('--fps-gap', type=float, default=7, help='units between the FPS text and the speedo')
    a = ap.parse_args()
    zf = zipfile.ZipFile(os.path.join(MOD, 'mediapc', 'UI.zip'))
    map_left, map_bottom, map_w = map_box(zf)
    ring = RADAR_SIZE * RADAR_SCALE
    inset_x, inset_y = RING_LEFT - map_left, RING_BOTTOM - map_bottom      # ring inside the map: 21, 21
    right = round(map_left + map_w - inset_x, 1)                            # banner's right edge, from the screen left
    scale = a.scale
    bottom = round(map_bottom + inset_y - WARN_ROW * scale, 1)              # the body's bottom, not the empty row's
    max_w = int((right - (RING_LEFT + ring) - RING_GAP) / scale)            # full-size units, before the scale
    fps_right = math.ceil(max(ELECTRIC_W * speedo_scale(), telemetry_box()) + a.fps_gap)

    raw = zf.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    for old, what in ((STOCK, 'pop-up'), (STOCK_FPS, 'FPS counter')):
        if t.count(old) != 1:
            raise SystemExit(f'stock {what} element not found (game update?)')
    t = t.replace(STOCK, banner(right, bottom, scale, max_w)).replace(STOCK_FPS, fps(fps_right, a.fps_cap))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {os.path.relpath(OUT, ROOT)}: banner right edge {right:g}, bottom {bottom:g}, scale {scale:g} '
          f'(ring {ring:.1f}, banner {BANNER_MIN_W * scale:.1f}-{max_w * scale:.1f} wide); FPS right {fps_right}, bottom {FPS_BOTTOM}, cap {a.fps_cap:g}')


if __name__ == '__main__':
    main()
