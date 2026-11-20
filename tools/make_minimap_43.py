"""Minimap build 43: the navi screen. Build 42, reshaped, closer, with a top-left status stack and edged text.

- Map 510 x 800 (36-42: 480 x 760; first 43: 540 x 760). Base: python -I tools/make_minimap_31.py --height 800
  --width 460 --tag 43base_small (was 510 x 800). The projection cap scales with the width.
- Zoom: 520 at anything up to 75 mph (the close view for tandems), out to 760 by ~125 mph. Icon sizes compensated.
- Top-left navi stack, all in the same Horizon_A caps on black glass, glass 7 in from the map edge:
  ViBELiNKv<VERSION> tag -> GPS chip (boot line VIBEPLAY FIRMWARE V1.3 -> BLUETOOTH ACTIVE -> GPS SIGNAL FOUND) ->
  LINK / CHAT buttons (moved in from their row above the map, chip size, black) -> route distance chip or the
  LINK / CHAT option list (60%, narrow dark-glass rows).
- White text gets a thin black edge (tight black drop shadow; the game's outline effect only exists in debug screens).
- Players: friends light purple arrows, convoy members who aren't friends silver, everyone else small near-black arrows; you a see-through purple arrow.
  Traffic can't be shown: the game doesn't send civilian traffic to the map (TRAFFIC group kept off).
- Brand from the repo VERSION file; bump it with every installer update and rebuild.

python -I tools/make_minimap_43.py   (needs builds/minimap/UI_43base_short*.zip); then make_minimap_40.py (CarSprite),
make_minimap_silver.py and make_minimap_hidden.py
"""
import os
import random
import re
import shutil
import subprocess
import zipfile
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_38 as m38  # noqa: E402
import make_minimap_41 as m41  # noqa: E402
import make_minimap_42 as m42  # noqa: E402
import make_radar as mr  # noqa: E402  (compass ring position, for the orbiting N)

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b43')
JOBS = [('UI_43base_short.zip', 'UI_43_zoom.zip', 'VCCC-Minimap'),
        ('UI_43basen_short_northup.zip', 'UI_43n_zoom_northup.zip', 'VCCC-Minimap-NorthUp')]
BASE_CMD = 'python -I tools/make_minimap_31.py --height 660 --width 460 --tag 43base_short'
MAP_H = 660             # map height (720 before LINK moved back above the map)
HIST_LEFT = 10         # chat messages: the cards' backing reaches 10 left of the text, so it starts on the map's edge
HIST_ROWS = 4          # chat messages: a thin set of 4 (28 units each) over the LINK button
HIST_SCALE = 1.0
HIST_WIDTH = 440
HIST_GAP = 14          # LINK / CHAT option list: gap right of the map
WIDTH = 460            # map width (36-42: 480; 43: 540 x 760, then 510 x 800); height 720
STACK_LEFT = 14        # navi stack text inset; chip glass sits 7 in from the map edge, like the map from the screen
LINK_TOP = 66          # LINK / CHAT chip row, under the GPS chip
LINK_SCALE = 1.0      # LINK / CHAT buttons, full size in their row above the map
LINK_WIDTH = 340       # unscaled row width (CHAT 170 + LINK); ~204 on screen
ELEVATION = 60         # camera tilt, stock (45 looked zoomed out: it shows far more ground ahead)
YOU_GROW = 1.05        # you a little bigger than friends (1.3 read huge next to the route line, user 2026-11-17)
FRIEND_GROW = 1.25     # friends 25% bigger
AI_ARROW = 0.5         # drivatars: half the stock size (they drew about twice the route line's width)
FRIEND_COLOUR = 'r="210" g="120" b="255" a="255"'    # friends (in your convoy or not): bright purple
CONVOY_COLOUR = 'r="138" g="43" b="226" a="255"'     # in your convoy but not a friend: violet
OTHER_ARROW = 0.15     # everyone else: the small arrow
ESTATE_PLAYERS = True  # draw other players in estates too (the 11-17 22:15 rule); False = the game's own list
YOU_COLOUR = 'r="155" g="77" b="255" a="185"'      # you: see-through purple (the sprite keeps its black edge)
OTHER_COLOUR = 'r="10" g="10" b="12" a="220"'      # everyone else: black, a touch more solid than the old 18,18,22 at 170
YOU_SIZE = 0.6         # your arrow (and friends' arrows, 75% of it) smaller: user found it way too big
GLASS = '#D8000000'    # map glass 10% more see-through than 41's #F0 (user 2026-11-17)
OTHER_DOT = 0.19       # other players' grey dot vs the stock dot (was 0.25)
TRAFFIC = False        # traffic dots: the game doesn't send civilian traffic to the map (tested 2026-11-17)
DIST = (260, 260)    # fixed close view: the speed zoom went out and stayed out in game (2026-11-17), so it is off
MAP_OPACITY = 0.52    # the whole map 48% see-through (was 0.4 = 60%; 20% less see-through, 2026-11-19). No centre-to-edge fade: no opacity masks
#    # closer (user 2026-11-17: 700 still looked far out; the 75 mph zoom never kicked in at drift speeds)
SPEED = (999, 1000)   # speed zoom off (same as build 26, which ran fine)
COMP = 1.1           # player icon size multiplier (700/260 made them huge: icons do not shrink with a closer camera, seen in game 2026-11-17)
BOOT_END = 4.40       # the boot screen is gone by then (38: 2.40; 43: +2 s for the club logo screen)
LINES = [('VCCC_Style_ChipFirmware', 'VIBEPLAY FIRMWARE V1.3'), ('VCCC_Style_ChipBluetooth', 'BLUETOOTH ACTIVE'),
         ('VCCC_Style_ChipGps', 'GPS SIGNAL FOUND')]
STEP = 1.15           # seconds each boot line stays up
OPTIONS_SCALE = 0.7   # LINK / CHAT option rows: a thin set under the convoy list, over the LINK button
VERSION = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()   # bump with every installer update
BRAND = f'ViBELiNKv{VERSION}'   # the tag top-left and the boot screen: lowercase i's, the rest caps
OPTIONS_WIDTH = 330   # unscaled; ~198 on screen, so the rows hug the text instead of running far left
OPTIONS_TOP = 132     # right under the distance chip
OPTIONS_LEFT = 7      # lines up with the chips' glass
LINK_ROW_H = 49        # LINK / CHAT row height (41 + its 4 margin + gap): the options sit right above it


def configure():
    """Point build 41's camera numbers and icon compensation at build 43's (used by m41.hud and by make_minimap_40)."""
    m41.DIST = DIST
    m41.COMP = COMP
    m37.SPEED = SPEED
    m41.GLASS = GLASS


def _once(t, old, new, what):
    if t.count(old) != 1:
        raise SystemExit(f'43 edit ({what}): expected once, found {t.count(old)}')
    return t.replace(old, new)


def _in_style(t, key, old, new):
    i = t.index(f'<Style x:Key="{key}"')
    j = t.index('</Style>', i)
    seg = t[i:j]
    if seg.count(old) != 1:
        raise SystemExit(f'{key}: expected once, found {seg.count(old)}: {old}')
    return t[:i] + seg.replace(old, new) + t[j:]


def _close(t, start, tag):
    """index just past the element of type tag that opens at start (counts nested ones)"""
    depth, i = 0, start
    while True:
        o = t.find('<' + tag, i)
        c = t.find('</' + tag + '>', i)
        if c == -1:
            raise SystemExit(f'_close: no </{tag}> after {start}')
        if o != -1 and o < c:
            end = t.index('>', o)
            if t[o + len(tag) + 1] in ' >\n\r\t' and t[end - 1] != '/':   # a real opening tag, not <TagX or <Tag/>
                depth += 1
            i = end + 1
        else:
            depth -= 1
            i = c + len(tag) + 3
            if depth == 0:
                return i


def chip_styles():
    t0, t1, t2 = BOOT_END, BOOT_END + STEP, BOOT_END + 2 * STEP
    fw = m38.boot_style(LINES[0][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t0, 1, 'Discrete'), (t0 + 0.08, 0.2, 'Discrete'),
                                                           (t0 + 0.16, 1, 'Discrete'), (t1, 1, 'Discrete'), (t1 + 0.01, 0, 'Discrete')])
    bt = m38.boot_style(LINES[1][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t1 + 0.01, 1, 'Discrete'), (t2, 1, 'Discrete'),
                                                           (t2 + 0.01, 0, 'Discrete')])
    gps = m38.boot_style(LINES[2][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t2 + 0.01, 1, 'Discrete'), (t2 + 0.09, 0.2, 'Discrete'),
                                                            (t2 + 0.17, 1, 'Discrete')])
    gps = _once(gps, '<Setter Property="Opacity" Value="0"/>', '<Setter Property="Opacity" Value="1"/>', 'gps default')
    return '            <!-- VCCC 43: GPS chip boot line -->\n' + fw + bt + gps


# SIGNAL RECALIBRATING: only while the car stands still (speedo's SpeedLessOrEqualOne, handed over by make_hud_layout).
# First screen 7 s after stopping (user: 5-10), then gaps of 1-10 s, shuffled (seeded) so they feel random; the
# schedule repeats after RECAL_SCREENS screens. Driving off stops it at once.
RECAL_FIRST = 17.0     # 7, then 10 s later (user 2026-11-17: cleaner)
RECAL_SCREENS = 16
RECAL_GAPS = (11.0, 20.0)   # 1-10, then +10 s (user 2026-11-17)
RECAL_LEN = 2.6
RECAL_SEGS = 10
_rng = random.Random(4343)
RECAL_STARTS = [RECAL_FIRST]
for _ in range(RECAL_SCREENS - 1):
    RECAL_STARTS.append(round(RECAL_STARTS[-1] + RECAL_LEN + _rng.uniform(*RECAL_GAPS), 2))
RECAL_CYCLE = round(RECAL_STARTS[-1] + RECAL_LEN + _rng.uniform(*RECAL_GAPS), 2)
STILL = '{Binding (local:BindingProxy.A), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}'


