"""dikilen.py <repo> [bak]: the washed dead beside the trunks along the road (docs/ODALAR.md, D2): few and far off at first, more and nearer toward the crowd. Where there is a trunk one stands before it; the others stand free in the bracken; all on even ground, free of his way, of the wish tree, the swing, the crawl trace and the places of the one who follows. Writes src/orman/dikilenler.ts; what grows where they stand is taken out by izleyen_yer.py."""
import os
import json, re, sys
import numpy as np
from pathlib import Path
R = Path(sys.argv[1]); Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"
H = json.load(open(Y + "yol_ham.json")); C, T = np.array(H["C"], float)[:, :2], np.array(H["T"], float)[:, :2]; T /= np.linalg.norm(T, axis=1)[:, None]; HER = H["her"]; W = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(W["boy"], W["en"]) / 1000
def yolda(p): i = int(np.argmin(((C - p) ** 2).sum(1))); d = p - C[i]; return i * HER + float(d @ T[i]), float(-T[i][1] * d[0] + T[i][0] * d[1])
def yeri(s, l): i = min(int(s / HER), len(C) - 2); k = s / HER - i; c = C[i] * (1 - k) + C[i + 1] * k; t = T[i] * (1 - k) + T[i + 1] * k; t = t / np.linalg.norm(t); return c + np.array([-t[1], t[0]]) * l
A = [v for v in json.load(open(Y + "agac.json"))["yerler"]]; G = []
for v in A:
    p = np.array(v[:2]); s, l = yolda(p)
    if 34 < s < 116 and 3.4 < abs(l) < 26: G.append((s, l, p, v[2]))
IZ = [tuple(map(float, m)) for m in re.findall(r"\[(-?[\d.]+), (-?[\d.]+)\]", re.search(r"DURDUGU[^=]*= \[(.*?)\];", (R / "src/orman/izleyen.ts").read_text(encoding="utf-8")).group(1) + "]")]; IZ = [yeri(*q) for q in IZ]
SUR = np.array([(-12.35, 63.79), (-13.91, 64.09), (-15.45, 63.73), (-16.8, 62.9), (-18.35, 62.51), (-19.96, 62.57), (-21.5, 62.18), (-22.8, 61.23), (-24.3, 60.74), (-25.82, 61.2)]); DILEK, SAL = np.array([-8.88, 47.3]), np.array([2.0, 28.5])
def zemin(p): i, j = (p - np.array(W["kose"][:2])) / W["adim"]; z = Z[int(j) - 4:int(j) + 5, int(i) - 4:int(i) + 5]; return float(np.ptp(z)) if z.size == 81 else 9.0
def olur(q): return zemin(q) < 0.16 and np.hypot(*(q - DILEK)) > 13 and np.hypot(*(q - SAL)) > 7 and min(np.hypot(*(q - o)) for o in IZ) > 2.6 and np.hypot(*(SUR - q).T).min() > 3.2 and all(np.hypot(*(q - g[2])) > 0.42 for g in G)
r = np.random.default_rng(77)
#  from, to (metres along), how many, nearest and farthest from the middle of the road
BOLUM = [(37, 47, 2, 9.0, 16), (47, 72, 3, 9.0, 17), (72, 85, 6, 4.0, 15), (85, 98, 9, 3.4, 13), (98, 112, 8, 4.0, 12)]; D = []
for a, b, kac, yakin, uzak in BOLUM:
    aday = []
    for s, l, p, z in G:
        if not a <= s < b: continue
        for once in (-0.35, 0.0):  # before the trunk, on the side of the road, so that dark stands before dark only from behind
            l2 = l - np.sign(l) * r.uniform(0.55, 0.8); q = yeri(s + once, l2); d = np.hypot(*(q - p))
            if not (0.45 < d < 1.1 and yakin <= abs(l2) <= uzak + 6) or not olur(q): continue
            aday.append((round(s + once, 2), round(float(l2), 2), q)); break
    r.shuffle(aday); sec = []
    for w in sorted(aday, key=lambda v: abs(v[1]) * r.uniform(0.6, 1.4)):
        if len(sec) == kac: break
        if all(np.hypot(*(w[2] - o[2])) > (2.2 if a >= 85 else 3.5) for o in sec + D): sec.append(w)
    n = len(sec)
    for _ in range(4000):
        if len(sec) == kac: break
        s, l = float(r.uniform(a, b)), float(r.choice((-1, 1)) * (yakin + (uzak - yakin) * r.uniform(0, 1) ** 1.3)); q = yeri(s, l)
        if olur(q) and all(np.hypot(*(q - o[2])) > (2.0 if a >= 85 else 4.0) for o in sec + D) and sum(np.sign(o[1]) == np.sign(l) for o in sec) <= kac / 2 + 0.5: sec.append((round(s, 2), round(l, 2), q))
    print(f"s {a}-{b}: govde yani {n}, serbest {len(sec) - n}"); D += sorted(sec)
KIM = ["kambur", "nine_es", "bagli", "iri_es", "kadin", "kambur_es", "nine", "bagli_es", "iri", "kadin_es"]; sat = []
G = yeri(93.2, 0.05); g = yeri(84.2, 0.05) - G; g /= np.linalg.norm(g)
def gorur(i): p = D[i][2] - G; u = np.hypot(*p); return (float(p @ g) / u < 0.74, u)  # those within his look come first, the nearest before the farther
sira = sorted(range(len(D)), key=gorur); kim = {i: KIM[k % 10] for k, i in enumerate(sira)}  # nobody twice among the five nearest to where he looks back from, nor among the next five
for i, (s, l, q) in enumerate(D): sat.append(f"  ['olu_{kim[i]}', {s:.2f}, {l:.2f}, {np.clip(r.normal(0, 0.38), -0.55, 0.55):.2f}, {r.uniform(0.94, 1.06):.3f}],")
print(chr(10).join(sat))
if sys.argv[2:] == ["yeni"]:  # written once; since then the list is mended by hand (nobody hides another where he looks back), so without this word it is only shown
     (R / "src/orman/dikilenler.ts").write_text("import type { Duran } from './oluler.ts';" + chr(10) * 2 + "/** Those who stand beside the trunks along the road, few and far off at first, more and nearer toward the crowd; all with their backs to him. Chosen by araclar/orman/dikilen.py. */" + chr(10) + "export const DIKILENLER: Duran[] = [" + chr(10) + chr(10).join(sat) + chr(10) + "];" + chr(10), encoding="utf-8", newline=chr(10))
