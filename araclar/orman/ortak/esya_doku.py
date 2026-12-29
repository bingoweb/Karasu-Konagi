"""esya_doku.py <baked> <out> [name …] : the baked skins as pictures for the browser: colour; relief in the thing's own axes; dullness (red) and sky (green).
What no triangle covers is filled from its neighbours, near and far: black there would creep over every seam as soon as the picture is seen from afar (the coarser levels mix it in)."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None


def filled(a, there):
    """a (h, w, c) with everything outside `there` taken from the nearest that is known: halved until all is covered, then brought back up (push and pull)."""
    a = a.astype(np.float32) if a.ndim == 3 else a.astype(np.float32)[..., None]
    levels, w = [], there.astype(np.float32)[..., None]
    x = a * w
    while min(x.shape[:2]) > 1 and (w.min() <= 0 or not levels):
        levels.append((x, w))
        h, b = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2
        s, v = (sum(q[i:h:2, j:b:2] for i in (0, 1) for j in (0, 1)) for q in (x, w))
        k = np.maximum(v, 1e-9)
        x, w = np.where(v > 0, s / k, 0), (v > 0).astype(np.float32)
    out = x
    for x, w in reversed(levels):
        up = out.repeat(2, 0).repeat(2, 1)
        pad = [(0, max(x.shape[i] - up.shape[i], 0)) for i in (0, 1)]
        up = np.pad(up, (*pad, (0, 0)), "edge")[: x.shape[0], : x.shape[1]]
        out = np.where(w > 0, x / np.maximum(w, 1e-9), up)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    kok, out, only = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    for d in sorted(kok.iterdir()):
        if not (d / "gok.png").exists() or (only and d.name not in only):
            continue
        renk, bicim, puruz, gok = (np.asarray(Image.open(d / f"{n}.png").convert("RGB")) for n in ("renk", "bicim", "puruz", "gok"))
        there = bicim.max(-1) > 6  # a direction is never black
        Image.fromarray(filled(renk, there)).save(out / f"e_{d.name}_renk.jpg", quality=88)
        Image.fromarray(filled(bicim, there)).save(out / f"e_{d.name}_bicim.jpg", quality=92, subsampling=0)
        m = np.zeros((*there.shape, 3), np.uint8)
        m[..., 0], m[..., 1] = puruz[..., 0], gok[..., 0]
        if (d / "metal.png").exists():
            m[..., 2] = np.asarray(Image.open(d / "metal.png").convert("RGB"))[..., 0]
        if (d / "ortu.png").exists():  # a pane: how much it hides of what is behind it
            m[..., 2] = np.asarray(Image.open(d / "ortu.png").convert("RGB").resize(m.shape[1::-1], Image.LANCZOS))[..., 0]
        Image.fromarray(filled(m, there)).save(out / f"e_{d.name}_mat.jpg", quality=88, subsampling=0)
        if (d / "isik.npy").exists():  # the light of lamps that never move
            isik = np.load(d / "isik.npy").astype(np.float32)[::-1]
            en = float(np.percentile(isik.max(-1), 99.95))
            x = np.clip(isik / en, 0, 1)
            x = (np.where(x < 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055) * 255).round()
            f = max(there.shape[0] // x.shape[0], 1)
            t = there[f // 2 :: f, f // 2 :: f][: x.shape[0], : x.shape[1]]
            Image.fromarray(filled(x, t) if t.shape == x.shape[:2] else x.astype(np.uint8)).save(out / f"e_{d.name}_isik.jpg", quality=90, subsampling=0)
            kayit = json.loads((out / "isiklar.json").read_text(encoding="utf-8")) if (out / "isiklar.json").exists() else {}
            kayit[d.name] = round(en, 4)
            (out / "isiklar.json").write_text(json.dumps(kayit), encoding="utf-8")
        print("DOKU", d.name, there.shape, "dolu %", round(100 * float(there.mean())), [round((out / f"e_{d.name}_{k}.jpg").stat().st_size / 1024) for k in ("renk", "bicim", "mat")], "KB")
