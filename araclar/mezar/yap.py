"""yap.py -- <ham folder> <v folder> <public folder>: the graveyard's ground for the browser: two maps of two centimetres over the whole row (which way it leans, how much sky it sees; mud, dug earth, salt),
the pieces that parca_ince.mjs makes coarser with the distance, how high one stands there, and the map its fog lies by."""
import json, math, sys, time
import numpy as np
from numba import njit, prange
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, grey_closing, zoom
ham, v, out = sys.argv[1:4]; t0 = time.time(); say = lambda *a: print(*a, round(time.time() - t0, 1), flush=True)
a = math.radians(-43.8); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); T = np.array([-87.3, -100.0]); Z0 = 5.62
dunya = lambda p: p[..., :2] @ R.T + T           # the shore's frame -> the house's
kiyi = lambda x, y: (np.stack([x, y], -1) - T) @ R
F = 0.02
g = np.load(f"{ham}/toprak.npz"); w = dunya(g["p"].astype(np.float64)); z = g["p"][:, 2].astype(np.float64)
fr = lambda c: np.angle(np.exp(2j * np.pi * c / F).mean()) / (2 * np.pi) * F
ox, oy = fr(w[:, 0]), fr(w[:, 1]); x0 = ox + F * np.floor((w[:, 0].min() - ox) / F - 1); y0 = oy + F * np.floor((w[:, 1].min() - oy) / F - 1)
en, boy = int((w[:, 0].max() - x0) / F) + 3, int((w[:, 1].max() - y0) / F) + 3; say("HARITA", en, boy, x0, y0)
i, j = np.rint((w[:, 0] - x0) / F).astype(int), np.rint((w[:, 1] - y0) / F).astype(int)
Z = np.full((boy, en), np.nan); Z[j, i] = z; M = {k: np.zeros((boy, en), np.float32) for k in ("camur", "taze", "tuz")}
for k in M: M[k][j, i] = g[k]
var = ~np.isnan(Z); ix = distance_transform_edt(~var, return_distances=False, return_indices=True); Z = Z[tuple(ix)]
for k in M: M[k] = M[k][tuple(ix)]
gy, gx = np.gradient(Z, F); n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); nk = n[..., :2] @ R
# the pits, looked at from above
P = []; H = Z.copy()
for k in range(1, 41):
    c = np.load(f"{ham}/cukur_{k:02d}.npz"); q = dunya(c["p"].astype(np.float64)); a_, b_ = np.rint((q[:, 0] - x0) / F).astype(int), np.rint((q[:, 1] - y0) / F).astype(int); P.append((k, c, q))
    lo, hi = np.array([a_.min() - 1, b_.min() - 1]), np.array([a_.max() + 2, b_.max() + 2]); K = np.full((hi[1] - lo[1], hi[0] - lo[0]), -np.inf); np.maximum.at(K, (b_ - lo[1], a_ - lo[0]), c["p"][:, 2])
    bos = ~np.isfinite(K); K[bos] = np.nan; ii = distance_transform_edt(bos, return_distances=False, return_indices=True); dol = distance_transform_edt(bos) < 2.5; K2 = np.where(dol, K[tuple(ii)], np.nan)
    s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]; H[s] = np.where(np.isnan(K2) | var[s], H[s], K2)
say("cukurlar okundu")

@njit(parallel=True, cache=False)
def acik(px, py, pz, nx, ny, nz, H, F, yon, egim, uzun):
    """How much of the sky a point sees over the ground: in so many directions the way is followed until something stands higher."""
    N = len(px); o = np.empty(N, np.float32); by, bx = H.shape
    for i in prange(N):
        top = 0.0; pay = 0.0
        for a in range(yon):
            f = 2 * np.pi * (a + 0.37) / yon; cx, cy = np.cos(f), np.sin(f); enb = -9.0
            t = F * 1.5
            while t < uzun:
                u = (px[i] + cx * t) / F; w_ = (py[i] + cy * t) / F; ui = int(u); wi = int(w_)
                if ui < 0 or wi < 0 or ui >= bx - 1 or wi >= by - 1: break
                h = H[wi, ui]; s = (h - pz[i]) / t
                enb = max(enb, s)
                t *= 1.18
            se = max(enb, 0.0) / np.sqrt(1 + max(enb, 0.0) ** 2)
            for e in range(egim):
                q = (e + 0.5) / egim; se_ = np.sqrt(q); ce = np.sqrt(1 - q); ko = nx[i] * cx * ce + ny[i] * cy * ce + nz[i] * se_
                if ko > 0:
                    pay += ko
                    if se_ > se: top += ko
        o[i] = top / pay if pay > 0 else 0.0
    return o

