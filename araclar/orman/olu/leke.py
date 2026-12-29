"""leke.py: earth and lake water have run down the shroud of the one who stands close: a photograph of such runs (surfaceimperfections_011) laid round her, and the cloth under her wet hair and the rope soaked dark. Works from the clean skin it keeps beside the packed one; can be run again, before koy_yakin.py."""
import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]
P = Path(S + "/orman/olu5/paket_yakin/e_olu_yakin_renk.jpg"); temiz = P.with_name("temiz_renk.jpg")
if not temiz.exists():
    shutil.copy2(P, temiz)
C = np.asarray(Image.open(temiz).convert("RGB")).astype(np.float32) / 255; N = C.shape[0]; f = S + "/orman/olu5/pis_yakin/olu_yakin/"
yer, uv, u = np.fromfile(f + "nokta.ham", np.float32).reshape(-1, 3), np.fromfile(f + "uv.ham", np.float32).reshape(-1, 2), np.fromfile(f + "ucgen.ham", np.uint32).reshape(-1, 3)
R = np.random.default_rng(3); X = np.zeros((N, N, 3), np.float32); dolu = np.zeros((N, N), bool)
for _ in range(110):
    a = R.random((len(u), 2)); s = np.sqrt(a[:, :1]); w = np.concatenate([1 - s, s * (1 - a[:, 1:]), s * a[:, 1:]], 1)[:, :, None]; q, p = (uv[u] * w).sum(1), (yer[u] * w).sum(1)
    x, y = np.clip((q[:, 0] * N).astype(int), 0, N - 1), np.clip(((1 - q[:, 1]) * N).astype(int), 0, N - 1); X[y, x] = p; dolu[y, x] = True
X = X[tuple(distance_transform_edt(~dolu, return_distances=False, return_indices=True))]; print("LEKE dolu", dolu.mean().round(3))
IZ = np.asarray(Image.open(K + "/materials/surfaceimperfections_011/SurfaceImperfections011_2K-JPG_Color.jpg").convert("L")).astype(np.float32) / 255; M = IZ.shape[0]
aci = np.arctan2(X[..., 1] + 0.02, X[..., 0] - 0.01); z = X[..., 2]


def bak(boy, kay, yay):
    return map_coordinates(gaussian_filter(IZ, yay, mode="wrap"), [((-z / boy + kay) % 1) * M, ((aci * 0.24 / boy + kay * 1.7) % 1) * M], order=1, mode="grid-wrap")


ince, genis = bak(0.62, 0.13, 1.0), bak(1.25, 0.58, 7.0); derece = np.degrees(aci)
kosar = np.clip((ince - 0.16) * 1.5, 0, 1) * 0.55 + np.clip((genis - 0.13) * 2.6, 0, 1) * 0.55
sac = np.exp(-(((derece - 108) / 34) ** 2)) * np.clip((z - 0.75) / 0.25, 0, 1); ip = np.exp(-np.clip(1.50 - z, 0, 9) / (0.030 + 0.16 * genis)); etek = np.clip((0.55 - z) / 0.55, 0, 1)
islak = np.clip(sac * (0.45 + genis) + ip, 0, 1); kir = np.clip(kosar * (1.35 + 0.5 * etek) + etek * 0.45, 0, 1)[..., None]
L = C ** 2.2; g = L.mean(2, keepdims=True); L = L + np.clip(0.085 - g, 0, 1) * 0.75 * np.array([1.03, 1.0, 0.94])  # the generated cloth has black painted into its creases: the light makes them dark, not the skin
# the ropes round her arms are hemp, not linen: darker and browner, and a line of shade where they press into the cloth (paths read off her own relief: degrees round her, height)
YUKARI, ALT = np.array([(0, 135), (50, 118), (100, 145), (150, 175), (200, 183), (260, 185), (320, 185), (380, 183), (440, 172), (500, 155), (560, 140), (610, 125), (680, 118), (740, 125), (800, 130), (900, 133), (1000, 138), (1100, 143), (1180, 143), (1250, 158), (1330, 165), (1390, 180), (1440, 195)], float), np.array([(0, 240), (50, 265), (100, 262), (160, 248), (230, 235), (300, 215), (350, 212), (400, 228), (460, 240), (520, 255), (590, 268), (640, 268), (700, 258), (750, 235), (800, 205), (850, 187), (900, 175), (960, 165), (1020, 162), (1080, 158), (1180, 160), (1300, 175), (1390, 200), (1440, 235)], float)
tur = (np.degrees(np.arctan2(X[..., 1], X[..., 0])) % 360) * 4; uzak = np.full(tur.shape, 9.0); zy = {}
for ad, yol in (("u", YUKARI), ("a", ALT)):
    zc = 1.24 - np.interp(tur, yol[:, 0], yol[:, 1]) * 0.0004; eg = np.interp(tur, (yol[1:, 0] + yol[:-1, 0]) / 2, np.diff(yol[:, 1]) * 0.0004 / (np.diff(yol[:, 0]) / 4 * np.pi / 180 * 0.17)); uzak = np.minimum(uzak, np.abs(z - zc) / np.sqrt(1 + eg**2)); zy[ad] = zc
for p0, p1 in (((305, 200), (290, 250)), ((290, 250), (270, 400)), ((270, 400), (262, 470)), ((320, 200), (316, 460))):  # the two loose ends of the knot
    A_, B_ = np.array([p0[0] / 4 * np.pi / 180 * 0.17, 1.24 - p0[1] * 0.0004]), np.array([p1[0] / 4 * np.pi / 180 * 0.17, 1.24 - p1[1] * 0.0004]); Q_ = np.stack([tur / 4 * np.pi / 180 * 0.17, z], -1); h_ = np.clip(((Q_ - A_) @ (B_ - A_)) / ((B_ - A_) @ (B_ - A_)), 0, 1); uzak = np.minimum(uzak, np.linalg.norm(Q_ - A_ - h_[..., None] * (B_ - A_), axis=-1) + 0.0025)
urgan = np.clip((0.0078 - uzak) / 0.0012, 0, 1)[..., None]; dip = (np.exp(-(((uzak - 0.0095) / 0.0035) ** 2)) * (uzak > 0.0078))[..., None]; arasi = ((z < zy["u"]) & (z > zy["a"]) & (tur < 900))[..., None] * (1 - urgan)
L = L * (1 - 0.72 * dip) * (1 - 0.38 * arasi); L = L * (1 - urgan) + urgan * L * np.array([0.62, 0.47, 0.31])
D = L * (1 - kir + kir * np.array([0.34, 0.255, 0.17])) * (1 - 0.62 * islak[..., None]); Image.fromarray((np.clip(D, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(P, quality=92, subsampling=0)
print("LEKE bitti", "kir ort", kir.mean().round(2), "islak ort", islak.mean().round(2))