def _kt(s):
    return f'0:{int(s // 60)}:{s % 60:05.2f}'


def loop_style(key, target, frames, cycle):
    """Opacity keyframes looped forever from Loaded (the same construct as VCCC_Style_Blink, which runs in game)."""
    keys = ''.join(f'                                    <DiscreteDoubleKeyFrame KeyTime="{_kt(s)}" Value="{v:g}"/>\n' for s, v in frames)
    keys += f'                                    <DiscreteDoubleKeyFrame KeyTime="{_kt(cycle)}" Value="0"/>\n'
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n'
            '                <Setter Property="Opacity" Value="0"/>\n'
            '                <Style.Triggers>\n'
            '                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                        <local:BeginUIStoryboard>\n'
            '                            <local:UIStoryboard RepeatBehavior="Forever">\n'
            '                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            f'{keys}'
            '                                </DoubleAnimationUsingKeyFrames>\n'
            '                            </local:UIStoryboard>\n'
            '                        </local:BeginUIStoryboard>\n'
            '                    </EventTrigger>\n'
            '                </Style.Triggers>\n'
            '            </Style>\n')


def still_style(key, target, screen):
    """Opacity keyframes for one screen (times from its start), repeated at every RECAL_STARTS entry; runs only while
    the car stands still (DataTrigger on STILL, stopped on exit so it vanishes the moment you drive off)."""
    frames = [(0, 0)]
    for a in RECAL_STARTS:
        frames += [(a + dt, v) for dt, v in screen]
    keys = ''.join(f'                                    <DiscreteDoubleKeyFrame KeyTime="{_kt(s)}" Value="{v:g}"/>\n' for s, v in frames)
    keys += f'                                    <DiscreteDoubleKeyFrame KeyTime="{_kt(RECAL_CYCLE)}" Value="0"/>\n'
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n'
            '                <Setter Property="Opacity" Value="0"/>\n'
            '                <Style.Triggers>\n'
            f'                    <DataTrigger Binding="{STILL}" Value="True">\n'
            '                        <DataTrigger.EnterActions>\n'
            f'                            <local:BeginUIStoryboard x:Name="{key}_Run">\n'
            '                                <local:UIStoryboard RepeatBehavior="Forever">\n'
            '                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            f'{keys}'
            '                                </DoubleAnimationUsingKeyFrames>\n'
            '                                </local:UIStoryboard>\n'
            '                            </local:BeginUIStoryboard>\n'
            '                        </DataTrigger.EnterActions>\n'
            '                        <DataTrigger.ExitActions>\n'
            f'                            <StopStoryboard BeginStoryboardName="{key}_Run"/>\n'
            '                        </DataTrigger.ExitActions>\n'
            '                    </DataTrigger>\n'
            '                </Style.Triggers>\n'
            '            </Style>\n')


def recal_styles():
    e = RECAL_LEN
    s = still_style('VCCC_Style_Recal', 'Grid', [(0, 1), (0.06, 0.35), (0.12, 1), (e - 0.25, 1), (e - 0.12, 0.4), (e, 0)])
    s += still_style('VCCC_Style_RecalCursor', 'local:FZMaterial',
                     [(k * 0.3, 1 if k % 2 == 0 else 0) for k in range(int(RECAL_LEN / 0.3))] + [(e, 0)])
    for i in range(RECAL_SEGS):
        on = 0.3 + i * (RECAL_LEN - 0.7) / RECAL_SEGS
        s += still_style(f'VCCC_Style_RecalSeg{i}', 'local:FZMaterial', [(round(on, 3), 1), (e, 0)])
    return '            <!-- VCCC 43: SIGNAL RECALIBRATING, codec-style screen while the car stands still -->\n' + s


def recal_screen(height):
    S = ' ' * 20
    lines = ''.join(f'{S}    <local:FZMaterial VerticalAlignment="Top" Height="1" Margin="0,{y},0,0" Color="#1AFFFFFF"/>\n'
                    for y in range(3, height, 6))
    segs = ''.join(f'{S}            <local:FZMaterial Style="{{StaticResource VCCC_Style_RecalSeg{i}}}" Width="14" Height="6" Margin="{0 if i == 0 else 3},0,0,0" Color="#FFFFFFFF"/>\n'
                   for i in range(RECAL_SEGS))
    return (f'{S}<!-- VCCC 43: SIGNAL RECALIBRATING (codec style: scanlines, block cursor, segmented bar), while stopped: 17 s, then every 11-20 s -->\n'
            f'{S}<Grid x:Name="VCCC_Recal" Style="{{StaticResource VCCC_Style_Recal}}" IsHitTestVisible="False" ZPanel.ZIndex="8">\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#C0050508"/>\n'
            f'{lines}'
            f'{S}    <StackPanel VerticalAlignment="Center" HorizontalAlignment="Center">\n'
            f'{S}        <StackPanel Orientation="Horizontal" HorizontalAlignment="Center">\n'
            f'{S}            <local:FZTextBlock Text="SIGNAL RECALIBRATING" FontFamily="Horizon_A" CapHeight="12" TrackingAdjust="0.3" Color="#FFFFFFFF" VerticalAlignment="Center" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
            f'{S}            <local:FZMaterial Style="{{StaticResource VCCC_Style_RecalCursor}}" Width="9" Height="13" Margin="6,0,0,0" Color="#FFFFFFFF" VerticalAlignment="Center"/>\n'
            f'{S}        </StackPanel>\n'
            f'{S}        <StackPanel Orientation="Horizontal" HorizontalAlignment="Center" Margin="0,14,0,0">\n'
            f'{segs}'
            f'{S}        </StackPanel>\n'
            f'{S}        <local:FZTextBlock Text="STAND BY" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.4" Color="#99FFFFFF" HorizontalAlignment="Center" Margin="0,12,0,0"/>\n'
            f'{S}    </StackPanel>\n'
            f'{S}</Grid>\n')


N_GAP = 8              # the orbiting N sits this far outside the compass ring
BUNNY = 40             # boot spinner size, UI units
BUNNY_SPIN = 1.6       # seconds per turn
CLUB_UP = 120          # club logo this far above centre
BOOT_DOWN = 95         # boot text this far below centre
BOOT_BG = '#8C000000'        # boot screen backing: see-through (was solid)
BOOT_CLUB_BG = '#B3000000'   # club logo screen backing, over the boot text
CLUB_AT = 2.25         # the VIBECHECK / CAR / CLUB screen, after SIGNAL FOUND, until the boot screen fades (3.85 -> 4.40)


def key_of(seg):
    return re.match(r'<Style x:Key="([^"]+)"', seg).group(1)


def north_on_compass(t):
    """The north marker leaves the map's edge and orbits the compass ring instead (user 2026-11-17): the map is
    car-heading-up, so the game's NorthAngle already swings round as the car turns; same angle, a circle the size of
    the radar ring, centred where make_radar puts the ring (map block 7,7 from the screen corner; ring RING_LEFT /
    RING_BOTTOM, 186 x SCALE across). The radar can't read the angle itself (it lives on the map's camera), so the
    map draws the N right where the ring sits, just outside it."""
    d = 186 * mr.SCALE
    left, bottom = mr.RING_LEFT - 7, mr.RING_BOTTOM - 7
    r = d / 2 + N_GAP
    t = _once(t, '<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY"',
              f'<local:AnglePositionConverter x:Key="VCCC_AnglePositionConverter_RingX" Cosine="False" ResultScale="-{r:g}" /> <!-- VCCC 43: N on the compass ring -->\n'
              f'            <local:AnglePositionConverter x:Key="VCCC_AnglePositionConverter_RingY" Cosine="True" ResultScale="-{r:g}" />\n'
              '            <local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY"', 'ring converters')
    s = t.index('                    <!-- VCCC 34: north marker as a sharp chip -->')
    g = t.index('<Grid', s)
    e = _close(t, g, 'Grid')
    e = t.index('\n', e) + 1
    I = ' ' * 20
    new = (f'{I}<!-- VCCC 43: north marker on the compass ring (radar bottom-left), turning with the car -->\n'
           f'{I}<Grid Width="{d:g}" Height="{d:g}" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{left:g},0,0,{bottom:g}" '
           f'IsHitTestVisible="False" ZPanel.ZIndex="7">\n'
           f'{I}    <Grid Width="16" Height="16" HorizontalAlignment="Center" VerticalAlignment="Center">\n'
           f'{I}        <Grid.RenderTransform>\n'
           f'{I}            <TranslateTransform X="{{Binding NorthAngle, ElementName=MiniMapView, Converter={{StaticResource VCCC_AnglePositionConverter_RingX}}}}"\n'
           f'{I}                                Y="{{Binding NorthAngle, ElementName=MiniMapView, Converter={{StaticResource VCCC_AnglePositionConverter_RingY}}}}"/>\n'
           f'{I}        </Grid.RenderTransform>\n'
           f'{I}        <local:FZTextBlock Text="N" FontFamily="Horizon_A" CapHeight="11" Color="#FFFFFFFF" HorizontalAlignment="Center" '
           f'VerticalAlignment="Center" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
           f'{I}    </Grid>\n'
           f'{I}</Grid>\n')
    return t[:s] + new + t[e:]


