"""v4.9 fixes on the staged VCCC-Minimap UI.zip (or a zip passed in), after make_navi_v49.py / make_map_v49.py /
make_maybes_v49.py. Keeps the per-PC bakes (angle, roads, arrows). Refuses to run twice.

Player map files, back to value edits only (filtered colour resources on player groups are what made people pop and
vanish before). Only does anything on a zip built with the old make_map_v49.py; the current one is already value-only.
- Minimap: the "convoy, not a friend" colour is the violet now, with the old filters (friends stay light purple).
- Pause / world map players: plain white again. Edge arrows: one plain grey again.

HUDAnnaControl.xaml
- Moving always shows the chips online. The seek-to-the-end only fires when the car starts moving; if the car change
  lands while I'm already rolling (end of an event) the 13 s hold would play anyway. So while moving, the held pieces
  and the connect sequence are collapsed (Visibility is never animated, so the setter wins) and a plain copy of the
  online chips shows instead.
- COMMS drops out on its own clock during the idle screens: same windows as GPS (only while the SIGNAL RECALIBRATING
  screen is up), but it goes later and comes back sooner, by a different bit each time.
- Edge arrows stay out from under the navi stack: their area starts at 0.53 (top 23.5 % off, the same trick stock uses
  for its distance band at 0.55), so the ring's top sits under the 1.25x stack's bottom (y 155 of 660).
- Quick chat's car header row is gone: with the options in LINK's slot it sat right over the GPS / COMMS chips, and
  the car chip top-right shows the same thing.

make_v49b_minimap.py changes some of this again: player colours (friends and convoy violet, the rest see-through
black, pause map and edge arrows tinted), a faster connect sequence, a 5.2 s hold, and the COMMS idle clock.

python -I tools/make_fix_v49.py [zip]
"""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
INC = 'MapProfiles/MapIncludes/'
SHARED = INC + 'MapIncludeSharedResources.xml'
HUDVEH = INC + 'MapIncludeHudVehicles.xml'
MAINVEH = INC + 'MapIncludeMainVehicles.xml'
ANCHOR = INC + 'MapIncludeHUDAnchoredItems.xml'
MARK = 'fix v4.9'
TOP = '0.53'               # anchored-items top extent: 1 - 2 * 155 / 660
STILL = '{Binding (local:BindingProxy.A), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}'


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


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


def line_start(t, i):
    return t.rindex('\n', 0, i) + 1


def inner(t, start, tag):
    """text between the opening tag at start and its closing tag (minus a comment right after the opening tag)"""
    e = close_tag(t, start, tag)
    return re.sub(r'^[ \t]*<!--.*?-->', '', t[t.index('>', start) + 1:e - len(f'</{tag}>')], count=1, flags=re.S)


# ---- map: undo the filtered colour resources ---------------------------------------------------------------------
def hud_vehicles(t):
    t = once(t, '<Resource Key="vccc_col_violet" r="128" g="125" b="207" a="255" /> <!-- convoy, friend or not -->',
             '<Resource Key="vccc_col_violet" r="128" g="125" b="207" a="255" /> <!-- convoy, not a friend -->', 'violet key')
    t = once(t, '''            <Value resource_key="vccc_col_violet"> <!-- the two never overlap, so it doesn't matter which value wins -->
                <OrFilter>
                    <Filter tag="car_state" value="convoy" />
                    <Filter tag="car_state" value="convoy_race_opponent" />
                </OrFilter>
            </Value>
            <Value resource_key="vccc_col_pink"> <!-- friends outside the convoy -->
                <AndFilter>
                    <Filter tag="friend_state" value="friends" />
                    <NotFilter tag="car_state" value="convoy" />
                    <NotFilter tag="car_state" value="convoy_race_opponent" />
                </AndFilter>
            </Value>''', '''            <Value resource_key="vccc_col_violet"> <!-- convoy member, not a friend -->
                <AndFilter>
                    <Filter tag="friend_state" value="not_friends" />
                    <OrFilter>
                        <Filter tag="car_state" value="convoy" />
                        <Filter tag="car_state" value="convoy_race_opponent" />
                    </OrFilter>
                </AndFilter>
            </Value>
            <Value resource_key="vccc_col_pink">
                <OrFilter>
                    <Filter tag="friend_state" value="friends" />
                    <Filter tag="car_state" value="convoy" />
                </OrFilter>
            </Value>''', 'friend fill')
    s = t.index('<Resource key="vccc_other_fill">')
    e = t.index('</Resource>', s)
    blk = once(t[s:e], '                    <Filter tag="car_state" value="convoy_race_opponent" />\n', '', 'other fill')
    return t[:s] + blk + t[e:]


