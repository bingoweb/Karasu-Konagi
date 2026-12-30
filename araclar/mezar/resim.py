"""resim.py -- <library> <public folder>: the eight scans the graveyard's ground and the house behind it are made of, in one stack: colour, and beside it which way the grain faces, how high it stands and how dull it is."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; K, out = Path(sys.argv[1]) / "materials", Path(sys.argv[2])
def ac(p, mod):
    im = Image.open(p)
    if im.mode.startswith("I"): a = np.asarray(im).astype(np.float32); im = Image.fromarray(np.clip(a / max(a.max(), 1) * 255, 0, 255).astype(np.uint8))
    im = im.convert(mod); return np.asarray(im if im.size == (2048, 2048) else im.resize((2048, 2048), Image.LANCZOS))[::-1]
renk, bicim = [], []
for d, ad in (("decay_leaves", "dry_decay_leaves"), ("brown_mud_03", "brown_mud_03"), ("brown_mud_dry", "brown_mud_dry"), ("excavated_soil_wall", "excavated_soil_wall"), ("leaves_forest_ground", "leaves_forest_ground"), ("broken_wall", "broken_wall"), ("clay_roof_tiles_02", "clay_roof_tiles_02"), ("dark_wooden_planks", "dark_wooden_planks")):
    def f(k):
        L = sorted((K / d).glob(f"{ad}_{k}_*.*"), key=lambda p: ("2k" not in p.name, p.name)); return L[0]
    n, r, h, c = ac(f("nor_gl"), "RGB"), ac(f("rough"), "L"), ac(f("disp"), "L").astype(np.float32), ac(f("diff"), "RGB"); lo, hi = np.percentile(h, [1, 99]); h = np.clip((h - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)
    renk.append(np.dstack([c, np.full((2048, 2048), 255, np.uint8)])); bicim.append(np.dstack([n[..., 0], n[..., 1], h, r])); print(ad, f("diff").name, (c / 255).mean((0, 1)).round(3), "puruz", (r / 255).mean().round(2), flush=True)
np.stack(renk).tofile(out / "zemin_renk.bin"); np.stack(bicim).tofile(out / "zemin_bicim.bin")