def car_change_boot(t):
    """Boot animation also when you get in a car: each VCCC boot style gets setters binding BindingProxy.B / .C to the
    map control's B / C (A_Hud: the speedo's RPMGaugeNumbers / GaugeRedlineAmount) with NotifyOnTargetUpdated, and an
    EventTrigger on Binding.TargetUpdated running the same storyboard (the construct the stock HUD uses for the token
    multiplier). The control's own B / C only change when the value really changes, so it can't loop."""
    anc = 'RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}, NotifyOnTargetUpdated=True'
    setters = ('                <Setter Property="local:BindingProxy.B" Value="{Binding (local:BindingProxy.B), ' + anc + '}"/>\n'
               '                <Setter Property="local:BindingProxy.C" Value="{Binding (local:BindingProxy.C), ' + anc + '}"/>\n')
    n = 0
    pos = 0
    while True:
        s = t.find('<Style x:Key="VCCC_', pos)
        if s < 0:
            break
        e = t.index('</Style>', s)
        seg = t[s:e]
        pos = e
        if 'DataTrigger Binding="{Binding IsMapVisible}" Value="True"' not in seg or 'Binding.TargetUpdated' in seg:
            continue
        m = re.search(r'<(local:BeginUIStoryboard|BeginStoryboard)\b[^>]*>.*?</\1>', seg, re.S)
        if not m:
            continue
        tag = m.group(1)
        boot_name, car_name = key_of(seg) + '_Boot', key_of(seg) + '_Car'
        named = re.sub(r'^<' + re.escape(tag) + r'\b(?: x:Name="[^"]*")?', f'<{tag} x:Name="{boot_name}"', m.group(0), count=1)
        seg = seg[:m.start()] + named + seg[m.end():]
        sb = re.sub(r'^<' + re.escape(tag) + r'\b(?: x:Name="[^"]*")?', f'<{tag} x:Name="{car_name}"', m.group(0), count=1)
        trig = ('                    <EventTrigger RoutedEvent="Binding.TargetUpdated"> <!-- VCCC 43: replay on car change -->\n'
                '                        ' + sb + '\n'
                '                    </EventTrigger>\n'
                '                    <DataTrigger Binding="' + STILL + '" Value="False"> <!-- VCCC 43: driving off skips the boot to its end -->\n'
                '                        <DataTrigger.EnterActions>\n'
                f'                            <SeekStoryboard BeginStoryboardName="{boot_name}" Offset="0:0:30" Origin="{{x:Static TimeSeekOrigin.BeginTime}}"/>\n'
                f'                            <SeekStoryboard BeginStoryboardName="{car_name}" Offset="0:0:30" Origin="{{x:Static TimeSeekOrigin.BeginTime}}"/>\n'
                '                        </DataTrigger.EnterActions>\n'
                '                    </DataTrigger>\n')
        k = seg.index('<Style.Triggers>')
        line0 = seg.rindex('\n', 0, k) + 1
        seg = seg[:line0] + setters + seg[line0:k] + '<Style.Triggers>\n' + trig + seg[k + len('<Style.Triggers>\n'):]
        t = t[:s] + seg + t[e:]
        pos = s + len(seg)
        n += 1
    if n < 5:
        raise SystemExit(f'car-change boot: only {n} styles')
    print(f'  boot replays on car change: {n} styles')
    return t


def effects(t):
    """Boot screen 2 s longer with a stacked club logo screen, a stronger ForzaLink chase, and embers off the map's corners."""
    # boot screen: hold to 3.85, fade by 4.40 (was 1.85 / 2.40)
    t = _in_style(t, 'VCCC_Style_BootScreen', '<DiscreteDoubleKeyFrame KeyTime="0:0:1.85" Value="1"/>', '<DiscreteDoubleKeyFrame KeyTime="0:0:3.85" Value="1"/>')
    t = _in_style(t, 'VCCC_Style_BootScreen', '<LinearDoubleKeyFrame KeyTime="0:0:2.40" Value="0"/>', '<LinearDoubleKeyFrame KeyTime="0:0:4.40" Value="0"/>')
    club_style = m38.boot_style('VCCC_Style_BootClub', 'Grid', [(0, 0, 'Discrete'), (CLUB_AT, 1, 'Discrete'), (CLUB_AT + 0.06, 0.3, 'Discrete'),
                                                                 (CLUB_AT + 0.12, 1, 'Discrete'), (CLUB_AT + 0.20, 0.6, 'Discrete'), (CLUB_AT + 0.26, 1, 'Discrete')])
    t = _once(t, '            <Style x:Key="VCCC_Style_BootScreen"', club_style + '            <Style x:Key="VCCC_Style_BootScreen"', 'club style')
    b = t.index('<Grid x:Name="VCCC_Boot"')
    e = _close(t, b, 'Grid')
    close = t.rindex('</Grid>', b, e)
    I = ' ' * 24
    line = 'FontFamily="Horizon_A" Color="#FFFFFFFF" HorizontalAlignment="Left" Effect="{StaticResource VCCC_Effect_TextEdge}"'
    club = (f'{I}<!-- VCCC 43: club logo screen, stacked and slanted -->\n'
            f'{I}<Grid Style="{{StaticResource VCCC_Style_BootClub}}">\n'
            f'{I}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="{BOOT_CLUB_BG}"/>\n'
            f'{I}    <StackPanel VerticalAlignment="Center" HorizontalAlignment="Center" RenderTransformOrigin="0.5,0.5" Margin="0,0,0,{CLUB_UP * 2}">\n'
            f'{I}        <StackPanel.RenderTransform><SkewTransform AngleX="-10"/></StackPanel.RenderTransform>\n'
            f'{I}        <local:FZTextBlock Text="VIBECHECK" {line} CapHeight="34" TrackingAdjust="-0.02"/>\n'
            f'{I}        <local:FZTextBlock Text="CAR" {line} CapHeight="34" TrackingAdjust="-0.02" Margin="0,6,0,0"/>\n'
            f'{I}        <local:FZTextBlock Text="CLUB" {line} CapHeight="34" TrackingAdjust="-0.02" Margin="0,6,0,0"/>\n'
            f'{I}        <local:FZMaterial Height="3" Color="#FFFFFFFF" Margin="0,12,0,0"/>\n'
            f'{I}    </StackPanel>\n'
            f'{I}</Grid>\n')
    line_start = t.rindex('\n', 0, close) + 1
    t = t[:line_start] + club + t[line_start:]
    # boot screen see-through so the map shows as it loads in (user 2026-11-17)
    bg = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#FF050508"/>'
    if t.count(bg, b, b + 600) != 1:
        raise SystemExit('boot backing not found')
    k = t.index(bg, b)
    t = t[:k] + bg.replace('#FF050508', BOOT_BG) + t[k + len(bg):]
    # the see-through club screen showed the boot text through it: club logo up, boot text down (user 2026-11-17)
    st = '<StackPanel VerticalAlignment="Center" HorizontalAlignment="Center">'
    k = t.index(st, b)
    if k > _close(t, b, 'Grid'):
        raise SystemExit('boot text stack not found')
    t = t[:k] + st.replace('>', f' Margin="0,{BOOT_DOWN * 2},0,0">') + t[k + len(st):]
    # the boot spinner: our bunny (tools/make_boot_logo.py redraws the unused NorthIndicator texture), turning
    # like the game's own loading spinner, right above the ViBELiNK name
    k = t.index('>', k) + 1
    t = t[:k] + ('\n' + ' ' * 28 + '<Grid Width="{0}" Height="{0}" HorizontalAlignment="Center" Margin="0,0,0,14" '
                 'RenderTransformOrigin="0.5,0.5">'.format(BUNNY)
                 + '<Grid.RenderTransform><RotateTransform Angle="0"/></Grid.RenderTransform>'
                 + '<Grid.Style><Style TargetType="{x:Type Grid}"><Style.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded">'
                 + '<local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever">'
                 + '<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(RotateTransform.Angle)">'
                 + '<LinearDoubleKeyFrame KeyTime="0:0:0" Value="0"/><LinearDoubleKeyFrame KeyTime="0:0:{0:.2f}" Value="360"/>'.format(BUNNY_SPIN)
                 + '</DoubleAnimationUsingKeyFrames></local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers></Style></Grid.Style>'
                 + '<local:FZMaterial ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/NorthIndicator.png" Stretch="Uniform"/>'
                 + '</Grid> <!-- VCCC 43: boot spinner bunny -->') + t[k:]
    # ForzaLink chase: thicker, brighter, white-hot, bigger glow
    c = t.index('<Grid x:Name="VCCC_Chase"')
    ce = _close(t, c, 'Grid')
    seg = t[c:ce]
    seg = (seg.replace('Height="2"', 'Height="3"').replace('Width="2"', 'Width="3"')
              .replace('Height="4"', 'Height="6"').replace('Width="4"', 'Width="6"')
              .replace('#40E8EBEF', '#80FFFFFF').replace('#59E8EBEF', '#99FFFFFF').replace('#B3E8EBEF', '#E6FFFFFF')
              .replace('#FFE8EBEF', '#FFFFFFFF').replace('#FFFFD6F5', '#FFFFFFFF'))
    t = t[:c] + seg + t[ce:]
    # embers off both bottom corners of the map (the tag's spark styles, which already run in game)
    s = t.index('<!-- VCCC 29: the rising sparks are back -->')
    g0 = t.index('<Grid Width="190" Height="20"', s)
    g1 = _close(t, g0, 'Grid')
    sparks = t[g0:g1]
    I = ' ' * 20
    embers = ''.join(f'{I}<!-- VCCC 43: embers rising off the {side} corner of the map -->\n'
                     f'{I}' + sparks.replace('HorizontalAlignment="Left" VerticalAlignment="Bottom">',
                                           f'HorizontalAlignment="{side.title()}" VerticalAlignment="Bottom" Margin="8,0,8,4" IsHitTestVisible="False" ZPanel.ZIndex="5"{" RenderTransformOrigin=" + chr(34) + "0.5,0.5" + chr(34) + ">" + "<Grid.RenderTransform><ScaleTransform ScaleX=" + chr(34) + "-1" + chr(34) + "/></Grid.RenderTransform>" if side == "right" else ">"}', 1) + '\n'
                     for side in ('left', 'right'))
    rb = t.index('<Grid x:Name="VCCC_Recal"')
    rb = t.rindex('\n', 0, t.rindex('<!--', 0, rb)) + 1
    t = t[:rb] + embers + t[rb:]
    return t


