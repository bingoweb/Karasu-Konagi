"""The fine skin of weathered granite out of a real scan: what lies between a grain and a hand's breadth, laid over the baked stones, whose own skin ends at some two millimetres.
tas_ince.py <folder of the scan> <name> <out.bin> <px>: r, g the slope along the picture's columns and rows, b how bright against what is round it, a how yellow (lichen) or blue (bare stone) it is."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
klasor, ad, cikti, N = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
def oku(tur, ek="jpg"):
    return np.asarray(Image.open(klasor / f"{ad}_{tur}_4k.{ek}").convert("RGB").resize((N, N), Image.BOX), np.float32) / 255
def yay(a, s):  # round the corner it goes on: the scan repeats
    f = np.fft.fftfreq(N); g = np.exp(-2 * (np.pi * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g)).astype(np.float32)
n = oku("nor_gl") * 2 - 1; z = np.maximum(n[..., 2], 0.25); egim = [n[..., 0] / z, -n[..., 1] / z]
egim = [e - yay(e, 70) for e in egim]
r = oku("diff"); lin = np.where(r <= 0.04045, r / 12.92, ((r + 0.055) / 1.055) ** 2.4); L = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
oran = L / np.maximum(yay(L, 150), 1e-3); sari = ((lin[..., 0] + lin[..., 1]) / 2 - lin[..., 2]) / np.maximum(L, 0.01)
print("egim", [round(float(np.std(e)), 3) for e in egim], "oran", np.percentile(oran, [2, 50, 98]).round(2), "sari", np.percentile(sari, [2, 25, 50, 75, 98]).round(2), "renk", lin.reshape(-1, 3).mean(0).round(3))
c = np.stack([np.clip(egim[0] / 3 + 0.5, 0, 1), np.clip(egim[1] / 3 + 0.5, 0, 1), np.sqrt(np.clip(oran / 3, 0, 1)), np.clip(sari / 1.2, 0, 1)], -1)
(c * 255 + 0.5).astype(np.uint8).tofile(cikti); print(cikti, N * N * 4)
