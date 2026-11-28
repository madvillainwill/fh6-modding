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
from make_navi_alignment import (
    COMBINED_MARK, COMPACT_KEY_MARK, GPS_SWEEP_MARK, SIGNAL_BARS_MARK,
    SNAPSHOT_ROWS, SNAPSHOT_TITLE_MARK, STATIC_SAT_MARK, STATUS_CYCLE_MARK, TIGHT_COMMS_MARK, combine_status_rows,
    current_row_width, polish_comms_indicators, reference_rows, replace_gps_satellite,
    set_width, snapshot_wordmark, status_controls, steady_gps_satellite, tighten_comms, uniform_signal_bars,
)  # noqa: E402
from set_minimap_marker import CHEVRON, RADAR, chevron_faces  # noqa: E402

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
GLASS = {'solid': ('D8', 'A6', 'F2'), 'half': ('80', '80', 'CC'), 'clear': ('4D', '4D', '99'), 'smoke': ('73', '73', 'B8')}   # fixed, (old day), night
CLEAR = '00'   # map mode Light, and Auto by day: no glass
STACK = {'full': 0, 'clean': 0, 'bare': 25}   # navi v13: COMMS is the ForzaLink button again, its own row hidden everywhere; bare drops GPS too   # how far LINK & co move up (navi-stack units; boxes are 25 apart)
NOTE = 'UI/Scenes/Anthem/A_NotificationLayer.xaml'
RACE_PROGRESS = 'Controls/HUDRaceProgressControl.xaml'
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
    (r'(<Decorator x:Name="BottomButtons" Width="728" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,)(\d+)(,0,0")', lambda p: 49 + stack_offset(p)),
    (r'(<Grid x:Name="VCCC_Options" Width="[\d.]+" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,)(\d+)(,0,0")', lambda p: 74 + stack_offset(p)),
    (r'(<Grid x:Name="VCCC_History" Width="300" Height="100" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="[-\d.]+,)([\d.]+)(,0,0")', lambda p: chat_top(p)),
    (r'(<Grid x:Name="VCCC_History" Width="300" Height="100" HorizontalAlignment="Left" VerticalAlignment="Top" Margin=")([-\d.]+)(,)', lambda p: 7),   # same left edge as the FORZALINK rows in every layout
    (r'(<ScaleTransform ScaleX="1\.25" ScaleY="1\.25"/>\s*<TranslateTransform X=")([-\d.]+)(" Y="-1\.5")',
     lambda p: -1.75 + convoy_column_shift(p) / HOST_SCALE),
    (r'(<Setter Property="Margin" Value="14,)(\d+)(,0,0"/> <!-- navi v4.0: under LINK -->)', lambda p: 79 + stack_offset(p)),
    (r'(<Decorator x:Name="VCCC_LinkComet" ClipToBounds="True" HorizontalAlignment="Left" VerticalAlignment="Top" Width="[\d.]+" Height="4" Margin="7,)(\d+)(,0,0")', lambda p: 70 + stack_offset(p)),   # comet on FORZALINK//'s bottom edge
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
# The notification is anchored above the map, independent of the number of convoy rows.
FPS = re.compile(r'(<Viewbox HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")(-?[\d.]+,0,0,-?[\d.]+)(" MaxWidth="150")')
TOAST = re.compile(r'(<!-- vibeLiNK toast:[^\n]*\n\s*<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width=")'
                   r'[\d.]+(" Margin="0,0,0,[\d.]+">)'
                   r'(?:<Grid\.RenderTransform><TranslateTransform X="[-\d.]+" Y="[-\d.]+"/></Grid\.RenderTransform> <!-- vibeLiNK layout -->)?')
