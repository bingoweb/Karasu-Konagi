"""kalas_katman.py -- <library> <public folder> <height.npy of exr_oku.py>: the seventh scan of the stack anew: weathered grey planks, turned so that their grain runs along u."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; K, out = Path(sys.argv[1]) / "materials/grey_wood", Path(sys.argv[2]); KAT = 7
def ac(k, mod):
    im = Image.open(next(K.glob(f"wood_planks_grey_{k}_4k.*")))
    if im.mode.startswith("I"): a = np.asarray(im).astype(np.float32); im = Image.fromarray(np.clip(a / max(a.max(), 1) * 255, 0, 255).astype(np.uint8))
    a = np.asarray(im.convert(mod).resize((2048, 2048), Image.LANCZOS))[::-1]; return a.swapaxes(0, 1)
c, n, r, h = ac("diff", "RGB"), ac("nor_gl", "RGB"), ac("rough", "L"), np.load(sys.argv[3]).swapaxes(0, 1).astype(np.float32); lo, hi = np.percentile(h, [1, 99]); h = np.clip((h - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)
for ad, a in (("zemin_renk.bin", np.dstack([c, np.full((2048, 2048), 255, np.uint8)])), ("zemin_bicim.bin", np.dstack([n[..., 1], n[..., 0], h, r]))):
    m = np.memmap(out / ad, np.uint8, "r+", shape=(8, 2048, 2048, 4)); m[KAT] = a; m.flush()
print("KALAS renk", (c / 255).mean((0, 1)).round(3), "puruz", (r / 255).mean().round(2), "dikis satirlari", np.argsort(c.mean((1, 2)))[:6])
