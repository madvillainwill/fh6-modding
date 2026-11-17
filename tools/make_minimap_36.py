"""Minimap build 36: build 35 (working) a bit bigger, smaller dots, ForzaLink inside the map like a GPS notification.

- Map 480x760 (35: 442x720).
- The LINK / CHAT options and chat history open over the top of the map (like a GPS notification) instead of in a
  216-unit slot above it, so the map can grow and the convoy list sits right above the LINK row.
- GPS SIGNAL FOUND chip moves to the top-right (it covered the waypoint distance countdown).
- Dots: your arrow 0.35x stock (35: 0.5), friends / convoy hot pink 0.4x the stock remote dot (35: 0.75), others 0.25x.
- Base: tools/make_minimap_31.py --height 760 --width 480 --tag 36base_wide (build 33's recipe).

python -I tools/make_minimap_31.py --height 760 --width 480 --tag 36base_wide && python -I tools/make_minimap_36.py
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b36')
JOBS = [('UI_36base_wide.zip', 'UI_36_notif.zip'), ('UI_36basen_wide_northup.zip', 'UI_36n_notif_northup.zip')]
m35.YOU, m35.FRIEND, m35.OTHER = 0.35, 0.4, 0.25


def edit(t):
    t = m34.edit(t)
    old = 'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="10,10,0,0" IsHitTestVisible="False">'
    if t.count(old) != 1:
        raise SystemExit('status chip not found')
    t = t.replace(old, 'HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,10,10,0" IsHitTestVisible="False"> <!-- VCCC 36: top-right, clear of the waypoint distance -->')
    # LINK / CHAT options: out of the slot above the map, into the map's own cell, at the top
    m = re.search(r'\n {12}<!-- vibecheckUI: LINK / ANNA options live under the map -->\n( {12}<Grid x:Name="VCCC_Options".*?\n {12}</Grid>\n)(?=\n {12}<Grid Grid\.Row="1">)', t, re.S)
    if not m:
        raise SystemExit('options block not found')
    opts = m.group(1)
    t = t[:m.start()] + '\n' + t[m.end():]
    head = ' ' * 12 + '<Grid x:Name="VCCC_Options" Grid.Row="0" Width="{StaticResource A_Double_Map_Width}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,4">'
    if not opts.startswith(head):
        raise SystemExit('options head changed')
    opts = (' ' * 12 + '<Grid x:Name="VCCC_Options" Grid.Column="0" Grid.Row="1" Width="{StaticResource A_Double_Map_Width}" Height="216" '
            'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="0,40,0,0" ZPanel.ZIndex="7">' + opts[len(head):])
    opts = '\n'.join(('    ' + ln) if ln else ln for ln in opts.split('\n'))
    anchor = '                <!-- vibecheckGPS label: inside the map, bottom-left corner'
    if t.count(anchor) != 1:
        raise SystemExit('label anchor not found')
    return t.replace(anchor, '                <!-- VCCC 36: LINK / CHAT options open over the top of the map, like a GPS notification -->\n'
                     + opts.rstrip(' ') + '\n' + anchor)


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m34.ENTRY, edit), (m34.VEH, m35.vehicles)):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
