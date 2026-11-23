"""v4.9 map colours and icons, on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice. Player
files get value edits only: no filters, no new filtered colour resources (those made players pop and vanish before).

- Convoy violet 128,125,207 (the class-A badge violet): the group route, and on the minimap the existing "convoy, not
  a friend" colour (friends in or out of the convoy stay light purple). The pause / world map players and the edge
  arrows keep their one literal colour (white / grey): giving them a convoy colour would need a filtered resource.
- Your route and your arrow amber 255,176,0 on both maps; your arrow on the pause / world map half size.
- Map icons (events, dealers, collectables... not players): minimap ones x0.75 and 50 % see-through, pause / world
  map ones x0.5 and 25 % see-through, all with a smoky grey tint (170,170,176; coloured tints just get darker).
  The icon symbolizers are shared by every map, so the tint goes through colour resources that the hud profile
  defines again with its own alpha (the game does that already, e.g. color_ambient_challenge_road_highlight and
  color_head_to_head). Players, the pause-map cursor and hotspot move to vccc_full_size_* keys first so they keep
  their size.

Keeps the per-PC bakes (angle / map art in MapProfileBrioHud.xml, roads in MapIncludeHudRoads.xml are not touched;
set_minimap_arrows.py reads the new violet / amber lines).

make_v49b_minimap.py recolours the players again on top of this: friends and convoy violet, everyone else
see-through black, and the pause map and edge arrows get a convoy tint after all.

python -I tools/make_map_v49.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INC = 'MapProfiles/MapIncludes/'
SHARED = INC + 'MapIncludeSharedResources.xml'
CB = INC + 'MapIncludeColorblindModeDefault.xml'
HUDVEH = INC + 'MapIncludeHudVehicles.xml'
MAINVEH = INC + 'MapIncludeMainVehicles.xml'
COMMON = INC + 'MapIncludeMainCommon.xml'
ICON_FILES = ['HudBarnFinds', 'HudPlaygroundGames', 'MainAmbientGameplay', 'MainBarnFinds', 'MainBucketList', 'MainCampaign',
              'MainFestival', 'MainGenericTags', 'MainPlaygroundGames', 'MainRewardBoards', 'MainShowcases',
              'MiscActivations', 'RegionalMascots', 'SeeItDriveIt', 'TreasureHunt']
MARK = '"vccc_ic_tint"'

VIOLET = (128, 125, 207)
AMBER = (255, 176, 0)
TINT = (170, 170, 176)        # smoky grey for white / untinted icons
DARK = 2 / 3                  # coloured icon tints get this much darker
ALPHA = {'base': 0.75, 'hud': 0.5}     # base = world + pause map (pause has no own value, so it reads base)
SIZE_HUD = 0.75               # on top of the earlier 45 % icon fade
SIZE_BIG = 0.5                # pause + world map
FULL = {'base': (14.5, 28, 54), 'pause': (25, 45, 75), 'hud': (12, 22, 40)}   # stock 1x1 / 2x2 / 4x4 per profile type
DECOR = ['star_offset_middle', 'star_offset_left', 'star_offset_right', 'stars_laurel_offset', 'stars_laurel_size',
         'tick_laurel_offset_default', 'tick_laurel_offset_barnfind', 'tick_gold_offset_default', 'tick_gold_offset_barnfind',
         'tick_laurel_size', 'shadow_offset', 'shadow_offset_flipped', 'milestone_event_offset_complete',
         'milestone_event_offset_complete_seasonal', 'milestone_event_offset_default', 'milestone_icon_size_default']
SIZES = ['all_sunrise_dynamic_size_1x1', 'all_sunrise_dynamic_size_2x2', 'all_sunrise_dynamic_size_4x4',
         'all_sunrise_dynamic_size_4x8', 'all_sunrise_dynamic_size_8x8']


def rgba(c, a):
    return f'r="{c[0]:g}" g="{c[1]:g}" b="{c[2]:g}" a="{a:g}"'


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


def group_span(t, opener):
    s = t.index(opener) if t.count(opener) == 1 else None
    if s is None:
        raise SystemExit(f'group {opener}: found {t.count(opener)}')
    return s, t.index('</ResourceGroup>', s)


def scale_keys(t, opener, keys, f, must):
    """Multiply value / x / y / z of these resources inside one ResourceGroup."""
    s, e = group_span(t, opener)
    body, n = t[s:e], 0
    for k in keys:
        pat = re.compile(r'(<Resource [Kk]ey="' + k + r'"[^>]*?)/>')
        m = list(pat.finditer(body))
        if not m:
            if k in must:
                raise SystemExit(f'{k} missing in {opener}')
            continue
        if len(m) > 1:
            raise SystemExit(f'{k} twice in {opener}')
        tag = re.sub(r'\b(value|x|y|z)="(-?[\d.]+)"', lambda v: f'{v.group(1)}="{float(v.group(2)) * f:g}"', m[0].group(1))
        body = body[:m[0].start()] + tag + '/>' + body[m[0].end():]
        n += 1
    return t[:s] + body + t[e:], n


def add_after_open(t, opener, lines):
    s = t.index('>', t.index(opener)) + 1     # right after the <ResourceGroup ...> tag
    return t[:s] + ''.join('\n        ' + ln for ln in lines) + t[s:]


# ---- icons: every icon symbolizer in the event / activity files gets the tint resources -------------------------
def mask_comments(t):
    keep = []

    def sub(m):
        keep.append(m.group(0))
        return f'\x00{len(keep) - 1}\x00'
    return re.sub(r'<!--.*?-->', sub, t, flags=re.S), keep


def unmask(t, keep):
    return re.sub(r'\x00(\d+)\x00', lambda m: keep[int(m.group(1))], t)


def icon_templates(texts):
    """template key -> True if the template itself carries a colour (then its uses are left alone)."""
    out = {}
    for t in texts:
        t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
        for m in re.finditer(r'<Resource\s+[Kk]ey="([^"]+)"\s+type="icon"[^>]*>(.*?)</Resource>', t, re.S):
            out[m.group(1)] = out.get(m.group(1), False) or bool(re.search(r'<Colou?r(Primary|Secondary)', m.group(2)))
    return out


LIT = re.compile(r'<(Colou?r)(Primary|Secondary)\s+r="([\d.]+)"\s+g="([\d.]+)"\s+b="([\d.]+)"\s+a="([\d.]+)"\s*/>')


def lit_key(r, g, b, a):
    return 'vccc_ic_' + '_'.join(f'{float(v):g}'.replace('.', 'p') for v in (r, g, b, a))


def icons(t, templates, colours, stats):
    t, keep = mask_comments(t)
    out, pos = [], 0
    for m in re.finditer(r'<Symbolizer\b([^>]*?)(/?)>', t):
        if m.start() < pos:
            continue
        attrs, selfclose = m.group(1), m.group(2)
        if selfclose:
            end, body = m.end(), None
        else:
            end = t.index('</Symbolizer>', m.end()) + len('</Symbolizer>')
            body = t[m.end():end - len('</Symbolizer>')]
        ty = re.search(r'\btype="(\w+)"', attrs)
        tk = re.search(r'resource_key="([^"]+)"', attrs)
        if ty:
            if ty.group(1) != 'icon':
                continue
        elif not (tk and tk.group(1) in templates):
            continue
        if not ty and templates[tk.group(1)]:
            stats['template colour'] += 1
            continue
        body = body or ''
        if re.search(r'<Colou?r(Primary|Secondary)\s+resource_key', body):
            stats['resource colour'] += 1
            continue

        def lit(c):
            r, g, b, a = c.group(3, 4, 5, 6)
            if float(a) == 0:
                return c.group(0)
            k = lit_key(r, g, b, a)
            colours[k] = (float(r), float(g), float(b), float(a))
            stats['literal'] += 1
            return f'<{c.group(1)}{c.group(2)} resource_key="{k}" />'
        nb = LIT.sub(lit, body)
        add = []
        prim = re.search(r'<Colou?rPrimary\s+resource_key="([^"]+)"', nb)
        if not re.search(r'<Colou?rPrimary', nb):
            add.append('<ColourPrimary resource_key="vccc_ic_tint" />')
            stats['tinted'] += 1
        if not re.search(r'<Colou?rSecondary', nb) and (prim or add):
            # secondary follows the primary, so a two-tone icon fades as one
            add.append(f'<ColourSecondary resource_key="{prim.group(1) if prim else "vccc_ic_tint"}" />')
        if selfclose:
            new = f'<Symbolizer{attrs.rstrip()}>' + ''.join(add) + '</Symbolizer>'
        else:
            if add:
                ind = re.search(r'\n([ \t]*)<[^\x00]', nb)
                ind = ind.group(1) if ind else '    '
                tail = nb[len(nb.rstrip()):]
                nb = nb.rstrip() + ''.join(f'\n{ind}{a}' for a in add) + tail
            new = m.group(0) + nb + '</Symbolizer>'
        out.append(t[pos:m.start()] + new)
        pos = end
    return unmask(''.join(out) + t[pos:], keep)


def icon_colour_lines(colours, alpha):
    lines = [f'<Resource Key="vccc_ic_tint" {rgba(TINT, 255 * alpha)} /> <!-- untinted map icons: smoky grey -->']
    for k, (r, g, b, a) in sorted(colours.items()):
        c = TINT if (r, g, b) == (255, 255, 255) else tuple(round(v * DARK) for v in (r, g, b))
        lines.append(f'<Resource Key="{k}" {rgba(c, round(a * alpha, 3))} />')
    return lines


# ---- per file ---------------------------------------------------------------------------------------------------
def colourblind(t):
    for key, c in (('color_group_route', VIOLET), ('color_player_route', AMBER), ('color_player_route_end_point', AMBER)):
        t, k = re.subn(r'<Resource key="' + key + r'" r="\d+" g="\d+" b="\d+" a="\d+" />', f'<Resource key="{key}" {rgba(c, 255)} />', t)
        if k != 1:
            raise SystemExit(f'{key}: found {k}')
    return t


def shared(t, colours):
    if MARK in t:
        sys.exit('make_map_v49: already applied')
    t, k = re.subn(r'<Resource key="color_convoy" r="\d+" g="\d+" b="\d+" a="\d+" />',
                   f'<Resource key="color_convoy" {rgba(VIOLET, 255)} /> <!-- nothing reads this one, the violet lives in the route and player colours -->', t)
    if k != 1:
        raise SystemExit('color_convoy')
    base, pause, main, hud = '<ResourceGroup>\n        <Resource key="star_offset_middle"', '<ResourceGroup profile_type_restriction="pause">', \
        '<ResourceGroup profile_type_restriction="main">', '<ResourceGroup profile_type_restriction="hud">'
    # icon sizes
    t, n1 = scale_keys(t, base, SIZES + DECOR, SIZE_BIG, SIZES)
    t, n2 = scale_keys(t, main, DECOR, SIZE_BIG, ['milestone_icon_size_default'])
    t, n3 = scale_keys(t, pause, SIZES + DECOR, SIZE_BIG, SIZES)
    t, n4 = scale_keys(t, '<ResourceGroup profile_type_restriction="pause" profile_track_restriction="brio">', ['shadow_offset'], SIZE_BIG, ['shadow_offset'])
    for line in ('<Resource key="all_sunrise_dynamic_size_2x2" value="9.9" /> <!-- navi v4.3: map icons at 45% (was 22) -->',
                 '<Resource key="all_sunrise_dynamic_size_4x4" value="18" /> <!-- navi v4.3: map icons at 45% (was 40) -->',
                 '<Resource key="all_sunrise_dynamic_size_4x8" value="36" /> <!-- navi v4.3: map icons at 45% (was 80) -->',
                 '<Resource key="all_sunrise_dynamic_size_8x8" value="36" /> <!-- navi v4.3: map icons at 45% (was 80) -->',
                 '<Resource key="milestone_icon_size_default" value="29.25" /> <!-- navi v4.3: map icons at 45% (was 65) -->'):
        k, v = re.search(r'key="([^"]+)" value="([^"]+)"', line).groups()
        t = once(t, line, f'<Resource key="{k}" value="{float(v) * SIZE_HUD:g}" /> <!-- minimap icons a third of stock -->', k)
    # players, cursor and hotspot keep the stock sizes through their own keys
    def full(grp):
        a, b, c = FULL[grp]
        return [f'<Resource key="vccc_full_size_1x1" value="{a:g}" /> <!-- stock sizes for players and the cursor -->',
                f'<Resource key="vccc_full_size_2x2" value="{b:g}" />',
                f'<Resource key="vccc_full_size_4x4" value="{c:g}" />']
    t = add_after_open(t, pause, full('pause'))
    t = add_after_open(t, hud, full('hud') + icon_colour_lines(colours, ALPHA['hud']))
    # icon tints: world + pause read the base group, the minimap its own
    t = add_after_open(t, base, full('base') + icon_colour_lines(colours, ALPHA['base']))
    return t, (n1, n2, n3, n4)


def hud_vehicles(t):
    # the "convoy, not a friend" colour turns violet; key renamed so set_minimap_arrows.py can find it, filters untouched
    t = once(t, '<Resource Key="vccc_col_silver" r="163" g="170" b="179" a="255" /> <!-- VCCC 43: convoy, not a friend: silver --> <!-- VCCC 42: friends white (key name kept) -->',
             f'<Resource Key="vccc_col_violet" {rgba(VIOLET, 255)} /> <!-- convoy, not a friend -->', 'silver')
    t = once(t, '<Value resource_key="vccc_col_silver"> <!-- VCCC 43: convoy member, not a friend -->',
             '<Value resource_key="vccc_col_violet"> <!-- convoy member, not a friend -->', 'silver value')
    t = once(t, '<ColourPrimary r="255" g="255" b="255" a="255" /> <!-- you: solid white -->\n            <ColourSecondary r="255" g="255" b="255" a="255" />',
             f'<ColourPrimary {rgba(AMBER, 255)} /> <!-- you: amber -->\n            <ColourSecondary {rgba(AMBER, 255)} />', 'you')
    return t


def main_vehicles(t):
    t = once(t, '''            <DefaultValue resource_key="all_sunrise_dynamic_size_2x2" />
            <Value resource_key="all_sunrise_dynamic_size_4x4">''', '''            <DefaultValue resource_key="vccc_full_size_2x2" />
            <Value resource_key="vccc_full_size_4x4">''', 'remote size')
    amber = f'            <ColourPrimary {rgba(AMBER, 255)} /><ColourSecondary {rgba(AMBER, 255)} /> <!-- you: amber -->\n'
    t = once(t, '''            <TransformScale resource_key="all_sunrise_dynamic_size_1x1" />
            <TransformViewBearing />
            <TransformIconPosition />
            <TransformViewClip />
            <TransformViewClamp />
            <AtlasSlots resource_key="atlas_1x1" />
            <AtlasPos resource_key="pos_offscreen_player_arrow" />
            <Texture resource_key="atlas_texture" />
''', '''            <TransformScale resource_key="vccc_full_size_1x1" />
            <TransformViewBearing />
            <TransformIconPosition />
            <TransformViewClip />
            <TransformViewClamp />
            <AtlasSlots resource_key="atlas_1x1" />
            <AtlasPos resource_key="pos_offscreen_player_arrow" />
            <Texture resource_key="atlas_texture" />
''' + amber, 'your off-screen arrow')
    t = once(t, '''        <Symbolizer name="main_foreground" type="icon" sort_order="860" sort_group="player">
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />
            <TransformScale value="~scale" factor="1" />''', '''        <Symbolizer name="main_foreground" type="icon" sort_order="860" sort_group="player">
            <TransformScale order="100" resource_key="vccc_full_size_4x4" />
            <TransformScale value="~scale" factor="1" /><TransformScale value="0.5" factor="1" /> <!-- you: half size -->''', 'your arrow')
    t = once(t, '''            <DynamicSnapSize value="35" />
            <animation event="hover" animation="bulge"/>
        </Symbolizer>
        <Symbolizer name="main_pulse"''', '''            <DynamicSnapSize value="35" />
            <animation event="hover" animation="bulge"/>
''' + amber + '''        </Symbolizer>
        <Symbolizer name="main_pulse"''', 'your arrow colour')
    t = once(t, '''        <Symbolizer type="icon" sort_order="610" >
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_4x4" />''', '''        <Symbolizer type="icon" sort_order="610" >
            <TransformScale order="100" resource_key="vccc_full_size_4x4" />''', 'copter')
    t = once(t, '''            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />
            <TransformScale value="~scale" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_drivatar" />''', '''            <TransformScale order="100" resource_key="vccc_full_size_2x2" />
            <TransformScale value="~scale" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_drivatar" />''', 'drivatars')
    if 'all_sunrise_dynamic_size' in t:
        raise SystemExit('a player still reads a shared icon size')
    return t


def common(t):
    for grp, size in (('hotspot', '2x2'), ('cursor', '4x4')):
        s = t.index(f'<Group name="{grp}">')
        e = t.index('</Group>', s)
        blk = once(t[s:e], f'resource_key="all_sunrise_dynamic_size_{size}"', f'resource_key="vccc_full_size_{size}"', grp)
        t = t[:s] + blk + t[e:]
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    files = {}
    for e in [SHARED, CB, HUDVEH, MAINVEH, COMMON] + [INC + f'MapInclude{f}.xml' for f in ICON_FILES]:
        raw = zf.read(names[e.lower()])
        t = raw.decode('utf-8-sig')
        files[e] = [raw.startswith(b'\xef\xbb\xbf'), '\r\n' if '\r\n' in t else '\n', t.replace('\r\n', '\n')]
    zf.close()
    if MARK in files[SHARED][2]:
        sys.exit('make_map_v49: already applied')
    templates = icon_templates([v[2] for v in files.values()])
    colours, stats = {}, {'tinted': 0, 'literal': 0, 'resource colour': 0, 'template colour': 0}
    for f in ICON_FILES:
        e = INC + f'MapInclude{f}.xml'
        files[e][2] = icons(files[e][2], templates, colours, stats)
    files[SHARED][2], scaled = shared(files[SHARED][2], colours)
    files[CB][2] = colourblind(files[CB][2])
    files[HUDVEH][2] = hud_vehicles(files[HUDVEH][2])
    files[MAINVEH][2] = main_vehicles(files[MAINVEH][2])
    files[COMMON][2] = common(files[COMMON][2])
    import xml.dom.minidom
    tmp = tempfile.mkdtemp()
    args = []
    for e, (bom, nl, t) in files.items():
        xml.dom.minidom.parseString(t.encode('utf-8'))     # must stay well formed
        p = os.path.join(tmp, e.split('/')[-1])
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
        args.append(f'{names[e.lower()]}={p}')
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'map v4.9 applied: {len(files)} files; icons tinted {stats["tinted"]}, literal colours swapped {stats["literal"]} '
          f'({len(colours)} distinct), left alone {stats["resource colour"]} (own colour resource) + {stats["template colour"]} '
          f'(template colour); size keys scaled base/main/pause/pause-shadow {scaled}')


if __name__ == '__main__':
    main()
