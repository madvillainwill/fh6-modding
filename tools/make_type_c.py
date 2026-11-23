"""Type pass 2: the navi screen, telemetry, convoy pop-up and FPS line in Horizon C (the wide bold), plain ALL CAPS,
smaller and tight, with the chip text centred, and "GPS // ACTIVE" instead of "GPS: ACTIVE". Sizes on screen: titles 14,
chips / bars 10, small lines 9.

minimap UI.zip (Controls/HUDAnnaControl.xaml, inside a 1.25x host and the navi stack's own 1.25x):
  every Horizon_A / Horizon_B (attributes and style setters) -> Horizon_C; every CapHeight scaled so the chips go from
  14.1 to 10 on screen (x 10/14.06) and titles (cap 14 and up) from 22 to 14 (x 0.64); every TrackingAdjust -> -0.02;
  literal Text values in caps; the GPS / COMMS / LINK chip contents centred in their boxes.
minimap loose A_NotificationLayer.xaml: FPS line in Horizon C at 9 on screen, tight.
themes (A_Telemetry.xaml): same font, caps, scale and tracking.
themes (Controls/NotificationPopupControl.xaml): pop-up text in Horizon C, tight, 10 on screen (it's drawn at 0.88x).
Refuses to run twice on a file.

python -I tools/make_type_c.py
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK type pass 2'
BODY = 10 / 14.0625          # chips: 9 x 1.5625 = 14.06 on screen -> 10
TITLE = 14 / 21.875          # tag: 14 x 1.5625 = 21.9 on screen -> 14
TRACK = '-0.02'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']


def g(v):
    return f'{round(v, 3):g}'


def scale_cap(v):
    v = float(v)
    return g(v * (TITLE if v >= 14 else BODY))


def restyle(t, caps=True):
    if MARK in t:
        raise SystemExit('already applied')
    t = re.sub(r'FontFamily="Horizon_[AB]"', 'FontFamily="Horizon_C"', t)
    t = re.sub(r'(Property="FontFamily" Value=")Horizon_[AB](")', r'\1Horizon_C\2', t)
    t = re.sub(r'CapHeight="([\d.]+)"', lambda m: f'CapHeight="{scale_cap(m.group(1))}"', t)
    t = re.sub(r'(Property="CapHeight" Value=")([\d.]+)(")', lambda m: m.group(1) + scale_cap(m.group(2)) + m.group(3), t)
    t = re.sub(r'(x:Key="[A-Za-z_]*CapHeight">)([\d.]+)(<)', lambda m: m.group(1) + scale_cap(m.group(2)) + m.group(3), t)
    t = re.sub(r'TrackingAdjust="-?[\d.]+"', f'TrackingAdjust="{TRACK}"', t)
    t = re.sub(r'(Property="TrackingAdjust" Value=")-?[\d.]+(")', rf'\g<1>{TRACK}\2', t)
    if caps:
        t = re.sub(r'(<local:(?:FZTextBlock|FastTextBlock|FZRun)\b[^>]*?\sText=")([^"{][^"]*)(")',
                   lambda m: m.group(1) + m.group(2).upper().replace(': ', ' // ') + m.group(3), t)   # GPS // ACTIVE
    return t


def centre(t):
    # GPS and COMMS chips: their content rows (dot + text) sit in the middle of the box
    for name in ('VCCC_Status', 'VCCC_Comms'):
        a = t.index(f'<Grid x:Name="{name}"')
        e = t.index('<Grid x:Name="VCCC_Comms"', a) if name == 'VCCC_Status' else t.index('<Decorator x:Name="BottomButtons"', a)
        blk = re.sub(r'<StackPanel Orientation="Horizontal" VerticalAlignment="Center">',
                     '<StackPanel Orientation="Horizontal" HorizontalAlignment="Center" VerticalAlignment="Center">', t[a:e])
        t = t[:a] + blk + t[e:]
    i = t.index('Text="FORZALINK // ACTIVE"')            # the LINK chip's own row is the StackPanel right before its text
    j = t.rfind('<StackPanel', 0, i)
    k = t.index('>', j)
    tag = t[j:k]
    if 'HorizontalAlignment="Left"' not in tag or 'Margin="11.3,0,0,0"' not in tag:
        raise SystemExit('LINK row content not as expected')
    tag = tag.replace('HorizontalAlignment="Left"', 'HorizontalAlignment="Center"').replace('Margin="11.3,0,0,0"', 'Margin="0"')
    return t[:j] + tag + t[k:]


def minimap(t):
    t = centre(restyle(t))
    t = t.replace('Text="VIBELINK"', 'Text="VIBELINK //"')     # the tag reads VIBELINK //
    return t.replace('<Grid x:Name="VCCC_Label"', f'<!-- {MARK} -->\n                    <Grid x:Name="VCCC_Label"', 1)


def edit_file(path, fn):
    raw = open(path, 'rb').read()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t2 = fn(t)
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.replace('\n', nl).encode('utf-8'))


def fps(t):
    if MARK in t:
        raise SystemExit('already applied')
    m = re.search(r'(<Viewbox HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="[^"]*" MaxWidth="65"[^>]*>.*?</Viewbox>)', t, re.S)
    if not m:
        raise SystemExit('FPS line not found')
    blk = m.group(1)
    new = (blk.replace('FontFamily="Horizon_A"', 'FontFamily="Horizon_C"')
              .replace('CapHeight="10.2"', 'CapHeight="9"'))
    new = re.sub(r'TrackingAdjust="-?[\d.]+"', f'TrackingAdjust="{TRACK}"', new)
    return t.replace(blk, new + f' <!-- {MARK} -->', 1)


def popup(t):
    if MARK in t:
        raise SystemExit('already applied')
    for a, b in [('<Setter Property="FontFamily" Value="Horizon_A"/> <!-- LINK lettering', '<Setter Property="FontFamily" Value="Horizon_C"/> <!-- LINK lettering'),
                 ('<Setter Property="TrackingAdjust" Value="0.05"/>', f'<Setter Property="TrackingAdjust" Value="{TRACK}"/>'),
                 ('<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Default">16</System:Double>',
                  f'<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Default">11.36</System:Double> <!-- {MARK} -->'),
                 ('<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Large">16</System:Double>',
                  '<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Large">11.36</System:Double>')]:
        if t.count(a) != 1:
            raise SystemExit(f'pop-up spot not found once: {a[:60]}')
        t = t.replace(a, b)
    return re.sub(r'FontFamily="Horizon_A"', 'FontFamily="Horizon_C"', t)


def telemetry(t):
    t = restyle(t)
    return t.replace('<Grid x:Name="VCCC_TeleCluster"', f'<!-- {MARK} -->\n<Grid x:Name="VCCC_TeleCluster"', 1) if '<Grid x:Name="VCCC_TeleCluster"' in t else t + f'\n<!-- {MARK} -->'


def main():
    z = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, 'Controls/HUDAnnaControl.xaml', minimap)
    mv.repack(z, z + '.new', {'Controls/HUDAnnaControl.xaml': data})
    os.replace(z + '.new', z)
    edit_file(os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_NotificationLayer.xaml'), fps)
    for th in THEMES:
        tel = os.path.join(ROOT, 'mods', th, 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
        if os.path.exists(tel):
            edit_file(tel, telemetry)
        pop = os.path.join(ROOT, 'mods', th, 'mediapc', 'UI', 'Controls', 'NotificationPopupControl.xaml')
        if os.path.exists(pop) and th in ('VCCC-DarkMode', 'VCCC-DarkMode-Silver'):
            edit_file(pop, popup)
    print('type pass 2 done: minimap, FPS line, telemetry, pop-up')


if __name__ == '__main__':
    main()
