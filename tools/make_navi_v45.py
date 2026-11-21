"""v4.5: fixes from the full re-analysis, on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

HUDAnnaControl.xaml
- LINK (AnnaButton) moves into the chip-width column; CHAT goes to the second column. v4.0 had widened column 0
  thinking it was LINK, but column 0 holds CHAT.
- Tag chase back on screen: v4.2 clipped the spark box, which hid the chase entirely. The box is unclipped again
  (190 x 20 as the chase was drawn for); only the sparks sit in their own clipped strip (map top to tag bottom),
  and the chase gets its own Spark-pack layer. The Signal pack's ping rings are uncut again too.
- NOW ENTERING strip and region name move right of the chip column (they were drawn under the chips).
- OFFLINE / bar drop now respect the 13 s hold after a boot: the online pieces always show, and OFFLINE is an overlay
  (held like the idle screen) that covers the GPS chip; the COMMS bars get a dimming overlay.
- Idle loop: the wrap gap after the 16th screen is 75 s (was 108.5), so every gap is 60-90 s.
- ForzaLink options: top pinned right under LINK (107) whatever the number of options, left edge and width matched
  to the chip column (row backing x 7..211).
Map profiles (values and keys only)
- Drivatars, showcase cars and plain remote players read their own 2x2 size (vccc_vehicle_size_2x2) so the 45% icon
  shrink no longer hits them; Eliminator finish waypoint and Hide & Seek markers read vccc_mode_size_* at stock size.

python -I tools/make_navi_v45.py [zip]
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
SHARED = 'MapProfiles/MapIncludes/MapIncludeSharedResources.xml'
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
ANCH = 'MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml'
HIDE = 'MapProfiles/MapIncludes/MapIncludeHideSeek.xml'
MARK = 'navi v4.5'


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


def sub_n(pat, rep, t, n, what, flags=0):
    t, k = re.subn(pat, rep, t, flags=flags)
    if k != n:
        raise SystemExit(f'{what}: {k} (wanted {n})')
    return t


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v45: already applied')
    # ---- LINK into the chip-width column, CHAT beside it
    t = once(t, '<Grid x:Name="AnnaButton" Grid.Column="1" Style="{StaticResource A_Style_FrameworkElement_StatusContainer_Anna}" MinWidth="0" MaxWidth="Infinity" Margin="4,0,0,0">',
             '<Grid x:Name="AnnaButton" Grid.Column="0" Style="{StaticResource A_Style_FrameworkElement_StatusContainer_Anna}" MinWidth="0" MaxWidth="Infinity" Margin="0,0,0,0">', 'link column')
    bs = t.index('<Decorator x:Name="BottomButtons"')
    be = close_tag(t, bs, 'Decorator')
    blk = t[bs:be]
    blk = once(blk, '<Grid Grid.Column="0">\n                            <Grid x:Name="ChatButton"', f'<Grid Grid.Column="1" Margin="4,0,0,0"> <!-- {MARK}: CHAT beside LINK -->\n                            <Grid x:Name="ChatButton"', 'chat column')
    blk = blk.replace('<!-- navi v4.0: LINK box = chip width -->', f'<!-- LINK (AnnaButton) box = chip width; {MARK} put LINK here, v4.0 had CHAT in it -->')
    t = t[:bs] + blk + t[be:]
    # ---- spark box: unclip, sparks in their own clipped strip, chase on its own layer
    box_old = '<Grid Width="190" Height="30" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,-10,0,0" ClipToBounds="True"> <!-- navi v4.2: sparks stay inside the map -->'
    s = t.index(box_old)
    e = close_tag(t, s, 'Grid')
    box = t[s:e]
    box = box.replace(box_old, f'<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom"> <!-- {MARK}: unclipped again; only the sparks get clipped -->', 1)
    sp = box.index('<Grid Opacity="{StaticResource VCCC_FX_Spark}">')
    spe = close_tag(box, sp, 'Grid')
    spark = box[sp:spe]
    cs = spark.index('<!-- tag chase -->')
    cg = spark.index('<Grid Margin="-7,-4,-7,-3" IsHitTestVisible="False">', cs)
    ce = close_tag(spark, cg, 'Grid')
    chase = spark[cg:ce]
    line = spark.rindex('\n', 0, cs)
    spark_wo = spark[:line] + spark[ce:]
    ind = box[box.rindex('\n', 0, sp) + 1:sp]
    new = (f'<Grid Height="30" VerticalAlignment="Bottom" Margin="0,-10,0,0" ClipToBounds="True"> <!-- {MARK}: sparks only, map top to tag bottom -->\n'
           f'{ind}    ' + spark_wo.replace('\n', '\n    ') + f'\n{ind}</Grid>\n'
           f'{ind}<Grid Opacity="{{StaticResource VCCC_FX_Spark}}"> <!-- {MARK}: tag chase on its own, unclipped -->\n'
           f'{ind}    ' + chase + f'\n{ind}</Grid>')
    box = box[:sp] + new + box[spe:]
    t = t[:s] + box + t[e:]
    # ---- region popup right of the chip column
    t = once(t, 'VerticalAlignment="Top" Height="58" Margin="6,34,6,0" IsHitTestVisible="False">',
             f'VerticalAlignment="Top" Height="58" Margin="218,34,6,0" IsHitTestVisible="False"> <!-- {MARK}: right of the chips -->', 'region strip')
    t = once(t, '                                   VerticalAlignment="Top"\n                                   Margin="0,62,0,0"\n                                   Grid.Column="0"\n                                   Grid.Row="1"/>',
             '                                   VerticalAlignment="Top"\n                                   Margin="218,62,6,0"\n                                   Grid.Column="0"\n                                   Grid.Row="1"/>', 'region text')
    # ---- OFFLINE as a held overlay; online pieces always on
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    m = re.search(r'\n\s*<local:FZTextBlock Text="OFFLINE"([^\n]*?) Style="\{StaticResource VCCC_Style_SigOffline\}"/>', chip)
    if not m:
        raise SystemExit('offline text')
    off_attrs = m.group(1)
    chip = chip[:m.start()] + chip[m.end():]
    chip = once(chip, ' Style="{StaticResource VCCC_Style_SigOnline}"/>', '/>', 'gps online text')
    rs = chip.index('<Grid Width="16" Height="12" Style="{StaticResource VCCC_Style_SigOffline}"')
    re_ = close_tag(chip, rs, 'Grid')
    red_sat = chip[rs:re_].replace(' Style="{StaticResource VCCC_Style_SigOffline}"', '', 1)
    chip = chip[:chip.rindex('\n', 0, rs)] + chip[re_:]
    chip = once(chip, '<Grid Width="16" Height="12" Style="{StaticResource VCCC_Style_SigOnline}"', '<Grid Width="16" Height="12"', 'gps online sat')
    z = '                    '
    overlay = (f'{z}<Grid Style="{{StaticResource VCCC_Style_RecalHold}}"> <!-- {MARK}: OFFLINE overlay, held off after a boot like the idle screen -->\n'
               f'{z}    <Grid Style="{{StaticResource VCCC_Style_SigOffline}}">\n'
               f'{z}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#FF050508" Margin="-6,-4,-6,-4"/>\n'
               f'{z}        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">\n'
               f'{z}            <local:FZMaterial Style="{{StaticResource VCCC_Style_Blink}}" Preset="{{StaticResource VCCC_Preset_Square}}" Width="6" Height="6" Color="#FFFF2A2A" VerticalAlignment="Center"/>\n'
               f'{z}            <local:FZTextBlock Text="OFFLINE"{off_attrs} Margin="7,0,0,0"/>\n'
               f'{z}        </StackPanel>\n'
               f'{z}        <Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center">\n'
               f'{z}            <Grid HorizontalAlignment="Right" VerticalAlignment="Center">\n'
               f'{z}                ' + red_sat.strip().replace('\n', '\n    ') + '\n'
               f'{z}            </Grid>\n'
               f'{z}        </Grid>\n'
               f'{z}    </Grid>\n'
               f'{z}</Grid>\n')
    end = chip.rindex('</Grid>')
    chip = chip[:end] + overlay + '                ' + chip[end:]
    t = t[:st] + chip + t[se:]
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, ' Style="{StaticResource VCCC_Style_SigDrop}">', '>', 'comms drop')
    drop = (f'{z}<Grid Style="{{StaticResource VCCC_Style_RecalHold}}" HorizontalAlignment="Right" Width="40"> <!-- {MARK}: bars drop out (overlay), held after a boot -->\n'
            f'{z}    <Grid Style="{{StaticResource VCCC_Style_SigOffline}}">\n'
            f'{z}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#E0050508" Margin="0,-4,-6,-4"/>\n'
            f'{z}    </Grid>\n'
            f'{z}</Grid>\n')
    end = chip.rindex('</Grid>')
    chip = chip[:end] + drop + '                ' + chip[end:]
    t = t[:st] + chip + t[se:]
    # ---- idle loop wrap: 75 s from the 16th screen to the next first one (45 s in)
    t = sub_n(r'KeyTime="0:20:04\.50"', 'KeyTime="0:19:31.00"', t, 15, 'idle wrap')
    # ---- options: top pinned under LINK, edges on the chip column
    t = sub_n(r'(<Grid x:Name="VCCC_Options" Grid\.Column="0" Grid\.Row="1") Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="-4,\d+,0,0"',
              r'\1 Width="347" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,107,0,0"', t, 1, 'options grid')
    o = t.index('<Grid x:Name="VCCC_Options"')
    t = t[:o] + t[o:].replace('<StackPanel Style="{StaticResource A_Style_StackPanel_CommandOptions}">',
                              f'<StackPanel Style="{{StaticResource A_Style_StackPanel_CommandOptions}}" VerticalAlignment="Top" Width="347"> <!-- {MARK}: top-pinned, rows span the chip width -->', 1)
    return t


def shared(t):
    if MARK in t:
        sys.exit('make_navi_v45: already applied (shared)')
    # anchor on each group's own size line (two groups share the pause header)
    for anchor, entries in (
            ('<Resource key="vccc_player_size_4x4" value="40" />', [('vccc_vehicle_size_2x2', 22), ('vccc_mode_size_4x4', 40), ('vccc_mode_size_2x2', 22)]),   # hud
            ('<Resource key="all_sunrise_dynamic_size_1x1" value="25" />', [('vccc_vehicle_size_2x2', 45), ('vccc_mode_size_4x4', 75), ('vccc_mode_size_2x2', 45)]),  # pause
            ('<Resource key="all_sunrise_dynamic_size_1x1" value="14.5" />', [('vccc_vehicle_size_2x2', 28), ('vccc_mode_size_4x4', 54), ('vccc_mode_size_2x2', 28)])):  # default
        if t.count(anchor) != 1:
            raise SystemExit(f'size anchor {anchor}: {t.count(anchor)}')
        t = t.replace(anchor, ''.join(f'<Resource key="{k}" value="{v:g}" /> <!-- {MARK} -->\n        ' for k, v in entries) + anchor, 1)
    return t, 3


def vehicles(t):
    n = 0
    for grp in ('vehicle_festival_ai_local', 'vehicle_showcase_player'):
        s = t.index(f'name="{grp}"')
        e = t.index('</Group>', s)
        blk, k = re.subn(r'resource_key="all_sunrise_dynamic_size_2x2"', 'resource_key="vccc_vehicle_size_2x2"', t[s:e])
        if k < 1:
            raise SystemExit(f'{grp}: {k}')
        n += k
        t = t[:s] + blk + t[e:]
    s = t.index('key="remote_player_plain_dynamic_size"')
    e = t.index('</Resource>', s)
    blk, k = re.subn(r'resource_key="all_sunrise_dynamic_size_2x2"', 'resource_key="vccc_vehicle_size_2x2"', t[s:e])
    n += k
    t = t[:s] + blk + t[e:]
    return t, n


def anchored(t):
    s = t.index('<Group name="eliminator_challenge_destination"')
    e = t.index('</Group>', s)
    blk, k = re.subn(r'resource_key="all_sunrise_dynamic_size_4x4"', 'resource_key="vccc_mode_size_4x4"', t[s:e])
    if k < 1:
        raise SystemExit(f'eliminator: {k}')
    return t[:s] + blk + t[e:], k


def hideseek(t):
    n = 0
    for grp, size in (('hide_seek_target_destination', '4x4'), ('hide_seek_seeker_pickup', '2x2'), ('hide_seek_hider_pickup', '2x2')):
        if f'name="{grp}"' not in t:
            continue
        s = t.index(f'name="{grp}"')
        e = t.index('</Group>', s)
        blk, k = re.subn(rf'resource_key="all_sunrise_dynamic_size_{size}"', f'resource_key="vccc_mode_size_{size}"', t[s:e])
        n += k
        t = t[:s] + blk + t[e:]
    return t, n


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    tmp = tempfile.mkdtemp()
    reps = []
    for entry, fn in ((HUD, hud), (SHARED, shared), (VEH, vehicles), (ANCH, anchored), (HIDE, hideseek)):
        raw = zf.read(entry)
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        out = fn(t.replace('\r\n', '\n'))
        if isinstance(out, tuple):
            out, n = out
            print(f'  {entry.split("/")[-1]}: {n} edits')
        p = os.path.join(tmp, entry.split('/')[-1])
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
        reps.append(f'{entry}={p}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + reps, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v4.5 applied')


if __name__ == '__main__':
    main()
