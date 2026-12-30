"""geri_bak.py: the ground he sees when he looks back at the road's end (docs/ODALAR.md, D2). The big bracken nearest to him shows its leaf cards from so close, so each gives way to smaller plants of the finest family; and where the wood's floor lay bare between s 70 and 92 small bracken and grass come up. Not on his way, on the crawl trace nor where one of the dead stands. Last step of the chain of places; run only after a fresh chain."""
import os
import json, re, sys
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; L = json.load(open(Y + "yerler.json")); E = json.load(open(Y + "esya.json")); r = np.random.default_rng(93)
H = json.load(open(Y + "yol_ham.json")); C, T = np.array(H["C"], float)[:, :2], np.array(H["T"], float)[:, :2]; HER = H["her"]; W = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(W["boy"], W["en"]) / 1000
def yeri(s, l): i = min(int(s / HER), len(C) - 2); k = s / HER - i; c = C[i] * (1 - k) + C[i + 1] * k; t = T[i] * (1 - k) + T[i + 1] * k; t = t / np.linalg.norm(t); return c + np.array([-t[1], t[0]]) * l
def yolda(x, y): d = np.array([x, y]) - C; i = int(np.argmin((d ** 2).sum(1))); t = T[i] / np.linalg.norm(T[i]); return i * HER + float(d[i] @ t), float(-t[1] * d[i][0] + t[0] * d[i][1])
def z(x, y): i, j = (np.array([x, y]) - np.array(W["kose"][:2])) / W["adim"]; return float(Z[int(round(j)), int(round(i))])
def koy(ad, x, y, o): a = r.uniform(0, 6.283); c, s = np.cos(a) * o, np.sin(a) * o; L[ad].append([round(float(q), 5) for q in (c, -s, 0, x, s, c, 0, y, 0, 0, o, z(x, y) - 0.03)])
GOZ = yeri(93.2, 0.05); D = [tuple(map(float, m)) for m in re.findall(r"\[(-?[\d.]+), (-?[\d.]+)\]", re.search(r"DURDUGU[^=]*= \[(.*?)\];", Path(sys.argv[1] + "/src/orman/izleyen.ts").read_text(encoding="utf-8")).group(1) + "]")]
D += [(float(a), float(b)) for a, b in re.findall(r"\['olu_\w+', (-?[\d.]+), (-?[\d.]+)", Path(sys.argv[1] + "/src/orman/dikilenler.ts").read_text(encoding="utf-8"))]; D = np.array([yeri(*q) for q in D])
SUR = np.array([(-12.35, 63.79), (-13.91, 64.09), (-15.45, 63.73), (-16.8, 62.9), (-18.35, 62.51), (-19.96, 62.57), (-21.5, 62.18), (-22.8, 61.23)]); n = 0; yeni = []
for ad in [a for a in L if re.fullmatch(r"egrelti_[012]_\d+", a)]:
    kal = []
    for v in L[ad]:
        o = float(np.linalg.norm([v[-12], v[-8], v[-4]])); en = max(E[ad]["boy"][:2]) * o; x, y = v[-9], v[-5]
        if np.hypot(x - GOZ[0], y - GOZ[1]) > 15 or en < 1.25 or yolda(x, y)[0] > 92.5: kal.append(v); continue
        for _ in range(3 if en > 1.9 else 2): a = r.uniform(0, 6.283); yeni.append((x + np.cos(a) * 0.3 * en, y + np.sin(a) * 0.3 * en, float(r.uniform(0.42, 0.62))))
        n += 1
    L[ad] = kal
cali = 0  # the shrubs keep green leaves on red stalks and shine out of the dead bracken here
for ad in [a for a in L if re.fullmatch(r"cali_[0-9]", a)]: once = len(L[ad]); L[ad] = [v for v in L[ad] if not (70 < yolda(v[-9], v[-5])[0] < 93 and abs(yolda(v[-9], v[-5])[1]) < 16)]; cali += once - len(L[ad])
def onunde(x, y, en=0.5, boy=1.8):  # does it grow before the hem of one of them, as he sees them from there?
    p = np.array([x, y]); w = GOZ - D; u = np.linalg.norm(w, axis=1); t = np.clip(((p - D) * w).sum(1) / u, 0, boy); return bool((np.hypot(*(D + w / u[:, None] * t[:, None] - p).T)[u < 22] < en).any())
