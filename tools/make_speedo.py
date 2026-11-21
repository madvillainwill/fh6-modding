"""Three speedometers, one installer pick (VCCC-Speedo group), all built from the game's current analog speedo:

- VCCC-Speedo          mono: dark glass disc, thin white ring, white needle, numbers in the LINK lettering.
                       Little bits of FX: the needle has a soft halo, and at the shift point the gear and the ring
                       flash hot pink and the needle tip goes pink.
- VCCC-Speedo-Neon     neon nights: black disc, hot pink ring with a glow, white needle with a pink halo,
                       redline numbers pink. Shift point flashes the gear pink and the ring white.
- VCCC-Speedo-Minimal  just the numbers and the needle: rev numbers, a plain white needle, gear and speed, no dial.

All three are locked still (the stock one wobbles with the car). The game's own arc and needle are drawn by its
code and can't be recoloured, so the dial ones hide them and draw their own; the stock parts stay in the file
(hidden) in case the game looks them up by name. Digital and electric speedos are left alone.

What it uses from the game: NeedleAngle (my needle turns exactly like the stock one), each rev number's spot
(XPos / YPos, worked out per car by the game), IsLit / IsRedline, Gear (0 = R, 11 = N), the speed digits, MPH or
km/h, and the shift light.

python -I tools/make_speedo.py
"""
import json
import os
import re
import sys
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

ENTRY = 'Controls/HUDSpeedometerControl.xaml'
OLD = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', *ENTRY.split('/'))   # where it used to live
PINK = 'FF2BD6'
SILVER = 'D8DCE1'   # the shift glow everywhere but Neon

STYLES = {
    'VCCC-Speedo': dict(
        disc='#8C000000', ring='#80FFFFFF', ring_glow=None, needle=True, halo='#26FFFFFF',
        num='#8CFFFFFF', num_lit='#FFFFFFFF', num_red='#FFA3AAB3', num_red_lit=f'#FF{SILVER}',
        gear='#FFFFFFFF', flash=f'#FF{SILVER}', ring_flash=f'#FF{SILVER}', unit='#B3FFFFFF',
        meta={'order': 45, 'category': 'map', 'title': 'VCCC-Speedo',
              'summary': 'Clean monochrome speedo: glass dial, white needle, LINK lettering; a steady silver glow at the shift point. Doesn\'t shake.'}),
    'VCCC-Speedo-Neon': dict(
        disc='#D9000000', ring=f'#FF{PINK}', ring_glow=f'#40{PINK}', needle=True, halo=f'#55{PINK}',
        num='#B3FFFFFF', num_lit='#FFFFFFFF', num_red=f'#FF{PINK}', num_red_lit=f'#FF{PINK}',
        gear='#FFFFFFFF', flash=f'#FF{PINK}', ring_flash='#FFFFFFFF', unit=f'#FF{PINK}',
        meta={'order': 45, 'variantOf': 'VCCC-Speedo', 'title': 'VCCC-Speedo-Neon',
              'summary': 'Neon nights speedo: black dial, hot pink ring and glow, white needle. Doesn\'t shake.'}),
    'VCCC-Speedo-Minimal': dict(
        disc=None, ring=None, ring_glow=None, needle=True, halo=None,
        num='#8CFFFFFF', num_lit='#FFFFFFFF', num_red='#FFA3AAB3', num_red_lit=f'#FF{SILVER}',
        gear='#FFFFFFFF', flash=f'#FF{SILVER}', ring_flash=None, unit='#B3FFFFFF',
        meta={'order': 45, 'variantOf': 'VCCC-Speedo', 'title': 'VCCC-Speedo-Minimal',
              'summary': 'Just the numbers and the needle: rev numbers, white needle, gear and speed, no dial. Doesn\'t shake.'}),
}

SPEED_CAP = 44          # speed digits (the stock digit pictures are 60 x 93)
DIGIT_W = 31            # one digit's box, so the number doesn't jiggle
GEAR_CAP = 36
NUM_CAP = 11            # rev numbers
EDGE = 'Effect="{StaticResource VCCC_Effect_SpeedoEdge}"'
FLASH_KEYS = ('0:0:0', 0), ('0:0:0.15', 1)   # a quick fade up, then it just holds: no strobe


