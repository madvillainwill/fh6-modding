"""Minimap build 32 (was 31): player icons back to the STOCK MapIncludeHudVehicles.xml, because vanilla shows
every player reliably and our 212 lines of icon edits dropped far ones. Build 31: build 30 with reliable player dots, the vibecheckGPS overlay's colours, and a bit further out.

- Players: one extra catch-all icon group draws every human-driven car that isn't you (normal, remote, other shard,
  other universe) in any state except hide & seek / eliminator / infected-style modes, where hiding is the game.
  The stock groups only drew players in a list of known states, so dots popped in and out as states flickered.
- Colours like the overlay: monochrome accents (activation flash, neon chase and the active LINK / CHAT outline go
  silver-white); the pink stays only on the GPS tag.
- The map stays up when the game switches it off (estates).
- Camera distance 1360 -> 1800 (a bit further out, so the map art is sharper).

python -I tools/make_minimap_31.py
"""
import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_29 as m29  # noqa: E402
import make_minimap_30 as m30  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

B = m29.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b31')
JOBS = [('UI_27_sleek.zip', 'UI_33_stockcam.zip'), ('UI_27n_sleek_northup.zip', 'UI_33n_stockcam_northup.zip')]
MONO = 'E8EBEF'

CATCH_ALL = '''
    <!-- VCCC 31: catch-all so other players never drop off the map when their state flickers -->
    <Group name="vccc_vehicle_player_any">
        <Symbolizer type="icon" sort_order="179" >
            <TransformScale order="100" resource_key="vccc_remote_border_size"/>
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_plain_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_plain_pos"/>
            <ColourPrimary resource_key="vccc_remote_border_colour" />
            <ColourSecondary resource_key="vccc_remote_border_colour" />
        </Symbolizer>
        <Symbolizer type="icon" sort_order="180" >
            <TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_plain_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_plain_pos"/>
            <ColourPrimary resource_key="colour_player_remote_plain" />
            <ColourSecondary resource_key="colour_player_remote_plain" />
        </Symbolizer>
        <AndFilter>
            <Filter tag="car_controller_state" value="human" />
            <OrFilter>
                <Filter tag="type" value="vehicle" />
                <Filter tag="type" value="vehicle_player_remote" />
                <Filter tag="type" value="vehicle_out_of_shard" />
                <Filter tag="type" value="vehicle_out_of_universe" />
            </OrFilter>
            <NotFilter tag="game_state" value="hide_seek" />
            <NotFilter tag="game_state" value="eliminator" />
            <NotFilter tag="game_state" value="infected" />
            <NotFilter tag="game_state" value="team_infected" />
            <NotFilter tag="game_state" value="copter_mode" />
        </AndFilter>
    </Group>
'''


def vehicles31(t, you):
    t = m29.vehicles(t, you)
    anchor = '    <Group name="vccc_vehicle_player_other_shard">'
    if t.count(anchor) != 1:
        raise SystemExit('other-shard group not found')
    return t.replace(anchor, CATCH_ALL.lstrip('\n') + '\n' + anchor)


def mono(t):
    """Overlay colours: accents silver-white; the GPS tag keeps its pink."""
    def recolour(seg):
        return seg.replace('FF2BD6', MONO)
    # flash + chase grids
    for name in ('VCCC_Flash', 'VCCC_Chase'):
        i = t.index(f'<Grid x:Name="{name}"')
        j = t.index('\n                    </Grid>\n', i) + len('\n                    </Grid>\n')
        t = t[:i] + recolour(t[i:j]) + t[j:]
    # chase styles (comet colours live in the elements; styles only move) and the active LINK / CHAT outline
    n = t.count('Value="#FFFF2BD6"/> <!-- VCCC 28: hot pink while active -->')
    if n != 2:
        raise SystemExit(f'active outline setters: {n}')
    t = t.replace('Value="#FFFF2BD6"/> <!-- VCCC 28: hot pink while active -->', f'Value="#FF{MONO}"/> <!-- VCCC 31: silver-white while active (28: hot pink) -->')
    return t


def always_on(t):
    """Keep the map up when the game turns it off (estates and the like); the whole HUD still hides in menus."""
    old = '                      Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"\n'
    i = t.index('<Grid x:Name="Minimap" ')
    j = t.index(old, i)
    if j - i > 400:
        raise SystemExit('minimap visibility binding not found')
    return t[:j] + t[j + len(old):]


def stock_vehicles():
    """The game's own MapIncludeHudVehicles.xml (vanilla shows every player; ours dropped far ones)."""
    import zipfile
    game = game_path.content()   # FH6_GAME still wins
    return zipfile.ZipFile(os.path.join(game, 'media', 'UI.zip')).read(m29.VEH).decode('utf-8-sig').replace('\r\n', '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--distance', type=float, default=700)
    ap.add_argument('--height', type=int, default=560)
    ap.add_argument('--width', type=int, default=442)
    ap.add_argument('--tag', default='33_stockcam', help='output names UI_<tag>.zip / UI_<n>n_...')
    a31 = ap.parse_args()
    a = argparse.Namespace(width=a31.width, height=a31.height, opacity=0.7, you=13, fov=55, elevation=60,   # stock lens + tilt: stock icons scale with distance
                           distance=a31.distance, backdrop='#F2050508')
    os.makedirs(W, exist_ok=True)
    n, rest = a31.tag.split('_', 1)
    for src, dst in [('UI_27_sleek.zip', f'UI_{a31.tag}.zip'), ('UI_27n_sleek_northup.zip', f'UI_{n}n_{rest}_northup.zip')]:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m29.ENTRY, lambda s: always_on(mono(m30.forzalink(m30.edits30(m29.anna(s, a), a))))),
                          (m29.VEH, lambda s: stock_vehicles()), (m30.SHARED, m30.keep_icons_hidden)):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m29.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
