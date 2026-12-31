"""The fine skin of moss out of a real scan (ambientCG Moss002, CC0), laid over the baked stones wherever their own skin is green: r, g the slope, b how bright against what is round it, a how high.
yosun_ince.py <folder of the scan> <name> <out.bin> <px>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
klasor, ad, cikti, N = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
def oku(tur): return np.asarray(Image.open(klasor / f"{ad}_{tur}.jpg").convert("RGB").resize((N, N), Image.BOX), np.float32) / 255
def yay(a, s):
    f = np.fft.fftfreq(N); g = np.exp(-2 * (np.pi * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(a) * g)).astype(np.float32)
n = oku("NormalGL") * 2 - 1; z = np.maximum(n[..., 2], 0.25); egim = [e - yay(e, 90) for e in (n[..., 0] / z, -n[..., 1] / z)]
L = oku("Color") ** 2.2 @ np.array([0.2126, 0.7152, 0.0722], np.float32); oran = L / np.maximum(yay(L, 120), 1e-3); h = oku("Displacement")[..., 0]; h = np.clip((h - yay(h, 160)) / (2 * h.std() + 1e-6) * 0.5 + 0.5, 0, 1)
print("egim", [round(float(e.std()), 3) for e in egim], "oran", np.percentile(oran, [2, 50, 98]).round(2))
(np.stack([np.clip(egim[0] / 3 + 0.5, 0, 1), np.clip(egim[1] / 3 + 0.5, 0, 1), np.sqrt(np.clip(oran / 3, 0, 1)), h], -1) * 255 + 0.5).astype(np.uint8).tofile(cikti)
