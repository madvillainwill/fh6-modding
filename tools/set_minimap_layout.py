"""Minimap layout presets, per PC (the installer's "Layout" pick), baked into a minimap UI.zip and its loose
notification layer. The theme half (radar, convoy list, speedo) is tools/set_theme_layout.py, same presets.

A preset is a small JSON file in tools/layouts/ (the file name is the name in the dropdown):

  {"order": 20, "chrome": "clean", "height": 660, "pad": "game", "glass": "half", "experimental": false,
   "tip": "English hover text"}

  chrome  full   title line (its comet lives under FORZALINK// now; no sparks, COMMS row or satellite)
          clean  no sparks / title line + comet / brackets; 1-unit frame
          bare   clean, and the GPS box goes too: LINK sits right under the tag
  height  map height before the theme's 1.25x (660 = half the HUD at 66%; 720 has run in game before). The car marker
          and the idle screen's scanlines follow it; the width stays 460.
  pad     game   the gaps you've got now: 7 at the side, 19 at the bottom (map edge; the frame sits 2.5 / 1 outside it)
          even   two grid lines (24 units) at the side and the bottom
          tight  one grid line (12 units) at the side and the bottom
          The speedo gets the same gaps in its corner (theme side).
  ring    optional [right, up] nudge of the radar ring and its N inside the map, HUD units (default [0, 0])
  glass   solid  dark glass 95% (committed fixed state 85%)
          half   80% (50%)
          clear  60% (30%)
          Map mode (tools/set_minimap_night.py): Dark = this dark glass all the time, Light = no glass, Auto = no glass by
          day and the dark glass while your headlights are on.

Everything is set to absolute values worked out from the preset, so picks switch any way round, and Standard gives
back the committed file byte for byte. Only kinds of change already seen working in game: hiding pieces, margins,
sizes, a translate, a frame value and the glass colour. Runs after the night switch (it resets the glass alpha).

python -I tools/set_minimap_layout.py <zip> <preset>         (--show prints the current preset, --list the presets)
"""
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.environ.get('VML_LAYOUTS') or os.path.join(HERE, 'layouts')   # VML_LAYOUTS: try presets from elsewhere
DEFAULT = 'Standard'
HID = ' Visibility="Collapsed"'
LEFT_EXTRA = 0.0           # the HUD's left edge is the screen's left edge (measured 2026-11-23; the 17.4 was a page-box thing)
HOST_SCALE = 1.25          # the theme draws the whole minimap block 1.25x from the bottom-left
BASE_W, BASE_H = 460, 660  # the committed map size
MARKER_TOP = 398           # marker grid top at 660 (glow centre 426 = the vanilla car spot, 0.65 of the height)
CAR_AT = 0.65              # PositionInViewportY -0.3: the car sits 65% down the map
RADAR_SCALE = 1.3          # the theme draws the radar this big (navi v8: was 1.08)
RING_D = round(186 * RADAR_SCALE, 3)   # the radar ring's size on screen
RING_IN = 4.0              # ring tucked into the map's top-right corner (navi v8)
RING_TOP = 4.0             # ...4 under the map's top edge (navi v8)
RADAR_CODE = (round(342 * RADAR_SCALE + 7.2, 3), round(-10 * RADAR_SCALE, 3))   # +7.2: the 11-25 capture had the ring 7 px left of its spot   # the game shifts the ring this far from its dock (342 / -10 per unit of radar scale, measured)
PADS = {'game': (9.0, 21.0), 'even': (24.0, 24.0), 'tight': (12.0, 12.0)}   # map edge to screen edge, side / bottom; game = 2 up and 2 over the game's own spot (11-25: room for the FPS line)
GLASS = {'solid': ('D8', 'A6', 'F2'), 'half': ('80', '80', 'CC'), 'clear': ('4D', '4D', '99')}   # fixed, (old day), night
CLEAR = '00'   # map mode Light, and Auto by day: no glass
STACK = {'full': 0, 'clean': 0, 'bare': 25}   # navi v13: COMMS is the ForzaLink button again, its own row hidden everywhere; bare drops GPS too   # how far LINK & co move up (navi-stack units; boxes are 25 apart)
NOTE = 'UI/Scenes/Anthem/A_NotificationLayer.xaml'
FRAME_COLOUR = 'FF000000'   # the map's edge: one thin black line, like the boxes (navi v8), in every layout

