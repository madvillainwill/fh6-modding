"""Convoy list -> black status boxes like the navi stack's GPS// / COMMS// rows (refuses to run twice).

Only the Party (convoy) display mode changes. It gets its own row template, VCCC_DataTemplate_ListItem_Convoy, so the
PLAYERS (Session) and StuntParty lists keep the old look, and the shared row keys stay put. Party's CONVOY header goes
(empty template), the rows stay bottom-anchored and grow up. Each row is one ForzaLink menu column wide, 23 stack units
tall like the navi boxes (35.9375 HUD units), 2 stack units apart, same glass, edge, font and inset. Status icon at the
right edge inside the box, leader star just left of it, both lilac when it's the leader. No badge, no separator.

The host's Margin in A_Hud stays exactly what set_theme_layout.py writes (19.7 + map left - 7, 886 + map top - 844), so
the installer's layout bake keeps working and keeps following the map. The nudge rides on the host's RenderTransform
instead: a fixed TranslateTransform after the scale puts the box edge on the navi boxes (x 15.75) and the bottom row's
glass one grid line (12 units) over the map top. Item-level shifts would get eaten by the list's ClipToBounds; a
transform on the host doesn't. Event score baked or not, doesn't matter.

python -I tools/make_convoy_rows.py [--width W] [--left X] <theme mod folder> [<theme mod folder> ...]
  --width / --left = column width and glass left edge in HUD units, for when the 2x2 ForzaLink menu lands elsewhere
"""
import os
import re
import sys

MARK = 'vibeLiNK convoy rows'
CONTROL = os.path.join('mediapc', 'UI', 'Controls', 'HUDMiniLeaderboardControl.xaml')
HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')

# geometry, HUD units at 66% (the host scale is 1, so control units = HUD units)
NAVI = 1.5625               # navi stack: 1.25 (stack) x 1.25 (corner)
ROW_W = 172.37              # one column of the 2x2 ForzaLink menu (planned size; check it once the menu exists, --width)
ROW_H = 23 * NAVI           # 35.9375, the GPS box
GAP = 2 * NAVI              # 3.125, the navi boxes' gap
EDGE = 2 * NAVI             # 3.125, StrokeSquare2 under the stack scale
INSET = 7 * NAVI            # 10.9375, text in from the box edge (GPS//)
ICON = 20
ICON_IN = 8                 # icon in from the right edge
ROW3_PAD = 4                # the control's Row 3 under the list (timers are collapsed in free roam)
BOX_LEFT = 15.75            # navi box left edge: 7 + 1.25*(7*1.25 - 1.75)
MAP_TOP = 844               # Standard map top (19 + 825)
HOST_LEFT, HOST_BOTTOM = 19.7, 886      # what set_theme_layout.py writes for Standard (it moves it with the map)
GRID = 12                   # one grid line; the row gap sits on top of each row, so the bottom glass is the list bottom


def fmt(v):
    s = f'{round(v, 4):.4f}'.rstrip('0').rstrip('.')
    return s if s != '-0' else '0'


