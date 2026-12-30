"""kapak.py -- <ham> <boards npz of tahta_kur.py> <mezar public> <v folder of the mounds> <v folder of the lying boards>: the thirty-nine graves closed behind his back.
What was dug out goes back in and stands a fifth too high; no slope is steeper than loose earth holds; each board lies on the three points that carry its weight and has pressed its bed; the cord has dropped with them."""
import json, os, shutil, sys
import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter1d, zoom
from scipy.optimize import linprog
from scipy.spatial import cKDTree
ham, tahta, acik, v4, v5 = sys.argv[1:6]; ADIM, KABAR, YATMA = 0.015, 0.20, np.tan(np.radians(33)); os.makedirs(v4, exist_ok=True); os.makedirs(v5, exist_ok=True)
T = np.load(ham + "/toprak.npz")["p"].astype(float); agac = cKDTree(T[:, :2]); mz = json.load(open(acik + "/mezar.json"))["mezarlar"]; Q = np.load(tahta)
tarama = np.memmap(acik + "/zemin_bicim.bin", np.uint8, "r").reshape(8, 2048, 2048, 4)[2, :, :, 2].astype(float) / 255; tarama -= tarama.mean()  # the relief of real dug earth
b8 = lambda x: np.clip(np.rint(np.asarray(x) * 255), 0, 255).astype(np.uint8); YUZ, KEN = [], []; L4, L5 = [], []; bag = []; kesek = {0: [], 2: [], 4: []}; en_cok = []
SUZ = {k: gaussian_filter(tarama, k, mode="wrap")[::4, ::4] for k in (5, 7, 24, 40)}
def ornek(x, y, metre, k): return map_coordinates(SUZ[k], [(y / metre * 512) % 512, (x / metre * 512) % 512], order=1, mode="wrap")
for m in mz[:39]:
    no = m["n"]; r = np.random.default_rng(7000 + no); u = np.array(m["u"], float); u /= np.linalg.norm(u); w = np.array([-u[1], u[0]]); o = np.array(m["yer"][:2]); A, B = m["boy"] / 2, m["en"] / 2; bas = 0.24; yan = 0.21 + 0.05 * min(m["derin"], 1.4)
    a = np.arange(-A - bas - 0.40, A + yan + 0.40, ADIM); b = np.arange(-B - yan - 0.40, B + yan + 0.40, ADIM); aa, bb = np.meshgrid(a, b, indexing="ij"); X, Y = o[0] + u[0] * aa + w[0] * bb, o[1] + u[1] * aa + w[1] * bb; yer = np.c_[X.ravel(), Y.ravel()]
    d, j = agac.query(yer, k=6); z0 = T[j, 2].mean(1).reshape(X.shape); var = (d[:, 0] < 0.03).reshape(X.shape) & ~((np.abs(aa) < A + 0.05) & (np.abs(bb) < B + 0.05)); kaba = var[::3, ::3]; pts = np.c_[aa[::3, ::3][kaba], bb[::3, ::3][kaba]]; zz = z0[::3, ::3][kaba]
    ara = LinearNDInterpolator(pts, zz)(aa, bb); ara = np.where(np.isfinite(ara), ara, NearestNDInterpolator(pts, zz)(aa, bb)); taban = np.where(var, z0, gaussian_filter(ara, 3)); duz = gaussian_filter(taban, 4)
    # how far inside the heap's own uneven edge a place lies
    a0, a1 = -A - 0.33, A + 0.15; ort, ya_ = (a0 + a1) / 2, (a1 - a0) / 2; yb = B + yan; s = ((np.abs(aa - ort) / ya_) ** 5 + (np.abs(bb) / yb) ** 4) ** (1 / 4.5); kenar = (1 - s) * yb + 0.03 * ornek(X, Y, 5.1, 40) * 3 + 0.02 * np.sin(aa * 5 + no) * np.cos(bb * 7 + no * 2)
    V = 4 * A * B * m["derin"]; hedef = V * KABAR; lo, hi = 0.02, 0.29; ic_ = np.clip(kenar / (yb * 0.92), 0, 1); bicim = lambda H: np.where(kenar > 0, np.minimum(H * (1 - (1 - ic_) ** 3.4) ** 0.8, kenar * 0.85), kenar * 0.16)  # a long round back, as high as a spade leaves it
    # he has slapped it down with the back of the spade, row beside row
    vur = np.zeros_like(aa)
    for _ in range(int(16 + 22 * A)): va, vb, vy = r.uniform(a0 + 0.05, a1 - 0.05), r.choice((-1, 1)) * r.uniform(0.25, 0.85) * yb, r.normal(0, 0.35); q1, q2 = (aa - va) * np.cos(vy) + (bb - vb) * np.sin(vy), -(aa - va) * np.sin(vy) + (bb - vb) * np.cos(vy); vur = np.maximum(vur, np.clip((0.095 - np.abs(q1)) / 0.012, 0, 1) * np.clip((0.14 - np.abs(q2)) / 0.02, 0, 1) * np.clip(1.15 + q2 / 0.28, 0, 1))
    for _ in range(30): H = (lo + hi) / 2; lo, hi = (H, hi) if np.clip(bicim(H), 0, None).sum() * ADIM ** 2 < hedef else (lo, H)
    ustte = np.clip(kenar / 0.10, 0, 1); taze = bicim(H) + ustte * (0.050 * ornek(X, Y, 1.3, 5) + 0.030 * ornek(X + 3, Y - 1, 3.1, 7) + 0.030 * ornek(-Y, X, 0.8, 5)) * (1 - 0.8 * vur) - 0.011 * vur * ustte; z = np.where(kenar > -0.05, duz * ustte + taban * (1 - ustte), taban) + np.minimum(taze, 0.8)
    icinde = lambda F: (lambda x, y: map_coordinates(F, [((x - o[0]) * u[0] + (y - o[1]) * u[1] - a[0]) / ADIM, ((x - o[0]) * w[0] + (y - o[1]) * w[1] - b[0]) / ADIM], order=1, mode="nearest"))
    # the board: it has fallen over its own grave
    k = no - 1; P, N, U, E, F, O, BB = (Q[f"{q}_{k}"] for q in ("p", "n", "uv", "e", "t", "o", "b")); yerel = (P - O) @ BB.T; Nl = N @ BB.T; te, W, KAL = float(yerel[:, 2].max()), float(np.abs(yerel[:, 0]).max()), float(np.abs(yerel[:, 1]).max()); aci = r.normal(0, 0.09) if r.random() < 0.6 else r.choice((-1, 1)) * r.uniform(0.12, 0.26)
    yon = np.cos(aci) * u + np.sin(aci) * w; sag = np.array([yon[1], -yon[0]]); dipte = o + u * (-A + 0.02 + r.uniform(-0.05, 0.12)) + w * r.uniform(-0.05, 0.05); H_ = icinde(z); gx, gl = np.meshgrid(np.arange(-W, W + 1e-6, 0.012), np.arange(0, te, 0.012)); xy = dipte + sag * gx.ravel()[:, None] + yon * gl.ravel()[:, None]; h = H_(xy[:, 0], xy[:, 1]); gg = gl.ravel() - te / 2
    c = linprog([1, 0, 0], A_ub=-np.c_[np.ones(len(h)), gx.ravel(), gg], b_ub=-h, bounds=[(None, None), (-0.12, 0.12), (-0.20, 0.20)]).x; bosluk = c[0] + c[1] * gx.ravel() + c[2] * gg - h; GOM = 0.020 if no < 33 else 0.034; tuttu = int((bosluk < 1e-6).sum())
    ez = np.array([sag[0], sag[1], c[1]]); ez /= np.linalg.norm(ez); eb = np.array([yon[0], yon[1], c[2]]); eb -= ez * (eb @ ez); eb /= np.linalg.norm(eb); en_ = np.cross(eb, ez); en_ = en_ * np.sign(en_[2]); ters = 1 if np.linalg.det(np.stack([ez, en_, eb])) > 0 else -1; ez_ = ez * ters
    orta = np.r_[dipte + yon * te / 2, c[0] - GOM] + en_ * KAL; YB = np.stack([ez_, en_, eb]); P2 = orta + (yerel - [0, 0, te / 2]) @ YB; N2 = Nl @ YB
    q = yer - orta[:2]; dis = np.hypot(np.maximum(np.abs(q @ yon) - te / 2, 0), np.maximum(np.abs(q @ sag) - W, 0)); z = np.maximum(z, np.where(dis < 0.30, c[0] + c[1] * np.clip(q @ sag, -W, W) + c[2] * np.clip(q @ yon, -te / 2, te / 2) - 0.022 - 0.62 * dis - 0.018 * np.abs(ornek(X, Y, 1.3, 5)).ravel() * 4, -9).reshape(z.shape))
    # the bed it has pressed: no earth stands where the wood is
    q = (yer - orta[:2]); q_l, q_x = q @ yon, q @ sag; altinda = (np.abs(q_l) < te / 2 + 0.006) & (np.abs(q_x) < W + 0.006); yuzu = c[0] - GOM + c[1] * q_x + c[2] * q_l; zf = z.ravel().copy(); bastirilan = np.maximum(zf - yuzu, 0) * altinda; zf = np.where(altinda, np.minimum(zf, yuzu - 0.0005), zf); z = zf.reshape(z.shape)
    gz = np.gradient(z, ADIM); nl = np.stack([-gz[0], -gz[1], np.ones_like(z)], -1); nl /= np.linalg.norm(nl, axis=-1, keepdims=True); n = np.stack([nl[..., 0] * u[0] + nl[..., 1] * w[0], nl[..., 0] * u[1] + nl[..., 1] * w[1], nl[..., 2]], -1)
    sag_l = (np.abs(q_l) < te / 2) * np.clip(1 - (np.abs(q_x) - W) / 0.05, 0, 1); golge = np.where(altinda, 0.25, 1 - 0.45 * sag_l).reshape(z.shape); ao = np.clip(1 - 7 * np.clip(gaussian_filter(z, 3) - z, 0, None) - 2.2 * np.clip(gaussian_filter(z, 9) - z, 0, None), 0.25, 1) * golge
    e = np.stack([b8(np.clip((kenar + 0.055) / 0.13, 0, 1)), b8(ao), b8(np.clip((z - duz) / 0.4, 0, 1)), b8(np.clip(0.5 + 2.2 * ornek(X, Y, 2.3, 24), 0, 1))], -1); kac = np.arange(z.size).reshape(z.shape); tut = kenar > -0.075
    q4 = np.stack([kac[:-1, :-1], kac[1:, :-1], kac[1:, 1:], kac[:-1, 1:]], -1)[tut[:-1, :-1] & tut[1:, :-1] & tut[1:, 1:] & tut[:-1, 1:]]; tr = np.r_[q4[:, [0, 1, 2]], q4[:, [0, 2, 3]]]; kul, tr = np.unique(tr, return_inverse=True); p3 = np.stack([X, Y, z], -1).reshape(-1, 3)[kul]; tr = tr.reshape(-1, 3)
    ad = f"kapak_{k:03d}"; L4.append(ad); p3.astype(np.float32).tofile(f"{v4}/{ad}_p.ham"); n.reshape(-1, 3)[kul].astype(np.float32).tofile(f"{v4}/{ad}_n.ham"); np.full((len(kul), 2), 0.5, np.float32).tofile(f"{v4}/{ad}_uv.ham"); e.reshape(-1, 4)[kul].tofile(f"{v4}/{ad}_e.ham"); tr.astype(np.uint32).tofile(f"{v4}/{ad}_t.ham")
    YUZ.append(p3[::2]); KEN.append(kenar.ravel()[kul][::2]); bag.append((orta, YB, te, W, KAL, yerel)); E2 = E.copy(); E2[:, 1] = b8(np.clip(0.62 + 0.3 * N2[:, 2], 0.2, 0.95)); E2[:, 2] = np.maximum(E2[:, 2], 90); E2[:, 3] = E2[:, 3] * 0.3; E2[:, 0] = np.where(np.abs((N2 @ YB.T)[:, 2]) > 0.6, 95, 224);  # end grain drinks the rain and goes dark
    YB_ = (P2, N2, U, E2, F); np.savez(f"{v5}/y{k:02d}.npz", p=P2, n=N2, uv=U, e=E2, t=F)
    # clods that have rolled to its foot
    say = int(320 + 560 * A) if no < 33 else int(1500 + 6500 * max(no - 34, 0) / 5); s_ = r.uniform(size=say * 6); ka = r.uniform(a[0], a[-1], say * 6), r.uniform(b[0], b[-1], say * 6); xk = o + u * ka[0][:, None] + w * ka[1][:, None]; kd = icinde(kenar)(xk[:, 0], xk[:, 1]); olur = np.flatnonzero(s_ < np.where(kd > 0.12, 0.85, np.where(kd > 0, 0.80, np.exp(kd / (0.13 if no < 33 else 0.21)))))[:say]; hk = icinde(z)(xk[olur, 0], xk[olur, 1]); qk = xk[olur] - orta[:2]; ust = (np.abs(qk @ yon) < te / 2 + 0.05) & (np.abs(qk @ sag) < W + 0.05)
    for sira_, ((x_, y_), h_, us) in enumerate(zip(xk[olur], hk, ust)):
        if us: continue
        b_ = min(0.013 + r.gamma(1.1, 0.016), 0.12) if no < 33 else r.uniform(0.045, 0.13) if sira_ % 40 == 0 else min(0.011 + r.gamma(1.2, 0.017), 0.13); g = r.normal(size=(3, 3)); g, _ = np.linalg.qr(g); M = g * b_; kesek[int(r.choice((0, 2, 4)))].append([float(round(q, 5)) for q in (*M[0], x_, *M[1], y_, *M[2], h_ - b_ * 0.12)])
    en_cok.append((H, tuttu, bastirilan.max(), bosluk.max())); print(f"KAPAK {no:2d} hacim {np.clip(bicim(H), 0, None).sum() * ADIM ** 2:.3f}/{hedef:.3f} m3 tepe {(z - duz).max():.2f} m egim {np.degrees(np.arctan(np.quantile(np.hypot(*np.gradient(gaussian_filter(z, 4), ADIM)), 0.98))):.0f} tahta {te:.2f} dayanak {tuttu} yatak {bastirilan.max() * 100:.1f} cm egik {np.degrees(np.arctan(c[1])):.0f}/{np.degrees(np.arctan(c[2])):.0f}") if no % 6 == 0 or no > 36 else None
