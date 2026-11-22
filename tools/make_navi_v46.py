"""v4.6: fixes after my first drive with v4.5, on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses
to run twice.

HUDAnnaControl.xaml
- LINK back in the chip-width column. The button that reads LINK in game is the game's chat button (IDS_CHAT);
  v4.5 swapped in the other one (AnnaButton, normally hidden), which shoved LINK into the wide right column.
- OFFLINE reads clean: covering the GPS line with a dark square didn't hide it (the text showed through, so OFFLINE
  sat on top of GPS SIGNAL FOUND). The online pieces now fade out themselves during each idle screen, and a copy of
  them stays up for the 13 s hold after a boot (the originals wait the hold out), so exactly one of online / OFFLINE
  shows at any time. Same for the COMMS bars + 5G
  (the dimming overlay only greyed them).
- ForzaLink option rows match the chip column: the stock row template's MinWidth 377 beat the list width, so every
  row poked out ~20 units past the chips. And the per-row slide-in stopped part way in game (rows 3-4 stepped left
  like a staircase, very retro, not on purpose), so the rows don't slide on their own; the whole list still fades in.
  Row text gets the empty stock 73-unit left gap back (13), so phrases fit again.

python -I tools/make_navi_v46.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'navi v4.6'


def close_tag(t, start, tag):
    depth = 0
    for m in re.finditer(r'<' + tag + r'(?=[\s/>])[^>]*?(/?)>|</' + tag + r'>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


def line_start(t, i):
    return t.rindex('\n', 0, i) + 1


def wrap_pair(chip, start_marker, tag_count, what):
    """Wrap the online piece(s) starting at start_marker (tag_count consecutive sibling elements) in a SigOnline Grid,
    and add a copy held up by RecalHoldInv right after it."""
    s = chip.index(start_marker)
    e = s
    for _ in range(tag_count):
        tag = re.match(r'<([\w:]+)', chip[e:].lstrip()).group(1)
        e = close_tag(chip, chip.index('<', e), tag)
    ls = line_start(chip, s)
    ind = chip[ls:s]
    body = chip[ls:e]
    inner = '\n'.join('    ' + ln if ln.strip() else ln for ln in body.split('\n'))
    inner2 = '\n'.join('    ' + ln if ln.strip() else ln for ln in inner.split('\n'))
    new = (f'{ind}<Grid Style="{{StaticResource VCCC_Style_RecalHold}}"> <!-- {MARK}: {what} after the 13 s hold (the copy below covers the hold) -->\n'
           f'{ind}    <Grid Style="{{StaticResource VCCC_Style_SigOnline}}"> <!-- {MARK}: and fade out during each idle screen -->\n'
           f'{inner2}\n'
           f'{ind}    </Grid>\n'
           f'{ind}</Grid>\n'
           f'{ind}<Grid Style="{{StaticResource VCCC_Style_RecalHoldInv}}"> <!-- {MARK}: same {what}, kept up for the 13 s hold after a boot -->\n'
           f'{inner}\n'
           f'{ind}</Grid>')
    return chip[:ls] + new + chip[e:]


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v46: already applied')

    # ---- LINK (the chat button) back in the chip-width column, the hidden Anna button beside it
    t = once(t, '<Grid x:Name="AnnaButton" Grid.Column="0" Style="{StaticResource A_Style_FrameworkElement_StatusContainer_Anna}" MinWidth="0" MaxWidth="Infinity" Margin="0,0,0,0">',
             '<Grid x:Name="AnnaButton" Grid.Column="1" Style="{StaticResource A_Style_FrameworkElement_StatusContainer_Anna}" MinWidth="0" MaxWidth="Infinity" Margin="4,0,0,0">', 'anna column')
    t = once(t, '<Grid Grid.Column="1" Margin="4,0,0,0"> <!-- navi v4.5: CHAT beside LINK -->',
             f'<Grid Grid.Column="0"> <!-- {MARK}: the chat button, which reads LINK in game -->', 'chat column')
    t = once(t, '<!-- LINK (AnnaButton) box = chip width; navi v4.5 put LINK here, v4.0 had CHAT in it -->',
             '<!-- LINK box = chip width (the chat button: IDS_CHAT reads LINK in game) -->', 'column note')

    # ---- held-up copy style: shown only during the 13 s after a boot / car change (RecalHold the other way round)
    hs = t.index('<Style x:Key="VCCC_Style_RecalHold" TargetType="{x:Type Grid}">')
    he = close_tag(t, hs, 'Style')
    hold = t[hs:he]
    inv = hold.replace('x:Key="VCCC_Style_RecalHold"', 'x:Key="VCCC_Style_RecalHoldInv"', 1)
    inv = inv.replace('x:Name="VCCC_Style_RecalHold_Boot"', 'x:Name="VCCC_Style_RecalHoldInv_Boot"', 1)
    inv = inv.replace('x:Name="VCCC_Style_RecalHold_Car"', 'x:Name="VCCC_Style_RecalHoldInv_Car"', 1)
    inv, k = re.subn(r'(<DiscreteDoubleKeyFrame KeyTime="0:0:00\.00" Value=")0("/>\s*<DiscreteDoubleKeyFrame KeyTime="0:0:13\.20" Value=")0("/>\s*<DiscreteDoubleKeyFrame KeyTime="0:0:13\.21" Value=")1("/>)',
                     r'\g<1>1\g<2>1\g<3>0\g<4>', inv)
    if k != 2:
        raise SystemExit(f'hold keyframes: {k}')
    ind = t[line_start(t, hs):hs]
    inv = inv.replace('<Style.Triggers>', '<Setter Property="Opacity" Value="0"/>\n' + ind + '    <Style.Triggers>', 1)
    t = t[:he] + f'\n{ind}<!-- {MARK}: copy of the online chip pieces stays up while the idle screen is held off -->\n{ind}' + inv + t[he:]

    # ---- GPS chip: online text + violet satellite swap with OFFLINE instead of hiding under a square
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    first = chip.index('<StackPanel Orientation="Horizontal" VerticalAlignment="Center">')
    if 'GPS SIGNAL FOUND' not in chip[first:close_tag(chip, first, 'StackPanel')]:
        raise SystemExit('gps online text')
    sat = chip.index('<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center"> <!-- navi v4.1: right zone, same as COMMS -->')
    if chip[close_tag(chip, first, 'StackPanel'):sat].strip():
        raise SystemExit('gps pieces not side by side')
    chip = wrap_pair(chip, '<StackPanel Orientation="Horizontal" VerticalAlignment="Center">', 2, 'GPS line + satellite')
    sq = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#FF050508" Margin="-6,-4,-6,-4"/>'
    i = chip.index(sq)
    chip = chip[:line_start(chip, i)] + chip[chip.index('\n', i) + 1:]
    chip = once(chip, '<!-- navi v4.5: OFFLINE overlay, held off after a boot like the idle screen -->',
                f'<!-- {MARK}: OFFLINE + red satellite, held off after a boot like the idle screen -->', 'offline note')
    t = t[:st] + chip + t[se:]

    # ---- COMMS chip: bars + 5G fade out themselves; the dimming overlay goes
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    ds = chip.index('<Grid Style="{StaticResource VCCC_Style_RecalHold}" HorizontalAlignment="Right" Width="40">')
    de = close_tag(chip, ds, 'Grid')
    chip = chip[:line_start(chip, ds)] + chip[chip.index('\n', de) + 1:]
    chip = wrap_pair(chip, '<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center">', 1, 'bars + 5G')
    t = t[:st] + chip + t[se:]

    # ---- option rows: text gets the room back (the stock 73 left margin sat empty in a right-aligned row)
    t = once(t, '<Setter Property="Margin" Value="73,0,11,0"/>', f'<Setter Property="Margin" Value="13,0,11,0"/> <!-- {MARK}: was 73 -->', 'command item margin')
    # ---- option rows: no MinWidth past the list, no per-row slide
    ts = t.index('<DataTemplate x:Key="A_DataTemplate_SpeechItem">')
    t = t[:ts] + once(t[ts:close_tag(t, ts, 'DataTemplate')], '<Grid x:Name="RootContainer" Height="41" MinWidth="377"',
                      '<Grid x:Name="RootContainer" Height="41" MinWidth="0"', 'row min width') + t[close_tag(t, ts, 'DataTemplate'):]
    os_ = t.index('<Grid x:Name="VCCC_Options"')
    cs = t.index('<local:CommonListBox.ItemContainerStyle>', os_)
    ce = t.index('</local:CommonListBox.ItemContainerStyle>', cs)
    tr = t.index('<Style.Triggers>', cs)
    tre = t.index('</Style.Triggers>', tr) + len('</Style.Triggers>')
    if not (tr < ce and tre < ce):
        raise SystemExit('option triggers outside the item style')
    trig = t[tr:tre]
    slides = re.findall(r'\n[ \t]*<MultiDataTrigger>.*?</MultiDataTrigger>', trig, flags=re.S)
    if len(slides) != 4 or not all('TranslateTransform.X' in s and 'AlternationIndex' in s for s in slides):
        raise SystemExit('option triggers: not the 4 slide-ins')
    for s in slides:
        trig = trig.replace(s, '', 1)
    ind = t[line_start(t, tr):tr]
    trig = trig.replace('<Style.Triggers>', f'<Style.Triggers> <!-- {MARK}: the per-row slide-ins stopped part way in game; the list fades in as one -->', 1)
    t = t[:tr] + trig + t[tre:]
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    raw = zf.read(HUD)
    zf.close()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'))
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v4.6 applied')


if __name__ == '__main__':
    main()
