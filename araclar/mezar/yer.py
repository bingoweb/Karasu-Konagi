"""yer.py -- <ham folder> <envanter_orman.json> <orman public> <mezar public>: where everything stands behind the house: the graves, the water in them, the hanging lantern, clods, grass, ferns and trees; and what the
road's folder lends of plants and lanterns (hard links: nothing is written twice)."""
import json, math, os, sys
from pathlib import Path
import numpy as np
ham, env, yol, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
D = json.load(open(ham / "yer.json")); a = math.radians(-43.8); W = np.array([[math.cos(a), -math.sin(a), 0, -87.3], [math.sin(a), math.cos(a), 0, -100.0], [0, 0, 1, -5.62], [0, 0, 0, 1]]); I = np.linalg.inv(W)
kiyi = lambda x, y, z=1.0: (I @ np.array([x, y, z, 1.0]))[:3]
json.dump({"su": D["su"]}, open(out / "su.json", "w"))
N = {n[0]: n for n in D["nesne"]}; M = lambda ad: np.vstack([np.array(N[ad][2]).reshape(3, 4), [0, 0, 0, 1]])
G = []
LAKE = np.array([-140.0, -140.0])
for n, x, y, uzun, derin in D["mezarlar"]:
    c = np.load(ham / f"cukur_{n:02d}.npz"); p = c["p"][:, :2]; o = kiyi(x, y); u = I[:2, :2] @ (LAKE - [x, y]); u /= np.linalg.norm(u)
    C = np.cov((p - p.mean(0)).T); w, v = np.linalg.eigh(C); e = v[:, 1]; u = e if e @ u > 0 else -e      # the way its own length really lies
    G.append({"n": n, "yer": [round(float(q), 4) for q in o], "u": [round(float(q), 5) for q in u], "boy": uzun, "en": round(0.20 + 0.2968 * (uzun - 0.14), 3), "derin": derin})
f = M("MEZAR_fener_govde"); f[2, 3] += 0.30; s = M("MEZAR_kurek") @ np.array([0, 0.0075, 0.0475, 1.0]); aci = math.atan2(f[1, 0], f[0, 0])
KAY = np.vstack([np.array(N["MEZAR_kurek"][2]).reshape(3, 4), [0, 0, 0, 1]])[:3, 2] * -0.165; KUR = np.array([0.0450, 0.2966, 0.020]); KAY = KAY + KUR; f[:3, 3] += KAY; s = s + np.r_[KAY, 0]  # hung over the left leg of the print, where the water shows the flame to whoever stands at the foot
json.dump({"mezarlar": G, "fener": {"yer": f[:3, 3].round(4).tolist(), "aci": round(aci, 5), "ip": [round(float(f[0, 3]), 4), round(float(f[1, 3]), 4), round(float(s[2]) - 0.0187, 4)]}, "kamera": D["kamera"]}, open(out / "mezar.json", "w"))
print("fener", f[:3, 3].round(3), "ip", s.round(3), "aci", round(aci, 3), "son mezar", G[-1])
Y = {k: [] for k in ("fener", "fener_cam", "fener_kulp", "fener_halka")}; y0 = json.load(open(yol / "yerler.json"))
for k in Y: Y[k] = [y0[k][0], y0[k][1]]
CIM = {"Plane": 0, "Plane.003": 1, "Plane.021": 2, "Plane.096": 3, "Plane.123": 4, "Plane.129": 5}; bilinmeyen = {}
for ad, ag, m, yuz, kol in D["nesne"]:
    if not (ad.startswith(("arka_hasir", "arka_egrelti", "arka_obek"))): continue
    k = f"ot_{int(ag[-1]) + 5}" if "hasir_" in ag else f"ot_{ag[-1]}" if "obek_" in ag else ag if ag.startswith("egrelti_") else f"cim_{CIM[ag]}" if ag in CIM else None
    if k is None: bilinmeyen[ag] = bilinmeyen.get(ag, 0) + 1; continue
    Y.setdefault(k, []).append(m)
