"""Compass (the installer's on/off pick, experimental), baked into a minimap UI.zip.

The strip itself is tools/make_navi_compass.py: heading ticks sliding with the car and a third copy of the off-screen
player arrows, 650 x 70 on screen, one grid line under the top edge, centred. It lives inside the minimap block, so its
offset depends on where the layout puts the map and on how wide the screen is; this works it out from the layout pick
(tools/set_minimap_layout.py geometry) and the screen pick, at UI scale 66% (the UI scale holders take care of the rest).

  on    shown, placed for that layout and screen
  bars  on, with the people as thick bars instead of dots (test): the arrow layer drawn three times side by side in a
        3-unit-tall view (so its ring flattens onto the middle line), stretched 10x tall
  off   hidden, back at the committed offset (so off is the committed file byte for byte)

python -I tools/set_minimap_compass.py <zip> on|bars|off [--layout Standard] [--screen 3840x1600|16:9] [--aspect 2560:1080]
  --aspect (the monitor's own pixel size) beats --screen: the HUD's size in units follows the real shape, and a 16:10 or
  2560x1080 screen isn't quite either preset.                                                      (--show: current state)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402
import set_minimap_layout as lay  # noqa: E402

HID = ' Visibility="Collapsed"'
OPEN = re.compile(r'<Grid x:Name="VCCC_Compass"( Visibility="Collapsed")?( Style="[^"]*")? Grid\.Column="0"')   # navi v14: hide-in-drone style
MOVE = re.compile(r'(<Grid x:Name="VCCC_Compass"[^>]*>(?:\s*<!--[^>]*-->)?\s*<Grid\.RenderTransform><TranslateTransform X=")(-?[\d.]+)(" Y=")(-?[\d.]+)("/>)')
W = 650.0                                               # the strip, map units (x1.25 on screen); navi v9: wider
CLASSIC_W, CLASSIC_H = 900.0, 30.0                      # the Classic layout's strip: wider and shorter
AMBER = '#FFFF8A00'                                     # the lit letters and heading mark (the amber chevron's shade)
BIG_CAP, BIG_TOP = 13.6, 1.0                             # the lit letters' size (the strip's letters are 9.6, 3 from the top)
SHOWN_LABEL = '<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="40"'
HIDDEN_LABEL = '<Grid Opacity="0" HorizontalAlignment="Left" VerticalAlignment="Top" Width="40"'
LIT_HALF, LIT_FULL = 110.0, 0.35                       # letters turn amber within 110 units of the middle, fully by 35% of that
NETWORK = 'Controls/HUDNetworkStatusControl.xaml'
ACCENT_START = '<!-- VML north highlight -->'
ACCENT_END = '<!-- /VML north highlight -->'
HUD_W = {'3840x1600': 3927.3, '16:9': 2909.1}           # HUD width in units at UI scale 66% (1600 / 0.9778, 1080 / 0.66)
HUD_H = 1636.4
TOP = 12.0                                              # one grid line under the top edge
DOTS_HEAD = '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_MiniMapAnchoredItems}"> <!-- the off-screen player arrows, a third copy -->'
BARS_TAG = '<!-- vibeLiNK compass bars (test) -->'
BAR_TALL, BAR_VIEW, BAR_SHIFTS = 10, 3, (-1.2, 0, 1.2)


def dots_span(t):
    a = t.find(DOTS_HEAD)
    if a < 0 or t.count(DOTS_HEAD) != 1:
        raise SystemExit('compass people layer not found once')
    b = t.index('</local:FZMaterial>', a) + len('</local:FZMaterial>')
    return a, b


def bars(dots):
    """The dots block -> three stretched copies (each with its own view controller name)."""
    out = []
    for i, dx in enumerate(BAR_SHIFTS):
        c = dots.replace('x:Name="VCCC_CompassView"', f'x:Name="VCCC_CompassView{i}"').replace('ElementName=VCCC_CompassView}', f'ElementName=VCCC_CompassView{i}}}')
        c = c.replace(DOTS_HEAD, f'<local:FZMaterial Style="{{StaticResource A_Style_FZMaterial_MiniMapAnchoredItems}}" Height="{BAR_VIEW}" VerticalAlignment="Center" '
                      f'RenderTransformOrigin="0.5,0.5"><local:FZMaterial.RenderTransform><TransformGroup><ScaleTransform ScaleY="{BAR_TALL}"/>'
                      f'<TranslateTransform X="{g(dx)}"/></TransformGroup></local:FZMaterial.RenderTransform>')
        out.append(c)
    return f'<Grid IsHitTestVisible="False"> {BARS_TAG}' + chr(10) + chr(10).join(out) + chr(10) + '</Grid>'


def g(v):
    return f'{round(v, 3):g}'


def hud_size(screen, aspect=None):
    """HUD width and height in units at UI scale 66%: S = 0.66 * min(W/1920, H/1080) px per unit."""
    if aspect:
        w, h = aspect
        s = 0.66 * min(w / 1920, h / 1080)
        return w / s, h / s
    return HUD_W[screen], HUD_H


def offset(layout, screen, aspect=None, width=W):
    p = lay.presets()[layout]
    geo = lay.geometry(p)
    hud_w, hud_h = hud_size(screen, aspect)
    dx = ((hud_w / 2 - width * lay.HOST_SCALE / 2) - geo['map_left']) / lay.HOST_SCALE
    dy = (TOP - (hud_h - geo['map_top'])) / lay.HOST_SCALE
    return dx, dy


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def compass_shape(text, active):
    if not active and ACCENT_START not in text:
        return text
    # Preserve the tick spacing. A wider window reveals more bearings.
    start = text.index('<Grid x:Name="VCCC_Compass"')
    end = text.index('<!-- your heading -->', start) + len('<!-- your heading -->')
    strip = text[start:end]
    if ACCENT_START in strip:
        a = strip.index(ACCENT_START)
        b = strip.index(ACCENT_END, a) + len(ACCENT_END)
        strip = strip[:a] + strip[b:]
    strip = strip.replace(HIDDEN_LABEL, SHOWN_LABEL)
    old = 'Width="650" Height="44" Margin="0,0,-190,0"'
    new = f'Width="{g(CLASSIC_W)}" Height="{g(CLASSIC_H)}" Margin="0,0,{g(460 - CLASSIC_W)},0"'
    for shape in (new, 'Width="730" Height="36" Margin="0,0,-270,0"'):   # this one, and the first Classic strip
        strip = strip.replace(shape, old)
    if old not in strip:
        raise ValueError('unknown compass dimensions')
    marker = re.compile(r'Width="(?:2|2\.8)" Height="14" Margin="0,0,0,3" Color="#(?:FF9B30FF|FFA38BC2|FFFFFFFF)"/> <!-- your heading -->')
    if len(marker.findall(strip)) != 1:
        raise ValueError('unknown compass heading marker')
    strip = marker.sub('Width="2.8" Height="14" Margin="0,0,0,3" Color="#FFFFFFFF"/> <!-- your heading -->' if active else
                       'Width="2" Height="14" Margin="0,0,0,3" Color="#FF9B30FF"/> <!-- your heading -->', strip)
    # N, E, S, W: white on the strip, amber as they come under the heading mark. Off = the committed purple N.
    cardinal = re.compile(r'<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="40" Margin="(-?[\d.]+),3,0,0">'
                          r'<local:FZTextBlock Text="([NESW])"[^>]+/></Grid>')
    colour = re.compile(r' Color="#[0-9A-F]{8}"')

    def paint(m, north, others):
        return colour.sub(f' Color="{north if m[2] == "N" else others}"', m[0], count=1)

    strip = cardinal.sub(lambda m: paint(m, '#FF9B30FF', '#FFFFFFFF'), strip)
    if active:
        strip = strip.replace(old, new, 1)
        strip = cardinal.sub(lambda m: paint(m, '#FFFFFFFF', '#FFFFFFFF'), strip)
        labels = list(cardinal.finditer(strip))
        if len(labels) != 13 or sum(m[2] == 'N' for m in labels) != 3:
            raise ValueError('compass must have three turns of N, E, S and W labels')
        move = re.search(r'<Grid.RenderTransform><TranslateTransform X="\{Binding NorthAngle,[^"]+"/></Grid.RenderTransform>', strip)[0]

        def fade(*stops):
            return ('<Grid.OpacityMask><LinearGradientBrush StartPoint="0,0" EndPoint="1,0">'
                    + ''.join(f'<GradientStop Offset="{g(o)}" Color="#{a}FFFFFF"/>' for o, a in stops)
                    + '</LinearGradientBrush></Grid.OpacityMask>')

        # A fixed centre window shows amber copies of the moving letters: white outside it, amber by the time a letter
        # reaches the middle third of the window. The heading mark does the same the other way round: a narrow fixed
        # slit looks at amber patches that ride along with the letters.
        half = LIT_HALF / CLASSIC_W
        window = fade((0.5 - half, '00'), (0.5 - half * LIT_FULL, 'FF'), (0.5 + half * LIT_FULL, 'FF'), (0.5 + half, '00'))
        patch = fade((0, '00'), (0.5 - 0.5 * LIT_FULL, 'FF'), (0.5 + 0.5 * LIT_FULL, 'FF'), (1, '00'))
        # The letters also grow: the strip's own N, E, S, W go invisible, a copy at the normal size shows everywhere but
        # the middle, and a bigger amber copy shows only in the middle, so one fades into the other on the way in.
        outside = fade((0, 'FF'), (0.5 - half, 'FF'), (0.5 - half * LIT_FULL, '00'), (0.5 + half * LIT_FULL, '00'), (0.5 + half, 'FF'), (1, 'FF'))
        small = ''.join(m[0] for m in labels)
        accents = ''.join(colour.sub(f' Color="{AMBER}"', m[0], count=1).replace('CapHeight="9.6"', f'CapHeight="{g(BIG_CAP)}"')
                          .replace(f'Margin="{m[1]},3,0,0"', f'Margin="{m[1]},{g(BIG_TOP)},0,0"') for m in labels)
        strip = cardinal.sub(lambda m: m[0].replace(SHOWN_LABEL, HIDDEN_LABEL, 1), strip)
        marker_width = 2.8
        spots = ''.join(f'<Grid Width="{g(2*LIT_HALF)}" Height="14" HorizontalAlignment="Left" Margin="{g(float(m[1])+20-LIT_HALF)},0,0,0">'
                        + patch + f'<local:FZMaterial Color="{AMBER}"/></Grid>' for m in labels)
        overlay = (ACCENT_START + '<Grid ClipToBounds="True">' + outside + '<Grid Width="3900" HorizontalAlignment="Left">'
                   + move + small + '</Grid></Grid>'
                   + '<Grid ClipToBounds="True">' + window + '<Grid Width="3900" HorizontalAlignment="Left">'
                   + move + accents + '</Grid></Grid>'
                   + f'<Grid Width="{marker_width}" Height="14" HorizontalAlignment="Center" VerticalAlignment="Bottom" Margin="0,0,0,3" ClipToBounds="True">'
                   + f'<Canvas><Grid Canvas.Left="{g((marker_width-CLASSIC_W)/2)}" Width="3900" Height="14">'
                   + move + spots + '</Grid></Canvas></Grid>' + ACCENT_END)
        strip = strip.replace('<!-- your heading -->', overlay + '<!-- your heading -->')
    text = text[:start] + strip + text[end:]
    # heading 0 puts a label's centre (1950 on the strip) under the middle of the window
    text, count = re.subn(r'(x:Key="VCCC_Converter_CompassX" Scale="-3\.611" Add=")-[\d.]+(")',
                          lambda m: m[1] + g((CLASSIC_W if active else W) / 2 - 1950) + m[2], text)
    if count != 1:
        raise ValueError('unknown compass heading calibration')
    return text


def main():
    zpath = sys.argv[1]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(mv.HUD)
        network = f.read(NETWORK)
    t = raw.decode('utf-8-sig')
    o, m = list(OPEN.finditer(t)), list(MOVE.finditer(t))
    if len(o) != 1 or len(m) != 1:
        raise SystemExit('compass strip not found once (needs tools/make_navi_compass.py)')
    now = 'off' if o[0].group(1) else ('bars' if BARS_TAG in t else 'on')
    if '--show' in sys.argv:
        print(f'compass: {now}')
        return
    pick = (sys.argv[2] if len(sys.argv) > 2 else '').lower()
    if pick not in ('on', 'bars', 'off'):
        raise SystemExit('pick on, bars or off')
    layout, screen = arg('--layout', 'Standard'), arg('--screen', '3840x1600')
    if screen not in HUD_W:
        raise SystemExit('screen must be one of: ' + ', '.join(HUD_W))
    if layout not in lay.presets():
        raise SystemExit('unknown layout: ' + layout)
    aspect = None
    if '--aspect' in sys.argv:
        try:
            aw, ah = (float(x) for x in arg('--aspect', '').split(':'))
            aspect = (aw, ah) if aw > 0 and ah > 0 else None
        except ValueError:
            raise SystemExit('--aspect wants W:H, e.g. 2560:1080')
    active = layout == 'Classic' and pick != 'off'
    dx, dy = offset(layout, screen, aspect, CLASSIC_W if active else W) if pick != 'off' else offset('Standard', '3840x1600')
    if BARS_TAG in t:   # back to the dots first; bars are rebuilt from them
        a = t.index(f'<Grid IsHitTestVisible="False"> {BARS_TAG}')
        b = t.index('</Grid>', t.rindex('</local:FZMaterial>', a, t.index('<!-- navi v4.9: the whole navi stack 1.25x', a))) + len('</Grid>')
        blk = t[a:b]
        first = blk[blk.index('<local:FZMaterial'):blk.index('</local:FZMaterial>') + len('</local:FZMaterial>')]
        dots = first.replace('x:Name="VCCC_CompassView0"', 'x:Name="VCCC_CompassView"').replace('ElementName=VCCC_CompassView0}', 'ElementName=VCCC_CompassView}')
        dots = DOTS_HEAD + dots[dots.index('</local:FZMaterial.RenderTransform>') + len('</local:FZMaterial.RenderTransform>'):]
        t = t[:a] + dots + t[b:]
    if pick == 'bars':
        a, b = dots_span(t)
        t_people = t[:a] + bars(t[a:b]) + t[b:]
    else:
        t_people = t
    t2 = OPEN.sub(lambda mm: '<Grid x:Name="VCCC_Compass"' + (HID if pick == 'off' else '') + (mm.group(2) or '') + ' Grid.Column="0"', t_people)
    t2 = MOVE.sub(lambda mm: mm.group(1) + g(dx) + mm.group(3) + g(dy) + mm.group(5), t2)
    t2 = compass_shape(t2, active)
    # HUDNetworkStatusControl owns the top-center event status banner.
    network2, count = re.subn(rb'(x:Class="ForzaUI.HUDNetworkStatusControl"\s+Margin="0,)(?:13|66)(,0,0")',
                              lambda m: m[1] + (b'66' if active else b'13') + m[2], network)
    if count != 1:
        raise SystemExit('network banner top margin not found once')
    entries = {}
    if network2 != network:
        entries[NETWORK] = network2
    if t2 != raw.decode('utf-8-sig'):
        entries[mv.HUD] = (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.encode('utf-8')
    if not entries:
        print(f'compass already {pick}')
        return
    mv.repack(zpath, zpath, entries)
    print(f'compass {now} -> {pick}' + (f' ({layout}, {screen}: {g(dx)},{g(dy)})' if pick != 'off' else ''))


if __name__ == '__main__':
    main()
