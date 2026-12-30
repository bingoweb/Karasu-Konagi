"""tahta_kur.py -- <tahta_olc.npz> <toprak.npz> <v folder>: the forty boards anew: where each stands, how it leans, how wide it is and every year's cut in its edges stay as they were; its body becomes a real plank,
rounded by forty winters, split from the top along its grain, and skinned with one plank of a real scan (layer 7 of the stack, grain along u). Pieces for parca_ince.mjs (family tahta)."""
import json, sys, time
import numpy as np
from scipy.spatial import cKDTree
olc, toprak, v = sys.argv[1:4]; tek = sys.argv[4] if len(sys.argv) > 4 else None; TEK = {}; t0 = time.time(); d = np.load(olc); T_ = np.load(toprak)["p"].astype(float); agac = cKDTree(T_[:, :2])
M = 1.5; KALAS = [(8, 402), (415, 812), (824, 1222), (1236, 1631), (1646, 2040)]  # where the scan's five planks lie, seam to seam, counted along v from below
GRUP = [range(0, 8), range(8, 15), range(15, 21), range(21, 26), range(26, 30), range(30, 33), range(33, 37), range(37, 40)]
b8 = lambda x: np.clip(np.rint(np.asarray(x) * 255), 0, 255).astype(np.uint8); birim = lambda q: q / np.linalg.norm(q)
def cizgi(a, s):  # a polyline a -> s with equal a's kept apart
    o = np.argsort(a, kind="stable"); a, s = a[o], s[o]; return np.maximum.accumulate(a + np.arange(len(a)) * 1e-7), s