def presets(row_w):
    return f'''            <!-- {MARK}: convoy members as navi boxes, one ForzaLink column wide (tools/make_convoy_rows.py). Party only; PLAYERS keeps its rows -->
            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_ConvoySquare"
                BasedOn="{{StaticResource A_FZMaterialPreset_FlatPanel_Base}}"
                CornerRadius="0,0,0,0"/>
            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_ConvoyEdge"
                BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"
                CornerRadius="0,0,0,0"
                Thickness="{fmt(EDGE)}"/>

            <!-- font lives in a style so the leader trigger can still recolour it (a local Color would beat it) -->
            <Style x:Key="VCCC_Style_FZTextBlock_ConvoyName" TargetType="{{x:Type local:FZTextBlock}}" BasedOn="{{StaticResource A_Style_FZTextBlock_HUDBase}}">
                <Setter Property="FontFamily" Value="Horizon_C" />
                <Setter Property="CapHeight" Value="10" />
                <Setter Property="TrackingAdjust" Value="-0.02" />
                <Setter Property="Color" Value="#FFFFFFFF" />
                <Setter Property="Effect" Value="{{StaticResource VCCC_Effect_TextEdge}}" />
                <Setter Property="HorizontalAlignment" Value="Left" />
                <Setter Property="VerticalAlignment" Value="Center" />
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding IsLeader}}" Value="True">
                        <Setter Property="Color" Value="#FFC9A6FF" />
                    </DataTrigger>
                </Style.Triggers>
            </Style>

            <Style x:Key="VCCC_Style_FZMaterial_ConvoyLeader" TargetType="{{x:Type local:FZMaterial}}" BasedOn="{{StaticResource A_Style_FZMaterial_LeaderIconContainer}}">
                <Setter Property="Width" Value="{ICON}" />
                <Setter Property="Height" Value="{ICON}" />
                <Setter Property="Margin" Value="0,0,4,0" />
                <Setter Property="VerticalAlignment" Value="Center" />
            </Style>

            <Style x:Key="VCCC_Style_FZMaterial_ConvoyLeaderIcon" TargetType="{{x:Type local:FZMaterial}}" BasedOn="{{StaticResource A_Style_FZMaterial_LeaderIcon}}">
                <Setter Property="Color" Value="#FFC9A6FF" />
                <Setter Property="Width" Value="{ICON}" />
                <Setter Property="Height" Value="{ICON}" />
                <Setter Property="Margin" Value="0" />
            </Style>

            <!-- the gap sits on top of each row, so the bottom row's glass is the list's bottom edge -->
            <DataTemplate x:Key="VCCC_DataTemplate_ListItem_Convoy">
                <Grid Visibility="{{Binding IsVisible, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}}}" Width="{fmt(row_w)}" Height="{fmt(ROW_H)}" Margin="0,{fmt(GAP)},0,0" HorizontalAlignment="Left">
                    <local:FZMaterial x:Name="MainMaterial" Preset="{{StaticResource VCCC_Preset_ConvoySquare}}" Color="#E6050508"/>
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_ConvoyEdge}}" Color="#59FFFFFF"/>
                    <DockPanel Margin="{fmt(INSET)},0,{ICON_IN},0">
                        <Grid DockPanel.Dock="Right" Width="{ICON}" Height="{ICON}" VerticalAlignment="Center">
                            <local:FZMaterial x:Name="EventIcon" Style="{{StaticResource A_Style_FZMaterial_EventIcon}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                            <local:FZMaterial x:Name="RichPresenceIconOverride" Style="{{StaticResource A_Style_FZMaterial_RichPresenceIconOverride}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                            <local:FZMaterial x:Name="RichPresenceIcon" Style="{{StaticResource A_Style_FZMaterial_RichPresenceIcon}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                            <local:FZMaterial x:Name="PartyIcon" Style="{{StaticResource A_Style_FZMaterial_PartyIcon_MiniLeaderboard}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                            <local:FZMaterial x:Name="DisconnectedIcon" Style="{{StaticResource A_Style_FZMaterial_DisconnectedIcon_MiniLeaderboard}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                            <ProgressBar x:Name="WaitSpinner" Style="{{StaticResource A_Style_ProgressBar_WaitSpinner_Connecting}}" Width="{ICON}" Height="{ICON}" Margin="0"/>
                        </Grid>
                        <local:FZMaterial x:Name="LeaderMaterial" DockPanel.Dock="Right" Style="{{StaticResource VCCC_Style_FZMaterial_ConvoyLeader}}">
                            <local:FZMaterial x:Name="LeaderIcon" Style="{{StaticResource VCCC_Style_FZMaterial_ConvoyLeaderIcon}}"/>
                        </local:FZMaterial>
                        <!-- long tags shrink to fit instead of running under the icons -->
                        <Viewbox StretchDirection="DownOnly" Stretch="Uniform" HorizontalAlignment="Left" VerticalAlignment="Center" Margin="0,0,6,0">
                            <local:FZTextBlock x:Name="GamertagText" Text="{{Binding UserProfile.FormattedGamertag}}" Style="{{StaticResource VCCC_Style_FZTextBlock_ConvoyName}}"/>
                        </Viewbox>
                    </DockPanel>
                </Grid>
            </DataTemplate>

'''

# (old, new, how many times old must be there)
def control_edits(row_w):
    return [
    # new presets/styles/template go in right after the Party template, before anything that points at them
    ('            <DataTemplate x:Key="A_DataTemplate_ListItem_HorizonStory">\n',
     presets(row_w) + '            <DataTemplate x:Key="A_DataTemplate_ListItem_HorizonStory">\n', 1),
    # no CONVOY header bar for Party
    ('<local:MappingConverterEntry Key="{x:Static local:MiniLeaderboardDisplayMode.Party}" Value="{StaticResource A_ControlTemplate_ContentControl_PartyCount}" />',
     f'<local:MappingConverterEntry Key="{{x:Static local:MiniLeaderboardDisplayMode.Party}}" Value="{{StaticResource A_ControlTemplate_ContentControl_Invisible}}" /> <!-- {MARK}: no header -->', 1),
    # Party rows use the box template; Session and StuntParty keep A_DataTemplate_ListItem_Party
    ('<local:MappingConverterEntry Key="{x:Static local:MiniLeaderboardDisplayMode.Party}" Value="{StaticResource A_DataTemplate_ListItem_Party}" />',
     f'<local:MappingConverterEntry Key="{{x:Static local:MiniLeaderboardDisplayMode.Party}}" Value="{{StaticResource VCCC_DataTemplate_ListItem_Convoy}}" /> <!-- {MARK} -->', 1),
]

