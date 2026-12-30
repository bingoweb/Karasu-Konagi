"""kart_doldur.py <in folder> <out folder> [sheet.png]: fills the plants' pictures (kart_cek.ts) outward past their edges, so that no black creeps in where they are read more coarsely, and writes kart_<family>_{a,b}.bin and .json. Can be run again."""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
G, C = Path(sys.argv[1]), Path(sys.argv[2]); sayfa = []
for f in sorted(G.glob("kart_*.json")):
    J = json.loads(f.read_text(encoding="utf-8")); en, boy, kat = J["en"], J["boy"], J["yan"] * len(J["turler"]); ad = f.stem
    P = [np.fromfile(G / f"{ad}_{p}.ham", np.uint8).reshape(kat, boy, en, 4).astype(np.float32) for p in "ab"]
    for x in P:
        dolu = (x[..., 3] > 0).astype(np.float32); renk = x[..., :3] * dolu[..., None]
        for _ in range(24):
            top, say = np.zeros_like(renk), np.zeros_like(dolu)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): top += np.roll(renk, (dy, dx), (1, 2)); say += np.roll(dolu, (dy, dx), (1, 2))
            yeni = (dolu == 0) & (say > 0); renk[yeni] = top[yeni] / say[yeni][:, None]; dolu[yeni] = 1
        orta = np.array([(renk[k] * (x[k, ..., 3:] > 0)).sum((0, 1)) / max((x[k, ..., 3] > 0).sum(), 1) for k in range(kat)]); bos = dolu == 0; renk[bos] = np.broadcast_to(orta[:, None, None], renk.shape)[bos]; x[..., :3] = renk
    for p, x in zip("ab", P): np.round(x).clip(0, 255).astype(np.uint8).tofile(C / f"{ad}_{p}.bin")
    shutil.copy2(f, C / f.name); print("LEVHA", ad, kat, f"{en}x{boy}", "dolu", round(float((P[0][..., 3] > 127).mean()), 3), round(4 * kat * en * boy / 1e6, 1), "MB", flush=True)
    for t in (0, len(J["turler"]) // 2, len(J["turler"]) - 1):
        sira = []
        for k in (0, 1, 2): i = t * J["yan"] + k * 2; a = P[0][i, ..., 3:] / 255; sira += [P[0][i, ..., :3] * a + 60 * (1 - a), P[1][i, ..., :3] * a + 60 * (1 - a)]
        sayfa.append(np.pad(np.concatenate(sira, 1), ((0, 160 - boy), (0, 6 * 192 - 6 * en), (0, 0))))
if len(sys.argv) > 3: Image.fromarray(np.concatenate(sayfa).clip(0, 255).astype(np.uint8)).save(sys.argv[3])
