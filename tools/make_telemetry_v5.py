r"""Telemetry round 5: camber row removed, changing values purple, a gear-change pulse on the gate.

- Removes the CAMBER row that make_telemetry_v4.py added (the block marked 'vibeLiNK telemetry v4: camber').
- The live value template (VCCC_Template_TeleValue) is purple, so every changing number is purple.
  The pedal values already use the purple amber template, so they stay as they are.
- Each gate spot gets a short ring pulse when the gear changes to it (a DataTrigger EnterAction, so it
  fires on the change, not while the gear sits still). Scale 1 -> 2.4 and fade, 0.45 s, then it stops.

Runs on every mods\*\mediapc\UI\Scenes\Anthem\A_Telemetry.xaml that has the panel. Refuses a second run.

python -I tools/make_telemetry_v5.py
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERN = os.path.join(ROOT, 'mods', '*', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
CAMBER_RE = re.compile(r'[ \t]*<Grid Height="21\.5"> <!-- vibeLiNK telemetry v4: camber.*?</Grid>\r?\n', re.S)
PULSE_KEY = 'x:Key="VCCC_Gear_Pulse"'
PULSE = '''        <Storyboard x:Key="VCCC_Gear_Pulse"> <!-- vibeLiNK telemetry v5: ring pulse on a gear change -->
            <DoubleAnimation Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleX)" From="1" To="2.4" Duration="0:0:0.45" FillBehavior="Stop"/>
            <DoubleAnimation Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleY)" From="1" To="2.4" Duration="0:0:0.45" FillBehavior="Stop"/>
            <DoubleAnimation Storyboard.TargetProperty="Opacity" From="0.9" To="0" Duration="0:0:0.45" FillBehavior="Stop"/>
        </Storyboard>
'''
KNOB_START = '<Style x:Key="VCCC_Style_TeleGateKnob" TargetType="{x:Type Grid}">'
GEAR_TRIG_RE = re.compile(
    r'(<DataTrigger Binding="\{Binding Gear\}" Value="[^"]+">'
    r'<Setter Property="Opacity" Value="1"/>(?:<Setter [^>]+/>)*)(</DataTrigger>)'
)


def patch(t):
    t, n_camber = CAMBER_RE.subn('', t)
    # the live value template: white -> purple (the template is the first Color after its key)
    key = 'x:Key="VCCC_Template_TeleValue"'
    i = t.find(key)
    n_value = 0
    if i >= 0:
        j = t.find('Color="#FFFFFFFF"', i, i + 500)
        if j >= 0:
            t = t[:j] + 'Color="#FF9B30FF"' + t[j + len('Color="#FFFFFFFF"'):]
            n_value = 1
    if KNOB_START not in t:
        raise SystemExit('gate knob style not found')
    if PULSE_KEY in t:
        raise SystemExit('already applied (pulse storyboard present)')
    # storyboard goes in front of the knob style; the knob gets a scale transform and its gear triggers play it
    t = t.replace(KNOB_START, PULSE + '        ' + KNOB_START, 1)
    t = t.replace('<Setter Property="Opacity" Value="0"/>\n            <Style.Triggers>',
                  '<Setter Property="Opacity" Value="0"/>\n'
                  '            <Setter Property="RenderTransformOrigin" Value="0.5,0.5"/>\n'
                  '            <Setter Property="RenderTransform"><Setter.Value><ScaleTransform/></Setter.Value></Setter>\n'
                  '            <Style.Triggers>', 1)
    # Keep the trigger's implicit Setters collection contiguous in XAML.
    t, n_gear = GEAR_TRIG_RE.subn(
        lambda m: m.group(1) +
        '<DataTrigger.EnterActions><BeginStoryboard Storyboard="{StaticResource VCCC_Gear_Pulse}"/></DataTrigger.EnterActions>' +
        m.group(2),
        t,
    )
    return t, n_camber, n_value, n_gear


def main():
    files = sorted(glob.glob(PATTERN))
    if not files:
        raise SystemExit('no A_Telemetry.xaml under mods\\*\\mediapc found')
    for f in files:
        with open(f, encoding='utf-8') as fh:
            src = fh.read()
        try:
            out, nc, nv, ng = patch(src)
        except SystemExit as e:
            print(f'skip {os.path.relpath(f, ROOT)}: {e}')
            continue
        with open(f, 'w', encoding='utf-8', newline='') as fh:
            fh.write(out)
        print(f'{os.path.relpath(f, ROOT)}: camber rows {nc}, value template {nv}, gear triggers {ng}')


if __name__ == '__main__':
    main()
