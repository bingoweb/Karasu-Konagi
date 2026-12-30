import os
# uzak_dip.py: which far trees have no ground under their feet, and where they stand
import json, numpy as np
from scipy.spatial import cKDTree
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"
p = np.fromfile(Y + "toprak_p.bin", np.float32).reshape(-1, 3); t = np.fromfile(Y + "toprak_t.bin", np.uint32).reshape(-1, 3); print("toprak", p.min(0).round(1), p.max(0).round(1), len(p))
A = np.array([x[:7] for x in json.load(open(Y + "agac.json"))["yerler"]], float); a, b, c = (p[t[:, i]].astype(float) for i in range(3)); T = cKDTree(((a + b + c) / 3)[:, :2])
o = np.full(len(A), np.nan); _, i = T.query(A[:, :2], k=80)
for j in range(80):
    g = i[:, j]; P, Q, R = a[g], b[g], c[g]; d = (Q[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1]); d[np.abs(d) < 1e-9] = 1e-9
    r = ((A[:, 0] - P[:, 0]) * (R[:, 1] - P[:, 1]) - (R[:, 0] - P[:, 0]) * (A[:, 1] - P[:, 1])) / d; v = ((Q[:, 0] - P[:, 0]) * (A[:, 1] - P[:, 1]) - (A[:, 0] - P[:, 0]) * (Q[:, 1] - P[:, 1])) / d
    ic = (r >= -1e-6) & (v >= -1e-6) & (r + v <= 1 + 1e-6) & np.isnan(o); o[ic] = (P[:, 2] + r * (Q[:, 2] - P[:, 2]) + v * (R[:, 2] - P[:, 2]))[ic]
bos = np.isnan(o); print("agac", len(A), "altinda toprak yok", bos.sum(), "havada > 0.3 m", (A[~bos, 2] - o[~bos] > 0.3).sum())
B = A[bos]; print("y", np.percentile(B[:, 1], [0, 10, 50, 90, 100]).round(0), "x", np.percentile(B[:, 0], [0, 10, 50, 90, 100]).round(0), "z", np.percentile(B[:, 2], [0, 10, 50, 90, 100]).round(1))
for lo in range(-260, 40, 30): g = (B[:, 1] >= lo) & (B[:, 1] < lo + 30); print(lo, g.sum(), B[g, 2].min().round(1) if g.any() else "", B[g, 2].max().round(1) if g.any() else "", (B[g, 0].min().round(0), B[g, 0].max().round(0)) if g.any() else "")
import sys
if "yaz" in sys.argv:  # those without ground are taken out, those that hover are set down
    J = json.load(open(Y + "agac.json")); json.dump(J, open(Y + "../../../orman/agac_1028.json", "w")); L = []
    for k, x in enumerate(J["yerler"]):
        if bos[k]: continue
        if x[2] - o[k] > 0.3: x[2] = round(float(o[k]) - 0.1, 3)
        L.append(x)
    J["yerler"] = L; json.dump(J, open(Y + "agac.json", "w")); print("yazildi", len(L))