TOAST_CONTROL = re.compile(r'(<local:NotificationPopupControl\b[^>]+MaxWidth=")[\d.]+(")')
TOAST_SCALE = 0.88
ROW_SCREEN_SCALE = 1.5625
BASE_ROW_WIDTH = 126
CONVOY_COMPACT_INSET = 16
CONVOY_COUNT_GUTTER = 25  # one horizontal 12/12 plus a small gap to the names
TOAST_SHADOW = re.compile(r'(<local:NotificationPopupControl\.Effect><DropShadowEffect ShadowDepth="0" )'
                          r'BlurRadius="(?:16|9)" Color="#(?:59|24)9B30FF"')


def convoy_column_shift(p):
    # The original stack starts 8.75 HUD units inside the map frame.
    return p.get('row_inset', 8.75) - 8.75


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
    return p.get('frame_left', side) - LEFT_EXTRA, bottom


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
            'toast': (round(left - 7, 3), round(-(top - 844), 3)),
            'ring': (left + w - RING_IN - RING_D + ring(p)[0], top - RING_TOP - RING_D + ring(p)[1])}   # radar: map's top-right


def stack_offset(p):
    return (25 if p.get('separate_signal') and not p.get('combined_status') else 0) - STACK[p['chrome']]


def toggles(t, p):
    hide = set(HIDE[p['chrome']])   # the compass strip is its own setting now (tools/set_minimap_compass.py)
    if p.get('separate_signal'):
        hide.discard('line')
        if p.get('combined_status'):
            hide.add('sat')
        else:
            hide.discard('comms')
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
    if STATUS_CYCLE_MARK in t:
        t = status_controls(t, reverse=True)
    if SNAPSHOT_TITLE_MARK in t:
        t = snapshot_wordmark(t, reverse=True)
    if GPS_SWEEP_MARK in t:
        t = replace_gps_satellite(t, reverse=True)
    if SIGNAL_BARS_MARK in t:
        t = uniform_signal_bars(t, reverse=True)
    if TIGHT_COMMS_MARK in t:
        t = tighten_comms(t, reverse=True)
    if STATIC_SAT_MARK in t:
        t = steady_gps_satellite(t, reverse=True)
    if COMPACT_KEY_MARK in t:
        t = polish_comms_indicators(t, reverse=True)
    if COMBINED_MARK in t:
        t = combine_status_rows(t, reverse=True)
    if SNAPSHOT_ROWS in t:
        t = reference_rows(t, current_row_width(t), reverse=True)
    if p.get('row_width') or 'Text="GPS: SYNC"' in t:
        t = set_width(t, p.get('row_width'))
    if p.get('separate_signal'):
        t = reference_rows(t, p['row_width'])
    if p.get('combined_status'):
        t = tighten_comms(polish_comms_indicators(combine_status_rows(t)))
        t = status_controls(snapshot_wordmark(uniform_signal_bars(replace_gps_satellite(t))))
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
    dx += convoy_column_shift(p)
    row_width = p.get('row_width', BASE_ROW_WIDTH)
    width = 212.625 + (row_width - BASE_ROW_WIDTH) * ROW_SCREEN_SCALE if p.get('combined_status') else 212.625
    control_width = round(row_width * ROW_SCREEN_SCALE / TOAST_SCALE, 3) if p.get('combined_status') else 223.722
    tail = (f'<Grid.RenderTransform><TranslateTransform X="{fmt(dx)}" Y="{fmt(dy)}"/></Grid.RenderTransform> <!-- vibeLiNK layout -->'
            if (dx, dy) != (0, 0) else '')
    t = t[:m.start()] + m.group(1) + fmt(width) + m.group(2) + tail + t[m.end():]
    t = TOAST_CONTROL.sub(lambda match: match[1] + fmt(control_width) + match[2], t, count=1)
    shadow = 'BlurRadius="9" Color="#249B30FF"' if p.get('combined_status') else 'BlurRadius="16" Color="#599B30FF"'
    return TOAST_SHADOW.sub(lambda match: match[1] + shadow, t, count=1)


def read_text(raw):
    return raw.decode('utf-8-sig').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n'), raw.startswith(b'\xef\xbb\xbf')


