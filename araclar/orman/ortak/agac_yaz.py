"""The trees' pictures and places for the browser: uv run --with numpy --with pillow python -I -X utf8 agac_yaz.py <envanter.json> <folder of agac_resim.py> <out>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

inv, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
KINDS = {"pine_tree_01_a": "cam_a", "pine_tree_01_b": "cam_b", "pine_tree_01_c": "cam_c", "fir_tree_01_a": "goknar_a", "fir_tree_01_c": "goknar_c"}
order = list(KINDS.values())
say = [json.loads((src / f"{k}.json").read_text(encoding="utf-8")) for k in order]
W, H, N = say[0]["en"], say[0]["boy"], say[0]["yan"]
for part in "ab":
    layers = []
    for k in order:
        px = np.asarray(Image.open(src / f"{k}_{part}.png"))
        layers += [px[:, j * W:(j + 1) * W] for j in range(N)]
    np.stack(layers).astype(np.uint8).tofile(out / f"agac_{part}.bin")
e = json.loads(Path(inv).read_text(encoding="utf-8"))
M = lambda t: np.vstack([np.array(t[3], float).reshape(3, 4), [0, 0, 0, 1]])
shore = np.linalg.inv(M(next(t for t in e["things"] if t[0] == "KIYI_camur")))
places, lean = [], []
for t in e["things"]:
    kind = next((v for k, v in KINDS.items() if (t[2] or "").startswith(k)), None)
    if not kind or t[4] or not t[0].startswith(("agac", "KIYI_karsi_agac")):
        continue
    m = shore @ M(t)
    s = float(np.cbrt(np.linalg.det(m[:3, :3])))
    r = m[:3, :3] / s
    a = np.arctan2(r[1, 0] - r[0, 1], r[0, 0] + r[1, 1])
    lean.append(np.degrees(np.arccos(np.clip(r[2, 2], -1, 1))))
    places.append([*np.round(m[:3, 3], 3).tolist(), round(float(np.cos(a)), 5), round(float(np.sin(a)), 5), round(s, 4), order.index(kind)])
(out / "agac.json").write_text(json.dumps({"en": W, "boy": H, "yan": N, "turler": [{"ad": k, "r": round(d["r"], 3), "z0": round(d["z0"], 3), "z1": round(d["z1"], 3)} for k, d in zip(order, say)], "yerler": places}), encoding="utf-8")
d = np.array([np.hypot(p[0], p[1] - 2) for p in places])
print("AGAC yer", len(places), "eğik en çok", round(max(lean), 1), "ölçek", round(min(p[5] for p in places), 2), round(max(p[5] for p in places), 2), "en yakınlar", np.sort(d)[:12].round(1).tolist(), [(q.name, round(q.stat().st_size / 1e6, 1)) for q in out.glob("agac*")])
