"""dal_kalin.py <packed e_dilek_agac.bin as it came from the packing> <mm>: a twig that carries a wet rag is as thick as a pencil: the whole tree is let out along its own normals by so much. On the trunk nobody sees it; the twigs no longer vanish against the fog. Always from the untouched file."""
import os
import json, sys, numpy as np
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; E = json.load(open(Y + "esya.json")); e = E["dilek_agac"]; b = bytearray(open(sys.argv[1], "rb").read()); mm = float(sys.argv[2]) / 1000; D = e.setdefault("ilk_kutu", [e["kose"], e["boy"]]); kose, boy = np.array(D[0]), np.array(D[1]); k2, b2 = kose - mm * 1.5, boy + mm * 3
for d in e["duzeyler"]:
    n = np.frombuffer(b, np.uint16, d["nokta"] * 6, d["yer"]).reshape(-1, 6); w = n[:, 3].astype(int); a, c = (w & 255) / 255 * 2 - 1, (w >> 8) / 255 * 2 - 1; z = 1 - np.abs(a) - np.abs(c); t = np.clip(-z, 0, 1); v = np.stack([a - np.sign(a) * t, c - np.sign(c) * t, z], -1); v /= np.linalg.norm(v, axis=1, keepdims=True)
    p = n[:, :3] / 65535 * boy + kose + v * mm; n[:, :3] = np.round(np.clip((p - k2) / b2, 0, 1) * 65535); print("duzey", d["ucgen"], "nokta", len(n))
e["kose"], e["boy"] = k2.tolist(), b2.tolist(); open(Y + "e_dilek_agac.bin", "wb").write(b); json.dump(E, open(Y + "esya.json", "w")); print("KALIN", mm)