def race_timer(raw, preset):
    # Timed events use their own template. Leave the circuit and points headers alone.
    template = rb'<ControlTemplate x:Key="A_ControlTemplate_ContentControl_TimedEvent" TargetType="ContentControl">\s*'
    panel = rb'<StackPanel Orientation="Horizontal"'
    pattern = rb'(' + template + panel + rb')(?: Margin="[\d.,]+")?(?= RenderTransform="\{StaticResource A_SkewTransform_HUD_Italics\}")'
    margin = b''
    if preset.get('combined_status'):
        left, top = geometry(preset)['fps']
        # The race content presenter starts one unit left and its parent one unit down.
        margin = f' Margin="{fmt(left + 1)},{fmt(top - 1)},0,0"'.encode()
    result, count = re.subn(pattern, lambda m: m[1] + margin, raw)
    if count != 1:
        raise ValueError('timed race header not found once')
    return result


def current(t, n, all_presets):
    for name, p in all_presets.items():
        try:
            if hud(t, p) == t and note(n, p) == n:
                return name
        except SystemExit:
            return None
    return None



# Preserve the existing group filters and tint only their marker artwork.
PLAYER_PALETTE = {
    mv.VEH: {'vccc_chev_mint': ((170, 174, 180), (120, 255, 200)),
             'vccc_chev_violet': ((95, 246, 255), (95, 246, 255))},
    'MapProfiles/MapIncludes/MapIncludeMainVehicles.xml': {
        'vccc_pm_mint': ((170, 174, 180), (120, 255, 200)),
        'vccc_pm_violet': ((95, 246, 255), (95, 246, 255)),
    },
}
PALETTE_MARK = '<!-- build 577 player palette -->'


def player_palette(text, keys, use_reference):
    if not use_reference and PALETTE_MARK not in text:
        return text
    for key, options in keys.items():
        rgb = ' '.join(f'{name}="{color}"' for name, color in zip('rgb', options[use_reference]))
        pattern = rf'(<Resource Key="{key}" )r="\d+" g="\d+" b="\d+"( a="255" />)( {re.escape(PALETTE_MARK)})?'
        text, count = re.subn(pattern, lambda match: match.group(1) + rgb + match.group(2)
                              + (' ' + PALETTE_MARK if use_reference else ''), text)
        if count != 1:
            raise SystemExit(f'player palette resource missing or duplicated: {key}')
    return text


PAUSE_PLAYER = ('<ColourPrimary r="155" g="48" b="255" a="255" /><ColourSecondary r="155" g="48" b="255" a="255" />'
                ' <!-- you: purple (vibeLiNK map v15) -->')
PAUSE_AMBER = ('<ColourPrimary r="255" g="170" b="48" a="255" /><ColourSecondary r="255" g="170" b="48" a="255" />'
               ' <!-- VML amber local map chevron -->')


def main_map_player(text, classic):
    text = text.replace(PAUSE_AMBER, PAUSE_PLAYER)
    if classic and text.count(PAUSE_PLAYER) == 2:
        return text.replace(PAUSE_PLAYER, PAUSE_AMBER)
    return text


RADAR_CONTACTS = '<!-- VML radar contact chevrons -->'
RADAR_CONTACTS_END = '<!-- /VML radar contact chevrons -->'


