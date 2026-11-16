"""Minimap build 20 from build 19, all four variants: the corner map survives pausing.

Pausing emptied the corner map: the other cars vanished and so did the map art. Two
things from recent builds don't cope with the paused map:
- The art layers (12+) used the level-3 tiles that load on demand, the same ones the
  pause screen's big map streams in. They can drop out while you're paused. Build 20
  points both HUD art layers at background_textures_3, the always-loaded copy of the
  same tiles (64 BC1 tiles, ~32 MB of video memory). Same detail, never empty.
- Build 19's distance fade on other cars is measured from the minimap camera, and a
  paused map hides them all. The fade is gone; cars stay put while paused and pop off
  at the game's own cut-off again, like build 18.
Everything else (frame, dot sizes, glow, speed zoom, art fading in at speed) is as in 19.

python -I tools/make_minimap_20.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b20')
HUD = 'MapProfiles/MapProfileBrioHud.xml'
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
JOBS = [('UI_19_fade.zip', 'UI_20_pausefix.zip'),
        ('UI_19s_fade_h512.zip', 'UI_20s_pausefix_h512.zip'),
        ('UI_19n_fade_northup.zip', 'UI_20n_pausefix_northup.zip'),
        ('UI_19ns_fade_northup_h512.zip', 'UI_20ns_pausefix_northup_h512.zip')]


def fix_hud(t):
    old = '<Texture resource_key="background_textures_3_load_on_demand"/>'
    if t.count(old) != 2:
        raise SystemExit(f'expected the 2 HUD art layers, found {t.count(old)}')
    t = t.replace(old, '<Texture resource_key="background_textures_3"/>')
    note = '<!-- VCCC 18: always-on faint art under the roads -->'
    if t.count(note) != 1:
        raise SystemExit('faint-art layer comment not found')
    return t.replace(note, '<!-- VCCC 18: always-on faint art under the roads; 20: always-loaded tiles, so pausing can\'t empty the map -->')


def fix_veh(t):
    vr = '            <VisibleRange resource_key="vccc_remote_visible_range" />\n'
    if t.count(vr) != 3:
        raise SystemExit(f'expected 3 remote fades, found {t.count(vr)}')
    t = t.replace(vr, '')
    start = t.index('        <!-- VCCC 19: other cars fade out')
    end = t.index('\n', t.index('<Resource key="vccc_remote_visible_range"', start)) + 1
    return t[:start] + t[end:]


def edit(zf, entry, fn, dst):
    raw = zipfile.ZipFile(zf).read(entry)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    data = (b'\xef\xbb\xbf' if bom else b'') + fn(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    p = os.path.join(W, dst + '__' + entry.split('/')[-1])
    open(p, 'wb').write(data)
    return f'{entry}={p}'


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = [edit(zf, HUD, fix_hud, dst), edit(zf, VEH, fix_veh, dst)]
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
