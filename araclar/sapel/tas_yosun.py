"""tas_yosun.py -- run after mum_yap.py: the moss on the seven stones stands up from them. Where the scan of a stone is green, real tufts of moss grow out of its sides and its rim, set along the way the stone itself faces there;
none under the rope, in the wax, or where a coffin is set down."""
import json, os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
O = Path(os.environ["KARASU_CALISMA"] + "/canli/public/sapel"); r = np.random.default_rng(21); E = json.load(open(O / "esya.json")); Y = json.load(open(O / "yerler.json")); T = json.load(open(O / "sapel.json"))["taslar"]
def oku(ad, duz=0):
    k = E[ad]; d = k["duzeyler"][duz]; q = np.fromfile(O / f"e_{ad}.bin", np.uint16, d["nokta"] * 6, offset=d["yer"]).reshape(-1, 6) / 65535; o = q[:, 3:5] if False else None
    b = d["yer"] + 12 * d["nokta"]; t = np.fromfile(O / f"e_{ad}.bin", np.uint16 if d["kisa"] else np.uint32, d["ucgen"] * 3, offset=b).reshape(-1, 3).astype(int); return q[:, :3] * np.array(k["boy"]) + np.array(k["kose"]), q[:, 4:6], t
dun = lambda p, m: p @ np.array(m).reshape(3, 4)[:, :3].T + np.array(m).reshape(3, 4)[:, 3]
engel = cKDTree(np.vstack([dun(oku(f"ipler_{k}")[0], Y[f"ipler_{k}"][0]) for k in range(1, 8)] + [dun(oku(f"mumlar_{k}")[0], Y[f"mumlar_{k}"][0]) for k in range(1, 8)]))
for k in range(4): Y[f"yosun_{k}"] = [m for m in Y[f"yosun_{k}"] if len(m) == 12]
say = []
for ad in [f"dtas_{k}" for k in range(1, 6)]:
    p, uv, t = oku(ad, 1); g = np.asarray(Image.open(O / f"e_{ad}_renk.jpg").convert("RGB")).astype(np.float32); h, w = g.shape[:2]
    for m in Y[ad]:
        P = dun(p, m); a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]; n = np.cross(b - a, c - a); al = np.linalg.norm(n, axis=1); n /= np.maximum(al, 1e-9)[:, None]; orta = (a + b + c) / 3; n *= 1 if ((orta - orta.mean(0)) * n * al[:, None]).sum() > 0 else -1; print("DISA", ad, round(float(((orta - orta.mean(0)) * n * al[:, None]).sum()), 2), "uzak", round(float(np.median(engel.query(orta)[0])), 2)); yakin = min(T, key=lambda q: np.hypot(*(np.array(q["yer"][:2]) - orta[:, :2].mean(0)))); ust = yakin["yer"][2]
        q = r.dirichlet((1, 1, 1), len(t)); u = np.einsum("ij,ijk->ik", q, uv[t]); best = None
        for ters in (False, True):  # which way up the sheet was written: moss is where it is greenest
            v = 1 - u[:, 1] if ters else u[:, 1]; x = g[np.clip((v * h).astype(int), 0, h - 1), np.clip((u[:, 0] * w).astype(int), 0, w - 1)]; ye = x[:, 1] / np.maximum(x[:, 0], 1)
            if best is None or ye.std() > best.std(): best = ye
        ye = np.clip((best - 0.95) / 0.2, 0, 1); s = np.einsum("ij,ijk->ik", q, P[t]); uzak = engel.query(s)[0]; ag = al * (0.03 + ye) * (n[:, 2] < 0.86) * (n[:, 2] > -0.35) * (uzak > 0.075) * (s[:, 2] < ust + 0.005); kac = 340
        if ag.sum() <= 0: continue
        for i in r.choice(len(t), min(kac, int((ag > 0).sum())), replace=False, p=ag / ag.sum()):
            nn = n[i]; f = r.normal(size=3); f -= nn * (f @ nn); f /= np.linalg.norm(f); y = np.cross(nn, f); o = r.uniform(0.28, 0.62); Y[f"yosun_{r.integers(4)}"].append([round(float(v), 5) for v in np.c_[f * o, y * o, nn * o * r.uniform(0.9, 1.5), s[i] - nn * 0.004].ravel()])
        say.append((ad, round(float(ye.mean()), 2)))
json.dump(Y, open(O / "yerler.json", "w")); print("YOSUN", say, {k: len(v) for k, v in Y.items() if k.startswith("yosun")})
