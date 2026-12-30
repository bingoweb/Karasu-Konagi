"""ip.py -- <ham> <road public> <out folder>: the red cord for the browser: the tube as it hangs and lies, in eight lengths, with the skin of a photographed rope wound along it."""
import os, sys, json
import numpy as np
from pathlib import Path
S = os.environ["KARASU_CALISMA"]; sys.path.insert(0, os.environ["KARASU_DEPO"] + "/araclar/orman")
import agac_ham as H
ham, yol, out = sys.argv[1:4]; H.OUT = out + "/"
A = np.fromfile(yol + "/dal_oluip.bin", np.uint8).reshape(2048, 2048, 4); band = A[8:152]; al = band[..., 3] > 128; kal = al.sum(0); m = np.median(kal[200:1800]); duz = np.abs(kal - m) < 0.22 * m; duz = duz & (np.abs((al * np.arange(144)[:, None]).sum(0) / np.maximum(kal, 1) - 72) < 8)
kos, bas, enk = 0, 0, (0, 0)
for i, d in enumerate(np.r_[duz, False]):
    if d: kos += 1
    else:
        if kos > enk[1]: enk = (i - kos, kos)
        kos = 0
u0, un = enk[0] + 6, enk[1] - 12; ren = (A[8:152, u0:u0 + un, :3][al[:, u0:u0 + un]] / 255.0) ** 2.2; print("ip kalinlik", m, "duz", u0, un, "renk", ren.mean(0).round(3))
d = np.load(ham + "/ip.npz"); p = d["p"].reshape(-1, 6, 3); n = d["n"].reshape(-1, 6, 3); c = p.mean(1); KALIN = 1.45; p = c[:, None] + (p - c[:, None]) * KALIN  # as thick as wool of forty twists is once it has drunk
# the boards are not where the wool was once laid round them: it is drawn tight round each one's true cross-section, and what hangs between two boards follows its ends
from scipy.spatial import ConvexHull
tek = np.load(S + "/mezar/tahta_tek.npz"); r1 = np.linalg.norm(p - c[:, None], axis=2).mean(); kaydir = np.zeros_like(c); bagli = []; bos_ = []; tur_ = []
for i in range(40):
    q = tek[f"p_{i}"].astype(float); m_ = q[:, :2].mean(0); w_, v2 = np.linalg.eigh(np.cov((q[:, :2] - m_).T)); E2 = v2[:, ::-1]; yakin = np.flatnonzero(np.linalg.norm(c[:, :2] - m_, axis=1) < 0.35); hh = np.median(c[yakin[np.argsort(np.linalg.norm(c[yakin, :2] - m_, axis=1))[:12]], 2]); b = (q[np.abs(q[:, 2] - hh) < 0.02][:, :2] - m_) @ E2; L2 = (c[yakin, :2] - m_) @ E2; alt_, ust_ = b.min(0), b.max(0); uz = np.linalg.norm(np.maximum(np.maximum(alt_ - L2, L2 - ust_), 0), axis=1); sar = yakin[uz < 0.06]; j0, j1 = sar.min(), sar.max() + 1; j1 = min(j1, j0 + 70); L2 = (c[j0:j1, :2] - m_) @ E2
    a2, b2 = L2.min(0), L2.max(0); x = (L2 - (a2 + b2) / 2) / np.maximum((b2 - a2) / 2, 1e-6)
    # the taut way round it: the hull's own outline, a wool's half thickness off, its corners rounded; the rings are strung along it evenly, from where the cord came to where it left, on the side it ran
    dis = np.vstack([hb_ + r1 * 1.04 * np.array([np.cos(w0), np.sin(w0)]) for hb_ in b[ConvexHull(b).vertices] for w0 in np.arange(24) / 24 * 2 * np.pi]); dis = dis[ConvexHull(dis).vertices]; o2 = (b.min(0) + b.max(0)) / 2; olc_ = (b.max(0) - b.min(0)) / 2 + r1; dis = np.vstack([dis, dis[:1]]); dis = np.vstack([np.linspace(dis[k_], dis[k_ + 1], 12, endpoint=False) for k_ in range(len(dis) - 1)]); kat = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([dis, dis[:1]]), axis=0), axis=1))]; cev = kat[-1]
    aci_ = np.unwrap(np.arctan2(*((dis - o2) / olc_).T[::-1])); ilk_ = aci_[0]; th2 = np.unwrap(np.arctan2(x[:, 1], x[:, 0])); yer1 = lambda w0: np.floor((w0 - ilk_) / (2 * np.pi)) * cev + np.interp((w0 - ilk_) % (2 * np.pi), np.r_[aci_ - ilk_, 2 * np.pi], kat); s2 = np.linspace(yer1(th2[0]), yer1(th2[-1]), len(x)) % cev; tur_.append(round(float(abs(th2[-1] - th2[0]) / 2 / np.pi), 2)); kapa = np.vstack([dis, dis[:1]]); x = np.stack([np.interp(s2, kat, kapa[:, 0]), np.interp(s2, kat, kapa[:, 1])], 1)
    z2 = np.linspace(c[j0, 2], c[j1 - 1, 2], len(x)); kaydir[j0:j1, 2] = z2 - c[j0:j1, 2]  # and it climbs evenly on the way
    for k_ in range(len(x)):  # a board leans and bulges: each ring out to the hull at its own height
        b = (q[np.abs(q[:, 2] - z2[k_]) < 0.012][:, :2] - m_) @ E2; H2 = ConvexHull(b); u3 = H2.equations[:, :2] @ x[k_] + H2.equations[:, 2]; e_ = u3.argmax()
        if u3[e_] <= 0: x[k_] = x[k_] + H2.equations[e_, :2] * (r1 * 1.04 - u3[e_]); continue
        A2 = b[H2.vertices]; B2 = np.roll(A2, -1, 0); y2 = A2 + np.clip(((x[k_] - A2) * (B2 - A2)).sum(1) / np.maximum(((B2 - A2) ** 2).sum(1), 1e-12), 0, 1)[:, None] * (B2 - A2); u3 = np.linalg.norm(x[k_] - y2, axis=1); e_ = u3.argmin(); x[k_] = y2[e_] + (x[k_] - y2[e_]) / max(u3[e_], 1e-6) * r1 * 1.04
    bos_.append(uz[uz < 0.06].max()); kaydir[j0:j1, :2] = x @ E2.T + m_ - c[j0:j1, :2]; bagli.append((j0, j1 - 1))
