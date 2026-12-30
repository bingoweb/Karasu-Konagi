"""yamac.py: the slope behind the garden wall is a wood's floor, not a lawn: bracken in drifts, thick at the wall's foot and between the trunks, thinner up the hill; and the coping stones bedded a thumb into their wall."""
import os, json, numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"] + "/"; O = S + "canli/public/mezar/"; r = np.random.default_rng(33); Y = json.load(open(O + "yerler.json"))
a = np.radians(-43.8); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); T = np.array([-87.3, -100.0]); dunya = lambda p: p @ R.T + T
o = np.load(S + "mezar/ham/orman.npz")["p"].astype(float); g = np.array([m["yer"][:2] for m in json.load(open(O + "mezar.json"))["mezarlar"]]); orta = g.mean(0); yak = np.linalg.norm(o[:, :2] - orta, axis=1) < 75; f = LinearNDInterpolator(o[yak][:, :2], o[yak][:, 2])
T_ = np.load(S + "mezar/ham/toprak.npz")["p"].astype(float); agac = cKDTree(T_[:, :2])
n = 60000; p = orta + r.uniform(-62, 62, (n, 2)); w = dunya(p); dis = np.maximum(np.maximum(-29.5 - w[:, 0], w[:, 0] - 37.5), np.maximum(-23.5 - w[:, 1], w[:, 1] - 27.7)); d = cKDTree(g).query(p)[0]
dal = sum(np.sin(p[:, 0] * np.cos(k * 1.1) * q + p[:, 1] * np.sin(k * 1.1) * q + k) for k, q in enumerate((0.35, 0.5, 0.8, 1.3, 2.1))) / 2.2
al = (dis > 0.25) & (d < 46) & (r.uniform(size=n) < np.clip(0.42 + 0.55 * dal, 0.03, 1) * np.clip(1.25 - d / 46, 0.1, 1) * np.where(dis < 2.5, 1.0, 0.62)); p, d = p[al], d[al]; z = f(p); iyi = np.isfinite(z); p, z, d = p[iyi], z[iyi], d[iyi]
sec = [k for k in Y if k.startswith("egrelti_") and len(Y[k])] ; Y = {k: v if not k.startswith("egrelti_") else [m for m in v if len(m) == 12] for k, v in Y.items()}
for q, zz in zip(p, z):
    t = r.uniform(0, 6.283); s = r.uniform(0.9, 1.75); e = r.normal(0, 0.07, 2); c, si = np.cos(t) * s, np.sin(t) * s
    Y[sec[r.integers(len(sec))]].append([round(float(v), 4) for v in (c, -si, e[0] * s, q[0], si, c, e[1] * s, q[1], 0, 0, s, zz - 0.02)])
# by the first graves no wall parts yard and wood: there the bracken creeps over the edge in tongues
r3 = np.random.default_rng(322); p3 = g[0] + r3.uniform(-26, 26, (9000, 2)); w3 = dunya(p3); s3 = np.maximum(np.maximum(-29.5 - w3[:, 0], w3[:, 0] - 37.5), np.maximum(-23.5 - w3[:, 1], w3[:, 1] - 27.7)); dl = sum(np.sin(p3[:, 0] * np.cos(k * 1.3) * q + p3[:, 1] * np.sin(k * 1.3) * q + k) for k, q in enumerate((0.7, 1.1, 1.9, 3.1))) / 2
al = (s3 > -0.9 + 0.8 * -dl) & (s3 < 0.5) & (cKDTree(g).query(p3)[0] > 3.5); p3, s3 = p3[al], s3[al]; dz, jz = agac.query(p3); sk = np.load(S + "mezar/ham/seki.npz")["p"].astype(float); sk = sk[(sk[:, 2] > 6) & (np.linalg.norm(sk[:, :2] - g[0], axis=1) < 45)]; z3 = np.where(dz < 0.3, T_[jz, 2], np.where(s3 < 0, LinearNDInterpolator(sk[:, :2], sk[:, 2])(p3), f(p3))); say3 = 0
for q, zz, ss in zip(p3, z3, s3):
    if not np.isfinite(zz): continue
    t = r3.uniform(0, 6.283); s = r3.uniform(0.45, 0.8) + 0.35 * max(0.0, 1 + ss) * r3.uniform(); e = r3.normal(0, 0.09, 2); c, si = np.cos(t) * s, np.sin(t) * s; say3 += 1
    Y[sec[r3.integers(len(sec))]].append([round(float(v), 4) for v in (c, -si, e[0] * s, q[0], si, c, e[1] * s, q[1], 0, 0, s, zz - 0.02)])
