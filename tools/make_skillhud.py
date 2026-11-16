"""Build VCCC-SkillHUD: the skill-chain popup stays put in one slot.

Stock, each new skill slides up into view (+-64 px) while the old one slides out,
and the whole score block wobbles on top of that (NoiseOffset rotate/translate).
Lively for one skill, seasick by the twentieth. Here everything stays in place:
skill entries cross-fade in their slot instead of sliding (the outgoing one fades
out), the chain score and multiplier don't bounce in from below, and the score
block doesn't shake. The scale pulse when points land stays.

Only TranslateTransform.Y animations that use the slide offsets are touched, so
the chain-cancel "fall" and the final-score pop are exactly as stock.

Usage: python -I tools/make_skillhud.py <stock UI.zip> <out .xaml>
"""
import re
import sys
import zipfile
import xml.dom.minidom

ENTRY = 'Controls/HUDSkillControl.xaml'
OFFSETS = ('{StaticResource A_Double_SkillsPanel_PositiveYOffset}',
           '{StaticResource A_Double_SkillsPanel_NegativeYOffset}')
SLIDERS = ('SkillPanelA', 'SkillPanelB', 'ChainScorePanel', 'ChainMultiplier')
PANELS = ('SkillPanelA', 'SkillPanelB')
YPROP = 'Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[3].(TranslateTransform.Y)"'
OPROP = 'Storyboard.TargetProperty="(UIElement.Opacity)"'
FADE = '0:0:0.15'

BLOCK = re.compile(r'(?P<indent>[ \t]*)<DoubleAnimationUsingKeyFrames (?P<attrs>[^>]*)>(?P<body>.*?)</DoubleAnimationUsingKeyFrames>', re.S)
KEY = re.compile(r'<(?P<kind>Easing|Discrete|Linear)DoubleKeyFrame KeyTime="(?P<t>[^"]+)" Value="(?P<v>[^"]+)"')
BOARD = re.compile(r'<(?:local:UI)?Storyboard x:Key="(?P<key>[^"]+)".*?</(?:local:UI)?Storyboard>', re.S)


def target(attrs):
    m = re.search(r'Storyboard.TargetName="([^"]+)"', attrs)
    return m.group(1) if m else None


def fix_board(board, log):
    """One storyboard: flatten the slide keyframes to 0, and where a panel was being
    pushed out of view, hide it in place instead. Animated exits become a cross-fade with
    the other panel; single-keyframe ones just go to opacity 0."""
    key = BOARD.match(board).group('key')
    # opacity animations already in this storyboard, per target
    has_opacity = {target(m.group('attrs')) for m in BLOCK.finditer(board) if OPROP in m.group('attrs')}

    def repl(m):
        attrs, body, ind = m.group('attrs'), m.group('body'), m.group('indent')
        name = target(attrs)
        if YPROP not in attrs or name not in SLIDERS or not any(o in body for o in OFFSETS):
            return m.group(0)
        keys = list(KEY.finditer(body))
        final = keys[-1].group('v')
        new_body = re.sub(r'(DoubleKeyFrame KeyTime="[^"]+" Value=")[^"]+(")', r'\g<1>0\2', body)
        out = f'{ind}<DoubleAnimationUsingKeyFrames {attrs}>{new_body}</DoubleAnimationUsingKeyFrames>'
        what = 'still'
        if name in PANELS and final in OFFSETS:
            # this panel was being pushed out of view: fade it out in place instead
            if name in has_opacity:
                raise SystemExit(f'{key}: {name} already has an opacity animation; refusing to double it')
            inner = ind + '    '
            if len(keys) == 1:
                frames = f'{inner}<DiscreteDoubleKeyFrame KeyTime="{keys[0].group("t")}" Value="0"/>\n'
            else:
                # quick cross-fade so the two entries barely overlap
                frames = (f'{inner}<EasingDoubleKeyFrame KeyTime="{keys[0].group("t")}" Value="1"/>\n'
                          f'{inner}<EasingDoubleKeyFrame KeyTime="{FADE}" Value="0"/>\n')
                faded.append(name)
            out += (f'\n{ind}<DoubleAnimationUsingKeyFrames {OPROP} Storyboard.TargetName="{name}">\n'
                    f'{frames}{ind}</DoubleAnimationUsingKeyFrames>')
            has_opacity.add(name)
            what = 'still + fade out'
        log.append(f'{key:55} {name:16} {what}')
        return out

    faded = []
    board = BLOCK.sub(repl, board)
    # the entry taking over fades in over the same time instead of popping on
    for name in faded:
        other = PANELS[1 - PANELS.index(name)]
        snap = re.compile(r'(<DoubleAnimationUsingKeyFrames ' + re.escape(OPROP) + r' Storyboard.TargetName="' + other +
                          r'">\s*)<EasingDoubleKeyFrame KeyTime="0:0:0.0" Value="1"/>')
        m = snap.search(board)
        if not m:
            raise SystemExit(f'{key}: no snap-on opacity for {other}')
        ind = re.search(r'\n([ \t]*)$', m.group(1)).group(1)
        board = board[:m.start()] + m.group(1) + (
            f'<EasingDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>\n{ind}'
            f'<EasingDoubleKeyFrame KeyTime="{FADE}" Value="1"/>') + board[m.end():]
        log.append(f'{key:55} {other:16} fade in')
    return board


def build(src):
    log = []
    text = BOARD.sub(lambda m: fix_board(m.group(0), log), src)

    # No wobble on the score block. The transforms stay, just unbound, so anything that
    # addresses TransformGroup children by index still lands on the right one.
    noise = ('<RotateTransform Angle="{HUDDataBinding NoiseOffsetAngle}"/>',
             '<TranslateTransform X="{HUDDataBinding NoiseOffsetX}" Y="{HUDDataBinding NoiseOffsetY}"/>')
    for n in noise:
        if text.count(n) != 1:
            raise SystemExit(f'expected one {n!r}, found {text.count(n)}')
    text = text.replace(noise[0], '<RotateTransform/>').replace(noise[1], '<TranslateTransform/>')
    log.append('TopBounds: NoiseOffset rotate/translate removed')
    return text, log


def main():
    raw = zipfile.ZipFile(sys.argv[1]).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    src = raw.decode('utf-8-sig')
    out, log = build(src)
    if '\r\n' in src:  # keep the stock line endings
        out = out.replace('\r\n', '\n').replace('\n', '\r\n')
    print('\n'.join(log))
    n_panel = sum('fade out' in l for l in log)
    if n_panel == 0:
        raise SystemExit('nothing changed: layout of HUDSkillControl.xaml is not what this script expects')
    try:
        xml.dom.minidom.parseString(out.encode('utf-8'))
        print('strict XML parse: OK')
    except Exception as e:  # stock XAML isn't always strict XML; only fail if stock parses
        try:
            xml.dom.minidom.parseString(src.encode('utf-8'))
        except Exception:
            print(f'strict XML parse: n/a (stock does not parse either: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    with open(sys.argv[2], 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))
    print(f'wrote {sys.argv[2]}')


if __name__ == '__main__':
    main()