json.dump({"kapak": L4}, open(v4 + "/parca.json", "w"))
GRUP = [range(0, 8), range(8, 15), range(15, 21), range(21, 26), range(26, 30), range(30, 33), range(33, 37), range(37, 40)]
np.savez(f"{v5}/y39.npz", **{q: Q[f"{q[0]}_39" if q != "uv" else "uv_39"] for q in ("p", "n", "uv", "t")}, e=np.where([True, False, False, False], 140, Q["e_39"]).astype(np.uint8))  # the last board, his own, still stands
for g, I in enumerate(GRUP):  # the boards, pieced as they were
    par = [np.load(f"{v5}/y{i:02d}.npz") for i in I]; ks = np.cumsum([0] + [len(x["p"]) for x in par]); ad = f"tahta_{g:03d}"; L5.append(ad)
    for q, ty in (("p", np.float32), ("n", np.float32), ("uv", np.float32), ("e", np.uint8)): (np.concatenate([x[q] for x in par]) / (32 if q == "uv" else 1) + (0.5 if q == "uv" else 0)).astype(ty).tofile(f"{v5}/{ad}_{q}.ham")
    np.concatenate([x["t"] + s for x, s in zip(par, ks)]).astype(np.uint32).tofile(f"{v5}/{ad}_t.ham")
