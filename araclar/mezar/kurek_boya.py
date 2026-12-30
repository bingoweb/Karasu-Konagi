"""kurek_boya.py -- <skins of the baker> <library> <out>: the spade's blade as it comes out of clay: rusted iron, bare along the edge that cuts, tonight's clay still sticking to it. The baker left it black, for bare metal has no colour of its own to bake."""
import sys, json, numpy as np
from PIL import Image
giris, kay, out = sys.argv[1:4]; N = 1024
J = json.load(open(giris + "/esya.json"))["kurek"]; d = J["duzeyler"][0]; ham = open(giris + "/e_kurek.bin", "rb").read(); v = np.frombuffer(ham, np.uint16, d["nokta"] * 6, d["yer"]).reshape(-1, 6); t = np.frombuffer(ham, np.uint16, d["ucgen"] * 3, d["yer"] + d["nokta"] * 12).reshape(-1, 3).astype(int)
p = v[:, :3] / 65535 * np.array(J["boy"]) + np.array(J["kose"]); uv = v[:, 4:] / 65535 * N; uv[:, 1] = N - uv[:, 1]  # the picture stands on its head against the points
yer = np.full((N, N, 3), np.nan)
for a, b, c in t:
    A, B, C = uv[a], uv[b], uv[c]; lo = np.floor(np.minimum(np.minimum(A, B), C)).astype(int) - 1; hi = np.ceil(np.maximum(np.maximum(A, B), C)).astype(int) + 1; X, Y = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0] + 1, N)), np.arange(max(lo[1], 0), min(hi[1] + 1, N))); al = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
    if abs(al) < 1e-9 or not X.size: continue
    w1 = ((X + .5 - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y + .5 - A[1])) / al; w2 = ((B[0] - A[0]) * (Y + .5 - A[1]) - (X + .5 - A[0]) * (B[1] - A[1])) / al; ic = (w1 > -.6) & (w2 > -.6) & (w1 + w2 < 1.6)
    yer[Y[ic], X[ic]] = (p[a] + w1[..., None] * (p[b] - p[a]) + w2[..., None] * (p[c] - p[a]))[ic]
ac = lambda ad, tur: np.asarray(Image.open(f"{kay}/materials/{ad}/{ad}_{tur}_2k.jpg").convert("RGB"), float) / 255
renk, mat = (np.asarray(Image.open(f"{giris}/e_kurek_{k}.jpg").convert("RGB"), float) / 255 for k in ("renk", "mat")); var = np.isfinite(yer[..., 0]); q = np.nan_to_num(yer); x, y, z = q[..., 0], q[..., 1], q[..., 2]
parlak = renk.max(-1); agiz = var & (z < -0.20) & ~((np.abs(x) < 0.022) & (parlak > 0.30)); en = np.abs(x[agiz]).max(); print("agiz", agiz.sum(), "en", en, "uc", z[agiz].min())
def al_(im, m, kx=0.0): i = ((z / m + kx) % 1 * 2047).astype(int); j = ((x / m + 0.31 + kx) % 1 * 2047).astype(int); return im[i, j]
pas = al_(ac("rusty_metal_04", "diff"), 0.19); gri = pas.mean(-1, keepdims=True); demir = np.clip((gri[..., 0] - 0.17) / 0.16, 0, 1); pas = pas * (1 - demir[..., None]) + gri * np.array([0.62, 0.58, 0.53]) * demir[..., None]; toprak = al_(ac("brown_mud_dry", "diff"), 0.55, 0.17); kaba = al_(ac("brown_mud_dry", "diff"), 0.9, 0.6).mean(-1)
s = lambda f, a, b: np.sin(x * f + a) * np.sin(z * f * 0.8 + b); lek = 0.5 + 0.22 * s(38, 1.0, 0.4) + 0.16 * s(83, 2.1, 1.7) + 0.12 * s(171, 0.3, 2.9) + (kaba - kaba.mean()) * 1.3
uca = np.clip((-0.503 + 0.05 - z) / 0.05, 0, 1); kenar = np.maximum(np.clip(1 - (z + 0.503) / 0.014, 0, 1), np.clip(1 - (en - np.abs(x)) / 0.005, 0, 1) * (z < -0.24)); camur = np.clip((lek + uca * 0.34 - 0.60) / 0.12, 0, 1) * (1 - kenar * 0.8)
metal = np.clip(np.maximum(demir * 0.75, kenar * 0.95), 0, 1) * (1 - camur); r = pas * 0.72 * (1 - metal[..., None]) + np.array([0.60, 0.58, 0.55]) * metal[..., None]; r = r * (1 - camur[..., None]) + toprak * np.array([0.92, 0.80, 0.68]) * camur[..., None]; ruf = (0.62 - 0.30 * metal) * (1 - camur) + 0.72 * camur
a = agiz[..., None]; renk = np.where(a, r, renk); m2 = np.stack([ruf, mat[..., 1], metal], -1); mat = np.where(a, m2, mat * np.array([1, 1, 0]))
for ad, im in (("renk", renk), ("mat", mat)): Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).save(f"{out}/e_kurek_{ad}.jpg", quality=93, subsampling=0)
