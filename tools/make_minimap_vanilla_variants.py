"""Two test variants of the minimap for estate players, both built from the committed VCCC-Minimap (vanilla player file,
v4.9zb), so they only differ where named:

  VCCC-Minimap-Chevrons    vanilla player rules, but other players drawn as chevrons that point where they drive:
                           violet for friends and convoy, mint for everyone else, a bit bigger than our dots. Only the
                           look of the vanilla dot changes (texture cell, colour, size, heading); filters and the
                           show/hide reactions stay vanilla.
  VCCC-Minimap-VanillaMap  our frame, chips, compass, HUD arrow and camera, but EVERY map file (MapProfiles/*) is the
                           game's own: vanilla icon sizes, roads, colours. If players still blink in this one, our map
                           files aren't the cause.
  VCCC-Minimap-FixSize     the fix if VanillaMap shows them: other players drawn at the vanilla dot size (22) instead of
                           our shared third-size (7.4); map picture back at every zoom.
  VCCC-Minimap-FixCamera   the fix if VanillaMap doesn't: zoom cap back to vanilla 2400 (ours 213; the cap may cut what
                           the map draws); map picture back at every zoom.
  Chevrons also gets the map picture back.

Pick either in VML (they're versions of the Minimap row). Per-PC picks (angle, road width) are applied by VML on install.

python -I tools/make_minimap_vanilla_variants.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import game_path  # noqa: E402

BASE = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
SIZE = '22'          # chevron size = the vanilla dot size (our shared file shrinks HUD icons to a third)
DOT_OLD = '''            <TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_plain_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_plain_pos"/>
            <ColourPrimary r="255" g="255" b="255" a="255" />
            <ColourSecondary r="255" g="255" b="255" a="255" />'''
DOT_NEW = f'''            <TransformScale order="100" value="{SIZE}" factor="1"/> <!-- chevrons test: one size for everyone -->
            <TransformIconOrientation order="150" /> <!-- points where they drive -->
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_4x4" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="pos_local_player"/> <!-- the chevron sprite -->
            <ColourPrimary resource_key="vccc_chev_tint" />
            <ColourSecondary resource_key="vccc_chev_tint" />'''
TINT = '''
        <!-- chevrons test: friends and convoy violet, everyone else mint (pause map colours) -->
        <Resource Key="vccc_chev_violet" r="166" g="107" b="255" a="255" />
        <Resource Key="vccc_chev_mint" r="120" g="255" b="200" a="255" />
        <Resource key="vccc_chev_tint">
            <DefaultValue resource_key="vccc_chev_mint" />
            <Value resource_key="vccc_chev_violet"><Filter tag="friend_state" value="friends" /></Value>
            <Value resource_key="vccc_chev_violet"><Filter tag="car_state" value="convoy" /></Value>
            <Value resource_key="vccc_chev_violet"><Filter tag="car_state" value="convoy_race_opponent" /></Value>
        </Resource>'''


TILES = re.compile(r'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="280" '
                   r'max_fade_distance="220" /> <!-- v4\.9z:[^>]*-->')
TILES_ON = '<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="0" max_fade_distance="0" /> <!-- map picture at every zoom -->'
PROFILE = 'MapProfiles/MapProfileBrioHud.xml'
HUD = 'Controls/HUDAnnaControl.xaml'


def edit(zf, name, fn):
    raw = zf.read(name)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = fn(raw.decode('utf-8-sig'))
    return (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')


def picture_on(t):
    t, n = TILES.subn(TILES_ON, t)
    if n != 1:
        raise SystemExit(f'v4.9z picture range found {n} times')
    return t


def repack(src, dst, entries):
    tmp = tempfile.mkdtemp()
    args = []
    for name, data in entries.items():
        p = os.path.join(tmp, name.replace('/', '_'))
        open(p, 'wb').write(data)
        args.append(f'{name}={p}')
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), src, out] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, dst)
    shutil.rmtree(tmp, ignore_errors=True)


def fresh(name, mod_json):
    dst = os.path.join(ROOT, 'mods', name)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(BASE, 'mediapc'), os.path.join(dst, 'mediapc'))
    json.dump(mod_json, open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'), ensure_ascii=True)
    # the committed zip, not the per-PC baked one in the working copy
    committed = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:mods/VCCC-Minimap/mediapc/UI.zip'], capture_output=True).stdout
    if not committed.startswith(b'PK'):
        raise SystemExit('could not read the committed minimap zip')
    open(os.path.join(dst, 'mediapc', 'UI.zip'), 'wb').write(committed)
    return os.path.join(dst, 'mediapc', 'UI.zip')


def chevrons():
    z = fresh('VCCC-Minimap-Chevrons', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Chevrons',
                                        'summary': 'Test: vanilla player rules, other players as violet (friends, convoy) and mint chevrons.'})
    with zipfile.ZipFile(z) as f:
        raw = f.read(VEH)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    crlf = '\r\n' in t
    t = t.replace('\r\n', '\n')
    if 'v4.9zb' not in t or t.count(DOT_OLD) != 1:
        raise SystemExit(f'not the vanilla player file (dot block x{t.count(DOT_OLD)})')
    t = t.replace(DOT_OLD, DOT_NEW)
    i = t.index('<ResourceGroup')
    j = t.index('>', i) + 1
    t = t[:j] + TINT + t[j:]
    if crlf:
        t = t.replace('\n', '\r\n')
    with zipfile.ZipFile(z) as f:
        prof = edit(f, PROFILE, picture_on)
    repack(z, z, {VEH: (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'), PROFILE: prof})
    print('built mods/VCCC-Minimap-Chevrons')


def vanilla_map():
    z = fresh('VCCC-Minimap-VanillaMap', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Vanilla map',
                                          'summary': 'Test: our frame and HUD arrow over the game\'s own map files (vanilla dots, roads, icons).'})
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        ours = [n for n in f.namelist() if n.startswith('MapProfiles/')]
        stock = set(s.namelist())
        missing = [n for n in ours if n not in stock]
        if missing:
            raise SystemExit(f'map files the game does not ship: {missing[:5]}')
        entries = {n: s.read(n) for n in ours}
    # keep my arrow hidden (the HUD draws it)
    v = entries[VEH].replace(b'\r\n', b'\n')
    old = b'''            <Texture resource_key="atlas_texture" />
            <animation event="hide" animation="ghost" />'''
    if v.count(old) != 1:
        raise SystemExit('vanilla local arrow block not found once')
    v = v.replace(old, b'''            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="0" /> <!-- see-through, the HUD draws my arrow -->
            <animation event="hide" animation="ghost" />''')
    entries[VEH] = v.replace(b'\n', b'\r\n') if b'\r\n' in entries[VEH] else v
    repack(z, z, entries)
    print(f'built mods/VCCC-Minimap-VanillaMap ({len(entries)} map files from the game)')


def fix_size():
    z = fresh('VCCC-Minimap-FixSize', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Fix size',
                                       'summary': 'Test fix: other players at the vanilla dot size, map picture back at every zoom.'})

    def size(t):
        n = t.count('resource_key="all_sunrise_dynamic_size_2x2"')
        if n != 3:
            raise SystemExit(f'2x2 size refs: {n}, want 3')
        t = t.replace('resource_key="all_sunrise_dynamic_size_2x2"', 'resource_key="vccc_vanilla_size_2x2"')
        i = t.index('<ResourceGroup')
        j = t.index('>', i) + 1
        return t[:j] + '\n        <Resource key="vccc_vanilla_size_2x2" value="22" /> <!-- vanilla HUD 2x2 size; our shared file has 7.425 -->' + t[j:]
    with zipfile.ZipFile(z) as f:
        entries = {VEH: edit(f, VEH, size), PROFILE: edit(f, PROFILE, picture_on)}
    repack(z, z, entries)
    print('built mods/VCCC-Minimap-FixSize')


def fix_camera():
    z = fresh('VCCC-Minimap-FixCamera', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Fix camera',
                                         'summary': 'Test fix: zoom cap back to vanilla 2400, map picture back at every zoom.'})

    def cap(t):
        a = '<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">213</System:Double>'
        if t.count(a) != 1:
            raise SystemExit('zoom cap 213 not found once')
        return t.replace(a, a.replace('>213<', '>2400<'))
    with zipfile.ZipFile(z) as f:
        entries = {HUD: edit(f, HUD, cap), PROFILE: edit(f, PROFILE, picture_on)}
    repack(z, z, entries)
    print('built mods/VCCC-Minimap-FixCamera')


STOCK_CAM = {'MinSpeed': '2.0', 'MaxSpeed': '50.0', 'MinDistance': '500.0', 'MaxDistance': '700.0', 'MinFOV': '55.0',
             'MaxFOV': '55.0', 'MinElevation': '60.0', 'MaxElevation': '60.0', 'PositionInViewportY': '-0.3',
             'PositionInViewportX': '0.0', 'MaxiumProjectionSize': '2400'}


def fix_camera_all():
    """Every minimap camera value vanilla (speed zoom 2-50, distance 500-700, FOV 55, tilt 60, position -0.3, cap 2400)
    over the game's own map files: if this shows players in estates, the camera is the cause."""
    z = fresh('VCCC-Minimap-FixCameraAll', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Fix camera (all vanilla)',
                                            'summary': "Test fix: every camera value vanilla (zoom, tilt, cap) over the game's own map files."})

    def cam(t):
        for k, v in STOCK_CAM.items():
            t, n = re.subn(rf'(<System:Double x:Key="A_Double_MiniMap_{k}">)[^<]+(</System:Double>)', rf'\g<1>{v}\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k} found {n} times')
        return t
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        entries = {n: s.read(n) for n in f.namelist() if n.startswith('MapProfiles/')}
        entries[HUD] = edit(f, HUD, cam)
    v = entries[VEH].replace(b'\r\n', b'\n')
    old = b'''            <Texture resource_key="atlas_texture" />
            <animation event="hide" animation="ghost" />'''
    if v.count(old) != 1:
        raise SystemExit('vanilla local arrow block not found once')
    v = v.replace(old, b'''            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="0" /> <!-- see-through, the HUD draws my arrow -->
            <animation event="hide" animation="ghost" />''')
    entries[VEH] = v.replace(b'\n', b'\r\n') if b'\r\n' in entries[VEH] else v
    repack(z, z, entries)
    print('built mods/VCCC-Minimap-FixCameraAll')


