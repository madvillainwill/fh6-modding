"""Gathers the shots the second-wave themes use into work/club_shots, as c<id>.png.

The ids come from the media sweep (work/media_scan/candidates.json: every Forza capture
found on the PC, numbered the way its contact sheets show them). Copies, never moves;
non-PNG sources get converted. --sheets also draws one preview per theme, a row per
group, so you can check a storyboard reads right before spending 1.5 h rendering it.

python -I tools/club_shots.py [--sheets]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from make_storyboards import EXTRA  # noqa: E402

OUT = os.path.join(ROOT, 'work', 'club_shots')
SWEEP = os.path.join(ROOT, 'work', 'media_scan', 'candidates.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheets', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    paths = {c['id']: c['path'] for c in json.load(open(SWEEP, encoding='utf-8'))['images']}
    for _, name, groups in EXTRA:
        for g in groups:
            for ref in g:
                cid = int(ref.split(':')[1][1:])
                dst = os.path.join(OUT, f'c{cid:04d}.png')
                if os.path.exists(dst):
                    continue
                src = paths[cid]
                if src.lower().endswith('.png'):
                    shutil.copy2(src, dst)
                else:
                    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, dst], check=True)
        print(f'{name}: {sum(len(g) for g in groups)} shots in {len(groups)} groups')
    if a.sheets:
        thumbs = os.path.join(ROOT, 'work', 'media_scan', 'thumbs')
        for _, name, groups in EXTRA:
            cols = max(len(g) for g in groups)
            tw, th = 480, 200
            inputs, filters = [], []
            for r, g in enumerate(groups):
                for c in range(cols):
                    k = len(filters)
                    if c < len(g):
                        cid = int(g[c].split(':')[1][1:])
                        inputs += ['-i', os.path.join(thumbs, f'{cid}.jpg')]
                        filters.append(f"[{len(inputs) // 2 - 1}:v]scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:0:black,"
                                       f"drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='g{r + 1} c{cid:04d}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6[t{k}]")
                    else:
                        filters.append(f'color=black:s={tw}x{th}:d=1[t{k}]')
            n = len(filters)
            layout = '|'.join(f'{(k % cols) * tw}_{(k // cols) * th}' for k in range(n))
            graph = ';'.join(filters) + ';' + ''.join(f'[t{k}]' for k in range(n)) + f'xstack=inputs={n}:layout={layout}[o]'
            out = os.path.join(OUT, f'sheet_{name}.jpg')
            subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', graph, '-map', '[o]', '-frames:v', '1', '-q:v', '4', out], check=True)
            print(out)


if __name__ == '__main__':
    main()
