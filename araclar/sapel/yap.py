"""yap.py -- <ham folder> <v folder> <public folder>: the ground of the chapel path for the browser, in the shore's frame: two maps of two centimetres over the path and the wood on both sides of it (which way it leans,
how much sky it sees, where the bank is cut; trodden, soaked, standing water), the pieces that parca_ince.mjs makes coarser with the distance, how high one stands there, and the map its fog lies by."""
import json, math, os, sys, time
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, zoom
from scipy.spatial import cKDTree
ham, v, out = sys.argv[1:4]; t0 = time.time(); say = lambda *a: print(*a, round(time.time() - t0, 1), flush=True)
a = math.radians(-43.8); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); T = np.array([-87.3, -100.0]); Z0 = 5.62
kiyi = lambda p: (p - T) @ R; dunya = lambda p: p @ R.T + T
F = 0.02; KOSE, SON = np.array([-20.0, 154.0]), np.array([14.0, 226.0]); en, boy = int(round((SON[0] - KOSE[0]) / F)), int(round((SON[1] - KOSE[1]) / F))
D = json.load(open(f"{ham}/yer.json")); yol = D["yolu"]["yol"]; yol = np.array(json.loads(yol) if isinstance(yol, str) else yol); P = kiyi(yol[:, :2]); s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; ss = np.arange(0, s_[-1], 0.05); PI = np.stack([np.interp(ss, s_, P[:, k]) for k in (0, 1)], 1)
json.dump({"yol": np.c_[P, yol[:, 2] + Z0].round(3).tolist()}, open(f"{out}/yol.json", "w")); say("YOL", len(P), "uzun", s_[-1])

@njit(cache=False)
def tara(p, t, q, Z, Q, x0, y0, F):
    """Every triangle from above into the map: the highest wins; beside it what its corners carry."""
    H, W = Z.shape; K = Q.shape[2]
    for i in range(len(t)):
        a, b, c = t[i]; ax, ay, bx, by, cx, cy = (p[a, 0] - x0) / F - 0.5, (p[a, 1] - y0) / F - 0.5, (p[b, 0] - x0) / F - 0.5, (p[b, 1] - y0) / F - 0.5, (p[c, 0] - x0) / F - 0.5, (p[c, 1] - y0) / F - 0.5
        d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(d) < 1e-9: continue
        for y in range(max(0, int(np.ceil(min(ay, by, cy)))), min(H - 1, int(np.floor(max(ay, by, cy)))) + 1):
            for x in range(max(0, int(np.ceil(min(ax, bx, cx)))), min(W - 1, int(np.floor(max(ax, bx, cx)))) + 1):
                u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / d; w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / d
                if u < -1e-6 or w < -1e-6 or u + w > 1 + 1e-6: continue
                z = p[a, 2] * (1 - u - w) + p[b, 2] * u + p[c, 2] * w
                if not (z <= Z[y, x]):
                    Z[y, x] = z
                    for k in range(K): Q[y, x, k] = q[a, k] * (1 - u - w) + q[b, k] * u + q[c, k] * w
def harita(d, *nit):
    Z = np.full((boy, en), -np.inf); q = np.stack([d[k] for k in nit], 1).astype(np.float64) if nit else np.zeros((len(d["p"]), 1)); Q = np.zeros((boy, en, q.shape[1]), np.float32); tara(d["p"].astype(np.float64), d["t"].astype(np.int64), q, Z, Q, KOSE[0], KOSE[1], F); return Z, Q
g, o, sk = (np.load(f"{ham}/{k}.npz") for k in ("toprak", "orman", "seki"))
ZT, QT = harita(g, "camur", "islak", "kesit"); ZO, _ = harita(o); ZS, _ = harita(sk); say("HARITA", en, boy, "toprak", np.isfinite(ZT).mean().round(3), "orman", np.isfinite(ZO).mean().round(3), "seki", np.isfinite(ZS).mean().round(3))
gx, gy = np.meshgrid(KOSE[0] + F * (np.arange(en) + 0.5), KOSE[1] + F * (np.arange(boy) + 0.5)); d4, i4 = cKDTree(PI).query(np.stack([gx[::4, ::4], gy[::4, ::4]], -1)); uzak = zoom(d4, 4, order=1)[:boy, :en]
# the wood's own floor: the coarse mesh, and on it what the scan of rotted leaves says, humps where roots and stumps have gone under, and the hollows between them
Image.MAX_IMAGE_PIXELS = None; KY = os.environ["KARASU_KAYNAK"] + "/materials/"
def tarama(ad, metre):
    h = np.asarray(Image.open(KY + ad)).astype(np.float32); h = h.reshape(*h.shape[:2], -1)[..., 0]; n = 1024; k = h.shape[0] // n; h = h[:n * k, :n * k].reshape(n, k, n, k).mean((1, 3)); h -= gaussian_filter(h, 60, mode="wrap"); h /= np.percentile(np.abs(h), 98)
    return np.clip(map_coordinates(h, [(gy / metre % 1) * n, (gx / metre % 1) * n], order=1, mode="grid-wrap"), -1, 1)
