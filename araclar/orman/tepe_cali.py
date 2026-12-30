"""tepe_cali.py: young pines and bracken stand along the far rim of the known land, where one looks back past the swing, so that it does not end in a ruled line. Can be run again (trees: from agac_1046.json; bracken: key _tepe)."""
import os
import json, numpy as np
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"] + "/"; Y = S + "canli/public/yol/"
p = np.fromfile(Y + "toprak_p.bin", np.float32).reshape(-1, 3); t = np.fromfile(Y + "toprak_t.bin", np.uint32).reshape(-1, 3); a, b, c = (p[t[:, i]].astype(float) for i in range(3)); T = cKDTree(((a + b + c) / 3)[:, :2])
def z(q):
    o = np.full(len(q), -np.inf); _, i = T.query(q, k=40)
    for j in range(40):
        g = i[:, j]; P, Q, R = a[g], b[g], c[g]; d = (Q[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1]); d[np.abs(d) < 1e-9] = 1e-9
        r = ((q[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (q[:, 1] - P[:, 1])) / d; v = ((Q[:, 0] - P[:, 0]) * (q[:, 1] - P[:, 1]) - (q[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1])) / d
        ic = (r >= -1e-6) & (v >= -1e-6) & (r + v <= 1 + 1e-6); o[ic] = np.maximum(o[ic], (P[:, 2] + r * (Q[:, 2] - P[:, 2]) + v * (R[:, 2] - P[:, 2]))[ic])
    return o
goz = np.array([-1.9, 29.3, 3.60]); yon = np.arctan2(27.0 - 29.3, 1.15 + 1.9); acilar = np.linspace(yon - 0.95, yon + 0.95, 900); uzak = np.arange(30, 135, 0.8); ust = []
for A in acilar:
    q = goz[:2] + np.c_[np.cos(A), np.sin(A)] * uzak[:, None]; h = z(q); e = np.where(np.isfinite(h), (h - goz[2]) / uzak, -9); k = int(np.argmax(e)); ust.append((uzak[k], h[k], e[k]))
ust = np.array(ust); ust[:, 0] = np.where(ust[:, 2] > -8, ust[:, 0], np.nan); print("sirt uzakligi", np.nanpercentile(ust[:, 0], [0, 25, 50, 75, 100]).round(1))
r = np.random.default_rng(77); D = json.load(open(S + "orman/agac_1046.json")); L = json.load(open(Y + "yerler.json")); eski = L.pop("_tepe", None)
if eski:
    for ad, x in eski.items(): L[ad] = [v for v in L[ad] if (v[-9], v[-5]) not in {tuple(w) for w in x}]
agac, ot, al, say = 0, 0, [], {}
for _ in range(5200):
    i = r.integers(0, len(acilar)); u, h0, e = ust[i]
    if not np.isfinite(u): continue
    A = acilar[i]; once = float(r.uniform(-9, 0.5)); q = goz[:2] + np.array([np.cos(A), np.sin(A)]) * (u + once); h = float(z(q[None])[0])
    if not np.isfinite(h): continue
    obek = np.sin(A * 47) + np.sin(A * 113 + 1.7) + 0.8 * np.sin(A * 23 + 0.4); fidan = r.random() < 0.10 and obek > 0.1 and agac < 95
    if al and np.min(np.hypot(*(np.array(al) - q).T)) < (1.7 if fidan else 0.75): continue
    al.append(q); aa = r.uniform(0, 6.283)
    if fidan: D["yerler"].append([round(float(q[0]), 3), round(float(q[1]), 3), round(h - 0.05, 3), round(float(np.cos(aa)), 5), round(float(np.sin(aa)), 5), round(float(0.10 + 0.24 * r.random() ** 1.8), 4), int(r.integers(0, 5))]); agac += 1
    elif ot < 900:
        ad = f"egrelti_0_{r.integers(0, 8)}"; o = float(r.uniform(1.1, 2.0) * (1 + 0.15 * obek)); co, si = np.cos(aa) * o, np.sin(aa) * o; M = [round(float(v), 4) for v in (co, -si, 0, q[0], si, co, 0, q[1], 0, 0, o, h - 0.04)]; L[ad].append(M); say.setdefault(ad, []).append([M[-9], M[-5]]); ot += 1
L["_tepe"] = say; json.dump(L, open(Y + "yerler.json", "w")); json.dump(D, open(Y + "agac.json", "w")); print("TEPE fidan", agac, "egrelti", ot, "agac toplam", len(D["yerler"]))