def hud(t):
    t = m41.hud(t)
    # route distance: a second chip right under the GPS chip (top-right), same look, so the two read as one stack
    old_dest = (
        '                    <StackPanel x:Name="DestinationContainer" Style="{StaticResource A_Style_StackPanel_Destination}" ZPanel.ZIndex="10">\n'
        '                        <Grid Margin="0,0,10,0">\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" Margin="0,0,-3,-3" Color="{StaticResource A_Color_DarkenedBar_Background}"/> <!-- Shadow -->\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" />\n'
        '                        </Grid>\n'
        '                        <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}"/>\n'
        '                    </StackPanel>\n')
    t = _once(t, old_dest, '                    <!-- VCCC 43: route distance moved under the GPS chip (see VCCC_DistanceChip) -->\n', 'distance out')
    chip = (
        '                <!-- VCCC 43: route distance as a second chip under the GPS chip -->\n'
        '                <StackPanel x:Name="DestinationContainer" Style="{StaticResource A_Style_StackPanel_Destination}" Grid.Column="0" Grid.Row="1" IsHitTestVisible="False" ZPanel.ZIndex="10">\n'
        '                    <Grid x:Name="VCCC_DistanceChip">\n'
        '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#E6050508" Margin="-7,-5,-7,-5"/>\n'
        '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/>\n'
        '                        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" Width="14" Height="14" Margin="0,0,7,0"/>\n'
        '                            <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}"/>\n'
        '                        </StackPanel>\n'
        '                    </Grid>\n'
        '                </StackPanel>\n\n')
    t = _once(t, '                <!-- VCCC 36: LINK / CHAT options open over the top of the map', chip + '                <!-- VCCC 36: LINK / CHAT options open over the top of the map', 'distance in')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="HorizontalAlignment" Value="Center"/>',
                  '<Setter Property="HorizontalAlignment" Value="Left"/> <!-- VCCC 43: top-left navi stack, under the GPS chip -->')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="Margin" Value="0,8,0,0"/>',
                  f'<Setter Property="Margin" Value="{STACK_LEFT},70,0,0"/>')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="MinHeight" Value="24"/>', '<Setter Property="MinHeight" Value="14"/>')
    # GPS-chip lettering, a size up from the chip's 9
    t = _in_style(t, 'A_Style_FZTextBlock_Destination', '<Setter Property="CapHeight" Value="19"/>',
                  '<Setter Property="CapHeight" Value="12"/>\n                <Setter Property="TrackingAdjust" Value="0.18"/>')
    t = _in_style(t, 'A_Style_FZTextBlock_Destination', '<Setter Property="FontFamily" Value="Horizon_A_tf"/>',
                  '<Setter Property="FontFamily" Value="Horizon_A"/>\n                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}"/>')
    # the game's dark cut-out behind the old centred distance: the chip has its own glass now
    t = _in_style(t, 'A_Style_FZMaterial_MiniMapDestinationCutout', '<Setter Property="Height" Value="150"/>',
                  '<Setter Property="Height" Value="150"/>\n                <Setter Property="Visibility" Value="Collapsed"/> <!-- VCCC 43: the distance chip has its own glass -->')
    # GPS chip: firmware -> bluetooth -> GPS SIGNAL FOUND
    t = _once(t, '            <Style x:Key="VCCC_Style_BootScreen"', chip_styles() + recal_styles() + '            <Style x:Key="VCCC_Style_BootScreen"', 'styles')
    # the recalibrating screen sits right after the boot screen, same place and layer
    b = t.index('<Grid x:Name="VCCC_Boot"')
    b = t.rindex('\n', 0, b) + 1
    e = _close(t, b + len(t[b:]) - len(t[b:].lstrip()), 'Grid')
    e = t.index('\n', e) + 1
    t = t[:e] + recal_screen(MAP_H) + t[e:]
    old = ('<local:FZTextBlock Text="GPS SIGNAL FOUND" Margin="7,0,0,0" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" '
           'Color="#FFFFFFFF" VerticalAlignment="Center"/>')
    S = ' ' * 24
    tb = ''.join(f'{S}    <local:FZTextBlock Style="{{StaticResource {k}}}" Text="{txt}" FontFamily="Horizon_A" CapHeight="9" '
                 f'TrackingAdjust="0.24" Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center"/>\n' for k, txt in LINES)
    new = (f'<Grid Margin="7,0,0,0" VerticalAlignment="Center"> <!-- VCCC 43: boot line, ends on GPS SIGNAL FOUND -->\n'
           f'{tb}{S}</Grid>')
    t = _once(t, old, new, 'chip text')
    for k in (('MinElevation', 'MaxElevation') if ELEVATION != 60 else ()):
        t = _once(t, f'A_Double_MiniMap_{k}">60<', f'A_Double_MiniMap_{k}">{ELEVATION}<', 'elevation ' + k)
    t = _once(t, '<Grid Opacity="0.7"> <!-- VCCC 30: the map is a little see-through -->',
              f'<Grid Opacity="{MAP_OPACITY:g}"> <!-- VCCC 43: the map {round((1 - MAP_OPACITY) * 100)}% see-through (30: 0.7) -->', 'map opacity')

    # brand: ViBELiNKv<version> (VERSION file) on the tag and the boot screen; the GPS chips next to it are gone.
    # Horizon_A is Helvetica Now Display Cn Bold (the game's font test menu), so mixed case renders.
    t, k = re.subn(r'Text="VIBECHECK" FontFamily="Horizon_A" CapHeight="(14|22)" TrackingAdjust="0.22"',
                   lambda m: f'Text="{BRAND}" FontFamily="Horizon_A" CapHeight="{m.group(1)}" TrackingAdjust="0.08"', t)
    if k != 4:
        raise SystemExit(f'brand texts: found {k}, expected 4')
    for margin in ('Margin="9,0,0,0"', 'Margin="12,0,0,0"'):
        pat = (r'\n[ \t]*<Grid (?:VerticalAlignment="Center" ' + margin + r'|' + margin + r' VerticalAlignment="Center")>\s*'
               r'<local:FZMaterial [^>]*/>\s*<local:FZTextBlock Text="GPS"[^>]*/>\s*</Grid>')
        t, k = re.subn(pat, '', t)
        if k != 1:
            raise SystemExit(f'GPS chip ({margin}): found {k}')

    # LINK / CHAT options: smaller, tucked under the GPS chip, rows as the same dark-glass chips (was a grey gradient)
    t = _once(t, 'GradientColorA="#E65A5E66" GradientColorB="#E6141418"/> <!-- VCCC 30: ForzaLink options, square, monochrome gradient -->',
              'GradientColorA="#E6050508" GradientColorB="#E6050508"/> <!-- VCCC 43: options as dark-glass chips -->', 'option rows')
    t = _once(t, 'GradientColorA="#F2D8DCE1" GradientColorB="#F24E545C"/> <!-- VCCC 30: selected option, lighter -->',
              'GradientColorA="#F24E545C" GradientColorB="#F24E545C"/> <!-- VCCC 43: selected option, steel -->', 'selected row')
    t = _in_style(t, 'A_Style_FZTextBlock_CommandItemText', '<Setter Property="FontSize" Value="24"/>',
                  '<Setter Property="FontSize" Value="24"/>\n                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}"/> <!-- VCCC 43 -->')
    t = _once(t, '<Grid x:Name="VCCC_Options" Grid.Column="0" Grid.Row="1" Width="{StaticResource A_Double_Map_Width}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="0,40,0,0" ZPanel.ZIndex="7">',
              f'<Grid x:Name="VCCC_Options" Grid.Column="0" Grid.Row="1" Width="{OPTIONS_WIDTH}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{OPTIONS_LEFT},{OPTIONS_TOP},0,0" ZPanel.ZIndex="7"'
              f' RenderTransformOrigin="0,0"> <!-- VCCC 43: {OPTIONS_SCALE:g}x, under the GPS chip -->\n'
              f'                    <Grid.RenderTransform><ScaleTransform ScaleX="{OPTIONS_SCALE:g}" ScaleY="{OPTIONS_SCALE:g}"/></Grid.RenderTransform>', 'options box')

    # ---- the navi screen: everything inside the map ----
    # projection cap scaled with the wider map, so the camera numbers keep their meaning
    t, k = re.subn(r'(A_Double_MiniMap_MaxiumProjectionSize">)(\d+)(<)', lambda m: f'{m.group(1)}{round(int(m.group(2)) * WIDTH / 480)}{m.group(3)}', t)
    if k != 1:
        raise SystemExit('projection size not found')
    # top-left stack: ViBELiNK tag, GPS chip, LINK / CHAT chip, then the distance chip or the LINK / CHAT options
    t = _once(t, '                      HorizontalAlignment="Left"\n                      VerticalAlignment="Bottom"\n                      Margin="8,0,0,5">',
              '                      HorizontalAlignment="Left"\n                      VerticalAlignment="Top"\n'
              f'                      Margin="{STACK_LEFT},10,0,0"> <!-- VCCC 43: top of the navi stack -->', 'label')
    # tag glass: 7 in from the map edge, even padding (4 above the letters, 3 below)
    t = _once(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#F2050508" Margin="-8,-6,-8,-6"/>',
              '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#F2050508" Margin="-7,-4,-7,-3"/>', 'tag glass')
    t = _once(t, '<local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF" Margin="-8,0,-8,-6"/>',
              '<local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF" Margin="-7,0,-7,-3"/>', 'tag line')
    t = _once(t, 'HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,10,10,0" IsHitTestVisible="False"> <!-- VCCC 36: top-right, clear of the waypoint distance -->',
              f'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{STACK_LEFT},40,0,0" IsHitTestVisible="False"> <!-- VCCC 43: navi stack, under the tag -->', 'status chip')
    # LINK / CHAT buttons: in their own row above the map (stock place), full size, styled like the ViBELiNK tag:
    # black glass with a white line along the bottom
    s = t.index('            <Decorator x:Name="BottomButtons"')
    i = _close(t, s, 'Decorator')
    bar = t[s:i]
    k = bar.count('Color="{StaticResource A_Color_HUDAnna_CommandGlassPanel}"')
    if k != 2:
        raise SystemExit(f'LINK / CHAT backgrounds: found {k}')
    bar = bar.replace('Color="{StaticResource A_Color_HUDAnna_CommandGlassPanel}"', 'Color="#F2050508"')
    edge = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#FF000000" Margin="-2"/>'
    if bar.count(edge) != 2:
        raise SystemExit(f'LINK / CHAT edges: found {bar.count(edge)}')
    bar = bar.replace(edge, '<local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF"/> <!-- VCCC 43: tag line -->\n'
                            '                                ' + edge)
    t = t[:s] + bar + t[i:]
    # the option list: out of the map, into the row above it, bottom-aligned just over the LINK / CHAT buttons
    o = t.index('<Grid x:Name="VCCC_Options"')
    o = t.rindex('\n', 0, o) + 1
    oe = _close(t, o + len(t[o:]) - len(t[o:].lstrip()), 'Grid')
    oe = t.index('\n', oe) + 1
    opts = t[o:oe]
    t = t[:o] + t[oe:]
    opts = opts.replace('Grid.Column="0" Grid.Row="1"', 'Grid.Row="0"', 1)   # outer row 0: above the LINK button, under the convoy list
    opts = opts.replace(f'VerticalAlignment="Top" Margin="{OPTIONS_LEFT},{OPTIONS_TOP},0,0"', f'VerticalAlignment="Bottom" Margin="0,0,0,{LINK_ROW_H}"', 1)   # under the convoy list, just over LINK (user 2026-11-17: right of the map was lala land)
    opts = opts.replace('RenderTransformOrigin="0,0"> <!-- VCCC 43:', 'RenderTransformOrigin="0,1"> <!-- VCCC 43:', 1)
    if 'Grid.Row="0"' not in opts or f'0,0,0,{LINK_ROW_H}' not in opts:
        raise SystemExit('options attributes not found')
    s = t.index('            <Decorator x:Name="BottomButtons"')
    i = _close(t, s, 'Decorator')
    t = t[:i] + '\n            <!-- VCCC 43: LINK / CHAT options open above the buttons, outside the map -->\n' + opts.rstrip('\n') + t[i:]
    # chat messages (history cards): out of the option box (which sits over the convoy list) to the right of the map,
    # into the map's top-left under the GPS chip, growing downward, at LINK size (user 2026-11-17: they overlapped the
    # convoy list; right of the map read as floating). Pushed below the distance chip while a route is set.
    o = t.index('<Grid x:Name="VCCC_Options"')
    oe = _close(t, o, 'Grid')
    h = t.index('<StackPanel x:Name="HistoryItems"', o)
    if h > oe:
        raise SystemExit('history not inside the option box')
    h = t.rindex('\n', 0, t.rindex('<!--', 0, h)) + 1      # with its comment line
    he = _close(t, t.index('<StackPanel x:Name="HistoryItems"', h), 'StackPanel')
    he = t.index('\n', he) + 1
    hist = t[h:he]
    t = t[:h] + t[he:]
    # newest message at the bottom, just over the LINK button; at most HIST_ROWS cards (stock: 6), no stock bottom gap
    if hist.count('MaxHeight="168"') != 1:
        raise SystemExit('history max height not found')
    hist = hist.replace('MaxHeight="168"', f'MaxHeight="{HIST_ROWS * 28}"', 1)
    gap = '<FrameworkElement Height="{StaticResource PART_A_Double_History_BottomOffset}"/>'
    if hist.count(gap) != 1:
        raise SystemExit('history bottom offset not found')
    hist = hist.replace(gap, '<!-- VCCC 43: no bottom gap -->', 1)
    b = t.index('            <Decorator x:Name="BottomButtons"')
    be = _close(t, b, 'Decorator')
    be = t.index('\n', be) + 1
    I = ' ' * 12
    box = (f'{I}<!-- VCCC 43: chat messages: a thin set of {HIST_ROWS} under the convoy list, just over LINK -->\n'
           f'{I}<Grid x:Name="VCCC_History" Grid.Row="0" Width="{HIST_WIDTH}" HorizontalAlignment="Left" VerticalAlignment="Bottom" '
           f'Margin="{HIST_LEFT},0,0,{LINK_ROW_H}" ZPanel.ZIndex="6" IsHitTestVisible="False" RenderTransformOrigin="0,1">\n'
           f'{I}    <Grid.RenderTransform><ScaleTransform ScaleX="{HIST_SCALE:g}" ScaleY="{HIST_SCALE:g}"/></Grid.RenderTransform>\n'
           + hist +
           f'{I}</Grid>\n')
    t = t[:be] + box + t[be:]
    # glow round the map frame while the ForzaLink menu is open (with the chase)
    c = t.index('<Grid x:Name="VCCC_Chase"')
    c = t.index('>', c) + 1
    t = (t[:c] + '\n                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#FFFF2BD6" Margin="5" '
         'Effect="{StaticResource VCCC_Effect_PinkGlow}"/> <!-- VCCC 43: frame glow while ForzaLink is open -->' + t[c:])
    # chat cards in the LINK lettering (user 2026-11-17): Horizon_A for name and message, LINK's cap height, wide tracking,
    # the black edge (mixed case stays: the game's text has no all-caps switch)
    t = _once(t, '<System:Double x:Key="A_Double_HistoryItem_CapHeight">17</System:Double>',
              '<System:Double x:Key="A_Double_HistoryItem_CapHeight">14</System:Double> <!-- VCCC 43: LINK size -->', 'chat cap height')
    look = ('\n                <Setter Property="TrackingAdjust" Value="0.16"/> <!-- VCCC 43: LINK lettering -->'
            '\n                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}"/>')
    t = _in_style(t, 'A_Style_FZTextBlock_HistoryItemPlayerID', '<Setter Property="FontFamily" Value="Horizon_A"/>',
                  '<Setter Property="FontFamily" Value="Horizon_A"/>' + look)
    t = _in_style(t, 'A_Style_FZTextBlock_HistoryItemMessage', '<Setter Property="FontFamily" Value="Horizon_B"/>',
                  '<Setter Property="FontFamily" Value="Horizon_A"/>' + look)
    # LINK / CHAT lettering: the navi caps, a touch bigger than the chips, with the black edge
    t = _in_style(t, 'A_Style_FZTextBlock_StatusBase', '<Setter Property="CapHeight" Value="16"/>',
                  '<Setter Property="CapHeight" Value="14"/> <!-- VCCC 43: navi caps (LINK / CHAT) -->\n                <Setter Property="TrackingAdjust" Value="0.24"/>')
    t = _in_style(t, 'A_Style_FZTextBlock_StatusBase', '<Setter Property="Effect" Value="{StaticResource A_DropShadowEffect_StatusHud}" />',
                  '<Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}" />')
    # thin black edge on every white text we draw, so it reads on any background (a tight black halo: the game's own
    # outline effect only appears in its debug screens, drop shadows are what its HUD uses)
    t = _once(t, '<DropShadowEffect x:Key="VCCC_Effect_PinkGlow"',
              '<DropShadowEffect x:Key="VCCC_Effect_TextEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- VCCC 43 -->' + chr(10) +
              '            <DropShadowEffect x:Key="VCCC_Effect_PinkGlow"', 'text edge')
    n = 0

    def edge(m):
        nonlocal n
        if 'Effect=' in m.group(0):
            return m.group(0)
        n += 1
        return m.group(0)[:-2].rstrip() + ' Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
    t = re.sub(r'<local:FZTextBlock [^>]*Color="#[0-9A-F]{2}FFFFFF"[^>]*/>', edge, t)
    if n < 5:
        raise SystemExit(f'text edge: only {n} white texts found')
    print(f'  {n} white texts edged')
    return north_on_compass(car_change_boot(effects(t)))


