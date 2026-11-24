"""Convoy list + JOINED CONVOY box, round 3 (after make_convoy_popup.py): same tidy-up as navi v7e.

  borders  thin black edge (1 unit on screen) on every convoy row and on the pop-up, instead of grey / violet
  bigger   names 10 -> 12 on screen, pop-up text 10 -> 12
  order    the game sorts the convoy alphabetically, so a new player lands mid-list: the pop-up now sits right above
           the map (one grid line up) and the list stacks up from one gap above the pop-up (no more hanging top)

Refuses to run twice.  python -I tools/make_convoy_v2.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK convoy v2'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver']
CONTROL = os.path.join('mediapc', 'UI', 'Controls', 'HUDMiniLeaderboardControl.xaml')
POPUP = os.path.join('mediapc', 'UI', 'Controls', 'NotificationPopupControl.xaml')
HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
LAYER = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_NotificationLayer.xaml')
K = 0.88   # the pop-up's own shrink


def load(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n'), raw.startswith(b'\xef\xbb\xbf'), '\r\n' in t


def save(p, t, bom, crlf):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def control(t):
    if MARK in t or 'vibeLiNK convoy hang' not in t:
        raise SystemExit('already applied, or make_convoy_hang.py missing')
    i = t.index('x:Key="VCCC_Preset_ConvoyEdge"')
    j = t.index('Thickness="3.125"/>', i)
    t = t[:j] + f'Thickness="1"/> <!-- {MARK}: hairline -->' + t[j + len('Thickness="3.125"/>'):]
    i = t.index('x:Key="VCCC_Style_FZTextBlock_ConvoyName"')
    j = t.index('<Setter Property="CapHeight" Value="10" />', i)
    t = t[:j] + '<Setter Property="CapHeight" Value="12" />' + t[j + len('<Setter Property="CapHeight" Value="10" />'):]
    t = once(t, '<Setter Property="MinHeight" Value="238.375"/>', '<Setter Property="MinHeight" Value="0"/>')   # list grows up from the bottom again
    return once(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#59FFFFFF"/>',
                '<local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#FF000000"/>')


LIFT = 75 + 3.125   # pop-up box + the box gap


def hud(t):
    if 'TranslateTransform X="-3.95" Y="34"/>' not in t:
        raise SystemExit('convoy nudge not as expected (already applied?)')
    return once(t, 'TranslateTransform X="-3.95" Y="34"/>', f'TranslateTransform X="-3.95" Y="{34 - LIFT:g}"/>')


def popup(t):
    if MARK in t or 'vibeLiNK convoy pop-up' not in t:
        raise SystemExit('already applied, or make_convoy_popup.py missing')
    size = f'{round(12 / K, 3):g}'
    t = once(t, '<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Default">11.36</System:Double> <!-- vibeLiNK type pass 2 -->',
             f'<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Default">{size}</System:Double> <!-- vibeLiNK type pass 2; {MARK}: 12 on screen -->')
    t = once(t, '<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Large">11.36</System:Double>',
             f'<System:Double x:Key="A_Double_NotificationPopup_TitleTextSize_Large">{size}</System:Double>')
    t = once(t, 'Thickness="3.551"/>', f'Thickness="{round(1 / K, 3):g}"/>')
    return once(t, 'Preset="{StaticResource VCCC_Preset_PopEdge}" Color="#FFC9A6FF"/>', 'Preset="{StaticResource VCCC_Preset_PopEdge}" Color="#FF000000"/>')


def main():
    jobs = []
    for th in THEMES:
        for rel, fn in ((CONTROL, control), (POPUP, popup), (HUD, hud)):
            p = os.path.join(ROOT, 'mods', th, rel)
            t, bom, crlf = load(p)
            jobs.append((p, fn(t), bom, crlf))
    t, bom, crlf = load(LAYER)
    jobs.append((LAYER, once(t, 'Width="212.625" Margin="0,0,0,1090.375">', 'Width="212.625" Margin="0,0,0,856">'), bom, crlf))   # pop-up: map top + 12
    for p, t, bom, crlf in jobs:
        save(p, t, bom, crlf)
        print('done:', p)


if __name__ == '__main__':
    main()
