"""Map mode (the installer's Dark mode / Light mode / Auto pick), baked into a minimap UI.zip.

  dark   our night look: the dark glass behind the map all the time (95% with the Standard layout).
  light  no glass at all, like the game's own minimap; the frame, boxes and text stay.
  auto   no glass by day, the dark glass while your headlights are on (night, bad weather). It reads the speedo's
         AreHeadlightsOn, which the theme's HUD page hands the minimap in BindingProxy.C (same signal as the car's
         headlight beams). If that signal never arrives, auto stays clear.
  off    the committed state: one fixed strength (85%). Not offered in the installer.

The strengths come from the layout pick (tools/set_minimap_layout.py GLASS / CLEAR); that bake runs after this one and
writes them. dark and light are the fixed line plus a marker comment the layout bake reads. Only the glass behind the map
changes; the faint map picture itself is set in map data, which the HUD can't change on the fly.

python -I tools/set_minimap_night.py <zip> auto|dark|light|off        ('on' = auto; --show prints the current state)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

OFF = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#D8050508"/> <!-- VCCC 41: dark glass under the map -->'
ON = ('<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}"> <!-- vibeLiNK night: dark glass under the map, 65% by day, 95% with your lights on -->'
      '<local:FZMaterial.Style><Style TargetType="{x:Type local:FZMaterial}"><Setter Property="Color" Value="#A6050508"/><Style.Triggers>'
      '<DataTrigger Binding="{Binding (local:BindingProxy.C), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}" Value="True">'
      '<Setter Property="Color" Value="#F2050508"/></DataTrigger></Style.Triggers></Style></local:FZMaterial.Style></local:FZMaterial>')
MARK = ' <!-- vibeLiNK night: {} mode -->'   # after the fixed line: the layout bake gives it the night / day strength
FORMS = {
    'off': OFF,
    'dark': OFF.replace('#D8', '#F2', 1) + MARK.format('dark'),
    'light': OFF.replace('#D8', '#A6', 1) + MARK.format('light'),
    'auto': ON,
}

ON_ANY = re.compile(re.escape(ON).replace('A6', '[0-9A-F]{2}', 1).replace('F2', '[0-9A-F]{2}', 1))
FIXED_ANY = re.compile(re.escape(OFF).replace('D8', '[0-9A-F]{2}', 1) + r'(?: <!-- vibeLiNK night: (dark|light) mode -->)?')


def state(t):
    """(mode, match) for the one glass line, or ('unknown', None)."""
    m_on, m_fix = list(ON_ANY.finditer(t)), list(FIXED_ANY.finditer(t))
    if len(m_on) == 1 and not m_fix:
        return 'auto', m_on[0]
    if len(m_fix) == 1 and not m_on:
        return (m_fix[0].group(1) or 'off'), m_fix[0]
    return 'unknown', None


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(mv.HUD)
    t = raw.decode('utf-8-sig')
    # the glass alpha may have been changed by the layout pick (tools/set_minimap_layout.py), so match any alpha
    now, m = state(t)
    if '--show' in sys.argv:
        print(f'night map: {now}')
        return
    pick = (args[1] if len(args) > 1 else '').lower()
    pick = {'on': 'auto'}.get(pick, pick)
    if pick not in FORMS:
        raise SystemExit('pick auto, dark, light or off')
    if now == pick:
        print(f'map mode already {pick}')
        return
    if now == 'unknown':
        raise SystemExit('map glass line not found once')
    t = t[:m.start()] + FORMS[pick] + t[m.end():]   # the layout bake that runs next sets its alpha
    bom = raw.startswith(b'\xef\xbb\xbf')
    mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')})
    print(f'map mode {now} -> {pick}')


if __name__ == '__main__':
    main()