OTHER_RIM = '<Resource key="vccc_other_rim">' + chr(10) + '            <DefaultValue resource_key="vccc_col_white" />'


def vehicles(t):
    """42's player icons, minus the white rim under everyone else's grey dot: the dot sprite's own thin black
    outline is the only border left (user, 2026-11-17)."""
    t = m42.vehicles(t)
    # the green link-skill star (and its flash) over a player you're linked with: off
    t = _once(t, '<Resource Key="colour_player_remote_link_skill_on" r="255" g="255" b="255" a="255" />',
              '<Resource Key="colour_player_remote_link_skill_on" r="255" g="255" b="255" a="0" /> <!-- VCCC 43: link-skill star off -->', 'link star')
    # friends: no white rim under the arrow, so the dart's white-to-silver fade and thin outline read (VCCC-CarArrow)
    i = t.index('<Resource key="vccc_friend_rim">')
    j = t.index('</Resource>', i)
    seg = t[i:j]
    if seg.count('<Value resource_key="vccc_col_white">') != 1:
        raise SystemExit('friend rim value not found')
    t = t[:i] + seg.replace('<Value resource_key="vccc_col_white">', '<Value resource_key="vccc_col_none"> <!-- VCCC 43: no rim on friends -->') + t[j:]
    t = _once(t, OTHER_RIM, OTHER_RIM.replace('vccc_col_white', 'vccc_col_none') + ' <!-- VCCC 43: no white rim on other players -->',
              'other rim')
    # traffic as tiny black dots: the game tags open-world AI cars is_in_world_car and stock hides them on purpose
    # (vehicle_festival_ai_local has NotFilter is_in_world_car). This group draws exactly those, under the players.
    # Whether that covers civilian traffic or only roaming drivatars only shows in game; if nothing is sent, nothing draws.
    # you: see-through purple (was see-through black)
    i = t.index('<Group name="vehicle_player_local_plain">')
    j = t.index('</Group>', i)
    g = t[i:j]
    if 'r="0" g="0" b="0" a="150"' not in g:
        raise SystemExit('your arrow colour not found')
    t = t[:i] + g.replace('r="0" g="0" b="0" a="150"', YOU_COLOUR) + t[j:]
    # everyone else: the grey dot becomes a small arrow (the chevron sprite, turned to their heading), almost black
    m = t.index('<!-- VCCC 35: everyone else, light grey, small -->')
    s0 = t.rindex('<Symbolizer', 0, m)
    s1 = t.index('</Symbolizer>', m)
    sy = t[s0:s1]
    sy, n1 = re.subn(r'<TransformScale order="101" value="[\d.]+" factor="1" />', f'<TransformScale order="101" value="{OTHER_ARROW * COMP:g}" factor="1" />', sy)
    for old, new in (('resource_key="remote_player_plain_dynamic_size"', 'resource_key="all_sunrise_dynamic_size_4x4"'),
                     ('<TransformViewOrientation />', '<TransformIconOrientation order="150" />'),
                     ('<AtlasSlots resource_key="remote_player_plain_atlas_slots" />', '<AtlasSlots resource_key="atlas_4x4" />'),
                     ('<AtlasPos resource_key="remote_player_plain_pos"/>', '<AtlasPos resource_key="pos_local_player"/>'),
                     ('everyone else, light grey, small -->', 'everyone else, light grey, small --> <!-- VCCC 43: now a small near-black arrow -->')):
        if sy.count(old) != 1:
            raise SystemExit(f'other players symbolizer: {old}')
        sy = sy.replace(old, new)
    if n1 != 1:
        raise SystemExit('other players size not found')
    t = t[:s0] + sy + t[s1:]
    grey = '<Resource Key="vccc_col_grey" r="205" g="208" b="213" a="255" />'
    if t.count(grey) != 1:
        raise SystemExit('grey colour resource not found')
    t = t.replace(grey, f'<Resource Key="vccc_col_grey" {OTHER_COLOUR} /> <!-- VCCC 43: everyone else black -->')
    # friends light purple, convoy members who aren't friends silver (user 2026-11-17); everyone else stays near-black
    old = '<Resource Key="vccc_col_pink" r="255" g="255" b="255" a="255" />'
    if t.count(old) != 1:
        raise SystemExit('friend colour resource not found')
    t = t.replace(old, f'<Resource Key="vccc_col_pink" {FRIEND_COLOUR} /> <!-- VCCC 43: friends bright purple -->\n'
                       f'        <Resource Key="vccc_col_silver" {CONVOY_COLOUR} /> <!-- VCCC 43: convoy, not a friend: violet -->')
    i = t.index('<Resource key="vccc_friend_fill">')
    j = t.index('</Resource>', i) + len('</Resource>')
    t = t[:i] + ('<Resource key="vccc_friend_fill">\n'
                 '            <DefaultValue resource_key="vccc_col_none" />\n'
                 '            <Value resource_key="vccc_col_silver"> <!-- VCCC 43: convoy member, not a friend -->\n'
                 '                <AndFilter>\n'
                 '                    <Filter tag="friend_state" value="not_friends" />\n'
                 '                    <OrFilter>\n'
                 '                        <Filter tag="car_state" value="convoy" />\n'
                 '                        <Filter tag="car_state" value="convoy_race_opponent" />\n'
                 '                    </OrFilter>\n'
                 '                </AndFilter>\n'
                 '            </Value>\n'
                 '            <Value resource_key="vccc_col_pink">\n'
                 '                <OrFilter>\n'
                 '                    <Filter tag="friend_state" value="friends" />\n'
                 '                    <Filter tag="car_state" value="convoy" />\n'
                 '                </OrFilter>\n'
                 '            </Value>\n'
                 '        </Resource>') + t[j:]
    # other players in estates too: the stock list only draws a fixed set of game states and an estate isn't one of
    # them. The 11-17 22:15 build with this rule is the one that shows people in estates (checked again 11-19); players
    # can still blink during the game's own shard handoffs, which the stock pause map does too.
    if ESTATE_PLAYERS:
        s0 = t.index('<Group name="vehicle_player_remote_plain">')
        s1 = t.index('</Group>', s0)
        seg = t[s0:s1]
        anchor = '                <Filter tag="game_state" value="multiplayer_building" />' + chr(10)
        if seg.count(anchor) != 1:
            raise SystemExit('remote players filter layout changed')
        special = ['hide_seek', 'race_encounter', 'flag_rush', 'infected', 'king', 'team_flag_rush', 'team_infected', 'team_king', 'team_race']
        seg = seg.replace(anchor, anchor + '                <!-- VCCC 43: any other state (estates...) that is not a special mode -->' + chr(10)
                          + '                <AndFilter>' + chr(10) + ''.join(f'                    <NotFilter tag="game_state" value="{g}" />' + chr(10) for g in special)
                          + '                </AndFilter>' + chr(10))
        t = t[:s0] + seg + t[s1:]
    # drivatars (white AI arrows) about the route line's width like everyone else
    g0 = t.index('<Group name="vehicle_festival_ai_local">')
    g1 = t.index('</Group>', g0)
    seg = t[g0:g1]
    old = '<TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />'
    if seg.count(old) != 1:
        raise SystemExit('drivatar size not found')
    seg = seg.replace(old, old + f'\n            <TransformScale order="101" value="{AI_ARROW:g}" factor="1" /> <!-- VCCC 43: drivatars smaller -->', 1)
    t = t[:g0] + seg + t[g1:]
    if not TRAFFIC:
        return t
    group = (TRAFFIC_GROUP.replace('{SIZE}', f'{TRAFFIC_SIZE * COMP:g}')
             .replace('{RIM}', f'{TRAFFIC_SIZE * TRAFFIC_RIM * COMP:g}'))
    return _once(t, '    <Group name="vehicle_player_remote_plain">', group + '    <Group name="vehicle_player_remote_plain">', 'traffic group')


