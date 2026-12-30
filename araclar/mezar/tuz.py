"""tuz.py: rock salt poured round the last graves, crystal by crystal: a line three fingers wide, heaped in its middle, open at the grave's foot; round the older ones only what the rain has left of it."""
import os, sys, json, numpy as np
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.environ["KARASU_DEPO"] + "/araclar/orman"); import agac_ham as H
O = S + "canli/public/mezar/"; H.OUT = O; r = np.random.default_rng(12)
g = np.load(S + "mezar/ham/toprak.npz"); P = g["p"].astype(float); Nn = g["n"].astype(float); mz = json.load(open(O + "mezar.json"))["mezarlar"]
Yr = json.load(open(O + "yerler.json")); [Yr.pop(a) for a in list(Yr) if a.startswith("tuz_")]
KUP = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], float); YUZ = np.array([[0, 2, 1], [1, 2, 3], [4, 5, 6], [5, 7, 6], [0, 1, 4], [1, 5, 4], [2, 6, 3], [3, 6, 7], [0, 4, 2], [2, 4, 6], [1, 3, 5], [3, 7, 5]])
def tane(yer, buyuk, sade, alt=None):
    n = len(yer); k = KUP[None] * r.uniform(0.62, 1.15, (n, 8, 3)) * r.uniform(0.65, 1.2, (n, 1, 3)); q = r.normal(size=(n, 4)); q /= np.linalg.norm(q, axis=1, keepdims=True); w, x, y, z = q.T
    R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(n, 3, 3)
    k = np.einsum("nij,nkj->nki", R, k) * buyuk[:, None, None] / 2; no = k / np.linalg.norm(k, axis=2, keepdims=True); p = k + yer[:, None]
    uv = np.repeat(np.stack([r.uniform(0.02, 0.98, n), np.full(n, 0.8) if alt is None else alt], 1)[:, None], 8, 1);  # its own paleness, and how deep in the heap it lies
    f = YUZ if not sade else YUZ[[2, 3, 4, 6, 8, 10]]
    return p.reshape(-1, 3), no.reshape(-1, 3), np.clip(uv.reshape(-1, 2), 0, 1), (f[None] + np.arange(n)[:, None, None] * 8).reshape(-1, 3)
def kirik(p, no, uv, f):
    """Broken crystal: every face flat, its edges sharp."""
    q = p[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); d = np.sign((n * no[f].sum(1)).sum(1, keepdims=True)); return q.reshape(-1, 3), np.repeat(n * d, 3, 0), uv[f].reshape(-1, 2), np.arange(3 * len(f)).reshape(-1, 3)