print("bitki", sum(len(v) for v in Y.values()), "bilinmeyen", bilinmeyen)
# trees: those of the wood behind and round about
AD = {"pine_tree_01_a": "cam_a", "pine_tree_01_b": "cam_b", "pine_tree_01_c": "cam_c", "fir_tree_01_a": "goknar_a", "fir_tree_01_b": "goknar_a", "fir_tree_01_c": "goknar_c"}
card = json.load(open(yol / "agac.json")); tur = [t["ad"] for t in card["turler"]]; yer = []; R = np.array([g["yer"][:2] for g in G]); orta = R.mean(0); T = []
for t in json.load(open(env, encoding="utf-8"))["things"]:
    k = next((v for a_, v in AD.items() if t[2].startswith(a_)), None)
    if t[1] == "MESH" and k and not t[4]: T.append((k, I @ np.vstack([np.array(t[3], float).reshape(3, 4), [0, 0, 0, 1]])))
yakin = 0; gor = set()
for k, m in T:
    q = m[:2, 3]; key = (round(q[0], 2), round(q[1], 2)); d = np.linalg.norm(R - q, axis=1).min(); w = W @ m[:, 3]
    if key in gor or np.linalg.norm(q - orta) > 150 or (-29 < w[0] < 37 and -23 < w[1] < 27.2): continue
    gor.add(key); o = float(np.linalg.norm(m[:3, 0]))
    if k in tur: yer.append([*(round(float(v), 3) for v in m[:3, 3]), round(m[0, 0] / o, 5), round(m[1, 0] / o, 5), round(o, 4), tur.index(k)])
    if d < 48: yakin += 1; [Y.setdefault(f"{k}_{p}", []).append([round(float(v), 5) for v in m[:3].ravel()]) for p in ("govde", "igne")]
card["yerler"] = yer; json.dump(card, open(out / "agac.json", "w")); print("agac", len(yer), "yakin", yakin)
es = json.load(open(yol / "esya.json")); kendi = json.load(open(out / "kendi.json")) if (out / "kendi.json").exists() else {}
E = {k: es[k] for k in Y if k in es}; E.update(kendi.get("esya", {})); Y.update(kendi.get("yerler", {})); [Y["fener_ipi"][0].__setitem__(q, Y["fener_ipi"][0][q] + float(KAY[q // 4])) for q in (3, 7, 11)]; Y["kurek"] = [[*k_[:-12], *(float(v_) + (float(KUR[q // 4]) if q % 4 == 3 else 0) for q, v_ in enumerate(k_[-12:]))] for k_ in Y["kurek"]]
for fam in ("ot", "cim", "egrelti"):  # kinds without a place still need an empty list
    for k in es:
        if k.startswith(fam + "_"): Y.setdefault(k, []); E[k] = es[k]
for k in ("goknar_c_govde", "goknar_c_igne", "cam_a_govde", "cam_a_igne", "cam_b_govde", "cam_b_igne", "cam_c_govde", "cam_c_igne", "goknar_a_govde", "goknar_a_igne"): Y.setdefault(k, []); E[k] = es[k]
json.dump(E, open(out / "esya.json", "w")); json.dump(Y, open(out / "yerler.json", "w"))
bag = 0
for p in yol.iterdir():
    n = p.name
    al = n in ("isiklar.json", "damla.bin", "odun_ince.bin") or n.startswith(("dal_ot", "dal_cim", "dal_cam", "dal_goknar", "govde_", "kabuk_cam", "kabuk_goknar", "kart_")) or (n.startswith("e_") and any(n.startswith(f"e_{k}.") or n.startswith(f"e_{k}_") for k in Y))
    if al and not (out / n).exists(): os.link(p, out / n); bag += 1
print("bag", bag, {k: len(v) for k, v in Y.items() if len(v) and not k.startswith(("ot_", "egrelti", "cim_"))})