gyx = np.mgrid[0:boy, 0:en]; X, Y = gyx[1].ravel() * F, gyx[0].ravel() * F
gok = acik(X, Y, Z.ravel() + 0.004, n[..., 0].ravel(), n[..., 1].ravel(), n[..., 2].ravel(), H, F, 14, 6, 1.6).reshape(boy, en); say("gok", gok.min(), gok.mean())
b8 = lambda x: np.clip(np.rint(np.asarray(x) * 255), 0, 255).astype(np.uint8)
kenar = distance_transform_edt(var) * F; var_ = np.clip(kenar / 0.20, 0, 1)
np.dstack([b8(nk[..., 0] * 0.5 + 0.5), b8(nk[..., 1] * 0.5 + 0.5), b8(gok), b8(var_)]).tofile(f"{out}/yer_a.bin")
# round the first graves the earth that was thrown out has been trodden in: bare clay at the brim, mud a step further, then the leaves begin
q_ = kiyi(X + x0, Y + y0); dal_ = (np.sin(q_[:, 0] * 5.3 + 1.7 * np.sin(q_[:, 1] * 3.9)) * np.sin(q_[:, 1] * 6.1 + 1.3 * np.sin(q_[:, 0] * 4.7)) * 0.5 + 0.5)
for m_ in json.load(open(sys.argv[3] + "/mezar.json"))["mezarlar"][:14]:
    u_ = np.array(m_["u"][:2], float); u_ /= np.linalg.norm(u_); f_ = q_ - np.array(m_["yer"][:2]); a_, b_ = np.abs(f_ @ u_) - m_["boy"] / 2, np.abs(f_ @ np.array([-u_[1], u_[0]])) - m_["en"] / 2
    d_ = np.hypot(np.maximum(a_, 0), np.maximum(b_, 0)); kil_ = np.clip((0.16 + 0.30 * dal_ - d_) / 0.14, 0, 1); cam_ = np.clip((0.45 + 0.60 * dal_ - d_) / 0.30, 0, 1)
    M["taze"] = np.maximum(M["taze"], (0.85 * kil_).reshape(boy, en)); M["camur"] = np.maximum(M["camur"], cam_.reshape(boy, en))
np.dstack([b8(M["camur"]), b8(M["taze"]), b8(M["tuz"] / 1.2), np.full((boy, en), 255, np.uint8)]).tofile(f"{out}/yer_b.bin")
json.dump({"en": en, "boy": boy, "x0": x0, "y0": y0, "adim": F, "don": R.tolist(), "at": T.tolist()}, open(f"{out}/yer.json", "w"))

L = {"zemin": [], "cukur": [], "kil": []}
def parca(aile, ad, p, nn, uv, ek, t, golge=0.02):
    L[aile].append(ad); p.astype(np.float32).tofile(f"{v}/{ad}_p.ham"); nn.astype(np.float32).tofile(f"{v}/{ad}_n.ham"); uv.astype(np.float32).tofile(f"{v}/{ad}_uv.ham"); ek.astype(np.uint8).tofile(f"{v}/{ad}_e.ham"); t.astype(np.uint32).tofile(f"{v}/{ad}_t.ham")
