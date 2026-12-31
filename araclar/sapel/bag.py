"""bag.py -- run after leke.py: the two lashings that hold the coffin to its poles. Where each lies, coffin, lid and poles are cut through, and the rope is drawn round what is found there, tight, in three turns side by side; its strands are those of the scanned rope (ambientCG Rope003), raised as deep as the scan says; a hitch at the side, two ends hanging from it, their strands come apart."""
import math, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"] + "/materials/rope_003/Rope003_2K-JPG_"; sys.path.insert(0, S + "/orman"); import agac_ham as H
O = Path(S + "/canli/public/sapel"); H.OUT = str(O) + "/"; E = json.load(open(O / "esya.json")); Y = json.load(open(O / "yerler.json")); r = np.random.default_rng(5); YA = 0.0082; TUR = 2; PAY = 0.25
dik = np.asarray(Image.open(K + "Displacement.jpg").convert("L").resize((512, 256), Image.LANCZOS)).astype(float); lo_, hi_ = np.percentile(dik, [3, 97]); dik = np.clip((dik - lo_) / (hi_ - lo_), 0, 1)
def mesh(ad):
    e = E[ad]; h = (O / f"e_{ad}.bin").read_bytes(); q = e["duzeyler"][0]; P = np.frombuffer(h[q["yer"]:q["yer"] + 12 * q["nokta"]], np.uint16).reshape(-1, 6)[:, :3] / 65535 * np.array(e["boy"]) + np.array(e["kose"]); b = q["yer"] + 12 * q["nokta"]
    return P, np.frombuffer(h[b:b + q["ucgen"] * (6 if q["kisa"] else 12)], np.uint16 if q["kisa"] else np.uint32).reshape(-1, 3).astype(int)
yer = lambda ad: np.vstack([np.array(Y[ad][-1][-12:], float).reshape(3, 4), [0, 0, 0, 1]])
ters = np.linalg.inv(yer("tabut")); parca = []
for ad in ("tabut", "tabut_kapak", "tabut_sirik"):
    P, T = mesh(ad); A = ters @ yer(ad); parca.append((P @ A[:3, :3].T + A[:3, 3], T))
def kesit(x0):
    n = []
    for P, T in parca:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p, q = P[T[:, a]], P[T[:, b]]; k = (p[:, 0] - x0) * (q[:, 0] - x0) < 0; t = (x0 - p[k, 0]) / (q[k, 0] - p[k, 0]); n.append((p[k] + (q[k] - p[k]) * t[:, None])[:, 1:])
    n = np.vstack(n); w = np.linspace(0, 2 * np.pi, 24, endpoint=False); m = (n[ConvexHull(n).vertices][:, None] + (YA * 0.93) * np.stack([np.cos(w), np.sin(w)], 1)[None]).reshape(-1, 2); return m[ConvexHull(m).vertices]
def sik(P, ad):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(np.ceil(d[-1] / ad)), 2); t = np.linspace(0, d[-1], n + 1); return np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1), t
def boru(P, ad, cevre, ya, ucta=0.0, basta=0.0):
    M, s = sik(np.asarray(P, float), ad); T = np.gradient(M, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.zeros_like(M); v = np.cross(T[0], [0.3, 0.5, 0.8]); N[0] = v / np.linalg.norm(v)
    for i in range(1, len(M)): v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / np.linalg.norm(v)
    B = np.cross(T, N); a = np.linspace(0, 2 * np.pi, cevre + 1); v = np.arange(cevre + 1) / cevre * 0.5; u = s / PAY + basta; ii = (u[:, None] % 1 * 511).astype(int); jj = np.broadcast_to((v[None] * 255).astype(int) % 128, (len(M), cevre + 1)); yr = ya * (0.56 + 0.44 * dik[jj, np.broadcast_to(ii, jj.shape)]); yr = yr * (1 - ucta * np.clip((s - s[-1] + 0.03) / 0.03, 0, 1))[:, None]
    X = M[:, None] + yr[..., None] * (N[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]); G = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); G[:, 0] = G[:, -1] = G[:, 0] + G[:, -1]; G *= np.sign(((X - M[:, None]) * G).sum(-1, keepdims=True) + 1e-15); G /= np.maximum(np.linalg.norm(G, axis=-1, keepdims=True), 1e-12)
    p, q, w, t = [], [], [], []; top = 0
    for i in range(len(M) - 1):  # each short piece has its own points, so that the scan can run on for ever
        u0 = np.floor(u[i] + 1e-9); uv = np.stack([np.stack([np.full(cevre + 1, u[k] - u0), v], 1) for k in (i, i + 1)]); uv[..., 0] = np.clip(uv[..., 0], 0, 1); p.append(X[i:i + 2].reshape(-1, 3)); q.append(G[i:i + 2].reshape(-1, 3)); w.append(uv.reshape(-1, 2)); k = np.arange(cevre); c = cevre + 1; t.append(np.concatenate([np.stack([k, k + 1, k + c + 1], 1), np.stack([k, k + c + 1, k + c], 1)]) + top); top += 2 * c
    return np.vstack(p), np.vstack(q), np.vstack(w), np.vstack(t)