once = sum(len(v) for a, v in L.items() if a.startswith(("egrelti_", "ot_")))
for ad in [a for a in L if a.startswith(("egrelti_", "ot_"))]: L[ad] = [v for v in L[ad] if not onunde(v[-9], v[-5]) and not (re.fullmatch(r"ot_[5-8]", ad) and np.hypot(v[-9] - GOZ[0], v[-5] - GOZ[1]) < 7 and yolda(v[-9], v[-5])[0] < 92.5)]
def yanda(v): return np.hypot(v[-9] - GOZ[0], v[-5] - GOZ[1]) < 7.5 and yolda(v[-9], v[-5])[0] < 92.5
for ad in [a for a in L if re.fullmatch(r"ot_[34]", a)]: L[ad] = [v for v in L[ad] if not yanda(v)]  # their seed heads are cards and take the lantern like paper from so near
for ad in [a for a in L if re.fullmatch(r"egrelti_[012]_[0-9]+", a)]: L[ad] = [v for v in L[ad] if not (np.hypot(v[-9] - GOZ[0], v[-5] - GOZ[1]) < 7.2 and yolda(v[-9], v[-5])[0] < 92.5)]
etek = once - sum(len(v) for a, v in L.items() if a.startswith(("egrelti_", "ot_"))); yeni = [q for q in yeni if not onunde(q[0], q[1]) and np.hypot(q[0] - GOZ[0], q[1] - GOZ[1]) > 7.2]
for q in yeni: koy(f"egrelti_2_{r.integers(0, 8)}", *q)
var = np.array([(v[-9], v[-5]) for ad, x in L.items() if ad.startswith(("egrelti_", "ot_", "cali_")) and isinstance(x, list) for v in x if len(v) >= 12]); say = [0, 0]; var = list(map(tuple, var)); ag = cKDTree(np.array(var)); ek = []
for _ in range(6000):
    s, l = float(r.uniform(70, 92)), float(r.choice((-1, 1)) * r.uniform(2.9, 15)); p = yeri(s, l)
    if onunde(*p) or np.hypot(*(p - GOZ)) < 4.2 or ag.query(p)[0] < 0.62 or (ek and np.hypot(*(np.array(ek) - p).T).min() < r.uniform(0.6, 1.3)) or np.hypot(*(D - p).T).min() < 0.85 or np.hypot(*(SUR - p).T).min() < 2.6: continue
    ek.append(p); ot = r.random() < 0.35 or np.hypot(*(p - GOZ)) < 7.2; yakin = np.hypot(*(p - GOZ)) < 7.5; koy(f"ot_{r.integers(0, 3 if yakin else 5)}" if ot else f"egrelti_2_{r.integers(0, 8)}", p[0], p[1], float(r.uniform(0.6, 0.95) if ot else r.uniform(0.38, 0.72))); say[int(ot)] += 1
etekte = 0  # dead bracken a hand high leans against the hems of those who stand near: they have stood there for long
for m in re.findall(r"\['olu_(\w+)', (-?[\d.]+), (-?[\d.]+)", Path(sys.argv[1] + "/src/orman/dikilenler.ts").read_text(encoding="utf-8")):
    p = yeri(float(m[1]), float(m[2]))
    if np.hypot(*(p - GOZ)) > 20 or float(m[1]) > 92.5: continue
    yari = {"iri": 0.32, "kad": 0.42, "kam": 0.28, "bag": 0.19, "nin": 0.35}[m[0][:3]]
    for i in range(7): a = i * 0.898 + r.uniform(-0.35, 0.35); q = yari + r.uniform(0.02, 0.10); koy(f"egrelti_2_{r.integers(0, 8)}", p[0] + np.cos(a) * q, p[1] + np.sin(a) * q, float(r.uniform(0.13, 0.27))); etekte += 1
A = json.load(open(Y + "agac.json")); P = [tuple(v[:2]) for v in A["yerler"]] + [(v[-9], v[-5]) for a, x in L.items() if a.endswith("_govde") for v in x]; agac = 0
f = yeri(84.2, 0.05) - GOZ; f /= np.linalg.norm(f); sag = np.array([f[1], -f[0]])
for _ in range(4000):  # to the right the land runs down to the lake: more pines before its fog
    if agac == 34: break
    aci, d = np.radians(r.uniform(4, 38)), r.uniform(26, 74); p = GOZ + (f * np.cos(aci) + sag * np.sin(aci)) * d
    if abs(yolda(*p)[1]) < 11 or z(*p) < 0.7 or np.hypot(*(np.array(P) - p).T).min() < 3.4 or np.hypot(p[0] + 8.9, p[1] - 47.3) < 11: continue
    a = r.uniform(0, 6.283); A["yerler"].append([round(float(p[0]), 3), round(float(p[1]), 3), round(z(*p) - 0.05, 3), round(float(np.cos(a)), 4), round(float(np.sin(a)), 4), round(float(r.uniform(0.8, 1.15)), 3), int(r.integers(0, 3))]); P.append(tuple(p)); agac += 1
for ad, x in L.items():  # one pine shows two tufts of needles without their twigs from here: it is turned
    if ad.startswith("cam_c_"):
        for v in x:
            if np.hypot(v[-9] + 10.40, v[-5] - 35.91) < 0.05: m = np.array(v[-12:]).reshape(3, 4); m[:, :3] = np.array([[np.cos(1.9), -np.sin(1.9), 0], [np.sin(1.9), np.cos(1.9), 0], [0, 0, 1]]) @ m[:, :3]; v[-12:] = [round(float(q), 5) for q in m.reshape(-1)]; print("cam cevrildi", ad)
for v in A["yerler"]:
    if np.hypot(v[0] + 10.40, v[1] - 35.91) < 0.05: c, s = v[3], v[4]; v[3], v[4] = round(float(c * np.cos(1.9) - s * np.sin(1.9)), 4), round(float(s * np.cos(1.9) + c * np.sin(1.9)), 4)
json.dump(A, open(Y + "agac.json", "w"))
json.dump(L, open(Y + "yerler.json", "w")); print("eteklerin onunden kalkan", etek, "| eteklerde ot", etekte, "| agac", agac); print("GERI BAK: yakindaki", n, "buyuk bitki yerine", len(yeni), "| kalkan cali", cali, "| bos yere", say[0], "egrelti", say[1], "ot")
