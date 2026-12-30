"""ip_bag.py <public/mezar>: for every point of the open cord, between which two boards it hangs (counted from the first grave) and how far it would rise if it were drawn straight: e_ip_*_orta.bin.
Where it is wound round a board it stays as it is."""
import json
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np

V = Path(sys.argv[1])
kayit, mezarlar = json.loads((V / "esya.json").read_text(encoding="utf-8")), json.loads((V / "mezar.json").read_text(encoding="utf-8"))["mezarlar"]
parca = []
for q in range(8):
    k = kayit[f"ip_{q}"]
    n = k["duzeyler"][0]["nokta"]
    ham = np.frombuffer((V / f"e_ip_{q}.bin").read_bytes()[: n * 12], np.uint16).reshape(-1, 6)[:, :3]
    parca.append((ham / 65535 * np.array(k["boy"]) + np.array(k["kose"])).reshape(-1, 6, 3).mean(1))
c = np.concatenate(parca)  # the middles of its rings, each twice, in the order it was spun
bagli = []
for m in mezarlar:
    o = np.array(m["yer"][:2]) - np.array(m["u"]) * m["boy"] / 2
    for r in (0.5, 0.3, 0.2, 0.12, 0.12, 0.12, 0.12):  # to where its rings lie thickest: that is the board
        o = c[np.linalg.norm(c[:, :2] - o, axis=1) < r, :2].mean(0)
    i = np.flatnonzero(np.linalg.norm(c[:, :2] - o, axis=1) < 0.13)
    bagli.append((i[0], i[-1]))
kalkar, dilim = np.zeros(len(c)), np.full(len(c), 99.0)
for n, ((_, a), (b, _)) in enumerate(pairwise(bagli)):
    assert b > a, (n, a, b)
    x = c[a : b + 1]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x[:, :2], axis=0), axis=1))]
    kalkar[a : b + 1] = np.maximum(x[0, 2] + (x[-1, 2] - x[0, 2]) * s / s[-1] - x[:, 2], 0)
    dilim[a : b + 1] = n
print("ip kalkar, en cok", [round(float(kalkar[dilim == n].max()), 2) for n in range(39)])
i = 0
for q, x in enumerate(parca):
    o = np.zeros((len(x) * 6, 4), np.float32)
    o[:, 0], o[:, 1] = np.repeat(dilim[i : i + len(x)], 6), np.repeat(kalkar[i : i + len(x)], 6)
    (V / f"e_ip_{q}_orta.bin").write_bytes(o.tobytes())
    i += len(x)
