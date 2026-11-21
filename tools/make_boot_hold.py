"""Navi boot screen: driving off hides it after 1.2 s of moving instead of skipping it the instant the "stopped"
flag reads False.

Why: when the HUD comes back (leaving a garage, closing telemetry) the speedo's SpeedLessOrEqualOne can read False
for a moment before the real speed arrives. The old rule (SeekStoryboard to the end on False) caught that blip and
skipped the whole boot before it was ever seen. Now the boot screen (VCCC_Boot) sits in a wrapper that fades out
only once the car has been moving for 1.2 s, and comes back the moment you stop (StopStoryboard on exit). The boot
pieces themselves no longer skip. The GPS chip lines keep their old skip (they just land on GPS SIGNAL FOUND).

Runs on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

python -I tools/make_boot_hold.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
BOOT_STYLES = ('VCCC_Style_BootScreen', 'VCCC_Style_BootBar', 'VCCC_Style_BootSearching', 'VCCC_Style_BootFound', 'VCCC_Style_BootClub')
I = '            '
HIDE = f'''{I}<!-- boot hold: the boot screen fades only after 1.2 s of moving, so a blip of "moving" when the HUD comes back can't skip it -->
{I}<Style x:Key="VCCC_Style_BootHide" TargetType="{{x:Type Grid}}">
{I}    <Style.Triggers>
{I}        <DataTrigger Binding="{{Binding (local:BindingProxy.A), RelativeSource={{RelativeSource AncestorType=local:HUDAnnaControl}}}}" Value="False">
{I}            <DataTrigger.EnterActions>
{I}                <local:BeginUIStoryboard x:Name="VCCC_BootHide">
{I}                    <local:UIStoryboard>
{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.Opacity)">
{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:0.00" Value="1"/>
{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:1.20" Value="1"/>
{I}                            <LinearDoubleKeyFrame KeyTime="0:0:1.45" Value="0"/>
{I}                        </DoubleAnimationUsingKeyFrames>
{I}                    </local:UIStoryboard>
{I}                </local:BeginUIStoryboard>
{I}            </DataTrigger.EnterActions>
{I}            <DataTrigger.ExitActions>
{I}                <StopStoryboard BeginStoryboardName="VCCC_BootHide"/>
{I}            </DataTrigger.ExitActions>
{I}        </DataTrigger>
{I}    </Style.Triggers>
{I}</Style>
'''
SKIP = re.compile(r'\n[ ]*<DataTrigger Binding="\{Binding \(local:BindingProxy\.A\), RelativeSource=\{RelativeSource AncestorType=local:HUDAnnaControl\}\}" Value="False"> <!-- VCCC 43: driving off skips the boot to its end -->\n.*?</DataTrigger>', re.S)
BOOT_OPEN = '<Grid x:Name="VCCC_Boot" Style="{StaticResource VCCC_Style_BootScreen}" IsHitTestVisible="False" ZPanel.ZIndex="8">'


def close_of(t, start):
    depth = 0
    for m in re.finditer(r'<Grid(?=[\s/>])[^>]*?(/?)>|</Grid>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit('VCCC_Boot not closed')


def edit(t):
    if 'VCCC_Style_BootHide' in t:
        sys.exit('make_boot_hold: already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # 1. the five boot-screen styles lose their instant skip
    for key in BOOT_STYLES:
        m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
        if not m:
            raise SystemExit(f'{key} not found')
        body, n = SKIP.subn('', m.group(0))
        if n != 1:
            raise SystemExit(f'{key}: skip trigger found {n} times')
        t = t[:m.start()] + body + t[m.end():]
    # 2. the hide style next to the boot styles
    anchor = f'{I}<Style x:Key="VCCC_Style_BootScreen"'
    if t.count(anchor) != 1:
        raise SystemExit('boot screen style anchor')
    t = t.replace(anchor, HIDE + anchor)
    # 3. the boot screen goes inside a wrapper that does the hiding (the wrapper takes its z-order)
    if t.count(BOOT_OPEN) != 1:
        raise SystemExit('VCCC_Boot not found')
    s = t.index(BOOT_OPEN)
    line = t.rindex('\n', 0, s) + 1
    ind = t[line:s]
    e = close_of(t, s)
    inner = t[s:e].replace(' ZPanel.ZIndex="8">', '>', 1)
    inner = inner.replace('\n', '\n    ')
    t = (t[:line] + f'{ind}<Grid Style="{{StaticResource VCCC_Style_BootHide}}" IsHitTestVisible="False" ZPanel.ZIndex="8"> <!-- boot hold -->\n'
         + f'{ind}    {inner}\n{ind}</Grid>' + t[e:])
    return t.replace('\n', nl)


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = edit(raw.decode('utf-8-sig'))
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(src, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={src}'],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('boot hold: boot screen fades after 1.2 s of moving; blips no longer skip it')


if __name__ == '__main__':
    main()
