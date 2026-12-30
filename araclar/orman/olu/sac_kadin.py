"""sac_kadin.py: the long wet hair of the one who comes after him. Photographed wet hanks (the sheet of sac_yap.py) fall from the crown of her covered head over face, shoulders and back; each follows the cloth where it touches and hangs freely where the cloth goes in. Kind kadin_sac, in the body frame of olu_kadin. Can be run again."""
import os
import json, sys
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
S = os.environ["KARASU_CALISMA"]; kod = open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/olu/sac_yap.py", encoding="utf-8").read(); exec(kod[: kod.index("J = levha()")].replace("from boyun_kilif import AX, AY, ZU, disari", "AX = AY = ZU = disari = None"))
J = levha(); E = json.load(open(OUT + "esya.json"))["olu_kadin"]; ham = open(OUT + "e_olu_kadin.bin", "rb").read(); d = E["duzeyler"][0]; q = np.frombuffer(ham, np.uint16, d["nokta"] * 6, d["yer"]).reshape(-1, 6); P0 = q[:, :3] / 65535 * np.array(E["boy"]) + np.array(E["kose"]); T0 = np.frombuffer(ham, np.uint16, d["ucgen"] * 3, d["yer"] + d["nokta"] * 12).reshape(-1, 3)
rng = np.random.default_rng(1986); A, B, C = (P0[T0[:, i]] for i in range(3)); al = np.linalg.norm(np.cross(B - A, C - A), axis=1); n = 1500000; i = rng.choice(len(T0), n, p=al / al.sum()); r1, r2 = np.sqrt(rng.random(n)), rng.random(n); N0 = A[i] * (1 - r1)[:, None] + B[i] * (r1 * (1 - r2))[:, None] + C[i] * (r1 * r2)[:, None]
TEPE = P0[:, 2].max(); bas = N0[N0[:, 2] > TEPE - 0.10]; AX, AY = (bas[:, 0].min() + bas[:, 0].max()) / 2, (bas[:, 1].min() + bas[:, 1].max()) / 2; print("tepe", TEPE.round(3), "eksen", round(AX, 3), round(AY, 3))
NA, DZ, NZ = 180, 0.005, int(np.ceil((TEPE - 0.55) / 0.005)) + 1; R = np.zeros((NZ, NA)); a = np.floor((np.arctan2(N0[:, 1] - AY, N0[:, 0] - AX) % (2 * np.pi)) / (2 * np.pi) * NA).astype(int) % NA; z = np.round((TEPE - N0[:, 2]) / DZ).astype(int); ok = z < NZ; np.maximum.at(R, (z[ok], a[ok]), np.hypot(N0[ok, 0] - AX, N0[ok, 1] - AY)); R = maximum_filter(R, (3, 3), mode=("nearest", "wrap")); R = gaussian_filter(R, (1.2, 1.2), mode=("nearest", "wrap"))
Z = R.copy()
for k in range(1, NZ): Z[k] = np.maximum(R[k], Z[k - 1] - 0.16 * DZ)  # where the cloth goes in the hair hangs on, drawn in a little by its own wetness
def yuzey(ac, zz):
    f = (ac % (2 * np.pi)) / (2 * np.pi) * NA - 0.5; i = np.floor(f).astype(int); w = f - i; g = np.clip((TEPE - zz) / DZ, 0, NZ - 1.001); j = np.floor(g).astype(int); h = g - j
    return (Z[j, i % NA] * (1 - w) + Z[j, (i + 1) % NA] * w) * (1 - h) + (Z[j + 1, i % NA] * (1 - w) + Z[j + 1, (i + 1) % NA] * w) * h
