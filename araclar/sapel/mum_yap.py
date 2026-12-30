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
al = 1 - np.clip((A[..., 1] - A[..., 0] + 0.02) / 0.08, 0, 1); i = distance_transform_edt(al < 0.9, return_distances=False, return_indices=True); C = np.where((al < 0.9)[..., None], A[tuple(i)], A); N = 1024; L = np.zeros((N, N, 3), np.float32); hu = N // 7; M = []
for k, (x0, x1, y0) in enumerate(KU):
    a = al[int(y0 * o):int(342 * o), int(x0 * o):int(x1 * o)] > 0.5; c = C[int(y0 * o):int(342 * o), int(x0 * o):int(x1 * o)]; h, w = a.shape; im = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((hu - 2, N), Image.LANCZOS)) / 255; L[:, k * hu + 1:k * hu + hu - 1] = im; L[:, k * hu] = im[:, 0]; L[:, k * hu + hu - 1] = im[:, -1]
    sat = np.flatnonzero(a.sum(1) > 3); ust = sat[0]; so = sat[-1]; wd = a.sum(1); govde = next(j for j in range(ust, so) if wd[j] > 0.35 * w); Q = np.unique(np.r_[np.linspace(ust, govde - 1, 5), govde + 2, np.linspace(govde + 5, so, 26)].astype(int)); P, U, R_ = [], [], 14; f = np.linspace(0, 2 * np.pi, R_ + 1)
    for j in Q:
        q = np.flatnonzero(a[j]); s0, s1 = q[0], q[-1]; m, y = (s0 + s1) / 2, (s1 - s0) / 2 + .5; P.append(np.c_[(m - w / 2 + y * np.cos(f)), y * np.sin(f) * (1 + 0.08 * np.sin(2 * f + k)), np.full(R_ + 1, so - j)] * 0.00052 / o); U.append(np.c_[(k * hu + 1 + (m + y * 0.93 * np.cos(f)) / w * (hu - 2)) / N, np.full(R_ + 1, (j + .5) / h)])
    P, U = np.array(P), np.array(U); G = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); mm = P.mean(1, keepdims=True); G *= np.where(((P - mm) * G).sum(-1, keepdims=True) + 1e-12 < 0, -1, 1); G /= np.maximum(np.linalg.norm(G, axis=-1, keepdims=True), 1e-12); G[:, -1] = G[:, 0]; id_ = np.arange(P.shape[0] * (R_ + 1)).reshape(P.shape[0], R_ + 1); t = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 3); H.paketle(f"dikmum_{k}", [(P.reshape(-1, 3), G.reshape(-1, 3), U.reshape(-1, 2), t)], [0]); M.append(P.reshape(-1, 3))
np.dstack([(L * 255 + .5).clip(0, 255), np.full((N, N), 255)]).astype(np.uint8).tofile(O / "dal_dikmum.bin"); lu = gaussian_filter(L @ np.array([.3, .59, .11]), 1); lu -= gaussian_filter(lu, 12); gy, gx = np.gradient(lu); no = np.dstack([-gx * 5, gy * 5, np.ones_like(lu)]); no /= np.linalg.norm(no, axis=-1, keepdims=True); B = np.dstack([no[..., :2] * .5 + .5, np.full_like(lu, 0.42), np.ones_like(lu)]).reshape(N // 2, 2, N // 2, 2, 4).mean((1, 3)); (B * 255 + .5).clip(0, 255).astype(np.uint8).tofile(O / "dal_dikmum_b.bin")
Yr = json.load(open(O / "yerler.json")); T = json.load(open(O / "sapel.json")); YP = json.load(open(S + "/sapel/parca.json"))["yerler"]; oku = lambda ad: np.fromfile(f"{S}/sapel/pis/{ad}/nokta.ham", np.float32).reshape(-1, 3)
for k in range(7): Yr[f"dikmum_{k}"] = []
dun = lambda ad, m: oku(ad) @ np.array(m).reshape(3, 4)[:, :3].T + np.array(m).reshape(3, 4)[:, 3]
tas = [("dtas_1", 0), ("dtas_2", 0), ("dtas_3", 0), ("dtas_4", 0), ("dtas_1", 1), ("dtas_2", 1), ("dtas_3", 1)]; say = []; ALT = []
for s, (ad, w) in enumerate(tas):
    P = dun(ad, YP[ad][w]);
    if ad == "dtas_4": P = np.vstack([P, dun("dtas_5", YP["dtas_5"][0])])
    mu = dun(f"mumlar_{s + 1}", YP[f"mumlar_{s + 1}"][0]); at = cKDTree(P[:, :2]); mt = cKDTree(mu[:, :2]); koy = []; ko = np.percentile(mu, 50, 0); den = 0
    tb = np.linalg.inv(np.vstack([np.array(YP["tabut"][s]).reshape(3, 4), [0, 0, 0, 1]]))
    while len(koy) < 7 and den < 6000:
        den += 1; q = mu[r.integers(len(mu)), :2] + r.normal(0, 0.035, 2); a = P[at.query_ball_point(q, 0.03), 2]; b = mu[mt.query_ball_point(q, 0.03), 2]
        if len(a) < 2 or len(b) < 2: continue
        lo = tb @ np.array([*q, np.max(a), 1])
        z = np.max(a); a = a[a > z - 0.03]
        if np.ptp(a) > 0.016 or z < T["taslar"][s]["yer"][2] - 0.07 or np.max(b) > z + 0.022 or np.hypot(*(q - np.array(T["fener"][:2]))) < 0.17 or any(np.hypot(*(q - p)) < 0.045 for p in koy): continue
        alt = abs(lo[0]) < 1.02 and abs(lo[1]) < 0.44; koy.append(q); k = int(r.choice(7, p=[.3, .1, .05, .1, .2, .15, .1])); f = r.uniform(0, 6.283); ol = r.uniform(0.85, 1.1); e = r.normal(0, 0.05, 2); X = np.array([math.cos(f), math.sin(f), 0]); n = np.array([*e, 1]); n /= np.linalg.norm(n); X -= n * (X @ n); X /= np.linalg.norm(X); Yr[f"dikmum_{k}"].append([round(float(v), 5) for v in np.c_[X * ol, np.cross(n, X) * ol, n * ol, [q[0], q[1], max(np.median(a), np.median(b[b < z + 0.022])) - 0.002]].ravel()])
        if alt: ALT.append([s + 1, f"dikmum_{k}", len(Yr[f"dikmum_{k}"]) - 1])  # there the coffin will stand
    say.append(len(koy))
json.dump(Yr, open(O / "yerler.json", "w")); T["ezilen"] = ALT; json.dump(T, open(O / "sapel.json", "w")); print("MUM", say, "tabutun altinda", len(ALT))
