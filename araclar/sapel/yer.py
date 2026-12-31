"""yer.py -- <ham> <parca.json …> <envanter_orman.json> <paket> <road public> <public>: where everything stands on the chapel path: the stones and what lies on them, ferns, grass and trees; and what the road's folder
lends of plants and lanterns, the graves' of the ground's scans (hard links: nothing is written twice)."""
import json, math, os, shutil, sys
from pathlib import Path
import numpy as np
ham, *pars, env, pak, yol, out = [Path(x) for x in sys.argv[1:]]
D = json.load(open(ham / "yer.json")); a = math.radians(-43.8); W = np.array([[math.cos(a), -math.sin(a), 0, -87.3], [math.sin(a), math.cos(a), 0, -100.0], [0, 0, 1, -5.62], [0, 0, 0, 1]]); I = np.linalg.inv(W)
P = np.array(json.load(open(out / "yol.json"))["yol"]); H = json.load(open(out / "yuk.json")); U = np.fromfile(out / "yuk.bin", np.int16).reshape(H["boy"], H["en"]) / 1000
def yerden(x, y): i, j = int(round((x - H["kose"][0]) / H["adim"])), int(round((y - H["kose"][1]) / H["adim"])); return float(U[j, i]) if 0 <= i < H["en"] and 0 <= j < H["boy"] else None
Y0, K = {}, {}
for p in pars: j = json.load(open(p)); Y0.update(j["yerler"]); K.update(j["kutu"])
Y = {k: [list(m) for m in L] for k, L in Y0.items() if not k.startswith("basamak_")}
for k in range(1, 5):  # the four steps are the same two scanned blocks again
    Y["dtas_4" if k % 2 else "dtas_5"].append(Y0[f"basamak_{k}"][0])
y0 = json.load(open(yol / "yerler.json")); es = json.load(open(yol / "esya.json"))
for k in ("fener", "fener_cam", "fener_kulp", "fener_halka"): Y[k] = [y0[k][0], y0[k][1]]
N_ = {n[0]: n[2] for n in D["nesne"]}  # the seventh once more, where nobody carries it: across the middle of the way
for k, n in (("tabut", "SAPEL_havada_tabut"), ("tabut_sirik", "SAPEL_havada_tabut_siriklar"), ("tabut_bag", "SAPEL_havada_tabut_bag"), ("tabut_kapak", "SAPEL_havada_kapak")): Y[k].append([float(v) for v in N_[n]])
for m in Y["tabut_kapak"]: m[-1] -= 0.010  # the warped lid sits down over its rim: no light between them
bilinmeyen = {}; sig = 0; kay = []
for ad, ag, m, yuz, _ in D["nesne"]:
    if not ad.startswith(("sapel_egrelti", "sapel_ot")): continue
    k = f"ot_{int(ag[-1]) + 5}" if "hasir_" in ag else f"ot_{ag[-1]}" if "obek_" in ag else ag if ag.startswith("egrelti_") else None
    if k is None or k not in es: bilinmeyen[ag] = bilinmeyen.get(ag, 0) + 1; continue
    z = yerden(m[3], m[7]); m = list(m)
    if z is not None: kay.append(m[11] - z); m[11] = z - 0.03
    Y.setdefault(k, []).append(m)
print("bitki", sum(len(v) for k, v in Y.items() if k.startswith(("ot_", "egrelti"))), "bilinmeyen", bilinmeyen, "yerden", np.percentile(kay, [1, 50, 99]).round(3))
AD = {"pine_tree_01_a": "cam_a", "pine_tree_01_b": "cam_b", "pine_tree_01_c": "cam_c", "fir_tree_01_a": "goknar_a", "fir_tree_01_b": "goknar_a", "fir_tree_01_c": "goknar_c"}
card = json.load(open(yol / "agac.json")); tur = [t["ad"] for t in card["turler"]]; T = []
for ad, ag, m, *_ in D["nesne"]:
    k = next((v for q, v in AD.items() if ag.startswith(q)), None)
    if k and ad.startswith("agac_"): T.append((k, np.vstack([np.array(m).reshape(3, 4), [0, 0, 0, 1]]), 1))
