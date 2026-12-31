"""mum_yap.py -- run after egrelti.py: burnt-down candles with their wicks, turned out of one photograph (mum_dipleri): at every height as thick as it is there; so many of them stand in the wax on each stone."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, zoom
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]; sys.path.insert(0, S + "/orman"); import agac_ham as H
O = Path(S + "/canli/public/sapel"); H.OUT = str(O) + "/"; r = np.random.default_rng(9)
A = np.asarray(Image.open(K + "/resim_uretim/mum_dipleri.png").convert("RGB")).astype(np.float32) / 255; o = A.shape[1] / 740; KU = [(40, 138, 215), (138, 217, 128), (233, 297, 80), (308, 362, 125), (378, 443, 165), (444, 513, 138), (631, 698, 146)]  # left, right, top; the foot of all: 342
al = 1 - np.clip((A[..., 1] - A[..., 0] + 0.02) / 0.08, 0, 1); i = distance_transform_edt(al < 0.9, return_distances=False, return_indices=True); C = np.where((al < 0.9)[..., None], A[tuple(i)], A); N = 1024; L = np.zeros((N, N, 3), np.float32); hu = N // 7; M = []; FITIL = []
for k, (x0, x1, y0) in enumerate(KU):
    a = al[int(y0 * o):int(342 * o), int(x0 * o):int(x1 * o)] > 0.5; c = C[int(y0 * o):int(342 * o), int(x0 * o):int(x1 * o)]; h, w = a.shape; im = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((hu - 2, N), Image.LANCZOS)) / 255; L[:, k * hu + 1:k * hu + hu - 1] = im; L[:, k * hu] = im[:, 0]; L[:, k * hu + hu - 1] = im[:, -1]
    sat = np.flatnonzero(a.sum(1) > 3); ust = sat[0]; so = sat[-1]; wd = a.sum(1); govde = next(j for j in range(ust, so) if wd[j] > 0.35 * w); FITIL.append((govde - 0.5) / h); Q = np.unique(np.r_[np.linspace(ust, govde - 1, 5), govde + 2, np.linspace(govde + 5, so, 26)].astype(int)); P, U, R_ = [], [], 14; f = np.linspace(0, 2 * np.pi, R_ + 1)
    for j in Q:
        q = np.flatnonzero(a[j]); s0, s1 = q[0], q[-1]; m, y = (s0 + s1) / 2, (s1 - s0) / 2 + .5; y *= 1 + 0.75 * max(0.0, 1 - (so - j) / (0.13 * h)) ** 2.2;  # where it stands it has melted into a collar
        P.append(np.c_[(m - w / 2 + y * np.cos(f)), y * np.sin(f) * (1 + 0.08 * np.sin(2 * f + k)), np.full(R_ + 1, so - j)] * 0.00052 / o); U.append(np.c_[(k * hu + 1 + (m + min(y, w / 2) * 0.93 * np.cos(f)) / w * (hu - 2)) / N, np.full(R_ + 1, (j + .5) / h)])
    P, U = np.array(P), np.array(U); G = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); mm = P.mean(1, keepdims=True); G *= np.where(((P - mm) * G).sum(-1, keepdims=True) + 1e-12 < 0, -1, 1); G /= np.maximum(np.linalg.norm(G, axis=-1, keepdims=True), 1e-12); G[:, -1] = G[:, 0]; id_ = np.arange(P.shape[0] * (R_ + 1)).reshape(P.shape[0], R_ + 1); t = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 3); H.paketle(f"dikmum_{k}", [(P.reshape(-1, 3), G.reshape(-1, 3), U.reshape(-1, 2), t)], [0]); M.append(P.reshape(-1, 3))
np.dstack([(L * 255 + .5).clip(0, 255), np.full((N, N), 255)]).astype(np.uint8).tofile(O / "dal_dikmum.bin"); lu = gaussian_filter(L @ np.array([.3, .59, .11]), 1); lu -= gaussian_filter(lu, 12); gy, gx = np.gradient(lu); no = np.dstack([-gx * 12, gaussian_filter(gy, (10, 1)) * 0.6, np.ones_like(lu)]); no /= np.linalg.norm(no, axis=-1, keepdims=True); B = np.dstack([no[..., :2] * .5 + .5, np.full_like(lu, 0.42), np.ones_like(lu)]).reshape(N // 2, 2, N // 2, 2, 4).mean((1, 3)); (B * 255 + .5).clip(0, 255).astype(np.uint8).tofile(O / "dal_dikmum_b.bin")
Yr = json.load(open(O / "yerler.json")); T = json.load(open(O / "sapel.json")); YP = json.load(open(S + "/sapel/parca.json"))["yerler"]; oku = lambda ad: np.fromfile(f"{S}/sapel/pis/{ad}/nokta.ham", np.float32).reshape(-1, 3)
for k in range(7): Yr[f"dikmum_{k}"] = []
ESKI = [(np.array(m).reshape(3, 4)[:, 3], k) for k in range(1, 5) for m in Yr[f"mum_{k}"]]
for k in range(1, 5): Yr[f"mum_{k}"] = []  # the scanned stumps are of another, crusted wax: only one kind of candle stands here
dun = lambda ad, m: oku(ad) @ np.array(m).reshape(3, 4)[:, :3].T + np.array(m).reshape(3, 4)[:, 3]
tas = [("dtas_1", 0), ("dtas_2", 0), ("dtas_3", 0), ("dtas_4", 0), ("dtas_1", 1), ("dtas_2", 1), ("dtas_3", 1)]; say = []; ALT = []
for s, (ad, w) in enumerate(tas):
    P = dun(ad, YP[ad][w]);
    if ad == "dtas_4": P = np.vstack([P, dun("dtas_5", YP["dtas_5"][0])])
    mu = dun(f"mumlar_{s + 1}", YP[f"mumlar_{s + 1}"][0]); at = cKDTree(P[:, :2]); mt = cKDTree(mu[:, :2]); koy = []; den = 0; ko = np.percentile(mu, 50, 0); den = 0
    tb = np.linalg.inv(np.vstack([np.array(YP["tabut"][s]).reshape(3, 4), [0, 0, 0, 1]]))
    if s == 0:  # where the scanned stumps stood the wax has their hollows and their wicks: there stand candles of the other kind
        for q, k in ESKI: koy.append(q[:2]); f = r.uniform(0, 6.283); c_, s_ = math.cos(f), math.sin(f); by = [0, 0.45, 0.55, 0.75, 1.0][k] * r.uniform(0.9, 1.15); Yr[f"dikmum_{[0, 4, 5, 3][k - 1]}"].append([round(float(v), 5) for v in (c_ * 1.12, -s_ * 1.12, 0, q[0], s_ * 1.12, c_ * 1.12, 0, q[1], 0, 0, by, q[2] - 0.008)])
    while len(koy) < (11 if s == 0 else 8) and den < 6000:
        den += 1; q = mu[r.integers(len(mu)), :2] + r.normal(0, 0.035 if s == 0 else 0.065 if s in (3, 4) else 0.045, 2); a = P[at.query_ball_point(q, 0.03), 2]; cevre = [at.query_ball_point(q + 0.026 * np.array([math.cos(w_), math.sin(w_)]), 0.016) for w_ in np.arange(8) * math.pi / 4]; b = mu[mt.query_ball_point(q, 0.03), 2]
        if len(a) < 2 or not mt.query_ball_point(q, 0.075) or any(not c_ or P[c_, 2].max() < a.max() - (0.03 if s == 0 else 0.012) for c_ in cevre): continue  # never over the edge
        lo = tb @ np.array([*q, np.max(a), 1])
        z = np.max(a); a = a[a > z - 0.03]
        if np.ptp(a) > 0.016 or z < T["taslar"][s]["yer"][2] - 0.07 or (len(b) and np.max(b) > z + 0.022) or np.hypot(*(q - np.array(T["fener"][:2]))) < 0.17 or any(np.hypot(*(q - p)) < 0.045 for p in koy): continue
        alt = abs(lo[0]) < 1.02 and abs(lo[1]) < 0.44; koy.append(q); k = int(r.choice(7, p=[.3, .1, .05, .1, .2, .15, .1])); f = r.uniform(0, 6.283); ol = r.uniform(0.85, 1.15); by = r.uniform(0.55, 1.1); e = r.normal(0, 0.05, 2); X = np.array([math.cos(f), math.sin(f), 0]); n = np.array([*e, 1]); n /= np.linalg.norm(n); X -= n * (X @ n); X /= np.linalg.norm(X); Yr[f"dikmum_{k}"].append([round(float(v), 5) for v in np.c_[X * ol, np.cross(n, X) * ol, n * ol * by, [q[0], q[1], max(np.median(a), np.median(b[b < z + 0.022]) if (b < z + 0.022).any() else -9) - 0.006]].ravel()])
        if alt: ALT.append([s + 1, f"dikmum_{k}", len(Yr[f"dikmum_{k}"]) - 1])  # there the coffin will stand
    say.append(len(koy))
json.dump(Yr, open(O / "yerler.json", "w")); T["ezilen"] = ALT; json.dump(T, open(O / "sapel.json", "w")); print("MUM", say, "tabutun altinda", len(ALT))

# the photograph brought its own lamp: bright stripes and brown shadows that made brass of the wax. What is left is old tallow, a little dirty, its wick burnt black
def sondur():
    f = O / "dal_dikmum.bin"; a = np.frombuffer(f.read_bytes(), np.uint8).reshape(1024, 1024, 4).copy(); c = (a[..., :3].astype(np.float32) / 255) ** 2.2; l = c.mean(-1); m = float(np.median(l[a[..., 3] > 128])); g = np.clip((np.maximum(l, 1e-4) / m) ** 0.2, 0.62, 1.15); fitil = np.clip((0.12 - l / m) / 0.08, 0, 1)
    for k, v in enumerate(FITIL): u = np.clip((v * 1024 - np.arange(1024)) / 6, 0, 1); fitil[:, k * hu:(k + 1) * hu] = np.maximum(fitil[:, k * hu:(k + 1) * hu], u[:, None])  # whatever stands thin above the body of the candle is wick
    # age: soot round the wick, running down in tongues; dust where the drops leave ledges; tallow gone yellow in clouds; the foot dark from the stone
    q = np.random.default_rng(4); gur = lambda sy, sx: (lambda n: n / n.std())(gaussian_filter(q.normal(size=(1024, 1024)).astype(np.float32), (sy, sx), mode=("nearest", "wrap"))); bulut, dil, toz = gur(130, 14), gur(90, 5), gur(4, 2); d = np.zeros((1024, 1024), np.float32); ay = np.zeros_like(d)
    for k, v in enumerate(FITIL): d[:, k * hu:(k + 1) * hu] = ((np.arange(1024) - v * 1024) / 1024)[:, None]; ay[:, k * hu:(k + 1) * hu] = np.clip((np.arange(1024) / 1024 - 0.72) / 0.25, 0, 1)[:, None]
    is_ = np.clip(1.3 - d / np.clip(0.17 + 0.09 * dil, 0.05, 0.5), 0, 1) ** 1.3; kir = np.clip(0.30 + 0.28 * bulut + 0.16 * toz + 0.7 * ay + 1.6 * np.clip(0.95 - g, 0, 0.3), 0, 1)
    renk_ = np.array([0.44, 0.36, 0.235], np.float32) * (1 - kir[..., None]) + np.array([0.17, 0.125, 0.075], np.float32) * kir[..., None]; renk_ = renk_ * (1 - 0.86 * is_[..., None]) + np.array([0.018, 0.015, 0.013], np.float32) * 0.86 * is_[..., None]
    y = renk_ * g[..., None] * (1 - fitil[..., None]) + np.array([0.012, 0.010, 0.009], np.float32) * fitil[..., None]; a[..., :3] = (np.clip(y, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8); f.write_bytes(a.tobytes())
    f = O / "dal_dikmum_b.bin"; b = np.frombuffer(f.read_bytes(), np.uint8).reshape(512, 512, 4).copy(); b[..., 2] = (120 + 110 * np.clip(kir[::2, ::2] + is_[::2, ::2], 0, 1)).astype(np.uint8); f.write_bytes(b.tobytes()); print("MUM sonuk", round(m, 3), "fitil", round(float((fitil > 0.5)[a[..., 3] > 128].mean()), 3))
sondur()
