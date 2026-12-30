"""izleyen_yer.py <repo>: the follower's places (src/orman/izleyen.ts) and those of the dead beside the trunks (src/orman/dikilenler.ts): what trunk and what ground each has, and no fern or tall grass grows through her. Can be run again."""
import os
import json, re, sys, numpy as np
from pathlib import Path
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; H = json.load(open(Y + "yol_ham.json")); C, T = np.array(H["C"], float)[:, :2], np.array(H["T"], float)[:, :2]; HER = H["her"]
def yeri(s, l):
    i = min(int(s / HER), len(C) - 2); k = s / HER - i; c = C[i] * (1 - k) + C[i + 1] * k; t = T[i] * (1 - k) + T[i + 1] * k; t /= np.linalg.norm(t); return c + np.array([-t[1], t[0]]) * l
D = [tuple(map(float, m)) for m in re.findall(r"\[(-?[\d.]+), (-?[\d.]+)\]", re.search(r"DURDUGU[^=]*= \[(.*?)\];", Path(sys.argv[1] + "/src/orman/izleyen.ts").read_text(encoding="utf-8")).group(1) + "]")]
D += [(float(a), float(b)) for a, b in re.findall(r"\['olu_\w+', (-?[\d.]+), (-?[\d.]+)", Path(sys.argv[1] + "/src/orman/dikilenler.ts").read_text(encoding="utf-8"))]; print(len(D), "yer")
L = json.load(open(Y + "yerler.json")); W = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(W["boy"], W["en"]) / 1000; cik = {}
for s, l in D:
    p = yeri(s, l); g = []
    for ad, x in L.items():
        if ad.startswith("_") or not isinstance(x, list): continue
        for v in x:
            if len(v) < 12: continue
            d = float(np.hypot(v[-9] - p[0], v[-5] - p[1]))
            if ad.endswith("_govde") and d < 6: g.append((round(d, 2), ad))
    i, j = (p - np.array(W["kose"][:2])) / W["adim"]; z = Z[int(j) - 2:int(j) + 4, int(i) - 2:int(i) + 4]; print(f"s {s} sol {l}: {p.round(2)}  zemin {z.min():.2f}..{z.max():.2f}  en yakin govde {sorted(g)[:2]}")
    for ad in list(L):
        if not ad.startswith(("ot_", "egrelti_", "cali_", "dalcik_")): continue
        R = 0.62 if ad.startswith(("egrelti_1", "cali_")) else 0.5; once = len(L[ad]); L[ad] = [v for v in L[ad] if np.hypot(v[-9] - p[0], v[-5] - p[1]) > R]
        if once - len(L[ad]): cik[ad] = cik.get(ad, 0) + once - len(L[ad])
json.dump(L, open(Y + "yerler.json", "w")); print("IZLEYEN cikan", cik)
