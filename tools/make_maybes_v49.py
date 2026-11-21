"""v4.9 maybes: two small tests, each easy to pull back out. Refuses to run twice on the same file.

Minimap UI.zip (staged VCCC-Minimap, or a zip passed with --zip):
- Edge arrows (the little pointers at players off the map) ride a ring that's actually near the map edge. Stock tunes
  that ring for a 300x300 map with the car at -0.3: clamp 0.8 / clip 0.85 of the viewport. On our tall 460x660 map with
  the car at -0.5 that leaves a "behind you" arrow about 100 units under my own arrow. Now clamp 0.92 / clip 0.97
  (same 0.05 gap as stock), in all 8 edge-arrow groups.
- The ring stops jumping: stock squeezes the arrow area off the bottom 22% while ForzaLink / quick chat is open and off
  the top 22% while a route distance shows, because stock's menu and distance sit there as full-width bands. Ours sit in
  the top-left stack, so the squeeze just dropped "behind you" arrows right on top of my arrow (centre 0.225, edge
  -0.395 vs the car at -0.5). The anchored view keeps the full viewport (1 / -1) now.
  The arrows are their own map layer (hud_anchored_items) drawn after the whole map, so no sort_order can put my arrow
  above them; pushing the ring out is what keeps them off it.

Theme A_Hud.xaml (the four live themes):
- Car chip, top-right at the map's 7-unit inset: class/PI badge + short car name, no backing, a touch see-through.
  It reads the map control's Header (CarShortName / CarPI / CarClass, the quick-chat title row) through
  ElementName=VCCC_Anna, the same route the night dim and idle screens use with VCCC_Speedo. If the game only fills
  Header while the menu is open, the chip just stays empty. Hidden whenever the map is.

python -I tools/make_maybes_v49.py [--zip UI.zip] [--only zip|themes]
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
ANCHOR = 'MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml'
MARK = 'maybes v4.9'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
A_HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')

CLAMP, CLIP = '0.92', '0.97'

OLD_STYLE = '''            <Style x:Key="A_Style_FZMaterial_MiniMapAnchoredItems" TargetType="{x:Type local:FZMaterial}">
                <Setter Property="Color" Value="#00000000"/>
                <Setter Property="local:BindingProxy.A" Value="1.0"/>
                <Setter Property="local:BindingProxy.B" Value="-0.55"/>
                <Style.Triggers>
                    <MultiDataTrigger>
                        <MultiDataTrigger.Conditions>
                            <Condition Binding="{Binding CanShowDestination, RelativeSource={RelativeSource FindAncestor, AncestorType=local:HUDAnnaControl}}" Value="True"/>
                            <Condition Binding="{Binding DestinationDistance, Converter={StaticResource A_StringVisConverter}}" Value="{x:Static Visibility.Visible}"/>
                        </MultiDataTrigger.Conditions>
                        <Setter Property="local:BindingProxy.A" Value="0.55"/>
                        <Setter Property="local:BindingProxy.B" Value="-0.55"/>
                    </MultiDataTrigger>
                    <MultiDataTrigger>
                        <MultiDataTrigger.Conditions>
                            <Condition Binding="{Binding IsAnnaVisible}" Value="False"/>
                            <Condition Binding="{Binding IsQuickChatVisible}" Value="False"/>
                        </MultiDataTrigger.Conditions>
                        <Setter Property="local:BindingProxy.A" Value="1.0"/>
                        <Setter Property="local:BindingProxy.B" Value="-1.0"/>
                    </MultiDataTrigger>
                    <MultiDataTrigger>
                        <MultiDataTrigger.Conditions>
                            <Condition Binding="{Binding IsAnnaVisible}" Value="False"/>
                            <Condition Binding="{Binding IsQuickChatVisible}" Value="False"/>
                            <Condition Binding="{Binding DestinationDistance, Converter={StaticResource A_StringVisConverter}}" Value="{x:Static Visibility.Visible}"/>
                            <Condition Binding="{Binding CanShowDestination, RelativeSource={RelativeSource FindAncestor, AncestorType=local:HUDAnnaControl}}" Value="True"/>
                        </MultiDataTrigger.Conditions>
                        <Setter Property="local:BindingProxy.A" Value="0.55"/>
                        <Setter Property="local:BindingProxy.B" Value="-1.0"/>
                    </MultiDataTrigger>
                </Style.Triggers>
            </Style>'''

NEW_STYLE = f'''            <!-- {MARK}: edge arrows always get the whole map. Stock squeezed this while ForzaLink or a route distance
                 was up (its menu and distance were full-width bands); ours live top-left, and the squeeze parked
                 "behind you" arrows right on my arrow -->
            <Style x:Key="A_Style_FZMaterial_MiniMapAnchoredItems" TargetType="{{x:Type local:FZMaterial}}">
                <Setter Property="Color" Value="#00000000"/>
                <Setter Property="local:BindingProxy.A" Value="1.0"/>
                <Setter Property="local:BindingProxy.B" Value="-1.0"/>
            </Style>'''

ANNA_TAIL = ' local:BindingProxy.C="{Binding DataContext.GaugeRedlineAmount, ElementName=VCCC_Speedo}"/>'
BANNER = ('<local:HUDActivationControl x:Name="HUDStatusActivation" HUDData.Type="HUDStatusActivation" '
          'HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,58,7,0"/>\n')
EDGE = '<DropShadowEffect ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'
CHIP = f'''
                <!-- {MARK}: car chip top-right, same 7 inset as the map. Header is the quick-chat title row (car name, PI,
                     class); if the game only fills it with the menu open, this just stays empty -->
                <Grid x:Name="VCCC_CarChip" HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,7,7,0" Height="26" IsHitTestVisible="False"
                      DataContext="{{Binding DataContext.Header, ElementName=VCCC_Anna}}"
                      Visibility="{{Binding Converter={{StaticResource A_FZBooleanToVisibilityConverter_UseHidden}}}}">
                    <Grid.Style><Style TargetType="Grid"><Setter Property="Opacity" Value="0.85"/><Style.Triggers><DataTrigger Binding="{{Binding DataContext.IsMapVisible, ElementName=VCCC_Anna}}" Value="False"><Setter Property="Opacity" Value="0"/></DataTrigger></Style.Triggers></Style></Grid.Style>
                    <StackPanel Orientation="Horizontal">
                        <Control Style="{{StaticResource A_Style_Control_CarClassBadge_Small}}" local:BindingProxy.A="{{Binding CarPI}}" local:BindingProxy.B="{{Binding CarClass}}" Height="26" VerticalAlignment="Center"/>
                        <local:FZTextBlock Text="{{Binding CarShortName}}" FontFamily="Horizon_A" CapHeight="14" TrackingAdjust="0.12" Color="#FFFFFFFF" VerticalAlignment="Center" Margin="8,0,0,0">
                            <local:FZTextBlock.Effect>{EDGE}</local:FZTextBlock.Effect>
                        </local:FZTextBlock>
                    </StackPanel>
                </Grid>
'''


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


def read_text(raw):
    t = raw.decode('utf-8-sig')
    return raw.startswith(b'\xef\xbb\xbf'), '\r\n' if '\r\n' in t else '\n', t.replace('\r\n', '\n')


def write_text(bom, nl, t):
    return (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')


def anchored(t):
    clip, clamp = t.count('radius="0.85"'), t.count('radius="0.8"')
    if clip != 8 or clamp != 8:
        raise SystemExit(f'edge arrow radii: clip {clip} / clamp {clamp}, expected 8 / 8')
    t = t.replace('radius="0.85"', f'radius="{CLIP}"').replace('radius="0.8"', f'radius="{CLAMP}"')
    # a marker so a second run is caught (map XML takes plain comments)
    return t.replace('<ProfileInclude>', f'<ProfileInclude>\n    <!-- {MARK}: edge-arrow ring clamp {CLAMP} / clip {CLIP} (stock 0.8 / 0.85), sized for the tall map -->', 1)


def do_zip(zpath):
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    files = {e: list(read_text(zf.read(names[e.lower()]))) for e in (HUD, ANCHOR)}
    zf.close()
    if any(MARK in v[2] for v in files.values()):
        sys.exit('make_maybes_v49: zip already done')
    files[HUD][2] = once(files[HUD][2], OLD_STYLE, NEW_STYLE, 'anchored-items style')
    files[ANCHOR][2] = anchored(files[ANCHOR][2])
    import xml.dom.minidom
    xml.dom.minidom.parseString(files[ANCHOR][2].encode('utf-8'))
    tmp = tempfile.mkdtemp()
    args = []
    for e, (bom, nl, t) in files.items():
        p = os.path.join(tmp, e.split('/')[-1])
        open(p, 'wb').write(write_text(bom, nl, t))
        args.append(f'{names[e.lower()]}={p}')
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args,
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'zip: edge arrows clamp {CLAMP} / clip {CLIP}, full-viewport arrow area')


def do_themes():
    paths = [os.path.join(ROOT, 'mods', m, A_HUD) for m in THEMES]
    texts = []
    for p in paths:
        bom, nl, t = read_text(open(p, 'rb').read())
        if MARK in t:
            sys.exit(f'make_maybes_v49: {p} already done')
        if 'x:Name="VCCC_Anna"' not in t:      # make_hud_layout.py names it these days
            t = once(t, ANNA_TAIL, ANNA_TAIL[:-2] + ' x:Name="VCCC_Anna"/>', 'HUDAnnaControl instance')
        t = once(t, BANNER, BANNER + CHIP, 'location banner line')
        texts.append((p, bom, nl, t))
    for p, bom, nl, t in texts:
        open(p, 'wb').write(write_text(bom, nl, t))
    print(f'themes: car chip in {len(texts)} A_Hud.xaml')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zip', default=os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip'))
    ap.add_argument('--only', choices=('zip', 'themes'))
    a = ap.parse_args()
    if a.only != 'themes':
        do_zip(a.zip)
    if a.only != 'zip':
        do_themes()


if __name__ == '__main__':
    main()