for t in json.load(open(env, encoding="utf-8"))["things"]:
    k = next((v for q, v in AD.items() if t[2].startswith(q)), None)
    if t[1] == "MESH" and k and not t[4]: T.append((k, I @ np.vstack([np.array(t[3], float).reshape(3, 4), [0, 0, 0, 1]]), 0))
orta = P[:, :2].mean(0); yer, gor, yakin = [], set(), 0; SAPEL = np.array([60.0, 57.0])
for k, m, kendi in T:
    q = m[:2, 3]; key = (round(q[0], 1), round(q[1], 1)); d = np.linalg.norm(P[:, :2] - q, axis=1).min(); w = W @ m[:, 3]
    if key in gor or np.linalg.norm(q - orta) > 150 or (-29 < w[0] < 37 and -23 < w[1] < 27.2) or (d < 2.6 and not kendi) or (52 < w[0] < 72 and 53 < w[1] < 68): continue
    gor.add(key); o = float(np.linalg.norm(m[:3, 0])); z = yerden(*q)
    if z is not None: m[2, 3] = z - 0.06
    if k in tur: yer.append([*(round(float(v), 3) for v in m[:3, 3]), round(m[0, 0] / o, 5), round(m[1, 0] / o, 5), round(o, 4), tur.index(k)])
    if d < 48: yakin += 1; [Y.setdefault(f"{k}_{p}", []).append([round(float(v), 5) for v in m[:3].ravel()]) for p in ("govde", "igne")]
card["yerler"] = yer; json.dump(card, open(out / "agac.json", "w")); print("agac", len(yer), "yakin", yakin)
ke = json.load(open(pak / "esya.json")); E = {k: (ke[k] if k in ke else es[k]) for k in Y if k in ke or k in es}; print("agsiz", [k for k in Y if k not in E]); Y = {k: v for k, v in Y.items() if k in E}
for k in es:
    if k.startswith(("ot_", "cim_", "egrelti_", "goknar_", "cam_", "yosun_", "dalcik_", "ince_", "kok_", "kabukcuk_")) and k not in E: Y.setdefault(k, []); E[k] = es[k]
json.dump(E, open(out / "esya.json", "w")); json.dump(Y, open(out / "yerler.json", "w"))
for p in pak.iterdir():
    if p.name.startswith("e_"): (out / p.name).unlink(missing_ok=True); shutil.copyfile(p, out / p.name)
bag = 0
for p in yol.iterdir():
    n = p.name; al = n in ("isiklar.json", "damla.bin", "odun_ince.bin") or n.startswith(("dal_", "govde_", "kabuk_", "kart_")) or (n.startswith("e_") and any(n.startswith(f"e_{k}.") or n.startswith(f"e_{k}_") for k in Y if k in es and k not in ke))
    if al and not (out / n).exists(): os.link(p, out / n); bag += 1
for n in ("zemin_renk.bin", "zemin_bicim.bin"):
    if not (out / n).exists(): os.link(yol.parent / "mezar" / n, out / n); bag += 1
json.dump({"taslar": [{"yer": [m[3], m[7], m[11]], "aci": round(math.atan2(m[4], m[0]), 5)} for m in [Y0["dtas_1"][0], Y0["dtas_2"][0], Y0["dtas_3"][0], Y0["dtas_4"][0], Y0["dtas_1"][1], Y0["dtas_2"][1], Y0["dtas_3"][1]]], "havada": [round(float(N_["SAPEL_havada_tabut"][q]), 4) for q in (3, 7, 11)], "fener": [round(float(v), 4) for v in (I @ np.array([26.09, 30.6, 0.6, 1]))[:3]], "kamera": D["kamera"]}, open(out / "sapel.json", "w"))
print("bag", bag, {k: len(v) for k, v in Y.items() if len(v) and not k.startswith(("ot_", "egrelti", "cim_"))})
