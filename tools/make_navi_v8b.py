"""Navi v8b: the build line after VIBELINK// stays up, and only drops out while the purple afterimage plays (at load and
with every idle-screen run), coming back as the trail fades. Built from the first afterimage's own timing, so the two
can't drift apart.

Run on the committed minimap zip (after make_navi_v8.py), then set_brand.py. Refuses twice.
python -I tools/make_navi_v8b.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v8b'


def block(t, key):
    s = t.index(f'<Style x:Key="{key}"')
    e = t.index('</Style>', s) + len('</Style>')
    return s, e


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v8' not in t:
        raise SystemExit('needs make_navi_v8.py first')
    gs, ge = block(t, 'VCCC_Style_TitleGhost1')
    g = t[gs:ge]
    # opacity only (no slide), inverted: up by default, 0 while the ghost peaks, back to 1 as it fades
    g = re.sub(r'\s*<DoubleAnimationUsingKeyFrames Storyboard\.TargetProperty="\(UIElement\.RenderTransform\)\.\(TranslateTransform\.X\)">.*?</DoubleAnimationUsingKeyFrames>', '', g, flags=re.S)
    g = g.replace('<Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>', '')
    g = g.replace('<Setter Property="Opacity" Value="0"/>', '<Setter Property="Opacity" Value="1"/>')
    g = re.sub(r'Value="0"', 'Value="ONE"', g)
    g = re.sub(r'Value="0\.8"', 'Value="0"', g)
    g = g.replace('Value="ONE"', 'Value="1"')
    g = g.replace('VCCC_TitleGhost1_Run', 'VCCC_BrandShow_Run').replace('VCCC_Style_TitleGhost1', 'VCCC_Style_BrandShow').replace('TargetType="{x:Type local:FZTextBlock}">', f'TargetType="{{x:Type local:FZTextBlock}}"> <!-- {MARK}: up, except while the afterimage plays -->', 1)
    bs, be = block(t, 'VCCC_Style_BrandShow')
    t = t[:bs] + g + t[be:]
    return t


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, minimap)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v8b done:', z)


if __name__ == '__main__':
    main()