sa = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
for (a_, b_), (c_, d_) in zip(bagli, bagli[1:]):
    assert c_ > b_, (a_, b_, c_, d_); f_ = ((sa[b_:c_ + 1] - sa[b_]) / max(sa[c_] - sa[b_], 1e-6))[:, None]; kaydir[b_:c_ + 1] = kaydir[b_] * (1 - f_) + kaydir[c_] * f_
z_ = bagli[-1][1]; f_ = np.clip(1 - (sa[z_:] - sa[z_]) / 0.4, 0, 1)[:, None]; kaydir[z_:] = kaydir[z_] * f_; print("ip tur", tur_); print("ip tahtaya cekildi, en cok bosluk", round(float(max(bos_)), 3), "kayma", round(float(np.linalg.norm(kaydir, axis=1).max()), 3)); p = p + kaydir[:, None]; c = p.mean(1)
# the noose, round and open over the wrist's hollow: a ring that a hand has gone out of
o_ = np.array([21.2, 143.65]); u_ = np.array([-0.150, -0.989]); u_ /= np.linalg.norm(u_); v_ = np.array([-u_[1], u_[0]]); by = np.stack([(c[:, :2] - o_) @ u_, (c[:, :2] - o_) @ v_], 1); K0, K1 = 3736, 3850
kay = np.zeros(len(c)); kay[3700:K0] = np.linspace(0, 1, K0 - 3700); kay[K0:] = 1; dugum = np.array([-0.052, 0.268]); yb = by + kay[:, None] * (dugum - by[K1]) ; orta = np.array([0.000, 0.283]); r0 = np.linalg.norm(dugum - orta); a0 = np.arctan2(*(dugum - orta)[::-1])
from scipy.interpolate import CubicSpline; yol_ = np.array([by[3641], [-0.80, 0.010], [-0.69, -0.050], [-0.56, -0.085], [-0.42, -0.045], [-0.29, 0.045], [-0.18, 0.110], [-0.105, 0.185], dugum]); kat_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(yol_, axis=0), axis=1))]; yb[3641:K0] = CubicSpline(kat_, yol_)(np.linspace(0, kat_[-1], K0 - 3641));  aci = a0 + np.linspace(0, 2 * np.pi, K1 - K0); yb[K0:K1] = orta + np.stack([np.cos(aci), 0.92 * np.sin(aci)], 1) * (r0 * (1 + 0.05 * np.sin(3 * aci)))[:, None]; zz = c[:, 2].copy(); zz[K0:K1] = 5.0; zz[3645:K0] = 5.0  # it lies pressed into the clay
yc = np.c_[o_ + yb[:, :1] * u_ + yb[:, 1:] * v_, zz]; b0 = 3641; tg = np.gradient(yc[b0:], axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9); ya = np.cross(tg, [0, 0, 1.0]); ya /= np.maximum(np.linalg.norm(ya, axis=1, keepdims=True), 1e-9); yu = np.cross(ya, tg); R_ = np.linalg.norm(p - c[:, None], axis=2).mean(); th = np.arange(6) / 6 * 2 * np.pi
p[b0:] = yc[b0:, None] + R_ * (np.cos(th)[None, :, None] * ya[:, None] + np.sin(th)[None, :, None] * yu[:, None]); c = p.mean(1)
SON = np.linalg.norm(c[:, :2] - [21.20, 143.65], axis=1) < 1.15; kalk = np.where(SON & (c[:, 2] < 5.2), np.maximum(5.0630 - c[:, 2], 0), 0); kalk = np.convolve(np.pad(kalk, 6, mode="edge"), np.ones(13) / 13, "valid"); print("ip suyun ustune", kalk.max().round(3), int((kalk > 0).sum()))
p[..., 2] += kalk[:, None]; c = p.mean(1)
from scipy.spatial import cKDTree
tb = np.load(ham + "/taban.npz"); tz = tb["p"].astype(float).copy(); tz[:, 2] -= 0.028 * tb["iz"]; ag = cKDTree(tz[:, :2]); yk = ag.query(c[:, :2], k=8); alt = np.where(yk[0].max(1) < 0.03, tz[yk[1], 2].max(1), -9); ek = np.where(SON & (c[:, 2] < 5.35), np.maximum(alt + 0.0045 - c[:, 2], 0), 0); ek = np.pad(ek, 5, mode="edge"); ek = np.lib.stride_tricks.sliding_window_view(ek, 11).max(1); ek = np.convolve(np.pad(ek, 5, mode="edge"), np.ones(11) / 11, "valid"); print("ip kile gomulmesin", ek.max().round(3), int((ek > 0).sum()), "son uc", c[-3:].round(3).tolist())
p[..., 2] += ek[:, None]; c = p.mean(1); r = np.linalg.norm(p - c[:, None], axis=2).mean(); ad = np.linalg.norm(np.diff(c, axis=0), axis=1); kopuk = np.flatnonzero(ad > 0.3); print("halka", len(p), "yaricap", r, "kopuk", kopuk, "uzun", ad.sum())
KAPALI = len(sys.argv) > 4  # the graves closed: up to the last board the cord lies as kapak.py has let it fall
if KAPALI:
    kp = np.load(ham + "/ip_kapali.npz"); q = kp["c"]; tg = np.gradient(q, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9); yn = np.zeros_like(q); e = np.array([0, 0, 1.0])
    for i in range(len(q)): e = e - tg[i] * (e @ tg[i]); e = e / max(np.linalg.norm(e), 1e-6); yn[i] = e  # carried along, never twisted
    eb = np.cross(tg, yn); th = np.arange(6) / 6 * 2 * np.pi; yeni = q[:, None] + float(kp["r"]) * (np.cos(th)[None, :, None] * eb[:, None] + np.sin(th)[None, :, None] * yn[:, None]); p = np.concatenate([yeni, p[int(kp["i40"]):]]); c = p.mean(1); ad = np.linalg.norm(np.diff(c, axis=0), axis=1); ad[len(yeni) - 1] = 9
