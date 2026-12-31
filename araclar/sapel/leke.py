"""leke.py -- run after the bake: the stains on the coffin ran down in edges as if cut with a knife; water soaks into wood. What is broad in its colour is made soft, the grain of the wood stays. The same for how wet it is, and the ropes lose their glitter: hemp that has hung in the rain is all of one dull colour."""
import os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
O = Path(os.environ["KARASU_CALISMA"] + "/canli/public/sapel"); P = Path(os.environ.get("PAKET", os.environ["KARASU_CALISMA"] + "/sapel/paket"))  # the skins as they were baked; yer.py lays them down anew each time, so this runs after it
for ad in ("tabut", "tabut_kapak"):
    y = P / f"e_{ad}_renk.jpg"
    a = (np.asarray(Image.open(y).convert("RGB")).astype(np.float32) / 255) ** 2.2 + 1e-4; l = np.log(a.mean(-1)); s = a.shape[0] / 2048
    ince = l - gaussian_filter(l, 2.5 * s); genis = 0.8 * gaussian_filter(l, 5 * s) + 0.2 * gaussian_filter(l, 26 * s); egri = gaussian_filter(l, 70 * s); orta_ = float(np.median(egri[a.mean(-1) > 0.003])); yeni = orta_ + 0.35 * (egri - orta_) - 0.12 + (1.0 if ad == 'tabut' else 0.45) * (genis - egri) + 1.6 * np.clip(l - gaussian_filter(l, 7 * s), -0.3, 0.26); keskin = np.abs(l - gaussian_filter(l, 13 * s)) > 1.6; yeni = np.where(keskin, l, yeni); b = a * np.exp(np.clip(yeni - l, -1.5, 1.5))[..., None]
    b *= (0.30 + 0.70 * np.clip(np.asarray(Image.open(P / f"e_{ad}_mat.jpg").convert("RGB").resize(a.shape[1::-1]))[..., 1] / 255, 0, 1) ** 1.5)[..., None]  # damp stays longest in the joints
    Image.fromarray((np.clip(b - 1e-4, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(O / f"e_{ad}_renk.jpg", quality=93, subsampling=0); print("LEKE", ad, a.shape, "dokunulmayan", round(float(keskin.mean()), 3))
def al(ad):
    y = P / f"e_{ad}.jpg"
    return np.asarray(Image.open(y).convert("RGB")).astype(np.float32) / 255
def yaz(ad, a): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(O / f"e_{ad}.jpg", quality=94, subsampling=0)
for ad in ("tabut", "tabut_kapak"):
    a = al(f"{ad}_mat"); s = a.shape[0] / 2048; a = a.copy(); a[..., 0] = 0.75 * gaussian_filter(a[..., 0], 9 * s) + 0.25 * a[..., 0]; yaz(f"{ad}_mat", a)
for ad in ("tabut_bag", "havada_ip", *(f"ipler_{k}" for k in range(1, 8))):
    a = al(f"{ad}_renk") ** 2.2; l = a.mean(-1, keepdims=True); orta = np.array([1.22, 1.0, 0.74]) * float(np.median(l)) * 1.15; g = np.clip((l / np.median(l)) ** 1.7, 0.12, 1.9); yaz(f"{ad}_renk", (orta * g) ** (1 / 2.2)); b = al(f"{ad}_mat").copy(); b[..., 0] = np.maximum(b[..., 0], 0.9); yaz(f"{ad}_mat", b); print("IP", ad, orta.round(4))
for ad in [f"mumlar_{k}" for k in range(1, 8)] + [f"mum_{k}" for k in range(1, 5)]:  # one tallow for all: what ran down is what the candles were
    a = al(f"{ad}_renk") ** 2.2; l = a.mean(-1, keepdims=True); m = float(np.median(l)); g = np.clip((np.maximum(l, 1e-5) / m) ** 0.5, 0.45, 1.3); yaz(f"{ad}_renk", (np.array([0.27, 0.22, 0.145]) * g) ** (1 / 2.2)); b = al(f"{ad}_mat").copy(); kir = gaussian_filter(np.random.default_rng(3).normal(size=g.shape[:2]), 22); kir = np.clip(kir / kir.std() * 0.6 + 0.45, 0, 1) * 0.85; c = np.array([0.27, 0.22, 0.145]) * g * (0.35 + 0.65 * b[..., 1:2] ** 1.6); yaz(f"{ad}_renk", np.clip(c * (1 - kir[..., None]) + c * np.array([0.34, 0.26, 0.17]) * kir[..., None], 0, 1) ** (1 / 2.2)); b[..., 0] = np.clip(b[..., 0] + 0.1 + 0.25 * kir, 0.42, 0.85); yaz(f"{ad}_mat", b)
print("MUM tek renk")
