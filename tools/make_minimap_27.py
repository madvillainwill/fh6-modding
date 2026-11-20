"""Minimap build 27 from build 26 (base + north-up): sleek, thin black lines, no glow.

- Map frame: a 2-unit black line instead of 3.
- ForzaLink edge glow (build 16's four pink strokes) removed, and the game's own colour wash
  over the map while LINK / CHAT is open is hidden. The LINK / CHAT button outline still lights up.
- LINK / CHAT buttons: the faint white inner outline is gone (it read as a second border next to
  the black one); it now only shows, 1 unit thin, in the active colour.
- GPS tag: no sparks, no breathing glow, no pink side bar; "vibecheck GPS" in flat text on the dark tag.

python -I tools/make_minimap_27.py
"""
import os
import re
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b27')
JOBS = [('UI_26_fixedzoom.zip', 'UI_27_sleek.zip'), ('UI_26n_fixedzoom_northup.zip', 'UI_27n_sleek_northup.zip')]
ENTRY = 'Controls/HUDAnnaControl.xaml'
I16, I20, I24 = ' ' * 16, ' ' * 20, ' ' * 24
EDITS = [
    # map frame 3 -> 2
    (f'x:Key="VCCC_Preset_MapFrame"\n{I16}BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"\n{I16}CornerRadius="0,0,0,0"\n{I16}Thickness="3"/>',
     f'x:Key="VCCC_Preset_MapFrame"\n{I16}BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"\n{I16}CornerRadius="0,0,0,0"\n{I16}Thickness="2"/>'),
    ('<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FF000000" Margin="-3"/> <!-- VCCC 18: crisp 3-unit black border (was 1) -->',
     '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FF000000" Margin="-2"/> <!-- VCCC 27: thin 2-unit black line (18: 3) -->'),
    # the game's colour wash over the map while LINK / CHAT is open
    (f'<DockPanel VerticalAlignment="Top" Height="{{StaticResource A_Double_Map_Height}}">\n{I24}    <Decorator DockPanel.Dock="Top" Style="{{StaticResource A_Style_FrameworkElement_MapGlowClip}}"/>',
     f'<DockPanel VerticalAlignment="Top" Height="{{StaticResource A_Double_Map_Height}}" Opacity="0"> <!-- VCCC 27: no colour wash over the map -->\n{I24}    <Decorator DockPanel.Dock="Top" Style="{{StaticResource A_Style_FrameworkElement_MapGlowClip}}"/>'),
    # LINK / CHAT inner outline: 1 unit, invisible unless active
    (f'x:Key="A_FZMaterialPresetRoundtangleStroke_StatusStroke"\n{I16}BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"\n{I16}CornerRadius="0,0,0,0"\n{I16}Thickness="2"/>',
     f'x:Key="A_FZMaterialPresetRoundtangleStroke_StatusStroke"\n{I16}BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"\n{I16}CornerRadius="0,0,0,0"\n{I16}Thickness="1"/> <!-- VCCC 27: 1 unit (was 2) -->'),
    (f'<Setter Property="Preset" Value="{{StaticResource A_FZMaterialPresetRoundtangleStroke_StatusStroke}}"/>\n{I16}<Setter Property="Color" Value="{{StaticResource A_Color_Minimap_Background}}"/>',
     f'<Setter Property="Preset" Value="{{StaticResource A_FZMaterialPresetRoundtangleStroke_StatusStroke}}"/>\n{I16}<Setter Property="Color" Value="#00000000"/> <!-- VCCC 27: no idle outline, only the active colour -->'),
    # GPS tag: flat
    (f'{I20}<local:FZMaterial HorizontalAlignment="Left" Width="3" Color="#FFFF2BD6" Margin="-8,-5,0,-5"/>\n', ''),
]
BLOCKS = [
    # build 16's ForzaLink edge glow
    (r'\n {20}<!-- VCCC 16: soft neon-pink edge glow.*?<local:FZMaterial Preset="\{StaticResource VCCC_Preset_GlowStroke14\}"[^\n]*\n {20}</Grid>\n',
     f'\n{I20}<!-- VCCC 27: ForzaLink edge glow removed; the LINK / CHAT outline still lights up -->\n'),
    # GPS: one flat text instead of glow layer + light layer
    (r'<Grid Margin="4,0,0,0">\s*<local:FZTextBlock Text="GPS"[^\n]*VCCC_Effect_PinkGlow[^\n]*\n\s*<local:FZTextBlock Text="GPS"[^\n]*\n\s*</Grid>',
     '<local:FZTextBlock Text="GPS" Margin="4,0,0,0" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="#FFFF2BD6" Effect="{StaticResource A_DropShadowEffect_StatusHud}"/>'),
    # sparks under the tag
    (r'\n {20}<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">.*?VCCC_Style_Spark18\}"/>\n {20}</Grid>', ''),
    (r'<!-- VCCC 14: Horizon_A \(bold heading face\)[^\n]*-->', '<!-- VCCC 14: Horizon_A leaning like the HUD italics; VCCC 27: flat, no glow or sparks -->'),
]


def edit(t):
    for old, new in EDITS:
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old[:90]!r}')
        t = t.replace(old, new)
    for pat, new in BLOCKS:
        t, k = re.subn(pat, lambda m: new, t, flags=re.S)
        if k != 1:
            raise SystemExit(f'block matched {k}x: {pat[:70]!r}')
    for gone in ('VCCC_LinkGlow', 'VCCC_Effect_PinkGlow}"', 'VCCC_Style_Spark1}"', 'Style="{StaticResource VCCC_Style_LabelPulse}"'):
        if gone in t:
            raise SystemExit(f'still there: {gone}')
    return t


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        raw = zipfile.ZipFile(zf).read(ENTRY)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        data = (b'\xef\xbb\xbf' if bom else b'') + edit(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__HUDAnnaControl.xaml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst), f'{ENTRY}={p}'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