print("KENAR", say3, np.nanmin(z3), np.nanmax(z3[s3 < 0]), np.nanmean(f(p3)))
Y["tas_1"] += Y["tas_0"][::2]; Y["tas_3"] += Y["tas_0"][1::2]; Y["tas_0"] = []  # that one's scan is spotted with lichen: from afar it flickers
print("TAS", {k: len(Y[k]) for k in ("tas_0", "tas_1", "tas_2", "tas_3")})
for k in ("tas_0", "tas_1", "tas_2", "tas_3"):
    for m in Y[k]: m[11] = round(m[11] - 0.045, 5)
# earth trodden in round the foot of every board, not a post through a sheet
kes = [k for k in ("kesek_0", "kesek_2", "kesek_4")]; say = 0
import shutil; es_ = json.load(open(O + "esya.json"))
for k in kes: Y["cukur" + k] = []; es_["cukur" + k] = es_[k]; shutil.copyfile(f"{O}e_{k}.bin", f"{O}e_cukur{k}.bin")  # the same lumps down in the graves: no sky falls on them there, and they are soaked
json.dump(es_, open(O + "esya.json", "w"))
for m in json.load(open(O + "mezar.json"))["mezarlar"][8:]:
    u = np.array(m["u"][:2]); u /= np.linalg.norm(u); v = np.array([-u[1], u[0]])
    for _ in range(60):
        x = r.normal(0, 0.085); y_ = r.choice((-1, 1)) * (0.030 + abs(r.normal(0, 0.030))); q = np.array(m["yer"][:2]) - u * (m["boy"] / 2 + 0.24 + y_) + v * x * 1.3; d_, j = agac.query(q); s = float(np.clip(r.lognormal(np.log(0.034), 0.45), 0.015, 0.085)); e = r.uniform(0, 6.283, 3)
        cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s
        k = kes[r.integers(3)]; Y[k].append([round(float(a_), 5) for a_ in np.c_[B, [q[0], q[1], T_[j, 2] + s * 0.10]].ravel()]); say += 1
m = json.load(open(O + "mezar.json"))["mezarlar"][-1]; u = np.array(m["u"][:2]); u /= np.linalg.norm(u); v = np.array([-u[1], u[0]])  # and crumbs of it all along the brim of the last one
for _ in range(1500):
    t_ = r.uniform(-1, 1); yan = r.random() < 0.72; dis_ = r.normal(0.02, 0.035); x, y_ = (t_ * 0.97, r.choice((-1, 1)) * (0.355 + dis_)) if yan else (r.choice((-1, 1)) * (0.955 + dis_), t_ * 0.36); q = np.array([21.2, 143.65]) + u * x + v * y_; d_, j = agac.query(q)
    if d_ > 0.02: continue
    s = float(np.clip(r.lognormal(np.log(0.017), 0.55), 0.006, 0.06)); e = r.uniform(0, 6.283, 3); cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s
    Y[kes[r.integers(3)]].append([round(float(a_), 5) for a_ in np.c_[B, [q[0], q[1], T_[j, 2] + s * 0.12]].ravel()]); say += 1