def tahta(k, no):
    r = np.random.default_rng(900 + no); p = d[k]; m = p.mean(0); q = p - m; V = np.linalg.svd(q, full_matrices=False)[2]; y = V[2]; z = V[0] * np.sign(V[0][2])
    alt = q[np.argsort(q @ z)[:8]]; x0 = birim(np.cross(y, z)); c = alt @ x0; dip = [alt[c < c.mean()].mean(0), alt[c >= c.mean()].mean(0)]  # its two lower corners
    # the board's own upright: halfway between its two sawn edges, below the cuts
    son = q[(q @ z) < np.quantile(q @ z, 0.0) + 0.60]; yer = lambda L: birim(np.polyfit(L @ z, L @ x0, 1)[0] * x0 + z)
    a_, c_ = son @ z, son @ x0; orta_ = (dip[0] @ x0 + dip[1] @ x0) / 2; sagda, solda = son[c_ > orta_ + 0.03], son[c_ < orta_ - 0.03]
    if np.ptp(sagda @ z) > 0.2 and np.ptp(solda @ z) > 0.2: z = birim(yer(sagda) + yer(solda))
    y = birim(y - z * (y @ z)); x = np.cross(y, z); bas = (dip[0] + dip[1]) / 2; o = m + bas; a, c, t = (q - bas) @ z, (q - bas) @ x, (q - bas) @ y; t = t - (t.max() + t.min()) / 2; o = o + y * float(((q - bas) @ y).max() + ((q - bas) @ y).min()) / 2
    KAL = np.quantile(np.abs(t), 0.6); on = t > 0
    W = float(np.abs(c[a < 0.05]).mean()); tepe = a.max(); kenar = [on & (s * c > 0.42 * W) for s in (1, -1)]; omuz = [a[h & (s * c > 0.86 * W)].max() for h, s in zip(kenar, (1, -1))]
    ken = [cizgi(a[h & (a <= u + 1e-6)], (s * c)[h & (a <= u + 1e-6)]) for h, u, s in zip(kenar, omuz, (1, -1))]; Eski = lambda i, at: np.interp(at, *ken[i])
    ince = np.linspace(0, tepe, 1200); son_, dar_, uc_ = [9.0, 9.0], [9.0, 9.0], [0.985 * W] * 2  # a cut so near the top that the corner above it would hang by a splinter: the corner is gone, and the cut has become the top's own outline
    if no < 24:
        for i, s_ in ((0, 1), (1, -1)):
            ue = float(np.median(a[on & (s_ * c > 0.70 * W) & (a > omuz[i] - 0.03)])) if (on & (s_ * c > 0.70 * W) & (a > omuz[i] - 0.03)).any() else omuz[i]; ue = max(ue, omuz[i]); w_ = (ince > ue - 0.11) & (ince <= ue); ei = np.where(w_, Eski(i, ince), 9.0); dar = float(ince[ei.argmin()]); gen = ince[(ince < dar) & (Eski(i, ince) >= 0.93 * W)]
            if ei.min() < 0.88 * W and len(gen) and ue - dar < 0.06:
                if dar - gen.max() > 0.10: son_[i], uc_[i] = dar, float(Eski(i, dar))  # narrowing all the way up: it simply ends that narrow
                else: son_[i], dar_[i] = float(gen.max()), dar
    E = (lambda i, at: np.where(np.asarray(at) > son_[i], uc_[i], np.clip(Eski(i, at), 0, 1.02 * W))) if no < 24 else Eski
    ust = on & (((c > 0) & (a >= omuz[0] - 1e-6)) | ((c <= 0) & (a >= omuz[1] - 1e-6))); tx, ta = cizgi(c[ust], a[ust])
    # the weather has rounded what the saw left straight, and eaten between the hard rings
    X = np.linspace(-W * 1.15, W * 1.15, 461); h = np.interp(X, tx, ta); e_ = 0.013 / (X[1] - X[0]); g = np.exp(-0.5 * (np.arange(-90, 91) / e_) ** 2); g /= g.sum(); h = np.convolve(np.pad(h, 90, mode="edge"), g, "valid")
    if no < 24:  # a splinter as thin as a finger does not stand forty winters: what is narrower than three fingers has broken off
        for i, s_ in ((0, 1), (1, -1)):
            if dar_[i] > 8: continue
            yol = ince[(ince >= son_[i]) & (ince <= dar_[i])]; ey = np.minimum.accumulate(Eski(i, yol))
            for j_ in np.where(s_ * X > ey[-1])[0]: ola = yol[ey >= abs(X[j_])]; h[j_] = min(h[j_], float(ola.max()) if len(ola) else son_[i])
        n3 = int(0.022 / (X[1] - X[0])); hp = np.pad(h, n3, mode="edge"); alt3 = np.array([hp[i:i + 2 * n3 + 1].min() for i in range(len(h))]); hp = np.pad(alt3, n3, mode="edge"); h = np.array([hp[i:i + 2 * n3 + 1].max() for i in range(len(h))]); h = np.minimum(h, np.interp(np.clip(X, -W + 0.03, W - 0.03), X, h) + 0.004); tepe = float(h.max()) + 0.004
    yas = 1 - no / 39; pr = np.convolve(r.normal(0, 1, 461 + 6), np.ones(7) / 7, "valid"); pr2 = np.convolve(r.normal(0, 1, 461 + 40), np.ones(41) / 41, "valid"); h = h + (0.0022 + 0.004 * yas) * pr / pr.std() * 0.6 + (0.002 + 0.006 * yas) * pr2 / pr2.std() * 0.6
    yarik = [(float(r.uniform(-0.62, 0.62) * W), float(r.uniform(0.10, 0.34)), float(r.uniform(0.0014, 0.0032)), float(r.uniform(0.006, 0.016))) for _ in range(2 + (r.random() < 0.6))]  # where, how far down, half as wide, how deep at the top
    if no < 24: uc4 = np.abs(X) > 0.80 * W; hs = np.convolve(np.pad(h, 30, mode="edge"), np.ones(61) / 61, "valid"); h = np.where(uc4, hs - 0.10 * np.clip(np.abs(X) - 0.90 * W, 0, None), h)  # worn round at the corners
    for u, _, w, _ in yarik: h = h - (0.005 if no < 24 else 0.011) * np.exp(-0.5 * ((X - u) / 0.0035) ** 2)
    toprakta = float(T_[agac.query((o + z * 0.35)[:2], k=6)[1], 2].mean()); a0 = (toprakta - o[2]) / z[2]
    # columns: close to either edge, at every split, evenly between; rows: fine where one sees it
    R, L = (lambda at: E(0, at)), (lambda at: E(1, at)); ic = np.linspace(-1, 1, 25) * (W - 0.007); ek = np.array([u + s * w for u, _, w, _ in yarik for s in (-2.4, -1, 0, 1, 2.4)]); ic = np.unique(np.round(np.r_[ic[[abs(i - ek).min() > 0.0035 for i in ic]], ek], 5)); PAY = np.array([0.006, 0.003, 0.0012, 0.0])
    A = np.unique(np.round(np.r_[np.linspace(0, max(a0 - 0.06, 0.05), 4), np.arange(max(a0 - 0.06, 0.05), tepe + 0.012, 0.0026), ken[0][0], ken[1][0]], 5)); H_ = lambda u: np.interp(u, X, h); sat = []
    for at in A:
        r_, l_ = R(at), L(at); xs = np.r_[-l_ + PAY[::-1], np.clip(ic, -l_ + 0.0065, r_ - 0.0065), r_ - PAY]; sat.append(np.stack([xs, np.minimum(at, H_(xs) - 0.006)], 1))
    for pay in (0.003, 0.0012, 0.0): s_ = sat[-1].copy(); s_[:, 1] = H_(s_[:, 0]) - pay; sat.append(s_)
    G = np.array(sat); ny, nx = G.shape[:2]; xx, aa = G[..., 0], G[..., 1]; uz = np.minimum(np.minimum(R(aa) - xx, xx + L(aa)), H_(xx) - aa).clip(0); yu = 0.0055 + 0.002 * yas; yuv = yu * (1 - np.sqrt(1 - (1 - np.clip(uz / yu, 0, 1)) ** 2))
    canak = 0.0025 * (1 - (xx / W) ** 2) * r.choice((-1, 1)) + 0.004 * np.sin(aa * r.uniform(1.5, 3) + r.uniform(0, 6)) * xx / W  # cupped and a little wound, as a plank dries
    oyuk = np.zeros_like(xx)
    for u, de, w, der in yarik: oyuk = np.maximum(oyuk, (min(der, 0.5 * KAL) if no < 24 else der) * np.clip(1 - (tepe - aa) / de, 0, 1) ** 0.6 * np.clip(1.25 - np.abs(xx - u) / (w * 1.15), 0, 1))
    PP, UU, EE, FF, k0 = [], [], [], [], 0; kalas = r.permutation(5); ba, bb = r.uniform(0, 1, 2); kor = [np.mean(KALAS[j]) / 2048 for j in kalas[:2]]; vi = np.arange(ny * nx).reshape(ny, nx)
    ko = np.r_[[0.0]]; kesik = lambda at, i: np.clip((W * (1 + 0) - np.where(i == 0, R(at), L(at))) / 0.012, 0, 1)
    def koy(P, U, C, F): nonlocal k0; PP.append(P); UU.append(U); EE.append(C); FF.append(F + k0); k0 += len(P)
    F0 = np.concatenate([np.stack([vi[:-1, :-1], vi[:-1, 1:], vi[1:, 1:]], -1).reshape(-1, 3), np.stack([vi[:-1, :-1], vi[1:, 1:], vi[1:, :-1]], -1).reshape(-1, 3)])  # x to the right, up: seen from -y; turned below
    for s, b, ko_ in ((1, ba, kor[0]), (-1, bb, kor[1])):
        t_ = s * (KAL - yuv - oyuk) + canak; P = np.stack([xx, t_, aa], -1).reshape(-1, 3); U = np.stack([aa / M + b, s * xx / M + ko_], -1).reshape(-1, 2); koy(P, U, np.clip(oyuk / 0.004, 0, 1).ravel() * 0.0, F0[:, ::-1] if s > 0 else F0)
    # the two edges, with the years cut into them, and the weathered end grain above
    n_ = 7; f = np.linspace(-1, 1, n_)
    for s, kol, b in ((1, nx - 1, ba), (-1, 0, bb)):
        at, xk = aa[:, kol], xx[:, kol]; kenY = KAL - yuv[:, kol]; P = np.stack([np.repeat(xk[:, None], n_, 1), f[None] * kenY[:, None] + canak[:, kol][:, None], np.repeat(at[:, None], n_, 1)], -1); U = np.stack([np.repeat(at[:, None], n_, 1) / M + b, (s * xk[:, None] - s * f[None] * kenY[:, None] * 1.0 + 0) / M * 1.0 + (kor[0] if s > 0 else kor[1])], -1)
        if s < 0: U[..., 1] = (-xk[:, None] + f[None] * kenY[:, None]) / M + kor[1]
        kes = np.clip((np.interp(at, [0, tepe], [W, W]) - s * xk) / 0.010, 0, 1)[:, None].repeat(n_, 1); w = np.arange(ny * n_).reshape(ny, n_); F = np.concatenate([np.stack([w[:-1, :-1], w[:-1, 1:], w[1:, 1:]], -1).reshape(-1, 3), np.stack([w[:-1, :-1], w[1:, 1:], w[1:, :-1]], -1).reshape(-1, 3)])
        koy(P.reshape(-1, 3), U.reshape(-1, 2), kes.ravel() * (at[:, None].repeat(n_, 1).ravel() < min(omuz) - 0.004), F if s > 0 else F[:, ::-1])
    kx, kt = xx[-1], aa[-1]; kY = KAL - yuv[-1] - oyuk[-1]; P = np.stack([np.repeat(kx[:, None], n_, 1), f[None] * kY[:, None] + canak[-1][:, None], np.repeat(kt[:, None], n_, 1)], -1); U = np.stack([f[None] * kY[:, None] / M * 0.6 + ba, np.repeat(kx[:, None], n_, 1) / M + kor[0]], -1); w = np.arange(nx * n_).reshape(nx, n_)
    F = np.concatenate([np.stack([w[:-1, :-1], w[:-1, 1:], w[1:, 1:]], -1).reshape(-1, 3), np.stack([w[:-1, :-1], w[1:, 1:], w[1:, :-1]], -1).reshape(-1, 3)]); koy(P.reshape(-1, 3), U.reshape(-1, 2), np.zeros(len(w.ravel())), F[:, ::-1])
    P, U, C, F = np.concatenate(PP), np.concatenate(UU), np.concatenate(EE), np.concatenate(FF)
    A3, B3, C3 = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; N = np.cross(B3 - A3, C3 - A3); al = np.linalg.norm(N, axis=1); F, N = F[al > 1e-10], N[al > 1e-10]
    _, ayni = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True); ayni = ayni.ravel(); nn = np.zeros((ayni.max() + 1, 3))
    for j in range(3): np.add.at(nn, ayni[F[:, j]], N)
    n = nn[ayni]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); B = np.stack([x, y, z]); dun = o + P @ B; h_ = dun[:, 2] - toprakta
    hacim = float(np.einsum("ij,ij->", P[F[:, 0]], np.cross(P[F[:, 1]], P[F[:, 2]])) / 6)
    ek_ = np.zeros((len(P), 4), np.uint8); ek_[:, 0] = 7 * 32; ek_[:, 1] = b8(np.clip(0.42 + h_ * 0.9, 0.30, 0.85)); ek_[:, 2] = b8(np.clip(h_ / 0.8, 0, 1)); ek_[:, 3] = b8(C)
    kul = np.unique(F, return_inverse=True); return dun[kul[0]], (n @ B)[kul[0]], U[kul[0]] - np.floor(U.mean(0)), ek_[kul[0]], kul[1].reshape(-1, 3), (W, KAL, tepe, a0, hacim, len(yarik)), (o, B)
