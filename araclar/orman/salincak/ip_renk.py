"""ip_renk.py [yaz]: the generated rope was painted patch by patch, and one side is much paler above a line than below it. Evens its colour out by height AND by side (2 cm by 15 degrees); the strands' own light and dark stays. Always starts from the untouched picture."""
import os
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
D = Path(os.environ["KARASU_CALISMA"] + "/orman/salincak"); P = D / "pis/salincak"; asil, hedef = D / "paket/e_salincak_renk_asil.jpg", D / "paket/e_salincak_renk.jpg"
if not asil.exists(): asil.write_bytes(hedef.read_bytes())
lin = (np.asarray(Image.open(asil).convert("RGB")).astype(np.float32) / 255) ** 2.2; N = lin.shape[0]
p = np.fromfile(P / "nokta.ham", np.float32).reshape(-1, 3); uv = np.fromfile(P / "uv.ham", np.float32).reshape(-1, 2); t = np.fromfile(P / "ucgen.ham", np.uint32).reshape(-1, 3); m = p[t].mean(1); z0 = float(p[:, 2].min()); ip = (m[:, 2] > z0 + 0.16) & (m[:, 2] < -0.09)
DZ, NA = 0.02, 24; NZ = int(np.ceil((-0.09 - z0 - 0.16) / DZ)); zi = np.clip(((m[:, 2] - z0 - 0.16) / DZ).astype(int), 0, NZ - 1); yan = (m[:, 0] > 0).astype(int); orta = np.zeros((2, NZ, 2))
for y in (0, 1):
    for j in range(NZ): k = ip & (yan == y) & (zi == j); orta[y, j] = m[k, :2].mean(0) if k.any() else orta[y, j - 1]
    orta[y] = gaussian_filter(orta[y], (2, 0), mode="nearest")
c = orta[yan, zi]; ai = (((np.arctan2(m[:, 1] - c[:, 1], m[:, 0] - c[:, 0]) / (2 * np.pi)) % 1) * NA).astype(int) % NA; hucre = yan * NZ * NA + zi * NA + ai
im = Image.new("I", (N, N), -1); d = ImageDraw.Draw(im)
for k in np.flatnonzero(ip): d.polygon([(float(a) * N, float(1 - b) * N) for a, b in uv[t[k]]], fill=int(hucre[k]), outline=int(hucre[k]))
H = np.asarray(im); k = H >= 0; h = H[k]; n = 2 * NZ * NA; say = np.bincount(h, minlength=n); T = np.stack([np.bincount(h, lin[..., q][k], n) for q in range(3)], 1)
say, T = say.reshape(2, NZ, NA), T.reshape(2, NZ, NA, 3); s = (0, 0.8, 0.8); w = gaussian_filter(say.astype(float), s, mode=("nearest", "nearest", "wrap")); O = np.stack([gaussian_filter(T[..., q], s, mode=("nearest", "nearest", "wrap")) for q in range(3)], -1) / np.maximum(w, 1e-6)[..., None]
hed = np.median(O.reshape(-1, 3)[w.ravel() > 1], 0); kaz = np.clip(hed / np.maximum(O, 1e-4), 0.4, 2.5); cik = lin.copy(); cik[k] *= kaz.reshape(-1, 3)[h]
def dok(X, ad):
    Q = np.bincount(h, X.mean(2)[k], n).reshape(2, NZ, NA) / np.maximum(say, 1); q = Q[say > 20]; print(ad, "hucre parlakligi %5/50/95", np.percentile(q, [5, 50, 95]).round(3), "| 8 cm boyunca degisim en cok", np.abs(np.diff(Q.reshape(2, -1, NA)[:, : NZ // 4 * 4].reshape(2, NZ // 4, 4, NA).mean(2).reshape(2, NZ // 4, 4, -1).mean(3), axis=1)).max().round(3))
dok(lin, "once "); dok(cik, "sonra")
if sys.argv[1:] == ["yaz"]:
    Image.fromarray((np.clip(cik, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(hedef, quality=90, subsampling=0); print("YAZDI")
