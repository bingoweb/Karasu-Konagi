"""kefen_leke.py <kinds…>: the generated shrouds have light and black shade painted into their skins, so they looked like weathered stone. Each skin is made linen again: its painted shade is taken back to what the threads themselves differ by, its hue to that of unbleached linen, and then a photograph of runs (surfaceimperfections_011) is laid round the body, with earth climbing from the hem and damp under the ropes and folds. Works from the clean skin it keeps beside the packed one; can be run again. With "yaz" the skins go to the game's data as well."""
import os
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]
IZ = np.asarray(Image.open(K + "/materials/surfaceimperfections_011/SurfaceImperfections011_2K-JPG_Color.jpg").convert("L")).astype(np.float32) / 255; M = IZ.shape[0]
YUMUSAK = {y: gaussian_filter(IZ, y, mode="wrap") for y in (1.0, 7.0, 40.0)}
KETEN = np.array([1.20, 1.0, 0.76]); KIR = np.array([0.40, 0.29, 0.19]); HUY = {"nine": (0.31, 1.0), "kambur": (0.72, 0.9), "iri": (0.07, 0.8), "bagli": (0.53, 0.9)}  # where on the photograph each begins, how dirty
for k in [a for a in sys.argv[1:] if a != "yaz"]:
    P = Path(f"{S}/orman/olu5/paket_{k}/e_olu_{k}_renk.jpg"); temiz = P.with_name("temiz_renk.jpg"); f = f"{S}/orman/olu5/pis_{k}/olu_{k}/"; kay, cok = HUY[k]
    if not temiz.exists(): shutil.copy2(P, temiz)
    C = np.asarray(Image.open(temiz).convert("RGB")).astype(np.float32) / 255; N = C.shape[0]
    yer, uv, u = np.fromfile(f + "nokta.ham", np.float32).reshape(-1, 3), np.fromfile(f + "uv.ham", np.float32).reshape(-1, 2), np.fromfile(f + "ucgen.ham", np.uint32).reshape(-1, 3)
    R = np.random.default_rng(3); X = np.zeros((N, N, 3), np.float32); dolu = np.zeros((N, N), bool)
    for _ in range(max(12, 9_000_000 // len(u))):
        a = R.random((len(u), 2)); s = np.sqrt(a[:, :1]); w = np.concatenate([1 - s, s * (1 - a[:, 1:]), s * a[:, 1:]], 1)[:, :, None]; q, p = (uv[u] * w).sum(1), (yer[u] * w).sum(1)
        x, y = np.clip((q[:, 0] * N).astype(int), 0, N - 1), np.clip(((1 - q[:, 1]) * N).astype(int), 0, N - 1); X[y, x] = p; dolu[y, x] = True
    X = X[tuple(distance_transform_edt(~dolu, return_distances=False, return_indices=True))]
    z = X[..., 2] - yer[:, 2].min(); orta = np.median(yer[:, :2], 0); aci = np.arctan2(X[..., 1] - orta[1], X[..., 0] - orta[0])
    def bak(boy, kayma, yay): return map_coordinates(YUMUSAK[yay], [((-z / boy + kayma + kay) % 1) * M, ((aci * 0.24 / boy + kayma * 1.7 + kay * 2.3) % 1) * M], order=1, mode="grid-wrap")
    ince, genis, puslu = bak(0.62, 0.13, 1.0), bak(1.25, 0.58, 7.0), bak(2.1, 0.27, 40.0)
    L = C ** 2.2; g = L.mean(2); keten = 0.17 * (np.clip(g, 0.004, 1) / max(float(np.percentile(g[dolu], 55)), 0.02)) ** 0.28; keten = np.clip(keten, 0.05, 0.27)
    kosar = np.clip((ince - 0.16) * 1.5, 0, 1) * 0.5 + np.clip((genis - 0.13) * 2.6, 0, 1) * 0.6; etek = np.clip((0.50 - z) / 0.50, 0, 1) ** 1.4; catlak = np.clip((np.percentile(g[dolu], 30) - g) / max(float(np.percentile(g[dolu], 30)), 1e-3), 0, 1)
    esik = np.percentile(puslu[dolu], 45); nem = np.clip((puslu - esik) / (np.percentile(puslu[dolu], 92) - esik), 0, 1)
    kir = np.clip((kosar * (0.9 + 0.7 * etek) + etek * 0.55 + 0.22 * catlak + 0.30 * nem) * cok + np.clip((0.17 + 0.10 * (ince - 0.3) - z) / 0.17, 0, 1) * 0.75, 0, 1)[..., None]
    D = keten[..., None] * KETEN * (1 - kir + kir * KIR) * (1 - 0.28 * nem[..., None])
    if k == "nine":  # under her hood there is no face, only the dark: that is left as it was
        yuz = np.clip((0.012 - gaussian_filter(g, 5)) / 0.008, 0, 1) * np.clip((z - 0.92) / 0.05, 0, 1); print("  yuzdeki karanlik", (yuz > 0.5)[dolu].mean().round(3)); D = D * (1 - 0.985 * gaussian_filter(yuz, 2)[..., None])
    Image.fromarray((np.clip(D, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(P, quality=90, subsampling=0)
    if "yaz" in sys.argv: shutil.copy2(P, f"{S}/canli/public/yol/{P.name}")
    print(f"KEFEN LEKE {k}: dolu {dolu.mean():.2f} | kir ort {kir[dolu].mean():.2f} | renk ort {D[dolu].mean(0).round(3)}")
