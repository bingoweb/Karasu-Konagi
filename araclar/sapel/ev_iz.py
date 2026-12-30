"""ev_iz.py -- the house as it is seen from the chapel path (its three coarser finenesses, from the graveyard's own pieces), and the bearers' footprints beside each stone as a sheet of eight pictures: r = how deep, g = how wet."""
import json, sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
S = sys.argv[1]; M, O = S + "/canli/public/mezar/", S + "/canli/public/sapel/"
for ad in ("tas_ev", "cati"):
    J, h, cik, son = json.load(open(M + ad + ".json")), open(M + ad + ".bin", "rb").read(), [], bytearray()
    for q in J:
        def al(d):
            n = d["nokta"] * 20 + d["ucgen"] * (6 if d["kisa"] else 12); y = len(son); son.extend(h[d["yer"]:d["yer"] + n]); son.extend(b"\0" * (-len(son) % 4)); return {**d, "yer": y}
        iki = al(q["duzeyler"][2]); cik.append({**q, "duzeyler": [iki, iki, iki, al(q["duzeyler"][3]), al(q["duzeyler"][4])], "golge": al(q["golge"])})
    open(O + ad + ".bin", "wb").write(son); json.dump(cik, open(O + ad + ".json", "w"), separators=(",", ":")); print(ad, len(cik), round(len(son) / 1e6, 1), "MB")
don = json.load(open(M + "yer.json")); json.dump({"don": don["don"], "at": don["at"]}, open(O + "ev.json", "w")); print(don["don"], don["at"])
V = np.load(S + "/sapel/v/yuzey.npz"); yj = json.load(open(O + "yer.json")); F, K = yj["adim"], yj["kose"]; Z = V["Z"]; zem = RegularGridInterpolator((K[1] + F * (np.arange(Z.shape[0]) + .5), K[0] + F * (np.arange(Z.shape[1]) + .5)), Z, bounds_error=False, fill_value=None)
D = np.load(S + "/sapel/iz.npz"); Y = json.load(open(S + "/sapel/parca2.json"))["yerler"]; B, N = 3.6, 512; L = np.zeros((1024, 2048, 2), np.uint8); r = np.random.default_rng(1)
for i, k in enumerate([1, 2, 3, 4, 5, 6, 7, "havada"]):
    T = np.array(Y[f"izler_{k}" if k != "havada" else "havada_iz"][0], float).reshape(3, 4)[:, 3]; p, t = D[f"p_{k}"], D[f"t_{k}"]; q = p[t]; al = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); c = np.cumsum(al); j = np.searchsorted(c, r.uniform(0, c[-1], 3_000_000)); u, v = r.uniform(size=(2, len(j))); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
    n = q[j, 0] + u[:, None] * (q[j, 1] - q[j, 0]) + v[:, None] * (q[j, 2] - q[j, 0]); w = n + T; d = n[:, 2] + T[2] - zem(w[:, [1, 0]]); a = np.floor((n[:, :2] / B + 0.5) * N).astype(int); ok = ((a >= 0) & (a < N)).all(1); H, C = np.zeros((N, N)), np.zeros((N, N)); np.add.at(H, (a[ok, 1], a[ok, 0]), d[ok]); np.add.at(C, (a[ok, 1], a[ok, 0]), 1)
    var = C > 0; H = np.where(var, H / np.maximum(C, 1), 0); print(k, "merkez", T.round(2), "kaplı", round(var.mean() * B * B, 2), "m2 fark", np.percentile(H[var], [2, 25, 50, 75, 98]).round(3), "disarida", round(1 - ok.mean(), 3)); np.save(f"{S}/sapel/v/iz_{k}.npy", np.stack([H, var]))
    L[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N, 0] = np.clip(128 + H * 2000, 0, 255); L[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N, 1] = var * 255
Image.fromarray(np.dstack([L[..., 0], L[..., 0], L[..., 1]])).save(S + "/ky/iz_levha.png")