def fix_camera_close():
    """Next step if FixCameraAll shows players: everything vanilla EXCEPT our close fixed zoom (distance 150, speed
    zoom off). Players show here too = the close zoom is fine and the cap/tilt/position was it; they vanish = the zoom."""
    z = fresh('VCCC-Minimap-FixCameraClose', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Fix camera (close zoom)',
                                              'summary': "Test fix: vanilla camera and map files, but our close fixed zoom."})
    cam_vals = dict(STOCK_CAM, MinSpeed='999', MaxSpeed='1000', MinDistance='150', MaxDistance='150')

    def cam(t):
        for k, v in cam_vals.items():
            t, n = re.subn(rf'(<System:Double x:Key="A_Double_MiniMap_{k}">)[^<]+(</System:Double>)', rf'\g<1>{v}\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k} found {n} times')
        return t
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        entries = {n: s.read(n) for n in f.namelist() if n.startswith('MapProfiles/')}
        entries[HUD] = edit(f, HUD, cam)
    entries[VEH] = hide_my_vanilla_arrow(entries[VEH])
    repack(z, z, entries)
    print('built mods/VCCC-Minimap-FixCameraClose')


def cam_variant(name, title, summary, changes):
    """Vanilla camera over the game's own map files, with only the named values set back to ours."""
    z = fresh(name, {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': title, 'summary': summary})
    vals = dict(STOCK_CAM, **changes)

    def cam(t):
        for k, v in vals.items():
            t, n = re.subn(rf'(<System:Double x:Key="A_Double_MiniMap_{k}">)[^<]+(</System:Double>)', rf'\g<1>{v}\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k} found {n} times')
        return t
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        entries = {n: s.read(n) for n in f.namelist() if n.startswith('MapProfiles/')}
        entries[HUD] = edit(f, HUD, cam)
    entries[VEH] = hide_my_vanilla_arrow(entries[VEH])
    repack(z, z, entries)
    print(f'built mods/{name}')


def vanilla_control():
    """Diagnostic if FixCameraAll does NOT show players: the game's own minimap control and map files, delivered through
    our mod (so our theme's HUD page still hosts it). Players show = something in our minimap control/frame; they don't =
    our theme's HUD page (A_Hud) is the cause. No ViBELiNK frame or HUD arrow in this one."""
    z = fresh('VCCC-Minimap-VanillaControl', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Vanilla control (test)',
                                              'summary': "Test: the game's own minimap control and map files, no ViBELiNK frame."})
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        entries = {n: s.read(n) for n in f.namelist() if n.startswith('MapProfiles/')}
        entries[HUD] = s.read(HUD)
    repack(z, z, entries)
    strip_loose_textures(z)
    print('built mods/VCCC-Minimap-VanillaControl')


def strip_loose_textures(zpath):
    """Drop our loose minimap textures (ANNA masks/border, bunny north marker, chevron sheet) next to the zip, so the
    vanilla control draws with the game's own art."""
    root = os.path.join(os.path.dirname(zpath), 'UI', 'Textures')
    if os.path.isdir(root):
        shutil.rmtree(root)


OVERLAY = '''
                    <!-- ViBELiNK overlay on the vanilla minimap: self-contained (no styles, no bindings), never hit-tested,
                         drawn over the map area only. The map underneath is the game's own, untouched. -->
                    <Grid IsHitTestVisible="False" Margin="0">
                        <Path Data="M0,16 L0,0 L16,0" Stroke="#B3FFFFFF" StrokeThickness="1.5" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="2"/>
                        <Path Data="M0,0 L16,0 L16,16" Stroke="#B3FFFFFF" StrokeThickness="1.5" HorizontalAlignment="Right" VerticalAlignment="Top" Margin="2"/>
                        <Path Data="M0,0 L0,16 L16,16" Stroke="#B3FFFFFF" StrokeThickness="1.5" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="2"/>
                        <Path Data="M16,0 L16,16 L0,16" Stroke="#B3FFFFFF" StrokeThickness="1.5" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="2"/>
                        <StackPanel HorizontalAlignment="Left" VerticalAlignment="Top" Margin="10,8,0,0">
                            <StackPanel Orientation="Horizontal">
                                <local:FZTextBlock Text="ViBELiNK" FontFamily="Horizon_A" CapHeight="12" TrackingAdjust="0.08" Color="#E6FFFFFF"/>
                                <local:FZTextBlock Text="  v4.9" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.12" Color="#99A3AAB3" VerticalAlignment="Bottom"/>
                            </StackPanel>
                            <Grid Margin="0,5,0,0" HorizontalAlignment="Left">
                                <local:FZMaterial Preset="{Roundtangle CornerRadius=2}" Color="#B3000000"/>
                                <local:FZTextBlock Text="GPS: ACTIVE" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.16" Color="#E6FFFFFF" Margin="6,4,8,4"/>
                            </Grid>
                            <Grid Margin="0,3,0,0" HorizontalAlignment="Left">
                                <local:FZMaterial Preset="{Roundtangle CornerRadius=2}" Color="#B3000000"/>
                                <local:FZTextBlock Text="COMMS: ACTIVE" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.16" Color="#E6FFFFFF" Margin="6,4,8,4"/>
                            </Grid>
                        </StackPanel>
                    </Grid>
'''


def vanilla_plus():
    """The game's own minimap control and map files, untouched, with a self-contained ViBELiNK overlay on top (corner
    brackets, tag, GPS/COMMS chips). Players behave exactly like vanilla; only decoration is added."""
    z = fresh('VCCC-Minimap-VanillaPlus', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Vanilla plus',
                                           'summary': "The game's own minimap, untouched, with the ViBELiNK tag, chips and corner brackets laid over it."})
    strip_loose_textures(z)

    def overlay(t):
        nl = '\r\n' if '\r\n' in t else '\n'
        t = t.replace('\r\n', '\n')
        key = 'Converter={StaticResource A_AnglePositionConverter_NorthY}'
        if t.count(key) != 1:
            raise SystemExit('vanilla north marker not found once')
        i = t.index(key)
        end = '</local:FZMaterial>\n'
        j = t.index(end, t.index('</local:FZMaterial.RenderTransform>', i)) + len(end)
        t = t[:j] + OVERLAY + t[j:]
        return t.replace('\n', nl)
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        entries = {n: s.read(n) for n in f.namelist() if n.startswith('MapProfiles/')}
        raw = s.read(HUD)
        bom = raw.startswith(b'\xef\xbb\xbf')
        entries[HUD] = (b'\xef\xbb\xbf' if bom else b'') + overlay(raw.decode('utf-8-sig')).encode('utf-8')
    repack(z, z, entries)
    print('built mods/VCCC-Minimap-VanillaPlus')