TRAFFIC_SIZE = 0.14    # black core vs the stock 2x2 dot; with its rim ~0.19, still under other players' 0.25
TRAFFIC_RIM = 1.35     # thin white edge: a white dot this much bigger, drawn just underneath
TRAFFIC_GROUP = '''    <Group name="vehicle_vccc_traffic"> <!-- VCCC 43: traffic / open-world AI as tiny black dots with a thin white edge -->
        <Symbolizer type="icon" sort_order="149" sort_group="vehicle"> <!-- VCCC 43: thin white edge -->
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />
            <TransformScale order="101" value="{RIM}" factor="1" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_remote_player_default" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="230" />
            <ColourSecondary r="255" g="255" b="255" a="230" />
        </Symbolizer>
        <Symbolizer type="icon" sort_order="150" sort_group="vehicle"> <!-- VCCC 43: black core -->
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />
            <TransformScale order="101" value="{SIZE}" factor="1" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_remote_player_default" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="0" g="0" b="0" a="255" />
            <ColourSecondary r="0" g="0" b="0" a="255" />
        </Symbolizer>
        <AndFilter>
            <Filter tag="type" value="vehicle" />
            <Filter tag="game_state" value="free_roam" />
            <Filter tag="is_in_world_car" value="true" />
            <Filter tag="car_controller_state" value="ai" />
            <NotFilter tag="car_state" value="showcase" />
        </AndFilter>
    </Group>

'''


MAIN_VEH = 'MapProfiles/MapIncludes/MapIncludeMainVehicles.xml'
MAIN_ARROW = 0.6       # world-map player arrow vs the stock badge size


def main_vehicles(t):
    """World / pause map: other players drawn as the same white dart as the minimap (VCCC-CarArrow's sprite, turned to
    each car's heading) instead of the big coloured player badges; the badge's icon on top is hidden."""
    i = t.index('<Group name="vehicle_player_remote_pg_main_map">')
    j = t.index('</Group>', i)
    g = t[i:j]
    bg_s = g.index('<Symbolizer name="background"')
    bg_e = g.index('</Symbolizer>', bg_s)
    bg = g[bg_s:bg_e]
    for old, new in (('<TransformScale value="~scale" factor="1" />',
                      f'<TransformScale value="~scale" factor="1" /><TransformScale value="{MAIN_ARROW:g}" factor="1" /> <!-- VCCC 43: arrow size -->'),
                     ('<TransformViewOrientation />', '<TransformIconOrientation order="150" /> <!-- VCCC 43: turns with the car -->'),
                     ('<AtlasPos resource_key="remote_player_pg_background_pos" />', '<AtlasPos resource_key="pos_local_player" /> <!-- VCCC 43: the dart sprite -->'),
                     ('<AtlasSlots resource_key="minimap_vehicle_atlas_4x4" />', '<AtlasSlots resource_key="atlas_4x4" />'),
                     ('<Texture resource_key="minimap_vehicle_atlas_texture" />', '<Texture resource_key="atlas_texture" />'),
                     ('<ColourPrimary resource_key="remote_player_pg_background_color" />',
                      '<ColourPrimary r="255" g="255" b="255" a="255" /><ColourSecondary r="255" g="255" b="255" a="255" /> <!-- VCCC 43: white -->')):
        if bg.count(old) != 1:
            raise SystemExit(f'world map arrow: expected once, found {bg.count(old)}: {old}')
        bg = bg.replace(old, new)
    g = g[:bg_s] + bg + g[bg_e:]
    old = '<ColourPrimary resource_key="remote_player_pg_foreground_color" />'
    if g.count(old) != 1:
        raise SystemExit('world map badge icon colour not found')
    g = g.replace(old, '<ColourPrimary r="0" g="0" b="0" a="0" /> <!-- VCCC 43: badge icon hidden -->')
    return t[:i] + g + t[j:]


# ---- map icons at half opacity, thinner see-through routes (user 2026-11-19) ----
# These include files are shared by the HUD and the pause / world map, so both change.
ICON_ALPHA = 0.5
ICON_FILES = ['MapIncludeHUDAnchoredItems', 'MapIncludeHudPlaygroundGames', 'MapIncludeMainAmbientGameplay', 'MapIncludeMainBucketList',
              'MapIncludeMainCampaign', 'MapIncludeMainGenericTags', 'MapIncludeMainRewardBoards', 'MapIncludeMiscActivations',
              'MapIncludeRoutes', 'MapIncludeTreasureHunt']     # not MapIncludeHudVehicles: the player arrows keep their own looks
ROUTE_LINE = (6, 4)        # route line width (stock 13, and 7 on the expansion map): much less chunky
ROUTE_COLOURS = {'color_group_route': 'r="210" g="120" b="255" a="128"',    # group route = the friend / convoy bright purple, 50% (stock green)
                 'color_player_route': 'r="155" g="77" b="255" a="128"'}    # your route = your arrow's purple, 50% (stock red)


