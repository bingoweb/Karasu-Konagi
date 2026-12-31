"""egrelti.py -- run after serpme.py: the dead bracken of the chapel path. Ten real-looking fronds are cut out of one photograph (kuru_egreltiler), laid upright on one sheet, and hung on bent strips: a clump is so many of them on
their stalks, arching out of one root and drooping. Every place where the old bracken stood gets one, and the wood behind is filled with more."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]; sys.path.insert(0, S + "/orman"); import agac_ham as H
O = Path(S + "/canli/public/sapel"); H.OUT = str(O) + "/"; r = np.random.default_rng(5); N = 2048; HU, HV = N // 5, N // 2
UC = [((43, 175), (203, 60)), ((228, 257), (322, 40)), ((450, 30), (328, 175)), ((695, 192), (500, 100)), ((600, 232), (430, 165)), ((473, 207), (262, 248)), ((163, 383), (112, 175)), ((188, 292), (393, 322)), ((398, 387), (590, 255)), ((612, 390), (655, 210))]
A = np.asarray(Image.open(K + "/resim_uretim/kuru_egreltiler.png").convert("RGB")).astype(np.float32) / 255; o = A.shape[1] / 740
al = 1 - np.clip((A[..., 1] - A[..., 0] - 0.0) / 0.10, 0, 1); al = np.where(al > 0.02, al, 0); C = A.copy(); C[..., 1] = np.minimum(C[..., 1], (C[..., 0] * 0.62 + C[..., 2] * 0.38)); i = distance_transform_edt(al < 0.85, return_distances=False, return_indices=True); C = np.where((al < 0.85)[..., None], C[tuple(i)], C)
et, n = label(binary_dilation(al > 0.4, iterations=7)); L4 = np.zeros((N, N, 4), np.float32); D = []
for k, (a, b) in enumerate(UC):
    a, b = np.array(a) * o, np.array(b) * o; m = np.zeros(n + 1); cs = [et[int(np.clip(p[1] + dy, 0, A.shape[0] - 1)), int(np.clip(p[0] + dx, 0, A.shape[1] - 1))] for p in (a, b, (a + b) / 2) for dx in range(-30, 31, 6) for dy in range(-30, 31, 6)]; e = np.bincount([c for c in cs if c]).argmax(); y, x = np.nonzero((et == e) & (al > 0.4)); q = np.c_[x, y].astype(float)
    a = q[np.linalg.norm(q - a, axis=1).argmin()]; t = b - a; t /= np.linalg.norm(t); s = np.array([-t[1], t[0]]); u, v = (q - a) @ s, (q - a) @ t; u0, u1, v0, v1 = u.min() - 3, u.max() + 3, v.min() - 3, v.max() + 3; ol = min((HU - 8) / (u1 - u0), (HV - 8) / (v1 - v0))
    im = np.dstack([C * al[..., None], np.where(et == e, al, 0)]); im[..., :3] *= (et == e)[..., None]; w, h = int((u1 - u0) * ol), int((v1 - v0) * ol); gu, gv = np.meshgrid(u0 + (np.arange(w) + .5) / ol, v1 - (np.arange(h) + .5) / ol); px, py = a[0] + gu * s[0] + gv * t[0], a[1] + gu * s[1] + gv * t[1]
    from scipy.ndimage import map_coordinates
    P = np.stack([map_coordinates(im[..., c], [py, px], order=1) for c in range(4)], -1); x0, y0 = k % 5 * HU + 4, k // 5 * HV + 4; L4[y0:y0 + h, x0:x0 + w] = P
    D.append(dict(u=(x0 / N, (x0 + w) / N), v=((y0 + h) / N, y0 / N), en=(u1 - u0) / (v1 - v0), orta=(-(u0 + u1) / 2) / (v1 - v0), sap=((x0 + (0 - u0) * ol) / N, (y0 + h - (18 - v0) * ol) / N))); print(k, "parca", e, "en/boy", round((u1 - u0) / (v1 - v0), 2), "olcek", round(ol, 2))
a4 = L4[..., 3]; ren = L4[..., :3] / np.maximum(a4[..., None], 1e-3); i = distance_transform_edt(a4 < 0.5, return_distances=False, return_indices=True); ren = np.where((a4 < 0.5)[..., None], ren[tuple(i)], ren)
(np.clip(np.dstack([ren, a4]), 0, 1) * 255 + .5).astype(np.uint8).tofile(O / "dal_kuruegr.bin"); Image.fromarray((np.dstack([ren * a4[..., None] + (1 - a4[..., None]) * 0.35]) * 255).clip(0, 255).astype(np.uint8)).resize((1000, 1000)).save(S + "/ky/kuruegr.png")
lu = gaussian_filter(ren @ np.array([.3, .59, .11]), 1.2); lu -= gaussian_filter(lu, 14); gy, gx = np.gradient(lu); no = np.dstack([-gx * 14, gy * 14, np.ones_like(lu)]); no /= np.linalg.norm(no, axis=-1, keepdims=True); B = np.dstack([no[..., :2] * .5 + .5, np.full_like(lu, 0.78), np.ones_like(lu)]); B = B.reshape(N // 2, 2, N // 2, 2, 4).mean((1, 3)); (np.clip(B, 0, 1) * 255 + .5).astype(np.uint8).tofile(O / "dal_kuruegr_b.bin")
def serit(M, W, uv):
    """A strip along the line M (n x 3), so wide to each side (W: n x 3), folded a little along its middle."""
    m = len(M) - 1; T = np.gradient(M, axis=0); nn = np.cross(W, T); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); nn *= np.where(nn[:, 2:] < 0, -1, 1); g = np.linalg.norm(W, axis=1, keepdims=True); P = np.stack([M - W + nn * g * 0.10, M, M + W + nn * g * 0.10], 1).reshape(-1, 3); Q = np.stack([nn + W / g * 0.15, nn, nn - W / g * 0.15], 1).reshape(-1, 3); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    k = np.arange(3 * (m + 1)).reshape(m + 1, 3); t = np.concatenate([np.stack([k[:-1, c], k[:-1, c + 1], k[1:, c + 1], k[:-1, c], k[1:, c + 1], k[1:, c]], -1).reshape(-1, 3) for c in (0, 1)]); return P, Q, uv.reshape(-1, 2), t
def obek(yas, m, sap):
    P, Q, U, T, top = [], [], [], [], 0
    for f in yas:
        d = D[f["k"]]; s = np.linspace(0, 1, m + 1); bo, sa = f["boy"], f["sap"]; e = f["dik"] + (f["son"] - f["dik"]) * (0.25 * s + 0.75 * s ** 1.5); yo = f["yon"] + f["don"] * s; dq = np.c_[np.cos(e) * np.cos(yo), np.cos(e) * np.sin(yo), np.sin(e)]
        kok = np.array([math.cos(f["yon"]), math.sin(f["yon"]), 0]) * f["cik"]; ue = f["dik"] + 0.12; bas = kok + sa * np.array([math.cos(ue) * math.cos(f["yon"]), math.cos(ue) * math.sin(f["yon"]), math.sin(ue)]); M = bas + np.vstack([[0, 0, 0], np.cumsum((dq[1:] + dq[:-1]) / 2 * bo / m, axis=0)])
        for ax, ay in zip(M[:, 2], range(m + 1)): M[ay, 2] = max(ax, 0.03 + 0.02 * f["k"] / 10)
        ya = np.c_[-np.sin(yo), np.cos(yo), np.zeros(m + 1)]; b_ = np.cross(dq, ya); ya = ya * math.cos(f["yat"]) + b_ * math.sin(f["yat"]); W = ya * d["en"] * bo / 2; M2 = M + ya * -d["orta"] * bo
        u = np.stack([np.full(m + 1, d["u"][0]), np.full(m + 1, sum(d["u"]) / 2), np.full(m + 1, d["u"][1])], 1); v = np.repeat((d["v"][0] + (d["v"][1] - d["v"][0]) * s)[:, None], 3, 1); par = [serit(M2, W, np.stack([u, v], -1))]
        if sap:
            for yo_ in (ya[0], b_[0]): par.append(serit(np.stack([kok - [0, 0, 0.05], bas + dq[0] * 0.02]), np.repeat(yo_[None] * 0.0035, 2, 0), np.tile(np.array(d["sap"]), (6, 1))))
        for p, q, w, t in par: P.append(p); Q.append(q); U.append(w); T.append(t + top); top += len(p)
    return np.vstack(P), np.vstack(Q), np.vstack(U), np.vstack(T)
CE = 10; Yr = json.load(open(O / "yerler.json"))
for c in range(CE):
    cok = c < 7; kac = int(r.integers(6, 10)) if cok else int(r.integers(4, 6)); y0 = r.uniform(0, 6.28); yas = []
    for q in range(kac):
        ezik = r.uniform() < (0.3 if cok else 0.8); yas.append(dict(k=int(r.integers(10)), boy=r.uniform(0.55, 0.95), sap=r.uniform(0.05, 0.12) if ezik else r.uniform(0.18, 0.42), dik=r.uniform(0.3, 0.7) if ezik else r.uniform(0.85, 1.35), son=r.uniform(-0.7, -0.2) if ezik else r.uniform(-1.1, 0.1), yon=y0 + q * 6.283 / kac + r.normal(0, 0.3), don=r.normal(0, 0.35), yat=r.normal(0, 0.45), cik=r.uniform(0.01, 0.07)))
    H.paketle(f"kuruegr_{c}", [obek(yas, 8, True), obek(yas, 4, True), obek(yas, 2, False)], [0, 0.006, 0.02]); Yr[f"kuruegr_{c}"] = []
say = 0
for ad in [k for k in Yr if k.startswith("egrelti_")]:
    for m in Yr[ad]:
        m = np.array(m).reshape(3, 4); f = r.uniform(0, 6.283); o_ = float(np.clip(np.linalg.norm(m[:, 0]), 0.6, 1.2)) * r.uniform(0.85, 1.25); nn = m[:, 2] / np.linalg.norm(m[:, 2]); nn = nn * 0.5 + np.array([0, 0, 0.5]); nn /= np.linalg.norm(nn); x = np.array([math.cos(f), math.sin(f), 0]); x -= nn * (x @ nn); x /= np.linalg.norm(x); yy = np.cross(nn, x)
        Yr[f"kuruegr_{r.integers(CE)}"].append([round(float(v), 5) for v in np.c_[x * o_, yy * o_, nn * o_, m[:, 3]].ravel()]); say += 1
    Yr[ad] = []
J = json.load(open(O / "yer.json"))
# the wood on both sides, as far as one sees: it stands in patches, thickest on the brow, with young firs in it
from scipy.interpolate import LinearNDInterpolator
g = np.load(S + "/sapel/ham/orman.npz"); p = g["p"]; p = p[(np.abs(p[:, 0]) < 90) & (p[:, 1] > 120) & (p[:, 1] < 300)]; kaba = LinearNDInterpolator(p[:, :2], p[:, 2]); q = np.load(S + "/sapel/v/yuzey.npz"); Z, F, KO = q["Z"], J["adim"], J["kose"]; PQ = np.array(json.load(open(O / "yol.json"))["yol"])[:, :2]
from scipy.spatial import cKDTree
yolu = cKDTree(PQ); n_ = 26000; x = r.uniform(-48, 48, n_); y = r.uniform(156, 262, n_); d = yolu.query(np.c_[x, y])[0]; yama = np.sin(x * 0.31 + 2 * np.sin(y * 0.17)) * np.sin(y * 0.27 + 1.5 * np.sin(x * 0.23)) * .5 + .5; w = (d > 2.6) * (d < 46) * (0.12 + yama ** 1.6) * np.exp(-np.maximum(d - 8, 0) / 30); ic = (x > KO[0] + .3) & (x < KO[0] + J["en"] * F - .3) & (y > KO[1] + .3) & (y < KO[1] + J["boy"] * F - .3); w *= ic | (y > 181)
al_ = np.flatnonzero(r.uniform(0, 1, n_) < w * 0.30)
def yerde(a, b, ic_): return float(Z[int((b - KO[1]) / F), int((a - KO[0]) / F)]) if ic_ else float(kaba(a, b))
for j in al_:
    f, o_ = r.uniform(0, 6.283), r.uniform(0.75, 1.35); z = yerde(x[j], y[j], ic[j]); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
    if math.isfinite(z): Yr[f"kuruegr_{r.integers(CE)}"].append([round(float(v), 5) for v in (c_, -s_, 0, x[j], s_, c_, 0, y[j], 0, 0, o_, z - 0.03)]); say += 1
fi = [k[:-6] for k in Yr if k.startswith("goknar_") and k.endswith("_govde")]; genc = 0
for j in np.flatnonzero((d > 9) & (d < 34) & (ic | (y > 181)) & (y > 176))[:60]:
    f, o_ = r.uniform(0, 6.283), r.uniform(0.10, 0.26); z = yerde(x[j], y[j], ic[j]); c_, s_ = math.cos(f) * o_, math.sin(f) * o_; k = fi[r.integers(len(fi))]
    if math.isfinite(z): genc += 1; [Yr[f"{k}_{t}"].append([round(float(v), 5) for v in (c_, -s_, 0, x[j], s_, c_, 0, y[j], 0, 0, o_, z - 0.05)]) for t in ("govde", "igne")]
print("genc koknar", genc, fi)
# young firs, green to the ground, in a broken row before the house
for j in range(46):
    x_, y_ = -31 + j * 1.0 + r.uniform(-0.5, 0.5), r.uniform(163.6, 169.2) if j % 2 else r.uniform(161.5, 165.0)
    if abs(x_ + 7.6) < 2.4: continue  # there the path begins
    k = fi[j % len(fi)]; f, o_ = r.uniform(0, 6.283), r.uniform(0.26, 0.52); ic_ = KO[0] < x_ < KO[0] + J["en"] * F and KO[1] < y_ < KO[1] + J["boy"] * F; z = yerde(x_, y_, ic_); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
    if math.isfinite(z): [Yr[f"{k}_{t}"].append([round(float(v), 5) for v in (c_, -s_, 0, x_, s_, c_, 0, y_, 0, 0, o_, z - 0.05)]) for t in ("govde", "igne")]
# no trunk stands bare in the open ground: dead fronds have fallen against its foot
dip = 0
for k in [k for k in Yr if k.startswith("cam_") and k.endswith("govde")]:
    for m in Yr[k]:
        x_, y_ = m[-9], m[-5]
        if abs(x_ + 6) > 13 or not 168 < y_ < 216: continue
        for q_ in range(7):
            w_ = q_ * 0.9 + r.uniform(0, 0.6); a_, b_ = x_ + math.cos(w_) * r.uniform(0.32, 0.62), y_ + math.sin(w_) * r.uniform(0.32, 0.62); ic_ = KO[0] < a_ < KO[0] + J["en"] * F and KO[1] < b_ < KO[1] + J["boy"] * F; z = yerde(a_, b_, ic_); f, o_ = r.uniform(0, 6.283), r.uniform(0.5, 0.8); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
            if math.isfinite(z): dip += 1; Yr[f"kuruegr_{r.integers(CE)}"].append([round(float(v), 5) for v in (c_, -s_, 0, a_, s_, c_, 0, b_, 0, 0, o_ * 0.8, z - 0.03)])
print("agac dibi", dip)
# old pines on the rim of the terrace, behind whoever sets out: looking back he sees the house only between them
govdeler = [k[:-6] for k in Yr if k.startswith(("cam_", "goknar_")) and k.endswith("_govde")]
for i_, (x_, y_) in enumerate([(-24.5, 163.5), (-19.8, 166.8), (-16.2, 161.6), (-12.9, 165.6), (-2.6, 163.0), (0.9, 166.4), (4.6, 162.2), (8.4, 165.9), (12.6, 163.4), (-28.6, 167.5)] + [(-30 + 2.1 * j + r.uniform(-0.8, 0.8), r.uniform(161.0, 168.4)) for j in range(22) if abs(-30 + 2.1 * j + 8.0) > 2.6]):
    k = govdeler[(i_ * 2 + 1) % len(govdeler)]; f, o_ = r.uniform(0, 6.283), r.uniform(0.85, 1.2); ic_ = KO[0] < x_ < KO[0] + J["en"] * F and KO[1] < y_ < KO[1] + J["boy"] * F; z = yerde(x_, y_, ic_); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
    if math.isfinite(z): [Yr[f"{k}_{t}"].append([round(float(v), 5) for v in (c_, -s_, 0, x_, s_, c_, 0, y_, 0, 0, o_, z - 0.06)]) for t in ("govde", "igne")]
# further off still, where only its outline is seen: scrub as high as a man, so that the wood does not end in a bare floor
uz = 0
for x_, y_ in r.uniform((-88, 122), (88, 298), (9000, 2)):
    d_ = float(yolu.query((x_, y_))[0])
    if d_ < 30 or d_ > 92 or r.uniform() > 0.42 * (0.5 + 0.5 * math.sin(x_ * 0.23 + math.sin(y_ * 0.19) * 2)) + 0.12: continue
    f, o_ = r.uniform(0, 6.283), r.uniform(1.2, 2.4); z = float(kaba(x_, y_)); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
    if math.isfinite(z): uz += 1; Yr[f"kuruegr_{r.integers(CE)}"].append([round(float(v), 5) for v in (c_, -s_, 0, x_, s_, c_, 0, y_, 0, 0, o_ * 0.9, z - 0.05)])
print("EGRELTI uzakta", uz)
for k in [k for k in Yr if k.startswith("ot_")]: Yr[k] = [m for m in Yr[k] if not (-5.5 < m[-9] < 2.5 and 204.5 < m[-5] < 212)]  # tall seed heads before the eye where the coffin hangs
for t in ("govde", "igne"): Yr[f"goknar_a_{t}"] = [m for m in Yr[f"goknar_a_{t}"] if math.hypot(m[-9] + 26.6, m[-5] - 174.1) > 1]  # one lone fir in the open drew the eye off the coffins
# the second coffin was set down in haste, askew on its stone: from further up the path one sees its long side
Tq = json.load(open(O / "sapel.json"))["taslar"][1]["yer"]; ca_, sa_ = math.cos(0.50), math.sin(0.50)
for k in [k for k in Yr if k.startswith("tabut")]:
    for m in Yr[k]:
        n_ = len(m) - 12
        if math.hypot(m[n_ + 3] - Tq[0], m[n_ + 7] - Tq[1]) > 1.6: continue
        A = np.array(m[n_:], float).reshape(3, 4); R_ = np.array([[ca_, -sa_, 0], [sa_, ca_, 0], [0, 0, 1]]); A[:, 3] -= [*Tq[:2], 0]; A = R_ @ A; A[:, 3] += [*Tq[:2], 0]; m[n_:] = [round(float(v), 5) for v in A.ravel()]; print("EGRELTI donen", k)
# firs before the corner of the house, so that it does not end in a ruled line
for i_, (x_, y_, o_) in enumerate([(-10.1, 164.6, 0.95), (-11.4, 163.0, 1.1), (-9.0, 163.4, 0.8), (-12.6, 165.2, 0.7), (-11.0, 166.0, 0.7), (-12.0, 162.3, 1.0), (-10.7, 162.6, 0.9), (14.6, 167.6, 1.1), (13.0, 168.6, 0.8), (16.4, 168.3, 1.0), (10.6, 167.9, 1.05), (7.9, 168.8, 0.85), (5.0, 167.8, 1.1), (1.8, 168.9, 0.9), (12.0, 170.2, 0.6)]):
    k = fi[i_ % len(fi)]; f = i_ * 1.9; ic_ = KO[0] < x_ < KO[0] + J["en"] * F and KO[1] < y_ < KO[1] + J["boy"] * F; z = yerde(x_, y_, ic_); c_, s_ = math.cos(f) * o_, math.sin(f) * o_
    for t in ("govde", "igne"): Yr[f"{k}_{t}"].append([round(float(v), 5) for v in (c_, -s_, 0, x_, s_, c_, 0, y_, 0, 0, o_, z - 0.06)])
for k in [k for k in Yr if k.startswith("ot_")]: Yr[k] = [m for m in Yr[k] if math.hypot(m[-9] + 4.35, m[-5] - 183.8) > 1.6]
# what the wind and the bearers' feet have pushed up against the stones: broken fronds lying close to the earth, none under the slab and none on the path
tasda = 0
for i_, q_ in enumerate(json.load(open(O / "sapel.json"))["taslar"]):
    if i_ < 2: continue
    (tx, ty, tz), ac = q_["yer"], q_["aci"]
    for _ in range(420 if i_ == 6 else 90):
        a_, b_ = tx + r.uniform(-2.6, 2.6), ty + r.uniform(-2.6, 2.6); u_, k_ = abs((a_ - tx) * math.cos(ac) + (b_ - ty) * math.sin(ac)), abs((a_ - tx) * math.sin(ac) - (b_ - ty) * math.cos(ac))
        if (u_ < 1.15 and k_ < 0.50) or max(u_ - 1.15, k_ - 0.5) > 1.4 or yolu.query((a_, b_))[0] < 0.75: continue
        z = yerde(a_, b_, True); zx, zy = (yerde(a_ + .12, b_, True) - yerde(a_ - .12, b_, True)) / .24, (yerde(a_, b_ + .12, True) - yerde(a_, b_ - .12, True)) / .24; nn = np.array([-zx, -zy, 1.0]); nn /= np.linalg.norm(nn); f, o_ = r.uniform(0, 6.283), r.uniform(0.38, 0.66); xx = np.array([math.cos(f), math.sin(f), 0]); xx -= nn * (xx @ nn); xx /= np.linalg.norm(xx); yy = np.cross(nn, xx)
        if math.isfinite(z): tasda += 1; Yr[f"kuruegr_{7 + r.integers(3)}"].append([round(float(v), 5) for v in np.c_[xx * o_, yy * o_, nn * o_ * 0.55, [a_, b_, z - 0.015]].ravel()])
print("EGRELTI tas dibinde", tasda)
for k in [k for k in Yr if k.startswith("kuruegr_")]: Yr[k] = [m for m in Yr[k] if math.hypot(m[-9] - 0.29, m[-5] - 207.0) > 0.3]  # one frond alone above the mist
json.dump(Yr, open(O / "yerler.json", "w")); print("EGRELTI", say, "harita", J["kose"], [J["kose"][0] + J["en"] * J["adim"], J["kose"][1] + J["boy"] * J["adim"]])