def bol(aile, on, d, uv, ek, kare, sec=None):
    t = d["t"] if sec is None else d["t"][sec]; m = dunya(d["p"].astype(np.float64))[t].mean(1); k = np.floor(m / kare).astype(int); kk = k[:, 0] * 1000 + k[:, 1]
    for q in np.unique(kk):
        tt = t[kk == q]; used, ti = np.unique(tt, return_inverse=True)
        if len(tt) > 40: parca(aile, f"{on}_{len(L[aile]):03d}", d["p"][used], d["n"][used], uv[used], ek[used], ti.reshape(-1, 3))
from scipy.sparse import coo_matrix
def yumusat(p, t, tur):
    """The walls' relief had folded over itself where it was steepest: so many rounds towards the middle of its neighbours; what lies on an open edge stays."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); N = len(p); k = np.sort(e, 1); _, ilk, kac = np.unique(k[:, 0].astype(np.int64) * N + k[:, 1], return_index=True, return_counts=True); ucta = np.zeros(N, bool); ucta[k[ilk[kac == 1]].ravel()] = True
    W = coo_matrix((np.ones(2 * len(ilk)), (np.r_[k[ilk, 0], k[ilk, 1]], np.r_[k[ilk, 1], k[ilk, 0]])), shape=(N, N)).tocsr(); d = np.maximum(np.asarray(W.sum(1)).ravel(), 1); q = p.astype(np.float64)
    for _ in range(tur): m = (W @ q) / d[:, None]; q = np.where(ucta[:, None], q, q * 0.4 + m * 0.6)
    return q
def dikler(p, t):
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); n = np.zeros((len(p), 3)); [np.add.at(n, t[:, i], f) for i in range(3)]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
rs = np.random.default_rng(40)
def dalga(xy, boy, kac=26):
    a_, f_ = rs.uniform(0, 2 * np.pi, kac), rs.uniform(0, 2 * np.pi, kac); w_ = 2 * np.pi / boy * rs.uniform(0.6, 1.7, kac); return sum(np.sin((xy[:, 0] * np.cos(a) + xy[:, 1] * np.sin(a)) * w + f) for a, f, w in zip(a_, f_, w_)) / np.sqrt(kac / 2)
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
import os
_t = np.asarray(Image.open(os.environ["KARASU_KAYNAK"] + "/materials/brown_mud_dry/brown_mud_dry_disp_2k.png")).astype(np.float64); _t = _t.reshape(_t.shape[0], _t.shape[1], -1)[..., 0]; _t = _t[:2048, :2048].reshape(256, 8, 256, 8).mean((1, 3)); _t = gaussian_filter(_t, 1.2, mode="wrap") - gaussian_filter(_t, 40, mode="wrap"); _t /= _t.std()
_tk = gaussian_filter(_t, 5.5, mode="wrap"); _tk /= _tk.std()
def tarama(a, b, m, _t=_t):
    """The scanned dry mud's height at a, b metres on a wall, one scan every m metres; in shares of its own spread."""
    return np.clip(map_coordinates(_t, [(b / m % 1) * 256, (a / m % 1) * 256], order=1, mode="grid-wrap"), -2.2, 2.2)
