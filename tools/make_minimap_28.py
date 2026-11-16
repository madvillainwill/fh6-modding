"""Minimap build 28 from build 27 (base + north-up): a compact block that fits at any HUD scale, with pops of colour.

Layout (HUD units; at 100% HUD the screen is 1080 tall, at 66% about 1636):
- Map 340x480 (27: 470x720). Block = 7 margin + 480 map + 4 + 37 LINK/CHAT row = 528 up from the bottom.
- The LINK / CHAT options and chat history used to sit above the map in a 216-unit box that
  took up room even when closed, so everything above the map had to start ~950 up (more than
  the whole screen at 100% HUD). They now open in a second column right of the map, bottom-aligned.
- The region name ("Tokyo", ...) used to sit above the map and push it around; it now shows over the top of the map.

Colour pops (sharp, no blur, then straight back to black):
- A hot-pink wash + pink frame flashes over the map when LINK or CHAT opens, on entering a region
  and when a destination is set, then fades back to the black frame in under a second.
- The LINK / CHAT outline lights up hot pink while active (was the game's blue / purple).

python -I tools/make_minimap_28.py [--width 340 --height 480]
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b28')
JOBS = [('UI_27_sleek.zip', 'UI_28_compact.zip'), ('UI_27n_sleek_northup.zip', 'UI_28n_compact_northup.zip')]
ENTRY = 'Controls/HUDAnnaControl.xaml'
PINK = '#FFFF2BD6'

FLASH_TRIGGER = '''                                <DataTrigger Binding="{{Binding {b}}}" Value="True">
                                    <DataTrigger.EnterActions>
                                        <local:BeginUIStoryboard Storyboard="{{StaticResource VCCC_Storyboard_Flash}}"/>
                                    </DataTrigger.EnterActions>
                                </DataTrigger>
'''
FLASH = ('''                    <!-- VCCC 28: hot-pink pop over the map when something activates, straight back to black -->
                    <Grid x:Name="VCCC_Flash" IsHitTestVisible="False" ZPanel.ZIndex="5" Opacity="0">
                        <Grid.Style>
                            <Style TargetType="{x:Type Grid}">
                                <Style.Triggers>
'''
         + ''.join(FLASH_TRIGGER.format(b=b) for b in ('IsAnnaVisible', 'IsQuickChatVisible', 'IsEnteredNewRegion', 'CanShowDestination'))
         + f'''                                </Style.Triggers>
                            </Style>
                        </Grid.Style>
                        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#47FF2BD6"/>
                        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_MapFrame}}" Color="{PINK}" Margin="-2"/>
                    </Grid>
''')


STORYBOARD = ('''
            <!-- VCCC 28: the hot-pink pop over the map (VCCC_Flash): on, hold, fade back to black -->
            <local:UIStoryboard x:Key="VCCC_Storyboard_Flash">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.Opacity)" Storyboard.TargetName="{x:Null}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="1"/>
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.12" Value="1"/>
                    <EasingDoubleKeyFrame KeyTime="0:0:0.8" Value="0" EasingFunction="{local:ExponentialEasing EasingMode=EaseOut}"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>''')


def edits(w, h):
    return [
        ('<System:Double x:Key="A_Double_Map_Width">470</System:Double> <!-- VCCC 21: narrower (13: 551); stock 300 -->',
         f'<System:Double x:Key="A_Double_Map_Width">{w}</System:Double> <!-- VCCC 28: fits at 100% HUD (21: 470); stock 300 -->'),
        ('<System:Double x:Key="A_Double_Map_Height">720</System:Double> <!-- VCCC 21: taller (13: 614) -->',
         f'<System:Double x:Key="A_Double_Map_Height">{h}</System:Double> <!-- VCCC 28: fits at 100% HUD (21: 720) -->'),
        # LINK / CHAT outline: hot pink while active
        ('<Setter Property="Color" Value="{StaticResource A_Color_Anna_Activated}"/>\n                    </MultiDataTrigger>',
         f'<Setter Property="Color" Value="{PINK}"/> <!-- VCCC 28: hot pink while active -->\n                    </MultiDataTrigger>'),
        ('<Setter Property="Color" Value="{StaticResource A_Color_QuickChat_Activated}"/>\n                    </MultiDataTrigger>',
         f'<Setter Property="Color" Value="{PINK}"/> <!-- VCCC 28: hot pink while active -->\n                    </MultiDataTrigger>'),
        # the flash goes where build 16's glow was
        ('                    <!-- VCCC 27: ForzaLink edge glow removed; the LINK / CHAT outline still lights up -->\n', FLASH),
        ('<DropShadowEffect x:Key="VCCC_Effect_PinkGlow" ShadowDepth="0" BlurRadius="10" Color="#FFFF2BD6"/>',
         '<DropShadowEffect x:Key="VCCC_Effect_PinkGlow" ShadowDepth="0" BlurRadius="10" Color="#FFFF2BD6"/>' + STORYBOARD),
    ]


def blocks(t):
    # 1. lift the options / history box out of the row above the map
    m = re.search(r'\n {12}<!-- vibecheckUI: LINK / ANNA options live under the map -->\n( {12}<Grid x:Name="VCCC_Options".*?\n {12}</Grid>\n)(?=\n {12}<Grid Grid\.Row="1">)', t, re.S)
    if not m:
        raise SystemExit('options block not found')
    opts = m.group(1)
    t = t[:m.start()] + '\n' + t[m.end():]
    head = ' ' * 12 + '<Grid x:Name="VCCC_Options" Grid.Row="0" Width="{StaticResource A_Double_Map_Width}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,4">'
    if not opts.startswith(head):
        raise SystemExit('options head changed')
    opts = (' ' * 12 + '<Grid x:Name="VCCC_Options" Width="{StaticResource A_Double_Map_Width}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom">'
            + opts[len(head):])
    opts = '\n'.join(('    ' + ln) if ln else ln for ln in opts.split('\n'))   # 12 -> 16 indent
    # 2. ...and into the Messages cell right of the map
    old_msg = ('                <Grid x:Name="Messages"\n'
               '                    Width="{StaticResource A_Double_Map_Width}" \n'
               '                    Height="{StaticResource A_Double_Map_Height}"\n'
               '                    Grid.Column="1"\n'
               '                    Grid.Row="1"\n'
               '                    Margin="30,0,0,0">\n'
               '                </Grid>\n')
    if t.count(old_msg) != 1:
        raise SystemExit('Messages cell not found')
    new_msg = ('                <!-- VCCC 28: LINK / CHAT options and chat history open here, right of the map, instead of in a box above it -->\n'
               '                <Grid x:Name="Messages"\n'
               '                    Grid.Column="1"\n'
               '                    Grid.Row="1"\n'
               '                    VerticalAlignment="Bottom"\n'
               '                    Margin="24,0,0,0">\n'
               + opts.rstrip('\n') + '\n'
               '                </Grid>\n')
    t = t.replace(old_msg, new_msg)
    # 3. region name: over the top of the map instead of a row above it
    old_rt = ('                <local:FZTextBlock x:Name="RegionEnteredText"\n'
              '                                   Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"\n'
              '                                   Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"\n'
              '                                   Grid.Column="0"\n'
              '                                   Grid.Row="0"/>\n')
    if t.count(old_rt) != 1:
        raise SystemExit('region text not found')
    t = t.replace(old_rt, '')
    anchor = '                <!-- vibecheckGPS label: inside the map, bottom-left corner'
    if t.count(anchor) != 1:
        raise SystemExit('label anchor not found')
    new_rt = ('                <!-- VCCC 28: region name over the top of the map (it used to sit above the map and shift it) -->\n'
              '                <local:FZTextBlock x:Name="RegionEnteredText"\n'
              '                                   Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"\n'
              '                                   Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"\n'
              '                                   Effect="{StaticResource A_DropShadowEffect_StatusHud}"\n'
              '                                   VerticalAlignment="Top"\n'
              '                                   Margin="0,14,0,0"\n'
              '                                   Grid.Column="0"\n'
              '                                   Grid.Row="1"/>\n\n')
    return t.replace(anchor, new_rt + anchor)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=int, default=340)
    ap.add_argument('--height', type=int, default=480)
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        raw = zipfile.ZipFile(zf).read(ENTRY)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        t = s.replace('\r\n', '\n')
        for old, new in edits(a.width, a.height):
            if t.count(old) != 1:
                raise SystemExit(f'expected once, found {t.count(old)}: {old[:90]!r}')
            t = t.replace(old, new)
        t = blocks(t)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__HUDAnnaControl.xaml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst), f'{ENTRY}={p}'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
