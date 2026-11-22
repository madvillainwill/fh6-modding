"""Minimap GPS chip: the satellite orbits a little white-to-violet globe in the chip's empty right end while GPS is
ACTiVE, and flashes red while the boot sequence or an idle screen shows (SIGNAL OFFLINE / CONNECTiNG / OFFLINE).

Edits Controls/HUDAnnaControl.xaml in the staged minimap zip(s). Refuses to run twice.

python -I tools/make_sat_orbit.py [zip ...]
"""
import math
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat orbit'
RX, RY, PERIOD, ZONE = 14, 3.5, 4.0, 60
HEAD = (r'<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center">(?P<c1>[ \t]*<!--[^\n]*-->)?\s*'
        r'<Grid HorizontalAlignment="Right" VerticalAlignment="Center">\s*'
        r'<Grid Width="16" Height="12" RenderTransformOrigin="0.5,0.5">\s*'
        r'<Grid.RenderTransform><RotateTransform Angle="-30"/></Grid.RenderTransform>')


def kt(t):
    return f'0:0:{t:.3f}'


def orbit_style():
    frames = [i * 30 for i in range(13)]
    def anim(prop, f):
        kf = ''.join(f'                    <LinearDoubleKeyFrame KeyTime="{kt(PERIOD * a / 360)}" Value="{f(math.radians(a)):.3f}"/>\n' for a in frames)
        return f'                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">\n{kf}                </DoubleAnimationUsingKeyFrames>\n'
    tg = '(UIElement.RenderTransform).(TransformGroup.Children)'
    return (f'        <Style x:Key="VCCC_Style_SatOrbit" TargetType="{{x:Type Grid}}"> <!-- {MARK}: round the globe every {PERIOD:g} s, smaller and dimmer behind it -->\n'
            '            <Style.Triggers>\n'
            '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                    <local:BeginUIStoryboard>\n'
            '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
            + anim(f'{tg}[0].(ScaleTransform.ScaleX)', lambda a: 0.85 + 0.15 * math.sin(a))
            + anim(f'{tg}[0].(ScaleTransform.ScaleY)', lambda a: 0.85 + 0.15 * math.sin(a))
            + anim(f'{tg}[2].(TranslateTransform.X)', lambda a: RX * math.cos(a))
            + anim(f'{tg}[2].(TranslateTransform.Y)', lambda a: RY * math.sin(a))
            + anim('Opacity', lambda a: 0.6 + 0.2 * (1 + math.sin(a)))
            + '                        </local:UIStoryboard>\n'
            '                    </local:BeginUIStoryboard>\n'
            '                </EventTrigger>\n'
            '            </Style.Triggers>\n'
            '        </Style>\n'
            f'        <Style x:Key="VCCC_Style_SatFlash" TargetType="{{x:Type Grid}}"> <!-- {MARK}: red satellite flashing -->\n'
            '            <Style.Triggers>\n'
            '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                    <local:BeginUIStoryboard>\n'
            '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
            '                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="1"/>\n'
            '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.3" Value="0.15"/>\n'
            '                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.6" Value="1"/>\n'
            '                </DoubleAnimationUsingKeyFrames>\n'
            '                        </local:UIStoryboard>\n'
            '                    </local:BeginUIStoryboard>\n'
            '                </EventTrigger>\n'
            '            </Style.Triggers>\n'
            '        </Style>\n'
            f'        <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_OrbitRing" CornerRadius="{RY + 1:g}" Thickness="0.8"/>\n'
            '        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_OrbitGlobe" CornerRadius="3.5" GradientAngle="90" GradientColorA="#FFFFFFFF" GradientColorB="#FFA66BFF"/>\n')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    t = t.replace(anchor, orbit_style() + '        ' + anchor)
    out, pos, n_orbit, n_flash = [], 0, 0, 0
    for m in re.finditer(HEAD, t):
        after = t[m.end():m.end() + 300]
        text = re.findall(r'Text="([^"{]+)"', t[m.start() - 1500:m.start()])[-1]
        out.append(t[pos:m.start()])
        if 'SatViolet' in after and text == 'GPS: ACTiVE':
            out.append(f'<Grid HorizontalAlignment="Right" Width="{ZONE}" VerticalAlignment="Center"> <!-- {MARK}: wider right zone -->\n'
                       f'<Grid HorizontalAlignment="Center" VerticalAlignment="Center" Width="{2 * RX + 18}" Height="{2 * RY + 12:g}">\n'
                       f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_OrbitRing}}" Color="#40FFFFFF" Width="{2 * RX + 4}" Height="{2 * RY + 2:g}" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
                       '<local:FZMaterial Preset="{StaticResource VCCC_Preset_OrbitGlobe}" Color="#FFFFFFFF" Width="7" Height="7" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
                       '<Grid Width="16" Height="12" RenderTransformOrigin="0.5,0.5" HorizontalAlignment="Center" VerticalAlignment="Center" Style="{StaticResource VCCC_Style_SatOrbit}">\n'
                       '<Grid.RenderTransform><TransformGroup><ScaleTransform/><RotateTransform Angle="-30"/><TranslateTransform/></TransformGroup></Grid.RenderTransform>')
            n_orbit += 1
        elif 'SatRed' in after or 'SatYellow' in after:
            out.append(f'<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center">{m.group("c1") or ""}\n'
                       f'<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Style="{{StaticResource VCCC_Style_SatFlash}}"> <!-- {MARK}: flashing red -->\n'
                       '<Grid Width="16" Height="12" RenderTransformOrigin="0.5,0.5">\n'
                       '<Grid.RenderTransform><RotateTransform Angle="-30"/></Grid.RenderTransform>')
            n_flash += 1
        else:
            out.append(m.group(0))
        pos = m.end()
        if 'SatYellow' in after:   # the hunting satellite goes red too
            seg_end = t.index('</Grid>', m.end())
            out.append(t[m.end():seg_end].replace('VCCC_Preset_SatYellow', 'VCCC_Preset_SatRed'))
            pos = seg_end
    out.append(t[pos:])
    t = ''.join(out)
    if (n_orbit, n_flash) != (3, 3):
        raise SystemExit(f'expected 3 orbiting and 3 flashing satellites, got {n_orbit} / {n_flash}')
    # same nesting depth as before (zone > centre/right > satellite), so the original closing tags still fit
    return t, n_orbit, n_flash


def main():
    zips = sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]
    for z in zips:
        with zipfile.ZipFile(z) as f:
            res = {}

            def fn(t):
                t2, a, b = apply(t)
                res['n'] = (a, b)
                return t2
            data = mv.edit(f, HUD, fn)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: {res["n"][0]} orbiting, {res["n"][1]} flashing red')


if __name__ == '__main__':
    main()
