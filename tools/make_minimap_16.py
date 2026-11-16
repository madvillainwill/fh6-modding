"""Minimap build 16 from build 15, all four variants: the chase becomes a ForzaLink glow.

The always-on pink chase from 14 was fun for about two laps and then just busy. In
its place a soft neon-pink inner glow hugs the map edge. It fades in over 0.25 s
when ForzaLink or quick chat opens and out over 0.6 s when it closes; the rest of
the time nothing moves. The glow is four stacked stroke layers (2/5/9/14 units,
fainter the further in they reach) rather than a blur, so it needs no effect and
can't get clipped.

python -I tools/make_minimap_16.py
"""
import os
import re
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b16')
ANNA = 'Controls/HUDAnnaControl.xaml'
JOBS = [('UI_15_rebased.zip', 'UI_16_glow.zip'),
        ('UI_15s_rebased_h512.zip', 'UI_16s_glow_h512.zip'),
        ('UI_15n_rebased_northup.zip', 'UI_16n_glow_northup.zip'),
        ('UI_15ns_rebased_northup_h512.zip', 'UI_16ns_glow_northup_h512.zip')]
PINK = '#FF2BD6'
LAYERS = [(2, 'E6'), (5, '73'), (9, '3A'), (14, '1C')]   # stroke thickness (units), alpha (hex); all four overlap at the edge

PRESET_ANCHOR = '            <DropShadowEffect x:Key="VCCC_Effect_PinkGlow"'   # new presets go just before build 14's glow effect
# the whole build-14 chase grid, from its comment to its closing </Grid>
CHASE = re.compile(r'\n[ \t]*<!-- VCCC 14: neon-pink chase.*?\n {20}</Grid>\n', re.S)


def presets():
    """One square-cornered stroke preset per glow layer."""
    return ''.join(
        f'            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_GlowStroke{t}"\n'
        f'                BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"\n'
        f'                CornerRadius="0,0,0,0"\n'
        f'                Thickness="{t}"/>\n' for t, _ in LAYERS)


def glow():
    """The glow grid: invisible until IsAnnaVisible (ForzaLink, ANNA being its name in the
    files) or IsQuickChatVisible goes true. Enter/exit storyboards fade it rather than a
    setter snapping it on and off."""
    strokes = '\n'.join(f'                        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_GlowStroke{t}}}" Color="#{a}{PINK[1:]}"/>'
                        for t, a in LAYERS)

    def fade(to, secs):
        return (f'                                            <local:BeginUIStoryboard>\n'
                f'                                                <local:UIStoryboard>\n'
                f'                                                    <DoubleAnimation Storyboard.TargetProperty="Opacity" To="{to}" Duration="0:0:{secs}"/>\n'
                f'                                                </local:UIStoryboard>\n'
                f'                                            </local:BeginUIStoryboard>\n')

    trig = ''.join(
        f'                                <DataTrigger Binding="{{Binding {b}}}" Value="True">\n'
        f'                                    <DataTrigger.EnterActions>\n{fade(1, "0.25")}'
        f'                                    </DataTrigger.EnterActions>\n'
        f'                                    <DataTrigger.ExitActions>\n{fade(0, "0.6")}'
        f'                                    </DataTrigger.ExitActions>\n'
        f'                                </DataTrigger>\n' for b in ('IsAnnaVisible', 'IsQuickChatVisible'))
    return (f'\n                    <!-- VCCC 16: soft neon-pink edge glow while ForzaLink / quick chat is open (replaces the 14 chase) -->\n'
            f'                    <Grid x:Name="VCCC_LinkGlow" IsHitTestVisible="False" ZPanel.ZIndex="5" Opacity="0">\n'
            f'                        <Grid.Style>\n'
            f'                            <Style TargetType="{{x:Type Grid}}">\n'
            f'                                <Style.Triggers>\n{trig}'
            f'                                </Style.Triggers>\n'
            f'                            </Style>\n'
            f'                        </Grid.Style>\n'
            f'{strokes}\n'
            f'                    </Grid>\n')


def build(src):
    nl = '\r\n' if '\r\n' in src else '\n'
    t = src.replace('\r\n', '\n')
    m = list(CHASE.finditer(t))
    if len(m) != 1:
        raise SystemExit(f'chase block found {len(m)} times')
    t = t[:m[0].start()] + '\n' + glow() + t[m[0].end():]
    if t.count(PRESET_ANCHOR) != 1:
        raise SystemExit('preset anchor not found')
    t = t.replace(PRESET_ANCHOR, presets() + PRESET_ANCHOR)
    if 'VCCC_Chase' in t:
        raise SystemExit('chase leftovers')
    return t.replace('\n', nl)


def main():
    os.makedirs(W, exist_ok=True)
    for src_zip, dst_zip in JOBS:
        raw = zipfile.ZipFile(os.path.join(B, src_zip)).read(ANNA)
        bom = raw.startswith(b'\xef\xbb\xbf')
        out = build(raw.decode('utf-8-sig'))
        data = (b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst_zip.replace('.zip', '_HUDAnnaControl.xaml'))
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), os.path.join(B, src_zip),
                            os.path.join(B, dst_zip), f'{ANNA}={p}'], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst_zip}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst_zip}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