def flash_style(key):
    """Opacity 0, a steady glow while the shift light is on (DataTrigger in / StopStoryboard out, like the map's
    parked screen)."""
    keys = ''.join(f'<LinearDoubleKeyFrame KeyTime="{k}" Value="{v:g}"/>' for k, v in FLASH_KEYS)   # no repeat: holds the last frame
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type Grid}}">\n'
            '                <Setter Property="Opacity" Value="0"/>\n'
            '                <Style.Triggers>\n'
            '                    <DataTrigger Binding="{Binding IsShiftLightOn}" Value="True">\n'
            '                        <DataTrigger.EnterActions>\n'
            f'                            <local:BeginUIStoryboard x:Name="{key}_Run"><local:UIStoryboard>'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{keys}</DoubleAnimationUsingKeyFrames>'
            '</local:UIStoryboard></local:BeginUIStoryboard>\n'
            '                        </DataTrigger.EnterActions>\n'
            f'                        <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Run"/></DataTrigger.ExitActions>\n'
            '                    </DataTrigger>\n'
            '                </Style.Triggers>\n'
            '            </Style>\n')


def resources(s):
    gears = ''.join(f'<local:MappingConverterEntry Key="{k}" Value="{v}"/>' for k, v in
                    [(0, 'R')] + [(i, str(i)) for i in range(1, 11)] + [(11, 'N')])
    dims = ''.join(f'            <Style x:Key="VCCC_Style_SpeedoDim{c}" TargetType="{{x:Type Grid}}"><Style.Triggers>'
                   f'<DataTrigger Binding="{{Binding {b}}}" Value="True"><Setter Property="Opacity" Value="0.3"/></DataTrigger>'
                   '</Style.Triggers></Style>\n'
                   for c, b in (('H', 'SpeedLessHundred'), ('T', 'SpeedLessTen'), ('O', 'SpeedLessOrEqualOne')))
    out = ('            <!-- vibeLiNK speedo (tools\\make_speedo.py) -->\n'
           '            <DropShadowEffect x:Key="VCCC_Effect_SpeedoEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>\n'
           '            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SpeedoDisc" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="144,144,144,144"/>\n'
           '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_SpeedoRing" CornerRadius="144" Thickness="1.5"/>\n'
           '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_SpeedoGlow" CornerRadius="146" Thickness="6"/>\n'
           f'            <local:MappingConverter x:Key="VCCC_Converter_GearText" Default="N">{gears}</local:MappingConverter>\n'
           '            <Style x:Key="VCCC_Style_RevNumber" TargetType="{x:Type local:FZTextBlock}">\n'
           '                <Setter Property="FontFamily" Value="Horizon_A"/>\n'
           f'                <Setter Property="CapHeight" Value="{NUM_CAP}"/>\n'
           f'                <Setter Property="Color" Value="{s["num"]}"/>\n'
           '                <Setter Property="HorizontalAlignment" Value="Center"/>\n'
           '                <Setter Property="VerticalAlignment" Value="Center"/>\n'
           '                <Style.Triggers>\n'
           f'                    <DataTrigger Binding="{{Binding IsRedline}}" Value="True"><Setter Property="Color" Value="{s["num_red"]}"/></DataTrigger>\n'
           f'                    <DataTrigger Binding="{{Binding IsLit}}" Value="True"><Setter Property="Color" Value="{s["num_lit"]}"/></DataTrigger>\n'
           '                    <MultiDataTrigger><MultiDataTrigger.Conditions><Condition Binding="{Binding IsRedline}" Value="True"/>'
           '<Condition Binding="{Binding IsLit}" Value="True"/></MultiDataTrigger.Conditions>'
           f'<Setter Property="Color" Value="{s["num_red_lit"]}"/></MultiDataTrigger>\n'
           '                </Style.Triggers>\n'
           '            </Style>\n'
           + dims + flash_style('VCCC_Style_SpeedoGearFlash'))
    if s['ring_flash']:
        out += flash_style('VCCC_Style_SpeedoRingFlash')
    if s['needle']:
        out += flash_style('VCCC_Style_SpeedoTipFlash')
    return out


def dial(s):
    I = ' ' * 20
    out = f'{I}<!-- vibeLiNK speedo: dial -->\n'
    if s['ring_glow']:
        out += f'{I}<local:FZMaterial Width="292" Height="292" HorizontalAlignment="Center" VerticalAlignment="Center" Preset="{{StaticResource VCCC_Preset_SpeedoGlow}}" Color="{s["ring_glow"]}"/>\n'
    if s['disc']:
        out += f'{I}<local:FZMaterial Width="288" Height="288" Preset="{{StaticResource VCCC_Preset_SpeedoDisc}}" Color="{s["disc"]}"/>\n'
    if s['ring']:
        out += f'{I}<local:FZMaterial Width="288" Height="288" Preset="{{StaticResource VCCC_Preset_SpeedoRing}}" Color="{s["ring"]}"/>\n'
    if s['ring_flash']:
        out += (f'{I}<Grid Style="{{StaticResource VCCC_Style_SpeedoRingFlash}}">'
                f'<local:FZMaterial Width="288" Height="288" Preset="{{StaticResource VCCC_Preset_SpeedoRing}}" Color="{s["ring_flash"]}"/></Grid>\n')
    return out


