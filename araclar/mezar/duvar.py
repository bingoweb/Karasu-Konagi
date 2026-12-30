"""duvar.py -- <ham> <v folder> <public>: the house as it is seen from between the graves: walls of a real rubble wall's scan, standing out as far as that wall's own height says; tiled roofs; boards. Pieces for parca_ince.mjs
(families tas_ev: stone, cati: tiles and boards, whose place on the picture is given with them)."""
import json, math, sys, time
import numpy as np
from collections import defaultdict
ham, v, out = sys.argv[1:4]; t0 = time.time(); say = lambda *a: print(*a, round(time.time() - t0, 1), flush=True)
a = math.radians(-43.8); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); T = np.array([-87.3, -100.0]); Z0 = 5.62
def kiyiya(p): q = p.astype(np.float64).copy(); q[:, :2] = (p[:, :2] - T) @ R; q[:, 2] = p[:, 2] - Z0 * 0 + 5.62; return q
yon = lambda n: np.concatenate([n[:, :2] @ R, n[:, 2:]], 1)
B = np.memmap(f"{out}/zemin_bicim.bin", np.uint8, "r", shape=(8, 2048, 2048, 4)); KAT = {"tas": 5, "kiremit": 6, "tahta": 7}; METRE = {5: 3.0, 6: 2.0, 7: 2.0}; BOY = {5: 0.085, 6: 0.06, 7: 0.0}
H = {k: np.asarray(B[k, ..., 2], np.float32) / 255 for k in KAT.values()}
def oku(k, u, w):
    h = H[k]; x, y = (u % 1) * 2048 - 0.5, (w % 1) * 2048 - 0.5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j; g = lambda q, r: h[r % 2048, q % 2048]
    return (g(i, j) * (1 - fx) + g(i + 1, j) * fx) * (1 - fy) + (g(i, j + 1) * (1 - fx) + g(i + 1, j + 1) * fx) * fy
EV = [(-10, 12, -2, 12, 10.6), (12, 32, 0, 8, 5), (-18, -7, -13, -2, 8), (-14, -8, 15, 21, 18.5), (18, 24, -14, -8, 4.2)]
icinde = lambda c: any(x0 + 0.02 < c[0] < x1 - 0.02 and y0 + 0.02 < c[1] < y1 - 0.02 and c[2] < z for x0, x1, y0, y1, z in EV)
row = np.array([m[1:3] for m in json.load(open(f"{ham}/yer.json"))["mezarlar"]]); L = {"tas_ev": [], "cati": []}; top = defaultdict(int); b8 = lambda x: np.clip(np.rint(np.asarray(x) * 255), 0, 255).astype(np.uint8)
def yaz(aile, p, n, uv, kat, gok, t):
    ad = f"{aile}_{len(L[aile]):03d}"; L[aile].append(ad); q = kiyiya(p); nn = yon(n); ek = np.zeros((len(p), 4), np.uint8); ek[:, 0] = kat * 32; ek[:, 1] = b8(gok); ek[:, 2] = b8(np.clip((p[:, 2] - 0.9) / 1.2, 0, 1)); ek[:, 3] = np.where(np.asarray(gok) < 0.05, 255, 0)
    for e, x, ty in (("p", q, np.float32), ("n", nn, np.float32), ("uv", uv / 32 + 0.5, np.float32), ("e", ek, np.uint8), ("t", t, np.uint32)): x.astype(ty).tofile(f"{v}/{ad}_{e}.ham")
    top[aile] += len(t)