sular_ = {int(q[0]): q[3] for q in json.load(open(f"{out}/su.json"))["su"]}
mezarlar_ = {m["n"]: m for m in json.load(open(f"{out}/mezar.json"))["mezarlar"]}
def kesikler(p, n, derin, t, tur, no=40, pay=1.0):
    """Cut tonight with a spade: each thrust took a slab a blade wide and as deep, hollowed like the blade, never quite in line with the one beside it; its foot broke off in a ledge."""
    u = np.array(mezarlar_[no]["u"][:2]) if no != 40 else np.array([-0.150, -0.989]); u /= np.linalg.norm(u); v = np.array([-u[1], u[0]]); o = np.array(mezarlar_[no]["yer"][:2]) if no != 40 else np.array([21.2, 143.65]); alt = derin.max() - (0.12 if no != 40 else 0.0); kat_ = no * 13 if no != 40 else 0; h = lambda a, b, s: np.abs(np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453) % 1
    nx = n[:, :2] @ u; ny = n[:, :2] @ v; uzun = np.abs(ny) > np.abs(nx); yer = np.where(uzun, (p[:, :2] - o) @ u, (p[:, :2] - o) @ v); taraf = np.where(uzun, np.sign(ny), 3 * np.sign(nx))
    ey = yer + 0.10 * (derin - 0.7) * np.sin(taraf * 2 + 1) + dalga(p[:, 1:] + p[:, :1], 0.30) * 0.010; st = ey / 0.185; kol = np.floor(st); x = st - kol; sr = (derin + 0.11 * h(kol, taraf, 1) + dalga(p[:, 1:] + p[:, :1], 0.22) * 0.012) / 0.25; sat = np.floor(sr); y = sr - sat; H_ = lambda s: h(kol + 50 + kat_, sat + 9 * taraf, s)
    oyuk = (H_(2) - 0.5) * 0.030 + 0.016 * (4 * (x - 0.5) ** 2 - 0.4) + (H_(3) - 0.5) * 0.030 * (x - 0.5) + 0.024 * (y - 0.45) + 0.016 * np.clip((y - 0.86) / 0.14, 0, 1) * H_(4) - 0.022
    dik = np.linalg.norm(n[:, :2], axis=1); w = np.clip((derin - 0.05) / 0.10, 0, 1) * np.clip(((1.40 if no == 40 else alt) - derin) / 0.12, 0, 1) * np.clip((dik - 0.5) / 0.3, 0, 1); w[np.unique(t[tur == 1])] = 0
    dudak = np.clip(1 - np.abs(derin - 0.09) / 0.09, 0, 1) * (dalga(p[:, :2] * 1.0, 0.16) * 0.012 + dalga(p[:, :2], 0.06) * 0.006) * 0.35
    if no != 40:  # forty winters have washed the spade's cuts out: what stands there now is the relief of real broken clay, laid on from the side
        ust = np.where(uzun, yer, yer + 5.3); tar = 0.95 * tarama(ust * 0.55, p[:, 2] + 0.37 * taraf, 1.0) + 0.65 * tarama(ust * 0.7 + 0.6 * no, p[:, 2] - 0.21 * taraf, 0.47)
        if no < 25: tar = 0.8 * tarama(ust * 0.7 + 0.6 * no, p[:, 2] - 0.21 * taraf, 1.0, _tk)  # so small a wall has no room for the coarse scan's teeth: only its lumps, the grain is the picture's
        oyuk = oyuk * (0.5 if no < 25 else 0.08) + tar * 0.0125; dudak = tar * 0.006 * np.clip(derin / 0.03, 0, 1) * np.clip(1 - derin / 0.12, 0, 1) * np.clip((dik - 0.5) / 0.3, 0, 1)
    q = p.copy(); q[:, :2] += n[:, :2] / np.maximum(dik, 1e-6)[:, None] * ((oyuk * w + dudak) * pay)[:, None]; return yumusat(q, t, 1)
def dikles(p, derin, su, no):
    """An old small pit is not a trough: the turf's edge stands broken off and upright, and what fell from it lies as a bank of silt at the water's edge."""
    agz = p[derin < 0.004]; d, j = cKDTree(agz[:, :2]).query(p[:, :2]); yon = (agz[j, :2] - p[:, :2]) / np.maximum(d, 1e-9)[:, None]
    ust = np.clip((p[:, 2] - su - 0.012 - 0.022 * (dalga(p[:, :2], 0.24) * 0.5 + 0.5)) / 0.055, 0, 1); ust = ust * ust * (3 - 2 * ust); dis = 0.004 + 0.010 * np.clip(dalga(p[:, :2], 0.11) * 0.6 + 0.4, 0, 1.2) + 0.012 * np.clip(dalga(p[:, :2], 0.045), 0, 1.5)
    q = p.copy(); q[:, :2] += yon * (np.clip(d - dis, 0, 0.13) * ust * (derin >= 0.004))[:, None]; return q
