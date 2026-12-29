"""bagli_mi.py [gap m]: every piece of rag, knot, plait and bonnet on the wish tree by itself: does it touch wood, or something that does? What hangs from nothing is named."""
import os
import json, sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; E = json.load(open(Y + "esya.json")); P = json.load(open(Y + "yerler.json")); ARA = float(sys.argv[1]) if len(sys.argv) > 1 else 0.02
def ag(ad, d=0):
    e = E[ad]; h = open(Y + f"e_{ad}.bin", "rb").read(); k = e["duzeyler"][d]; n = np.frombuffer(h, np.uint16, k["nokta"] * 6, k["yer"]).reshape(-1, 6); p = n[:, :3] / 65535 * np.array(e["boy"]) + np.array(e["kose"])
    t = np.frombuffer(h, np.uint16 if k["kisa"] else np.uint32, k["ucgen"] * 3, k["yer"] + k["nokta"] * 12).reshape(-1, 3).astype(np.int64); m = np.array(P[ad][0][-12:], float).reshape(3, 4); return p @ m[:, :3].T + m[:, 3], t
def serp(p, t, n): r = np.random.default_rng(1).random((len(t), n, 2)); s = np.sqrt(r[..., :1]); w = np.concatenate([1 - s, s * (1 - r[..., 1:]), s * r[..., 1:]], -1); return (w[..., None] * p[t][:, None]).sum(2).reshape(-1, 3)
K = cKDTree(serp(*ag("dilek_agac"), 6)); hepsi = []
for ad in ("dilek_bez", "dilek_caput", "dilek_orgu", "dilek_baslik"):
    p, t = ag(ad); _, b = np.unique(np.round(p * 2e3).astype(np.int64), axis=0, return_inverse=True); b = b.ravel(); u = b[t]; n = b.max() + 1; _, c = connected_components(coo_matrix((np.ones(2 * len(u)), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 2]])), shape=(n, n)), directed=False); c = c[b]
    d, _ = K.query(p); s = np.argsort(c, kind="stable"); g = np.split(s, np.flatnonzero(np.diff(c[s])) + 1)
    for q in g:
        if len(q) > 5: hepsi.append((ad, p[q], float(d[q].min())))
bagli = np.array([h[2] < ARA for h in hepsi]); print("parca", len(hepsi), "dogrudan bagli", int(bagli.sum()))
for _ in range(6):
    T = cKDTree(np.concatenate([h[1] for h, k in zip(hepsi, bagli) if k])); yeni = 0
    for i, h in enumerate(hepsi):
        if not bagli[i] and T.query(h[1], distance_upper_bound=ARA)[0].min() < ARA: bagli[i] = True; yeni += 1
    if not yeni: break
bos = [(h[0], round(h[2] * 1000), len(h[1]), h[1].mean(0).round(2).tolist(), round(float(np.ptp(h[1][:, 2])), 2)) for h, k in zip(hepsi, bagli) if not k]
print("bosta", len(bos)); [print(*q) for q in sorted(bos, key=lambda q: -q[1])[:40]]