def rev_numbers():
    I = ' ' * 24
    slots = ''.join(
        f'{I}<Grid Width="18" Height="18" DataContext="{{Binding RPMGaugeNumbers[{i}]}}" '
        'Visibility="{Binding IsVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}">'
        '<Grid.RenderTransform><TranslateTransform X="{Binding XPos}" Y="{Binding YPos}"/></Grid.RenderTransform>'
        f'<local:FZTextBlock Text="{i}" Style="{{StaticResource VCCC_Style_RevNumber}}" {EDGE}/></Grid>\n'
        for i in range(31))
    return f'{" " * 20}<Grid Margin="0,0,0,3"> <!-- vibeLiNK speedo: rev numbers in the LINK lettering, where the game puts them -->\n{slots}{" " * 20}</Grid>\n'


def gear(s):
    I = ' ' * 20
    txt = (f'<local:FZTextBlock Text="{{Binding Gear, Converter={{StaticResource VCCC_Converter_GearText}}, FallbackValue=N}}" '
           f'FontFamily="Horizon_A" CapHeight="{GEAR_CAP}" HorizontalAlignment="Center" VerticalAlignment="Center" {EDGE} Color=')
    return (f'{I}<Grid HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- vibeLiNK speedo: gear, flashes at the shift point -->\n'
            f'{I}    {txt}"{s["gear"]}"/>\n'
            f'{I}    <Grid Style="{{StaticResource VCCC_Style_SpeedoGearFlash}}">{txt}"{s["flash"]}"/></Grid>\n'
            f'{I}</Grid>\n')


def needle(s):
    I = ' ' * 24
    return (f'{I}<Grid Margin="0,0,-144.5,0" Width="110" Height="180" HorizontalAlignment="Right" VerticalAlignment="Center"> <!-- vibeLiNK speedo: needle -->\n'
            + (f'{I}    <local:FZMaterial Height="7" Margin="14,0,8,0" VerticalAlignment="Center" Color="{s["halo"]}"/>\n' if s['halo'] else '')
            + f'{I}    <local:FZMaterial Height="2.5" Margin="14,0,8,0" VerticalAlignment="Center" Color="#FFFFFFFF"/>\n'
            f'{I}    <Grid Style="{{StaticResource VCCC_Style_SpeedoTipFlash}}" Width="18" Margin="0,0,8,0" HorizontalAlignment="Right">'
            f'<local:FZMaterial Height="2.5" VerticalAlignment="Center" Color="{s["flash"]}"/></Grid>\n'
            f'{I}</Grid>\n')


def speed(s):
    I = ' ' * 20
    cols = ''
    for c, digit in (('H', 'SpeedDigitHundred'), ('T', 'SpeedDigitTen'), ('O', 'SpeedDigitOne')):
        cols += f'{I}        <Grid Width="{DIGIT_W}" Style="{{StaticResource VCCC_Style_SpeedoDim{c}}}">\n'
        for d in range(10):
            cols += (f'{I}            <local:FZTextBlock Text="{d}" FontFamily="Horizon_A" CapHeight="{SPEED_CAP}" Color="#FFFFFFFF" HorizontalAlignment="Center" '
                     f'VerticalAlignment="Bottom" {EDGE} '
                     f'Visibility="{{Binding {digit}, Converter={{CompareConverter Value={d}, Equal=Visible, NotEqual=Hidden}}, FallbackValue=Hidden}}"/>\n')
        cols += f'{I}        </Grid>\n'
    unit = f'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.25" Color="{s["unit"]}" HorizontalAlignment="Right" {EDGE}'
    return (f'{I}<StackPanel VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="0,0,14,4"> <!-- vibeLiNK speedo: speed -->\n'
            f'{I}    <Grid HorizontalAlignment="Right" Margin="0,0,2,4">\n'
            f'{I}        <local:FZTextBlock Text="MPH" {unit} Visibility="{{Binding IsUsingMPH, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}}}"/>\n'
            f'{I}        <local:FZTextBlock Text="KM/H" {unit} Visibility="{{Binding IsUsingMPH, Converter={{StaticResource A_FZBooleanToVisibilityConverter_Inverse}}}}"/>\n'
            f'{I}    </Grid>\n'
            f'{I}    <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">\n'
            + cols
            + f'{I}    </StackPanel>\n'
            f'{I}</StackPanel>\n')


