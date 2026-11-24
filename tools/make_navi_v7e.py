"""Navi v7e: sharper and tidier.

  borders  every box (GPS//, COMMS//, the messages, chat cards, distance chip) gets a thin black edge, about one unit
           on screen, instead of the thick light-grey one
  COMMS//  the second row reads COMMS// (key still at the end) in the same wide Horizon C as everything else; its old
           style was built on the condensed Horizon A
  bigger   text 20% bigger (10 -> 12 on screen), the title 10% (12 -> 13.2), the build line 9 -> 9.9; at 66% HUD the
           small sizes went soft

Run on the committed minimap zip (after v7d), then set_minimap_layout.py Standard and set_brand.py. Refuses twice.
python -I tools/make_navi_v7e.py <UI.zip>
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v7e'
ENTRY = 'Controls/HUDAnnaControl.xaml'
EDGE = '#FF000000'
HAIR = 0.64          # stack units = 1 HUD unit
LINK_K = 0.6216      # the LINK button's shrink


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v7d' not in t:
        raise SystemExit('needs navi v7d first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # thin black edges
    t = once(t, '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeSquare2"',
             f'            <!-- {MARK}: hairline edges for the boxes -->\n'
             f'            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeHair" BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}" CornerRadius="0,0,0,0" Thickness="{HAIR}"/>\n'
             f'            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeLinkHair" BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}" CornerRadius="0,0,0,0" Thickness="{round(HAIR / LINK_K, 3)}"/>\n'
             '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeSquare2"')
    n = t.count('Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF"')
    if n != 4:
        raise SystemExit(f'expected 4 box edges, found {n}')
    t = t.replace('Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF"', f'Preset="{{StaticResource VCCC_Preset_StrokeHair}}" Color="{EDGE}"')
    n = t.count('<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeLink}" Color="#59FFFFFF"/>')
    if n != 2:
        raise SystemExit(f'expected 2 LINK edges, found {n}')
    t = t.replace('<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeLink}" Color="#59FFFFFF"/>',
                  f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeLinkHair}}" Color="{EDGE}"/>')
    t = once(t, '<Setter Property="Preset" Value="{StaticResource VCCC_Preset_StrokeSquare2}"/> <!-- v4.9d: the chips\' grey edge -->\n                <Setter Property="Color" Value="#59FFFFFF"/>',
             f'<Setter Property="Preset" Value="{{StaticResource VCCC_Preset_StrokeHair}}"/> <!-- {MARK}: thin black edge like the boxes -->\n                <Setter Property="Color" Value="{EDGE}"/>')
    # COMMS// in Horizon C
    t = once(t, '<local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_QuickChat}" Text="FORZALINK//" CapHeight="10.296"',
             f'<local:FZTextBlock Style="{{StaticResource A_Style_FZTextBlock_QuickChat}}" Text="COMMS//" FontFamily="Horizon_C" TrackingAdjust="-0.02" CapHeight="{round(7.68 / LINK_K, 3)}" Effect="{{StaticResource VCCC_Effect_TextEdge}}"')
    # sizes: title first (so the body bump can't catch it), then the body, then the build line
    t = re.sub(r'(Text="VIBELINK//" FontFamily="Horizon_C" CapHeight=")7\.68(")', r'\g<1>8.448\2', t)
    t = once(t, '<Grid VerticalAlignment="Top" Height="12"> <!-- navi v7: tight to the title -->',
             '<Grid VerticalAlignment="Top" Height="13"> <!-- navi v7: tight to the title (v7e: 13 for the bigger title) -->')
    t = t.replace('CapHeight="6.4"', 'CapHeight="7.68"')
    t = t.replace('<Setter Property="CapHeight" Value="6.4"', '<Setter Property="CapHeight" Value="7.68"')
    t = once(t, '<System:Double x:Key="A_Double_HistoryItem_CapHeight">6.4</System:Double>',
             '<System:Double x:Key="A_Double_HistoryItem_CapHeight">7.68</System:Double>')
    t = re.sub(r'(x:Name="VCCC_BrandText" Text="[^"]*" FontFamily="Horizon_C" CapHeight=")5\.76(")', r'\g<1>6.336\2', t)
    t = once(t, 'Margin="0,-13.8,0,0" RenderTransformOrigin="0,1">', 'Margin="0,-14.8,0,0" RenderTransformOrigin="0,1">')
    t = t.replace('<!-- vibeLiNK navi v7d -->', f'<!-- vibeLiNK navi v7d -->\n            <!-- {MARK} -->', 1)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v7e done:', z)


if __name__ == '__main__':
    main()