yollar = []
for x0, yan in ((-0.655, 1), (0.215, 1)):
    K_ = kesit(x0); w = np.arctan2(K_[:, 1] - 0.18, K_[:, 0]); K_ = K_[np.argsort(w)]; w = np.sort(w); i0 = int(np.argmin(abs(w - 0.0))); K_ = np.roll(K_, -i0, axis=0); hep = np.vstack([K_] * TUR + [K_[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(hep, axis=0), axis=1))]; f = d / d[-1]
    # it creeps from one turn to the next only under the poles, where nobody sees it lie askew
    tur = np.floor(f * TUR - 1e-9).clip(0, TUR - 1); ic = f * TUR - tur; kay = tur + np.clip((ic - 0.70) / 0.12, 0, 1); x = x0 + (kay - TUR / 2) * YA * 1.93; yollar.append((np.c_[x, hep], YA, 0.0)); y_, z_ = K_[0]; h = z_ - 0.03
    a = np.linspace(0, 2 * np.pi * 3.2, 90); yari = (TUR / 2 + 0.55) * YA * 1.93; L = np.c_[x0 - 0.001 + yari * np.cos(a), y_ + 0.004 + np.where(np.sin(a) > 0, 1.75 * YA, 0.55 * YA) * np.sin(a), h + a / a[-1] * YA * 2 * 3.2 - 0.03]; yollar.append((L, YA * 0.95, 0.0))
    for uc, yon in ((L[-1], 1), (L[0], -1)):  # what was left over hangs down, and has come apart at its end
        bo = r.uniform(0.10, 0.17); s = np.linspace(0, 1, 14)[:, None]; e = uc + np.array([yon * 0.02, 0.016, 0]) * np.sin(s * 1.57) + np.array([yon * 0.012, 0.004, -bo]) * s ** 1.4; yollar.append((e, YA * 0.9, 0.35))
        for q in range(7):
            v = r.normal(0, 1, 3) * [0.014, 0.012, 0.006]; s2 = np.linspace(0, 1, 6)[:, None]; yollar.append((e[-1] - [0, 0, -0.012] + v * s2 ** 1.3 + np.array([0, 0, -r.uniform(0.025, 0.05)]) * s2, 0.0021, 0.8))
