"""bez_kes.py: the few rags at the far tip of the wish tree hang from twigs thinner than a hair, so from the road's end they float in the air. They are folded away into the point they were tied at, in every level. Works from copies it keeps; can be run again."""
import os
import json, shutil, sys
from pathlib import Path
import numpy as np
S = Path(os.environ["KARASU_CALISMA"]); Y = S / "canli/public/yol"; ONCE = S / "orman/dilek/once_bez"; ONCE.mkdir(exist_ok=True); E = json.loads((Y / "esya.json").read_text())
UC = np.array([(-1.319, 50.661), (-1.492, 50.684), (-2.476, 52.377), (-1.323, 50.370)])
for ad in ("dilek_caput", "dilek_bez"):
    f = Y / f"e_{ad}.bin"
    if not (ONCE / f.name).exists(): shutil.copy2(f, ONCE / f.name)
    A = np.fromfile(ONCE / f.name, np.uint8); O = np.fromfile(Y / f"e_{ad}_orta.bin", np.float32).reshape(-1, 4); bas = 0; e = E[ad]; say = []
    for d in e["duzeyler"]:
        n = d["nokta"]; q = A[d["yer"]:d["yer"] + n * 12].copy().view(np.uint16).reshape(-1, 6); o = O[bas:bas + n]; bas += n
        s = (np.linalg.norm(o[:, None, :2] - UC[None], axis=2) < 0.012).any(1); q[s, :3] = np.clip((o[s, :3] - np.array(e["kose"])) / np.array(e["boy"]) * 65535, 0, 65535).round().astype(np.uint16); A[d["yer"]:d["yer"] + n * 12] = q.view(np.uint8).reshape(-1); say.append(int(s.sum()))
    f.write_bytes(A.tobytes()); print("BEZ KES", ad, say)
