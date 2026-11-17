"""Minimap build 43: build 42 with a closer zoom, the route distance in the top-left corner and a faux GPS boot line.

- Zoom: 700 at anything up to 75 mph (the close view for tandems), then out to 950 by ~125 mph (42 sat at
  950 -> 1150 from 18 mph, so the zoom barely showed). 42's standing view is
  now the furthest it zooms out. Closer means the faint map picture is stretched ~1.35x again at low speed; the vector
  roads stay sharp. Icon sizes go back to build 39's (no camera compensation needed at 700).
- Route distance ("4.7 M." + waypoint icon): top-left corner of the map instead of top centre, where it ran into
  the GPS chip. The game's dark cut-out behind it moves with it.
- GPS chip (top-right) runs a short device boot once the boot screen is done: VIBEPLAY FIRMWARE V1.3 ->
  BLUETOOTH ACTIVE -> GPS SIGNAL FOUND, then stays on GPS SIGNAL FOUND. White on dark glass, no pink. Same trigger as
  the boot screen (IsMapVisible); the last line is visible by default, so if the trigger never fires you still get it.

python -I tools/make_minimap_43.py   (needs builds/minimap/UI_36base_wide*.zip); then make_minimap_40.py (CarSprite),
make_minimap_silver.py and make_minimap_hidden.py
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_38 as m38  # noqa: E402
import make_minimap_41 as m41  # noqa: E402
import make_minimap_42 as m42  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b43')
JOBS = [('UI_36base_wide.zip', 'UI_43_zoom.zip', 'VCCC-Minimap'),
        ('UI_36basen_wide_northup.zip', 'UI_43n_zoom_northup.zip', 'VCCC-Minimap-NorthUp')]
DIST = (700, 950)
SPEED = (33.5, 56)    # m/s: stays at 700 up to 75 mph (tandems), fully out (950) by ~125 mph
COMP = 1.0
BOOT_END = 2.40       # the boot screen is gone by then (make_minimap_38.py)
LINES = [('VCCC_Style_ChipFirmware', 'VIBEPLAY FIRMWARE V1.3'), ('VCCC_Style_ChipBluetooth', 'BLUETOOTH ACTIVE'),
         ('VCCC_Style_ChipGps', 'GPS SIGNAL FOUND')]
STEP = 1.15           # seconds each boot line stays up


def configure():
    """Point build 41's camera numbers and icon compensation at build 43's (used by m41.hud and by make_minimap_40)."""
    m41.DIST = DIST
    m41.COMP = COMP
    m37.SPEED = SPEED


def _once(t, old, new, what):
    if t.count(old) != 1:
        raise SystemExit(f'43 edit ({what}): expected once, found {t.count(old)}')
    return t.replace(old, new)


def _in_style(t, key, old, new):
    i = t.index(f'<Style x:Key="{key}"')
    j = t.index('</Style>', i)
    seg = t[i:j]
    if seg.count(old) != 1:
        raise SystemExit(f'{key}: expected once, found {seg.count(old)}: {old}')
    return t[:i] + seg.replace(old, new) + t[j:]


def chip_styles():
    t0, t1, t2 = BOOT_END, BOOT_END + STEP, BOOT_END + 2 * STEP
    fw = m38.boot_style(LINES[0][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t0, 1, 'Discrete'), (t0 + 0.08, 0.2, 'Discrete'),
                                                           (t0 + 0.16, 1, 'Discrete'), (t1, 1, 'Discrete'), (t1 + 0.01, 0, 'Discrete')])
    bt = m38.boot_style(LINES[1][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t1 + 0.01, 1, 'Discrete'), (t2, 1, 'Discrete'),
                                                           (t2 + 0.01, 0, 'Discrete')])
    gps = m38.boot_style(LINES[2][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t2 + 0.01, 1, 'Discrete'), (t2 + 0.09, 0.2, 'Discrete'),
                                                            (t2 + 0.17, 1, 'Discrete')])
    gps = _once(gps, '<Setter Property="Opacity" Value="0"/>', '<Setter Property="Opacity" Value="1"/>', 'gps default')
    return '            <!-- VCCC 43: GPS chip boot line -->\n' + fw + bt + gps


def hud(t):
    t = m41.hud(t)
    # route distance: top-left corner (it sat top centre and ran into the GPS chip)
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="HorizontalAlignment" Value="Center"/>',
                  '<Setter Property="HorizontalAlignment" Value="Left"/> <!-- VCCC 43: top-left corner -->')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="Margin" Value="0,8,0,0"/>',
                  '<Setter Property="Margin" Value="12,8,0,0"/>')
    t = _in_style(t, 'A_Style_FZMaterial_MiniMapDestinationCutout', '<Setter Property="HorizontalAlignment" Value="Center"/>',
                  '<Setter Property="HorizontalAlignment" Value="Left"/> <!-- VCCC 43: follows the distance -->')
    # GPS chip: firmware -> bluetooth -> GPS SIGNAL FOUND
    t = _once(t, '            <Style x:Key="VCCC_Style_BootScreen"', chip_styles() + '            <Style x:Key="VCCC_Style_BootScreen"', 'styles')
    old = ('<local:FZTextBlock Text="GPS SIGNAL FOUND" Margin="7,0,0,0" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" '
           'Color="#FFFFFFFF" VerticalAlignment="Center"/>')
    S = ' ' * 24
    tb = ''.join(f'{S}    <local:FZTextBlock Style="{{StaticResource {k}}}" Text="{txt}" FontFamily="Horizon_A" CapHeight="9" '
                 f'TrackingAdjust="0.24" Color="#FFFFFFFF" HorizontalAlignment="Right" VerticalAlignment="Center"/>\n' for k, txt in LINES)
    new = (f'<Grid Margin="7,0,0,0" VerticalAlignment="Center"> <!-- VCCC 43: boot line, ends on GPS SIGNAL FOUND -->\n'
           f'{tb}{S}</Grid>')
    return _once(t, old, new, 'chip text')


def main():
    configure()
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * COMP, 0.4 * COMP, 0.25 * COMP
    m37.YOU = m37.YOU * COMP
    m37.FRIEND_ARROW = m37.YOU * 0.75
    os.makedirs(W, exist_ok=True)
    for src, dst, mod in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in [(m34.ENTRY, hud), (m34.VEH, m42.vehicles), (m41.BRIO, m41.brio)]:
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        shutil.copyfile(os.path.join(B, dst), os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI.zip'))
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}; staged in {mod}')


if __name__ == '__main__':
    main()