def serbest():
    """The four loose ropes: their middle lines are read off the old mesh, strand by strand."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components, dijkstra
    e = json.load(open(S + "/sapel/ip_eski.json")); ham = Path(S + "/sapel/paket/e_havada_ip.bin").read_bytes(); q = e["duzeyler"][0]; P = np.frombuffer(ham[:12 * q["nokta"]], np.uint16).reshape(-1, 6)[:, :3] / 65535 * np.array(e["boy"]) + np.array(e["kose"]); b = 12 * q["nokta"]; T = np.frombuffer(ham[b:b + q["ucgen"] * (6 if q["kisa"] else 12)], np.uint16 if q["kisa"] else np.uint32).reshape(-1, 3).astype(int)
    u, ay = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True); t = ay.ravel()[T]; V = u / 1e4; k = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0); g = coo_matrix((np.linalg.norm(V[k[:, 0]] - V[k[:, 1]], axis=1) + 1e-9, (k[:, 0], k[:, 1])), shape=(len(V),) * 2).tocsr(); _, et = connected_components(g, directed=False)
    D = json.load(open(S + "/sapel/ham/yer.json")); M = np.array(Y["havada_ip"][0]).reshape(3, 4)[:, 3]; dug = np.array([np.array(n[2]).reshape(3, 4)[:, 3] - M for i in range(1, 5) for n in D["nesne"] if n[0] == f"SAPEL_havada_ip_{i}"]); kim = {}
    for c in np.argsort(-np.bincount(et))[:12]:
        v = np.flatnonzero(et == c); i = int(np.linalg.norm(V[v][:, None] - dug[None], axis=2).min(0).argmin()); d = dijkstra(g, directed=False, indices=v[0])[v]; a = v[d.argmax()]; d = dijkstra(g, directed=False, indices=a)[v]; z = v[d.argmax()]
        if np.linalg.norm(V[a] - dug[i]) > np.linalg.norm(V[z] - dug[i]): a = z; d = dijkstra(g, directed=False, indices=a)[v]
        s = d / d.max(); w = np.exp(-((np.linspace(0, 1, 70)[:, None] - s[None]) / 0.012) ** 2) + 1e-12; kim.setdefault(i, []).append((w @ V[v]) / w.sum(1, keepdims=True))
    from scipy.ndimage import gaussian_filter1d
    return dug, {i: gaussian_filter1d(np.mean(k, axis=0), 1.0, axis=0, mode="nearest") for i, k in kim.items()}
def hepsi(ad, cevre, ince):
    P, Q, U, T, top = [], [], [], [], 0
    for y, ya, uc in yollar:
        if ya < 0.004 and not ince: continue
        p, q, u, t = boru(y, ad * (1 if ya > 0.004 else 1.5), cevre if ya > 0.004 else 4, ya, uc, r.uniform()); P.append(p); Q.append(q); U.append(u); T.append(t + top); top += len(p)
    return np.vstack(P), np.vstack(Q), np.vstack(U), np.vstack(T)
H.paketle("tabut_bag", [hepsi(0.007, 15, True), hepsi(0.02, 8, True), hepsi(0.05, 5, False)], [0, 0.003, 0.008])
c = np.asarray(Image.open(K + "Color.jpg").convert("RGB").resize((1024, 512), Image.LANCZOS)).astype(np.float32) / 255; c = c ** 2.2; l = c.mean(-1, keepdims=True); l /= np.median(l); hemp = np.array([0.150, 0.123, 0.091]) * np.clip(l, 0.05, 2.2) ** 1.15; hemp *= 0.35 + 0.65 * np.clip(np.asarray(Image.open(K + "Displacement.jpg").convert("L").resize((1024, 512))).astype(np.float32)[..., None] / hi_, 0, 1) ** 1.6
Image.fromarray((np.clip(hemp, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)).resize((1024, 1024), Image.BICUBIC).save(O / "e_tabut_bag_renk.jpg", quality=94, subsampling=0)
Image.new("RGB", (64, 64), (235, 225, 0)).save(O / "e_tabut_bag_mat.jpg"); Image.new("RGB", (64, 64), (128, 128, 255)).save(O / "e_tabut_bag_bicim.jpg"); 
dug, orta = serbest(); print("SERBEST", {i: round(float(np.linalg.norm(np.diff(m, axis=0), axis=1).sum()), 2) for i, m in orta.items()}); iplik = []
for i, m in sorted(orta.items()):
    # the beginning is laid round the pole anew: three turns that touch it, then the free part
    ex = np.array([-0.97, 0.24, 0.02]); ex /= np.linalg.norm(ex); ez = np.array([0, 0, 1.0]); ez -= ex * (ez @ ex); ez /= np.linalg.norm(ez); ey = np.cross(ez, ex); mer = dug[i] + ez * 0.032; Rr = 0.030 + 0.0098; q = m - mer; uz = np.hypot(q @ ey, q @ ez); k0 = int(np.flatnonzero(uz < Rr + 0.012).max()) + 3; f = m[k0:]; g = f[0] - mer; a1 = math.atan2(g @ ez, g @ ey); x1 = float(g @ ex); t1 = f[1] - f[0]; yon_ = 1.0 if (t1 @ (-ey * math.sin(a1) + ez * math.cos(a1))) >= 0 else -1.0; w = np.linspace(-3 * 2 * math.pi, -0.5, 90); h = np.stack([mer + ex * (x1 + 0.0205 * a / (2 * math.pi)) + ey * Rr * math.cos(a1 + yon_ * a) + ez * Rr * math.sin(a1 + yon_ * a) for a in w]); m = np.vstack([h, f])
    from scipy.interpolate import CubicSpline
    u_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]; m = CubicSpline(u_, m)(np.linspace(0, u_[-1], 220))
    yollar = [(m, 0.0098, 0.35)]; son = m[-1]; yon = m[-1] - m[-9]; yon /= np.linalg.norm(yon)
    for q in range(16):
        v = r.normal(0, 1, 3); v -= yon * (v @ yon) * 0.6; s2 = np.linspace(0, 1, 7)[:, None]; yollar.append((son - yon * 0.03 + yon * s2 * r.uniform(0.05, 0.10) + v * 0.016 * s2 ** 1.6, r.uniform(0.0011, 0.0022), 0.85))
    iplik.append((i, yollar))
def dort(ad, cevre, ince):
    global yollar
    P, Q, U, T, W, top = [], [], [], [], [], 0
    for i, y in iplik:
        yollar = y; p, q, u, t = hepsi(ad, cevre, ince); P.append(p); Q.append(q); U.append(u); T.append(t + top); top += len(p); w = np.clip((np.linalg.norm(p - dug[i], axis=1) - 0.03) / 0.85, 0, 1.2); W.append(np.c_[w, np.full(len(p), i * 1.9 + 0.4), np.full(len(p), 1.0 if i % 2 else -1.0), np.zeros(len(p))])
    return (np.vstack(P), np.vstack(Q), np.vstack(U), np.vstack(T)), np.vstack(W)
d = [dort(0.007, 15, True), dort(0.018, 8, True), dort(0.045, 5, False)]; H.paketle("havada_ip", [q[0] for q in d], [0, 0.003, 0.008]); np.vstack([q[1] for q in d]).astype(np.float32).tofile(O / "e_havada_ip_orta.bin")
import shutil
for q in ("renk", "mat", "bicim"): shutil.copyfile(O / f"e_tabut_bag_{q}.jpg", O / f"e_havada_ip_{q}.jpg")
def yerdeki(k):
    """The rope left on stone k: its strands' middle lines, three by three, drawn anew as rope with a frayed end."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components, dijkstra
    ad = f"ipler_{k}"; ham = json.load(open(S + "/sapel/ipler_eski.json"))[ad]; h = Path(S + f"/sapel/paket/e_{ad}.bin").read_bytes(); q = ham["duzeyler"][0]; P = np.frombuffer(h[:12 * q["nokta"]], np.uint16).reshape(-1, 6)[:, :3] / 65535 * np.array(ham["boy"]) + np.array(ham["kose"]); b = 12 * q["nokta"]; T = np.frombuffer(h[b:b + q["ucgen"] * (6 if q["kisa"] else 12)], np.uint16 if q["kisa"] else np.uint32).reshape(-1, 3).astype(int)
    u, ay = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True); t = ay.ravel()[T]; V = u / 1e4; e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0); g = coo_matrix((np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 1e-9, (e[:, 0], e[:, 1])), shape=(len(V),) * 2).tocsr(); _, et = connected_components(g, directed=False); boy = np.bincount(et); cizgi = []
    for c in np.flatnonzero(boy > 60):
        v = np.flatnonzero(et == c); d = dijkstra(g, directed=False, indices=v[0])[v]; a = v[d.argmax()]; d = dijkstra(g, directed=False, indices=a)[v]
        if d.max() < 0.12: continue
        s = d / d.max(); w = np.exp(-((np.linspace(0, 1, 80)[:, None] - s[None]) / 0.010) ** 2) + 1e-12; cizgi.append((w @ V[v]) / w.sum(1, keepdims=True))
    kalan, ipler = list(range(len(cizgi))), []
    while kalan:
        a = cizgi[kalan.pop(0)]; es = [a]
        for j in kalan[:]:
            m = cizgi[j]; m = m[::-1] if np.linalg.norm(m[0] - a[0]) > np.linalg.norm(m[-1] - a[0]) else m
            if np.linalg.norm(m - a, axis=1).mean() < 0.03: es.append(m); kalan.remove(j)
        ipler.append(gaussian_filter1d(np.mean(es, axis=0), 1.0, axis=0, mode="nearest")); print("yerdeki", k, "iplik", len(es), "boy", round(float(np.linalg.norm(np.diff(ipler[-1], axis=0), axis=1).sum()), 2), "z", ipler[-1][[0, -1], 2].round(2))
    y = []
    for m in ipler:
        y.append((m, 0.0105, 0.3))
        for son, yon in ((m[-1], m[-1] - m[-4]), (m[0], m[0] - m[3])):
            yon = yon / np.linalg.norm(yon)
            for q in range(12): v = r.normal(0, 1, 3); v -= yon * (v @ yon) * 0.6; s2 = np.linspace(0, 1, 6)[:, None]; y.append((son - yon * 0.02 + yon * s2 * r.uniform(0.03, 0.07) + v * 0.010 * s2 ** 1.6 - np.array([0, 0, 0.02]) * s2 ** 2, r.uniform(0.0011, 0.0020), 0.85))
    return y
for k in (7,):
    yollar = yerdeki(k); H.paketle(f"ipler_{k}", [hepsi(0.007, 15, True), hepsi(0.02, 8, True), hepsi(0.05, 5, False)], [0, 0.003, 0.008])
    for q in ("renk", "mat", "bicim"): shutil.copyfile(O / f"e_tabut_bag_{q}.jpg", O / f"e_ipler_{k}_{q}.jpg")
print("BAG", len(iplik), "serbest ip")
