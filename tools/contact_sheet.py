"""Contact sheets for picking screenshots: thumbnails in a grid, each labelled with
its index (sorted by file name, the same order render_welcome.py uses), date and
file name. Lets you eyeball 100+ shots and group them by car / session without
opening each one.

python -I tools/contact_sheet.py <screenshot dir> <out dir> [--cols 6 --rows 4 --thumb 400]
"""
import argparse
import os
import subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--cols', type=int, default=6)
    ap.add_argument('--rows', type=int, default=4)
    ap.add_argument('--thumb', type=int, default=400)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = sorted(f for f in os.listdir(a.src) if f.lower().endswith(('.png', '.jpg')))
    per = a.cols * a.rows
    tw, th = a.thumb, a.thumb * 5 // 12            # 2.4:1-ish, like the 3840x1600 shots
    for sheet in range(0, len(files), per):
        chunk = files[sheet:sheet + per]
        inputs, filters = [], []
        for i, f in enumerate(chunk):
            inputs += ['-i', os.path.join(a.src, f)]
            label = f'{sheet + i}  {f[:44]}'.replace(':', r'\:').replace("'", '')
            filters.append(f'[{i}:v]scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th + 22}:(ow-iw)/2:0:black,'
                           f"drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='{label}':x=4:y={th + 4}:fontsize=14:fontcolor=white[t{i}]")
        while len(filters) < per:                   # pad the grid with black tiles
            i = len(filters)
            filters.append(f'color=black:s={tw}x{th + 22}:d=1[t{i}]')
        layout = '|'.join(f'{(k % a.cols) * tw}_{(k // a.cols) * (th + 22)}' for k in range(per))
        graph = ';'.join(filters) + ';' + ''.join(f'[t{k}]' for k in range(per)) + f'xstack=inputs={per}:layout={layout}[o]'
        out = os.path.join(a.out, f'sheet_{sheet // per + 1:02d}.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', graph, '-map', '[o]', '-frames:v', '1', '-q:v', '4', out], check=True)
        print(out, f'{sheet}..{sheet + len(chunk) - 1}')


if __name__ == '__main__':
    main()