s = np.r_[0, np.cumsum(ad)]; boyu = un * (2 * r / m); print("bir boy resim", boyu, "m")
ON = "ipk" if KAPALI else "ip"; SAY = 8; J = {}; Y = {}
for q in range(SAY):
    i0, i1 = q * (len(p) - 1) // SAY, (q + 1) * (len(p) - 1) // SAY; PP, NN, UU, TT, k0 = [], [], [], [], 0
    for i in range(i0, i1):
        if ad[i] > 0.3: continue
        a, b = s[i] / boyu, s[i + 1] / boyu; t0 = np.floor(a); fa, fb = a - t0, min(b - t0, 1.0)
        if int(t0) % 2: fa, fb = 1 - fa, 1 - fb
        for ring, f in ((i, fa), (i + 1, fb)):
            PP.append(p[ring]); NN.append((p[ring] - c[ring]) / r); th = np.arange(6) / 6 * 2 * np.pi; UU.append(np.stack([np.full(6, (u0 + f * un) / 2048), (8 + 72 + 0.40 * m * np.cos(th)) / 2048], 1))
        for e in range(6): g = (e + 1) % 6; TT += [(k0 + e, k0 + g, k0 + 6 + g), (k0 + e, k0 + 6 + g, k0 + 6 + e)]
        k0 += 12
    P, N, U, T = (np.concatenate(x) for x in (PP, NN, UU)) if False else (np.concatenate(PP), np.concatenate(NN), np.concatenate(UU), np.array(TT))
    w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (w * N[T[:, 0]]).sum() > 0 else T[:, ::-1]
    H.paketle(f"{ON}_{q}", [(P, N, U, T)], [0.0]); Y[f"{ON}_{q}"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]
json.dump(Y, open(out + ("/ipk_yer.json" if KAPALI else "/ip_yer.json"), "w"))
