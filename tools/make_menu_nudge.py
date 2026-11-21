"""Settings rows: swap the side-to-side wobble on select for a quick slide-right-and-settle.

Same transform group the rows already have, just the TranslateTransform instead of the
RotateTransform. Patches every DarkMode theme's Shared_TextMenus.xaml in place; safe to rerun.
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = 'mediapc/UI/Resources/Anthem/Shared_TextMenus.xaml'

ROW_OLD = '''Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[2].(RotateTransform.Angle)">
                        <LinearDoubleKeyFrame KeyTime="0:0:0.00" Value="0" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.05" Value="-8" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.10" Value="8" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.15" Value="-6" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.20" Value="6" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.25" Value="-3" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.30" Value="3" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.35" Value="0" />'''
ROW_NEW = '''Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[3].(TranslateTransform.X)">
                        <LinearDoubleKeyFrame KeyTime="0:0:0.00" Value="0" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.06" Value="12" />
                        <EasingDoubleKeyFrame KeyTime="0:0:0.30" Value="0" EasingFunction="{CircleEasing}" />'''

TAB_OLD = '''Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[1].(RotateTransform.Angle)">
                        <LinearDoubleKeyFrame KeyTime="0:0:0.00" Value="0" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.04" Value="-2" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.08" Value="2" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.12" Value="-1" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.16" Value="1" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.20" Value="0" />'''
TAB_NEW = '''Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[2].(TranslateTransform.X)">
                        <LinearDoubleKeyFrame KeyTime="0:0:0.00" Value="0" />
                        <LinearDoubleKeyFrame KeyTime="0:0:0.05" Value="8" />
                        <EasingDoubleKeyFrame KeyTime="0:0:0.25" Value="0" EasingFunction="{CircleEasing}" />'''


def patch(path):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    done = 0
    for old, new in ((ROW_OLD, ROW_NEW), (TAB_OLD, TAB_NEW)):
        if t.count(new) == 1:
            continue
        if t.count(old) != 1:
            raise SystemExit(f'{path}: wobble block not found once')
        t = t.replace(old, new)
        done += 1
    if done:
        open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    return done


def main():
    files = sorted(glob.glob(os.path.join(ROOT, 'mods', 'VCCC-DarkMode*', REL)))
    if not files:
        sys.exit('no Shared_TextMenus.xaml found')
    for f in files:
        n = patch(f)
        print(f'{os.path.relpath(f, ROOT)}: {"patched" if n else "already done"}')


if __name__ == '__main__':
    main()
