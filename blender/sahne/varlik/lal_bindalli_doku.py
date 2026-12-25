"""The bindallı's surface from photographs of a real one (The Met, 86560, open access): velvet and gold, apart.

    uv run --no-project --with numpy --with scipy --with pillow python lal_bindalli_doku.py <86560_0.jpg> <86560_7.jpg> <out folder>

For each photograph (front, back) it writes:
- ``<name>_renk.png``: the colour, with the studio's light taken out (each of velvet and gold divided by its own light
  over some six centimetres, so the folds of the dress on its form do not come with it; the pile's crush and the
  thread's own sheen stay);
- ``<name>_sirma.png``: where the gold is (a soft mask from the thread's colour against the purple), red channel;
  how high the work stands (the gold over its padding, highest in the middle of each motif, with the thread's own
  relief from the photograph), green channel; the shadow the raised work throws on the velvet round it, blue channel.
Outside the dress (the white ground, the form's neck) the colour is the velvet's and there is no gold.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

VELVET = (0.0108, 0.0031, 0.0185)  # the photograph's velvet on average, in linear light: nearly black, as velvet is
GOLD = (0.72, 0.46, 0.19)  # its gold in hue, as bright as the metal is where it mirrors light (in the photograph half
# of each thread is in its own shadow)


def light(x, where, sigma):
    """x's slow light over the parts marked where (normalised convolution)."""
    num = ndimage.gaussian_filter(x * where, sigma)
    den = ndimage.gaussian_filter(where.astype(np.float64), sigma)
    return num / np.maximum(den, 1e-4)


def one(src, out):
    seen = np.asarray(Image.open(src).convert("RGB")).astype(np.float64) / 255
    r, b = seen[..., 0], seen[..., 2]
    lum = seen @ (0.2126, 0.7152, 0.0722)
    # the masks are read from the photograph as it is seen, the colours in linear light: averaged as they are seen, the
    # velvet came out ten times too light, a dusty lilac, and the gold a pale beige
    a = np.where(seen <= 0.04045, seen / 12.92, ((seen + 0.055) / 1.055) ** 2.4)
    bright = a @ (0.2126, 0.7152, 0.0722)
    gold = np.clip((r / (b + 0.02) - 1.15) / 0.35, 0, 1) * np.clip((r - 0.18) / 0.12, 0, 1)
    gold = ndimage.gaussian_filter(gold, 0.8)
    # the white ground and the form: bright, grey or cream, and large (the form shows through the slit too, cut off from
    # the rest, and came out as a pale strip down her front; a bright thread can be as pale, but is tiny)
    pale, count = ndimage.label((lum > 0.40) & (b > 0.72 * r))
    size = np.bincount(pale.ravel(), minlength=count + 1)
    size[0] = 0
    ground = ndimage.binary_dilation(size[pale] > 3000, iterations=8)
    velvet = (gold < 0.2) & ~ground
    thread = gold > 0.6
    sigma = 150  # some six centimetres at 25 pixels to the centimetre
    tone = np.zeros_like(a)
    for mask, want, weight in ((velvet, VELVET, 1 - gold), (thread, GOLD, gold)):
        flat = a / np.maximum(light(bright, mask, sigma), 0.0005)[..., None]
        tone += flat * (np.array(want) / flat[mask].mean(0)) * weight[..., None]
    tone[ground] = VELVET
    tone = np.clip(tone, 0, 1)
    # the work stands over its padding, highest in the middle of each motif, and the thread has its own relief
    body = ndimage.gaussian_filter(gold, 6) * gold
    relief = np.clip(lum - ndimage.gaussian_filter(lum, 4) + 0.5, 0, 1)
    height = np.clip(0.60 * body / max(body.max(), 1e-6) + 0.40 * gold * np.clip(0.5 + 1.6 * (relief - 0.5), 0, 1), 0, 1)
    gold[ground] = 0
    height[ground] = 0
    srgb = np.where(tone <= 0.0031308, tone * 12.92, 1.055 * tone ** (1 / 2.4) - 0.055)
    Image.fromarray((srgb * 255 + 0.5).astype(np.uint8)).save(out / f"{Path(src).stem}_renk.png")
    # some three millimetres of shade along every edge of the work, which stands two or three off the velvet
    shade = np.clip(2.2 * ndimage.gaussian_filter(gold, 5), 0, 1) * (1 - gold)
    pack = np.stack([gold, height, shade], -1)
    Image.fromarray((pack * 255 + 0.5).astype(np.uint8)).save(out / f"{Path(src).stem}_sirma.png")
    print("DOKU", Path(src).name, "sirma orani", round(float(gold[~ground].mean()), 3), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[2])
    out.mkdir(parents=True, exist_ok=True)
    for src in a[:2]:
        one(src, out)