d = np.load(f"{ham}/kabuk.npz"); p, t, m, yuz = d["p"].astype(np.float64), d["t"], d["m"], d["yuz"]; mats = [str(x) for x in d["mats"]]; ad = d["ad"]; adlar = [str(x) for x in d["adlar"]]
q = p[t]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); al = np.linalg.norm(n, axis=1); n /= np.maximum(al, 1e-12)[:, None]; tut = al > 1e-5; duz = defaultdict(list); tek = defaultdict(list); hangi = lambda i: "tas" if "tas" in mats[m[i]] else "kiremit" if "kiremit" in mats[m[i]] else "tahta" if "ahsap" in mats[m[i]] else None
for i in np.flatnonzero(tut):
    k = hangi(i)
    if k is None or adlar[ad[i]].startswith(("YIKAMA_kuyu", "MERDIVEN", "D0", "D1", "BAS_", "Z", "FOTO", "YB", "MESCIT")): continue
    ax = np.abs(n[i]).argmax()
    if abs(n[i][ax]) > 0.9999 and k != "kiremit": duz[(k, ax, int(np.sign(n[i][ax])), round(q[i][:, ax].mean(), 3))].append(i)
    else: tek[(k, adlar[ad[i]])].append(i)
say("duzlem", len(duz), "egik", len(tek)); atlanan = 0
for (k, ax, s, c), I in duz.items():
    e, f = [x for x in (0, 1, 2) if x != ax]; Q = q[I][:, :, [e, f]]; kat = KAT[k]; M = METRE[kat]; orta = q[I].mean(1)[0]
    lines = []
    for j in (0, 1):
        u = np.unique(np.round(Q[..., j].ravel(), 4)); keep = [u[0]]
        for w in u[1:]:
            if w - keep[-1] > 0.004: keep.append(w)
        lines.append(np.array(keep))
    # how far from the graves the nearest of it is, and so how fine
    pp = q[I].reshape(-1, 3); near = min(np.linalg.norm(np.maximum(np.maximum(pp[:, :2].min(0) - r, r - pp[:, :2].max(0)), 0)) for r in row); step = (0.028 if near < 4 else 0.05 if near < 9 else 0.09) if k == "tas" and BOY[kat] else 1.0
    ic = icinde(np.array([orta[0], orta[1], orta[2]]) + 0.1 * s * np.eye(3)[ax]); step = step if not ic else 1.0
    gr = [np.concatenate([np.linspace(x, y, max(1, math.ceil((y - x) / step)), endpoint=False) for x, y in zip(l[:-1], l[1:])] + [l[-1:]]) for l in lines]; X, Y = np.meshgrid(*gr); cx, cy = [(g[:-1] + g[1:]) / 2 for g in gr]; CX, CY = np.meshgrid(cx, cy); ma = np.zeros(CX.shape, bool)
    for tr in Q:
        i0, i1 = np.searchsorted(cx, [tr[:, 0].min(), tr[:, 0].max()]); j0, j1 = np.searchsorted(cy, [tr[:, 1].min(), tr[:, 1].max()]); sx, sy = CX[j0:j1, i0:i1], CY[j0:j1, i0:i1]; A, B_, C = tr; g = lambda P, Q_: (Q_[0] - P[0]) * (sy - P[1]) - (Q_[1] - P[1]) * (sx - P[0]); a1, a2, a3 = g(A, B_), g(B_, C), g(C, A)
        ma[j0:j1, i0:i1] |= ((a1 >= -1e-9) & (a2 >= -1e-9) & (a3 >= -1e-9)) | ((a1 <= 1e-9) & (a2 <= 1e-9) & (a3 <= 1e-9))
    if not ma.any(): atlanan += 1; continue
    pad = np.pad(ma, 1); full = pad[:-1, :-1] & pad[1:, :-1] & pad[:-1, 1:] & pad[1:, 1:]; kay = {0: 0.0, 1: 0.37, 2: 0.71}[ax]; h = oku(kat, X / M + kay, Y / M + kay); disp = np.where(full, (h - 0.35) * BOY[kat], 0.0) if step < 1 else np.zeros_like(X)
    P = np.empty((X.size, 3)); P[:, e], P[:, f], P[:, ax] = X.ravel(), Y.ravel(), c + s * disp.ravel(); N = np.zeros_like(P); N[:, ax] = s; ny, nx = X.shape; vi = np.arange(X.size).reshape(ny, nx)
    # boards run along the longer side of what they cover
    U = np.stack([Y.ravel() / M, X.ravel() / M], 1) if k == "tahta" and np.ptp(gr[1]) > np.ptp(gr[0]) else np.stack([X.ravel() / M, Y.ravel() / M], 1); U = U - np.floor(U.mean(0))
    a_, b_, c_, d_ = vi[:-1, :-1][ma], vi[:-1, 1:][ma], vi[1:, 1:][ma], vi[1:, :-1][ma]; F = np.concatenate([np.stack([a_, b_, c_], 1), np.stack([a_, c_, d_], 1)]); w = np.cross(P[F[0, 1]] - P[F[0, 0]], P[F[0, 2]] - P[F[0, 0]]); F = F if w[ax] * s > 0 else F[:, ::-1]
    if k == "tahta":  # many boards lie in one plane: each has its grain along its own longer side
        gx, gy = np.diff(gr[0])[None] * ma, np.diff(gr[1])[:, None] * ma
        def boyu(g_, m_):  # of every cell, how long the unbroken run it belongs to is
            no_ = np.cumsum(np.pad(~m_, ((0, 0), (1, 0)))[:, :-1] | ~m_, axis=1) + np.arange(len(m_))[:, None] * (m_.shape[1] + 1); return np.bincount(no_.ravel(), g_.ravel())[no_]
        dik_ = (boyu(gy.T, ma.T).T > boyu(gx, ma))[ma]; du = np.stack([X.ravel() / M, Y.ravel() / M], 1); ters = du[:, ::-1]; P, N, U = np.vstack([P, P]), np.vstack([N, N]), np.vstack([du - np.floor(du.mean(0)), ters - np.floor(ters.mean(0))]); F = F + (np.r_[dik_, dik_] * X.size)[:, None]
    gok = 0.03 if ic else (0.12 if ax == 2 and s < 0 else 0.55)
    kac = np.floor(P[F].mean(1)[:, [e, f]] / 9).astype(int); kk = kac[:, 0] * 100 + kac[:, 1]
    if len(F) < 400: kk[:] = 0
    for z in np.unique(kk): used, ti = np.unique(F[kk == z], return_inverse=True); yaz("tas_ev" if k == "tas" else "cati", P[used], N[used], U[used], kat, np.full(len(used), gok), ti.reshape(-1, 3))
