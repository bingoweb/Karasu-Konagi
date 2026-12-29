"""ort_cali.py: broad ferns before the fallen trunk far beyond the wish tree: from the bend at 49 m the bright fog under its arch read as a hole in the ground. Can be run again: it first takes away what it laid."""
import os
import json, numpy as np
S = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; Y = json.load(open(S + "yerler.json")); P = json.load(open(S + "yol_yuk.json"))["yuk"]; H = np.fromfile(S + "yol_yuk.bin", np.int16).reshape(P["boy"], P["en"]); E = json.load(open(S + "esya.json"))
for k, w in Y.pop("_ort", {}).items():
    for m in w: Y[k].remove(m)
YOL = np.array(json.load(open(S + "yol_ham.json"))["C"], float)[:, :2]; YOL = np.stack([np.interp(np.linspace(0, len(YOL) - 1, 4000), np.arange(len(YOL)), YOL[:, i]) for i in (0, 1)], 1)
goz, bak = np.array([-2.301, 37.984, 3.517]), np.array([-1.126, 2.82, -0.221]); f = bak / np.linalg.norm(bak); sag = np.cross(f, [0, 0, 1]); sag /= np.linalg.norm(sag); ust = np.cross(sag, f); r = np.random.default_rng(4912); koy = {}
def yon(x, y): d = f + sag * ((x - 0.5) * 2 * 0.6923) + ust * ((0.5 - y) * 2 * 0.2885); return d
for x, uzak, k, boy in ((0.904, 47.0, "egrelti_1_5", 1.55), (0.911, 49.0, "egrelti_1_1", 1.6), (0.917, 46.0, "egrelti_1_3", 1.6), (0.923, 48.0, "egrelti_1_0", 1.55), (0.930, 47.5, "egrelti_1_5", 1.6), (0.914, 44.0, "egrelti_1_7", 1.5), (0.926, 45.0, "egrelti_1_2", 1.4), (0.907, 45.0, "egrelti_1_6", 1.6),
    # the bare floor to the right of the way between the bend and the wish tree
    (0.80, 9.2, "egrelti_2_1", 0.62), (0.835, 7.6, "egrelti_2_4", 0.55), (0.865, 9.6, "egrelti_2_2", 0.75), (0.885, 6.9, "ot_3", 0.8), (0.91, 8.4, "egrelti_2_5", 0.70), (0.945, 7.2, "egrelti_2_0", 0.60), (0.975, 8.9, "egrelti_2_3", 0.80), (1.0, 6.6, "egrelti_2_1", 0.62), (0.93, 6.0, "ot_5", 0.7), (0.855, 6.3, "ot_1", 0.7), (0.96, 10.4, "egrelti_2_4", 0.85), (0.90, 10.6, "egrelti_2_0", 0.80), (0.82, 11.0, "egrelti_2_3", 0.75), (0.99, 5.6, "ot_2", 0.7)):
    d = yon(x, 0.34); d = d / np.hypot(*d[:2]); p = goz + d * uzak; j, i = int((p[1] - P["kose"][1]) / P["adim"]), int((p[0] - P["kose"][0]) / P["adim"]); z = H[j, i] / 1000 if 0 <= i < P["en"] and 0 <= j < P["boy"] else None
    if z is None: print("yer yok", x, p.round(1)); continue
    if uzak < 40 and np.hypot(*(YOL - p[:2]).T).min() < 1.75: print("yolda", x, uzak); continue
    a = r.uniform(0, 6.283); c, s = np.cos(a) * boy, np.sin(a) * boy; m = [round(float(q), 5) for q in (c, -s, 0, p[0], s, c, 0, p[1], 0, 0, boy, z - 0.04)]; tepe = z + E[k]["boy"][2] * boy; v = 0.5 - ((np.array([p[0], p[1], tepe]) - goz) @ ust / ((np.array([p[0], p[1], tepe]) - goz) @ f)) / (2 * 0.2885)
    Y[k].append(m); koy.setdefault(k, []).append(m); print(k, p[:2].round(1), "yer", round(float(z), 2), "tepesi karede y", round(float(v), 3))
Y["_ort"] = koy; json.dump(Y, open(S + "yerler.json", "w"))
