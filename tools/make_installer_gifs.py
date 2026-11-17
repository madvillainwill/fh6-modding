"""Short GIFs of the installer for the README, drawn from the real menu output (no screen recording).

Each demo runs Install-Mods' menu with scripted keys and answers "no" at the final confirmation, so nothing is
installed or removed; the screens are the menu's real text, painted like tools/menu_screenshot.py does, shown in
a console-sized window with the keys typed in at each prompt. The game path is trimmed before anything is drawn.

python -I tools/make_installer_gifs.py [--out docs]
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import menu_screenshot as ms  # noqa: E402

ROWS = 44
FS = 15
WORK = os.path.join(ROOT, 'work', 'gif')
DEMOS = [
    # name, keys (each typed at the next prompt), caption
    ('installer_start', ['q'], 'Double-click Install-Mods.cmd'),
    ('installer_profile', ['p', '2', 'n', 'q'], 'P = presets: here "online", answered no at the end'),
    ('installer_pick', ['2B', 'n', 'q'], '2B = version B of the minimap, preview first, answered no'),
]


def run(keys):
    env = dict(os.environ, FH6_LANG='en')
    for k in [k for k in env if k.upper() == 'PSMODULEPATH']:
        env.pop(k)
    # Read-Host prompts never reach the output stream, so a stand-in prints them (marked) and reads stdin
    cmd = ("[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false; "
           "function global:Read-Host { param([Parameter(Position=0)]$Prompt) Write-Host ('@@PROMPT@@' + $Prompt + ':'); [Console]::In.ReadLine() }; "
           f"& '{os.path.join(ROOT, 'scripts', 'Mod-Menu.ps1')}' *>&1 | Out-String -Width 200")
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                       input='\n'.join(keys) + '\n', capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    lines = r.stdout.replace('\r', '').split('\n')
    start = next(i for i, l in enumerate(lines) if '__' in l)
    lines = lines[start:]
    gp = ms.template(ms.strings('en')['game_path'])
    return [re.sub(r'[A-Za-z]:\\.*?(?=Forza Horizon)', '…\\\\', l) if gp.match(l.strip()) else l for l in lines]


def colours(lines):
    s = ms.strings('en')
    out, in_banner = [], True
    for l in lines:
        if in_banner and l.strip() == s['tagline']:
            in_banner = False
        if '__' in l and l.strip().startswith(('__', '\\')):
            in_banner = True
        m = re.match(r'^\s{6}[A-Z]  (.*)$', l)      # an option row under a mod
        if m and not in_banner:
            row = m.group(1)
            c = next((c for key, c in (('label_installed', 'Green'), ('label_update', 'Cyan'), ('label_broken', 'Yellow')) if row.startswith(s[key])), 'Gray')
        else:
            c = ms.colour(l, in_banner, s)
        if re.match(r'^\s*\d+\) ', l) and '[using ' in l:
            c = 'Green'
        out.append(c)
        if in_banner and '|_' in l and l.strip().startswith('\\_/'):
            in_banner = False
    return out


def render(lines, cols, path, width):
    lh = int(FS * 1.25)
    height = ROWS * lh + 2 * FS
    font = 'C\\:/Windows/Fonts/consola.ttf'
    filters = []
    td = os.path.join(WORK, 'lines')
    os.makedirs(td, exist_ok=True)
    for i, (l, c) in enumerate(zip(lines, cols)):
        if not l.strip():
            continue
        p = os.path.join(td, f'{i:03d}.txt')
        open(p, 'w', encoding='utf-8').write(l.rstrip())
        tp = p.replace('\\', '/').replace(':', '\\:')
        filters.append(f"drawtext=fontfile='{font}':textfile='{tp}':x={FS}:y={FS + i * lh}:y_align=font:fontsize={FS}:fontcolor={ms.COLORS[c]}:expansion=none")
    vf = ','.join(filters) if filters else 'null'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c={ms.BG}:s={width}x{height}:d=1',
                    '-vf', vf, '-frames:v', '1', path], check=True)


def demo(name, keys, out):
    lines = run(keys)
    cols = colours(lines)
    prompts = [i for i, l in enumerate(lines) if l.startswith('@@PROMPT@@')]
    lines = [l.replace('@@PROMPT@@', '') for l in lines]
    width = int(max(ms.columns(l.rstrip()) for l in lines) * FS * 0.55) + 2 * FS
    width = min(width, 1700)
    fd = os.path.join(WORK, name)
    shutil.rmtree(fd, ignore_errors=True)
    os.makedirs(fd)
    frames = []   # (png, seconds)

    def shot(upto, typed=''):
        view = lines[:upto + 1]
        c = cols[:upto + 1]
        if typed:
            view = view[:-1] + [view[-1].rstrip() + ' ' + typed]
        view, c = view[-ROWS:], c[-ROWS:]
        p = os.path.join(fd, f'{len(frames):03d}.png')
        render(view, c, p, width)
        return p

    for k, pi in enumerate(prompts[:len(keys)]):
        frames.append((shot(pi), 1.6 if k == 0 else 1.1))
        key = keys[k]
        if key == 'q' and k == len(keys) - 1:
            break
        for n in range(1, len(key) + 1):
            frames.append((shot(pi, key[:n]), 0.25))
        frames.append((shot(pi, key), 0.5 if key != 'n' else 2.5))
        lines[pi] = lines[pi].rstrip() + ' ' + key    # what was typed stays on screen as it scrolls up
        if key == 'n':
            break    # the demo answers no at the confirmation: stop there, nothing was changed
    # concat list for ffmpeg
    lst = os.path.join(fd, 'list.txt')
    with open(lst, 'w', encoding='utf-8') as f:
        for p, d in frames:
            f.write(f"file '{p}'\nduration {d}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    gif = os.path.join(out, name + '.gif')
    pal = os.path.join(fd, 'pal.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', 'palettegen=max_colors=64', pal], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', pal,
                    '-lavfi', 'paletteuse=dither=none', '-loop', '0', gif], check=True)
    print(f'{gif}: {len(frames)} frames, {os.path.getsize(gif) // 1024} KB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, keys, _ in DEMOS:
        demo(name, keys, a.out)


if __name__ == '__main__':
    main()
