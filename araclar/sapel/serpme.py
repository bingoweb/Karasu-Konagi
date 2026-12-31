"""serpme.py -- run after yer.py: what lies loose on the chapel path and grows on its banks: single dead leaves cut out of the scanned litter's photograph, tufts, moss, twigs, bark and roots; each touches the ground it lies on and leans as it does.
Few leaves lie where so many feet go, most at the foot of the banks and on their crests; some swim in the puddles."""
import json, math, os, shutil, sys
from pathlib import Path
import numpy as np
S = os.environ["KARASU_CALISMA"]; sys.path.insert(0, S + "/orman"); import agac_ham as H
O = Path(S + "/canli/public/sapel"); Y0 = Path(S + "/canli/public/yol"); H.OUT = str(O) + "/"; r = np.random.default_rng(12)
g = np.load(S + "/sapel/v/yuzey.npz"); Z, su, uzak, camur = g["Z"], g["su"], g["uzak"], g["camur"]; J = json.load(open(O / "yer.json")); F, K = J["adim"], np.array(J["kose"]); L = json.load(open(S + "/mezar/yaprak_kutu.json"))
gy, gx = np.gradient(Z, F); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); by, bx = Z.shape
T = json.load(open(O / "sapel.json"))["taslar"]; YY, XX = np.mgrid[0:by, 0:bx]; X, Y = K[0] + F * (XX + 0.5), K[1] + F * (YY + 0.5)
tasta = np.zeros_like(Z, bool)
for t in T:
    c, s = math.cos(t["aci"]), math.sin(t["aci"]); dx, dy = X - t["yer"][0], Y - t["yer"][1]; tasta |= (np.abs(dx * c + dy * s) < 1.06) & (np.abs(-dx * s + dy * c) < 0.55)
dal = (np.sin(X * 1.9 + np.sin(Y * 1.1) * 2) * np.sin(Y * 2.3 + 1 + np.sin(X * 1.3)) * 0.5 + 0.5)
def sec(w, n): w = w.ravel(); c = np.cumsum(w, dtype=np.float64); k = np.searchsorted(c, r.uniform(0, c[-1], n)); return np.unravel_index(np.minimum(k, w.size - 1), Z.shape)
w = np.exp(-(uzak / 2.6) ** 3) * (0.25 + 1.2 * dal ** 1.4) * (1 - 0.80 * np.clip(camur, 0, 1)) * np.clip((nz - 0.55) / 0.3, 0, 1) * (~su) * (~tasta)
j, i = sec(w, 46000); u = r.uniform(-0.5, 0.5, (len(j), 2)) * F; yer = np.c_[X[j, i] + u[:, 0], Y[j, i] + u[:, 1], Z[j, i] + gx[j, i] * u[:, 0] + gy[j, i] * u[:, 1]]; eg = np.c_[gx[j, i], gy[j, i]]; n0 = len(yer)
sj, si = np.nonzero(su & ~tasta); q = r.choice(len(sj), 70); yer = np.vstack([yer, np.c_[X[sj[q], si[q]], Y[sj[q], si[q]], Z[sj[q], si[q]] - 0.001]]); eg = np.vstack([eg, np.zeros((70, 2))])
# they have drifted against the foot of every stone, thickest where stone and earth meet
dip = g["dip"]; wd = np.exp(-dip / 0.085) * (dip > 0) * (dip < 0.45) * (~su) * (0.35 + dal); jd, id_ = sec(wd, 15000); ud = r.uniform(-0.5, 0.5, (len(jd), 2)) * F; yer = np.vstack([yer, np.c_[X[jd, id_] + ud[:, 0], Y[jd, id_] + ud[:, 1], Z[jd, id_] + r.uniform(0, 1, len(jd)) * 0.05 * np.exp(-dip[jd, id_] / 0.08)]]); eg = np.vstack([eg, np.c_[gx[jd, id_], gy[jd, id_]] * 0.8 + r.normal(0, 0.22, (len(jd), 2))]); n = len(yer); n1 = n0 + 70
pay = np.array([0.45 if l["cop"] else 1.0 for l in L]); kim = r.choice(len(L), n, p=pay / pay.sum()); aci, yon = r.uniform(0, 6.283, (2, n)); kivrik = np.minimum(r.gamma(1.8, 0.08, n), 0.30); yat = np.minimum(np.abs(r.normal(0, 0.09, n)), 0.2); ol = r.uniform(0.42, 0.72, n); kivrik[n0:n1] *= 0.3; yat[n0:n1] = 0; ol[n1:] *= 0.62; kivrik[n1:] = np.minimum(kivrik[n1:] * 1.7, 0.42); eg[n1:] /= np.maximum(np.linalg.norm(eg[n1:], axis=1, keepdims=True) / 0.75, 1)
def orgu(sec_, m):
    a, b = (x.ravel() for x in np.meshgrid(np.linspace(-.5, .5, m + 1), np.linspace(-.5, .5, m + 1))); k = np.arange((m + 1) ** 2).reshape(m + 1, m + 1); t0 = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[:-1, :-1], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 3); P, Q, U = [], [], []
    for q in sec_:
        l = L[kim[q]]; e, bo = l["en"] * ol[q], l["boy"] * ol[q]; x, y = a * e, b * bo; kv = 0 if l["cop"] else kivrik[q]; h = kv * (np.cos(yon[q]) * x + np.sin(yon[q]) * y) ** 2 / max(e, bo) * 4; c, s = math.cos(yat[q]), math.sin(yat[q]); y, h = y * c - h * s, y * s + h * c; ca, sa = math.cos(aci[q]), math.sin(aci[q])
        p = np.c_[x * ca - y * sa, x * sa + y * ca, h]; p[:, 2] += 0.0015 - p[:, 2].min() + p[:, 0] * eg[q, 0] + p[:, 1] * eg[q, 1]; G = p.reshape(m + 1, m + 1, 3); d = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)).reshape(-1, 3); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); d *= np.where(d[:, 2:] < 0, -1, 1)
        P.append(p + yer[q]); Q.append(d); U.append(np.c_[l["u"][0] + (a + .5) * (l["u"][1] - l["u"][0]), l["v"][0] + (b + .5) * (l["v"][1] - l["v"][0])])
    return np.vstack(P), np.vstack(Q), np.vstack(U), (t0[None] + np.arange(len(sec_))[:, None, None] * (m + 1) ** 2).reshape(-1, 3)
