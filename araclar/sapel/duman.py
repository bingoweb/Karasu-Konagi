"""duman.py -- run after mum_yap.py: the smoke of wicks just blown out. Six plumes out of one photograph (mum_dumani), each drawn straight along its own middle line, side by side on one sheet (duman.bin: R how thick); and where every wick ends and on which stone (fitil.json)."""
import json, os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, map_coordinates
S = os.environ["KARASU_CALISMA"]; K = os.environ["KARASU_KAYNAK"]; O = Path(S + "/canli/public/sapel")
A = np.asarray(Image.open(K + "/resim_uretim/mum_dumani.png").convert("L")).astype(np.float32) / 255; o = A.shape[1] / 1440; N = 1024; EN = N // 8; L = np.zeros((N, N), np.float32)
for k, x0 in enumerate((426, 543, 664, 787, 903, 1019)):
    alt = int(528 * o); m = float(x0 * o); orta = []
    for j in range(alt, -1, -1):  # up the plume: the middle of what is bright near where it was
        x = np.arange(max(0, int(m - 62 * o)), min(A.shape[1], int(m + 62 * o))); w = np.maximum(A[j, x] - 0.06, 0) ** 1.5; m = 0.93 * m + 0.07 * float((w * x).sum() / w.sum()) if w.sum() > 0.05 else m; orta.append(m)
    orta = gaussian_filter1d(np.array(orta), 24); v = np.linspace(0, alt, N); u = (np.arange(EN) + .5) / EN * 2 - 1; ox = np.interp(v, np.arange(alt + 1), orta); yar = 56 * o
    P = map_coordinates(A, [np.broadcast_to((alt - v)[:, None], (N, EN)), ox[:, None] + u[None] * yar], order=1); P = np.clip((P - 0.05) / 0.75, 0, 1) * np.clip((1 - abs(u)) / 0.25, 0, 1)[None]; P[:, :] *= np.clip(v / (6 * o), 0, 1)[:, None]; L[:, k * EN:(k + 1) * EN] = P
L[:, 6 * EN:] = L[:, 1 * EN:3 * EN][:, ::-1]
np.dstack([(L * 255 + .5).astype(np.uint8)] * 3 + [np.full((N, N), 255, np.uint8)]).tofile(O / "duman.bin"); Image.fromarray((L[::-1] * 255).astype(np.uint8)).save(S + "/ky/duman.png")
E = json.load(open(O / "esya.json")); Y = json.load(open(O / "yerler.json")); T = np.array([t["yer"] for t in json.load(open(O / "sapel.json"))["taslar"]]); F = []
for k in range(7):
    e = E[f"dikmum_{k}"]; q = e["duzeyler"][0]; P = np.frombuffer((O / f"e_dikmum_{k}.bin").read_bytes()[q["yer"]:q["yer"] + 12 * q["nokta"]], np.uint16).reshape(-1, 6)[:, :3] / 65535 * np.array(e["boy"]) + np.array(e["kose"]); uc = P[P[:, 2] > P[:, 2].max() - 0.0008].mean(0)
    for m in Y[f"dikmum_{k}"]: p = np.array(m[-12:], float).reshape(3, 4); p = p[:, :3] @ uc + p[:, 3]; F.append([int(np.linalg.norm(T - p, axis=1).argmin()) + 1, *[round(float(v), 4) for v in p]])
json.dump(F, open(O / "fitil.json", "w")); print("DUMAN", len(F), "fitil")