json.dump({"tahta": L5}, open(v5 + "/parca.json", "w"))
# the cord: twice round each board where it was tied, and between them it lies as it fell
ip = np.load(ham + "/ip.npz")["p"].reshape(-1, 6, 3); ic = ip.mean(1); R = float(np.linalg.norm(ip - ic[:, None], axis=2).mean()) * 1.45; G = np.vstack([T, *YUZ]); ag = cKDTree(G[:, :2])
def zemin(xy): d, j = ag.query(xy, k=24); return np.where(d < 0.022, G[j, 2], -9).max(1).clip(G[j[:, 0], 2])
son40 = Q["o_39"]; i40 = int(np.flatnonzero(np.linalg.norm(ic[:, :2] - son40[:2], axis=1) < 0.20)[0]); yol, ek = [], 0.0
def halka(k):  # two turns of wool: round at the corners, neither of them quite square to the board
    orta, YB, te, W, KAL, yerel = bag[k]; r = np.random.default_rng(8200 + k); at = te - max(0.13 * te, 0.09); s = yerel[np.abs(yerel[:, 2] - at) < 0.008]; w0, w1 = s[:, 0].min() - 0.5 * R, s[:, 0].max() + 0.5 * R; ort, yw, yt, ko = (w0 + w1) / 2, (w1 - w0) / 2, KAL + 0.70 * R, 0.011
    ks = [(1, 1, 90), (1, -1, 0), (-1, -1, -90), (-1, 1, 180)]; P = [np.array([-yw + ko, yt])]
    for sx, sy, a0 in ks: P += [np.array([sx * (yw - ko), sy * (yt - min(ko, yt * 0.9))]) + np.array([ko, min(ko, yt * 0.9)]) * [np.cos(np.radians(a0 - q)), np.sin(np.radians(a0 - q))] for q in np.linspace(0, 90, 7)]
    P = np.array(P + [P[0]]); kat = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u_ = np.linspace(0, 2 * kat[-1] * 0.985, 150); x, y = (np.interp(u_ % kat[-1], kat, P[:, q]) for q in (0, 1)); don = u_ / kat[-1]
    e1, e2 = r.uniform(-0.016, 0.016, 2); egri = np.where(don < 1, e1, e2) * (x / yw) + 0.004 * np.sin(x * 60 + k) * (y > 0); return orta + np.c_[x + ort, y, at - te / 2 + (don - 1) * 1.5 * R + gaussian_filter1d(egri, 3)] @ YB