for m_ in json.load(open(O + "mezar.json"))["mezarlar"][17:39]:  # and what has crumbled off the brims of the others
    u2 = np.array(m_["u"][:2]); u2 /= np.linalg.norm(u2); v2 = np.array([-u2[1], u2[0]]); A_, B_ = m_["boy"] / 2, m_["en"] / 2
    for _ in range(int(330 * (A_ + B_))):
        t_ = r.uniform(-1, 1); yan = r.random() < A_ / (A_ + B_); dis_ = r.normal(0.03, 0.045); x, y_ = (t_ * A_, r.choice((-1, 1)) * (B_ + dis_)) if yan else (r.choice((-1, 1)) * (A_ + dis_), t_ * B_); q = np.array(m_["yer"][:2]) + u2 * x + v2 * y_; d_, j = agac.query(q)
        if d_ > 0.02: continue
        s = float(np.clip(r.lognormal(np.log(0.021), 0.55), 0.007, 0.055)); e = r.uniform(0, 6.283, 3); cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s
        Y[kes[r.integers(3)]].append([round(float(a_), 5) for a_ in np.c_[B, [q[0], q[1], T_[j, 2] + s * 0.12]].ravel()]); say += 1
r_, r = r, np.random.default_rng(77)
for m_ in json.load(open(O + "mezar.json"))["mezarlar"][:17]:  # the first ones are small: finer crumbs, and earth against the foot of their boards
    u2 = np.array(m_["u"][:2]); u2 /= np.linalg.norm(u2); v2 = np.array([-u2[1], u2[0]]); A_, B_ = m_["boy"] / 2, m_["en"] / 2; ilk = m_["n"] <= 8
    for i_ in range(int((620 if ilk else 260) * (A_ + B_)) + (170 if ilk else 0)):
        if i_ < 170 and ilk: x, y_ = -(A_ + 0.24 + r.choice((-1, 1)) * (0.030 + abs(r.normal(0, 0.030)))), r.normal(0, 0.10)
        else: t_ = r.uniform(-1, 1); yan = r.random() < A_ / (A_ + B_); dis_ = r.normal(0.03, 0.045); x, y_ = (t_ * A_, r.choice((-1, 1)) * (B_ + dis_)) if yan else (r.choice((-1, 1)) * (A_ + dis_), t_ * B_)
        q = np.array(m_["yer"][:2]) + u2 * x + v2 * y_; d_, j = agac.query(q)
        if d_ > 0.02: continue
        s = float(np.clip(r.lognormal(np.log(0.024 if i_ < 170 and ilk else 0.015), 0.5), 0.006, 0.075)); e = r.uniform(0, 6.283, 3); cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s
        Y[kes[r.integers(3)]].append([round(float(a_), 5) for a_ in np.c_[B, [q[0], q[1], T_[j, 2] + s * (0.02 if i_ < 170 and ilk else 0.12)]].ravel()]); say += 1
    if m_["n"] <= 8:  # stones and lumps stand out of the walls where the clay has washed away from round them
        cp, cn = (np.fromfile(f"{S}mezar/v/cukur_{m_['n']:02d}_{x_}.ham", np.float32).reshape(-1, 3).astype(float) for x_ in "pn"); ce = np.fromfile(f"{S}mezar/v/cukur_{m_['n']:02d}_e.ham", np.uint8).reshape(-1, 4); aday = np.where((ce[:, 2] < 40) & (cp[:, 2] < 6.612) & (cp[:, 2] > cp[:, 2].min() + 0.24) & (np.abs(cn[:, 2]) < 0.6))[0]
        for i_ in r.choice(aday, int(700 * (A_ + B_))):
            s = float(np.clip(r.lognormal(np.log(0.040), 0.55), 0.012, 0.115)); e = r.uniform(0, 6.283, 3); cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s; w_ = cp[i_] - cn[i_] * s * 0.13 + np.cross(cn[i_], r.normal(size=3)) * 0.018
            Y["cukur" + kes[r.integers(3)]].append([round(float(a_), 5) for a_ in np.c_[B, w_].ravel()]); say += 1