pp, nn, uu, tt, n0, son = [], [], [], [], 0, []
SAY, ARKADA = 64, 14  # round the head; and more down the middle of her back, where nothing but hair may show
for q in range(SAY + ARKADA):
    kat = q % 3; a0 = np.radians(q * 360 / SAY + rng.uniform(-4, 4) + 90 if q < SAY else 90 + (q - SAY - (ARKADA - 1) / 2) * 8 + rng.uniform(-2, 2)); arka = np.sin(a0); boy = rng.uniform(0.62, 0.86) + 0.16 * max(arka, 0) + (0.10 if rng.random() < 0.2 else 0); en = rng.uniform(0.022, 0.036) * (1.15 if arka > 0 else 0.9); j = J[(q * 5 + 1) % len(J)]; v0 = rng.uniform(0.02, 0.22)
    nu, nv = 6, 56; us, vs = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); faz = rng.uniform(0, 6.28, 4)
    # its way down: over the crown, then along the hanging outline; measured along itself, so that the photograph is not stretched
    zz = np.concatenate([[TEPE], TEPE - DZ * np.arange(1, NZ - 2)]); rr = yuzey(np.full(len(zz), a0), zz); rr[0] = 0.0; yol = np.r_[0, np.cumsum(np.hypot(np.diff(zz), np.diff(rr)))]; L = 0.012 + vs * boy; za = np.interp(L, yol, zz); ra = np.interp(L, yol, rr)
    acil = np.clip((L - 0.012) / 0.10, 0, 1); acil = acil * acil * (3 - 2 * acil); pay = 1.0 / (j["tepe"] - j["dip"]); g = en * pay * (0.30 + 0.70 * acil) * (1 + 0.10 * np.sin(7 * vs + faz[0])); sap = (0.012 * np.sin(4.5 * vs + faz[1]) + 0.005 * np.sin(12 * vs + faz[2])) * acil + rng.uniform(-0.05, 0.05) * vs**1.5
    u, g_ = np.meshgrid(us, g); x_ = (u - (j["dip"] + j["tepe"]) / 2) * g_ + sap[:, None]; rk = np.maximum(ra, 0.030)[:, None]; ac = a0 + x_ / rk; zk = np.repeat(za[:, None], nu + 1, 1); dal = np.clip(1 - ((u - 0.5) * 2) ** 2, 0, 1)
    r_ = np.where(zk > TEPE - 0.02, np.repeat(ra[:, None], nu + 1, 1), yuzey(ac, zk)) + 0.0035 + 0.0035 * kat + 0.007 * dal * (0.35 + 0.65 * acil[:, None]) + 0.006 * rng.uniform(0, 1) * vs[:, None]; zk = zk + (0.004 + 0.003 * kat) * (1 - acil[:, None]) + 0.014 * np.clip(1 - (r_ / 0.075) ** 2, 0, 1) * (zk > TEPE - 0.06); P = np.dstack([AX + r_ * np.cos(ac), AY + r_ * np.sin(ac), zk])
    dn = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); dn /= np.maximum(np.linalg.norm(dn, axis=2, keepdims=True), 1e-9); dis = np.dstack([np.cos(ac), np.sin(ac), 0 * ac + 0.3]); dn *= np.where((dn * dis).sum(2, keepdims=True) < 0, -1, 1)
    ayna = q % 2; uf = 1 - u if ayna else u; U = np.dstack([j["u0"] + uf * (j["u1"] - j["u0"]), j["v0"] + (v0 + (1 - v0) * np.repeat(vs[:, None], nu + 1, 1)) * (j["v1"] - j["v0"])]); k = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1) + n0
    T = np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3); m = T[len(T) // 2] - n0; c = P.reshape(-1, 3)[m]; T = T if (np.cross(c[1] - c[0], c[2] - c[0]) * dn.reshape(-1, 3)[m[0]]).sum() > 0 else T[:, ::-1]
    n0 += k.size; pp.append(P.reshape(-1, 3)); nn.append(dn.reshape(-1, 3)); uu.append(U.reshape(-1, 2)); tt.append(T); son.append(za[-1])
D = tuple(np.concatenate(q) for q in (pp, nn, uu, tt)); H.paketle("kadin_sac", [D], [0.0]); Y = json.load(open(OUT + "yerler.json")); Y["kadin_sac"] = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, -50]]; json.dump(Y, open(OUT + "yerler.json", "w"))
p = D[0]; g = np.clip(np.round((TEPE - p[:, 2]) / DZ).astype(int), 0, NZ - 1); a = np.floor((np.arctan2(p[:, 1] - AY, p[:, 0] - AX) % (2 * np.pi)) / (2 * np.pi) * NA).astype(int) % NA; f = (np.hypot(p[:, 0] - AX, p[:, 1] - AY) - R[g, a]) * 1000; f = f[p[:, 2] < TEPE - 0.02]
print("KADIN SACI", SAY + ARKADA, "tutam; uclar z", np.percentile(son, [0, 50, 100]).round(2), "| kumastan uzaklik mm %1/50/99", np.percentile(f, [1, 50, 99]).round(1), "| kutu", p.min(0).round(2), p.max(0).round(2))