H = [halka(k) for k in range(39)]
for k in range(39):
    if k == 35: yakin = sum(map(len, yol))
    yol.append(H[k]); p0 = H[k][-1]; p1 = H[k + 1][0] if k < 38 else ic[i40]; o0, o1 = (Q[f"o_{q}"][:2] + Q[f"b_{q}"][2][:2] * 0 for q in (k, k + 1)); boy = max(np.linalg.norm(o1 - o0), np.linalg.norm(p1[:2] - p0[:2])) * 1.13; d = np.linalg.norm(p1[:2] - p0[:2]); r = np.random.default_rng(8100 + k); s = np.linspace(0, 1, max(int(boy / 0.018), 12)); yn = (p1[:2] - p0[:2]) / d; dk = np.array([-yn[1], yn[0]]); f1, f2 = r.uniform(0, 6.28, 2); sal = np.sin(np.pi * s) ** 0.8 * (np.sin(2 * np.pi * s * 1.5 + f1) + 0.22 * np.sin(2 * np.pi * s * 3.1 + f2) + 0.02 * np.sin(2 * np.pi * s * 7.3 + f1 * 2)) * ((lambda q_: q_ * q_ * (3 - 2 * q_))(np.clip(((1 - s) * d - 0.9) / 1.6, 0, 1)) if k == 38 else 1); ek_ = lambda g: p0[:2] + (p1[:2] - p0[:2]) * s[:, None] + dk * (g * sal)[:, None]; lo, hi = 0.0, 0.45
    for _ in range(24): g = (lo + hi) / 2; lo, hi = (g, hi) if np.linalg.norm(np.diff(ek_(g), axis=0), axis=1).sum() < boy else (lo, g)
    c = ek_(g); h = zemin(c) + R * 1.1; h = gaussian_filter1d(maximum_filter1d(h, 3), 1.2); kat = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; L = kat[-1]
    for q, zq in ((kat, p0[2]), (L - kat, p1[2])): on = 0.10 if zq - h[0 if q is kat else -1] < 0.35 else 1.5; h = np.where(q < on, np.maximum(h, zq + (h[np.argmin(abs(q - on))] - zq) * (1 - (1 - np.clip(q / on, 0, 1)) ** 2)), h)
    y3 = np.c_[c, h]; y3[1:-1] = gaussian_filter1d(y3, 3.0, axis=0, mode="nearest")[1:-1]; y3[1:-1, 2] = np.maximum(y3[1:-1, 2], zemin(y3[1:-1, :2]) + R * 0.7); c, h = y3[:, :2], y3[:, 2]  # wool bends in rounds, and hangs in one
    if k == 38: son_ = y3[-90:]; print("SARKAN en keskin donus", np.degrees(np.arccos(np.clip((lambda v: (v[1:] * v[:-1]).sum(1))(np.diff(son_, axis=0) / np.linalg.norm(np.diff(son_, axis=0), axis=1)[:, None]), -1, 1))).max().round(1), "derece")
    yol.append(np.r_[np.c_[c, h][1:-1], p1[None]] if k == 38 else np.c_[c, h][1:-1])
