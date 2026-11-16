"""Fresh README screenshot of the installer, drawn from the real menu output.

Runs Install-Mods' menu read-only (it lists, we send 'q'), takes the text and paints
it the way the console does: same colours the menu uses for the banner, sections,
statuses and descriptions, Consolas on a Windows Terminal-dark background. Saves a
PNG (default docs/menu.png). No screen-grabbing, so it looks the same on any box.

python -I tools/menu_screenshot.py [--out docs/menu.png] [--lang en] [--font-size 20]
"""
import argparse
import json
import os
import re
import subprocess
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLORS = {  # Windows console palette (Campbell)
    'Magenta': '#B4009E', 'DarkCyan': '#3A96DD', 'Green': '#13A10E', 'Cyan': '#61D6D6', 'Yellow': '#F9F1A5',
    'DarkYellow': '#C19C00', 'Gray': '#CCCCCC', 'DarkGray': '#767676', 'White': '#F2F2F2',
}
BG = '#0C0C0C'
# the menu strings we colour by, English as in Mod-Menu.ps1's $English; a translation overrides them
ENGLISH = {
    'label_installed': '[installed]', 'label_update': '[update ready]', 'label_broken': '[needs reinstall]',
    'tag_retired': 'retired', 'tagline': 'FH6 mod installer  //  install, remove, revert: one key each',
    'game_path': 'game: {0}', 'n_updated': '{0} file(s) changed in the mod since you installed it',
    'n_undone': '{0} file(s) undone by a game repair or update', 'legend_theme': 'T = next loading theme (now: {0})',
    'legend_fix': 'F = reinstall/update the {0} that need it    F! = same, no questions',
    'retired_hint': 'no longer offered: pick it to remove it (originals restored)',
    'retired_hint_variant': 'no longer offered: pick it to remove it (originals restored); or pick {0} or another version of it to switch',
    'prompt_choice': 'Choice',
}
# font and how wide one column is, in em; CJK gets a font that has the glyphs
FONTS = {
    'ja': ('C\\:/Windows/Fonts/msgothic.ttc', 0.5),   # monospaced; no_bitmap skips its 1-bit strikes
    'ko': ('C\\:/Windows/Fonts/malgun.ttf', 0.55),    # proportional, so columns only roughly line up
    'zh-Hans': ('C\\:/Windows/Fonts/msyh.ttc', 0.55),
}


def strings(lang):
    s = dict(ENGLISH)
    p = os.path.join(ROOT, 'scripts', 'lang', f'{lang}.json')
    if lang != 'en' and os.path.exists(p):
        try:
            tr = json.load(open(p, encoding='utf-8'))
            s.update({k: v for k, v in tr.items() if k in s and isinstance(v, str) and v})
        except ValueError:
            pass
    return s


def template(t):
    """'{0} file(s) undone...' -> regex matching the filled-in line"""
    return re.compile('^' + '.+'.join(re.escape(part) for part in re.split(r'\{\d+\}', t)) + '$')


def columns(s):
    return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)


def colour(line, in_banner, s):
    t = line.strip()
    if in_banner:
        return 'Magenta'
    if re.match(r'^\s+-- ', line):
        return 'DarkCyan'
    m = re.match(r'^\s*\d+\) (.*)$', line)
    if m:
        row = m.group(1)
        if row.endswith('(' + s['tag_retired'] + ')'):
            return 'DarkYellow'
        for key, c in (('label_installed', 'Green'), ('label_update', 'Cyan'), ('label_broken', 'Yellow')):
            if row.startswith(s[key]):
                return c
        return 'Gray'
    if template(s['n_updated']).match(t):
        return 'Cyan'
    if template(s['n_undone']).match(t):
        return 'Yellow'
    if template(s['retired_hint']).match(t) or template(s['retired_hint_variant']).match(t):
        return 'DarkYellow'
    if template(s['legend_theme']).match(t):
        return 'Magenta'
    if template(s['legend_fix']).match(t):
        return 'Cyan'
    if t == s['tagline'] or template(s['game_path']).match(t):
        return 'DarkGray'
    if re.match(r'^\s{7}\S', line):
        return 'DarkGray'
    return 'Gray'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'menu.png'))
    ap.add_argument('--lang', default='en')
    ap.add_argument('--font-size', type=int, default=20)
    a = ap.parse_args()
    env = dict(os.environ, FH6_LANG=a.lang)
    for k in [k for k in env if k.upper() == 'PSMODULEPATH']:
        env.pop(k)   # launched from pwsh, Windows PowerShell would load 7's modules and lose its own cmdlets
    # Out-String only writes once the menu has returned, after it has put the console encoding
    # back; starting the session on UTF-8 means "back" is UTF-8 too
    cmd = ("[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false; "
           f"& '{os.path.join(ROOT, 'scripts', 'Mod-Menu.ps1')}' *>&1 | Out-String -Width 200")
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                       input='q\n', capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    lines = r.stdout.replace('\r', '').split('\n')
    s = strings(a.lang)
    # keep the first screen: banner down to the Choice prompt
    start = next(i for i, l in enumerate(lines) if '__' in l)
    end = next((i for i in range(start, len(lines)) if lines[i].lstrip().startswith((s['prompt_choice'], 'Q ='))), len(lines) - 1)
    end = next((i for i in range(end, len(lines)) if s['prompt_choice'] in lines[i]), end)
    lines = lines[start:end]
    # the picture goes public: keep the game path, lose the drive/folder layout in front of it
    gp = template(s['game_path'])
    lines = [re.sub(r'[A-Za-z]:\\.*?(?=Forza Horizon)', '…\\\\', l) if gp.match(l.strip()) else l for l in lines]
    banner_end = next((i for i, l in enumerate(lines) if l.strip() == s['tagline']), None)
    if banner_end is None:
        banner_end = next(i for i, l in enumerate(lines) if '//' in l)
    fs = a.font_size
    lh = int(fs * 1.25)
    font, cell = FONTS.get(a.lang, ('C\\:/Windows/Fonts/consola.ttf', 0.55))
    flags = ':ft_load_flags=no_bitmap' if a.lang == 'ja' else ''
    width = int(max(columns(l.rstrip()) for l in lines) * fs * cell) + 2 * fs
    height = len(lines) * lh + 2 * fs
    filters = []
    textdir = os.path.join(ROOT, 'work', 'screenshot_lines')
    os.makedirs(textdir, exist_ok=True)
    for i, l in enumerate(lines):
        if not l.strip():
            continue
        p = os.path.join(textdir, f'{i:03d}.txt')
        open(p, 'w', encoding='utf-8').write(l.rstrip())       # textfile= sidesteps every escaping headache
        tp = p.replace('\\', '/').replace(':', '\\:')
        c = COLORS[colour(l, i < banner_end, s)]
        # y_align=font: every line sits on the same baseline grid, or a row of nothing but
        # underscores (the banner's top) gets hoisted up to its own glyph box
        filters.append(f"drawtext=fontfile='{font}'{flags}:textfile='{tp}':x={fs}:y={fs + i * lh}:y_align=font:fontsize={fs}:fontcolor={c}:expansion=none")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c={BG}:s={width}x{height}:d=1',
                    '-vf', ','.join(filters), '-frames:v', '1', a.out], check=True)
    print(f'wrote {a.out} ({len(lines)} lines, {width}x{height})')


if __name__ == '__main__':
    main()
