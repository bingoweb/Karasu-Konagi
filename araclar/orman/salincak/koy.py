"""koy.py: the hollow dead tree and the empty swing on its limb go among the road's things; what grew where the feet have scraped, and in the trunk, is taken out. Can be run again."""
import os
import json, shutil, sys
from pathlib import Path
import numpy as np
S = Path(os.environ["KARASU_CALISMA"]); Y = S / "canli/public/yol"; N = S / "canli/public/n"; P = S / "orman/salincak/paket"
ONCE = S / "orman/salincak/once"  # the places as they were before the swing came: every run starts from them
if not ONCE.exists():
    ONCE.mkdir()
    for f in ("yerler.json", "esya.json"): shutil.copy2(Y / f, ONCE / f)
E, Q = (json.loads((ONCE / f).read_text(encoding="utf-8")) for f in ("esya.json", "yerler.json"))
H = json.loads((Y / "yol_ham.json").read_text(encoding="utf-8")); Z = np.fromfile(Y / "yol_yuk.bin", np.int16).reshape(1460, 800) / 1000
def yuk(p):
    x, y = (p[0] + 61.95) / 0.1, (p[1] + 13.95) / 0.1; i, j = int(y), int(x); u, v = x - j, y - i
    return float((Z[i, j] * (1 - u) + Z[i, j + 1] * u) * (1 - v) + (Z[i + 1, j] * (1 - u) + Z[i + 1, j + 1] * u) * v)
s, sol = 38.6, -1.95; P1, P2, ZE, YERDEN = np.array([1.38, 0.72]), np.array([1.80, 0.55]), 4.3225, 4.255  # as in kur.py
C, T = np.array(H["C"], float)[:, :2], np.array(H["T"], float)[:, :2]; T /= np.linalg.norm(T, axis=1)[:, None]; k = s / H["her"]; i = int(k); c = C[i] + (C[i + 1] - C[i]) * (k - i); t = T[i]; n = np.array([-t[1], t[0]])
W = c + n * sol; d = (P2 - P1) / np.linalg.norm(P2 - P1); m = (P1 + P2) / 2; co, si = d @ n, d[0] * n[1] - d[1] * n[0]; R = np.array([[co, -si], [si, co]]); A = W - R @ m; eksen = yuk(W) + YERDEN; taban = eksen - ZE
Q["olu_agac"] = [[co, -si, 0, float(A[0]), si, co, 0, float(A[1]), 0, 0, 1, taban]]; Q["salincak"] = [[float(n[0]), float(-t[0]), 0, float(W[0]), float(n[1]), float(-t[1]), 0, float(W[1]), 0, 0, 1, eksen]]
E["olu_agac"] = json.loads((N / "esya.json").read_text(encoding="utf-8"))["olu_agac"]; E["salincak"] = json.loads((P / "esya.json").read_text(encoding="utf-8"))["salincak"]
for f in N.glob("e_olu_agac*"): shutil.copy2(f, Y / f.name)
shutil.copy2(N / 'odun_ince.bin', Y / 'odun_ince.bin')
for f in P.glob("e_salincak*"):
    if "_asil" not in f.name: shutil.copy2(f, Y / f.name)
print("KOY govde", A.round(3), "taban", round(taban, 3), "yer", round(yuk(A), 3), "eksen", W.round(4), round(eksen, 4), "yone", t.round(4))
# how far the trunk's foot stands in the ground or over it, all round
e = E["olu_agac"]; b = e["duzeyler"][0]; ham = (Y / "e_olu_agac.bin").read_bytes(); q = np.frombuffer(ham, np.uint16, b["nokta"] * 6, b["yer"]).reshape(-1, 6)[:, :3] / 65535 * e["boy"] + e["kose"]; w = np.c_[q[:, :2] @ R.T + A, q[:, 2] + taban]; dip = w[q[:, 2] < 0.5]; a = np.arctan2(dip[:, 1] - A[1], dip[:, 0] - A[0])
for g in range(8):
    x = dip[(a >= -np.pi + g * np.pi / 4) & (a < -np.pi + (g + 1) * np.pi / 4)]
    if len(x): x = x[np.argmin(x[:, 2])]; print("KOY dip", g, "en alt", round(float(x[2] - yuk(x)), 3), "uzak", round(float(np.hypot(*(x[:2] - A))), 2))
# what stood in the way
son = {}
for ad, L in list(Q.items()):
    if ad.startswith("_") or not ad.split("_")[0] in ("ot", "cim", "cali", "yosun", "dalcik", "ince", "egrelti"): continue
    kal = []
    for M in L:
        p = np.array([M[-9], M[-5]]); u = p - W; ileri, yan = u @ t, u @ n; cim = ad.startswith(("cim", "yosun"))
        cik = (abs(yan) < 0.55 and -2.7 < ileri < 1.65 and not (cim and (abs(ileri) > 0.55 or abs(yan) > 0.3))) or np.linalg.norm(p - A) < (0.30 if cim else 0.42) or (ad.startswith("ot") and np.linalg.norm(p - [2.70, 25.44]) < 0.5) or (ad.startswith("cali") and min(np.linalg.norm(p - [3.30, 27.02]), np.linalg.norm(p - [3.81, 22.63])) < 0.3)
        if cik: son[ad] = son.get(ad, 0) + 1
        else: kal.append(M)
    Q[ad] = kal
print("KOY cikan", son)
for f, v in (("yerler.json", Q), ("esya.json", E)): (Y / f).write_text(json.dumps(v), encoding="utf-8")
