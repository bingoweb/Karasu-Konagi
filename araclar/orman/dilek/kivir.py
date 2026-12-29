"""kivir.py [mm]: wet cloth curls in on itself. A rag as flat as paper is gone when it is seen from its edge, and its lower end floats: every strip of the wish tree that stands thinner than so many millimetres is curled across its width until it does not. Works on what caput_yap.py wrote; can be run again."""
import os
import json, sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
S = os.environ["KARASU_CALISMA"]; Y = S + "/canli/public/yol/"; EN_AZ = float(sys.argv[1]) / 1000 if len(sys.argv) > 1 else 0.016; ad = "dilek_caput"
E = json.load(open(Y + "esya.json")); e = E[ad]; b = bytearray(open(Y + f"e_{ad}.bin", "rb").read()); kose, boy = np.array(e["kose"]), np.array(e["boy"])
def cozN(w): a, c = (w & 255) / 255 * 2 - 1, (w >> 8) / 255 * 2 - 1; z = 1 - np.abs(a) - np.abs(c); t = np.clip(-z, 0, 1); n = np.stack([a - np.sign(a) * t, c - np.sign(c) * t, z], -1); return n / np.linalg.norm(n, axis=1, keepdims=True)
def yazN(n): e_ = n / np.abs(n).sum(1, keepdims=True); a, c = e_[:, 0].copy(), e_[:, 1].copy(); al = e_[:, 2] < 0; a[al], c[al] = (1 - np.abs(e_[al, 1])) * np.where(e_[al, 0] >= 0, 1, -1), (1 - np.abs(e_[al, 0])) * np.where(e_[al, 1] >= 0, 1, -1); return (np.round((a * .5 + .5) * 255) + 256 * np.round((c * .5 + .5) * 255)).astype(np.uint16)
kose2, boy2 = kose - 0.02, boy + 0.04
for d in e["duzeyler"]:
    n = np.frombuffer(b, np.uint16, d["nokta"] * 6, d["yer"]).reshape(-1, 6); t = np.frombuffer(b, np.uint16 if d["kisa"] else np.uint32, d["ucgen"] * 3, d["yer"] + d["nokta"] * 12).reshape(-1, 3).astype(np.int64)
    p = n[:, :3] / 65535 * boy + kose; dn = cozN(n[:, 3].astype(int)); _, c = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(len(p), len(p))), directed=False); s = np.lexsort((n[:, 4], n[:, 5], c)); once, sonra, say = [], [], 0
    for g in np.split(s, np.flatnonzero(np.diff(c[s])) + 1):
        ust = p[g, 2].max(); uz = max(np.ptp(p[g, 2]), 1e-3); u0, u1 = int(n[g, 4].min()), int(n[g, 4].max()); 
        for r in np.split(g, np.flatnonzero(np.diff(n[g, 5].astype(int))) + 1):
            if len(r) < 2 or u1 == u0: continue
            a = p[r[-1], :2] - p[r[0], :2]; L = np.hypot(*a)
            if L < 1e-4: continue
            a /= L; q = np.array([-a[1], a[0]]); k = (p[r, :2] - p[r[0], :2]) @ q; kal = np.ptp(k); w = min((ust - p[r, 2].mean()) / uz / 0.10, 1); ek = EN_AZ * w - kal; once.append(kal)
            if ek <= 0: sonra.append(kal); continue
            x = (n[r, 4].astype(float) - u0) / (u1 - u0) * 2 - 1; yon = 1 if len(r) < 3 or k[len(k) // 2] <= 0 else -1; say += 1
            if len(r) == 2: sonra.append(kal); continue
            p[r, :2] += (yon * ek * (x * x - 1 / 3))[:, None] * q; dn[r, :2] -= (yon * ek * 4 * x / L)[:, None] * q * np.sign(dn[r, :2] @ q + 1e-9)[:, None]; sonra.append(np.ptp((p[r, :2] - p[r[0], :2]) @ q))
    dn /= np.linalg.norm(dn, axis=1, keepdims=True); n[:, :3] = np.round(np.clip((p - kose2) / boy2, 0, 1) * 65535); n[:, 3] = yazN(dn); print("duzey", d["ucgen"], "sira", len(once), "kivrilan", say, "kalinlik mm %5/%50 once", (np.percentile(once, [5, 50]) * 1000).round(1), "sonra", (np.percentile(sonra, [5, 50]) * 1000).round(1))
e["kose"], e["boy"] = kose2.tolist(), boy2.tolist(); open(Y + f"e_{ad}.bin", "wb").write(b); json.dump(E, open(Y + "esya.json", "w"))
