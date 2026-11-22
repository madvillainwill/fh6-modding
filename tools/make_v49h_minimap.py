"""v4.9h on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

- No more boot replay on unpause: the "car change" hook (Binding.TargetUpdated on the speedo's rev numbers / redline)
  also fires every time the HUD is rebuilt, and the game rebuilds it on every unpause, so there's no way to tell a car
  change from a pause. Every TargetUpdated trigger goes; the chips just sit online. The idle recalibrating screen and
  its OFFLINE dropouts don't use this hook and stay. The 'moving = jump to online' seeks that pointed at those
  storyboards go too.
- ViBELiNK tag 7 units left (14 -> 7), so its underline starts where the GPS / COMMS / LINK boxes start.
- The fake trail behind my arrow is gone (it's drawn on screen, so it could only ever be a straight line) and a faint
  amber glow sits around the arrow instead. My arrow never moves on screen (the map turns under it), so three soft
  amber circles at that spot do it. If it lands a bit off the arrow, GLOW_TOP is the number to nudge.

python -I tools/make_v49h_minimap.py [zip]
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
MARK = 'v4.9h'
TRIGGER = re.compile(r'[ \t]*<EventTrigger RoutedEvent="Binding\.TargetUpdated">.*?</EventTrigger>[^\n]*\n', re.S)
ACTION = re.compile(r'[ \t]*<(?:Seek|Stop|Pause|Resume|Remove|SkipStoryboardToFill)Storyboard\b[^>]*'
                    r'BeginStoryboardName="VCCC_Style_\w+_Car"[^>]*/>[^\n]*\n')
EMPTY = re.compile(r'[ \t]*<(\w+)\.(?:Enter|Exit)Actions>\s*</\1\.(?:Enter|Exit)Actions>[^\n]*\n')
TAG_OLD = '''                          Margin="14,10,0,0"> <!-- VCCC 43: top of the navi stack -->'''
TAG_NEW = '''                          Margin="7,10,0,0"> <!-- top of the navi stack; the underline lines up with the boxes below (v4.9h) -->'''
TRAIL = re.compile(r'[ \t]*<!-- fake trail straight down behind my arrow[^\n]*\n[ \t]*<StackPanel Style="\{StaticResource VCCC_Style_Trail\}".*?</StackPanel>\n', re.S)
GLOW_SIZE = 70
GLOW_TOP = 457          # the trail started right under my arrow at 515; the arrow's centre sits ~23 above that
GLOW = f'''                <!-- faint amber glow around my arrow ({MARK}); the arrow stays put on screen, the map turns under it -->
                <Grid Grid.Column="0" Grid.Row="1" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,{GLOW_TOP},0,0" Width="{GLOW_SIZE}" Height="{GLOW_SIZE}" IsHitTestVisible="False">
                    <local:FZMaterial Preset="{{Roundtangle CornerRadius=35}}" Width="70" Height="70" Color="#14FFB000"/>
                    <local:FZMaterial Preset="{{Roundtangle CornerRadius=25}}" Width="50" Height="50" Color="#1CFFB000"/>
                    <local:FZMaterial Preset="{{Roundtangle CornerRadius=17}}" Width="34" Height="34" Color="#26FFB000"/>
                </Grid>
'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49h_minimap: already applied')
    t, n = TRIGGER.subn('', t)
    if n == 0 or 'Binding.TargetUpdated' in t:
        raise SystemExit(f'car-change triggers: removed {n}, {t.count("Binding.TargetUpdated")} left')
    t, k = ACTION.subn('', t)
    t = EMPTY.sub('', t)
    if '_Car"' in t:
        raise SystemExit('a reference to a removed car-change storyboard is left')
    if t.count(TAG_OLD) != 1:
        raise SystemExit(f'tag margin found {t.count(TAG_OLD)} times')
    t = t.replace(TAG_OLD, TAG_NEW)
    t, g = TRAIL.subn(GLOW, t)
    if g != 1:
        raise SystemExit(f'trail found {g} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {n} car-change triggers and {k} seeks removed, tag moved to 7, trail swapped for a glow')


if __name__ == '__main__':
    main()