def radar_contacts(text, classic):
    if 'VCCC_Converter_RadarSelf_Image' not in text:
        return text
    if classic == (RADAR_CONTACTS in text):
        return text

    def mapper(key, default, friendly, traffic=None):
        def entry(kind, value):
            return f'<MappingConverterEntry Key="{{x:Static ProximityCarTypeEnum.{kind}}}" Value="{value}"/>'
        return (f'<MappingConverter x:Key="{key}" CheckEnumKey="ProximityCarTypeEnum" Default="{default}">'
                + entry('Friendly', friendly) + (entry('Traffic', traffic) if traffic else '') + '</MappingConverter>')

    lit_key, shade_key = 'VML_RadarContactLight', 'VML_RadarContactShade'
    resources = (RADAR_CONTACTS + mapper(lit_key, '#FFD2DBE0', '#FF9AFAFF', '#FFB6BFC7')
                 + mapper(shade_key, '#FF8F99A2', '#FF5FF6FF', '#FF808B95') + RADAR_CONTACTS_END)
    anchor = '</UserControl.Resources>'
    if classic:
        text = text.replace(anchor, resources + anchor, 1)
    else:
        text = text.replace(resources, '', 1)
    shape = chevron_faces(CHEVRON, tuple(
        f'{{Binding ProximityCarType, Converter={{StaticResource {key}}}}}' for key in (lit_key, shade_key)
    ))
    visibility = 'Visibility="{Binding ProximityCarType, Converter={StaticResource VCCC_Converter_RadarSelf_Image}}"'
    chevron = (RADAR_CONTACTS + f'<Viewbox Stretch="Uniform" Opacity="{{Binding CarOpacity}}" {visibility}>'
               + shape + '</Viewbox>' + RADAR_CONTACTS_END)
    stock_image = re.compile(r'(<local:FZMaterial x:Name="Image_rectangle_player"\b[^>]*?)(\s*/>)', re.S)
    if classic:
        return stock_image.sub(lambda m: m[1].replace(visibility, 'Visibility="Collapsed"') + m[2] + chevron, text, count=1)
    text = text.replace(chevron, '', 1)
    return stock_image.sub(lambda m: m[1].replace('Visibility="Collapsed"', visibility) + m[2], text, count=1)


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    allp = presets()
    if '--list' in sys.argv:
        print('\n'.join(allp))
        return
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        t, nl, bom = read_text(f.read(mv.HUD))
        timer_raw = f.read(RACE_PROGRESS)
        player_files = {name: f.read(name) for name in PLAYER_PALETTE if name in f.namelist()}
        radar_raw = f.read(RADAR) if RADAR in f.namelist() else None
    npath = os.path.join(os.path.dirname(os.path.abspath(zpath)), *NOTE.split('/'))
    n, nnl, nbom = read_text(open(npath, 'rb').read())
    if '--show' in sys.argv:
        print(f'layout: {current(t, n, allp) or "custom (matches no preset)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in allp:
        raise SystemExit('pick one of: ' + ', '.join(allp))
    t2, n2 = hud(t, allp[pick]), note(n, allp[pick])
    entries = {}
    timer = race_timer(timer_raw, allp[pick])
    if timer != timer_raw:
        entries[RACE_PROGRESS] = timer
    if t2 != t:
        entries[mv.HUD] = (b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8')
    for name, raw in player_files.items():
        old = raw.decode('utf-8-sig')
        new = player_palette(old, PLAYER_PALETTE[name], bool(allp[pick].get('reference_palette')))
        if name.endswith('/MapIncludeMainVehicles.xml'):
            new = main_map_player(new, bool(allp[pick].get('combined_status')))
        if old != new:
            entries[name] = (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + new.encode('utf-8')
    if radar_raw is not None:
        radar = radar_raw.decode('utf-8-sig')
        updated = radar_contacts(radar, bool(allp[pick].get('combined_status')))
        if radar != updated:
            entries[RADAR] = (b'\xef\xbb\xbf' if radar_raw.startswith(b'\xef\xbb\xbf') else b'') + updated.encode('utf-8')
    if not entries and n2 == n:
        print(f'layout already {pick}')
        return
    if n2 != n:
        open(npath, 'wb').write((b'\xef\xbb\xbf' if nbom else b'') + n2.replace('\n', nnl).encode('utf-8'))
    if entries:
        mv.repack(zpath, zpath, entries)
    print(f'layout -> {pick}')


if __name__ == '__main__':
    main()
