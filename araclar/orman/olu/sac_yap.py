"""sac_yap.py: the wet hair of the one who stands close, out of photographs of wet hair: it comes out from under the rope and hangs down back and left shoulder in separate wet locks. Each lock is the lower, parted end of a photographed hank on a curved strip that follows the cloth she really wears. Can be run again."""
import os
import json, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, label
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agac_ham as H  # noqa: E402
from boyun_kilif import AX, AY, ZU, disari  # noqa: E402
OUT, N = S + "/canli/public/yol/", 2048; H.OUT = OUT


def levha():
    ham = np.asarray(Image.open(K + "/resim_uretim/sac_tutamlari_a.png").convert("RGB")).astype(np.float32) / 255; r, g, b = ham[..., 0], ham[..., 1], ham[..., 2]
    al = np.clip(1 - (g - np.maximum(r, b) - 0.03) / 0.24, 0, 1); parlak_ = np.minimum(g, np.maximum(r, b)) * 0.5 + np.maximum(r, b) * 0.5; renk = np.dstack([parlak_ * 1.03, parlak_ * 0.98, parlak_ * 0.97])
    et, n = label(gaussian_filter((al > 0.4).any(0) * 0 + (al > 0.4)[:300].mean(0), 6) > 0.25); sinir = [(int(q.min()), int(q.max())) for q in (np.flatnonzero(et == i) for i in range(1, n + 1)) if len(q) > 60]; print("TUTAM", n, sinir)
    orta = [(a + c) / 2 for a, c in sinir]; ara = [orta[0] - (orta[1] - orta[0]) / 2] + [(a + c) / 2 for a, c in zip(orta, orta[1:])] + [orta[-1] + (orta[-1] - orta[-2]) / 2]
    A, B, dik, x, J = np.zeros((N, N, 4), np.float32), np.zeros((N // 2, N // 2, 4), np.float32), np.zeros((N, N, 2), np.float32), 8, []
    for (s0, s1), x0, x1 in zip(sinir, ara, ara[1:]):
        x0, x1 = int(max(x0, s0 - 45)), int(min(x1, s1 + 45)); a = al[:, x0:x1]; y1 = int(np.flatnonzero((a > 0.5).sum(1) > 1).max()) + 6; a, c = a[:y1], renk[:y1, x0:x1]; h, w = a.shape
        A[8:8 + h, x:x + w, :3], A[8:8 + h, x:x + w, 3] = c ** 2.2, a; L = np.where(a > 0.5, c.mean(2), np.nan); L = np.where(np.isnan(L), np.nanmedian(L), L); yuk = gaussian_filter(L, 0.7) - gaussian_filter(L, (6, 9)); gy, gx = np.gradient(yuk)
        dik[8:8 + h, x:x + w] = np.dstack([-gx, -gy * 0.3]) * 9; J.append({"u0": x / N, "u1": (x + w) / N, "v0": 8 / N, "v1": (8 + h) / N, "dip": (s0 - x0) / w, "tepe": (s1 - x0) / w}); x += w + 8
    i = distance_transform_edt(A[..., 3] < 0.4, return_distances=False, return_indices=True); parlak = A[..., :3][A[..., 3] > 0.8]; print("SAC rengi", parlak.mean(0).round(4), "genislik", x)
    A[..., :3] = np.clip(A[..., :3][tuple(i)], 0, 1) ** (1 / 2.2); k = dik.reshape(N // 2, 2, N // 2, 2, 2).mean((1, 3)); B[..., :2], B[..., 2], B[..., 3] = np.clip(k, -0.8, 0.8) * 0.5 + 0.5, 0.25, 1
    for son, X in (("", A), ("_b", B)): (np.clip(X, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(OUT + f"dal_olusac{son}.bin")
    return J


J = levha()
rng = np.random.default_rng(1986); pp, nn, uu, tt, n0 = [], [], [], [], 0
#  angle at the cord, angle of its end (degrees; 0 = her left, 90 = straight behind), width of the photograph's hank there (m), length (m), where in the photograph it begins, layer
TUTAM = [(88, 90, 0.026, 0.43, 0.30, 0), (95, 93, 0.024, 0.37, 0.36, 0), (81, 86, 0.022, 0.40, 0.38, 0), (102, 97, 0.020, 0.31, 0.46, 0), (75, 82, 0.018, 0.33, 0.44, 0),
         (91, 88, 0.022, 0.34, 0.44, 1), (85, 91, 0.018, 0.46, 0.42, 1), (98, 94, 0.016, 0.41, 0.48, 1), (108, 104, 0.013, 0.24, 0.62, 0), (69, 74, 0.012, 0.26, 0.60, 0),
         (89, 92, 0.016, 0.28, 0.54, 2), (93, 89, 0.014, 0.38, 0.52, 2), (79, 80, 0.010, 0.47, 0.56, 1), (104, 109, 0.007, 0.36, 0.66, 0), (72, 66, 0.006, 0.31, 0.68, 0), (96, 99, 0.008, 0.50, 0.60, 1)]
for q, (a0, a1, en, boy, v0, kat) in enumerate(TUTAM):
    j = J[(q * 5 + 1) % len(J)]; nu, nv = 8, 44; faz = rng.uniform(0, 6.28, 4); us, vs = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); u, v = np.meshgrid(us, vs); d = v * (boy + 0.030); z = 1.508 - d
    ac = np.clip(d / 0.13, 0, 1); ac = ac * ac * (3 - 2 * ac); pay = 1.0 / (j["tepe"] - j["dip"]); dar = rng.uniform(0.20, 0.42); g = en * pay * (dar + (1 - dar) * ac) * (1 + 0.10 * np.sin(6 * v + faz[0]))  # the cord draws it together
    orta = np.radians(a0 + (a1 - a0) * v**1.2); x_ = (u - (j["dip"] + j["tepe"]) / 2) * g + (0.008 * np.sin(5.5 * v + faz[1]) + 0.004 * np.sin(13 * v + faz[2])) * ac
    R0 = disari(orta, z); a = orta - x_ / np.maximum(R0, 0.05); ice = np.clip((z - 1.519) / 0.012, 0, 1); ipte = 1 - 0.8 * np.exp(-(((z - 1.503) / 0.010) ** 2)); tepe = np.clip(1 - ((u - 0.5) * 2) ** 2, 0, 1)
    R = disari(a, z) + 0.0012 + ipte * (0.0004 + 0.0026 * kat + 0.004 * rng.uniform(0, 1) * (1 - ac) + 0.0085 * tepe * (0.4 + 0.6 * ac) * (1 - 0.6 * v)) - 0.018 * ice * ice; P = np.dstack([AX + R * np.cos(a), AY + R * np.sin(a), z])
    dn = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); dn /= np.maximum(np.linalg.norm(dn, axis=2, keepdims=True), 1e-9); dis = np.dstack([np.cos(a), np.sin(a), 0 * a]); dn *= np.where((dn * dis).sum(2, keepdims=True) < 0, -1, 1)
    ayna = -1 if q % 2 else 1; uf = u if ayna > 0 else 1 - u; U = np.dstack([j["u0"] + uf * (j["u1"] - j["u0"]), j["v0"] + (v0 + (1 - v0) * v) * (j["v1"] - j["v0"])]); k = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1) + n0
    T = np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3); c = P.reshape(-1, 3)[T[len(T) // 2] - n0]; T = T if (np.cross(c[1] - c[0], c[2] - c[0]) * dn.reshape(-1, 3)[T[len(T) // 2][0] - n0]).sum() > 0 else T[:, ::-1]
    n0 += k.size; pp.append(P.reshape(-1, 3)); nn.append(dn.reshape(-1, 3)); uu.append(U.reshape(-1, 2)); tt.append(T)
D = tuple(np.concatenate(q) for q in (pp, nn, uu, tt)); H.paketle("olu_sac", [D], [0.0]); Y = json.load(open(OUT + "yerler.json")); Y["olu_sac"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, -50]]; json.dump(Y, open(OUT + "yerler.json", "w"))
r = np.hypot(D[0][:, 0] - AX, D[0][:, 1] - AY); a = np.arctan2(D[0][:, 1] - AY, D[0][:, 0] - AX); fark = (r - disari(a, D[0][:, 2])) * 1000; k = D[0][:, 2] < 1.515
print("SAC", len(TUTAM), "tutam, kutu", D[0].min(0).round(3), D[0].max(0).round(3), "| kumastan uzaklik mm %1/50/99", np.percentile(fark[k], [1, 50, 99]).round(1))