def _close(t, start, tag):
    depth = 0
    for m in re.finditer(r'<' + tag + r'(?=[\s>/])[^>]*?(/?)>|</' + tag + r'>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def build(stock, s):
    t = stock
    # locked still: drop the shake (the root grid's Vibration transform)
    t, n = re.subn(r'\n *<Grid\.RenderTransform>\s*<TransformGroup>\s*<RotateTransform Angle="\{Binding Vibration\.OffsetAngle\}"/>\s*'
                   r'<TranslateTransform X="\{Binding Vibration\.OffsetX\}" Y="\{Binding Vibration\.OffsetY\}"/>\s*</TransformGroup>\s*</Grid\.RenderTransform>', '', t)
    if n != 1:
        raise SystemExit(f'shake transform: found {n}')
    anchor = '            <ControlTemplate x:Key="A_ControlTemplate_AnalogSpeedometer">'
    a = t.index('<ControlTemplate x:Key="A_ControlTemplate_AnalogSpeedometer">')
    e = t.index('</ControlTemplate>', a)
    body = t[a:e]
    # the game's arc, gear pictures, needle and unit picture stay (hidden): it may look them up by name
    body = body.replace('<local:FZMaterial x:Name="Gauge"', '<local:FZMaterial x:Name="Gauge" Visibility="Collapsed"', 1)
    for name in ('Gear', 'GearRedline', 'SpeedUnits'):
        k = f'<local:FZMaterial x:Name="{name}" '
        if body.count(k) != 1:
            raise SystemExit(f'{name} not found')
        body = body.replace(k, k + 'Visibility="Collapsed" ', 1)
    # rev numbers: the 31 pictures -> my text, same spots
    g = body.index('<Grid Margin="0,0,0,3">')
    ge = _close(body, g, 'Grid')
    line0 = body.rindex('\n', 0, g) + 1
    body = body[:line0] + dial(s) + rev_numbers() + body[ge + 1:]
    # gear goes in right after the stock (hidden) gear pictures
    k = body.index('<local:FZMaterial x:Name="GearRedline"')
    k = body.index('\n', k) + 1
    body = body[:k] + gear(s) + body[k:]
    # needle: mine inside the stock Decorator (so it turns with NeedleAngle), or none at all
    d = body.index('<Decorator x:Name="Needle"')
    if s['needle']:
        m0 = body.index('<local:FZMaterial', d)
        m1 = body.index('</local:FZMaterial>', m0) + len('</local:FZMaterial>')
        l0 = body.rindex('\n', 0, m0) + 1
        body = body[:l0] + needle(s).rstrip('\n') + body[m1:]
    else:
        body = body[:d] + '<Decorator x:Name="Needle" Visibility="Collapsed"' + body[d + len('<Decorator x:Name="Needle"'):]
    # speed digits: the picture stack -> my text stack
    sp = body.index('<StackPanel Orientation="Horizontal"', body.index('x:Name="SpeedUnits"'))
    se = _close(body, sp, 'StackPanel')
    l0 = body.rindex('\n', 0, sp) + 1
    body = body[:l0] + speed(s) + body[se + 1:]
    t = t[:a] + body + t[e:]
    # my resources right before the analog template (defined before they're used)
    if t.count(anchor) != 1:
        raise SystemExit('resource anchor not found')
    t = t.replace(anchor, resources(s) + anchor, 1)
    return t


def main():
    raw = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    stock = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in stock else '\n'
    stock = stock.replace('\r\n', '\n')
    for mod, s in STYLES.items():
        t = build(stock, s)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        try:
            xml.dom.minidom.parseString(data)
        except Exception as e:
            try:
                xml.dom.minidom.parseString(raw)
            except Exception:
                print(f'  (not strict XML, same as stock: {e})')
            else:
                raise SystemExit(f'{mod}: output no longer parses: {e}')
        out = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI', *ENTRY.split('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(data)
        meta = os.path.join(ROOT, 'mods', mod, 'mod.json')
        if not os.path.exists(meta):
            json.dump(s['meta'], open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
        print(f'wrote {out}')
    if os.path.exists(OLD):
        os.remove(OLD)    # the speedo is its own pick now; DarkMode and its themes stop shipping it
        print(f'removed {OLD}')


if __name__ == '__main__':
    main()