def _fade_icons(t):
    out, pos, n = [], 0, 0
    for m in re.finditer(r'(<Symbolizer type="icon"[^>]*>)(.*?)(</Symbolizer>)', t, re.S):
        body = m.group(2)
        body = re.sub(r'(<Colour(?:Primary|Secondary) r="[\d.]+" g="[\d.]+" b="[\d.]+" a=")([\d.]+)(")',
                      lambda c: c.group(1) + f'{float(c.group(2)) * ICON_ALPHA:g}' + c.group(3), body)
        if 'ColourPrimary' not in body:
            ind = body[body.rfind('\n') + 1:] if '\n' in body else ''
            body = body.rstrip() + f'\n{ind}    <ColourPrimary r="255" g="255" b="255" a="{255 * ICON_ALPHA:g}" /> <!-- VCCC 43: half opacity -->\n{ind}'
        out.append(t[pos:m.start()] + m.group(1) + body + m.group(3))
        pos = m.end()
        n += 1
    return ''.join(out) + t[pos:], n


def icons_fn(name):
    def fn(t):
        t, n = _fade_icons(t)
        if name == 'MapIncludeRoutes':
            for old, new in (('<Resource key="route_line_size" value="13" />', f'<Resource key="route_line_size" value="{ROUTE_LINE[0]}" /> <!-- VCCC 43 -->'),
                             ('<Resource key="route_line_size" value="7" />', f'<Resource key="route_line_size" value="{ROUTE_LINE[1]}" /> <!-- VCCC 43 -->'),
                             ('<ColourPrimary r="0" g="62" b="76" a="255"/>', '<ColourPrimary r="0" g="62" b="76" a="0"/> <!-- VCCC 43: no dark band under your route -->')):
                if t.count(old) != 1:
                    raise SystemExit(f'routes: {old}')
                t = t.replace(old, new)
        if name == 'MapIncludeHUDAnchoredItems':
            # the arrow clamped to the map edge for convoy / friends in another session: lime -> the friend purple
            for tag in ('ColourPrimary', 'ColourSecondary'):
                old = f'<{tag} r="202" g="255" b="2" a="127.5" />'
                if t.count(old) != 1:
                    raise SystemExit(f'off-screen player arrow {tag}: found {t.count(old)}')
                t = t.replace(old, f'<{tag} {FRIEND_COLOUR} /> <!-- VCCC 43: friend purple (was lime) -->')
        if not n:
            raise SystemExit(f'{name}: no icons found')
        return t
    return fn


def colours_fn(t):
    for key, val in ROUTE_COLOURS.items():
        t, k = re.subn(r'<Resource key="' + key + r'" r="\d+" g="\d+" b="\d+" a="\d+" />', f'<Resource key="{key}" {val} /> <!-- VCCC 43 -->', t)
        if k != 1:
            raise SystemExit(f'{key}: found {k}')
    return t


LINK_UP = 2            # LINK / CHAT row this much higher (BottomButtons margin 4 -> 6)
CHASE_STEP = 0.06      # seconds per edge, same pace as the pause tiles
LINK_FADE_AT = 0.26    # LINK holds while its chase runs, then fades as the options come in where it was


def chase_styles(prefix, binding, line, settle=None):
    """Four edge lines that draw round an element one after another (each scales 0 -> 1, like the boot bar), started
    when `binding` goes True and stopped when it goes False; with `settle` (a preset key) a thin border fades in
    after and stays."""
    def kt(x):
        return f'0:0:{x:05.2f}'
    s = CHASE_STEP
    fade_at, fade_end = s * 4 + 0.08, s * 4 + 0.3
    edges = {'Top': ('VerticalAlignment', 'Top', 'Height', '0,0.5', 'X', 0), 'Right': ('HorizontalAlignment', 'Right', 'Width', '0.5,0', 'Y', 1),
             'Bottom': ('VerticalAlignment', 'Bottom', 'Height', '1,0.5', 'X', 2), 'Left': ('HorizontalAlignment', 'Left', 'Width', '0.5,1', 'Y', 3)}
    I = ' ' * 12
    out = f'{I}<!-- VCCC 43: chase round {prefix} -->\n'
    for name, (ap, av, dim, origin, axis, i) in edges.items():
        key = f'VCCC_Style_{prefix}Chase{name}'
        sc = '<ScaleTransform ScaleX="0" ScaleY="1"/>' if axis == 'X' else '<ScaleTransform ScaleX="1" ScaleY="0"/>'
        fade = ('' if not settle else
                f'{I}                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity"><DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="1"/>'
                f'<DiscreteDoubleKeyFrame KeyTime="{kt(fade_at)}" Value="1"/><LinearDoubleKeyFrame KeyTime="{kt(fade_end)}" Value="0"/></DoubleAnimationUsingKeyFrames>\n')
        out += (f'{I}<Style x:Key="{key}" TargetType="{{x:Type local:FZMaterial}}">\n'
                f'{I}    <Setter Property="Color" Value="#FFFFFFFF"/>\n'
                f'{I}    <Setter Property="IsHitTestVisible" Value="False"/>\n'
                f'{I}    <Setter Property="{ap}" Value="{av}"/>\n'
                f'{I}    <Setter Property="{dim}" Value="{line}"/>\n'
                f'{I}    <Setter Property="RenderTransformOrigin" Value="{origin}"/>\n'
                f'{I}    <Setter Property="RenderTransform"><Setter.Value>{sc}</Setter.Value></Setter>\n'
                f'{I}    <Style.Triggers>\n'
                f'{I}        <DataTrigger Binding="{binding}" Value="True">\n'
                f'{I}            <DataTrigger.EnterActions>\n'
                f'{I}                <local:BeginUIStoryboard x:Name="{key}_Run">\n'
                f'{I}                    <local:UIStoryboard>\n'
                f'{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.Scale{axis})">'
                f'<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/><DiscreteDoubleKeyFrame KeyTime="{kt(s * i)}" Value="0"/>'
                f'<LinearDoubleKeyFrame KeyTime="{kt(s * (i + 1))}" Value="1"/></DoubleAnimationUsingKeyFrames>\n'
                + fade +
                f'{I}                    </local:UIStoryboard>\n'
                f'{I}                </local:BeginUIStoryboard>\n'
                f'{I}            </DataTrigger.EnterActions>\n'
                f'{I}            <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Run"/></DataTrigger.ExitActions>\n'
                f'{I}        </DataTrigger>\n'
                f'{I}    </Style.Triggers>\n'
                f'{I}</Style>\n')
    if settle:
        key = f'VCCC_Style_{prefix}ChaseSettle'
        out += (f'{I}<Style x:Key="{key}" TargetType="{{x:Type local:FZMaterial}}">\n'
                f'{I}    <Setter Property="Preset" Value="{{StaticResource {settle}}}"/>\n'
                f'{I}    <Setter Property="Color" Value="#CCFFFFFF"/>\n'
                f'{I}    <Setter Property="IsHitTestVisible" Value="False"/>\n'
                f'{I}    <Setter Property="Opacity" Value="0"/>\n'
                f'{I}    <Style.Triggers>\n'
                f'{I}        <DataTrigger Binding="{binding}" Value="True">\n'
                f'{I}            <DataTrigger.EnterActions>\n'
                f'{I}                <local:BeginUIStoryboard x:Name="{key}_Run">\n'
                f'{I}                    <local:UIStoryboard>\n'
                f'{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity"><DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>'
                f'<DiscreteDoubleKeyFrame KeyTime="{kt(fade_at)}" Value="0"/><LinearDoubleKeyFrame KeyTime="{kt(fade_end)}" Value="1"/></DoubleAnimationUsingKeyFrames>\n'
                f'{I}                    </local:UIStoryboard>\n'
                f'{I}                </local:BeginUIStoryboard>\n'
                f'{I}            </DataTrigger.EnterActions>\n'
                f'{I}            <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Run"/></DataTrigger.ExitActions>\n'
                f'{I}        </DataTrigger>\n'
                f'{I}    </Style.Triggers>\n'
                f'{I}</Style>\n')
    return out


def chase_overlay(prefix, indent, settle=False):
    I = ' ' * indent
    return (f'{I}<Grid IsHitTestVisible="False"> <!-- VCCC 43: chase -->\n'
            + ''.join(f'{I}    <local:FZMaterial Style="{{StaticResource VCCC_Style_{prefix}Chase{n}}}"/>\n' for n in ('Top', 'Right', 'Bottom', 'Left'))
            + (f'{I}    <local:FZMaterial Style="{{StaticResource VCCC_Style_{prefix}ChaseSettle}}"/>\n' if settle else '')
            + f'{I}</Grid>\n')


