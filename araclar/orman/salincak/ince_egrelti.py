"""ince_egrelti.py: around the swing the broad bracken gives way to the finest family (egrelti_2), two small plants for one big; two more stand at the foot of the hollow tree. Can be run again after koy.py."""
import os
import json, numpy as np
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; L = json.load(open(Y + "yerler.json")); E = json.load(open(Y + "esya.json")); r = np.random.default_rng(5); n = 0
W = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(W["boy"], W["en"]) / 1000
def z(x, y): i, j = (np.array([x, y]) - np.array(W["kose"][:2])) / W["adim"]; return float(Z[int(round(j)), int(round(i))])
def koy(x, y, o):
    a = r.uniform(0, 6.283); c, s = np.cos(a) * o, np.sin(a) * o; L[f"egrelti_2_{r.integers(0, 8)}"].append([round(float(q), 5) for q in (c, -s, 0, x, s, c, 0, y, 0, 0, o, z(x, y) - 0.03)])
for k in range(8):
    ad = f"egrelti_1_{k}"; kal = []
    for v in L.get(ad, []):
        d = float(np.hypot(v[-9] - 3.0, v[-5] - 25.5))
        if d > 9: kal.append(v); continue
        en = max(E[ad]["boy"][:2]) * np.linalg.norm([v[-12], v[-8], v[-4]]); say = 2 if en > 1.7 else 1
        for i in range(say):
            a = r.uniform(0, 6.283); u = 0 if say == 1 else 0.24 * en; koy(v[-9] + np.cos(a) * u, v[-5] + np.sin(a) * u, float(r.uniform(0.75, 1.1))); n += 1
    L[ad] = kal
for x, y, o in ((1.42, 29.12, 0.72), (1.62, 28.66, 0.6)): koy(x, y, o)
json.dump(L, open(Y + "yerler.json", "w")); print("INCE", n)