uvz = lambda p: (dunya(p.astype(np.float64)) - [x0, y0]) / F / [en, boy] + 0.5 / np.array([en, boy])
from scipy.spatial import cKDTree
bos4 = lambda n_: np.zeros((n_, 4), np.uint8)
# along the old graves' brims some of the ground's corners faced into the pit and stood there as black scraps: they face where the ground round them does
g = {a_: g[a_] for a_ in g}; gn_ = g["n"].astype(np.float64); kotu_ = (gn_[:, 2] < 0.75) & (g["p"][:, 0] < 0); iyi_ = np.flatnonzero(gn_[:, 2] > 0.85); yak_ = cKDTree(g["p"][iyi_]).query(g["p"][kotu_], k=12)[1]
mb_ = np.min([np.hypot(*(g["p"][kotu_][:, :2] - np.array(mezarlar_[k_]["yer"][:2])).T) - mezarlar_[k_]["boy"] / 2 for k_ in range(1, 25)], axis=0); ye_ = gn_[iyi_][yak_].mean(1); ye_ /= np.linalg.norm(ye_, axis=1, keepdims=True); gn_[np.flatnonzero(kotu_)[mb_ < 0.06]] = ye_[mb_ < 0.06]; g["n"] = gn_.astype(np.float32); say("YON", int((mb_ < 0.06).sum()))
bol("zemin", "ince", g, uvz(g["p"]), bos4(len(g["p"])), 4.0)
s = np.load(f"{ham}/seki.npz"); bol("zemin", "seki", s, np.clip(uvz(s["p"]), 0, 1), bos4(len(s["p"])), 9.0, (s["p"][s["t"]][:, :, 2].min(1) > 4))
from scipy.spatial import cKDTree
yerde_ = cKDTree(g["p"][:, :2])
for k, c, q in P:
    c = {a: c[a] for a in c}; yeni_ = yumusat(c["p"], c["t"], 60 if 24 < k < 40 else 24 if k < 25 else 10); yon_ = np.sign((dikler(c["p"].astype(float), c["t"]) * c["n"]).sum(1).mean()); 
    if k < 25: sakla_, rs = rs, np.random.default_rng(400 + k); yeni_ = dikles(yeni_, c["derin"].astype(float), sular_[k], k); yeni_ = kesikler(yeni_, dikler(yeni_, c["t"]) * yon_, c["derin"].astype(float), c["t"], c["k"], k, 0.7 + 0.45 * k / 25); rs = sakla_  # the small and oldest ones too have crumbled in
    if 24 < k < 40: yeni_ = kesikler(yeni_, dikler(yeni_, c["t"]) * yon_, c["derin"].astype(float), c["t"], c["k"], k, 1.15)
    if k == 40: yeni_ = kesikler(yeni_, dikler(yeni_, c["t"]) * yon_, c["derin"].astype(float), c["t"], c["k"])
    c["p"] = yeni_.astype(np.float32); n_ = dikler(yeni_, c["t"]) * yon_; ust_ = np.clip(1 - c["derin"].astype(float) / (0.012 if k < 25 else 0.06), 0, 1)[:, None]  # at its brim it is the same ground as round about
    n_ = n_ * (1 - ust_) + g["n"][yerde_.query(yeni_[:, :2])[1]] * ust_; c["n"] = (n_ / np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-9)).astype(np.float32); q = dunya(yeni_)
    pn = c["n"].astype(np.float64); wn = pn.copy(); wn[:, :2] = pn[:, :2] @ R.T; o = 0.016
    G = acik(q[:, 0] - x0 + wn[:, 0] * o, q[:, 1] - y0 + wn[:, 1] * o, c["p"][:, 2].astype(np.float64) + wn[:, 2] * o, wn[:, 0], wn[:, 1], wn[:, 2], H, F, 16, 6, 2.6)
    uv = c["uv"] - np.floor(c["uv"].min(0)); dip = np.zeros(len(pn)); dip[:] = 0.5 if k == 40 else 0; dip[np.unique(c["t"][c["k"] == 1])] = 1
    if k in sular_: c["su_kenari"] = np.maximum(c["su_kenari"], np.clip(1.15 - (yeni_[:, 2] - sular_[k] + 0.012 * dalga(yeni_[:, :2] + yeni_[:, 2:], 0.12)) / 0.075, 0, 1) * (k < 40))  # the clay has drunk a hand's breadth above the water
    if k in (1, 40): say("cukur", k, "uv", uv.max(0), "gok", G.min(), G.mean(), "ucgen", len(c["t"]))
    parca("cukur", f"cukur_{k:02d}", c["p"], c["n"], uv / 8, np.stack([b8((c["derin"] + (0.05 * np.clip(c["derin"] / 0.02, 0, 1) if k < 25 else 0)) / 1.6), b8(G), b8(dip), b8(c["su_kenari"])], -1), c["t"])