rs = np.random.default_rng(7)
def dalga(bo, kac=22):
    s = np.zeros((boy, en), np.float32)
    for f, y, w in zip(rs.uniform(0, 2 * np.pi, kac), rs.uniform(0, 2 * np.pi, kac), 2 * np.pi / bo * rs.uniform(0.6, 1.7, kac)): s += np.sin((gx * np.cos(y) + gy * np.sin(y)) * w + f).astype(np.float32)
    return s / math.sqrt(kac / 2)
dalga_ = [dalga(0.9), dalga(0.25)]; yaprak = tarama("decay_leaves/dry_decay_leaves_disp_4k.png", 2.0); say("taramalar")
kaba = np.where(np.isfinite(ZO), ZO, np.nanmin(np.where(np.isfinite(ZO), ZO, np.nan)))
ham_ = kaba; kaba = gaussian_filter(kaba, 14); ke_ = np.clip(np.minimum.reduce([gx - KOSE[0], SON[0] - gx, gy - KOSE[1], SON[1] - gy]) / 2.5, 0, 1); OR = kaba * ke_ + ham_ * (1 - ke_) + 0.01 + ke_ * (-0.04 + 0.045 * dalga(1.9) + 0.022 * dalga(0.7) + 0.010 * dalga(0.27) + 0.016 * yaprak)  # at the map's edge it is the coarse floor itself
mz = np.load(f"{ham}/../../mezar/ham/toprak.npz"); ZM, _ = harita(mz); acik_ = np.isfinite(ZS) & (ZS < 5.9) | (~np.isfinite(ZS) & np.isfinite(ZM)); acik_ |= np.isfinite(ZM); ZS = np.where(np.isfinite(ZM), ZM, np.where(ZS < 5.9, -np.inf, ZS))  # the graves' own strip lies in the terrace
bos = ~np.isfinite(ZS) & (distance_transform_edt(~np.isfinite(ZS)) * F < 1.2) & (gy < 178); ii = distance_transform_edt(~np.isfinite(ZS), return_distances=False, return_indices=True); taraca = distance_transform_edt(~np.isfinite(ZS)) * F; ZS = np.where(bos & (gaussian_filter(np.isfinite(ZS).astype(np.float32), 40) > 0.52), ZS[tuple(ii)], ZS)
icte = np.isfinite(ZT); w = np.clip((distance_transform_edt(icte) * F - 0.05) / 0.55, 0, 1); w = w * w * (3 - 2 * w)  # the strip goes over into the wood's floor within half a metre, there is no seam to it
seki = np.isfinite(ZS) & (ZS > kaba + 0.12); zs = np.where(seki, ZS + 0.010 * dalga(0.5) + 0.012 * yaprak, -np.inf); kiyida_ = np.clip(distance_transform_edt(seki) * F / 0.30, 0, 1); zs = np.where(seki, zs - 0.10 * (1 - kiyida_) ** 2, zs); du, iu = distance_transform_edt(~seki, return_indices=True); du = du * F; yamac = gaussian_filter(np.where(np.isfinite(zs), zs, 0)[tuple(iu)], 12) - du * (1.05 + 0.25 * dalga(1.1)) + 0.03 * dalga(0.4) + 0.012 * yaprak; OR = np.maximum(OR, np.where(seki, zs, np.where(du < 2.4, yamac, -np.inf))); OR = np.where((du < 0.35) | (seki & (kiyida_ < 1)), gaussian_filter(OR, 5), OR)  # the terrace falls off as a bank of earth, not as a step
camur, islak, kesit = (QT[..., k] * w for k in range(3)); kil = tarama("brown_mud_dry/brown_mud_dry_disp_2k.png", 1.0); ZT = ZT + (0.009 * np.clip(kesit, 0, 1) + 0.004 * camur) * kil  # the mesh had been thinned to a hand's width: its clods come back from the scan
Z = np.where(icte, w * np.where(icte, ZT, 0) + (1 - w) * OR, OR)
# standing water: a trodden-out basin where the way dips, between the stones, full to its own lowest edge; and how deep it is
derin = np.zeros((boy, en), np.float32); ru = np.random.default_rng(31); t_ = np.gradient(PI, axis=0); t_ /= np.linalg.norm(t_, axis=1, keepdims=True); orta_ = np.array([np.clip(QT[int((q[1] - KOSE[1]) / F), int((q[0] - KOSE[0]) / F), 0], 0, 1) for q in PI])
for at in (8.6, 14.2, 15.3, 20.6, 22.3, 27.2, 33.2, 34.4, 39.4, 45.6):
    i = int(at / 0.05); yarim, enli = ru.uniform(0.45, 0.95), ru.uniform(0.17, 0.27); yan = ru.uniform(-0.12, 0.12)
    kom = [float(QT[int((PI[i, 1] + t_[i, 0] * l - KOSE[1]) / F), int((PI[i, 0] - t_[i, 1] * l - KOSE[0]) / F), 0]) for l in np.arange(-0.5, 0.51, 0.05)]; yan += float(np.sum(np.arange(-0.5, 0.51, 0.05) * kom) / max(sum(kom), 1e-3))  # the middle of what is trodden there
    kx, ky = PI[i] + np.array([-t_[i, 1], t_[i, 0]]) * yan; X_, Y_ = gx - kx, gy - ky; b_ = np.hypot((X_ * t_[i, 0] + Y_ * t_[i, 1]) / yarim, (Y_ * t_[i, 0] - X_ * t_[i, 1]) / enli) + 0.20 * dalga_[0] + 0.10 * dalga_[1]; ic = b_ < 1; rim = (b_ >= 1) & (b_ < 1.25)
    Z -= np.where(ic, 0.085 * (1 - np.clip(b_, 0, 1) ** 2), 0); sev = np.quantile(Z[rim], 0.12); alt = ic & (Z < sev); derin[alt] = sev - Z[alt]; islak = np.maximum(islak, 0.95 * np.clip((sev + 0.045 - Z) / 0.045, 0, 1) * (b_ < 1.6)); Z[alt] = sev; say("SU", at, (kx.round(2), ky.round(2)), "m2", round(float(alt.sum()) * F * F, 2), "derin", round(float(derin[alt].max()), 3), "seviye", round(float(sev), 3))
