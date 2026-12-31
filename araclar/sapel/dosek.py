"""dosek.py -- run after egrelti.py: what lies under the bracken of the chapel path: last years' fronds, fallen over each other, rotted dark below and rust-red on top. The ten fronds of dal_kuruegr are strewn on a square of
1.8 metres that repeats, each a little higher than what it lies on; it becomes the ninth picture in the stack of ground scans (zemin_renk, zemin_bicim)."""
import math, os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
O = Path(os.environ["KARASU_CALISMA"] + "/canli/public/sapel"); N = 2048; r = np.random.default_rng(11); BAYT = N * N * 4
L = np.frombuffer((O / "dal_kuruegr.bin").read_bytes(), np.uint8).reshape(N, N, 4); HU, HV = N // 5, N // 2
YAP = [Image.fromarray(L[j * HV:(j + 1) * HV, i * HU:(i + 1) * HU].copy(), "RGBA") for j in range(2) for i in range(5)]
zr = np.fromfile(O / "zemin_renk.bin", np.uint8, BAYT).reshape(N, N, 4)[..., :3].astype(np.float32) / 255; C = (zr ** 2.2) * 0.30; H = np.zeros((N, N), np.float32); say = 420
g1 = lambda a, s: gaussian_filter(a, s, mode="wrap")
for k in range(say):
    q = k / say; f = YAP[r.integers(10)]; boy = r.uniform(0.42, 0.85) / 1.8 * N; o = boy / HV; g = f.resize((max(8, int(HU * o * r.uniform(0.75, 1.1))), int(boy)), Image.LANCZOS)
    if r.uniform() < 0.5: g = g.transpose(Image.FLIP_LEFT_RIGHT)
    g = np.asarray(g.rotate(r.uniform(0, 360), Image.BICUBIC, expand=True)).astype(np.float32) / 255; a = np.clip((g[..., 3] - 0.35) / 0.3, 0, 1); c = g[..., :3] ** 2.2; h, w = a.shape; yy = (np.arange(h) + r.integers(N)) % N; xx = (np.arange(w) + r.integers(N)) % N; ix = np.ix_(yy, xx)
    ton = (0.35 + 0.65 * q ** 1.2) * r.uniform(0.7, 1.15); c = c * ton * np.array([1, r.uniform(0.86, 1.06), r.uniform(0.75, 1.1)], np.float32); lum = c.mean(-1) / max(float(c[a > 0.5].mean()) if (a > 0.5).any() else 1, 1e-4)
    golge = gaussian_filter(np.pad(a, 0), 9); C[ix] *= (1 - 0.42 * golge * (1 - a))[..., None]; alt = H[ix]; yer_ = 0.55 * float((alt * a).sum() / max(a.sum(), 1)) + 0.45 * alt; C[ix] = C[ix] * (1 - a[..., None]) + c * a[..., None]; H[ix] = alt * (1 - a) + (yer_ + 0.045 + 0.022 * np.clip(lum, 0, 2)) * a
H -= g1(H, 220); lo, hi = np.percentile(H, [1, 99]); B = np.clip((H - lo) / (hi - lo), 0, 1); S_ = g1(B, 0.8); gx = (np.roll(S_, -1, 1) - np.roll(S_, 1, 1)) * 9; gy = (np.roll(S_, -1, 0) - np.roll(S_, 1, 0)) * 9; u = np.sqrt(1 + gx ** 2 + gy ** 2); C *= (0.45 + 0.55 * np.clip(0.5 + (B - g1(B, 12)) * 2.2, 0, 1))[..., None]
renk = np.dstack([np.clip(C, 0, 1) ** (1 / 2.2), np.ones((N, N))]); bicim = np.dstack([0.5 - gx / u / 2, 0.5 - gy / u / 2, B, np.full((N, N), 0.86)])
for ad, x in (("zemin_renk", renk), ("zemin_bicim", bicim)):
    with open(O / f"{ad}.bin", "r+b") as d: d.seek(8 * BAYT); d.write((x * 255 + 0.5).astype(np.uint8).tobytes()); d.truncate()
print("DOSEK", "ortalama", C.mean((0, 1)).round(3), "yukseklik", round(float(hi - lo), 3)); Image.fromarray((renk[..., :3] * 255).astype(np.uint8)).resize((900, 900)).save(os.environ["KARASU_CALISMA"] + "/ky/dosek.png")
