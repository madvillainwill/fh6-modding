"""Fresh README screenshot of the installer, drawn from the real menu output.

Runs Install-Mods' menu read-only (it lists, we send 'q'), takes the text and paints
it the way the console does: same colours the menu uses for the banner, sections,
statuses and descriptions, Consolas on a Windows Terminal-dark background. Saves a
PNG (default docs/menu.png). No screen-grabbing, so it looks the same on any box.

python -I tools/menu_screenshot.py [--out docs/menu.png] [--lang en] [--font-size 20]
"""
import argparse
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLORS = {  # Windows console palette (Campbell)
    'Magenta': '#B4009E', 'DarkCyan': '#3A96DD', 'Green': '#13A10E', 'Cyan': '#61D6D6', 'Yellow': '#F9F1A5',
    'DarkYellow': '#C19C00', 'Gray': '#CCCCCC', 'DarkGray': '#767676', 'White': '#F2F2F2',
}
BG = '#0C0C0C'


def colour(line, in_banner):
    s = line.rstrip()
    if in_banner:
        return 'Magenta'
    if re.match(r'^\s+-- ', s):
        return 'DarkCyan'
    m = re.match(r'^\s*\d+\) (\[[^\]]+\])', s)
    if m:
        tag = m.group(1)
        if '(retired)' in s:
            return 'DarkYellow'
        if tag.startswith('[installed'):
            return 'Green'
        if tag.startswith('[update'):
            return 'Cyan'
        if tag.startswith('[needs'):
            return 'Yellow'
        return 'Gray'
    if re.match(r'^\s{7}\S', s):
        if 'file(s) changed' in s:
            return 'Cyan'
        if 'undone' in s:
            return 'Yellow'
        return 'DarkGray'
    if re.match(r'^\s+(T =|F =)', s):
        return 'Magenta' if s.strip().startswith('T') else 'Cyan'
    if 'game:' in s or '//' in s:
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
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
                        f"& '{os.path.join(ROOT, 'scripts', 'Mod-Menu.ps1')}' *>&1 | Out-String -Width 200"],
                       input='q\n', capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    lines = r.stdout.replace('\r', '').split('\n')
    # keep the first screen: banner down to the Choice prompt
    start = next(i for i, l in enumerate(lines) if '__' in l)
    end = next((i for i in range(start, len(lines)) if lines[i].lstrip().startswith(('Choice', 'Q ='))), len(lines) - 1)
    end = next((i for i in range(end, len(lines)) if 'Choice' in lines[i]), end)
    lines = lines[start:end]
    banner_end = next(i for i, l in enumerate(lines) if '//' in l)
    fs = a.font_size
    lh = int(fs * 1.25)
    width = int(max(len(l) for l in lines) * fs * 0.55) + 2 * fs
    height = len(lines) * lh + 2 * fs
    font = 'C\\:/Windows/Fonts/consola.ttf'
    if a.lang in ('ja', 'ko', 'zh-Hans'):
        font = 'C\\:/Windows/Fonts/msgothic.ttc' if a.lang == 'ja' else ('C\\:/Windows/Fonts/malgun.ttf' if a.lang == 'ko' else 'C\\:/Windows/Fonts/msyh.ttc')
    filters = []
    textdir = os.path.join(ROOT, 'work', 'screenshot_lines')
    os.makedirs(textdir, exist_ok=True)
    for i, l in enumerate(lines):
        if not l.strip():
            continue
        p = os.path.join(textdir, f'{i:03d}.txt')
        open(p, 'w', encoding='utf-8').write(l.rstrip())       # textfile= sidesteps every escaping headache
        tp = p.replace('\\', '/').replace(':', '\\:')
        c = COLORS[colour(l, i < banner_end)]
        filters.append(f"drawtext=fontfile='{font}':textfile='{tp}':x={fs}:y={fs + i * lh}:fontsize={fs}:fontcolor={c}:expansion=none")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c={BG}:s={width}x{height}:d=1',
                    '-vf', ','.join(filters), '-frames:v', '1', a.out], check=True)
    print(f'wrote {a.out} ({len(lines)} lines, {width}x{height})')


if __name__ == '__main__':
    main()
