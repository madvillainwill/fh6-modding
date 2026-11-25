"""Navi v10.

  title    VIBELINK// in the game's pixel face (DG4_PF_Ronda_Seven, shipped in Fonts.zip but unused by the game), plain
           white, normal width; the white-to-purple overlay copy goes. Outline, slide, afterimage and ONLINE stay.
  text     GPS// and COMMS// are one text again, the same face and size as ACTIVE and 5G (the stretched // looked off)
  compass  the people dots: the compass draws its own profile of the off-screen arrow layer (vccc_compass_items,
           next to hud_anchored_items in the same file) with the arrow size resource 3x; the minimap edge arrows keep theirs

Run on the committed minimap zip (after make_navi_v9.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v10.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v10'
FONT = 'DG4_PF_Ronda_Seven'
TITLE_W = 66            # stack units: the title at normal width + a gap (was 97 at 1.5x)
DOTS = 3
SIZE = 12 * DOTS    # all_sunrise_dynamic_size_1x1 is 12 at its biggest (MapIncludeSharedResources)
PROFILE = 'MapProfiles/MapProfileHudAnchoredItems.xml'
SRC_INC = 'MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml'
NEW_INC = 'MapProfiles/MapIncludes/MapIncludeVcccCompassItems.xml'


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:100]}')
    return t.replace(a, b)


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v9' not in t:
        raise SystemExit('needs make_navi_v9.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    s = t.index('<Grid x:Name="VCCC_Label"')
    e = t.index('<Grid HorizontalAlignment="Left" Margin="97,-16.8,0,0"', s)
    seg = t[s:e]
    # the white-to-purple overlay copy out
    seg, n = re.subn(r'\s*<Grid IsHitTestVisible="False"> <!-- sat dish: ViBELiNK white to violet -->.*?</Grid>', '', seg, flags=re.S)
    if n != 1:
        raise SystemExit('title overlay not found once')
    k = seg.count('Text="VIBELINK//" FontFamily="Horizon_C"')
    seg = seg.replace('Text="VIBELINK//" FontFamily="Horizon_C"', f'Text="VIBELINK//" FontFamily="{FONT}"')
    seg = once(seg, '<Grid.LayoutTransform><ScaleTransform ScaleX="1.5" ScaleY="1"/></Grid.LayoutTransform>',
               f'<Grid.LayoutTransform><ScaleTransform ScaleX="1" ScaleY="1"/></Grid.LayoutTransform> <!-- {MARK}: pixel face at its own width -->')
    t = t[:s] + seg + t[e:]
    t = once(t, '<Grid HorizontalAlignment="Left" Margin="97,-16.8,0,0"', f'<Grid HorizontalAlignment="Left" Margin="{TITLE_W},-16.8,0,0"')
    # GPS// and COMMS// back to one text each
    pat = re.compile(r'<StackPanel Orientation="Horizontal" VerticalAlignment="Center"> <!-- vibeLiNK navi v8: // as tall as the S -->'
                     r'<local:FZTextBlock ([^>]*?)Text="(GPS|COMMS)"([^>]*?)/><local:FZTextBlock [^>]*?Text="//".*?</local:FZTextBlock></StackPanel>', re.S)
    t, n = pat.subn(lambda m: f'<local:FZTextBlock {m.group(1)}Text="{m.group(2)}//"{m.group(3)}/>', t)
    if n < 3:
        raise SystemExit(f'expected the split GPS// / COMMS// texts, got {n}')
    t = once(t, 'MapProfile="hud_anchored_items" MapId="default" MapView="{Binding ElementName=VCCC_CompassView}"',
             'MapProfile="vccc_compass_items" MapId="default" MapView="{Binding ElementName=VCCC_CompassView}"')
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v10.py) -->' + t[i:]
    print('title copies on the pixel face:', k, '| texts rejoined:', n)
    return t.replace('\n', nl)


def profile(t):
    """A second profile next to hud_anchored_items: same layer, but its own value for the arrows' size resource."""
    if 'vccc_compass_items' in t:
        raise SystemExit('profile already there')
    s = t.index('  <Profile name="hud_anchored_items">')
    e = t.index('</Profile>', s) + len('</Profile>')
    p = t[s:e].replace('name="hud_anchored_items"', 'name="vccc_compass_items"')
    p = p.replace('<ResourceGroup>', f'<ResourceGroup>\n        <Resource key="all_sunrise_dynamic_size_1x1" value="{SIZE:g}" /> <!-- {MARK}: arrows {DOTS}x in the compass -->', 1)
    if 'vccc_compass_items' not in p or f'value="{SIZE:g}"' not in p:
        raise SystemExit('profile copy failed')
    return t[:e] + f"\n  <!-- {MARK}: the compass strip's copy -->\n" + p + t[e:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {mv.HUD: mv.edit(f, mv.HUD, hud), PROFILE: mv.edit(f, PROFILE, profile)}
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('navi v10 done:', z)


if __name__ == '__main__':
    main()