Yr = json.load(open(O / "yerler.json"))
for ad in list(Yr):
    if ad.startswith("serpme_"): del Yr[ad]
for p in O.glob("e_serpme_*.bin"): p.unlink()  # some were the road's own files under a second name
for ad in ("dal_serpme.bin", "dal_serpme_b.bin"):
    if not (O / ad).exists(): shutil.copyfile(Y0 / ad, O / ad)
kare = np.floor((yer[:, 1] - K[1]) / 5).astype(int); no = 0
for k in np.unique(kare):
    q = np.flatnonzero(kare == k)
    if len(q) > 60: H.paketle(f"serpme_{no}", [orgu(q, 3), orgu(q, 1)], [0, 0.006]); Yr[f"serpme_{no}"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]; no += 1
KAC = {}
def koy(adlar, w, n, bo, bat=0.012, egil=0.7):
    j, i = sec(w * (~tasta) * (~su), n)
    for a_, b_ in zip(j, i):
        nn = np.array([-gx[a_, b_] * egil, -gy[a_, b_] * egil, 1.0]); nn /= np.linalg.norm(nn); f = r.uniform(0, 6.283); x = np.array([math.cos(f), math.sin(f), 0]); x -= nn * (x @ nn); x /= np.linalg.norm(x); y = np.cross(nn, x); o = r.uniform(*bo); p = np.array([X[a_, b_], Y[a_, b_], Z[a_, b_]]) - nn * bat * o; Yr.setdefault(adlar[r.integers(len(adlar))], []).append([round(float(v), 5) for v in np.c_[x * o, y * o, nn * o, p].ravel()])
yolda = np.clip(camur, 0, 1); sirt = g["sirt"] * (1 - np.clip(camur, 0, 1)) * (Y > 160); kiyi = np.exp(-((uzak - 1.15) / 0.55) ** 2); egri = np.clip((0.93 - nz) / 0.12, 0, 1)
for ad in list(Yr):
    if ad.startswith(("cim_", "yosun_", "dalcik_", "kabukcuk_", "ince_", "kok_")): Yr[ad] = []
koy([f"cim_{k}" for k in range(6)], (np.exp(-((uzak - 1.7) / 0.9) ** 2) + 0.10 * np.exp(-uzak)) * dal ** 1.5 * (1 - yolda) * (nz > 0.7) * (uzak < 4), 900, (0.8, 1.5), 0.02)
koy([f"yosun_{k}" for k in range(4)], kiyi * (egri + 0.12) * (1 - yolda) * (0.2 + (1 - dal) ** 2), 420, (0.7, 1.4), 0.004, 1)
for ad in list(Yr):
    if ad.startswith("egrelti_") and ad not in KAC: KAC[ad] = len(Yr[ad])
egr = [ad for ad in Yr if ad.startswith("egrelti_") and KAC[ad] > 20]; print("EGRELTI", len(egr)); koy(egr, sirt * (0.25 + dal) * (uzak > 2.4) * (np.hypot(X + 7.8, Y - 168.6) > 3.2), 300, (0.55, 1.0), 0.03, 0.4); koy([f"cim_{k}" for k in range(6)], sirt * (0.3 + dal) * (uzak > 0.7), 260, (0.7, 1.4), 0.02)  # the rim of the terrace is overgrown
skirt = np.exp(-(((dip - 0.10) / 0.10) ** 2)) * (dip > 0); koy([f"cim_{k}" for k in range(6)], skirt * (0.3 + dal), 130, (0.55, 1.05), 0.02); koy([f"yosun_{k}" for k in range(4)], skirt * (0.3 + dal), 190, (0.6, 1.1), 0.006, 1); koy([f"dalcik_{k}" for k in range(6)], skirt, 50, (0.6, 1.1), 0.004, 1)
koy([f"dalcik_{k}" for k in range(6)], np.exp(-(uzak / 2) ** 2) * (nz > 0.85), 150, (0.6, 1.3), 0.004, 1); koy([f"kabukcuk_{k}" for k in range(3)], np.exp(-(uzak / 2.5) ** 2) * (nz > 0.88), 60, (0.6, 1.2), 0.004, 1); koy([f"ince_{k}" for k in range(3)], np.exp(-(uzak / 2.5) ** 2) * (nz > 0.9), 26, (0.7, 1.0), 0.004, 1)
json.dump(Yr, open(O / "yerler.json", "w")); print("SERPME", no, "yaprak", n, {k: len(v) for k, v in Yr.items() if k.startswith(("cim", "yosun", "dalcik", "ince"))})
