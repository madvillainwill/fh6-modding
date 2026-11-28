"""Your minimap marker, per PC (the installer's "Marker" pick), baked into a minimap UI.zip:

  Vanilla        the game's own arrow (a map icon: it squashes with the tilt and shrinks when the game zooms out)
  Chevron        small purple chevron (palette purple, lit face fading to white), no glow: about the size of everyone else's arrows, so it doesn't cover them in a tandem
  Amber chevron  the same shape and size in orange, with a faint amber glow
  Car            amber top-down sports car, no glow
  Car glow       sports car with an amber underglow and headlight beams, always on
  Car day/night  sports car with the underglow; beams only while your headlights are on (night, bad weather)

The HUD-drawn markers sit where the vanilla car spot is (glow centre 426) and never get squashed; the map turns with
the car, so up is always right. Everything is filled shapes (no strokes, no negative coordinates: a stroked outline once
drew a line right across the screen). Swaps one block in Controls/HUDAnnaControl.xaml (between the marker comment and
the navi stack) and, for Vanilla, the see-through line on the game's own arrow in MapIncludeHudVehicles.xml.

python -I tools/set_minimap_marker.py <zip> <pick>        (--show prints the current pick)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_hud_car as car  # noqa: E402

PICKS = ['Vanilla', 'Chevron', 'Amber chevron', 'Car', 'Car glow', 'Car day/night']
DEFAULT = 'Chevron'                # what committed zips carry and what a PC with no pick gets
TAG = 'vibeLiNK marker'
RADAR = 'Controls/HUDProximityRadarControl.xaml'
RADAR_MARK = re.compile(r'(<Viewbox [^>]+StaticResource VCCC_Converter_RadarSelf_Mark[^>]*>)(.*?)(</Viewbox>)', re.S)
AMBER_FACES = ('#FFFFBC55', '#FFFF8A00')
PURPLE_FACES = ('#FFB466FF', '#FF9B30FF')
HEAD = ('                <!-- v4.9u: my arrow lives here now (the map\'s own arrow shrank and blinked under the estate zoom); '
        'the map turns with the car, so up is always right -->\n')
STACK = '                <!-- navi v4.9: the whole navi stack 1.25x'
GRID = ('                <Grid Grid.Column="0" Grid.Row="1" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,398,0,0" '
        'Width="56" Height="56" IsHitTestVisible="False"{vis}> <!-- {tag}: {pick} -->\n')
ROUND_GLOW = ('                    <local:FZMaterial Preset="{Roundtangle CornerRadius=28}" Width="56" Height="56" Color="#14FFB000"/>\n'
              '                    <local:FZMaterial Preset="{Roundtangle CornerRadius=20}" Width="40" Height="40" Color="#1CFFB000"/>\n')
AMBER_CHEVRON_GLOW = ('                    <local:FZMaterial Preset="{Roundtangle CornerRadius=22}" '
                      'Width="44" Height="44" Color="#1CFFB000"/>\n'
                      '                    <local:FZMaterial Preset="{Roundtangle CornerRadius=17}" '
                      'Width="34" Height="34" Color="#2EFFB000"/>\n')
UNDERGLOW = ('                    <local:FZMaterial Preset="{Roundtangle CornerRadius=17}" Width="34" Height="52" Color="#26FFB000"/>\n'
             '                    <local:FZMaterial Preset="{Roundtangle CornerRadius=14}" Width="28" Height="46" Color="#3DFFB000"/>\n')
# the chevron everyone shares (tools/make_car_arrow.py CHEV_V9), 36 wide: black edge, lit and shaded purple faces (navi v12: was amber)
_V9 = [(0.5, 0.20), (0.88, 0.72), (0.76, 0.82), (0.5, 0.46), (0.24, 0.82), (0.12, 0.72)]
_K = 36 / 0.76
_P = [((x - 0.12) * _K, (y - 0.20) * _K) for x, y in _V9]


def _shrink(pts, k=0.86):
    cx = sum(x for x, _ in pts) / len(pts)
    cy = sum(y for _, y in pts) / len(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def _d(pts):
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + ' Z'


# both faces come from one shrunk outline, so they meet down the middle with no dark seam between them
_IN = _shrink(_P)
_LEFT = [_IN[0], _IN[3], _IN[4], _IN[5]]
_RIGHT = [_IN[0], _IN[1], _IN[2], _IN[3]]
CHEVRON = ('                    <Grid Width="36" Height="29.5" HorizontalAlignment="Center" VerticalAlignment="Center">\n'
           f'                        <Path Data="{_d(_P)}" Fill="#C0000000"/>\n'          # silhouette = the edge
           f'                        <Path Data="{_d(_LEFT)}" Fill="#FFB466FF"/>\n'
           f'                        <Path Data="{_d(_RIGHT)}" Fill="#FF9B30FF"/>\n'
           '                    </Grid>\n')
SMALL = 1.06                       # 11-25: the size of the non-friend chevrons on screen (measured off the 11-25 screenshot: ours was ~half)
SMALL_CHEVRON = ('                    <Grid HorizontalAlignment="Center" VerticalAlignment="Center">\n'
                 f'                        <Grid.LayoutTransform><ScaleTransform ScaleX="{SMALL}" ScaleY="{SMALL}"/></Grid.LayoutTransform>\n'
                 + ''.join('    ' + ln + '\n' for ln in CHEVRON.splitlines())
                 + '                    </Grid>\n')
VEH_HIDDEN = '<ColourPrimary r="255" g="255" b="255" a="0" /> <!-- v4.9zb: see-through, the HUD draws my arrow -->'
VEH_SHOWN = '<ColourPrimary r="255" g="255" b="255" a="255" /> <!-- vibeLiNK marker: Vanilla, the game draws my arrow -->'
LIGHTS = ('<Grid.Style><Style TargetType="Grid"><Setter Property="Visibility" Value="Collapsed"/><Style.Triggers>'
          '<DataTrigger Binding="{Binding (local:BindingProxy.C), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}" Value="True">'
          '<Setter Property="Visibility" Value="Visible"/></DataTrigger></Style.Triggers></Style></Grid.Style>')
DX, DY = 2, 14
BEAMS = [[(4.6, 1.6), (8.2, 1.6), (10.4, -13), (1.4, -13)], [(13.8, 1.6), (17.4, 1.6), (20.6, -13), (11.6, -13)]]


def _poly(pts, fill, ind):
    d = 'M' + ' L'.join(f'{x + DX:g},{y + DY:g}' for x, y in pts) + ' Z'
    return f'{ind}<Path Data="{d}" Fill="{fill}"/>\n'


def _rect(x, y, w, h, r, fill, ind):
    return (f'{ind}<Rectangle HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{x + DX:g},{y + DY:g},0,0" '
            f'Width="{w:g}" Height="{h:g}" RadiusX="{r:g}" RadiusY="{r:g}" Fill="{fill}"/>\n')


def car_grid(beams):
    """beams: None, 'always' or 'lights'."""
    ind = ' ' * 24
    out = '                    <Grid Width="26" Height="68" HorizontalAlignment="Center" VerticalAlignment="Center">\n'
    if beams:
        out += f'{ind}<Grid>' + (LIGHTS if beams == 'lights' else '') + '\n'
        out += ''.join(_poly(b, '#38FFF4C8', ind + '    ') for b in BEAMS)
        out += f'{ind}</Grid>\n'
    for s in car.SHAPES[:4]:
        out += _rect(*s[1:7], ind)
    cx, cy = 11, 20
    out += _poly([(cx + (x - cx) * 1.075, cy + (y - cy) * 1.04) for x, y in car.BODY], car.EDGE, ind)
    for s in car.SHAPES[4:]:
        out += _rect(*s[1:7], ind) if s[0] == 'rect' else _poly(s[1], s[2], ind)
    return out + '                    </Grid>\n'


def chevron_faces(text, faces):
    for old, new in zip(PURPLE_FACES, faces):
        text = text.replace(old, new)
    return text


def radar_marker(text, pick):
    if 'VCCC_Converter_RadarSelf_Mark' not in text:
        return text
    faces = AMBER_FACES if pick == 'Amber chevron' else PURPLE_FACES

    def recolor(match):
        shape = match.group(2)
        for purple, amber, color in zip(PURPLE_FACES, AMBER_FACES, faces):
            if shape.count(purple) + shape.count(amber) != 1:
                raise SystemExit('expected one of each player chevron face in the radar')
            shape = shape.replace(purple, color).replace(amber, color)
        return match.group(1) + shape + match.group(3)

    updated, count = RADAR_MARK.subn(recolor, text)
    if count != 1:
        raise SystemExit(f'expected one player chevron in the radar, found {count}')
    return updated


def block(pick):
    vis = ' Visibility="Collapsed"' if pick == 'Vanilla' else ''
    body = {'Vanilla': ROUND_GLOW + CHEVRON, 'Chevron': SMALL_CHEVRON,
            'Amber chevron': AMBER_CHEVRON_GLOW + chevron_faces(SMALL_CHEVRON, AMBER_FACES), 'Car': car_grid(None),
            'Car glow': UNDERGLOW + car_grid('always'), 'Car day/night': UNDERGLOW + car_grid('lights')}[pick]
    return HEAD + GRID.format(vis=vis, tag=TAG, pick=pick) + body + '                </Grid>\n\n'


def span(t):
    a = t.find(HEAD)
    if a < 0 or t.count(HEAD) != 1:
        raise SystemExit('marker block not found once')
    b = t.index(STACK, a)
    c = t.find('<!-- vibeLiNK compass (experimental)', a, b)   # the compass strip sits between the marker and the stack: never part of the marker
    if c >= 0:
        b = c
    return a, t.rindex('\n', 0, b) + 1


def current(t):
    a, b = span(t)
    m = re.search(TAG + r': ([^>]*?) -->', t[a:b])
    return m.group(1) if m else 'legacy'


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        hud_raw, veh_raw = f.read(mv.HUD), f.read(mv.VEH)
        radar_raw = f.read(RADAR) if RADAR in f.namelist() else None
    t = hud_raw.decode('utf-8-sig').replace('\r\n', '\n')
    now = current(t)
    if '--show' in sys.argv:
        print(f'marker: {now}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit('pick one of: ' + ', '.join(PICKS))
    v = veh_raw.decode('utf-8-sig')
    want_v = VEH_SHOWN if pick == 'Vanilla' else VEH_HIDDEN
    other_v = VEH_HIDDEN if pick == 'Vanilla' else VEH_SHOWN
    a0, b0 = span(t)
    entries = {}
    if radar_raw is not None:
        radar = radar_raw.decode('utf-8-sig')
        updated = radar_marker(radar, pick)
        if updated != radar:
            bom = b'\xef\xbb\xbf' if radar_raw.startswith(b'\xef\xbb\xbf') else b''
            entries[RADAR] = bom + updated.encode('utf-8')
    if now != pick or t[a0:b0] != block(pick):   # a redrawn shape counts as a change too
        a, b = span(t)
        t = t[:a] + block(pick) + t[b:]
        hbom = hud_raw.startswith(b'\xef\xbb\xbf')
        nl = '\r\n' if b'\r\n' in hud_raw else '\n'
        entries[mv.HUD] = (b'\xef\xbb\xbf' if hbom else b'') + t.replace('\n', nl).encode('utf-8')
    if want_v not in v:
        if v.count(other_v) != 1:
            raise SystemExit('the game arrow line not found once in the player file (not a v4.9zb player file?)')
        v = v.replace(other_v, want_v)
        vbom = veh_raw.startswith(b'\xef\xbb\xbf')
        entries[mv.VEH] = (b'\xef\xbb\xbf' if vbom else b'') + v.encode('utf-8')
    if entries:
        mv.repack(zpath, zpath, entries)
        print(f'marker {now} -> {pick}')
    else:
        print(f'marker already {pick}')


if __name__ == '__main__':
    main()