# show/hide pieces: (shown, hidden) snippets, each in the file exactly once in one form or the other
TOGGLES = {
    'comms': ('<Grid x:Name="VCCC_Comms" HorizontalAlignment', '<Grid x:Name="VCCC_Comms"' + HID + ' HorizontalAlignment'),
    'gps': ('<Grid x:Name="VCCC_Status" HorizontalAlignment', '<Grid x:Name="VCCC_Status"' + HID + ' HorizontalAlignment'),
    'sat': ('<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"> <!-- sat frames',
            '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"' + HID + '> <!-- sat frames'),
    'sparks': ('<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom"> <!-- navi v4.5: unclipped again',
               '<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom"' + HID + '> <!-- navi v4.5: unclipped again'),
    'streak': ('<Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="7" Margin="0,0,0,-4.5" IsHitTestVisible="False">',
               '<Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="7" Margin="0,0,0,-4.5" IsHitTestVisible="False"' + HID + '>'),
    'brackets': ('<Grid IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4">', '<Grid IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4"' + HID + '>'),
    'line': ('<Grid VerticalAlignment="Bottom" Height="1" Margin="0,0,0,-1.5" IsHitTestVisible="False">',
             '<Grid VerticalAlignment="Bottom" Height="1" Margin="0,0,0,-1.5" IsHitTestVisible="False"' + HID + '>'),   # navi v7 title line
}
HIDE = {'full': {'brackets', 'comms', 'sparks', 'streak'},   # navi v13: the COMMS row hidden again (the button reads COMMS)   # navi v8: satellite back   # no sparks; the title's comet moved under FORZALINK// (navi v7c)
        'clean': {'comms', 'sat', 'sparks', 'streak', 'brackets', 'line'}, 'bare': {'comms', 'gps', 'sat', 'sparks', 'streak', 'brackets', 'line'}}

# numbers: (regex with the number in group 2, value function of the preset)
FRAME = ('x:Key="VCCC_Preset_MapFrame"\n                BasedOn="{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}"\n'
         '                CornerRadius="0,0,0,0"\n                Thickness="')
NUMS = [
    (r'(<Decorator x:Name="BottomButtons" Width="728" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,)(\d+)(,0,0")', lambda p: 49 - STACK[p['chrome']]),
    (r'(<Grid x:Name="VCCC_Options" Width="126" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,)(\d+)(,0,0")', lambda p: 74 - STACK[p['chrome']]),
    (r'(<Grid x:Name="VCCC_History" Width="300" Height="100" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,)([\d.]+)(,0,0")', lambda p: chat_top(p)),
    (r'(<Setter Property="Margin" Value="14,)(\d+)(,0,0"/> <!-- navi v4.0: under LINK -->)', lambda p: 79 - STACK[p['chrome']]),
    (r'(<Decorator x:Name="VCCC_LinkComet" ClipToBounds="True" HorizontalAlignment="Left" VerticalAlignment="Top" Width="126" Height="4" Margin="7,)(\d+)(,0,0")', lambda p: 70 - STACK[p['chrome']]),   # comet on FORZALINK//'s bottom edge
    ('(' + re.escape(FRAME) + r')([\d.]+)("/>)', lambda p: 1),
    (r'(<local:FZMaterial Preset="\{StaticResource VCCC_Preset_MapFrame\}" Color="#)([0-9A-F]{8}" Margin="-[\d.]+)("/> <!-- VCCC 27)',
     lambda p: f'{FRAME_COLOUR}" Margin="-1'),
    (r'(<local:FZMaterial Preset="\{StaticResource VCCC_Preset_MapFrame\}" Color="#FFE8EBEF" Margin="-)([\d.]+)("/>)', lambda p: 1),
    (r'(<System:Double x:Key="A_Double_Map_Width">)([\d.]+)(</System:Double>)', lambda p: BASE_W),
    (r'(<System:Double x:Key="A_Double_Map_Height">)([\d.]+)(</System:Double>)', lambda p: p['height']),
    (r'(HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,)([\d.]+)(,0,0" Width="56" Height="56" IsHitTestVisible="False"> <!-- vibeLiNK marker)',
     lambda p: MARKER_TOP + CAR_AT * (p['height'] - BASE_H)),
    (r'(<Grid Width="[\d.]+" Height="[\d.]+" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")(-?[\d.]+,0,0,-?[\d.]+)'
     r'(" IsHitTestVisible="False" ZPanel.ZIndex="7"> <!-- v4.9l: N orbit)',
     lambda p: '{},0,0,{}'.format(*(fmt(v) for v in north(p)))),
    (r'(x:Name="UserControl"\n    HorizontalAlignment="Left"\n    VerticalAlignment="Bottom"\n    Margin=")(-?[\d.]+,0,0,-?[\d.]+)(")',
     lambda p: f'{fmt(root(p)[0])},0,0,{fmt(root(p)[1])}'),
]
# idle screen scanlines every 6 units from 3: the ones past the committed height are ours, tagged
SCAN = '                            <local:FZMaterial VerticalAlignment="Top" Height="1" Margin="0,{y},0,0" Color="#1AFFFFFF"/>'
SCAN_LAST = SCAN.format(y=657)
SCAN_TAG = ' <!-- vibeLiNK layout: taller map -->'
G_OFF = re.compile(r'(<local:FZMaterial Preset="\{StaticResource VCCC_Preset_Square\}" Color="#)([0-9A-F]{2})(050508"/> <!-- VCCC 41: dark glass under the map -->)'
                   r'( <!-- vibeLiNK night: (dark|light) mode -->)?')   # map mode Dark / Light (tools/set_minimap_night.py)
