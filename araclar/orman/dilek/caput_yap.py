"""caput_yap.py [resim|orgu]: the wish tree's rags out of photographs of torn cloth: every strip cut free of its green ground, all of them on one sheet; each a thin curved strip of net that carries its picture, hung where the old ones hung."""
import os
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label

S = os.environ["KARASU_CALISMA"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agac_ham as H  # noqa: E402

OUT, D, N = S + "/canli/public/yol/", S + "/orman/dilek/", 2048
METRE = 1.12  # so long is the longest strip


# forty years of rain have left little of their dyes: most were white, some indigo, madder, green, ochre, some black
SOLUK = [((0.88, 0.86, 0.80), 0.44), ((0.34, 0.44, 0.58), 0.16), ((0.42, 0.21, 0.19), 0.13), ((0.38, 0.48, 0.36), 0.07), ((0.56, 0.50, 0.40), 0.09), ((0.20, 0.18, 0.17), 0.11)]


def kes():
    ham = np.asarray(Image.open(S + "/higgs/c/caput_yesil.png").convert("RGB")).astype(np.float32) / 255
    r, g, b = ham[..., 0], ham[..., 1], ham[..., 2]
    fark = g - np.maximum(r, b)
    al = 1 - np.clip((fark - 0.10) / 0.30, 0, 1)
    renk = ham.copy()
    renk[..., 1] = np.minimum(g, (r * 0.55 + b * 0.45) * 1.03)  # what green light the threads caught is taken back
    h, w = al.shape
    print("KES", ham.shape, "dolu", round(float((al > 0.5).mean()), 3), "zemin", np.median(ham[al < 0.01], axis=0).round(2))
    # the cord runs across the top: its row is the one that is full from edge to edge
    dolu = (al[: h // 6] > 0.5).mean(1)
    ip = np.flatnonzero(dolu > 0.93 * dolu.max())
    y0, y1 = int(ip.min()) - 4, int(ip.max()) + 5
    print("KES ip satirlari", y0, y1, round(float(dolu.max()), 2))
    asagi = al.copy()
    asagi[:y1 + 6] = 0
    sutun = binary_dilation((asagi > 0.3).sum(0) > 3, iterations=max(2, w // 900))
    et, n = label(sutun)
    parca = []
    for i in range(1, n + 1):
        x = np.flatnonzero(et == i)
        x0, x1 = int(x.min()), int(x.max()) + 1
        if x1 - x0 < w // 90 or (asagi[:, x0:x1] > 0.5).sum() < 0.0015 * h * w:
            continue
        a = al[:, x0:x1].copy()
        # its knot: what stands over and under the cord; beyond it the cord is cut off
        ust = (a[max(y0 - h // 60, 0):y0] > 0.5).sum(0) + (a[y1:y1 + h // 60] > 0.5).sum(0)
        k = np.flatnonzero(ust > 2)
        k0, k1 = int(k.min()), int(k.max())
        a[y0 - 2:y1 + 3, :max(k0, 0)] = 0
        a[y0 - 2:y1 + 3, k1:] = 0
        y = np.flatnonzero((a > 0.3).sum(1) > 0)
        yy0, yy1 = int(y.min()), int(y.max()) + 1
        parca.append((renk[yy0:yy1, x0:x1], a[yy0:yy1], (y0 + y1) / 2 - yy0, (k0 + k1) / 2))
    print("KES parca", [(p[1].shape[1], p[1].shape[0]) for p in parca])
    return parca


def resim():
    parca = kes()
    pay = 10
    en = sum(p[1].shape[1] for p in parca)
    ol = min((N - pay * (len(parca) + 1)) / en, (N - 2 * pay) / max(p[1].shape[0] for p in parca))
    A, B, x = np.zeros((N, N, 4), np.float32), np.zeros((N // 2, N // 2, 4), np.float32), pay
    dik = np.zeros((N, N, 2), np.float32)
    J = []
    for c, a, dy, dx in parca:
        w, h = int(a.shape[1] * ol), int(a.shape[0] * ol)
        lin = np.dstack([c**2.2 * np.maximum(a, 1e-4)[..., None], a])
        kk = np.dstack([np.asarray(Image.fromarray(lin[..., q]).resize((w, h), Image.BOX if ol <= 0.5 else Image.LANCZOS)) for q in range(4)])
        a2 = np.clip(kk[..., 3], 0, 1)
        c2 = np.clip(kk[..., :3] / np.maximum(kk[..., 3:], 1e-3), 0, 1)
        A[pay:pay + h, x:x + w, :3], A[pay:pay + h, x:x + w, 3] = c2, a2
        L = np.where(a2 > 0.4, c2 @ np.array([0.3, 0.59, 0.11], np.float32), np.nan)
        L = np.where(np.isnan(L), np.nanmedian(L), L)**(1 / 2.2)
        yuk = gaussian_filter(L, 0.8) - gaussian_filter(L, 14)  # the hollows of the weave and of the folds are the darker
        gy, gx = np.gradient(yuk)
        dik[pay:pay + h, x:x + w] = np.dstack([-gx, -gy]) * 5.0
        J.append({"u": [x / N, (x + w) / N], "v": [pay / N, (pay + h) / N], "en": w, "boy": h, "kok": [dx * ol / w, dy * ol / h]})
        x += w + pay
    bos = A[..., 3] < 0.3
    i = distance_transform_edt(bos, return_distances=False, return_indices=True)
    A[..., :3] = A[..., :3][tuple(i)]**(1 / 2.2)
    k = dik.reshape(N // 2, 2, N // 2, 2, 2).mean((1, 3))
    B[..., :2], B[..., 2], B[..., 3] = np.clip(k, -0.8, 0.8) * 0.5 + 0.5, 0.92, 1
    for son, X in (("", A), ("_b", B)):
        (np.clip(X, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(OUT + f"dal_caput{son}.bin")
    Image.fromarray((np.clip(A[..., :3] * A[..., 3:] + 0.25 * (1 - A[..., 3:]), 0, 1) * 255).astype(np.uint8)).save(D + "caput_levha.png")
    json.dump(J, open(D + "caput.json", "w"))
    print("CAPUT levha", len(J), "olcek", round(ol, 3), "doluluk", round(float((A[..., 3] > 0.5).mean()), 2))


def serit(j, rng, nu, nv, sekil):
    """A strip of net: hung by its knot at the origin, twisted along its length, folded across it."""
    en, boy = j["en"] / N * METRE * 1.02, j["boy"] / N * METRE * 1.02
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="xy")
    s, faz, faz2, sallan, tip = sekil
    acil = np.clip((v - j["kok"][1]) / 0.22, 0, 1)
    acil = acil * acil * (3 - 2 * acil)
    a = (u - j["kok"][0]) * en
    t = (u - 0.5) * 2
    kat = 0.20 * (t * t - 0.33) if tip else 0.13 * np.sin(np.pi * (2.2 * u + faz + 0.8 * v))
    c = en * acil * (kat + 0.05 * np.sin(6.3 * (0.9 * u + 1.3 * v + faz2)))
    th = s * np.maximum(v - j["kok"][1], 0)**1.2 + 0.35 * np.sin(5 * v + faz2) * acil
    x, y = a * np.cos(th) - c * np.sin(th), a * np.sin(th) + c * np.cos(th)
    z = -(v - j["kok"][1]) * boy
    x = x + sallan * 0.03 * np.sin(4.2 * v + faz) * acil * boy
    P = np.dstack([x, y, z])
    dn = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    dn /= np.maximum(np.linalg.norm(dn, axis=2, keepdims=True), 1e-9)
    U = np.dstack([j["u"][0] + u * (j["u"][1] - j["u"][0]), j["v"][0] + v * (j["v"][1] - j["v"][0])])
    k = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1)
    T = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[:-1, :-1], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 2, 3)
    return P.reshape(-1, 3), dn.reshape(-1, 3), U.reshape(-1, 2), T, boy


def orgu():
    J, K = json.load(open(D + "caput.json")), np.array(json.load(open(D + "konum.json"))["yer"]).reshape(3, 4)
    d = json.load(open(D + "yer.json"))
    al = np.fromfile(OUT + "dal_caput.bin", np.uint8).reshape(N, N, 4)[..., 3]
    ozet = np.pad(np.cumsum(np.cumsum(al > 60, 0, dtype=np.int64), 1), ((1, 0), (1, 0)))
    rng = np.random.default_rng(1986)
    boylar = np.array([j["boy"] / N * METRE for j in J])
    asilan = []
    for ad, hepsi in d["yer"].items():
        if not ad.startswith("DILEK_caput"):
            continue
        uzun = -np.fromfile(D + "pis/dilek_bez/nokta.ham", np.float32).reshape(-1, 3)[KIM == d["sira"][ad][1], 2].min()
        for m_, _r, _ in hepsi:
            renk = np.array(SOLUK[rng.choice(len(SOLUK), p=[p for _, p in SOLUK])][0]) * rng.uniform(0.7, 1.1)
            m = np.array(m_).reshape(3, 4)
            m = np.column_stack([K[:, :3] @ m[:, :3], K[:, :3] @ m[:, 3] + K[:, 3]])
            boy = np.linalg.norm(m[:, 0])
            fark = np.abs(np.log(boylar / (uzun * boy))) + rng.uniform(0, 0.9, len(J))
            i = int(np.argmin(fark))
            asilan.append((i, m[:, 3], rng.uniform(0, 6.283), float(np.clip(uzun * boy / boylar[i], 0.62, 1.25)) * min(1, 0.17 / (J[i]["en"] / N * METRE)), renk))
            if rng.random() < 0.55:  # the other end of the same rag, the shorter
                q = int(np.argmin(np.abs(np.log(boylar / (uzun * boy * 0.6))) + rng.uniform(0, 0.9, len(J))))
                asilan.append((q, m[:, 3], rng.uniform(0, 6.283), float(np.clip(uzun * boy * 0.62 / boylar[q], 0.5, 0.95)), renk))
    # tied round the end of a bough that breaks off over the road: a handful of long ones (UCTA = the place in the shore's frame, length in metres, turn, dye)
    UCTA = [((-3.815, 51.83, 4.985), 0.62, 0.4, (0.80, 0.78, 0.72)), ((-3.83, 51.84, 4.975), 0.44, 2.3, (0.62, 0.30, 0.24)), ((-3.81, 51.84, 4.99), 0.50, 4.0, (0.55, 0.58, 0.62))]
    for yer, uz, don, renk in UCTA:
        i = int(np.argmin(np.abs(np.log(boylar / uz))))
        asilan.append((i, np.array(yer), don, float(np.clip(uz / boylar[i], 0.62, 1.25)), np.array(renk)))
    sekiller = [(rng.choice([-1, 1]) * rng.uniform(0.5, 2.4), rng.uniform(0, 2), rng.uniform(0, 1), rng.uniform(-1, 1), rng.random() < 0.5) for _ in asilan]
    duzeyler, ortalar = [], []
    for nu, nv in ((6, 22), (4, 11), (2, 6), (1, 3)):
        P, Q, U, T, O, n = [], [], [], [], [], 0
        for (i, kok, don, ol, renk), sekil in zip(asilan, sekiller, strict=True):
            p, q, u, t, _ = serit(J[i], rng, nu, nv, sekil)
            # cells in which nothing of the cloth lies are not drawn
            a, b = u[t[:, 0, 0]] * N, u[t[:, 0, 2]] * N
            x0, y0, x1, y1 = (np.clip(np.round(z), 0, N).astype(int) for z in (a[:, 0] - 2, a[:, 1] - 2, b[:, 0] + 2, b[:, 1] + 2))
            t = t[ozet[y1, x1] - ozet[y0, x1] - ozet[y1, x0] + ozet[y0, x0] > 0].reshape(-1, 3)
            c, s = np.cos(don), np.sin(don)
            R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            var = np.unique(t)
            geri = np.full(len(p), -1)
            geri[var] = np.arange(len(var))
            P.append(p[var] @ R.T * ol + kok)
            Q.append(q[var] @ R.T)
            U.append(u[var])
            T.append(geri[t] + n)
            w = sum(round(np.sqrt(min(c_, 1)) * 255) * 256**k for k, c_ in enumerate(renk))
            O.append(np.tile(np.array([*kok, w], np.float32), (len(var), 1)))
            n += len(var)
        duzeyler.append((np.vstack(P), np.vstack(Q), np.vstack(U), np.vstack(T)))
        ortalar.append(np.vstack(O))
    H.paketle("dilek_caput", duzeyler, [0.0, 0.0011, 0.0035, 0.009])
    np.vstack(ortalar).astype(np.float32).tofile(OUT + "e_dilek_caput_orta.bin")
    Y = json.load(open(OUT + "yerler.json"))
    Y["dilek_caput"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]
    json.dump(Y, open(OUT + "yerler.json", "w"))
    print("CAPUT asildi", len(asilan), "serit; uzunluk", np.percentile([boylar[a[0]] * a[3] for a in asilan], [5, 50, 95]).round(2))


p_ = np.fromfile(D + "pis/dilek_bez/nokta.ham", np.float32).reshape(-1, 3)
KIM = np.round(p_[:, 0]).astype(int)
for is_ in sys.argv[1:] or ("resim", "orgu"):
    {"resim": resim, "orgu": orgu}[is_]()
