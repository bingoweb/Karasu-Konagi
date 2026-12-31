"""yaprak.py -- run after egrelti.py: fallen leaves, each for itself. Twelve oak, beech and hornbeam leaves cut out of one photograph (guz_yapraklari); every one curls a little, and they lie by the handful along the path and on its banks, wet and gone dark."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, label
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]; sys.path.insert(0, S + "/orman"); import agac_ham as H
O = Path(S + "/canli/public/sapel"); H.OUT = str(O) + "/"; r = np.random.default_rng(17); N = 2048; HU = 512
A = np.asarray(Image.open(K + "/resim_uretim/guz_yapraklari.png").convert("RGB")).astype(np.float32) / 255; al = 1 - np.clip((A[..., 1] - A[..., 0] + 0.02) / 0.10, 0, 1); C = A.copy(); C[..., 1] = np.minimum(C[..., 1], C[..., 0] * 0.66 + C[..., 2] * 0.34); et, n = label(al > 0.5); boy = np.bincount(et.ravel()); boy[0] = 0
L4 = np.zeros((N, N, 4), np.float32); en = []
for k, e in enumerate(np.argsort(-boy)[:12]):
    y, x = np.nonzero(et == e); y0, y1, x0, x1 = y.min() - 3, y.max() + 4, x.min() - 3, x.max() + 4; b = max(y1 - y0, x1 - x0); im = np.dstack([C[y0:y1, x0:x1] , al[y0:y1, x0:x1] * (gaussian_filter((et[y0:y1, x0:x1] == e).astype(np.float32), 1.5) > 0.05)]); ol = (HU - 8) / b; w, h = int((x1 - x0) * ol), int((y1 - y0) * ol); P = np.stack([np.asarray(Image.fromarray(im[..., c]).resize((w, h), Image.LANCZOS)) for c in range(4)], -1); X, Y_ = k % 4 * HU + (HU - w) // 2, k // 4 * HU + (HU - h) // 2; L4[Y_:Y_ + h, X:X + w] = P; en.append((X / N, (X + w) / N, Y_ / N, (Y_ + h) / N, w / h))
a4 = L4[..., 3].clip(0, 1); i = distance_transform_edt(a4 < 0.7, return_distances=False, return_indices=True); ren = L4[..., :3][tuple(i)]; (np.clip(np.dstack([ren, a4]), 0, 1) * 255 + .5).astype(np.uint8).tofile(O / "dal_guzyaprak.bin")
lu = gaussian_filter(ren @ np.array([.3, .59, .11]), 1.2); lu -= gaussian_filter(lu, 16); gy, gx = np.gradient(lu); no = np.dstack([-gx * 10, gy * 10, np.ones_like(lu)]); no /= np.linalg.norm(no, axis=-1, keepdims=True); B = np.dstack([no[..., :2] * .5 + .5, np.full_like(lu, 0.72), np.ones_like(lu)]).reshape(N // 2, 2, N // 2, 2, 4).mean((1, 3)); (np.clip(B, 0, 1) * 255 + .5).astype(np.uint8).tofile(O / "dal_guzyaprak_b.bin")
def avuc(yas, m, q_):
    P, Q, U, T, top = [], [], [], [], 0
    for f in yas:
        u0, u1, v0, v1, e = en[f["k"]]; s, t = np.meshgrid(np.linspace(0, 1, m + 1), np.linspace(0, 1, q_ + 1)); a, b = (s - .5) * f["boy"] * e, (t - .5) * f["boy"]; z = f["kiv"] * ((2 * s - 1) ** 2) * f["boy"] * e * .5 + f["uc"] * (t - .5) ** 2 * f["boy"] * 1.2; p = np.stack([a, b, z], -1).reshape(-1, 3)
        c, d = math.cos(f["yat"]), math.sin(f["yat"]); p = np.c_[p[:, 0], p[:, 1] * c - p[:, 2] * d, p[:, 1] * d + p[:, 2] * c]; c, d = math.cos(f["don"]), math.sin(f["don"]); p = np.c_[p[:, 0] * c - p[:, 1] * d, p[:, 0] * d + p[:, 1] * c, p[:, 2]]; p[:, 2] += f["z"] - p[:, 2].min(); p[:, :2] += f["at"]; G = p.reshape(q_ + 1, m + 1, 3); nn = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)).reshape(-1, 3); nn *= np.where(nn[:, 2:] < 0, -1, 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); k = np.arange((m + 1) * (q_ + 1)).reshape(q_ + 1, m + 1)
        P.append(p); Q.append(nn); U.append(np.stack([u0 + (u1 - u0) * s, v0 + (v1 - v0) * t], -1).reshape(-1, 2)); T.append(np.concatenate([np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:]], -1).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 3)]) + top); top += len(p)
    return np.vstack(P), np.vstack(Q), np.vstack(U), np.vstack(T)
CE = 6; Yr = json.load(open(O / "yerler.json")); J = json.load(open(O / "yer.json"))
for c in range(CE):
    yas = []
    for q in range(30):
        R_, w = 0.42 * r.uniform() ** 0.6, r.uniform(0, 6.283); yas.append(dict(k=int(r.integers(12)), boy=r.uniform(0.045, 0.095), kiv=r.uniform(-0.25, 0.75), uc=r.uniform(-0.3, 0.7), yat=r.normal(0, 0.22), don=r.uniform(0, 6.283), z=r.uniform(0.0, 0.012), at=np.array([R_ * math.cos(w), R_ * math.sin(w)])))
    H.paketle(f"guzyaprak_{c}", [avuc(yas, 2, 3), avuc(yas, 1, 2), avuc(yas[::2], 1, 1)], [0, 0.004, 0.012]); Yr[f"guzyaprak_{c}"] = []
v = np.load(S + "/sapel/v/yuzey.npz")["Z"]; F, KO = J["adim"], J["kose"]; Z = gaussian_filter(v, 0.05 / F); PQ = np.array(json.load(open(O / "yol.json"))["yol"])[:, :2]; yolu = cKDTree(PQ); say = 0
def ze(a, b): return float(Z[int(np.clip((b - KO[1]) / F, 0, Z.shape[0] - 1)), int(np.clip((a - KO[0]) / F, 0, Z.shape[1] - 1))])
TAS = np.array([t['yer'][:2] for t in json.load(open(O / 'sapel.json'))['taslar']]); COK = Z - gaussian_filter(Z, 0.55 / F)
for _ in range(5200):
    q = PQ[r.integers(len(PQ))] + r.normal(0, 1.0, 2); d = float(yolu.query(q)[0])
    if d > 2.3 or not 166 < q[1] < 212 or r.uniform() > (0.35 if d < 0.35 else 0.62 if d < 1.5 else 0.30): continue
    if np.linalg.norm(TAS - q, axis=1).min() < 1.05 or (q[1] < 180 and COK[int(np.clip((q[1] - KO[1]) / F, 0, Z.shape[0] - 1)), int(np.clip((q[0] - KO[0]) / F, 0, Z.shape[1] - 1))] < -0.012 and r.uniform() < 0.88) or (q[1] < 180 and r.uniform() < 0.45): continue
    a, b = q; h = 0.14; nn = np.array([-(ze(a + h, b) - ze(a - h, b)) / (2 * h), -(ze(a, b + h) - ze(a, b - h)) / (2 * h), 1.0]); nn /= np.linalg.norm(nn); f, o_ = r.uniform(0, 6.283), r.uniform(0.75, 1.15); xx = np.array([math.cos(f), math.sin(f), 0]); xx -= nn * (xx @ nn); xx /= np.linalg.norm(xx); yy = np.cross(nn, xx); z = np.mean([ze(a + u * .2, b + w * .2) for u, w in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))])
    if math.isfinite(z): say += 1; Yr[f"guzyaprak_{r.integers(CE)}"].append([round(float(t), 5) for t in np.c_[xx * o_, yy * o_, nn * o_, [a, b, z + 0.004]].ravel()])
json.dump(Yr, open(O / "yerler.json", "w")); print("YAPRAK", say, "avuc")
