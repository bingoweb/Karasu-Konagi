"""kendi.py -- <parca.json> <paket> <public>: where the graveyard's own things stand, and their meshes and skins beside the others."""
import json, shutil, sys
from pathlib import Path
par, pak, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); Y0 = json.load(open(par)); E = json.load(open(pak / "esya.json")); Y = json.load(open(pak / "ip_yer.json"))
ES = {"kesek_1": "kesek_0", "kesek_3": "kesek_2", "kesek_5": "kesek_4"}
for k, L in Y0.items(): Y.setdefault(ES.get(k, k), []).extend(L)
json.dump({"esya": {k: E[k] for k in Y}, "yerler": Y}, open(out / "kendi.json", "w"))
for p in pak.iterdir():
    if p.name.startswith("e_"):
        (out / p.name).unlink(missing_ok=True); shutil.copyfile(p, out / p.name)
for n in ("dal_oluip.bin", "dal_oluip_b.bin"):
    if not (out / n).exists(): shutil.copyfile(Path(sys.argv[4]) / n, out / n)
print("KENDI", {k: len(v) for k, v in Y.items()})
