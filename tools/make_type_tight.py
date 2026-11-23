"""Type pass 1 on the staged minimap: tight letter spacing, caps with the lowercase i, tag closer to the GPS box.

- Every Horizon_A text in the navi screen gets tight tracking: titles (cap 14 and up) 0.03, the rest 0.05. Anything
  already tighter (the boot logo's -0.02) stays.
- "VIBECHECK" on the boot screen becomes "ViBECHECK" like everywhere else.
- The ViBELiNK tag (and the version line in it) moves down TAG_DOWN navi-stack units, so the gap to the GPS box shrinks.
  The FPS line rides on that row: tools/set_minimap_layout.py's FPS spot moves with it (FPS_DROP).
The version line's own text ("V5.0 BUiLD 553") is tools/set_brand.py's job. Refuses to run twice.

python -I tools/make_type_tight.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'vibeLiNK type pass 1'
TAG_DOWN = 4
TITLE, BODY = 0.03, 0.05


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')

    def track(m):
        tag = m.group(0)
        if 'FontFamily="Horizon_A"' not in tag:
            return tag
        cap = re.search(r'CapHeight="([\d.]+)"', tag)
        want = TITLE if cap and float(cap.group(1)) >= 14 else BODY
        tr = re.search(r'TrackingAdjust="(-?[\d.]+)"', tag)
        if tr:
            return tag if float(tr.group(1)) <= want else tag.replace(tr.group(0), f'TrackingAdjust="{want:g}"')
        return tag.replace('FontFamily="Horizon_A"', f'FontFamily="Horizon_A" TrackingAdjust="{want:g}"', 1)
    t = re.sub(r'<local:(?:FZTextBlock|FastTextBlock)\b[^>]*>', track, t)
    if t.count('Text="VIBECHECK"') != 1:
        raise SystemExit('boot logo text not found once')
    t = t.replace('Text="VIBECHECK"', 'Text="ViBECHECK"')
    t, n = re.subn(r'(<Grid x:Name="VCCC_Label"\s+HorizontalAlignment="Left"\s+VerticalAlignment="Top"\s+Margin="7,)10(,0,0")',
                   lambda m: f'{m.group(1)}{10 + TAG_DOWN}{m.group(2)} Tag="{MARK}"', t)
    if n != 1:
        raise SystemExit('tag margin not found once')
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: tight tracking, ViBECHECK, tag {TAG_DOWN} down')


if __name__ == '__main__':
    main()
