"""yakin_ince.py: the bracken nearest to where he stands to look back at the swing: big plants show their leaf cards from so close, so each gives way to two or three of its half; and the brown lump under the seat goes. Last step of the chain of places; run only after a fresh chain."""
import os
import json, numpy as np
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; L = json.load(open(Y + "yerler.json")); r = np.random.default_rng(11); n = gitti = 0
W = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(W["boy"], W["en"]) / 1000; yeni = []
def z(x, y): i, j = (np.array([x, y]) - np.array(W["kose"][:2])) / W["adim"]; return float(Z[int(round(j)), int(round(i))])
for k in range(8):
    ad = f"egrelti_2_{k}"; kal = []
    for v in L[ad]:
        x, y, o = v[-9], v[-5], float(np.linalg.norm([v[-12], v[-8], v[-4]])); d = np.hypot(x + 1.7, y - 29.6)
        if np.hypot(x - 2.19, y - 26.18) < 0.05: gitti += 1; continue
        if d > 7.6 or o < 0.7 or x < 1.8 or np.hypot(x - 1.42, y - 29.12) < 0.8: kal.append(v); continue
        for i in range(3 if o > 1.2 else 2):
            a, b = r.uniform(0, 6.283), r.uniform(0, 6.283); u = 0.38 * o; p = float(r.uniform(0.46, 0.60)); c, s = np.cos(b) * p, np.sin(b) * p; X, Q = x + np.cos(a) * u, y + np.sin(a) * u; yeni.append((f"egrelti_2_{r.integers(0, 8)}", [round(float(q), 5) for q in (c, -s, 0, X, s, c, 0, Q, 0, 0, p, z(X, Q) - 0.03)]))
        n += 1
    L[ad] = kal
for ad, v in yeni: L[ad].append(v)
json.dump(L, open(Y + "yerler.json", "w")); print("YAKIN INCE", n, "bitki yerine", len(yeni), "| kalkan", gitti)