say("duz bitti", dict(top), {k: len(x) for k, x in L.items()}, "bos", atlanan)
for (k, ad_), I in tek.items():
    kat = KAT[k]; M = METRE[kat]; PP, NN, UU, FF, k0 = [], [], [], [], 0
    for i in I:
        n_ = n[i]; ust = np.array([0, 0, 1.0]) - n_ * n_[2]; ust = ust / np.linalg.norm(ust) if np.linalg.norm(ust) > 0.05 else np.array([0, 1.0, 0]); sag = np.cross(ust, n_); uz = max(np.linalg.norm(q[i][j] - q[i][j - 1]) for j in range(3)); near = min(np.linalg.norm(q[i][:, :2].mean(0) - r) for r in row); ic = k == "kiremit" and n_[2] < 0
        step = (0.06 if near < 14 else 0.10) if k == "kiremit" and not ic else 2.0; K = min(max(1, math.ceil(uz / step)), 420); ii, jj = np.meshgrid(np.arange(K + 1), np.arange(K + 1)); s_ = ii + jj <= K; no = np.full((K + 1, K + 1), -1); no[s_] = np.arange(s_.sum()); A, B_, C = q[i]; P = A + (B_ - A) * (ii[s_] / K)[:, None] + (C - A) * (jj[s_] / K)[:, None]; U = np.stack([P @ sag, P @ ust], 1) / M
        ken = (ii[s_] > 0) & (jj[s_] > 0) & (ii[s_] + jj[s_] < K); disp = np.where(True, (oku(kat, U[:, 0], U[:, 1]) - 0.2) * BOY[kat], 0) if step < 2 else np.zeros(len(P)); P = P + n_ * disp[:, None]
        g1 = no[:-1, :-1], no[:-1, 1:], no[1:, :-1]; o1 = g1[2] >= 0; o1 &= g1[1] >= 0; g2 = no[:-1, 1:], no[1:, 1:], no[1:, :-1]; o2 = g2[1] >= 0; F = np.concatenate([np.stack([x[o1] for x in g1], 1), np.stack([x[o2] for x in g2], 1)]); PP.append(P); NN.append(np.tile(n_, (len(P), 1))); UU.append(U); FF.append(F + k0); k0 += len(P)
    P, N, U, F = np.concatenate(PP), np.concatenate(NN), np.concatenate(UU), np.concatenate(FF); U -= np.floor(U.mean(0)); yaz("tas_ev" if k == "tas" else "cati", P, N, U, kat, np.where(N[:, 2] > 0.2, 0.95, 0.15 if k != "tas" else 0.55), F)
