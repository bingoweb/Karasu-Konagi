"""uzak_ot3.py: bracken goes on over the bare rise south-east of the road, where one looks back past the swing. Can be run again (key _uzak3)."""
import os
import json, numpy as np
from scipy.spatial import cKDTree
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"
p = np.fromfile(Y + "toprak_p.bin", np.float32).reshape(-1, 3); t = np.fromfile(Y + "toprak_t.bin", np.uint32).reshape(-1, 3); a, b, c = (p[t[:, i]].astype(float) for i in range(3)); T = cKDTree(((a + b + c) / 3)[:, :2])
def z(q):
    o = np.full(len(q), -np.inf); _, i = T.query(q, k=60)
    for j in range(60):
        g = i[:, j]; P, Q, R = a[g], b[g], c[g]; d = (Q[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1]); d[np.abs(d) < 1e-9] = 1e-9
        r = ((q[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (q[:, 1] - P[:, 1])) / d; v = ((Q[:, 0] - P[:, 0]) * (q[:, 1] - P[:, 1]) - (q[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1])) / d
        ic = (r >= -1e-6) & (v >= -1e-6) & (r + v <= 1 + 1e-6); o[ic] = np.maximum(o[ic], (P[:, 2] + r * (Q[:, 2] - P[:, 2]) + v * (R[:, 2] - P[:, 2]))[ic])
    return o
L = json.load(open(Y + "yerler.json")); eski = L.pop("_uzak3", None)
if eski:
    for ad, x in eski.items(): L[ad] = [v for v in L[ad] if (v[-9], v[-5]) not in {tuple(w) for w in x}]
r = np.random.default_rng(31); E = np.array([[v[-9], v[-5]] for ad, l in L.items() if ad.startswith("egrelti_") for v in l]); ET = cKDTree(E); W = json.load(open(Y + "yol_ham.json")); CC = cKDTree(np.array(W["C"])[:, :2])
q = np.c_[r.uniform(14, 122, 14000), r.uniform(-14, 40, 14000)]; dy, _ = CC.query(q); de, _ = ET.query(q); q = q[(dy > 14) & (de > 1.4)]; h = z(q); q, h = q[np.isfinite(h)], h[np.isfinite(h)]; obek = np.sin(q[:, 0] * 0.21 + 1.3 * np.sin(q[:, 1] * 0.17)) + np.sin(q[:, 1] * 0.33 + q[:, 0] * 0.09); q, h = q[obek > -0.55], h[obek > -0.55]; al, say = [], {}
for x, h_ in zip(q, h):
    if len(al) >= 900: break
    if al and np.min(np.hypot(*(np.array(al) - x).T)) < 1.6: continue
    al.append(x); ad = f"egrelti_0_{r.integers(0, 8)}"; o = float(r.uniform(0.9, 1.5)); aa = r.uniform(0, 6.283); co, si = np.cos(aa) * o, np.sin(aa) * o
    M = [round(float(v), 4) for v in (co, -si, 0, x[0], si, co, 0, x[1], 0, 0, o, h_ - 0.03)]; L[ad].append(M); say.setdefault(ad, []).append([M[-9], M[-5]])
L["_uzak3"] = say; json.dump(L, open(Y + "yerler.json", "w")); print("UZAK3", len(al), "aday", len(q), "z", np.percentile(h, [0, 50, 100]).round(2))