c = dict(np.load(f"{ham}/taban.npz")); SU = 5.0620; bo_ = (c["p"][:, :2] - np.array([21.2, 143.65])) @ (np.array([-0.150, -0.989]) / np.hypot(0.150, 0.989)); c["p"][:, 2] -= (0.022 + 0.020 * np.clip((-0.55 - bo_) / 0.08, 0, 1) + 0.007 * np.clip((bo_ - 0.1) / 0.2, 0, 1) + 0.011 * np.exp(-((bo_ - 0.66) / 0.13) ** 2)) * c["iz"]  # the back of the head and the heels went deepest
# wet clay does not keep a clean edge: it has crept back into the hollow here, torn away there; where he lay lightest the bottom stands out of the water
xy = c["p"][:, :2].astype(np.float64); yon_ = np.sign((dikler(c["p"].astype(float), c["t"]) * c["n"]).sum(1).mean())
rs = np.random.default_rng(40); kay = np.stack([dalga(xy, 0.13) * 0.0030 + dalga(xy, 0.045) * 0.0014, dalga(xy, 0.13) * 0.0030 + dalga(xy, 0.045) * 0.0014], 1); dolgu = np.clip(dalga(xy, 0.24) * 0.55 + 0.35, 0, 1.4) * 0.010 + dalga(xy, 0.05) * 0.0018 + dalga(xy, 0.018) * 0.0007
u_ = np.array([-0.150, -0.989]) / np.hypot(0.150, 0.989); at_ = np.stack([(xy - [21.2, 143.65]) @ u_, (xy - [21.2, 143.65]) @ np.array([-u_[1], u_[0]]) * 0.42], 1); at_ += np.stack([dalga(xy, 0.2), dalga(xy, 0.2)], 1) * 0.012; kiris = np.exp(-(dalga(at_, 0.075) / 0.24) ** 2) * np.clip(0.6 + 0.6 * dalga(xy, 0.3), 0, 1); dolgu = dolgu + kiris * 0.0045  # his shirt and trousers have left their creases
c["p"][:, :2] += kay; c["p"][:, 2] += c["iz"] * dolgu + (1 - c["iz"]) * dalga(xy, 0.09) * 0.002; yeni_ = yumusat(c["p"], c["t"], 9); c["p"] = yeni_.astype(np.float32); c["n"] = (dikler(yeni_, c["t"]) * yon_).astype(np.float32); c["su"] = SU - c["p"][:, 2]  # ground water has risen into the print: one level, deep in the back, the hips and the heels
q = dunya(c["p"].astype(np.float64)); H2 = H.copy(); pn = c["n"].astype(np.float64); wn = pn.copy(); wn[:, :2] = pn[:, :2] @ R.T
G = acik(q[:, 0] - x0, q[:, 1] - y0, c["p"][:, 2].astype(np.float64) + 0.012, wn[:, 0], wn[:, 1], wn[:, 2], H2, F, 16, 6, 2.6); uv = c["uv"] - np.floor(c["uv"].min(0))
parca("kil", "kil_40", c["p"], c["n"], uv / 8, np.stack([b8(c["iz"]), b8(G), b8(np.clip(c["su"] / 0.12 + 0.5, 0, 1)), b8(c["nemli"])], -1), c["t"]); say("kil", c["su"].max(), G.mean())
json.dump(L, open(f"{v}/parca.json", "w")); say({k: len(x) for k, x in L.items()})