def hide_my_vanilla_arrow(raw):
    v = raw.replace(b'\r\n', b'\n')
    old = b'            <Texture resource_key="atlas_texture" />\n            <animation event="hide" animation="ghost" />'
    if v.count(old) != 1:
        raise SystemExit('vanilla local arrow block not found once')
    v = v.replace(old, b'            <Texture resource_key="atlas_texture" />\n'
                       b'            <ColourPrimary r="255" g="255" b="255" a="0" /> <!-- see-through, the HUD draws my arrow -->\n'
                       b'            <animation event="hide" animation="ghost" />')
    return v.replace(b'\n', b'\r\n') if b'\r\n' in raw else v


if __name__ == '__main__':
    chevrons()
    vanilla_map()
    fix_size()
    fix_camera()
    fix_camera_all()
    fix_camera_close()
    vanilla_control()
    vanilla_plus()
    cam_variant('VCCC-Minimap-FixCameraCap', 'Minimap - Fix camera (our cap)',
                'Test: vanilla camera, but our zoom cap (213).', {'MaxiumProjectionSize': '213'})
    cam_variant('VCCC-Minimap-FixCameraPos', 'Minimap - Fix camera (our car spot)',
                'Test: vanilla camera, but your car lower in the map like ours (-0.5).', {'PositionInViewportY': '-0.5'})
