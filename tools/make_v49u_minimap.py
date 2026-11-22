"""v4.9u on the staged VCCC-Minimap UI.zip (or a zip passed in): your arrow is drawn by the HUD now, not by the map.
Refuses to run twice.

Estates zoom the map out, and map icons are sized in world units, so the map's arrow for your car shrank and popped in
and out there, while the glow around it (HUD layout) stayed put. The minimap turns with your car, so you always point
straight up at the same spot: a fixed amber chevron drawn there, inside a smaller glow, is always right and can't
shrink or blink. The map's own arrow for your car goes see-through (alpha 0, a value edit), so it never doubles up.
The player file is otherwise exactly what build 394 shipped (the v4.9s/t zoom-layer copies are dropped).

python -I tools/make_v49u_minimap.py [zip] --from <build 394 zip, e.g. git show 4fd9e24:mods/VCCC-Minimap/mediapc/UI.zip>
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9u'
CENTRE = 492                    # glow centre from v4.9h: top 457 + half of 70
GLOW = 44
GLOW_OLD = '''                <Grid Grid.Column="0" Grid.Row="1" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,457,0,0" Width="70" Height="70" IsHitTestVisible="False">
                    <local:FZMaterial Preset="{Roundtangle CornerRadius=35}" Width="70" Height="70" Color="#14FFB000"/>
                    <local:FZMaterial Preset="{Roundtangle CornerRadius=25}" Width="50" Height="50" Color="#1CFFB000"/>
                    <local:FZMaterial Preset="{Roundtangle CornerRadius=17}" Width="34" Height="34" Color="#26FFB000"/>
                </Grid>
'''
GLOW_NEW = f'''                <!-- {MARK}: my arrow lives here now (the map's own arrow shrank and blinked under the estate zoom); the map turns with the car, so up is always right -->
                <Grid Grid.Column="0" Grid.Row="1" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,{CENTRE - GLOW // 2},0,0" Width="{GLOW}" Height="{GLOW}" IsHitTestVisible="False">
                    <local:FZMaterial Preset="{{Roundtangle CornerRadius=22}}" Width="44" Height="44" Color="#14FFB000"/>
                    <local:FZMaterial Preset="{{Roundtangle CornerRadius=16}}" Width="32" Height="32" Color="#1CFFB000"/>
                    <Grid Width="26" Height="18" HorizontalAlignment="Center" VerticalAlignment="Center">
                        <Path Data="M0,18 L13,0 L13,12 Z" Fill="#FFFFC233"/>
                        <Path Data="M13,0 L26,18 L13,12 Z" Fill="#FFDB9600"/>
                        <Path Data="M0,18 L13,0 L26,18 L13,12 Z" Stroke="#B3000000" StrokeThickness="1.2" StrokeLineJoin="Round"/>
                    </Grid>
                </Grid>
'''
ARROW_OLD = [b'<ColourPrimary r="255" g="176" b="0" a="255" /> <!-- you: amber -->',
             b'<ColourSecondary r="255" g="176" b="0" a="255" />']
ARROW_NEW = [b'<ColourPrimary r="255" g="176" b="0" a="0" /> <!-- you: amber --> <!-- v4.9u: see-through, the HUD draws my arrow -->',
             b'<ColourSecondary r="255" g="176" b="0" a="0" />']


def main():
    args = sys.argv[1:]
    src = args[args.index('--from') + 1]
    del args[args.index('--from'):args.index('--from') + 2]
    zpath = args[0] if args else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        hraw = z.read(HUD)
    bom = hraw.startswith(b'\xef\xbb\xbf')
    t = hraw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49u_minimap: already applied')
    if t.count(GLOW_OLD) != 1:
        raise SystemExit(f'glow found {t.count(GLOW_OLD)} times')
    t = t.replace(GLOW_OLD, GLOW_NEW)
    with zipfile.ZipFile(src) as z:
        veh = z.read(VEH)
    if b'vccc_you_range' in veh:
        raise SystemExit('--from zip is not the build 394 player file')
    for a, b in zip(ARROW_OLD, ARROW_NEW):
        if veh.count(a) != 1:
            raise SystemExit(f'{a[:40]!r} found {veh.count(a)} times')
        veh = veh.replace(a, b)
    tmp = tempfile.mkdtemp()
    ph = os.path.join(tmp, 'HUDAnnaControl.xaml')
    pv = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(ph, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    open(pv, 'wb').write(veh)
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={ph}', f'{VEH}={pv}'],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: HUD-drawn arrow at the glow, map arrow see-through, player file otherwise build 394')


if __name__ == '__main__':
    main()