top = 0
for no, (m, yas) in enumerate([(mz[-1], 1.0), (mz[-2], 0.34), (mz[-3], 0.22), (mz[-4], 0.16), (mz[-5], 0.12), (mz[-6], 0.10), (mz[0], 0.04), (mz[1], 0.03), (mz[2], 0.03), *((m_, 0.03) for m_ in mz[3:-6])]):
    o = np.array(m["yer"][:2]); u = np.array(m["u"][:2], float); u /= np.linalg.norm(u); v = np.array([-u[1], u[0]]); a, b = m["boy"] / 2 + 0.20, m["en"] / 2 + 0.24; k = 0.22
    # once round, corners rounded, begun and ended at the foot with a step's width left open
    s = np.linspace(0, 2 * np.pi, 4000); yol = np.c_[a * np.sign(np.cos(s)) * np.abs(np.cos(s)) ** 0.35, b * np.sign(np.sin(s)) * np.abs(np.sin(s)) ** 0.35]
    if no == 0 and abs(np.dot(u, [-.15, -.989])) > .9 and np.dot(u, [-.15, -.989]) < 0: yol[:, 0] *= -1
    yol = yol[~((yol[:, 0] > a * 0.93) & (np.abs(yol[:, 1]) < 0.27))]; d = np.r_[0, np.linalg.norm(np.diff(yol, axis=0), axis=1)]; d[d > 0.2] = 0; t = np.cumsum(d); boy = t[-1]
    n = int(boy * (15000 if no == 0 else 5200) * yas); tt = r.uniform(0, boy, n); ak = 0.55 + 0.45 * np.sin(tt * 5.1 + np.sin(tt * 2.3) * 2 + no) * np.sin(tt * 1.7 + 1); tut = r.uniform(size=n) < (0.45 + 0.55 * ak if yas == 1 else ak ** 2); tt = tt[tut]; ak = ak[tut]; n = len(tt)
    x = np.c_[np.interp(tt, t, yol[:, 0]), np.interp(tt, t, yol[:, 1])]; dal = 0.035 * np.c_[np.sin(tt * 3.1 + no), np.sin(tt * 4.3 + 2 + no)]; yay = np.where(r.uniform(size=n) < 0.88, 0.014 + 0.011 * ak, 0.07); sap = r.normal(size=(n, 2)) * yay[:, None]; x = x + dal + sap
    xy = o + x[:, :1] * u + x[:, 1:] * v; buy = np.clip(r.lognormal(np.log(0.0023), 0.42, n), 0.0012, 0.0070) if no == 0 else np.clip(r.lognormal(np.log(0.0038), 0.55, n), 0.0016, 0.016); dd, ii = cKDTree(P[:, :2]).query(xy, k=4); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); z = (P[ii, 2] * w).sum(1); egim = Nn[ii[:, 0], 2]
    yig = np.exp(-(np.linalg.norm(sap, axis=1) / 0.024) ** 2) * ((0.019 * ak + 0.005) if yas == 1 else (0.013 * ak + 0.003) * 0.25); z = z + yig * r.uniform(0, 1, n) + buy * (0.18 if yas == 1 else -0.12); dolu = (dd[:, 0] < 0.05) & (egim > 0.55) & ((P[ii, 2].max(1) - P[ii, 2].min(1)) < 0.08); ust = z - (P[ii, 2] * w).sum(1); yer = np.c_[xy, z][dolu]; derin = np.clip(ust[dolu] / 0.013, 0, 1); buy = buy[dolu]
    az = r.permutation(len(yer))[: max(len(yer) // 3, 4)]; H.paketle(f"tuz_{no}", [kirik(*tane(yer, buy, False, derin)) if no == 0 else tane(yer, buy, False, derin), tane(yer[az], buy[az] * 1.7, True, derin[az])], [0, 0.006 if no == 0 else 0.0025]); Yr[f"tuz_{no}"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]; top += len(yer)
# hair roots that the spade has cut through hang out of the walls
[Yr.pop(a) for a in list(Yr) if a.startswith("kilkok_")]
for k in range(31, 41):
    c = np.load(S + f"mezar/ham/kilkok_{k:02d}.npz"); H.paketle(f"kilkok_{k}", [(c["p"].astype(float), c["n"].astype(float), np.zeros((len(c["p"]), 2)) + 0.5, c["t"].astype(int))], [0]); Yr[f"kilkok_{k}"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]; print("KOK", k, len(c["t"]))
r8 = np.random.default_rng(337)
for k in range(1, 9):  # the small ones have them too: grass and hazel have grown into the wall since, each root bends to its own weight
    cp, cn = (np.fromfile(f"{S}mezar/v/cukur_{k:02d}_{x_}.ham", np.float32).reshape(-1, 3).astype(float) for x_ in "pn"); ust = cp[:, 2].max(); ad = np.where((cp[:, 2] < ust - 0.035) & (cp[:, 2] > ust - 0.13) & (np.abs(cn[:, 2]) < 0.6))[0]; m = mz[k - 1]; ic = np.array(m["yer"][:2]); P_, N_, T_ = [], [], []; say_ = 0
    for i in r8.choice(ad, min(len(ad), int(70 * (m["boy"] + m["en"]))), replace=False):
        yon = np.r_[ic - cp[i, :2], 0]; yon /= np.linalg.norm(yon); yon = yon + r8.normal(0, 0.45, 3) * [1, 1, 0.3]; yon /= np.linalg.norm(yon); L_ = float(np.clip(r8.lognormal(np.log(0.060), 0.55), 0.02, 0.17)); kal = float(np.clip((0.0007 + L_ * 0.009 * r8.uniform(0.5, 1.5)) * r8.choice((1.0, 1.7, 3.0), p=(0.62, 0.26, 0.12)), 0.0006, 0.0062)); ad_ = 7; q = cp[i] - yon * 0.012; yol = [q]
        for j in range(1, ad_): yon = yon + [0, 0, -0.42 * min(1.0, 0.05 / L_ + 0.6)] + r8.normal(0, 0.16, 3); yon /= np.linalg.norm(yon); q = q + yon * L_ / (ad_ - 1); yol.append(q)
        yol = np.array(yol); te = np.gradient(yol, axis=0); te /= np.linalg.norm(te, axis=1, keepdims=True); a1 = np.cross(te, [0.31, 0.52, 0.79]); a1 /= np.linalg.norm(a1, axis=1, keepdims=True); a2 = np.cross(te, a1); c_ = kal * np.linspace(1, 0.25, ad_)[:, None]
        ha = np.stack([a1 * np.cos(f) + a2 * np.sin(f) for f in (0, 2.094, 4.189)], 1); b0 = say_ * ad_ * 3; P_.append((yol[:, None] + ha * c_[:, None]).reshape(-1, 3)); N_.append(ha.reshape(-1, 3)); say_ += 1
        for j in range(ad_ - 1):
            for s_ in range(3): A0, A1 = b0 + j * 3 + s_, b0 + j * 3 + (s_ + 1) % 3; T_ += [[A0, A1, A1 + 3], [A0, A1 + 3, A0 + 3]]
    P_ = np.vstack(P_); H.paketle(f"kilkok_{k}", [(P_, np.vstack(N_), np.zeros((len(P_), 2)) + 0.5, np.array(T_, int))], [0]); Yr[f"kilkok_{k}"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]; print("KOK", k, len(T_))
json.dump(Yr, open(O + "yerler.json", "w")); print("TUZ tane", top)
