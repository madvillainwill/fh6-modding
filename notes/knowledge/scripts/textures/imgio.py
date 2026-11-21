"""PNG writing via ffmpeg (rawvideo rgb24 in), compositing helpers, and text labels via ffmpeg drawtext."""
import os
import subprocess
import tempfile

import numpy as np

FONT = 'C\\:/Windows/Fonts/consola.ttf'


def composite(rgba, checker=True, cs=8, bg=(48, 48, 52)):
    """RGBA over a grey checkerboard (or a flat colour) -> RGB uint8."""
    h, w = rgba.shape[:2]
    if checker:
        yy, xx = np.mgrid[0:h, 0:w]
        c = np.where(((yy // cs) + (xx // cs)) % 2, 70, 100)[..., None].astype(float)
        base = np.repeat(c, 3, 2)
    else:
        base = np.broadcast_to(np.array(bg, float), (h, w, 3))
    a = rgba[..., 3:4] / 255.0
    return (rgba[..., :3] * a + base * (1 - a)).astype(np.uint8)


def box_down(rgba, f):
    """Premultiplied box downsample by an integer factor f."""
    if f <= 1:
        return rgba
    h, w = rgba.shape[:2]
    h2, w2 = h // f, w // f
    if h2 == 0 or w2 == 0:
        return rgba
    x = rgba[:h2 * f, :w2 * f].astype(float)
    a = x[..., 3:4] / 255.0
    pm = np.concatenate([x[..., :3] * a, x[..., 3:4]], -1)
    pm = pm.reshape(h2, f, w2, f, 4).mean((1, 3))
    al = pm[..., 3:4]
    rgb = np.where(al > 0, pm[..., :3] / np.maximum(al / 255.0, 1e-6), 0)
    return np.clip(np.concatenate([rgb, al], -1), 0, 255).astype(np.uint8)


def nearest(rgba, scale):
    return rgba.repeat(scale, 0).repeat(scale, 1)


def write_png(rgb, path, labels=(), fontsize=12):
    """rgb (h,w,3) uint8. labels: (x, y, text[, colour[, fontsize]]) drawn with drawtext on a dark box."""
    h, w = rgb.shape[:2]
    args = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', '-']
    if labels:
        parts = []
        tmpdir = tempfile.mkdtemp()
        for i, lab in enumerate(labels):
            x, y, text = lab[0], lab[1], lab[2]
            col = lab[3] if len(lab) > 3 else 'white'
            fs = lab[4] if len(lab) > 4 else fontsize
            tf = os.path.join(tmpdir, 't%d.txt' % i)
            with open(tf, 'w', encoding='utf-8') as fh:
                fh.write(text)
            tfe = tf.replace('\\', '/').replace(':', '\\:')
            parts.append("drawtext=fontfile='%s':textfile='%s':expansion=none:x=%d:y=%d:fontsize=%d:"
                         "fontcolor=%s:box=1:boxcolor=black@0.7:boxborderw=1" % (FONT, tfe, x, y, fs, col))
        script = os.path.join(tmpdir, 'filter.txt')
        with open(script, 'w', encoding='utf-8') as fh:
            fh.write(',\n'.join(parts))
        args += ['-/vf', script]
    args += ['-frames:v', '1', path]
    subprocess.run(args, input=np.ascontiguousarray(rgb).tobytes(), check=True)