say("egik bitti", dict(top))
for ad_ in ("DUVAR_dogu", "EV_kose_taslari", "KULE_kose_taslari", "EV_kesme_taslar"):
    g = np.load(f"{ham}/w_{ad_}.npz"); p_, n_, t_ = g["p"].astype(np.float64), g["n"].copy(), g["t"]
    if ad_ in ("EV_kose_taslari", "EV_kesme_taslar"):  # laid flush, as masons lay them: they stand no further out than the rubble's own stones
        for x0, x1, y0, y1, _ in EV: ic_ = np.clip(p_[:, :2], [x0, y0], [x1, y1]); fark = p_[:, :2] - ic_; ya = (np.abs(fark).max(1) < 0.2) & (np.abs(fark).max(1) > 0); p_[ya, :2] = ic_[ya] + fark[ya] * 0.15; eks = np.abs(fark).argmax(1); yeni_ = np.zeros((len(p_), 3)); yeni_[np.arange(len(p_)), eks] = np.sign(fark[np.arange(len(p_)), eks]); n_[ya] = yeni_[ya]
    c = p_[t_].mean(1); kk = np.floor(c[:, 1] / 8).astype(int) * 100 + np.floor(c[:, 0] / 8).astype(int)
    for z in np.unique(kk): used, ti = np.unique(t_[kk == z], return_inverse=True); yaz("tas_ev", p_[used], n_[used], np.zeros((len(used), 2)), 6.5 if ad_ == "DUVAR_dogu" else 5, np.full(len(used), 0.6), ti.reshape(-1, 3))
# the wood's floor round the yard, as far as the fog lets one see
g = np.load(f"{ham}/w_ZEMIN_orman.npz"); p_, n_, t_ = g["p"].astype(np.float64), g["n"], g["t"]; s = np.load(f"{ham}/seki.npz"); sw = np.empty((len(s["p"]), 2)); sw[:] = s["p"][:, :2] @ R.T + T; sw = sw[s["p"][:, 2] > 5.5]; y0_, y1_ = sw.min(0), sw.max(0); say("bahce", y0_, y1_)
c = p_[t_].mean(1); sec = (np.linalg.norm(c[:, :2] - (y0_ + y1_) / 2, axis=1) < 130) & ~((c[:, 0] > y0_[0] + 1) & (c[:, 0] < y1_[0] - 1) & (c[:, 1] > y0_[1] + 1) & (c[:, 1] < y1_[1] - 1)); t_, c = t_[sec], c[sec]; kk = np.floor(c[:, 1] / 26).astype(int) * 100 + np.floor(c[:, 0] / 26).astype(int); L["orman"] = []
for z in np.unique(kk): used, ti = np.unique(t_[kk == z], return_inverse=True); yaz("orman", p_[used], n_[used], np.full((len(used), 2), -16.0), 7.96875, np.full(len(used), 1.0), ti.reshape(-1, 3))
L = {k: x for k, x in L.items() if x}; json.dump(L, open(f"{v}/parca.json", "w")); say("DUVAR", dict(top), {k: len(x) for k, x in L.items()})
