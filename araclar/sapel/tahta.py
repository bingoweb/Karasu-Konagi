"""tahta.py -- once: eight boards cut out of a scanned wall of weathered planks (Poly Haven, weathered_brown_planks), without the gaps between them, one below the other: tahta_renk.bin (colour, roughness) and tahta_bicim.bin (which way the skin leans along and across the board, how deep)."""
import os
from pathlib import Path
import numpy as np
from PIL import Image
K = Path(os.environ["KARASU_KAYNAK"] + "/materials/weathered_brown_planks"); O = Path(os.environ["KARASU_CALISMA"] + "/canli/public/sapel")
al = lambda ad, kip="RGB": np.asarray(Image.open(K / f"weathered_brown_planks_{ad}").convert(kip).resize((2048, 2048), Image.LANCZOS)).astype(np.float32) / 255
c, no, ro, ao = al("diff_4k.jpg"), al("nor_gl_4k.jpg") * 2 - 1, al("rough_4k.jpg")[..., 0], al("ao_4k.jpg")[..., 0]
s = (c.mean(-1) * ao).mean(1); s = s - np.convolve(np.r_[s[-40:], s, s[:40]], np.ones(81) / 81, "valid"); ek = []
for i in np.argsort(s):
    if all(min(abs(i - j), 2048 - abs(i - j)) > 90 for j in ek): ek.append(int(i))
    if len(ek) == 13: break
ek.sort(); gen = [(b - a, a) for a, b in zip(ek, ek[1:])]; print("TAHTA ekler", ek, "genislik", [g for g, _ in gen])
sec = [a for g, a in gen if 110 < g < 210][:8]; assert len(sec) == 8; R, B = np.zeros((2048, 2048, 4), np.uint8), np.zeros((2048, 2048, 4), np.uint8)
for k, a in enumerate(sec):
    g = dict((a_, g_) for g_, a_ in gen)[a]; y0, y1 = a + 7, a + g - 7
    ol = lambda t: np.asarray(Image.fromarray(t[y0:y1].astype(np.float32)).resize((2048, 256), Image.BICUBIC)); d = slice(k * 256, k * 256 + 256)
    renk = np.stack([ol(c[..., q]) for q in range(3)] + [ol(ro)], -1); m = renk[..., :3].mean(-1).mean(); renk[..., :3] *= (0.34 / m) ** 0.6; R[d] = np.clip(renk * 255 + .5, 0, 255)
    nz = np.maximum(no[..., 2], .2); B[d] = np.clip(np.stack([ol(no[..., 0] / nz) * .5 + .5, ol(-no[..., 1] / nz) * .5 + .5, ol(ao), np.full((256, 2048), 1.)], -1) * 255 + .5, 0, 255)
(O / "tahta_renk.bin").write_bytes(R.tobytes()); (O / "tahta_bicim.bin").write_bytes(B.tobytes()); Image.fromarray(R[..., :3]).resize((1024, 1024)).save(os.environ["KARASU_CALISMA"] + "/ky/tahta.png")
