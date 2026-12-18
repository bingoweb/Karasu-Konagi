"""One scanned human footprint (Hatala et al., doi:10.5061/dryad.rt0t0, CC0) to a level height map.

uv run --no-project --with numpy --with scipy python -I blender/kaba/iz_haritasi.py <scan.obj> <out.npy>
The map: 1 mm cells, metres, heel to toe along +x, a left foot; zero on the untouched mud, a soft edge all round.
"""
import sys
import numpy as np
from scipy import ndimage
from scipy.interpolate import griddata

CELL = 0.1  # cm, the scan's own unit


def level(v):
    w = v - v.mean(0)
    keep = np.ones(len(w), bool)
    for _ in range(6):  # the plane of the untouched surface, not of the hollow
        w = w - w[keep].mean(0)
        n = np.linalg.svd(w[keep], full_matrices=False)[2][2]
        n = n * np.sign(n[2])
        d = w @ n
        keep = np.abs(d - np.median(d)) < 1.2 * d.std()
    a = np.cross([0, 1, 0], n)
    a /= np.linalg.norm(a)
    return np.c_[w @ a, w @ np.cross(n, a), w @ n]


def main(src, out):
    with open(src, errors="replace") as fh:
        v = np.array([[float(x) for x in l.split()[1:4]] for l in fh if l.startswith("v ")])
    p = level(v)
    X, Y = np.meshgrid(*(np.arange(p[:, k].min(), p[:, k].max(), CELL) for k in (0, 1)))
    z = np.nan_to_num(griddata(p[:, :2], p[:, 2], (X, Y)) - np.percentile(p[:, 2], 60))
    z = ndimage.gaussian_filter(z, 0.8)
    # the largest hollow is the sole; the toes beside it belong to it, the sand tray's frame does not
    inner = np.zeros(z.shape, bool)
    inner[25:-25, 12:-12] = True
    lab, _ = ndimage.label(ndimage.binary_dilation((z < -0.3) & inner, iterations=5))
    foot = (lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1) & (z < -0.3)
    far = ndimage.distance_transform_edt(~foot) * CELL
    t = np.clip((far - 0.6) / 1.4, 0, 1)
    z = z * (1 - t * t * (3 - 2 * t))
    r, c = np.where(foot)
    pad = round(2 / CELL)
    z = z[max(0, r.min() - pad):r.max() + pad, max(0, c.min() - pad):c.max() + pad]
    np.save(out, (z / 100).astype("f4"))
    print("iz:", z.shape[1], "x", z.shape[0], "mm, taban", round(np.ptp(c) * CELL, 1), "cm, en derin", round(-z.min() * 10, 1), "mm")


main(*sys.argv[1:3])