def main_vehicles(t):
    t = once(t, '''        <Resource Key="vccc_pm_white" r="255" g="255" b="255" a="255" />
        <Resource Key="vccc_pm_violet" r="128" g="125" b="207" a="255" />
        <Resource key="vccc_pm_tint"> <!-- convoy violet, everyone else white -->
            <DefaultValue resource_key="vccc_pm_white" />
            <Value resource_key="vccc_pm_violet">
                <OrFilter>
                    <Filter tag="car_state" value="convoy" />
                    <Filter tag="car_state" value="convoy_race_opponent" />
                </OrFilter>
            </Value>
        </Resource>
''', '', 'pause-map tint')
    t = once(t, '<ColourPrimary resource_key="vccc_pm_tint" /><ColourSecondary resource_key="vccc_pm_tint" /> <!-- white, convoy violet -->',
             '<ColourPrimary r="255" g="255" b="255" a="255" /><ColourSecondary r="255" g="255" b="255" a="255" /> <!-- VCCC 43: white -->', 'event players')
    pair = ('            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- white, convoy violet -->\n'
            '            <ColourSecondary resource_key="vccc_pm_tint" />\n')
    if t.count(pair) != 2:
        raise SystemExit(f'free-roam players: found {t.count(pair)}')
    t = t.replace(pair, '            <ColourPrimary r="255" g="255" b="255" a="255" />\n            <ColourSecondary r="255" g="255" b="255" a="255" />\n')
    if 'vccc_pm_' in t:
        raise SystemExit('pause-map tint left over')
    return t


def anchored(t):
    for side in ('Primary', 'Secondary'):
        a = f'<Colour{side} resource_key="vccc_edge_tint" />'
        if t.count(a) != 2:
            raise SystemExit(f'edge arrow {side}: found {t.count(a)}')
        t = t.replace(a, f'<Colour{side} r="120" g="125" b="132" a="230" />')
    return t


def shared(t):
    return once(t, '''        <Resource Key="vccc_edge_grey" r="120" g="125" b="132" a="230" />
        <Resource Key="vccc_edge_violet" r="128" g="125" b="207" a="230" />
        <Resource key="vccc_edge_tint"> <!-- edge arrows: convoy violet, everyone else grey -->
            <DefaultValue resource_key="vccc_edge_grey" />
            <Value resource_key="vccc_edge_violet">
                <OrFilter>
                    <Filter tag="car_state" value="convoy" />
                    <Filter tag="car_state" value="convoy_race_opponent" />
                </OrFilter>
            </Value>
        </Resource>
''', '', 'edge tint')


# ---- HUD ----------------------------------------------------------------------------------------------------------
def kt(s):
    m, sec = divmod(round(s, 2), 60)
    return f'0:{int(m)}:{sec:05.2f}'


def comms_clock(style):
    """COMMS copy of VCCC_Style_SigOnline: inside each GPS drop window, out later and back sooner, seeded."""
    keys = re.findall(r'<DiscreteDoubleKeyFrame KeyTime="0:(\d+):([\d.]+)" Value="([01])"/>', style)
    times = [(int(m) * 60 + float(s), v) for m, s, v in keys]
    if times[0] != (0.0, '1') or times[-1][1] != '1':
        raise SystemExit('SigOnline keys: unexpected shape')
    drops = [(times[i][0], times[i + 1][0]) for i in range(1, len(times) - 1, 2)]
    if any(times[i][1] != '0' or times[i + 1][1] != '1' for i in range(1, len(times) - 1, 2)):
        raise SystemExit('SigOnline keys: not drop/back pairs')
    rng = random.Random(49)
    out = [(0.0, 1)]
    for a, b in drops:
        late, soon = round(rng.uniform(0.3, 1.1), 2), round(rng.uniform(0.3, 0.9), 2)
        out += [(a + late, 0), (b - soon, 1)]
    out.append((times[-1][0], 1))
    ind = re.search(r'\n([ \t]*)<DiscreteDoubleKeyFrame', style).group(1)
    body = ''.join(f'{ind}<DiscreteDoubleKeyFrame KeyTime="{kt(s)}" Value="{v}"/>\n' for s, v in out)
    s0 = line_start(style, style.index('<DiscreteDoubleKeyFrame'))
    s1 = style.index('\n', style.rindex('<DiscreteDoubleKeyFrame')) + 1
    new = style[:s0] + body + style[s1:]
    new = new.replace('x:Key="VCCC_Style_SigOnline"', 'x:Key="VCCC_Style_SigOnlineComms"')
    new = new.replace('VCCC_Style_SigOnline_Run', 'VCCC_Style_SigOnlineComms_Run')
    if new.count('VCCC_Style_SigOnlineComms_Run') != 2:
        raise SystemExit('SigOnline run name')
    return new, len(drops)