G_ON = re.compile(r'(<!-- vibeLiNK night: dark glass under the map[^>]*-->.*?<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>.*?'
                  r'<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>)', re.S)
# notification layer: FPS line on the tag row, toast at the map's top-right (its width/bottom are baked per screen by
# the installer, so the preset moves it with a translate on top of that)
FPS = re.compile(r'(<Viewbox HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")(-?[\d.]+,0,0,-?[\d.]+)(" MaxWidth="150")')
TOAST = re.compile(r'(<!-- vibeLiNK toast:[^\n]*\n\s*<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="[\d.]+" Margin="0,0,0,[\d.]+">)'
                   r'(<Grid\.RenderTransform><TranslateTransform X="[-\d.]+" Y="[-\d.]+"/></Grid\.RenderTransform> <!-- vibeLiNK layout -->)?')


def fmt(v):
    v = round(float(v), 3)
    return f'{v:g}'


def presets():
    out = {}
    for f in os.listdir(PRESETS):
        if f.endswith('.json'):
            p = json.load(open(os.path.join(PRESETS, f), encoding='utf-8'))
            p['name'] = f[:-5]
            out[p['name']] = p
    return dict(sorted(out.items(), key=lambda kv: (kv[1].get('order', 999), kv[0])))


def ring(p):
    """Optional nudge of the radar ring (and the N riding on it) inside the map, HUD units right / up."""
    r = p.get('ring') or [0, 0]
    return float(r[0]), float(r[1])


def root(p):
    """Map block margin (left, bottom) in HUD units for the preset's pad."""
    side, bottom = PADS[p['pad']]
    return side - LEFT_EXTRA, bottom


def north(p):
    """The N's orbit grid (map units, bottom-left of the map cell) sits on the ring: same offsets as it always had."""
    g = geometry(p)
    rx, ry = g['ring']
    return ((rx - g['map_left'] - 1.14) / HOST_SCALE, (ry - g['map_bottom'] - 4.3) / HOST_SCALE)


def chat_top(p):
    """Chat block top (stack units): the bottom card's glass sits 8.75 HUD above the map's bottom, the same padding as
    every other box (the glass is 1 stack unit = 1.5625 HUD inside its row, so the block ends 7.1875 HUD = 5.75 map up).
    The stack draws 1.25x from the map's top-left, nudged -1.5 up."""
    return (p['height'] - 5.75 + 1.5) / 1.25 - 100


def geometry(p):
    """Where things land, in HUD units from the screen's bottom-left (map) - shared with the theme half and the checks."""
    left, bottom = root(p)
    w, h = BASE_W * HOST_SCALE, p['height'] * HOST_SCALE
    top = bottom + h
    return {'map_left': left, 'map_bottom': bottom, 'map_w': w, 'map_h': h, 'map_top': top,
            'fps': (left, max(1.0, round(bottom / 2 - 5, 3))),   # in the strip under the map, bottom-left
            'toast': (round(left - 7, 3), round(-(top - 844), 3)),   # the convoy pop-up rides with the map top (it sits over the convoy list)
            'ring': (left + w - RING_IN - RING_D + ring(p)[0], top - RING_TOP - RING_D + ring(p)[1])}   # radar: map's top-right


