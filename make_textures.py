"""Generates the game's seamless 256x256 textures into assets/textures/.
Run it again to regenerate them:   python tools/make_textures.py
(Needs numpy and Pillow.)  Edit the colours / patterns below to restyle the game.

Every texture tiles perfectly: patterns repeat exactly at the image border, and the noise is
made periodic by filtering it in the frequency domain (FFT)."""
import os
import numpy as np
from PIL import Image

N = 256
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "textures")
rng = np.random.default_rng(2024)


def noise(sx, sy, seed_offset=0):
    """Smooth periodic noise in 0..1. sx, sy = blur strength along x / y (bigger = smoother)."""
    white = rng.standard_normal((N, N))
    fx, fy = np.fft.fftfreq(N)[None, :], np.fft.fftfreq(N)[:, None]
    smooth = np.fft.ifft2(np.fft.fft2(white) * np.exp(-((fx * sx) ** 2 + (fy * sy) ** 2) * 40)).real
    return (smooth - smooth.min()) / (smooth.max() - smooth.min() + 1e-9)


def grid_lines(count, width):
    """1 on grid lines (period = N/count pixels), 0 elsewhere. Lines sit on the tile border."""
    idx = np.arange(N)
    cell = N // count
    near = np.minimum(idx % cell, cell - idx % cell)           # distance to the nearest line
    line = (near < width).astype(float)
    return np.maximum(line[None, :], line[:, None])


def rgb(gray, tint):
    return np.clip(gray[..., None] * np.array(tint)[None, None, :], 0, 1)


def save(name, arr):
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))


def make_wall():                                              # concrete panels with seams, stains, rivets
    base = 0.55 + 0.25 * noise(1.5, 1.5) + 0.08 * noise(0.3, 0.3)
    streaks = noise(0.4, 6.0)                                   # vertical water stains
    base *= 1.0 - 0.28 * np.clip(streaks - 0.55, 0, 1) * 3
    seams = grid_lines(1, 3)
    shade = 1.0 - 0.55 * seams
    yy, xx = np.mgrid[0:N, 0:N]
    for cx in (0, N):                                           # rivets near panel corners
        for cy in (0, N):
            for ox, oy in ((14, 14), (-14, 14), (14, -14), (-14, -14)):
                d = np.hypot(((xx - (cx + ox) + N / 2) % N) - N / 2, ((yy - (cy + oy) + N / 2) % N) - N / 2)
                shade *= 1.0 - 0.35 * (d < 4)
    return rgb(base * shade, (0.95, 1.0, 0.92))


def make_floor():                                             # 4x4 grimy tiles with grout
    tiles = grid_lines(4, 2)
    yy, xx = np.mgrid[0:N, 0:N]
    tile_id = (xx // 64) * 7 + (yy // 64) * 13
    tone = 0.62 + 0.14 * ((tile_id * 37) % 11) / 11              # each tile a slightly different tone
    grime = 0.6 + 0.4 * noise(1.2, 1.2)
    speckle = 0.9 + 0.1 * rng.random((N, N))
    scratches = noise(0.15, 5.0) > 0.78
    img = tone * grime * speckle * (1 - 0.6 * tiles) * (1 - 0.15 * scratches)
    return rgb(img, (0.88, 0.95, 1.0))


def make_ceiling():                                           # 2x2 perforated acoustic panels
    bars = grid_lines(2, 3)
    yy, xx = np.mgrid[0:N, 0:N]
    holes = ((xx % 16 - 8) ** 2 + (yy % 16 - 8) ** 2) < 3.5
    img = (0.70 + 0.12 * noise(1.0, 1.0)) * (1 - 0.7 * bars) * (1 - 0.35 * holes)
    return rgb(img, (1.0, 0.98, 0.9))


def make_metal():                                             # brushed steel plate with border + rivets
    brushed = 0.55 + 0.30 * noise(8.0, 0.25) + 0.06 * rng.random((N, N))
    border = grid_lines(1, 5)
    inner = grid_lines(1, 2)
    yy, xx = np.mgrid[0:N, 0:N]
    img = brushed * (1 - 0.5 * border)
    for cx, cy in ((24, 24), (N - 24, 24), (24, N - 24), (N - 24, N - 24), (N // 2, 24), (N // 2, N - 24)):
        d = np.hypot(xx - cx, yy - cy)
        img = img * (1 - 0.4 * (d < 6)) + 0.25 * ((d >= 6) & (d < 8))
    return rgb(np.clip(img, 0, 1), (0.9, 0.95, 1.0))


def make_wood():                                              # 4 vertical planks with grain
    yy, xx = np.mgrid[0:N, 0:N]
    plank = xx // 64
    tone = 0.62 + 0.18 * ((plank * 53) % 7) / 7
    grain = 0.75 + 0.25 * noise(0.35, 7.0)
    rings = 0.9 + 0.1 * np.sin((xx % 64) * 0.5 + noise(2, 2) * 8)
    gaps = ((xx % 64) < 2).astype(float)
    nails = ((np.hypot((xx % 64) - 32, (yy % 128) - 10)) < 3).astype(float)
    img = tone * grain * rings * (1 - 0.7 * gaps) * (1 - 0.4 * nails)
    return rgb(img, (1.0, 0.72, 0.45))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("wall", make_wall), ("floor", make_floor), ("ceiling", make_ceiling),
                     ("metal", make_metal), ("wood", make_wood)):
        save(name, fn())
        print("wrote", name + ".png")