yol = np.vstack(yol)
np.savez(ham + "/ip_kapali.npz", c=yol, i40=i40, r=R, yakin=yakin); np.savez(ham + "/kapak_yuz.npz", p=np.vstack(YUZ), k=np.concatenate(KEN), ara=np.array([min(((a_ + b_) / 2 for a_ in (np.array(p_["yer"][:2]) + s1 * p_["boy"] / 2 * np.array(p_["u"]) for s1 in (-1, 1)) for b_ in (np.array(q_["yer"][:2]) + s2 * q_["boy"] / 2 * np.array(q_["u"]) for s2 in (-1, 1))), key=lambda m_: np.linalg.norm(m_ - np.array(p_["yer"][:2])) + np.linalg.norm(m_ - np.array(q_["yer"][:2]))) for p_, q_ in zip(mz[:39], mz[1:40])])); print("IP boncuk", len(yol), "yaricap", round(R, 4), "en buyuk adim", np.linalg.norm(np.diff(yol, axis=0), axis=1).max().round(3), "i40", i40)
ipte = cKDTree(yol)
for q in kesek: kesek[q] = [s for s, d in zip(kesek[q], ipte.query(np.array(kesek[q])[:, [3, 7, 11]])[0]) if d > 0.012 + 0.45 * np.linalg.norm(s[:3])]  # none lies on the cord
Yr = json.load(open(acik + "/yerler.json")); Es = json.load(open(acik + "/esya.json"))
for q in kesek: shutil.copyfile(f"{acik}/e_kesek_{q}.bin", f"{acik}/e_kapakkesek_{q}.bin"); Es[f"kapakkesek_{q}"] = Es[f"kesek_{q}"]; Yr[f"kapakkesek_{q}"] = kesek[q]
json.dump(Yr, open(acik + "/yerler.json", "w")); json.dump(Es, open(acik + "/esya.json", "w")); print("KAPAK bitti; en cok yatak", max(x[2] for x in en_cok).round(3), "en az dayanak", min(x[1] for x in en_cok), "kesek", sum(map(len, kesek.values())))
