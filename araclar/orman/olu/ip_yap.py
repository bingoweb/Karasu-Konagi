"""ip_yap.py: the rope that ties the neck of the one who stands close, over cloth and hair: two photographed ropes with their knots and frayed ends, cut free of their green ground, drawn straight, laid round her neck as a taut rope lies: it spans the hollows and rests on what stands out. Can be run again (after sac_yap.py)."""
import os
import json, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter1d, median_filter
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agac_ham as H  # noqa: E402
from boyun_kilif import AX, AY, DZ, G, NT, ZA, disari  # noqa: E402
OUT, N = S + "/canli/public/yol/", 2048; H.OUT = OUT
ham = np.asarray(Image.open(K + "/resim_uretim/halatlar.png").convert("RGB")).astype(np.float32) / 255; F = ham.shape[1] / 1400
A, B, J = np.zeros((N, N, 4), np.float32), np.zeros((N // 2, N // 2, 4), np.float32), []; dik = np.zeros((N, N, 2), np.float32); y = 8; YARI = 72
for y0, y1 in ((536, 610), (626, 692)):
    x0, x1 = int(152 * F), int(1252 * F); p = ham[int(y0 * F) : int(y1 * F), x0:x1]; r, g, b = p[..., 0], p[..., 1], p[..., 2]; al = np.clip(1 - (g - np.maximum(r, b) - 0.02) / 0.20, 0, 1)
    c = p.copy(); c[..., 1] = np.minimum(g, r * 0.86); dol = al > 0.5; h, w = al.shape; satir = np.arange(h)[:, None]
    boy = np.zeros((h, w), int)  # the rope itself is the longest unbroken run of each column
    for i in range(h): boy[i] = np.where(dol[i], (boy[i - 1] if i else 0) + 1, 0)
    alt = boy.argmax(0); orta = alt - boy.max(0) / 2; orta = np.where(boy.max(0) > 8, orta, np.nan); s = np.arange(w); k = ~np.isnan(orta); orta = gaussian_filter1d(median_filter(np.interp(s, s[k], orta[k]), 181), 40)
    en = N - 16; X = np.linspace(0, w - 1, en); V = np.arange(-YARI, YARI) * (w / en); yy, xx = V[:, None] + orta[np.round(X).astype(int)][None], np.broadcast_to(X, (len(V), en))
    a2 = map_coordinates(al, [yy, xx], order=1, cval=0); c2 = np.dstack([map_coordinates(c[..., q], [yy, xx], order=1, mode="nearest") for q in range(3)]); A[y : y + 2 * YARI, 8 : 8 + en, :3], A[y : y + 2 * YARI, 8 : 8 + en, 3] = c2**2.2, a2
    L = gaussian_filter(np.where(a2 > 0.5, c2.mean(2), np.median(c2[a2 > 0.5])), 0.8); L -= gaussian_filter(L, 9); gy, gx = np.gradient(L); dik[y : y + 2 * YARI, 8 : 8 + en] = np.dstack([-gx, -gy]) * 5
    J.append({"y": y, "en": en, "ic": distance_transform_edt(a2 > 0.5)}); print("HALAT", y0, "kalinlik px", 2 * np.median(J[-1]["ic"].max(0)).round(1), "dugum", [int(q) for q in np.flatnonzero(J[-1]["ic"].max(0) > 1.6 * np.median(J[-1]["ic"].max(0)))[[0, -1]]]); y += 2 * YARI + 16
i = distance_transform_edt(A[..., 3] < 0.4, return_distances=False, return_indices=True); A[..., :3] = np.clip(A[..., :3][tuple(i)], 0, 1) ** (1 / 2.2); B[..., :2], B[..., 2], B[..., 3] = np.clip(dik.reshape(N // 2, 2, N // 2, 2, 2).mean((1, 3)), -0.8, 0.8) * 0.5 + 0.5, 0.72, 1
for son, q in (("", A), ("_b", B)): (np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(OUT + f"dal_oluip{son}.bin")
iz = lambda z: int(round((z - ZA) / DZ)); hal = G[:, iz(1.496) : iz(1.510)].mean(1); hal = np.tile(hal, 3); hal = 0.0625 + 0.06 * (gaussian_filter1d(maximum_filter1d(hal, 7), 7)[NT : 2 * NT] - 0.080) + 0.0042 * np.exp(-(((np.arange(NT) - 68) / 42.0) ** 4))  # drawn tight: it sinks into the cloth, and lies over the hair
pp, nn, uu, tt, n0 = [], [], [], [], 0
#            where it begins (degrees), how far it runs, height, how much it slants (m), how far out
for j, (bas, don, zc, eg, dis_) in zip(J, ((-196, 372, 1.499, 0.005, 0.0), (-150, 366, 1.504, -0.005, 0.0030)), strict=True):
    nu, vs = 330, np.array([-1, -0.72, -0.5, -0.34, -0.24, -0.17, -0.11, -0.05, 0.0, 0.05, 0.11, 0.17, 0.24, 0.34, 0.5, 0.72, 1.0]); us = np.linspace(0, 1, nu + 1); v, u = np.meshgrid(vs, us, indexing="ij"); a = np.radians(bas + don * u)
    olcek = np.radians(don) * float(hal.mean()) / j["en"]; dz = -v * YARI * olcek; z = zc + eg * np.sin(a - 0.6) + 0.0012 * np.sin(5 * a) + dz; ic = map_coordinates(j["ic"], [(v + 1) * YARI, u * (j["en"] - 1)], order=1, mode="nearest"); kal = 0.0052 * np.sqrt(np.clip(ic / 13.0, 0, 2.6))
    ip = np.interp(np.degrees(a) % 360, np.arange(-1, 361), np.r_[hal[-1], hal, hal[0]]); uc = np.clip((np.abs(dz) - 0.007) / 0.008, 0, 1); R = (ip * (1 - uc) + np.minimum(disari(a, np.minimum(z, 1.526)) + 0.006, ip + 0.013) * uc) + dis_ + kal; P = np.dstack([AX + R * np.cos(a), AY + R * np.sin(a), z])
    dn = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); dn /= np.maximum(np.linalg.norm(dn, axis=2, keepdims=True), 1e-9); d = np.dstack([np.cos(a), np.sin(a), 0 * a]); dn *= np.where((dn * d).sum(2, keepdims=True) < 0, -1, 1)
    U = np.dstack([(8 + u * j["en"]) / N, (j["y"] + (v + 1) * YARI) / N]); m = len(vs); k = np.arange(m * (nu + 1)).reshape(m, nu + 1) + n0; T = np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3)
    q = P.reshape(-1, 3)[T[1000] - n0]; T = T if (np.cross(q[1] - q[0], q[2] - q[0]) * dn.reshape(-1, 3)[T[1000][0] - n0]).sum() > 0 else T[:, ::-1]; n0 += k.size; pp.append(P.reshape(-1, 3)); nn.append(dn.reshape(-1, 3)); uu.append(U.reshape(-1, 2)); tt.append(T); print("IP", "kalinlik mm", round(2 * 13 * olcek * 1000, 1), "cevre m", round(float(hal.mean() * 2 * np.pi), 3))
D = tuple(np.concatenate(q) for q in (pp, nn, uu, tt)); H.paketle("olu_ip", [D], [0.0]); Y = json.load(open(OUT + "yerler.json")); Y["olu_ip"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, -50]]; json.dump(Y, open(OUT + "yerler.json", "w"))
Image.fromarray(((A[:340, :, :3] * A[:340, :, 3:] + 0.2 * (1 - A[:340, :, 3:])) * 255).astype(np.uint8)).save(S + "/ky/oluip.png"); print("IP bitti", D[0].min(0).round(3), D[0].max(0).round(3))