def hud(t):
    # 1. moving: held pieces + connect sequence collapse
    for key in ('VCCC_Style_RecalHold', 'VCCC_Style_RecalHoldInv'):
        s = t.index(f'<Style x:Key="{key}" ')
        e = close_tag(t, s, 'Style')
        st = t[s:e]
        trig = f'<DataTrigger Binding="{STILL}" Value="False"> <!-- navi v4.9: moving = straight to the end, online -->\n'
        i = st.index(trig) if st.count(trig) == 1 else None
        if i is None:
            raise SystemExit(f'{key}: seek trigger found {st.count(trig)}')
        ind = st[line_start(st, i):i]
        add = f'{ind}    <Setter Property="Visibility" Value="Collapsed"/> <!-- {MARK}: and gone while moving, whenever the hold started -->\n'
        st = st[:i + len(trig)] + add + st[i + len(trig):]
        t = t[:s] + st + t[e:]

    # moving copy style, right after RecalHoldInv
    s = t.index('<Style x:Key="VCCC_Style_RecalHoldInv" ')
    e = close_tag(t, s, 'Style')
    I = t[line_start(t, s):s]
    moving = (f'\n{I}<!-- {MARK}: plain online chips while the car moves (the held ones are collapsed then) -->\n'
              f'{I}<Style x:Key="VCCC_Style_Moving" TargetType="{{x:Type Grid}}">\n'
              f'{I}    <Setter Property="Visibility" Value="Collapsed"/>\n'
              f'{I}    <Style.Triggers>\n'
              f'{I}        <DataTrigger Binding="{STILL}" Value="False">\n'
              f'{I}            <Setter Property="Visibility" Value="Visible"/>\n'
              f'{I}        </DataTrigger>\n'
              f'{I}    </Style.Triggers>\n'
              f'{I}</Style>')
    t = t[:e] + moving + t[e:]

    # 2. COMMS clock
    s = t.index('<Style x:Key="VCCC_Style_SigOnline" ')
    e = close_tag(t, s, 'Style')
    clone, n_drops = comms_clock(t[s:e])
    I = t[line_start(t, s):s]
    t = t[:e] + f'\n{I}<!-- {MARK}: COMMS drops on its own clock, inside the same idle windows -->\n{I}' + clone + t[e:]

    online = '<Grid Style="{StaticResource VCCC_Style_SigOnline}"> <!-- navi v4.6: and fade out during each idle screen -->'
    hold = '<Grid Style="{StaticResource VCCC_Style_RecalHoldInv}">'

    # GPS chip: moving copy of the online pieces after the sequence
    cs = t.index('<Grid x:Name="VCCC_Status"')
    ce = close_tag(t, cs, 'Grid')
    chip = t[cs:ce]
    if chip.count(online) != 1:
        raise SystemExit('gps online pieces')
    pieces = inner(chip, chip.index(online), 'Grid')
    hs = chip.index(hold)
    he = close_tag(chip, hs, 'Grid')
    ind = chip[line_start(chip, hs):hs]
    copy = (f'\n{ind}<Grid Style="{{StaticResource VCCC_Style_Moving}}"> <!-- {MARK}: online the moment the car moves -->'
            + dedent(pieces, 4).rstrip() + f'\n{ind}</Grid>')
    chip = chip[:he] + copy + chip[he:]
    t = t[:cs] + chip + t[ce:]

    # COMMS chip: own clock + moving copy (text + bars)
    cs = t.index('<Grid x:Name="VCCC_Comms"')
    ce = close_tag(t, cs, 'Grid')
    chip = t[cs:ce]
    if chip.count(online) != 1:
        raise SystemExit('comms online pieces')
    bars = inner(chip, chip.index(online), 'Grid')
    chip = chip.replace(online, f'<Grid Style="{{StaticResource VCCC_Style_SigOnlineComms}}"> <!-- {MARK}: fades out during the idle screens, on its own clock -->')
    tg = '<Grid Style="{StaticResource VCCC_Style_RecalHold}"> <!-- navi v4.9: COMMS: ACTiVE after the hold (the sequence covers the hold) -->'
    if chip.count(tg) != 1:
        raise SystemExit('comms text')
    text = inner(chip, chip.index(tg), 'Grid')
    hs = chip.index(hold)
    he = close_tag(chip, hs, 'Grid')
    ind = chip[line_start(chip, hs):hs]
    copy = (f'\n{ind}<Grid Style="{{StaticResource VCCC_Style_Moving}}"> <!-- {MARK}: online the moment the car moves -->'
            + text.rstrip() + dedent(bars, 4).rstrip() + f'\n{ind}</Grid>')
    chip = chip[:he] + copy + chip[he:]
    t = t[:cs] + chip + t[ce:]

    # 3. edge arrows under the stack
    t = once(t, '''            <Style x:Key="A_Style_FZMaterial_MiniMapAnchoredItems" TargetType="{x:Type local:FZMaterial}">
                <Setter Property="Color" Value="#00000000"/>
                <Setter Property="local:BindingProxy.A" Value="1.0"/>''', f'''            <!-- {MARK}: top extent {TOP}, so the arrow ring's top sits under the 1.25x navi stack (y 155 of 660) -->
            <Style x:Key="A_Style_FZMaterial_MiniMapAnchoredItems" TargetType="{{x:Type local:FZMaterial}}">
                <Setter Property="Color" Value="#00000000"/>
                <Setter Property="local:BindingProxy.A" Value="{TOP}"/>''', 'anchored-items style')

    # 4. quick chat header row off
    t = once(t, '''                                                <Grid Height="41" Margin="0,-48,26,0" Visibility="{Binding Converter={StaticResource A_FZBooleanToVisibilityConverter_UseHidden}}"''',
             f'''                                                <!-- {MARK}: car header row off, it sat over the GPS / COMMS chips (the car chip top-right has it) -->
                                                <Grid Height="41" Margin="0,-48,26,0" Visibility="Collapsed"''', 'quick chat header')
    return t, n_drops


