"""v4.9b on the staged VCCC-Minimap UI.zip (or a zip passed in), after make_fix_v49.py. Keeps the per-PC bakes (angle,
roads, arrows: the arrows have to be on Standard). Refuses to run twice.

HUDAnnaControl.xaml
- Connect sequence about twice as fast and a lot calmer. GPS: lost 0-1.6 s (one slow pulse), hunting 1.6-3.2 s (yellow
  satellite, one slow pulse), found 3.2-4.2 s (steady), then ACTiVE. COMMS runs the same beats a bit behind and a bit
  longer (2.2 / 3.95 / 5.0), so the two never flip together. The hunting dots lose their fast blink.
- The hold after a car change is 5.2 s now (was 13.2): the boot screen is gone by 5.15 and COMMS is ACTiVE at 5.0, so
  nothing in that window gets cut.
- Idle OFFLINE dropouts only on every other SIGNAL RECALIBRATING screen (1st, 3rd, 5th...), on the same beat: GPS out
  for 1.6 s with one slow pulse, COMMS bars out 0.6 s later for 1.75 s. The red OFFLINE dot loses its fast blink too.
  Still all inside the 3 s screen, and moving still goes straight to online.
- Your trail goes amber like your arrow, still fading out toward the tail.

Player map files (no filter / group / visibility changes, only colours, scale values and colour-switching resources
built like vccc_friend_fill):
- Minimap: friends and convoy are all solid violet 128,125,207; everyone else is see-through black 0,0,0,150 (arrow and
  the dot under it); every remote player's arrow 25 % bigger. Drivatars and my own arrow stay as they are.
- Pause / world map: friends and convoy violet, everyone else see-through black, through vccc_pm_tint on the free-roam
  discs, the out-of-universe discs and the event arrows (the badge stays hidden).
- Edge arrows: convoy violet, everyone else keeps the grey, through vccc_edge_tint (base group of SharedResources).

Then make_fix_v49b.py (convoy racers skip the black layers).

python -I tools/make_v49b_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
INC = 'MapProfiles/MapIncludes/'
SHARED = INC + 'MapIncludeSharedResources.xml'
HUDVEH = INC + 'MapIncludeHudVehicles.xml'
MAINVEH = INC + 'MapIncludeMainVehicles.xml'
ANCHOR = INC + 'MapIncludeHUDAnchoredItems.xml'
MARK = 'v4.9b'
HOLD = 5.2
BIGGER = 1.25
# second scale steps on the remote-player layers: dot under the arrow, everyone else, friend rim, friends / convoy
REMOTE_SCALES = ['0.205284', '0.124667', '0.204531', '0.163625']

# (kind, seconds, opacity): D = discrete, L = linear
SEQ = {
    'SeqGpsOff':     [('D', 0, '1'), ('L', 0.6, '0.4'), ('L', 1.2, '1'), ('D', 1.6, '0')],
    'SeqGpsConn':    [('D', 0, '0'), ('D', 1.6, '1'), ('L', 2.2, '0.55'), ('L', 2.8, '1'), ('D', 3.2, '0')],
    'SeqGpsFound':   [('D', 0, '0'), ('D', 3.2, '1'), ('D', 4.2, '0')],
    'SeqGpsActive':  [('D', 0, '0'), ('D', 4.2, '1')],
    'SeqCommsOff':   [('D', 0, '1'), ('L', 0.75, '0.4'), ('L', 1.5, '1'), ('D', 2.2, '0')],
    'SeqCommsConn':  [('D', 0, '0'), ('D', 2.2, '1'), ('L', 2.9, '0.55'), ('L', 3.6, '1'), ('D', 3.95, '0')],
    'SeqCommsUp':    [('D', 0, '0'), ('D', 3.95, '1'), ('D', 5.0, '0')],
    'SeqCommsActive': [('D', 0, '0'), ('D', 5.0, '1')],
}
# idle dropouts, seconds from the start of a recalibrating screen
GPS_OFF = [('D', 0, '1'), ('L', 0.6, '0.4'), ('L', 1.2, '1'), ('D', 1.6, '0')]   # the OFFLINE piece
GPS_BACK = 1.6
COMMS_OUT, COMMS_BACK = 0.6, 2.35

SMOKE = '<Resource Key="vccc_col_smoke" r="0" g="0" b="0" a="150" /> <!-- everyone else: see-through black -->'


def once(t, a, b, what, n=1):
    if t.count(a) != n:
        raise SystemExit(f'{what}: found {t.count(a)}, want {n}')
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


def kt_seq(s):
    return f'0:0:{s:05.2f}'


def kt(s):
    m, sec = divmod(round(s, 2), 60)
    return f'0:{int(m)}:{sec:05.2f}'


def frames(keys, ind, fmt):
    name = {'D': 'DiscreteDoubleKeyFrame', 'L': 'LinearDoubleKeyFrame'}
    return ''.join(f'{ind}<{name[k]} KeyTime="{fmt(s)}" Value="{v}"/>\n' for k, s, v in keys)


def swap_frames(t, key, keys, fmt):
    """replace the one opacity key frame list inside a style"""
    s = t.index(f'<Style x:Key="{key}" ')
    e = close_tag(t, s, 'Style')
    st = t[s:e]
    if st.count('<DoubleAnimationUsingKeyFrames') != 1:
        raise SystemExit(f'{key}: {st.count("<DoubleAnimationUsingKeyFrames")} animations')
    a = st.index('\n', st.index('<DoubleAnimationUsingKeyFrames')) + 1
    b = line_start(st, st.index('</DoubleAnimationUsingKeyFrames>'))
    ind = re.match(r'[ \t]*', st[a:]).group(0)
    return t[:s] + st[:a] + frames(keys, ind, fmt) + st[b:] + t[e:]


def idle_windows(t):
    s = t.index('<Style x:Key="VCCC_Style_SigOnline" ')
    st = t[s:close_tag(t, s, 'Style')]
    keys = [(int(m) * 60 + float(sec), v) for m, sec, v in
            re.findall(r'<DiscreteDoubleKeyFrame KeyTime="0:(\d+):([\d.]+)" Value="([01])"/>', st)]
    if keys[0] != (0.0, '1') or keys[-1][1] != '1':
        raise SystemExit('SigOnline keys: unexpected shape')
    wins = []
    for i in range(1, len(keys) - 1, 2):
        (a, va), (b, vb) = keys[i], keys[i + 1]
        if va != '0' or vb != '1' or not 2.9 < b - a < 3.1:
            raise SystemExit('SigOnline keys: not 3 s drop/back pairs')
        wins.append(a)
    return wins, keys[-1][0]


def hud(t):
    # connect sequence
    old = '<!-- navi v4.9: connect sequence beats (GPS 0-4-8-10 s, COMMS 0-5.3-9.9-11.6 s) -->'
    t = once(t, old, f'<!-- connect sequence, {MARK}: GPS lost 0-1.6 s, hunting to 3.2, found to 4.2; COMMS a bit behind (2.2 / 3.95 / 5.0) -->', 'sequence comment')
    for name, keys in SEQ.items():
        t = swap_frames(t, f'VCCC_Style_{name}', keys, kt_seq)
    # the hunting dots and the idle OFFLINE dot: no fast blink, the slow pulse on their group is enough
    t = once(t, '<local:FZMaterial Style="{StaticResource VCCC_Style_Blink}" Preset="{StaticResource VCCC_Preset_Square}" Width="6" Height="6" Color="#FFFFC83D"',
             '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="6" Height="6" Color="#FFFFC83D"', 'hunting dots', 2)
    t = once(t, '<local:FZMaterial Style="{StaticResource VCCC_Style_Blink}" Preset="{StaticResource VCCC_Preset_Square}" Width="6" Height="6" Color="#FFFF2A2A"',
             '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="6" Height="6" Color="#FFFF2A2A"', 'offline dot')

    # hold after a car change
    for v, nv in (('13.20', f'{HOLD:05.2f}'), ('13.21', f'{HOLD + 0.01:05.2f}')):
        t = once(t, f'KeyTime="0:0:{v}"', f'KeyTime="0:0:{nv}"', f'hold {v}', 2)
    t = once(t, '<!-- navi v4.0: idle screen held off for 13 s after a boot starts -->',
             '<!-- idle screen held off for 5.2 s after a boot starts: the boot screen is gone by 5.15, COMMS is up at 5.0 -->', 'hold comment')
    t = once(t, 'the 13 s hold', 'the 5 s hold', 'hold mentions', 4)

    # idle dropouts: every other screen, faster beat
    wins, end = idle_windows(t)
    kept = wins[::2]
    on, off, comms = [('D', 0, '1')], [('D', 0, '0')], [('D', 0, '1')]
    for w in kept:
        on += [('D', w, '0'), ('D', w + GPS_BACK, '1')]
        off += [(k, w + s, v) for k, s, v in GPS_OFF]
        comms += [('D', w + COMMS_OUT, '0'), ('D', w + COMMS_BACK, '1')]
    on.append(('D', end, '1'))
    off.append(('D', end, '0'))
    comms.append(('D', end, '1'))
    t = swap_frames(t, 'VCCC_Style_SigOnline', on, kt)
    t = swap_frames(t, 'VCCC_Style_SigOffline', off, kt)
    t = swap_frames(t, 'VCCC_Style_SigOnlineComms', comms, kt)
    t = once(t, '<!-- navi v4.1: online pieces step aside during each idle screen -->',
             '<!-- online pieces step aside on every other idle screen, for 1.6 s -->', 'SigOnline comment')
    t = once(t, '<!-- navi v4.1: OFFLINE (red) shows during each idle screen -->',
             '<!-- OFFLINE (red) on every other idle screen: one slow pulse, 1.6 s -->', 'SigOffline comment')
    t = once(t, '<!-- fix v4.9: COMMS drops on its own clock, inside the same idle windows -->',
             '<!-- COMMS bars drop on the same screens, 0.6 s after GPS and a little longer -->', 'SigOnlineComms comment')

    # trail
    s = t.index('<StackPanel Style="{StaticResource VCCC_Style_Trail}"')
    e = close_tag(t, s, 'StackPanel')
    tr = once(t[s:e], 'Color="#FFA66BFF" Opacity=', 'Color="#FFFFB000" Opacity=', 'trail colour', 4)
    t = t[:s] + tr + t[e:]
    t = once(t, '<!-- navi v4.4: fake trail straight down behind your arrow (the map turns, you don\'t) -->',
             '<!-- fake trail straight down behind my arrow, amber like the arrow (the map turns, I don\'t) -->', 'trail comment')
    return t, len(wins), len(kept)


# ---- player map files ---------------------------------------------------------------------------------------------
def hud_vehicles(t):
    t = once(t, '<Resource Key="vccc_col_pink" r="201" g="166" b="255" a="255" /> <!-- VCCC 43: friends light purple -->',
             '<Resource Key="vccc_col_pink" r="201" g="166" b="255" a="255" /> <!-- spare, nothing points at it now -->', 'pink key')
    t = once(t, '<Resource Key="vccc_col_violet" r="128" g="125" b="207" a="255" /> <!-- convoy, not a friend -->',
             '<Resource Key="vccc_col_violet" r="128" g="125" b="207" a="255" /> <!-- friends and convoy -->', 'violet key')
    t = once(t, '<Resource Key="vccc_col_grey" r="120" g="125" b="132" a="230" /> <!-- everyone else: mid grey, shows on the dark map -->',
             SMOKE, 'grey key')
    if 'vccc_col_grey' in t.replace('<DefaultValue resource_key="vccc_col_grey" />', '', 1):
        raise SystemExit('vccc_col_grey used somewhere else')

    s = t.index('<Resource key="vccc_friend_fill">')
    e = t.index('</Resource>', s)
    blk = once(t[s:e], '            <Value resource_key="vccc_col_pink">\n', '            <Value resource_key="vccc_col_violet"> <!-- friends too -->\n', 'friend fill')
    t = t[:s] + blk + t[e:]
    s = t.index('<Resource key="vccc_other_fill">')
    e = t.index('</Resource>', s)
    blk = once(t[s:e], '<DefaultValue resource_key="vccc_col_grey" />', '<DefaultValue resource_key="vccc_col_smoke" />', 'other fill')
    t = t[:s] + blk + t[e:]
    s = t.index('<Resource key="vccc_other_rim">')
    e = t.index('</Resource>', s)
    blk = once(t[s:e], '<DefaultValue resource_key="vccc_col_none" /> <!-- VCCC 43: no white rim on other players -->',
               '<DefaultValue resource_key="vccc_col_smoke" /> <!-- the dot under their arrow, same see-through black -->', 'other rim')
    t = t[:s] + blk + t[e:]

    for v in REMOTE_SCALES:
        nv = f'{float(v) * BIGGER:.6f}'.rstrip('0')
        t = once(t, f'<TransformScale order="101" value="{v}"', f'<TransformScale order="101" value="{nv}"', f'scale {v}')
    return t


PM = '''        <Resource Key="vccc_pm_smoke" r="0" g="0" b="0" a="150" />
        <Resource Key="vccc_pm_violet" r="128" g="125" b="207" a="255" />
        <Resource key="vccc_pm_tint"> <!-- friends and convoy violet, everyone else see-through black -->
            <DefaultValue resource_key="vccc_pm_smoke" />
            <Value resource_key="vccc_pm_violet">
                <OrFilter>
                    <Filter tag="friend_state" value="friends" />
                    <Filter tag="car_state" value="convoy" />
                    <Filter tag="car_state" value="convoy_race_opponent" />
                </OrFilter>
            </Value>
        </Resource>
'''


def main_vehicles(t):
    t = once(t, '    </ResourceGroup>\n  \n    <Group name="vehicle_player_local" >', PM + '    </ResourceGroup>\n  \n    <Group name="vehicle_player_local" >', 'resource group end')
    t = once(t, '<ColourPrimary r="255" g="255" b="255" a="255" /><ColourSecondary r="255" g="255" b="255" a="255" /> <!-- VCCC 43: white -->',
             '<ColourPrimary resource_key="vccc_pm_tint" /><ColourSecondary resource_key="vccc_pm_tint" /> <!-- violet or see-through black -->', 'event players')
    for grp in ('vehicle_player_remote', 'vehicle_player_out_of_universe'):
        s = t.index(f'<Group name="{grp}">')
        e = t.index('</Group>', s)
        blk = once(t[s:e], '            <ColourPrimary r="255" g="255" b="255" a="255" />\n            <ColourSecondary r="255" g="255" b="255" a="255" />\n',
                   '            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- the disc: violet or see-through black -->\n'
                   '            <ColourSecondary resource_key="vccc_pm_tint" />\n', grp)
        t = t[:s] + blk + t[e:]
    return t


EDGE = '''        <Resource Key="vccc_edge_grey" r="120" g="125" b="132" a="230" />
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
'''


def shared(t):
    a = '        <Resource key="vccc_full_size_4x4" value="54" />\n'
    i = t.index('<ResourceGroup>\n')
    j = t.index('</ResourceGroup>', i)
    if t[i:j].count(a) != 1:
        raise SystemExit('base group anchor')
    k = t.index(a, i) + len(a)
    return t[:k] + EDGE + t[k:]


def anchored(t):
    for side in ('Primary', 'Secondary'):
        t = once(t, f'<Colour{side} r="120" g="125" b="132" a="230" />', f'<Colour{side} resource_key="vccc_edge_tint" />', f'edge {side}', 2)
    return t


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
        sys.exit('make_v49b_minimap: already applied')
    if 'fix v4.9' not in files[HUD][2]:
        sys.exit('make_v49b_minimap: run make_fix_v49.py first')
    if 'vccc_pm_tint' in files[MAINVEH][2] or 'vccc_edge_tint' in files[SHARED][2]:
        sys.exit('make_v49b_minimap: player tints already there')
    if '<Resource Key="vccc_col_grey" r="120" g="125" b="132" a="230" />' not in files[HUDVEH][2]:
        sys.exit('make_v49b_minimap: set the arrows to Standard first (set_minimap_arrows.py <mod> Standard)')

    files[HUD][2], n_win, n_kept = hud(files[HUD][2])
    files[HUDVEH][2] = hud_vehicles(files[HUDVEH][2])
    files[MAINVEH][2] = main_vehicles(files[MAINVEH][2])
    files[SHARED][2] = shared(files[SHARED][2])
    files[ANCHOR][2] = anchored(files[ANCHOR][2])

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
    print(f'v4.9b applied: sequence 4.2 / 5.0 s, hold {HOLD} s, idle dropouts on {n_kept} of {n_win} screens, trail amber; '
          f'minimap friends+convoy violet, others smoke, remote arrows x{BIGGER}; pause map + edge arrows tinted')


if __name__ == '__main__':
    main()