L = []; top = 0
for g, I in enumerate(GRUP):
    par = [tahta(f"t{i:02d}", i) for i in I]; kay = np.cumsum([0] + [len(x[0]) for x in par]); ad = f"tahta_{g:03d}"; L.append(ad); t = np.concatenate([x[4] + k for x, k in zip(par, kay)]); top += len(t)
    for e, i, ty in (("p", 0, np.float32), ("n", 1, np.float32), ("uv", 2, np.float32), ("e", 3, np.uint8)): (np.concatenate([x[i] for x in par]) / (32 if e == "uv" else 1) + (0.5 if e == "uv" else 0)).astype(ty).tofile(f"{v}/{ad}_{e}.ham")
    t.astype(np.uint32).tofile(f"{v}/{ad}_t.ham")
    if tek: TEK.update({f"{q}_{i}": w for i, x in zip(I, par) for q, w in (("p", x[0]), ("n", x[1]), ("uv", x[2]), ("e", x[3]), ("t", x[4]), ("o", x[6][0]), ("b", x[6][1]))})
    for i, x in zip(I, par): W, K, te, a0, ha, ya = x[5]; print(f"TAHTA {i + 1:2d} en {2 * W:.3f} kalin {2 * K:.3f} boy {te:.2f} toprakta {a0:.2f} hacim {ha * 1000:.1f} L (kutu {4 * W * K * te * 1000:.1f}) yarik {ya}") if i % 6 == 0 or i > 36 else None
if tek: np.savez(tek, **TEK)  # each board by itself, with where it stands: kapak.py lays them down
json.dump({"tahta": L}, open(v + "/parca.json", "w")); print("TAHTA bitti", len(L), "ucgen", top, round(time.time() - t0, 1), "s")