# round the foot of every stone and step what has blown and washed against it in a hundred autumns: the ground stands higher there, and little sky reaches it
ayak = np.zeros((boy, en), bool); alti = np.full((boy, en), np.inf); YP = json.load(open(f"{ham}/../parca.json"))["yerler"]
for ad in [f"dtas_{k}" for k in range(1, 6)]:
    q = np.fromfile(f"{ham}/../pis/{ad}/nokta.ham", np.float32).reshape(-1, 3)
    for m in YP[ad]:
        m = np.array(m, float).reshape(3, 4); w_ = q @ m[:, :3].T + m[:, 3]; a_ = np.floor((w_[:, :2] - KOSE) / F).astype(int); ok = ((a_ >= 0) & (a_ < (en, boy))).all(1); a_, z_ = a_[ok], w_[ok, 2]; al = np.abs(z_ - Z[a_[:, 1], a_[:, 0]]) < 0.12; ayak[a_[al, 1], a_[al, 0]] = True; np.minimum.at(alti, (a_[:, 1], a_[:, 0]), z_)
from scipy.ndimage import binary_closing, binary_fill_holes
# under the slabs the earth has crept up over the years: it fills the hollow to the stone's own underside and falls off just inside its rim
var = np.isfinite(alti); kap = binary_fill_holes(binary_closing(var, iterations=8)); j_ = distance_transform_edt(~var, return_distances=False, return_indices=True); alt_ = np.where(kap, np.minimum(alti[tuple(j_)], 99), 99); ice = distance_transform_edt(kap) * F; gen = int(round(0.05 / F)); from scipy.ndimage import minimum_filter; alt_ = np.where(kap, gaussian_filter(np.where(kap, minimum_filter(np.where(kap, alt_, 99), size=2 * gen + 1), 0), gen / 2) / np.maximum(gaussian_filter(kap.astype(np.float32), gen / 2), 1e-3), 99); dolu = np.minimum(alt_ - 0.005, Z + np.clip((ice - 0.03) * 1.5, 0, 0.6) * (0.9 + 0.2 * dalga(0.3))); once = Z.copy(); Z = np.where(kap & (alt_ > Z), np.maximum(Z, dolu), Z); say("ALTI", round(float((Z - once).max()), 2))
ayak = binary_fill_holes(binary_closing(ayak, iterations=5)); dip = (distance_transform_edt(~ayak) * F).astype(np.float32); Z = Z + 0.055 * np.exp(-(dip / 0.13) ** 2) * (0.75 + 0.35 * dalga(0.35)) * (derin <= 0); say("AYAK m2", round(float(ayak.sum()) * F * F, 2))
su = np.clip(derin / 0.004, 0, 1)
n = np.stack([-np.gradient(Z, F, axis=1), -np.gradient(Z, F, axis=0), np.ones_like(Z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)

@njit(parallel=True, cache=False)
def acik(H, n, F, yon, egim, uzun, adim):
    """How much of the sky each second point sees over the ground: in so many directions the way is followed until something stands higher."""
    by, bx = H.shape; S = np.empty((by // adim, bx // adim), np.float32)
    for j in prange(by // adim):
        for i in range(bx // adim):
            y0, x0 = j * adim, i * adim; z = H[y0, x0] + 0.004; top = 0.0; pay = 0.0
            for q in range(yon):
                f = 2 * np.pi * (q + 0.37) / yon; cx, cy = np.cos(f), np.sin(f); enb = 0.0; t = F * 1.5
                while t < uzun:
                    u = int(x0 + cx * t / F); w = int(y0 + cy * t / F)
                    if u < 0 or w < 0 or u >= bx or w >= by: break
                    enb = max(enb, (H[w, u] - z) / t); t *= 1.18
                se = enb / np.sqrt(1 + enb * enb)
                for e in range(egim):
                    c = (e + 0.5) / egim; se_ = np.sqrt(c); ce = np.sqrt(1 - c); ko = n[y0, x0, 0] * cx * ce + n[y0, x0, 1] * cy * ce + n[y0, x0, 2] * se_
                    if ko > 0:
                        pay += ko
                        if se_ > se: top += ko
            S[j, i] = top / pay if pay > 0 else 0.0
    return S
gok = zoom(acik(Z, n, F, 14, 6, 2.2, 2), 2, order=1)[:boy, :en]; gok = gok * (1 - 0.72 * np.exp(-dip / 0.10)); say("gok", gok.min(), gok.mean())
b8 = lambda x: np.clip(np.rint(np.asarray(x) * 255), 0, 255).astype(np.uint8)
np.dstack([b8(n[..., 0] * 0.5 + 0.5), b8(n[..., 1] * 0.5 + 0.5), b8(gok), b8(kesit)]).tofile(f"{out}/yer_a.bin"); np.dstack([b8(camur), b8(np.clip(islak, 0, 1)), b8(derin / 0.10), b8(np.where(seki, 1, 0))]).tofile(f"{out}/yer_b.bin")
json.dump({"en": en, "boy": boy, "kose": KOSE.tolist(), "adim": F}, open(f"{out}/yer.json", "w"))
np.savez_compressed(f"{v}/yuzey.npz", Z=Z.astype(np.float32), su=su > 0.5, uzak=uzak.astype(np.float32), camur=camur.astype(np.float32), dip=dip, sirt=np.exp(-(np.where(seki, np.maximum(distance_transform_edt(seki) * F - 0.5, 0), np.maximum(du - 1.3, 0)) / 0.45) ** 2).astype(np.float32))

L = {"zemin": [], "orman": []}
for ad in os.listdir(v):
    if ad.endswith(".ham"): os.remove(f"{v}/{ad}")
def parca(aile, p, nn, uv, ek, t):
    ad = f"{aile}_{len(L[aile]):03d}"; L[aile].append(ad); p.astype(np.float32).tofile(f"{v}/{ad}_p.ham"); nn.astype(np.float32).tofile(f"{v}/{ad}_n.ham"); uv.astype(np.float32).tofile(f"{v}/{ad}_uv.ham"); ek.astype(np.uint8).tofile(f"{v}/{ad}_e.ham"); t.astype(np.uint32).tofile(f"{v}/{ad}_t.ham")
# tiles of four metres: fine where he walks, three times as coarse in the wood
KARE = 192; toplam = 0
for y0 in range(0, boy - 1, KARE):
    for x0 in range(0, en - 1, KARE):
        y1, x1 = min(y0 + KARE, boy - 1), min(x0 + KARE, en - 1); yk = uzak[y0:y1, x0:x1].min()
        ad_ = 1 if yk < 2.4 else 3 if yk < 7 else 6
        ys, xs = np.unique(np.r_[np.arange(y0, y1, ad_), y1]), np.unique(np.r_[np.arange(x0, x1, ad_), x1]); Yi, Xi = np.meshgrid(ys, xs, indexing="ij"); p = np.stack([KOSE[0] + F * (Xi + 0.5), KOSE[1] + F * (Yi + 0.5), Z[Yi, Xi]], -1).reshape(-1, 3)
        k = np.arange(len(ys) * len(xs)).reshape(len(ys), len(xs)); A, B, C, E = k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel(); t = np.concatenate([np.stack([A, B, C], 1), np.stack([A, C, E], 1)]); toplam += len(t)
        parca("zemin", p, n[Yi, Xi].reshape(-1, 3), np.stack([(Xi + 0.5) / en, (Yi + 0.5) / boy], -1).reshape(-1, 2), np.zeros((len(p), 4)), t)
say("zemin", len(L["zemin"]), toplam)
# the wood beyond the map: the coarse floor as it is, up to its edge and a little under it
m = o["p"][o["t"]][:, :, :2].mean(1); orta = (KOSE + SON) / 2; dis = (np.linalg.norm(m - orta, axis=1) < 190) & ((o["p"][o["t"]][:, :, :2] < KOSE + 0.3) | (o["p"][o["t"]][:, :, :2] > SON - 0.3)).any((1, 2)); tt = o["t"][dis]; mt = m[dis]; kk = np.floor(mt / 45).astype(int); kk = kk[:, 0] * 1000 + kk[:, 1]
for q in np.unique(kk):
    t = tt[kk == q]; used, ti = np.unique(t, return_inverse=True); p = o["p"][used].copy(); ic = ((p[:, :2] > KOSE) & (p[:, :2] < SON)).all(1); p[:, 2] -= 0.01
    if len(t): parca("orman", p, o["n"][used], np.zeros((len(p), 2)), np.tile([255, 0, 0, 0], (len(p), 1)), ti.reshape(-1, 3))
json.dump(L, open(f"{v}/parca.json", "w"))

# how high one stands there, every ten centimetres; and the lie of the land for the fog, every half metre
A = 5; U = gaussian_filter(np.where(su > 0.5, Z - 0.02, Z), 2.0)[::A, ::A]; np.rint(U * 1000).astype(np.int16).tofile(f"{out}/yuk.bin"); json.dump({"kose": (KOSE + F * 0.5).tolist(), "adim": F * A, "en": U.shape[1], "boy": U.shape[0]}, open(f"{out}/yuk.json", "w"))
B = 0.5; k0 = orta - 110; M = 440; fx, fy = np.meshgrid(k0[0] + B * np.arange(M), k0[1] + B * np.arange(M)); near = np.linalg.norm(o["p"][:, :2] - orta, axis=1) < 260; FO = griddata(o["p"][near][:, :2], o["p"][near][:, 2], (fx, fy), method="linear"); FO = np.where(np.isnan(FO), Z0, FO)
yk = cKDTree(PI).query(np.stack([fx, fy], -1))[0]; gr = map_coordinates(Z, [(fy - KOSE[1]) / F, (fx - KOSE[0]) / F], order=1, mode="constant", cval=np.nan); gr = np.where(np.isnan(gr), FO, gr); ust = np.maximum(gaussian_filter(gr, 6), gaussian_filter(gr, 2)); ac = gaussian_filter(np.where(yk < 2.0, 0.62, 0.32), 3)
np.stack([ust, gr, ac, np.full_like(gr, 6.0)], -1).astype(np.float16).tofile(f"{out}/yol_yer.bin"); json.dump({"kose": k0.tolist(), "adim": B, "en": M, "boy": M}, open(f"{out}/yol_yer.json", "w"))
# to look at from above
g_ = (gok * (0.55 + 0.45 * (n[..., 0] * -0.5 + n[..., 1] * 0.4 + n[..., 2] * 0.75))); im = np.dstack([g_ * (1 - 0.35 * camur) + 0.0, g_ * (1 - 0.45 * camur), g_ * (1 - 0.6 * camur) + 0.7 * su]); Image.fromarray(b8(np.clip(im, 0, 1))[::-4, ::4]).save(f"{v}/ustten.png"); say("bitti", {k: len(x) for k, x in L.items()}, "su", float(su.mean()), "z", Z.min(), Z.max())
