"""Minimap build 42: build 41 in monochrome. No pink that stays on screen.

- Undiscovered roads back to the game's own greys (build 39 had them hot pink).
- Friends keep their small arrows (that's what tells them apart from the white dots) but in white, not pink.
- Pink stays only where it comes and goes: the boot screen, the label glitch, ForzaLink alert cards, ROUTE SET,
  NOW ENTERING.

python -I tools/make_minimap_42.py   (needs builds/minimap/UI_36base_wide*.zip); then make_minimap_40.py (CarSprite),
make_minimap_silver.py and make_minimap_hidden.py --src UI_42_mono.zip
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
import make_minimap_41 as m41  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b42')
JOBS = [('UI_36base_wide.zip', 'UI_42_mono.zip', 'VCCC-Minimap'),
        ('UI_36basen_wide_northup.zip', 'UI_42n_mono_northup.zip', 'VCCC-Minimap-NorthUp')]
PINK_RES = '<Resource Key="vccc_col_pink" r="255" g="43" b="214" a="255" />'


def vehicles(t):
    t = m37.vehicles(t)
    if t.count(PINK_RES) != 1:
        raise SystemExit('friend colour resource not found')
    return t.replace(PINK_RES, '<Resource Key="vccc_col_pink" r="255" g="255" b="255" a="255" /> <!-- VCCC 42: friends white (key name kept) -->')


def main():
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * m41.COMP, 0.4 * m41.COMP, 0.25 * m41.COMP
    m37.YOU = m37.YOU * m41.COMP
    m37.FRIEND_ARROW = m37.YOU * 0.75
    os.makedirs(W, exist_ok=True)
    for src, dst, mod in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in [(m34.ENTRY, m41.hud), (m34.VEH, vehicles), (m41.BRIO, m41.brio)]:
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
