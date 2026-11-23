"""Map at night (the installer's opt-in switch), baked into a minimap UI.zip.

  On   the dark glass under the map follows your headlights: lighter and more see-through by day (65%), darker and more
       solid while your lights are on (95%, night and bad weather). It reads the speedo's AreHeadlightsOn, which the
       theme's HUD page hands the minimap in BindingProxy.C (same signal as the car's headlight beams).
  Off  the glass stays at its one fixed strength (85%), day and night.

Only the glass behind the map changes; the faint map picture itself is set in map data, which the HUD can't change on
the fly. If the lights signal never arrives, On behaves like a slightly lighter Off.

python -I tools/set_minimap_night.py <zip> on|off        (--show prints the current state)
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

ON_ANY = re.compile(re.escape(ON).replace('A6', '[0-9A-F]{2}', 1).replace('F2', '[0-9A-F]{2}', 1))
OFF_ANY = re.compile(re.escape(OFF).replace('D8', '[0-9A-F]{2}', 1))


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(mv.HUD)
    t = raw.decode('utf-8-sig')
    # the glass alpha may have been changed by the layout pick (tools/set_minimap_layout.py), so match any alpha
    m_on, m_off = list(ON_ANY.finditer(t)), list(OFF_ANY.finditer(t))
    now = 'on' if len(m_on) == 1 and not m_off else ('off' if len(m_off) == 1 and not m_on else 'unknown')
    if '--show' in sys.argv:
        print(f'night map: {now}')
        return
    pick = (args[1] if len(args) > 1 else '').lower()
    if pick not in ('on', 'off'):
        raise SystemExit('pick on or off')
    if now == pick:
        print(f'night map already {pick}')
        return
    if now == 'unknown':
        raise SystemExit('map glass line not found once')
    m = (m_on if now == 'on' else m_off)[0]
    t = t[:m.start()] + (ON if pick == 'on' else OFF) + t[m.end():]   # the layout bake that runs next sets its alpha
    bom = raw.startswith(b'\xef\xbb\xbf')
    mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')})
    print(f'night map {now} -> {pick}')


if __name__ == '__main__':
    main()
