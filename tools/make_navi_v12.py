"""Navi v12: back to the build-436 look (the one that looked great), keeping everything since.

  rows     three boxes again: GPS / COMMS / FORZALINK. COMMS is its own row with the bars and 5G (the layout tool shows
           it in the full navi and moves FORZALINK, the options, the comet and the distance chip down a row). Each row
           has a square bullet, a label in Horizon_A with wide tracking (GPS: / COMMS: / FORZALINK:) and a purple
           ACTIVE on the right; the GPS terminal boot, the dish, the bars and the key stay. Boxes are 178 wide (436 was
           190; the radar ring sits in the top-right corner now) with 436's soft white frame.
  title    VIBELINK// in Horizon_A, 436's spacing; outline, slide, ONLINE and trails stay. Build line in the same face.
  N        the radar's N is 1.5x, purple #9B30FF with a thin black edge (was amber)
  you      your chevron is purple too, on the map and on the radar (lit face purple-to-white, shaded face purple)

Run on the committed minimap zip (after make_navi_v11.py), then set_minimap_layout.py Standard, set_minimap_marker.py
Chevron (redraws the marker in purple) and set_brand.py. Refuses twice.  python -I tools/make_navi_v12.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v12'
RADAR = 'Controls/HUDProximityRadarControl.xaml'
PURPLE = '#FF9B30FF'
LIT = '#FFB466FF'                # 70% purple, 30% white
BOX_W = 178                      # stack units of content (box = +14)
ROW_FONT = 'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24"'
OLD_ROW_FONT = 'FontFamily="Horizon_C" CapHeight="7.68" TrackingAdjust="-0.02"'
K = 0.6216                       # the FORZALINK row's own scale
TITLE_CAP = 11.5
TITLE_W = 83                     # VIBELINK// at Horizon_A 11.5 / 0.08 is ~78.7 wide (glyph widths from Fonts.zip) + the old gap
EDGE = 'Effect="{StaticResource VCCC_Effect_TextEdge}"'


def once(t, a, b, what=''):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}) {what}: {a[:110]}')
    return t.replace(a, b)


def g(v):
    return f'{round(v, 3):g}'


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v11' not in t:
        raise SystemExit('needs make_navi_v11.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')

    # --- GPS and COMMS rows
    s = t.index('<Grid x:Name="VCCC_Status"')
    e = t.index('<Decorator x:Name="BottomButtons"', s)
    seg = t[s:e]
    seg = once(seg, 'x:Name="VCCC_Status" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="14,29,0,0" Width="112"',
               f'x:Name="VCCC_Status" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="14,29,0,0" Width="{BOX_W}"', 'gps width')
    seg = once(seg, 'x:Name="VCCC_Comms" Visibility="Collapsed" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="14,54,0,0" Width="112"',
               f'x:Name="VCCC_Comms" Visibility="Collapsed" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="14,54,0,0" Width="{BOX_W}"', 'comms width')
    n = seg.count('<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeHair}" Color="#FF000000" Margin="-7,-5,-7,-5"/>')
    if n != 2:
        raise SystemExit(f'expected 2 box frames, got {n}')
    seg = seg.replace('<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeHair}" Color="#FF000000" Margin="-7,-5,-7,-5"/>',
                      f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeSquare2}}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/> <!-- {MARK}: 436 frame -->')
    nb = seg.count('Width="6" Height="6" Visibility="Collapsed"')
    seg = seg.replace('Width="6" Height="6" Visibility="Collapsed"', 'Width="6" Height="6"')   # bullets back
    ngap = seg.count('<Grid Margin="0" VerticalAlignment="Center"> <!-- navi v4.9: ACTiVE once')
    if ngap < 1:
        raise SystemExit('gps text gap not found')
    seg = seg.replace('<Grid Margin="0" VerticalAlignment="Center"> <!-- navi v4.9: ACTiVE once', '<Grid Margin="7,0,0,0" VerticalAlignment="Center"> <!-- navi v4.9: ACTiVE once')
    seg, nc = re.subn(r'Margin="0" Text="COMMS//"', 'Margin="7,0,0,0" Text="COMMS//"', seg)
    seg, no = re.subn(r'(Text="GPS// OFFLINE"[^>]*?)Margin="0"', r'\1Margin="7,0,0,0"', seg)
    nf = seg.count(OLD_ROW_FONT)
    seg = seg.replace(OLD_ROW_FONT, ROW_FONT)
    seg, ng = re.subn(r'(<local:FZTextBlock[^>]*?Text="(?:GPS|COMMS)//")', lambda m: m.group(1), seg)
    for a, b in (('Text="GPS// OFFLINE"', 'Text="GPS: OFFLINE"'), ('Text="GPS//"', 'Text="GPS:"'), ('Text="COMMS//"', 'Text="COMMS:"')):
        seg = seg.replace(a, b)
    # COMMS: a purple ACTIVE on the right, clear of the bars and 5G
    a = (f'<local:FZTextBlock Margin="7,0,0,0" Text="COMMS:" {ROW_FONT} Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" {EDGE}/>\n'
         '                            </StackPanel>\n')
    if seg.count(a) != 2:   # the online row and its copy under the hold
        raise SystemExit(f'comms rows: {seg.count(a)}')
    seg = seg.replace(a, a + f'                            <local:FZTextBlock Text="ACTIVE" {ROW_FONT} Color="{PURPLE}" HorizontalAlignment="Right" Margin="0,0,46,0" '
                      f'VerticalAlignment="Center" {EDGE}/> <!-- {MARK} -->\n')
    t = t[:s] + seg + t[e:]
    print(f'rows: bullets {nb}, font swaps {nf}, comms gaps {nc}, offline gaps {no}')

    # --- FORZALINK row (the game's chat button)
    s = t.index('<Decorator x:Name="BottomButtons"')
    e = t.index('</Decorator>\n', t.index('x:Name="ControllerButtonControl_QuickChat"', s))
    seg = t[s:e]
    seg = once(seg, '<ColumnDefinition Width="202.7"/>', f'<ColumnDefinition Width="{g((BOX_W + 14) / K)}"/>', 'link width')
    seg = once(seg, 'Margin="11.3,0,0,0"\n    									        Style="{StaticResource A_Style_FrameworkElement_QuickChat_Container}" >',
               'Margin="11.3,0,0,0"\n    									        Style="{StaticResource A_Style_FrameworkElement_QuickChat_Container}" >\n'
               f'                                        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Width="{g(6 / K)}" Height="{g(6 / K)}" Color="#FFFFFFFF" '
               f'VerticalAlignment="Center" Margin="0,0,{g(7 / K)},0"/> <!-- {MARK}: bullet -->', 'link bullet')
    seg = once(seg, 'Text="COMMS//" FontFamily="Horizon_C" Color="#FFFFFFFF" TrackingAdjust="-0.02" CapHeight="12.355"',
               f'Text="FORZALINK:" FontFamily="Horizon_A" Color="#FFFFFFFF" TrackingAdjust="0.24" CapHeight="{g(9 / K)}"', 'link text')
    bars = '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,44,0" IsHitTestVisible="False"> <!-- vibeLiNK navi v8: bars'
    seg = once(seg, bars,
               f'<local:FZTextBlock Text="ACTIVE" FontFamily="Horizon_A" CapHeight="{g(9 / K)}" TrackingAdjust="0.24" Color="{PURPLE}" HorizontalAlignment="Right" '
               f'VerticalAlignment="Center" Margin="0,0,60,0" IsHitTestVisible="False" {EDGE}/> <!-- {MARK} -->\n'
               + bars.replace('IsHitTestVisible="False">', 'IsHitTestVisible="False" Visibility="Collapsed">'), 'link bars')
    t = t[:s] + seg + t[e:]

    # --- title
    s = t.index('<Grid x:Name="VCCC_Label"')
    e = t.index('x:Name="VCCC_BrandText"', s)
    e = t.index('/>', e) + 2
    seg = t[s:e]
    old = 'Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="8.448" TrackingAdjust="-0.02"'
    nt = seg.count(old)
    if nt < 10:
        raise SystemExit(f'title copies: {nt}')
    seg = seg.replace(old, f'Text="VIBELINK//" FontFamily="Horizon_A" CapHeight="{TITLE_CAP}" TrackingAdjust="0.08"')
    seg, nm = re.subn(r'<Grid HorizontalAlignment="Left" Margin="66,-16\.8,0,0"', f'<Grid HorizontalAlignment="Left" Margin="{TITLE_W},-16.8,0,0"', seg)
    if nm != 1:
        raise SystemExit('build line spot not found once')
    seg, nbr = re.subn(r'(x:Name="VCCC_BrandText" Style="[^"]*" Text="[^"]*" )FontFamily="Horizon_C" CapHeight="5\.4" TrackingAdjust="-0\.02"',
                       r'\1FontFamily="Horizon_A" CapHeight="6.5" TrackingAdjust="0.3"', seg)
    if nbr != 1:
        raise SystemExit('build text not found once')
    t = t[:s] + seg + t[e:]
    print('title copies:', nt)

    # --- radar N: 1.5x, purple, thin black edge
    s = t.index('<!-- navi v4.0: N with a black outline -->')
    e = t.index('</Grid>', s)
    seg = t[s:e]
    seg = seg.replace('CapHeight="8.96"', 'CapHeight="13.44"').replace('Color="#FFFFB000"', f'Color="{PURPLE}"')
    seg = re.sub(r'TranslateTransform X="(-?)1\.5" Y="0"', r'TranslateTransform X="\g<1>0.75" Y="0"', seg)
    seg = re.sub(r'TranslateTransform X="0" Y="(-?)1\.5"', r'TranslateTransform X="0" Y="\g<1>0.75"', seg)
    seg = re.sub(r'TranslateTransform X="(-?)1" Y="(-?)1"', r'TranslateTransform X="\g<1>0.55" Y="\g<2>0.55"', seg)
    if seg.count('13.44') != 9 or PURPLE not in seg or '1.5' in seg:
        raise SystemExit('radar N edit off')
    t = t[:s] + seg + t[e:]
    w = t.rindex('<Grid Width="16" Height="16" HorizontalAlignment="Center" VerticalAlignment="Center">', 0, s)
    t = t[:w] + '<Grid Width="22" Height="22" HorizontalAlignment="Center" VerticalAlignment="Center">' + t[w + len('<Grid Width="16" Height="16" HorizontalAlignment="Center" VerticalAlignment="Center">'):]

    t = link_frame(t)
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v12.py) -->' + t[i:]
    return t.replace('\n', nl)


LINK_HAIR = ('<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeLinkHair" '
             'BasedOn="{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}" CornerRadius="0,0,0,0" Thickness="1.03"/>')


def link_frame(t):
    """FORZALINK's box gets the same soft white frame as GPS / COMMS (2 stack units = 3.217 in the row's 0.6216 scale)."""
    t = once(t, LINK_HAIR, LINK_HAIR + '\n            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeLink2" '
             f'BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}" CornerRadius="0,0,0,0" Thickness="{g(2 / K)}"/> <!-- {MARK} -->', 'link preset')
    s = t.index('x:Name="ChatButton"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = once(t[s:e], '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeLinkHair}" Color="#FF000000"/>',
               f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeLink2}}" Color="#59FFFFFF"/> <!-- {MARK}: 436 frame -->', 'link frame')
    return t[:s] + seg + t[e:]


def radar(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '#FFFFC233', LIT, 'radar lit face')
    t = once(t, '#FFDB9600', PURPLE, 'radar shaded face')
    return t.replace('<UserControl.Resources>', f'<UserControl.Resources>\n        <!-- {MARK}: your car purple -->', 1)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {mv.HUD: mv.edit(f, mv.HUD, hud), RADAR: mv.edit(f, RADAR, radar)}
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('navi v12 done:', z)


if __name__ == '__main__':
    main()