# how high one stands: every ten centimetres over the whole yard, in the shore's frame; and the lie of the land for the fog, every half metre
o = np.load(f"{ham}/orman.npz"); from scipy.interpolate import griddata
kose = kiyi(np.array([-30., 38, -30, 38]), np.array([-24., -24, 28, 28])); lo, hi = np.floor(kose.min(0)) - 4, np.ceil(kose.max(0)) + 4; A = 0.1; nx_, ny_ = int((hi[0] - lo[0]) / A) + 1, int((hi[1] - lo[1]) / A) + 1
sx = np.linspace(lo[0], lo[0] + A * (nx_ - 1), nx_); sy = np.linspace(lo[1], lo[1] + A * (ny_ - 1), ny_); SX, SY = np.meshgrid(sx, sy); d = dunya(np.stack([SX, SY], -1))
near = np.linalg.norm(o["p"][:, :2] - (lo + hi) / 2, axis=1) < 260; op = o["p"][near]; HO = griddata(op[:, :2], op[:, 2], (SX[::5, ::5], SY[::5, ::5]), method="linear"); HO = np.where(np.isnan(HO), Z0, HO); HO = zoom(HO, 5, order=1)[:ny_, :nx_]; HO = np.pad(HO, ((0, ny_ - HO.shape[0]), (0, nx_ - HO.shape[1])), mode="edge")
sg = s["p"][s["p"][:, 2] > 5.5]; HS = griddata(sg[:, :2], sg[:, 2], (SX, SY), method="linear"); U = np.where(np.isnan(HS), HO, HS)
u, w_ = (d[..., 0] - x0) / F, (d[..., 1] - y0) / F; ic = (u > 0) & (w_ > 0) & (u < en - 1) & (w_ < boy - 1); IN = map_coordinates(gaussian_filter(Z, 1.5), [np.clip(w_, 0, boy - 1), np.clip(u, 0, en - 1)], order=1); VA = map_coordinates(var.astype(np.float32), [np.clip(w_, 0, boy - 1), np.clip(u, 0, en - 1)], order=0) > 0.5
CU = map_coordinates(((H < Z - 0.12) & ~var).astype(np.float32), [np.clip(w_, 0, boy - 1), np.clip(u, 0, en - 1)], order=0) > 0.5
U = np.where(ic & VA, IN, U); np.rint(U * 1000).astype(np.int16).tofile(f"{out}/yuk.bin"); json.dump({"kose": lo.tolist(), "adim": A, "en": nx_, "boy": ny_}, open(f"{out}/yuk.json", "w")); say("yuk", nx_, ny_, U.min(), U.max())
np.save(f"{v}/cukurda.npy", CU & ic)
B = 0.5; k0, k1 = (lo + hi) / 2 - 110, (lo + hi) / 2 + 110; m = int(220 / B); fx, fy = np.meshgrid(k0[0] + B * np.arange(m), k0[1] + B * np.arange(m))
FO = griddata(op[:, :2], op[:, 2], (fx, fy), method="linear"); FO = np.where(np.isnan(FO), Z0, FO); wi = dunya(np.stack([fx, fy], -1)); yard = (wi[..., 0] > -30) & (wi[..., 0] < 38) & (wi[..., 1] > -24) & (wi[..., 1] < 28)
gr = np.where(yard, 1.0 + Z0 - 0.03, FO); ust = np.maximum(gaussian_filter(gr, 6), gaussian_filter(gr, 2)); ac = np.where(yard, 0.75, 0.32); ac = gaussian_filter(ac, 4)
np.stack([ust, gr, ac, np.full_like(gr, 6.0)], -1).astype(np.float16).tofile(f"{out}/yol_yer.bin"); json.dump({"kose": k0.tolist(), "adim": B, "en": m, "boy": m}, open(f"{out}/yol_yer.json", "w")); say("sis haritasi", m)
