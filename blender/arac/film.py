"""The film over a raw render, the way the game's post-processing will lay it: a glow that bleeds warm out of the
lights, darkness drawn in at the edges, cold shadows, grain that lives in the dark.

uv run --no-project --with numpy --with pillow python blender/arac/film.py <in.png> <out.png> [frame]
"""
import sys

import numpy as np
from PIL import Image, ImageFilter


def film(image, frame=0):
    x = np.asarray(image.convert("RGB"), np.float32) / 255
    h, w = x.shape[:2]
    light = x.max(axis=2)
    hot = Image.fromarray((np.clip((light - 0.42) / 0.5, 0, 1) * 255).astype(np.uint8))
    for radius, colour in ((w / 220, (0.16, 0.07, 0.03)), (w / 45, (0.10, 0.07, 0.06))):
        x = x + np.asarray(hot.filter(ImageFilter.GaussianBlur(radius)), np.float32)[..., None] / 255 * np.array(colour)
    grey = x @ np.array((0.3, 0.6, 0.1))
    x = x + (1 - np.clip(grey * 3.2, 0, 1))[..., None] * np.array((-0.006, 0.000, 0.008))
    x = np.clip(x, 0, 1)
    x = x * 0.55 + (x * x * (3 - 2 * x)) * 0.45 + 0.04 * x
    v, u = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    x = x * (1 - 0.42 * np.clip((u * u + 0.8 * v * v) / 1.8, 0, 1) ** 1.4)[..., None]
    rng = np.random.default_rng(frame)
    grain = rng.normal(0, 1, (h, w)).astype(np.float32)
    near = sum(np.roll(grain, k, a) for k in (-1, 1) for a in (0, 1))  # a grain is round: the same to every side
    grain = (grain + 0.45 * near) / (1 + 4 * 0.45 ** 2) ** 0.5
    x = x + grain[..., None] * (0.013 * (1 - 0.6 * np.clip(grey, 0, 1)))[..., None]
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8))


if __name__ == "__main__":
    film(Image.open(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 0).save(sys.argv[2])