def toggles(t, p):
    hide = set(HIDE[p['chrome']])   # the compass strip is its own setting now (tools/set_minimap_compass.py)
    for key, (shown, hidden) in TOGGLES.items():
        if t.count(shown) + t.count(hidden) != 1:
            raise SystemExit(f'layout spot "{key}" not found once (hand edited, or a step script moved it)')
        t = t.replace(shown, hidden) if key in hide else t.replace(hidden, shown)
    return t


def numbers(t, p):
    for pat, val in NUMS:
        rx = re.compile(pat)
        if len(rx.findall(t)) != 1:
            raise SystemExit(f'layout number not found once: {pat[:60]}')
        v = val(p)
        t = rx.sub(lambda m: m.group(1) + (v if isinstance(v, str) else fmt(v)) + m.group(3), t)
    return t


def scanlines(t, p):
    t = re.sub(r'\n[^\n]*' + re.escape(SCAN_TAG), '', t)   # take ours out first
    if SCAN_LAST not in t:
        raise SystemExit('idle screen scanlines not found')
    extra = ''.join('\n' + SCAN.format(y=y) + SCAN_TAG for y in range(663, int(p['height']), 6))
    return t.replace(SCAN_LAST, SCAN_LAST + extra, 1)


def glass(t, p):
    off, day, night = GLASS[p['glass']]
    # fixed glass: the committed strength, or the night / day one when the map mode is Dark / Light
    # map mode Light has no glass at all, and Auto is that same no-glass look by day (the day column is from before the
    # map modes and no longer used)
    t, n = G_OFF.subn(lambda m: m.group(1) + {None: off, 'dark': night, 'light': CLEAR}[m.group(5)] + m.group(3) + (m.group(4) or ''), t)
    if n == 0:
        t, n = G_ON.subn(rf'\g<1>{CLEAR}\g<3>{night}\g<5>', t)
    if n != 1:
        raise SystemExit(f'map glass: {n} found, expected 1')
    return t


def hud(t, p):
    return glass(scanlines(numbers(toggles(t, p), p), p), p)


def note(t, p):
    g = geometry(p)
    if len(FPS.findall(t)) != 1:
        raise SystemExit('FPS line not found once in the notification layer')
    t = FPS.sub(lambda m: m.group(1) + f'{fmt(g["fps"][0])},0,0,{fmt(g["fps"][1])}' + m.group(3), t)
    m = TOAST.search(t)
    if not m:
        raise SystemExit('toast line not found in the notification layer')
    dx, dy = g['toast']
    tail = (f'<Grid.RenderTransform><TranslateTransform X="{fmt(dx)}" Y="{fmt(dy)}"/></Grid.RenderTransform> <!-- vibeLiNK layout -->'
            if (dx, dy) != (0, 0) else '')
    return t[:m.start()] + m.group(1) + tail + t[m.end():]


def read_text(raw):
    return raw.decode('utf-8-sig').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n'), raw.startswith(b'\xef\xbb\xbf')


def current(t, n, all_presets):
    for name, p in all_presets.items():
        try:
            if hud(t, p) == t and note(n, p) == n:
                return name
        except SystemExit:
            return None
    return None


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    allp = presets()
    if '--list' in sys.argv:
        print('\n'.join(allp))
        return
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        t, nl, bom = read_text(f.read(mv.HUD))
    npath = os.path.join(os.path.dirname(os.path.abspath(zpath)), *NOTE.split('/'))
    n, nnl, nbom = read_text(open(npath, 'rb').read())
    if '--show' in sys.argv:
        print(f'layout: {current(t, n, allp) or "custom (matches no preset)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in allp:
        raise SystemExit('pick one of: ' + ', '.join(allp))
    t2, n2 = hud(t, allp[pick]), note(n, allp[pick])
    if t2 == t and n2 == n:
        print(f'layout already {pick}')
        return
    if n2 != n:
        open(npath, 'wb').write((b'\xef\xbb\xbf' if nbom else b'') + n2.replace('\n', nnl).encode('utf-8'))
    if t2 != t:
        mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8')})
    print(f'layout -> {pick}')


if __name__ == '__main__':
    main()