r = r_
KR = np.vstack([np.array(Y["kurek"][0][-12:]).reshape(3, 4), [0, 0, 0, 1]]); ek = json.load(open(O + "esya.json"))["kurek"]; ham = np.fromfile(O + "e_kurek.bin", np.uint16, ek["duzeyler"][0]["nokta"] * 6).reshape(-1, 6); kp = ham[:, :3] / 65535 * np.array(ek["boy"]) + np.array(ek["kose"]); kp = kp[kp[:, 2] < -0.23]; kw = (np.c_[kp, np.ones(len(kp))] @ KR.T)[:, :3]
Y["kurek"][0][-1] -= 0.012; kw[:, 2] -= 0.012; kw = kw[np.argsort(-kw[:, 2])]; ustte = cKDTree(kw[:, :2])
def kirinti(x_, y_, z_, s):  # crumbs of clay on the blade and pressed up against its rim: it was thrown down, not laid out
    e = r.uniform(0, 6.283, 3); cx, sx, cy, sy, cz, sz = np.cos(e[0]), np.sin(e[0]), np.cos(e[1]), np.sin(e[1]), np.cos(e[2]), np.sin(e[2]); B = np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], [-sy, cy * sx, cy * cx]]) * s
    Y[kes[r.integers(3)]].append([round(float(a_), 5) for a_ in np.c_[B, [x_, y_, z_]].ravel()])
en_ = np.abs(kp[:, 0]).max(); say2 = 0
for _ in range(90):
    q = (KR @ np.array([r.uniform(-1, 1) * en_ * 0.93, 0, -0.503 + abs(r.normal(0, 0.12)), 1]))[:3]; j = ustte.query(q[:2], k=6)[1]; s = float(np.clip(r.lognormal(np.log(0.010), 0.6), 0.004, 0.034)); kirinti(q[0], q[1], kw[j, 2].max() + s * 0.12, s); say2 += 1
for _ in range(420):
    t_ = r.uniform(0, 1); yan_ = r.integers(3); dis_ = abs(r.normal(0, 0.012)); l = (r.uniform(-1, 1) * en_, -0.503 - dis_) if yan_ == 0 else ((1 if yan_ == 1 else -1) * (en_ + dis_), -0.503 + t_ * 0.27); q = (KR @ np.array([l[0], 0, l[1], 1]))[:3]; d_, j = agac.query(q[:2]); s = float(np.clip(r.lognormal(np.log(0.017), 0.5), 0.007, 0.05))
    if d_ < 0.03: kirinti(q[0], q[1], T_[j, 2] + s * 0.18, s); say2 += 1
at_, bt_ = m["boy"] / 2 + 0.20, m["en"] / 2 + 0.24; at0 = 0
for k in kes + ["kok_0", "kok_1", "kok_2"]:  # the salt was poured last: no clod of the heap lies on it
    yeni = []
    for w_ in Y[k]:
        d2 = np.array([w_[-9], w_[-5]]) - [21.2, 143.65]; bx, by_ = d2 @ u, d2 @ v; s = np.linalg.norm([w_[-12], w_[-8], w_[-4]]); uzak_ = min(np.hypot(max(abs(bx) - at_, 0), abs(by_) - bt_), np.hypot(max(abs(by_) - bt_, 0), abs(bx) - at_))
        if (s > 0.045 or k[1] == "o") and uzak_ < 0.09 + (0.2 if k == "kok_1" else 0.05 if k[1] == "o" else 0): at0 += 1
        else: yeni.append(w_)
    Y[k] = yeni
Y["kok_2"] = [w_ for w_ in Y["kok_2"] if np.hypot(w_[-9] - 21.2, w_[-5] - 143.65) > 2.2]  # broad slabs of root: at one's feet they look like sawn boards
print("KUREK kirinti", say2, "tuzdan kalkan", at0); print("AYAK", say)
json.dump(Y, open(O + "yerler.json", "w")); print("YAMAC egrelti", len(p))
