"""Build the vibecheckGPS map tiles from the game's own map art. Reads the game, never writes to it.

  python -I gps/make_gps_tiles.py [--game "<folder with forzahorizon6.exe>"] [--season Summer ...] [--jobs 16] [--q 3]

What it does, per season (Autumn, Spring, Summer, Winter):
  1. Decodes level 3 of media/ui/textures/data_bound/Map_Brio_<Season>.zip: 8 x 8 entries '3-<row>-<col>.swatchbin',
     each a 1024^2 BC1 texture (140-byte 'burG' header), row 0 = north edge. 8192^2 texels for the whole map.
  2. Upscales it 2x with the recipe I picked when comparing map art (work/mapart/compare.py, "b"): a light denoise to hide BC1
     block noise, lanczos, then an unsharp mask on brightness only. Each 1024 tile is filtered with a 32-texel margin
     taken from its neighbours, so there are no seams. The 2x is edge-aligned (corners map to corners), so the world
     formula below holds at every level.
  3. Writes a standard XYZ pyramid of 256 px JPEG tiles: tiles/<season>/<z>/<x>/<y>.jpg, z = 0..6.
     z6 is the 16384^2 upscale (1.345 m per pixel); z5 is the game's own resolution; each level below is a 2x2 average.
  4. Writes tiles/tiles.json: tile layout, the map frame read from media/UI.zip and a build id per season
     (a hash of the source zip and this recipe, used by the page to bust browser caches after a rebuild).

World (Data Out PositionX / PositionZ, metres) to z6 pixel, from MapIncludeSharedResources.xml in media/UI.zip:
  u = (x - x0) * 16384 / size        x0 = -12548, size = 22035   (x = east)
  v = (z0 + size - z) * 16384 / size z0 = -11281                (z = north, v counts down from the north edge)

Deterministic: the same game files and ffmpeg give the same bytes. Needs numpy and ffmpeg on PATH.
Run it again after a game update that touches the map (the GPS server warns when the art changed).
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import string
import struct
import subprocess
import sys
import time
import zipfile
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SEASONS = ('Autumn', 'Spring', 'Summer', 'Winter')
MAPZIP = os.path.join('media', 'ui', 'textures', 'data_bound', 'Map_Brio_{}.zip')
UIZIP = os.path.join('media', 'UI.zip')
FRAME_ENTRY = 'MapProfiles/MapIncludes/MapIncludeSharedResources.xml'
FRAME_FALLBACK = {'size': 22035.0, 'x0': -12548.0, 'z0': -11281.0}

# The art sits about 1.4 level-3 texels (3.8 m) east of the XML frame: fitted on 130 speed-trap / drift-zone gate
# pairs from the track files (95% range 1.0-1.8 texels, north-south 0). Less than a car length; the page applies it.
ART_SHIFT_M = (3.77, 0.0)

HDR = 140          # swatchbin header bytes
SRC = 1024         # level-3 tile size in texels
GRID = 8           # level-3 tiles per side
MARGIN = 32        # neighbour texels around each tile while filtering
TILE = 256         # output tile size
MAXZ = 6           # 256 * 2^6 = 16384
UPSCALE = ('format=yuv444p,hqdn3d=1.5:1.5:0:0,scale=iw*2:ih*2:flags=lanczos+accurate_rnd,'
           'unsharp=5:5:0.8:5:5:0.0,format=rgb24')
FF = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin']


# ---------------------------------------------------------------- finding the game

def _has_exe(p):
    return bool(p) and os.path.isfile(os.path.join(p, 'forzahorizon6.exe'))


def _auto_find():
    """Same places scripts/FH6.Common.ps1 Find-FH6GamePath looks: Xbox app libraries and Steam, per drive."""
    pats = []
    for letter in string.ascii_uppercase:
        root = letter + ':\\'
        if not os.path.isdir(root):
            continue
        marker = os.path.join(root, '.GamingRoot')
        try:
            with open(marker, 'rb') as f:
                rel = f.read()[8:].decode('utf-16-le', 'ignore').strip('\0').strip()
            if rel:
                pats.append(os.path.join(root, rel, '*6', 'Content'))
        except OSError:
            pass
        pats += [os.path.join(root, '*', '*6', 'Content'), os.path.join(root, '*', '*', '*6', 'Content'),
                 os.path.join(root, '*', 'steamapps', 'common', '*6'),
                 os.path.join(root, 'Program Files*', 'Steam', 'steamapps', 'common', '*6')]
    found = set()
    for p in pats:
        for hit in glob.glob(p):
            if '\\windowsapps\\' not in hit.lower() and _has_exe(hit):
                found.add(os.path.normpath(hit))
    return sorted(found)


def find_game(arg):
    if arg:
        for p in (arg, os.path.join(arg, 'Content')):
            if _has_exe(p):
                return os.path.abspath(p)
        sys.exit(f'forzahorizon6.exe is not in {arg} (or its Content folder).')
    cfg = os.path.join(REPO, 'fh6.config.psd1')
    try:
        with open(cfg, encoding='utf-8-sig') as f:
            m = re.search(r"^\s*GamePath\s*=\s*'([^']*)'", f.read(), re.M)
        if m and m.group(1).strip().lower() not in ('', 'auto'):
            if _has_exe(m.group(1)):
                return m.group(1)
            print(f'GamePath in fh6.config.psd1 has no forzahorizon6.exe; looking for the game instead.')
    except OSError:
        pass
    found = _auto_find()
    if not found:
        sys.exit('Could not find Forza Horizon 6. Pass --game "<folder that holds forzahorizon6.exe>".')
    if len(found) > 1:
        print('Found more than one install, using the first:', *found, sep='\n  ')
    return found[0]


# ---------------------------------------------------------------- reading the art

def decode_bc1(payload, w, h):
    """BC1 -> HxWx3 uint8 (punch-through alpha ignored; colour 3 is black then)."""
    bw, bh = w // 4, h // 4
    blk = np.frombuffer(payload, dtype='<u2', count=bw * bh * 4).reshape(bh * bw, 4)
    c0, c1 = blk[:, 0], blk[:, 1]
    idx = blk[:, 2].astype(np.uint32) | (blk[:, 3].astype(np.uint32) << 16)

    def rgb565(c):
        return np.stack([((c >> 11) & 31) * (255 / 31), ((c >> 5) & 63) * (255 / 63), (c & 31) * (255 / 31)], -1)

    p0, p1 = rgb565(c0), rgb565(c1)
    four = (c0 > c1)[:, None]
    p2 = np.where(four, (2 * p0 + p1) / 3, (p0 + p1) / 2)
    p3 = np.where(four, (p0 + 2 * p1) / 3, 0)
    pal = np.clip(np.rint(np.stack([p0, p1, p2, p3], 1)), 0, 255).astype(np.uint8)   # N x 4 x 3
    sel = (idx[:, None] >> (2 * np.arange(16, dtype=np.uint32))) & 3                   # N x 16, row-major
    px = np.take_along_axis(pal, sel[:, :, None].astype(np.int64), 1)
    return px.reshape(bh, bw, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, 3)


def read_swatch(zf, name):
    d = zf.read(name)
    if d[:4] != b'burG':
        raise ValueError(f'{name}: no burG magic')
    w, h = struct.unpack_from('<II', d, 0x4C)
    fmt = struct.unpack_from('<I', d, 0x74)[0]
    if fmt != 0 or (w, h) != (SRC, SRC):
        raise ValueError(f'{name}: expected 1024x1024 BC1, got {w}x{h} format {fmt}')
    return decode_bc1(d[HDR:], w, h)


def read_frame(game):
    """background_size / background_offset of the stock map profile (world metres)."""
    try:
        with zipfile.ZipFile(os.path.join(game, UIZIP)) as z:
            xml = z.read(FRAME_ENTRY).decode('utf-8', 'replace')
        size = float(re.search(r'key="background_size"\s+value="([-\d.]+)"', xml).group(1))
        m = re.search(r'key="background_offset"\s+x="([-\d.]+)"\s+y="[-\d.]+"\s+z="([-\d.]+)"', xml)
        return {'size': size, 'x0': float(m.group(1)), 'z0': float(m.group(2))}, True
    except (OSError, KeyError, AttributeError, zipfile.BadZipFile) as e:
        print(f'Could not read the map frame from UI.zip ({e}); using the known values.')
        return dict(FRAME_FALLBACK), False


# ---------------------------------------------------------------- workers

def _decode_job(a):
    zpath, mm, r, c = a
    with zipfile.ZipFile(zpath) as z:
        t = read_swatch(z, f'3-{r}-{c}.swatchbin')
    m = np.memmap(mm, np.uint8, 'r+', shape=(GRID * SRC, GRID * SRC, 3))
    m[r * SRC:(r + 1) * SRC, c * SRC:(c + 1) * SRC] = t
    m.flush()
    del m
    return r, c


def half(a):
    """2x2 average, rounded, in integers (deterministic)."""
    h, w = a.shape[:2]
    s = a.reshape(h // 2, 2, w // 2, 2, 3).astype(np.uint16).sum((1, 3))
    return ((s + 2) // 4).astype(np.uint8)


def write_jpegs(frames, tmp, q):
    """frames: list of (path, 256x256x3 uint8). One ffmpeg call per batch, then move into place."""
    os.makedirs(tmp, exist_ok=True)
    data = b''.join(np.ascontiguousarray(f).tobytes() for _, f in frames)
    subprocess.run(FF + ['-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{TILE}x{TILE}', '-i', '-',
                         '-c:v', 'mjpeg', '-pix_fmt', 'yuvj444p', '-q:v', str(q), '-fflags', '+bitexact',
                         '-flags:v', '+bitexact', '-start_number', '0', '-f', 'image2',
                         os.path.join(tmp, '%04d.jpg')], input=data, check=True)
    total = 0
    for i, (path, _) in enumerate(frames):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        src = os.path.join(tmp, f'{i:04d}.jpg')
        total += os.path.getsize(src)
        os.replace(src, path)
    shutil.rmtree(tmp, ignore_errors=True)
    return total


def _tile_job(a):
    mm, out, season, r, c, q = a
    m = np.memmap(mm, np.uint8, 'r', shape=(GRID * SRC, GRID * SRC, 3))
    n = GRID * SRC
    y0, y1, x0, x1 = r * SRC - MARGIN, (r + 1) * SRC + MARGIN, c * SRC - MARGIN, (c + 1) * SRC + MARGIN
    reg = np.array(m[max(y0, 0):min(y1, n), max(x0, 0):min(x1, n)])
    del m
    # map edge: repeat the border texels so every tile is filtered the same way
    reg = np.pad(reg, ((max(-y0, 0), max(y1 - n, 0)), (max(-x0, 0), max(x1 - n, 0)), (0, 0)), mode='edge')
    side = SRC + 2 * MARGIN
    res = subprocess.run(FF + ['-filter_threads', '1', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{side}x{side}', '-i', '-', '-vf', UPSCALE,
                               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         input=reg.tobytes(), capture_output=True, check=True)
    up = np.frombuffer(res.stdout, np.uint8).reshape(side * 2, side * 2, 3)
    img = up[MARGIN * 2:MARGIN * 2 + SRC * 2, MARGIN * 2:MARGIN * 2 + SRC * 2]      # 2048^2, this tile only
    frames = []
    for z in range(MAXZ, 2, -1):                                                      # z6 2048 .. z3 256
        k = img.shape[0] // TILE
        for j in range(k):
            for i in range(k):
                path = os.path.join(out, season, str(z), str(c * k + i), f'{r * k + j}.jpg')
                frames.append((path, img[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE]))
        if z > 3:
            img = half(img)
    nbytes = write_jpegs(frames, os.path.join(out, '_tmp', f'{season}_{r}_{c}'), q)
    return r, c, img.copy(), len(frames), nbytes


# ---------------------------------------------------------------- main

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description='Build vibecheckGPS map tiles from the game map art.')
    ap.add_argument('--game', help='folder holding forzahorizon6.exe (default: fh6.config.psd1, else auto)')
    ap.add_argument('--season', nargs='+', choices=SEASONS, default=list(SEASONS))
    ap.add_argument('--out', default=os.path.join(HERE, 'tiles'))
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    ap.add_argument('--q', type=int, default=3, help='JPEG qscale, 2 (best) .. 31; 3 is about quality 90')
    a = ap.parse_args()
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is not on PATH.')

    t_all = time.perf_counter()
    game = find_game(a.game)
    print(f'game   {game}')
    frame, from_game = read_frame(game)
    print(f'frame  size {frame["size"]:g} m, offset x {frame["x0"]:g} z {frame["z0"]:g}'
          + ('' if from_game else ' (fallback)'))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    man_path = os.path.join(out, 'tiles.json')
    try:
        with open(man_path, encoding='utf-8') as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    seasons = {k: v for k, v in old.get('seasons', {}).items()
               if k not in a.season and os.path.isdir(os.path.join(out, k))}

    mm = os.path.join(out, '_tmp', 'level3.u8')
    os.makedirs(os.path.dirname(mm), exist_ok=True)
    grand_files = grand_bytes = 0
    with Pool(max(1, a.jobs)) as pool:
        for season in a.season:
            t0 = time.perf_counter()
            zpath = os.path.join(game, MAPZIP.format(season))
            if not os.path.isfile(zpath):
                print(f'{season}: {zpath} missing, skipped')
                continue
            src_hash = sha256(zpath)
            np.memmap(mm, np.uint8, 'w+', shape=(GRID * SRC, GRID * SRC, 3)).flush()
            for _ in pool.imap_unordered(_decode_job, [(zpath, mm, r, c) for r in range(GRID) for c in range(GRID)]):
                pass
            t1 = time.perf_counter()
            z3 = np.zeros((GRID * TILE, GRID * TILE, 3), np.uint8)
            files = nbytes = 0
            jobs = [(mm, out, season, r, c, a.q) for r in range(GRID) for c in range(GRID)]
            for r, c, small, nf, nb in pool.imap_unordered(_tile_job, jobs):
                z3[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE] = small
                files += nf
                nbytes += nb
            frames, img = [], z3
            for z in (2, 1, 0):
                img = half(img)
                k = img.shape[0] // TILE
                for j in range(k):
                    for i in range(k):
                        frames.append((os.path.join(out, season, str(z), str(i), f'{j}.jpg'),
                                       img[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE]))
            nbytes += write_jpegs(frames, os.path.join(out, '_tmp', f'{season}_low'), a.q)
            files += len(frames)
            build = hashlib.sha256(f'{src_hash}|{UPSCALE}|{MARGIN}|q{a.q}|444'.encode()).hexdigest()[:12]
            seasons[season] = {'build': build, 'source': MAPZIP.format(season).replace('\\', '/'),
                               'source_bytes': os.path.getsize(zpath), 'source_sha256': src_hash}
            grand_files += files
            grand_bytes += nbytes
            print(f'{season:<7} decode {t1 - t0:5.1f} s, tiles {time.perf_counter() - t1:5.1f} s, '
                  f'{files} files, {nbytes / 2**20:6.1f} MB')
    shutil.rmtree(os.path.join(out, '_tmp'), ignore_errors=True)

    manifest = {
        'name': 'vibecheckGPS tiles',
        'format': 'jpg', 'tile': TILE, 'minzoom': 0, 'maxzoom': MAXZ, 'size': TILE << MAXZ,
        'frame': frame,
        'art_shift_m': list(ART_SHIFT_M),
        'game': game,
        'seasons': dict(sorted(seasons.items())),
    }
    with open(man_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, indent=1)
        f.write('\n')
    print(f'done   {grand_files} files, {grand_bytes / 2**20:.1f} MB in {time.perf_counter() - t_all:.1f} s -> {out}')


if __name__ == '__main__':
    main()
