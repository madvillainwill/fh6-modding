"""HUD layout tweaks on top of VCCC-DarkMode's loose HUD files. Rerun after
tools/rebase_darkmode.py, then rebuild DarkMode-Dim (tools/make_darkmode_dim.ps1).

The player list (mini leaderboard: convoy / session / race positions) moves from the
top right to the LEFT edge, just above the ForzaLink/minimap block. It's anchored at
the bottom so a longer list grows upward, away from the map, and its rows are
left-aligned. The Eliminator car-grade widget it used to share a stack with stays put.

Both dot-spinner colours (A_Color_LoadingSpinner_Default / _Dark) go neon pink. The
yellow-green spinner on loading screens isn't one of them; that lives in
Shared_LoadingScreens.xaml and belongs to tools/make_loadinglogo_xaml.ps1 -SpinnerColor.

Safe to rerun: a list that was already moved gets put back first, so you never end up
with two.

Layout for minimap build 30 (442x1200): column 2 (x 473) bottom up = skill box 40..300, banner 330, player list 640.
Build 29's layout was (340x720, LINK menu above the map again): column 1, bottom up =
map (7..727), LINK row + the LINK menu's slot (..947), location banner (960, ~300 tall), player
list (1275 up). Column 2 (x 371) = the skill feed box (40..300). The whole left column is ~1640
units tall with a long list, so it fits the user's 66% HUD (screen = 1636 units) but not 100%
(1080). Build 28's defaults were list 540, banner 371/290, skill 371/410.

python -I tools/make_hud_layout.py [--bottom 540] [--left -4] [--spinner '#FFFF2BD6']
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
MARK = 'VCCC layout:'
NL = chr(10)   # the edits work on LF text (rw() converts back)


def rw(rel, fn):
    p = os.path.join(UI, *rel.split('/'))
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t2 = fn(t.replace('\r\n', '\n'))
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8'))


def once(t, old, new, what):
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1 match, found {n}')
    return t.replace(old, new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bottom', type=int, default=864, help='HUD units above the screen bottom: 708 = just over LINK, + 156 for the thin chat / LINK option set over it')
    ap.add_argument('--left', type=int, default=7, help='convoy list left edge, units (7 = the header bar lines up with the minimap frame)')
    ap.add_argument('--list-width', type=float, default=290, help='convoy row width before --list-scale (stock 350; narrower so the icons sit near the names, user 2026-11-17)')
    ap.add_argument('--act-corner', type=int, default=7, help='location banner: top-right, units from the top and right edges (the map block sits 7 from its corner)')
    ap.add_argument('--act-top', type=int, default=58, help='location banner: units from the top (51 below the corner, ~50 px at a 66% HUD, so it clears the region title)')
    ap.add_argument('--act-left', type=int, default=491, help='location banner: units from the left (left column; its text has ~12 units of padding; stock 25)')
    ap.add_argument('--act-bottom', type=int, default=330, help='location banner: units above the screen bottom (just above the LINK menu slot; stock 740)')
    ap.add_argument('--skill-left', type=int, default=7, help='skill feed box: units from the left (second column)')
    ap.add_argument('--skill-bottom', type=int, default=40, help='skill feed box: units above the screen bottom (the second column is otherwise empty)')
    ap.add_argument('--skill-height', type=int, default=260, help='skill feed box height; the skill controls sit at its top (tools/make_skill_left.py --left 0 --top 6)')
    ap.add_argument('--night', type=float, default=0.7, help='whole HUD opacity while the headlights are on (night); 1 = off')
    ap.add_argument('--list-scale', type=float, default=0.9, help='player / convoy list size (1 = stock; 0.95, then 0.9 to sit under LINK and the map tag in size)')
    ap.add_argument('--row-height', type=float, default=30, help='convoy list row height (stock 36)')
    ap.add_argument('--feed-left', type=int, default=7, help='info feed (joined the convoy etc.): units from the left')
    ap.add_argument('--feed-top', type=int, default=250, help='info feed: units from the top (under the skill feed, which ends ~231)')
    ap.add_argument('--feed-scale', type=float, default=0.75, help='info feed size')
    ap.add_argument('--notif-right', type=int, default=30, help='notifications (announcements, minor, major): top-right, units from the right')
    ap.add_argument('--announce-top', type=int, default=40, help='announcements (X joined the convoy...): units from the top')
    ap.add_argument('--minor-top', type=int, default=120, help='minor notifications: units from the top')
    ap.add_argument('--major-top', type=int, default=200, help='major notifications: units from the top')
    ap.add_argument('--announce-scale', type=float, default=0.75, help='announcement size')
    ap.add_argument('--speedo-in', type=int, default=0, help='speedometer: extra units in from the right edge (0 = in the corner)')
    ap.add_argument('--speedo-scale', type=float, default=1.2, help='speedometer size, grown from its bottom-right corner (1 = stock)')
    ap.add_argument('--skill-top', type=int, default=36, help='skill feed at the top-left, this far from the top (-1 = bottom-anchored box instead)')
    ap.add_argument('--skill-scale', type=float, default=0.75, help='skill feed size when at the top-left')
    ap.add_argument('--spinner', default='#FFFF2BD6', help='colour of every dot spinner (DarkMode had white / grey)')
    a = ap.parse_args()
    if a.skill_top is not None and a.skill_top < 0:
        a.skill_top = None

    def hud(t):
        if MARK in t:
            t = re.sub(r'\n[ \t]*<!-- VCCC layout: player list.*?-->\n[ \t]*<local:HUDMiniLeaderboardControl [^\n]*?(?:/>|>.*?</local:HUDMiniLeaderboardControl>)', '', t, flags=re.S)
            t = t.replace('                <StackPanel>\n                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n                </StackPanel>',
                          '                <StackPanel>\n                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n                    <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" />\n                </StackPanel>')
        old = ('                <StackPanel>\n'
               '                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n'
               '                    <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" />\n'
               '                </StackPanel>')
        new = ('                <StackPanel>\n'
               '                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n'
               '                </StackPanel>\n'
               f'                <!-- {MARK} player list on the left, above the ForzaLink/minimap block, growing upward (tools\\make_hud_layout.py) -->\n'
               + (f'                <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{a.left},0,0,{a.bottom}" />'
                  if a.list_scale == 1 else
                  f'                <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{a.left},0,0,{a.bottom}" RenderTransformOrigin="0,1">\n'
                  f'                    <local:HUDMiniLeaderboardControl.RenderTransform><ScaleTransform ScaleX="{a.list_scale:g}" ScaleY="{a.list_scale:g}"/></local:HUDMiniLeaderboardControl.RenderTransform> <!-- {MARK} bigger text -->\n'
                  '                </local:HUDMiniLeaderboardControl>'))
        t = once(t, old, new, 'A_Hud player list')
        # the location banner ("Yashiki House / OWNED / Enter House"): stock 25,740 up the left edge;
        # now the top-right corner, as far from that corner as the map block is from its own (user 2026-11-17)
        act = (f'<local:HUDActivationControl x:Name="HUDStatusActivation" HUDData.Type="HUDStatusActivation" HorizontalAlignment="Right" '
               f'VerticalAlignment="Top" Margin="0,{a.act_top},{a.act_corner},0"/>')
        t, n = re.subn(r'<local:HUDActivationControl x:Name="HUDStatusActivation" [^\n]*?/>', lambda m: act, t)
        if n != 1:
            raise SystemExit(f'activation banner: found {n}')
        # the skill feed: a fixed-height box anchored at the bottom, so it keeps its place next to
        # the map at any HUD scale (a top margin drifts away from the bottom block as the scale drops)
        if a.skill_top is not None:   # top-left kill-feed style, smaller
            grid = (f'<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Top" Height="{a.skill_height}" '
                    f'Margin="{a.skill_left},{a.skill_top},0,0" RenderTransformOrigin="0,0"> <!-- {MARK} skill feed box, top-left feed -->'
                    f'<Grid.RenderTransform><ScaleTransform ScaleX="{a.skill_scale:g}" ScaleY="{a.skill_scale:g}"/></Grid.RenderTransform>')
        else:
            grid = (f'<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Bottom" Height="{a.skill_height}" '
                    f'Margin="{a.skill_left},0,0,{a.skill_bottom}"> <!-- {MARK} skill feed box, second column -->')
        t, n = re.subn(r'<Grid x:Name="HUDSkill"[^>]*>(?: <!-- VCCC layout: skill feed box[^<]*?-->)*(?:<Grid\.RenderTransform>.*?</Grid\.RenderTransform>)?',
                       lambda m: grid, t, flags=re.S)
        if n != 1:
            raise SystemExit(f'skill grid: found {n}')
        # every notification (announcements, minor and major) top-right, stacked, smaller (user 2026-11-17)
        for ctl, typ, top, tag in (('HUDAnnouncementControl', 'HUDStatusAnnouncement', a.announce_top, 'announcements'),
                                   ('HUDMinorNotificationControl', 'HUDStatusMinorNotification', a.minor_top, 'minor notifications'),
                                   ('HUDMajorNotificationControl', 'HUDStatusMajorNotification', a.major_top, 'major notifications')):
            el = (f'<local:{ctl} HUDData.Type="{typ}" HorizontalAlignment="Right" VerticalAlignment="Top" '
                  f'Margin="0,{top},{a.notif_right},0" RenderTransformOrigin="1,0">'
                  f'<local:{ctl}.RenderTransform><ScaleTransform ScaleX="{a.announce_scale:g}" ScaleY="{a.announce_scale:g}"/>'
                  f'</local:{ctl}.RenderTransform></local:{ctl}> <!-- VCCC layout: {tag} top-right -->')
            t, n = re.subn(r'<local:' + ctl + r' HUDData\.Type="' + typ + r'"(?: />|[^>]*>.*?</local:' + ctl + r'>(?: <!-- VCCC layout: [a-z ]+ (?:top-right|left) -->)?)',
                           lambda m, el=el: el, t, flags=re.S)
            if n != 1:
                raise SystemExit(f'{tag}: found {n}')
        # speedometer bigger, scaled from its bottom-right corner so it stays in the corner
        sp = ('<local:HUDSpeedometerControl HUDData.Type="HUDStatusSpeedometer" x:Name="VCCC_Speedo" VerticalAlignment="Bottom" HorizontalAlignment="Right" '
              f'Margin="0,0,{a.speedo_in},0" '
              f'RenderTransformOrigin="1,1" Visibility="{{Binding IsSpeedoVisible, RelativeSource={{RelativeSource AncestorType=Page}}, '
              'Converter={StaticResource A_FZBooleanToVisibilityConverter}}">'
              f'<local:HUDSpeedometerControl.RenderTransform><ScaleTransform ScaleX="{a.speedo_scale:g}" ScaleY="{a.speedo_scale:g}"/>'
              '</local:HUDSpeedometerControl.RenderTransform></local:HUDSpeedometerControl> <!-- VCCC layout: speedo size -->')
        t, n = re.subn(r'<local:HUDSpeedometerControl HUDData\.Type="HUDStatusSpeedometer"(?:[^>]*?/>|[^>]*>.*?</local:HUDSpeedometerControl>(?: <!-- VCCC layout: speedo size -->)?)',
                       lambda m: sp, t, flags=re.S)
        if n != 1:
            raise SystemExit(f'speedometer: found {n}')
        # night: the whole HUD dims while the headlights are on (the speedo's AreHeadlightsOn; auto lights come on at night)
        t = re.sub(r'\n *<Grid\.Style><Style TargetType="Grid"><Setter Property="Opacity" Value="1"/>.*?</Grid\.Style> <!-- VCCC layout: night dim -->', '', t, flags=re.S)
        if a.night < 1:
            sf = '<Grid x:Name="AdjustableSafeFrame"\n                  Margin="{Binding SafeFrameMargin}">'
            t = once(t, sf, sf + '\n                <Grid.Style><Style TargetType="Grid"><Setter Property="Opacity" Value="1"/><Style.Triggers>'
                     '<DataTrigger Binding="{Binding DataContext.AreHeadlightsOn, ElementName=VCCC_Speedo}" Value="True">'
                     f'<Setter Property="Opacity" Value="{a.night:g}"/></DataTrigger></Style.Triggers></Style></Grid.Style> <!-- VCCC layout: night dim -->',
                     'safe frame')
        # the spinning skill token / multiplier above the score sat over the skill feed: hidden (user 2026-11-17)
        tok = '<local:HUDSkillTokenControl HUDData.Type="HUDStatusSkillToken" Visibility="Collapsed"/> <!-- VCCC layout: skill token hidden -->'
        t, n = re.subn(r'<local:HUDSkillTokenControl HUDData\.Type="HUDStatusSkillToken"[^>]*/>(?: <!-- VCCC layout: skill token hidden -->)?', lambda m: tok, t)
        if n != 1:
            raise SystemExit(f'skill token: found {n}')
        # the map's SIGNAL RECALIBRATING screen only runs while the car stands still: hand it the speedo's
        # SpeedLessOrEqualOne flag (the map's own data has no speed); read in HUDAnnaControl via BindingProxy.A
        anna = ('<local:HUDAnnaControl HUDData.Type="HUDStatusAnna" local:BindingProxy.A="{Binding DataContext.SpeedLessOrEqualOne, '
                'ElementName=VCCC_Speedo}"/> '
                '<!-- VCCC layout: map knows when the car is stopped -->')
        # (a car-change hook via B / C = the speedo's rev list / redline was removed 2026-11-17: in estates the boot kept replaying)
        t, n = re.subn(r'<local:HUDAnnaControl HUDData\.Type="HUDStatusAnna"[^>]*/>(?: <!-- VCCC layout: map knows when the car is stopped(?: / changed)? -->)?',
                       lambda m: anna, t)
        if n != 1:
            raise SystemExit(f'map control: found {n}')
        # info feed ("X joined the convoy" etc.): from bottom-left (over the map) to top-left under the skill feed, smaller
        feed = (f'<local:HUDInfoFeedControl HUDData.Type="HUDStatusInfoFeed" HorizontalAlignment="Left" VerticalAlignment="Top" '
                f'Margin="{a.feed_left},{a.feed_top},0,0" RenderTransformOrigin="0,0">'
                f'<local:HUDInfoFeedControl.RenderTransform><ScaleTransform ScaleX="{a.feed_scale:g}" ScaleY="{a.feed_scale:g}"/>'
                '</local:HUDInfoFeedControl.RenderTransform></local:HUDInfoFeedControl> <!-- VCCC layout: info feed top-left -->')
        t, n = re.subn(r'<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"(?: />|[^>]*>.*?</local:HUDInfoFeedControl>(?: <!-- VCCC layout: info feed top-left -->)?)',
                       lambda m: feed, t, flags=re.S)
        if n != 1:
            raise SystemExit(f'info feed: found {n}')
        return t

    def lb(t):
        s = t.index('<Grid x:Name="PART_LayoutRoot">')
        head, body = t[:s], t[s:]
        reps = [
            ('<Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Right" VerticalAlignment="Top">',
             '<Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Left" VerticalAlignment="Top"> <!-- VCCC layout: left-aligned (list sits on the left) -->'),
            ('<StackPanel Orientation="Vertical" IsItemsHost="True" HorizontalAlignment="Right"/>',
             '<StackPanel Orientation="Vertical" IsItemsHost="True" HorizontalAlignment="Left"/>'),
        ]
        for old, new in reps:
            if new in body:
                continue
            body = once(body, old, new, 'leaderboard ' + old[:40])
        # the stack around the list, then the rows' own container style
        for old, new in (('<StackPanel HorizontalAlignment="Right" VerticalAlignment="Top">\n', '<StackPanel HorizontalAlignment="Left" VerticalAlignment="Top">\n'),):
            if body.count(old) == 1:
                body = body.replace(old, new)
            elif body.count(new) != 1:
                raise SystemExit('leaderboard list stack not found')
        i = body.index('<local:CommonListBox.ItemContainerStyle>')
        j = body.index('</local:CommonListBox.ItemContainerStyle>', i)
        seg = body[i:j].replace('<Setter Property="HorizontalAlignment" Value="Right"/>', '<Setter Property="HorizontalAlignment" Value="Left"/>', 1)
        body = body[:i] + seg + body[j:]
        # thin black edge on names, scores and times so the list reads on any background (fonts stay: gamertags
        # need the game's font fallback for non-Latin names)
        if 'VCCC_Effect_TextEdge' not in head:
            res = '    <UserControl.Resources>' + NL + '        <ResourceDictionary>' + NL
            head = once(head, res, res + '            <DropShadowEffect x:Key="VCCC_Effect_TextEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'
                        ' <!-- VCCC layout: text edge -->' + NL, 'leaderboard resources')
            for key in ('A_Style_FZTextBlock_MiniLeaderboardText', 'A_Style_FZText_MiniLeaderboard_Score'):
                m = re.search(r'<Style x:Key="' + key + r'"[^>]*>' + NL, head)
                if not m:
                    raise SystemExit(f'{key} not found')
                head = (head[:m.end()] + '                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}" /> <!-- VCCC layout -->'
                        + NL + head[m.end():])
        # tighter rows: a local row height (shadows Shared_Hud's 36) and less gap between rows
        head = re.sub(r'\n *<System:Double x:Key="A_Double_HUDMiniLeaderboard_RowHeight">[\d.]+</System:Double> <!-- VCCC layout: row height -->', '', head)
        res = '    <UserControl.Resources>' + NL + '        <ResourceDictionary>' + NL
        head = once(head, res, res + f'            <System:Double x:Key="A_Double_HUDMiniLeaderboard_RowHeight">{a.row_height:g}</System:Double>'
                    ' <!-- VCCC layout: row height -->' + NL, 'leaderboard row height')
        # wider rows so the header bar and the car icons span the map block's width (user 2026-11-17: line them up);
        # every row / text width moves by the same amount from its stock value
        d = a.list_width - 350
        for key, stock in (('RowWidth', 350), ('ConvoyRowWidth', 350), ('Score_RowWidth', 388), ('Time_RowWidth', 400),
                           ('TextWidth', 272), ('TextWidth_WithScore', 240), ('TextWidth_WithTime', 224)):
            head, n = re.subn(r'(<System:Double x:Key="A_Double_MiniLeaderboard_' + key + r'">)[\d.]+(</System:Double>)',
                              lambda m, v=stock + d: m.group(1) + f'{v:g}' + m.group(2), head)
            if n != 1:
                raise SystemExit(f'leaderboard {key}: found {n}')
        head, n = re.subn(r'(<Thickness x:Key="A_Thickness_LeaderboardItemMargin">)[^<]*(</Thickness>)', r'\g<1>0,0,0,1\g<2>', head)
        if n != 1:
            raise SystemExit(f'leaderboard item margin: found {n}')
        return head + body

    def colours(t):
        # every dot spinner (HUD save icon, menus, "connecting...") draws from these two keys
        for key in ('A_Color_LoadingSpinner_Default', 'A_Color_LoadingSpinner_Dark'):
            t, n = re.subn(r'(<Color x:Key="' + key + r'">)#[0-9A-Fa-f]{8}(</Color>)', r'\g<1>' + a.spinner + r'\g<2>', t)
            if n != 1:
                raise SystemExit(f'{key}: found {n}')
        return t

    rw('Scenes/Anthem/A_Hud.xaml', hud)
    rw('Controls/HUDMiniLeaderboardControl.xaml', lb)
    rw('Resources/Anthem/Global_Colors.xaml', colours)
    print(f'player list -> left, {a.bottom} units up; spinners {a.spinner}')


if __name__ == '__main__':
    main()