def link_flow(t):
    """ForzaLink: pressing LINK runs a quick chase round the button, then the button fades and the options fade in
    right where it was (they used to open above it). The highlighted option gets the same chase and settles into a
    thin border. LINK / CHAT sit LINK_UP higher and lose the white line under them."""
    # styles first (before the BottomButtons style, which is before the layout)
    item_bind = '{Binding IsSelected, RelativeSource={RelativeSource AncestorType={x:Type ListBoxItem}}}'
    styles = chase_styles('Link', '{Binding HasPage}', 2) + chase_styles('Item', item_bind, 3, settle='VCCC_Preset_StrokeSquare2')
    t = _once(t, '            <Style x:Key="VCCC_Style_BottomButtons"', styles + '            <Style x:Key="VCCC_Style_BottomButtons"', 'chase styles')
    # LINK holds for its chase, then fades in place (no slide); the options wait for it, then fade in
    old_out = t[t.index('<local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_Out">'):]
    old_out = old_out[:old_out.index('</local:UIStoryboard>') + len('</local:UIStoryboard>')]
    new_out = ('<local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_Out"> <!-- VCCC 43: chase first, then fade where it is -->\n'
               '                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{x:Null}">\n'
               '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.00" Value="1"/>\n'
               f'                    <DiscreteDoubleKeyFrame KeyTime="0:0:{LINK_FADE_AT:.2f}" Value="1"/>\n'
               f'                    <LinearDoubleKeyFrame KeyTime="0:0:{LINK_FADE_AT + 0.16:.2f}" Value="0"/>\n'
               '                </DoubleAnimationUsingKeyFrames>\n'
               '            </local:UIStoryboard>')
    t = t.replace(old_out, new_out, 1)
    old_in = ('<local:UIStoryboard x:Key="A_Storyboard_Options_FadeIn" DurationOverride="{StaticResource A_Duration_Options_FadeIn}">\n'
              '                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{x:Null}">\n'
              '                    <EasingDoubleKeyFrame KeyTime="0:0:1.0" Value="1" EasingFunction="{local:ExponentialEasing EasingMode=EaseInOut}"/>\n')
    new_in = ('<local:UIStoryboard x:Key="A_Storyboard_Options_FadeIn" DurationOverride="{StaticResource A_Duration_Options_FadeIn}"> <!-- VCCC 43: waits for LINK -->\n'
              '                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{x:Null}">\n'
              '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>\n'
              '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.5" Value="0"/>\n'
              '                    <EasingDoubleKeyFrame KeyTime="0:0:1.0" Value="1" EasingFunction="{local:ExponentialEasing EasingMode=EaseInOut}"/>\n')
    t = _once(t, old_in, new_in, 'options fade-in')
    # LINK / CHAT row 2 higher, no white line, chase on LINK
    t = _once(t, 'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,4" Grid.Row="0" Style="{StaticResource VCCC_Style_Bo',
              f'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,{4 + LINK_UP}" Grid.Row="0" Style="{{StaticResource VCCC_Style_Bo', 'link row up')
    line = '<local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF"/> <!-- VCCC 43: tag line -->'
    if t.count(line) != 2:
        raise SystemExit(f'LINK / CHAT lines: found {t.count(line)}')
    t = re.sub(r'\n[ \t]*' + re.escape(line), '', t)
    a = t.index('<Grid x:Name="AnnaButton"')
    k = t.index('<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#FF000000" Margin="-2"/>', a)
    k = t.index('\n', k) + 1
    t = t[:k] + chase_overlay('Link', 32) + t[k:]
    # options where LINK is: same bottom as the LINK row
    t = _once(t, 'Grid.Row="0" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,49"',
              f'Grid.Row="0" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,{4 + LINK_UP}"', 'options at LINK')
    # chase on the highlighted option (inside the options list's item container)
    o = t.index('<Grid x:Name="VCCC_Options"')
    tpl = ('<ControlTemplate TargetType="{x:Type ListBoxItem}">\n'
           '                                                    <ContentPresenter/>\n'
           '                                                </ControlTemplate>')
    j = t.index(tpl, o)
    new_tpl = ('<ControlTemplate TargetType="{x:Type ListBoxItem}">\n'
               '                                                    <Grid>\n'
               '                                                        <ContentPresenter/>\n'
               + chase_overlay('Item', 56, settle=True) +
               '                                                    </Grid>\n'
               '                                                </ControlTemplate>')
    t = t[:j] + new_tpl + t[j + len(tpl):]
    return t


REGION_TOP = (70, 100)   # region chip under the GPS chip; drops a row when the route distance chip is up


def region_under_gps(t):
    """The game's region name used to pop up across the top of the map, right over the GPS chips. Now it's a chip in
    the navi stack under the GPS chip (under the distance chip while a route is set) that stays up for as long as the
    game keeps the name filled in, and only shows once there is one. The pink edge flashes when you cross into a
    new region (same timing as the game's pop-up). The game's own pop-up text is still there, just invisible: its
    animation is what tells the game the pop-up has finished. If the game clears the name after the pop-up, the chip
    simply goes away again, same as before."""
    t = _once(t, '''            <Style x:Key="VCCC_Style_RegionStrip" TargetType="{x:Type Grid}">
''', f'''            <Style x:Key="VCCC_Style_RegionChip" TargetType="{{x:Type Grid}}">
                <Setter Property="Margin" Value="14,{REGION_TOP[0]},0,0"/>
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding CanShowDestination}}" Value="True"> <!-- route set: under the distance chip -->
                        <Setter Property="Margin" Value="14,{REGION_TOP[1]},0,0"/>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
            <Style x:Key="VCCC_Style_RegionStrip" TargetType="{{x:Type Grid}}">
''', 'region chip style')
    old = '''                <!-- VCCC 39: NOW ENTERING strip behind the region name -->
                <Grid Style="{StaticResource VCCC_Style_RegionStrip}" Grid.Column="0" Grid.Row="1" VerticalAlignment="Top" Height="58" Margin="6,34,6,0" IsHitTestVisible="False">
                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#EB000000"/>
                    <local:FZMaterial Color="#FFFF2BD6" HorizontalAlignment="Left" Width="3"/>
                    <local:FZTextBlock Text="NOW ENTERING" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.34" Color="#FFFF2BD6" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,8,0,0"/>
                </Grid>
                <!-- VCCC 28: region name over the top of the map (it used to sit above the map and shift it) -->
                <local:FZTextBlock x:Name="RegionEnteredText"
                                   Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"
                                   Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"
                                   Effect="{StaticResource A_DropShadowEffect_StatusHud}"
                                   VerticalAlignment="Top"
                                   Margin="0,62,0,0"
                                   Grid.Column="0"
                                   Grid.Row="1"/>
'''
    new = '''                <!-- region chip in the navi stack, under the GPS chip: up whenever the game has a region name, pink edge flash on a new region -->
                <Grid Style="{StaticResource VCCC_Style_RegionChip}" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Left" VerticalAlignment="Top" IsHitTestVisible="False"
                      Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}">
                    <Grid Visibility="{Binding EnteredRegionName, Converter={StaticResource A_StringVisConverter}}">
                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#EB000000" Margin="-7,-5,-7,-6"/>
                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" Margin="-7,-5,-7,-6"/>
                        <Grid Style="{StaticResource VCCC_Style_RegionStrip}" HorizontalAlignment="Left" Width="3" Margin="-7,-5,0,-6">
                            <local:FZMaterial Color="#FFFF2BD6"/>
                        </Grid>
                        <StackPanel HorizontalAlignment="Left">
                            <local:FZTextBlock Text="REGION" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.34" Color="#B3FFFFFF" HorizontalAlignment="Left"/>
                            <local:FZTextBlock Text="{Binding EnteredRegionName}" FontFamily="Horizon_A" CapHeight="13" TrackingAdjust="0.08" Color="#FFFFFFFF"
                                               Effect="{StaticResource A_DropShadowEffect_StatusHud}" HorizontalAlignment="Left" TextAlignment="Left"
                                               TextWrapping="Wrap" MaxWidth="300" Margin="0,7,0,0"/>
                        </StackPanel>
                    </Grid>
                    <!-- the game's own pop-up text, kept but unseen: its animation tells the game the pop-up is done -->
                    <Grid Opacity="0">
                        <local:FZTextBlock x:Name="RegionEnteredText" Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"/>
                    </Grid>
                </Grid>
'''
    return _once(t, old, new, 'region chip')


def hud_full(t):
    """Everything build 43 does to HUDAnnaControl (the CarSprite option uses it too)."""
    return region_under_gps(unify(link_flow(hud(t))))


CHIP_ALPHA = 'EB'   # one see-through level for every small dark chip (they were E6, EB and F2)


def unify(t):
    """One black, one white: every near-black (#..050508) becomes #..000000 and the near-white E8EBEF becomes
    FFFFFF, each keeping its own transparency; the small dark chips (GPS / distance / option rows, the tag and the
    LINK / CHAT buttons, chat cards) all share CHIP_ALPHA. Bigger panels (map glass, boot, recal) keep their levels."""
    t, a = re.subn(r'#(?:E6|F2)050508\b', f'#{CHIP_ALPHA}000000', t, flags=re.I)
    t, b = re.subn(r'#([0-9A-Fa-f]{2})050508\b', r'#\g<1>000000', t, flags=re.I)
    t, c = re.subn(r'#([0-9A-Fa-f]{2})E8EBEF\b', r'#\g<1>FFFFFF', t, flags=re.I)
    print(f'  one black / one white: {a} chip(s) to #{CHIP_ALPHA}, {b} other black(s), {c} white(s)')
    return t


STOCK_AGAIN = ['Scenes/Anthem/A_LiveryVinylSelect.xaml']   # carried over from build 15 with no minimap edit, gone stale


def stock_fn(entry):
    """The current game's copy of an entry. The vinyl picker page rode along from build 15 with an old
    ItemsSource binding the game has since dropped; the map never needed it, so it goes back to stock."""
    def fn(_t):
        import game_path
        return zipfile.ZipFile(game_path.media('UI.zip')).read(entry).decode('utf-8-sig').replace('\r\n', '\n')
    return fn


def map_edits(zf):
    names = {n.split('/')[-1].lower(): n for n in zipfile.ZipFile(zf).namelist()}
    edits = [(names[f.lower() + '.xml'], icons_fn(f)) for f in ICON_FILES]
    edits.append((names['mapincludecolorblindmodedefault.xml'], colours_fn))   # the default palette only
    edits += [(e, stock_fn(e)) for e in STOCK_AGAIN]
    return edits


def main():
    configure()
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * COMP, 0.4 * COMP, OTHER_DOT * COMP
    m37.YOU = m37.YOU * COMP
    m37.YOU = m37.YOU * YOU_SIZE
    m35.YOU = m35.YOU * YOU_SIZE
    m37.FRIEND_ARROW = m37.YOU * 0.75 * FRIEND_GROW
    m37.YOU = m37.YOU * YOU_GROW
    m35.YOU = m35.YOU * YOU_GROW
    os.makedirs(W, exist_ok=True)
    for src, dst, mod in JOBS:
        os.makedirs(os.path.join(ROOT, 'mods', mod, 'mediapc'), exist_ok=True)
        zf = os.path.join(B, src)
        args = []
        for entry, fn in [(m34.ENTRY, hud_full), (m34.VEH, vehicles), (MAIN_VEH, main_vehicles), (m41.BRIO, m41.brio)] + map_edits(zf):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        shutil.copyfile(os.path.join(B, dst), os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI.zip'))
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}; staged in {mod}')


if __name__ == '__main__':
    main()
