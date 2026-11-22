"""Bottom-left corner 1.1x (on top of the in-game HUD scale, now 80%): the minimap block (chips, chat, map, HUD arrow) and the drift radar scale together from the
screen's bottom-left corner; the convoy list keeps its size and sits just above the bigger map; the FPS counter and the
pop-up banner follow the map; the skill score moves right so long scores don't run off the screen. Layout only:
nothing here touches the map camera or the player rules. Refuses to run twice.

  themes (A_Hud: DarkMode, Black Ice, GlassArt, GlassArt-Chase): HUDAnnaControl ScaleTransform about the HUD's
    bottom-left; radar dock and scale x S; convoy list bottom 807 -> just over the new map top; skill feed left margin.
  minimap mods (A_NotificationLayer): banner width/bottom and size x S, FPS spot and size x S.
  scripts/Mod-Menu.ps1 $ToastPos follows the banner (the installer rewrites it per screen).

python -I tools/set_corner_scale.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 1.1                  # with the in-game HUD scale at 80% (user, 2026-11-22) on top
MARK = 'vibeLiNK corner'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
MAP_TOP = 689            # map frame top over the screen bottom now (measured in game, HUD units)
CONVOY_GAP = 10          # convoy list bottom over the new map top
SKILL_LEFT = 80          # skill feed left margin (was 7; long scores ran off the left edge)
CONVOY_SCALE = 1.0       # convoy list size (was 1.2; 'pretty big already')
CHIP_LEFT = 7 * 1.25     # GPS/COMMS boxes' left inset inside the map (7, navi stack 1.25x)
CHIP_W = 190 * 1.25      # GPS/COMMS box width in map units (navi stack 1.25x)


def g(v):
    return f'{v:g}'


def rw(path, fn):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    t2 = fn(t)
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t2.encode('utf-8'))


def one(t, old, new, what):
    if t.count(old) != 1:
        raise SystemExit(f'{what}: found {t.count(old)} times')
    return t.replace(old, new)


def theme(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = one(t, 'x:Name="VCCC_Anna"/>',
            f'x:Name="VCCC_Anna" RenderTransformOrigin="0,1"><local:HUDAnnaControl.RenderTransform><ScaleTransform ScaleX="{g(S)}" ScaleY="{g(S)}"/>'
            f'</local:HUDAnnaControl.RenderTransform></local:HUDAnnaControl> <!-- {MARK}: minimap block {g(S)}x from the bottom-left -->', 'minimap host')
    t = one(t, '<Thickness x:Key="VCCC_Thickness_RadarDock">322,0,0,36</Thickness>',
            f'<Thickness x:Key="VCCC_Thickness_RadarDock">{g(322 * S)},0,0,{g(36 * S)}</Thickness> <!-- {MARK} -->', 'radar dock')
    t = one(t, '<Grid.RenderTransform><ScaleTransform ScaleX="0.864" ScaleY="0.864"/></Grid.RenderTransform> <!-- VCCC radar scale -->',
            f'<Grid.RenderTransform><ScaleTransform ScaleX="{g(round(0.864 * S, 4))}" ScaleY="{g(round(0.864 * S, 4))}"/></Grid.RenderTransform> <!-- VCCC radar scale ({MARK}) -->', 'radar scale')
    t = one(t, 'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="7,0,0,807" RenderTransformOrigin="0,1">',
            f'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{g(round((7 + CHIP_LEFT) * S, 1))},0,0,{g(round(MAP_TOP * S + CONVOY_GAP))}" RenderTransformOrigin="0,1"> <!-- {MARK}: convoy over the bigger map, lined up with the GPS boxes -->', 'convoy list')
    t = one(t, '<local:HUDMiniLeaderboardControl.RenderTransform><ScaleTransform ScaleX="1.2" ScaleY="1.2"/></local:HUDMiniLeaderboardControl.RenderTransform>',
            f'<local:HUDMiniLeaderboardControl.RenderTransform><ScaleTransform ScaleX="{g(CONVOY_SCALE)}" ScaleY="{g(CONVOY_SCALE)}"/></local:HUDMiniLeaderboardControl.RenderTransform>', 'convoy scale')
    t = one(t, '<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Top" Height="260" Margin="7,36,0,0"',
            f'<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Top" Height="260" Margin="{SKILL_LEFT},36,0,0"', 'skill feed')
    return t


ROW_W = round(CHIP_W * S / CONVOY_SCALE, 1)   # convoy rows as wide as the GPS boxes on screen
HEAD_OLD = """                                  Color="#CC000000"
                                  Preset="{FZMaterialPresetGlass BlurAmount=Medium}"
                                  Margin="{StaticResource A_Thickness_TemplateSelectionTitleMargin}">
                    <Grid>
                        <local:FZMaterial Height="{StaticResource A_Double_HUDMiniLeaderboard_RowHeight}"
                                          Width="{StaticResource A_Double_HUDMiniLeaderboard_RowHeight}"
                                          Color="#33000000"
                                          HorizontalAlignment="Right">
                            <local:FZTextBlock Text="{Binding MemberDisplayCount}"
                                               Style="{StaticResource A_Style_FZTextBlock_MiniLeaderboard_Header}"
                                               Color="White"
                                               FontFamily="Horizon_A"
                                               CapHeight="18"
                                               VerticalAlignment="Center"
                                               HorizontalAlignment="Center"/>
                        </local:FZMaterial>
                        <local:FZTextBlock Text="{local:Loc InGame.IDS_GameParty}"
                                           Style="{StaticResource A_Style_FZTextBlock_MiniLeaderboard_Header}"
                                           Color="White"
                                           FontFamily="Horizon_A"
                                           VerticalAlignment="Center"
                                           HorizontalAlignment="Left"
                                           Margin="10,0"/>
                    </Grid>"""
HEAD_NEW = """                                  Color="#EB000000"
                                  Margin="{StaticResource A_Thickness_TemplateSelectionTitleMargin}"> <!-- vibeLiNK corner: convoy header in the GPS box look -->
                    <Grid>
                        <local:FZMaterial Preset="{RoundtangleStroke CornerRadius=0, Thickness=1.5}" Color="#80FFFFFF"/>
                        <local:FZTextBlock Text="{Binding MemberDisplayCount}"
                                           Style="{StaticResource A_Style_FZTextBlock_MiniLeaderboard_Header}"
                                           Color="White" FontFamily="Horizon_A" CapHeight="12" TrackingAdjust="0.16"
                                           VerticalAlignment="Center" HorizontalAlignment="Right" Margin="0,0,10,0"/>
                        <local:FZTextBlock Text="{Binding Source={local:Loc InGame.IDS_GameParty}, Converter={StaticResource A_StringToUpper}}"
                                           Style="{StaticResource A_Style_FZTextBlock_MiniLeaderboard_Header}"
                                           Color="White" FontFamily="Horizon_A" CapHeight="12" TrackingAdjust="0.16"
                                           VerticalAlignment="Center" HorizontalAlignment="Left" Margin="10,0"/>
                    </Grid>"""


def convoy(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    t = one(t, HEAD_OLD, HEAD_NEW, 'convoy header')
    for key, old in (('RowWidth', 290), ('ConvoyRowWidth', 290), ('TextWidth', 212)):
        new = ROW_W if key != 'TextWidth' else round(212 - (290 - ROW_W), 1)
        t = one(t, f'<System:Double x:Key="A_Double_MiniLeaderboard_{key}">{old}</System:Double>',
                f'<System:Double x:Key="A_Double_MiniLeaderboard_{key}">{g(new)}</System:Double>', key)
    return t.replace('\n', nl)


def notif(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = one(t, '<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="446" Margin="0,0,0,19">',
            f'<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="{g(446 * S)}" Margin="0,0,0,{g(19 * S)}">', 'banner box')
    t = one(t, '<local:NotificationPopupControl.LayoutTransform><ScaleTransform ScaleX="0.6" ScaleY="0.6"/></local:NotificationPopupControl.LayoutTransform>',
            f'<local:NotificationPopupControl.LayoutTransform><ScaleTransform ScaleX="{g(0.6 * S)}" ScaleY="{g(0.6 * S)}"/></local:NotificationPopupControl.LayoutTransform> <!-- {MARK} -->', 'banner size')
    t = one(t, 'Margin="44.5,0,0,28"', f'Margin="{g(44.5 * S)},0,0,{g(28 * S)}"', 'fps spot')
    t = one(t, 'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.08" Color="#E6FFFFFF">',
            f'FontFamily="Horizon_A" CapHeight="{g(9 * S)}" TrackingAdjust="0.08" Color="#E6FFFFFF"> <!-- {MARK} -->', 'fps size')
    return t


def main():
    done = []
    for m in THEMES:
        p = os.path.join(ROOT, 'mods', m, 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
        rw(p, theme)
        rw(os.path.join(ROOT, 'mods', m, 'mediapc', 'UI', 'Controls', 'HUDMiniLeaderboardControl.xaml'), convoy)
        done.append(m)
    for m in sorted(os.listdir(os.path.join(ROOT, 'mods'))):
        p = os.path.join(ROOT, 'mods', m, 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_NotificationLayer.xaml')
        if m.startswith('VCCC-Minimap') and m != 'VCCC-Minimap-EstateTest' and os.path.exists(p) and 'vibeLiNK fps' in open(p, encoding='utf-8-sig').read():
            rw(p, notif)
            done.append(m)
    mm = os.path.join(ROOT, 'scripts', 'Mod-Menu.ps1')
    t = open(mm, 'rb').read().decode('ascii')
    old = "$ToastPos = [ordered]@{ '3840x1600' = '446,19'; '1080p' = '446,19'; '1440p' = '446,19'; '4K' = '446,19' }"
    v = f'{g(446 * S)},{g(19 * S)}'
    t = one(t, old, old.replace("'446,19'", f"'{v}'"), 'Mod-Menu ToastPos')
    open(mm, 'wb').write(t.encode('ascii'))
    print(f'{MARK} {g(S)}x: ' + ', '.join(done) + ', Mod-Menu')


if __name__ == '__main__':
    main()