def dedent(block, n):
    return '\n'.join(ln[n:] if ln.startswith(' ' * n) else ln for ln in block.split('\n'))


def read_text(raw):
    t = raw.decode('utf-8-sig')
    return raw.startswith(b'\xef\xbb\xbf'), '\r\n' if '\r\n' in t else '\n', t.replace('\r\n', '\n')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    files = {e: list(read_text(zf.read(names[e.lower()]))) for e in (HUD, SHARED, HUDVEH, MAINVEH, ANCHOR)}
    zf.close()
    if MARK in files[HUD][2]:
        sys.exit('make_fix_v49: already applied')
    if 'navi v4.9' not in files[HUD][2] or 'maybes v4.9' not in files[HUD][2]:
        sys.exit('make_fix_v49: run make_navi_v49.py and make_maybes_v49.py first')
    done = []
    if 'vccc_pm_tint' in files[MAINVEH][2]:
        files[HUDVEH][2] = hud_vehicles(files[HUDVEH][2])
        files[MAINVEH][2] = main_vehicles(files[MAINVEH][2])
        files[ANCHOR][2] = anchored(files[ANCHOR][2])
        files[SHARED][2] = shared(files[SHARED][2])
        done.append('player map files value-only again')
    files[HUD][2], n = hud(files[HUD][2])
    done.append(f'HUD: moving copy, COMMS clock ({n} windows), edge-arrow top {TOP}, quick chat header off')
    import xml.dom.minidom
    tmp = tempfile.mkdtemp()
    args = []
    for e, (bom, nl, t) in files.items():
        if e != HUD:
            xml.dom.minidom.parseString(t.encode('utf-8'))
        p = os.path.join(tmp, e.split('/')[-1])
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
        args.append(f'{names[e.lower()]}={p}')
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('fix v4.9 applied: ' + '; '.join(done))


if __name__ == '__main__':
    main()
