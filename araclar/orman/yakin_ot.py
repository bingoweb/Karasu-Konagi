"""yakin_ot.py: waist-high dead bracken on the left verge just before the wish tree, where his lantern reaches it. Names itself by the counts it keeps in `_yakin_ot`; can be run again."""
import os
import json
import numpy as np
S = os.environ["KARASU_CALISMA"]; Y = S + "/canli/public/yol/"
P = json.load(open(Y + "yerler.json")); H = json.load(open(Y + "yol_ham.json")); C, T = np.array(H["C"], float), np.array(H["T"], float)[:, :2]; u = np.arange(len(C)) * H["her"]
q = json.load(open(Y + "yol_yuk.json"))["yuk"]; Z = np.fromfile(Y + "yol_yuk.bin", np.int16).reshape(q["boy"], q["en"]) / 1000
for ad, n in P.pop("_yakin_ot", {}).items(): del P[ad][len(P[ad]) - n :]
rng = np.random.default_rng(612); say = {}
#       metres along, metres left, scale, which
for s, sol, boy, ne in ((52.75, 1.75, 1.10, 5), (53.3, 2.45, 1.18, 0), (52.9, 2.55, 1.02, 4), (53.7, 1.95, 1.12, 7), (54.4, 2.6, 1.15, 5), (54.0, 3.3, 1.2, 2), (52.6, 3.2, 1.1, 0), (55.1, 2.1, 1.0, 4)):
    c = np.array([np.interp(s, u, C[:, i]) for i in (0, 1)]); t = np.array([np.interp(s, u, T[:, i]) for i in (0, 1)]); t /= np.hypot(*t); x, y = c + np.array([-t[1], t[0]]) * sol
    i, j = (x - q["kose"][0]) / q["adim"], (y - q["kose"][1]) / q["adim"]; z = float(Z[round(j), round(i)]); a = rng.uniform(0, 6.283); k, d = np.cos(a) * boy, np.sin(a) * boy; ad = f"egrelti_2_{ne}"
    P[ad].append([round(float(v), 4) for v in (k, -d, 0, x, d, k, 0, y, 0, 0, boy, z - 0.02)]); say[ad] = say.get(ad, 0) + 1; print(ad, round(float(x), 2), round(float(y), 2), round(z, 2))
P["_yakin_ot"] = say; json.dump(P, open(Y + "yerler.json", "w")); print("OT bitti", say)
