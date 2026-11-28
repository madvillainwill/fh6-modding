"""Blend registered artwork into one stock level-3 map tile without re-encoding the rest."""

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bc1 import decode_bc1, encode_bc1


TILE_SIDE = 1024
HEADER_SIZE = 140
BLOCK_SIZE = 4
BLOCK_BYTES = 8


def unit_square_projection(corners):
    source = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
    edges = np.roll(corners, -1, axis=0) - corners
    next_edges = np.roll(edges, -1, axis=0)
    cross = edges[:, 0] * next_edges[:, 1] - edges[:, 1] * next_edges[:, 0]
    if not (np.all(cross > 0) or np.all(cross < 0)):
        raise ValueError("The four corners must describe a convex footprint in image order.")

    rows = []
    for (u, v), (x, y) in zip(source, corners):
        rows.extend([[u, v, 1, 0, 0, 0, -u * x, -v * x],
                     [0, 0, 0, u, v, 1, -u * y, -v * y]])
    values = np.linalg.solve(rows, corners.ravel())
    return np.append(values, 1).reshape(3, 3)


def read_artwork(path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("FFmpeg is required to decode the artwork.")
    data = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(path), "-vf", "scale=1024:1024:flags=lanczos",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(data, dtype=np.uint8).reshape(TILE_SIDE, TILE_SIDE, 4)


def bilinear_sample(artwork, u, v):
    x = np.clip(u, 0, 1) * (artwork.shape[1] - 1)
    y = np.clip(v, 0, 1) * (artwork.shape[0] - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, artwork.shape[1] - 1), np.minimum(y0 + 1, artwork.shape[0] - 1)
    dx, dy = (x - x0)[..., None], (y - y0)[..., None]
    return ((artwork[y0, x0] * (1 - dx) + artwork[y0, x1] * dx) * (1 - dy)
            + (artwork[y1, x0] * (1 - dx) + artwork[y1, x1] * dx) * dy)


def build_tile(stock, artwork, corners, feather):
    expected_size = HEADER_SIZE + (TILE_SIDE // BLOCK_SIZE) ** 2 * BLOCK_BYTES
    if (len(stock) != expected_size or stock[:4] != b"burG"
            or struct.unpack_from("<II", stock, 76) != (TILE_SIDE, TILE_SIDE)
            or struct.unpack_from("<I", stock, 0x74)[0] != 0):
        raise ValueError("Expected one 1024 × 1024 stock BC1 swatchbin.")
    inverse = np.linalg.inv(unit_square_projection(corners))
    lo = np.maximum(0, np.floor(corners.min(axis=0) / BLOCK_SIZE).astype(int) * BLOCK_SIZE)
    hi = np.minimum(TILE_SIDE, np.ceil((corners.max(axis=0) + 1) / BLOCK_SIZE).astype(int) * BLOCK_SIZE)
    left, top = lo
    right, bottom = hi
    if min(right - left, bottom - top) < 2 * feather:
        raise ValueError("The footprint does not cover enough of this tile.")

    y, x = np.mgrid[top:bottom, left:right]
    uv = np.stack((x, y, np.ones_like(x)), axis=-1) @ inverse.T
    u, v = (uv[..., :2] / uv[..., 2:]).transpose(2, 0, 1)
    sample = bilinear_sample(artwork, u, v)
    edge_lengths = np.linalg.norm(np.roll(corners, -1, axis=0) - corners, axis=1)
    horizontal, vertical = np.mean(edge_lengths[::2]), np.mean(edge_lengths[1::2])
    # Keep the outermost compressed blocks intact, including interpolation in their border texels.
    border = BLOCK_SIZE - 1
    distance = np.minimum.reduce((u * horizontal, (1 - u) * horizontal,
                                  v * vertical, (1 - v) * vertical, x - border, y - border,
                                  TILE_SIDE - 1 - border - x, TILE_SIDE - 1 - border - y))
    blend = np.clip(distance / feather, 0, 1)
    blend = (blend * blend * (3 - 2 * blend) * sample[..., 3] / 255)[..., None]
    if not np.any(blend > 0.5):
        raise ValueError("There is no opaque patch within the selected tile.")

    original = decode_bc1(stock[HEADER_SIZE:], TILE_SIDE, TILE_SIDE)[top:bottom, left:right]
    rgb = np.rint(original * (1 - blend) + sample[..., :3] * blend).astype(np.uint8)
    rows, cols = rgb.shape[0] // BLOCK_SIZE, rgb.shape[1] // BLOCK_SIZE
    active = np.any(blend.reshape(rows, BLOCK_SIZE, cols, BLOCK_SIZE) > 0, axis=(1, 3))
    encoded = np.frombuffer(encode_bc1(rgb), dtype=np.uint8).reshape(rows, cols, BLOCK_BYTES)
    output = bytearray(stock)
    tiles_per_side = TILE_SIDE // BLOCK_SIZE
    blocks = np.frombuffer(output, dtype=np.uint8, offset=HEADER_SIZE).reshape(tiles_per_side, tiles_per_side, BLOCK_BYTES)
    region = blocks[top // BLOCK_SIZE:bottom // BLOCK_SIZE, left // BLOCK_SIZE:right // BLOCK_SIZE]
    region[active] = encoded[active]
    return bytes(output), int(active.sum()), (left, top, right, bottom)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Stock Map_Brio_<Season>.zip")
    parser.add_argument("artwork", type=Path, help="Road-aligned artwork image")
    parser.add_argument("registration", type=Path, help="JSON with tile, stock_sha256 and global_corners_px")
    parser.add_argument("output", type=Path, help="Output loose swatchbin")
    parser.add_argument("--feather", type=int, default=9, help="Blend width in native texels")
    args = parser.parse_args()

    registration = json.loads(args.registration.read_text(encoding="utf-8"))
    name = registration["tile"]
    match = re.fullmatch(r"3-([0-7])-([0-7])\.swatchbin", name)
    if not match or args.output.name != name or args.feather < 1:
        parser.error("Provide a matching level-3 tile filename and a positive blend width.")
    corners = np.asarray(registration["global_corners_px"], dtype=float)
    if corners.shape != (4, 2) or not np.isfinite(corners).all():
        parser.error("Expected four finite [x, y] corners in top-left, top-right, bottom-right, bottom-left order.")
    # Stock filenames are level-row-column while registration uses x-y coordinates.
    corners -= np.array([int(match[2]), int(match[1])]) * TILE_SIDE

    with zipfile.ZipFile(args.archive) as archive:
        stock = archive.read(name)
    if hashlib.sha256(stock).hexdigest() != registration["stock_sha256"]:
        parser.error("The stock tile differs from the version used to register the artwork.")
    output, changed, bounds = build_tile(stock, read_artwork(args.artwork), corners, args.feather)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(output)
    print(f"{name}: blended {changed} of 65,536 BC1 blocks, bounds {bounds}")


if __name__ == "__main__":
    main()