# the host line (its margin is set_theme_layout's, left alone) and the scale-1 RenderTransform on the line under it
HOST = re.compile(r'(<local:HUDMiniLeaderboardControl HUDData\.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" '
                  r'VerticalAlignment="Bottom" Margin="-?[\d.]+,0,0,-?[\d.]+" RenderTransformOrigin="0,1">[^\n]*\n[ \t]*'
                  r'<local:HUDMiniLeaderboardControl\.RenderTransform>)<ScaleTransform ScaleX="1" ScaleY="1"/>'
                  r'(</local:HUDMiniLeaderboardControl\.RenderTransform>[^\n]*)')


def load(path):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw[3:].decode('utf-8') if bom else raw.decode('utf-8')
    crlf = '\r\n' in text
    if crlf and text.replace('\r\n', '').count('\n'):
        raise SystemExit(f'{path}: mixed line endings, not touching it')
    return text.replace('\r\n', '\n'), bom, crlf


def save(path, text, bom, crlf):
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + data)


def edit_control(t, row_w):
    for old, new, n in control_edits(row_w):
        got = t.count(old)
        if got != n:
            raise SystemExit(f'control: expected {n}x, found {got}x: {old.strip()[:90]}')
        t = t.replace(old, new)
    return t


def shift(box_left):
    # fixed nudge from the spot set_theme_layout writes; a RenderTransform's y points down
    return box_left - HOST_LEFT, (HOST_BOTTOM + ROW3_PAD) - (MAP_TOP + GRID)


def edit_hud(t, box_left):
    hits = HOST.findall(t)
    if len(hits) != 1:
        raise SystemExit(f'A_Hud: convoy host with a scale-1 RenderTransform found {len(hits)}x, expected 1')
    dx, dy = shift(box_left)
    note = f' <!-- {MARK}: nudged {fmt(dx)},{fmt(dy)} so the box edge sits at x {fmt(box_left)} and the bottom row 12 over the map top -->'
    return HOST.sub(lambda m: f'{m.group(1)}<TransformGroup><ScaleTransform ScaleX="1" ScaleY="1"/>'
                              f'<TranslateTransform X="{fmt(dx)}" Y="{fmt(dy)}"/></TransformGroup>{m.group(2)}{note}', t)


def main():
    args, row_w, box_left, folders = sys.argv[1:], ROW_W, BOX_LEFT, []
    while args:
        a = args.pop(0)
        if a in ('--width', '--left'):
            if not args:
                raise SystemExit(f'{a} needs a number')
            v = float(args.pop(0))
            if a == '--width':
                row_w = v
            else:
                box_left = v
        else:
            folders.append(a)
    if not folders:
        raise SystemExit(__doc__)
    jobs = []
    for f in folders:
        cpath, hpath = os.path.join(f, CONTROL), os.path.join(f, HUD)
        for p in (cpath, hpath):
            if not os.path.exists(p):
                raise SystemExit(f'missing {p}')
        (ct, cb, cc), (ht, hb, hc) = load(cpath), load(hpath)
        if MARK in ct or MARK in ht:
            raise SystemExit(f'{f}: already done ({MARK} is in there), not running twice')
        jobs.append((cpath, edit_control(ct, row_w), cb, cc))
        jobs.append((hpath, edit_hud(ht, box_left), hb, hc))
    # everything checked first, then written
    for path, text, bom, crlf in jobs:
        save(path, text, bom, crlf)
        print(f'done: {path}')
    dx, dy = shift(box_left)
    print(f'rows {fmt(row_w)} x {fmt(ROW_H)}, pitch {fmt(ROW_H + GAP)}, glass x {fmt(box_left)}-{fmt(box_left + row_w)}; '
          f'host margin left as is ({HOST_LEFT} + map left - 7, {HOST_BOTTOM} + map top - 844), nudge {fmt(dx)},{fmt(dy)} '
          f'-> bottom row glass at map top + {GRID}')


if __name__ == '__main__':
    main()
