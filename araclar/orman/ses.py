"""ses.py: the forest road's own sounds for the game, out of free recordings and the three made for it (docs/KAYNAKLAR.md): the wind that goes on in the trees, laid so that end and beginning
meet, and one file with all that sounds once, with a table of where each lies in it. The library is KARASU_KAYNAK/ses; what comes out goes to KARASU_CALISMA/canli/public/yol/ses."""
import json
import math
import os
import subprocess
from functools import cache
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfiltfilt

R = 48000
KITAPLIK, CIKTI = Path(os.environ["KARASU_KAYNAK"]) / "ses", Path(os.environ["KARASU_CALISMA"]) / "canli" / "public" / "yol" / "ses"


def db(v):
    return 10 ** (v / 20)


@cache
def oku(ad, kanal=1):
    yol = KITAPLIK / "yol_uretim" / f"{ad}.wav" if ad.isalpha() else KITAPLIK / f"bigsoundbank_{ad}" / f"{ad}.wav"
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-ac", str(kanal), "-ar", str(R), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(d, np.float32).reshape(-1, kanal).copy()


def bant(x, alt=None, ust=None, kat=2):
    if alt:
        x = sosfiltfilt(butter(kat, alt, "highpass", fs=R, output="sos"), x, axis=0)
    if ust:
        x = sosfiltfilt(butter(kat, ust, "lowpass", fs=R, output="sos"), x, axis=0)
    return x.astype(np.float32)


def kes(x, bas, son, giris=0.02, cikis=0.12):
    x = x[int(max(bas, 0) * R) : int(son * R), 0].copy()
    a, b = min(int(giris * R), len(x) // 2), min(int(cikis * R), len(x) // 2)
    x[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def yukselt(x, v=-20):
    """As loud as v at its loudest tenth of a second, and no point of it over -1.5 dB."""
    e = np.sqrt(uniform_filter1d(x.astype(np.float64) ** 2, 4800).max())
    x = x * db(v) / max(e, 1e-9)
    return x * min(1, db(-1.5) / np.abs(x).max())


def halka(x, sure, gecis=2.0):
    """So many seconds of a sound whose end runs into its own beginning."""
    n, k = int(sure * R), int(gecis * R)
    w = np.sin(np.linspace(0, np.pi / 2, k)).reshape(-1, 1)
    y = x[:n].copy()
    y[:k] = x[:k] * w + x[n : n + k] * w[::-1]
    return y


def yaz(ad, x, hiz):
    x = x.reshape(len(x), -1)
    f = CIKTI / f"{ad}.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(R), "-ac", str(x.shape[1]), "-i", "-", "-c:a", "aac", "-b:a", hiz, "-movflags", "+faststart", str(f)], input=x.astype(np.float32).tobytes(), check=True)
    print(f"{ad:8s} {len(x) / R:6.2f} s  tepe {20 * math.log10(np.abs(x).max()):6.1f} dB  etkin {20 * math.log10(np.sqrt((x**2).mean())):6.1f} dB  {f.stat().st_size / 1024:6.0f} KB")


CIKTI.mkdir(parents=True, exist_ok=True)
esen = halka(bant(oku("0904", 2)[60 * R :], 90, 5200), 28)
yaz("ruzgar", esen * db(-26) / np.sqrt((esen**2).mean()), "112k")

YAPRAK = ((1.77, 2.06), (5.30, 5.54), (7.09, 7.50), (7.81, 8.19), (12.45, 12.65), (14.06, 14.51), (15.30, 15.51), (18.14, 18.62), (22.64, 22.89), (26.82, 27.04), (28.36, 28.64), (31.02, 31.30), (45.11, 45.54), (49.36, 49.74), (57.41, 57.67))
DAL = ((0.14, 0.68), (2.15, 2.77), (3.97, 4.50), (5.43, 5.92), (8.25, 8.88), (12.06, 12.53), (13.66, 14.02))
AGAC = ((5.7, 8.7), (15.4, 16.4), (31.2, 32.0), (69.7, 71.3), (111.7, 114.3), (136.0, 137.0))  # wood on wood, high up in the wind
sesler = {
    "yaprakta": [yukselt(bant(kes(oku("0137"), a - 0.05, b + 0.14, 0.03, 0.12), 110, 6000)) for a, b in YAPRAK],
    "dal": [yukselt(bant(kes(oku("1301"), a - 0.03, b + 0.10), 120, 8000)) for a, b in DAL],
    "agac": [yukselt(bant(kes(oku("1051"), a - 0.15, b + 0.35, 0.15, 0.35), 170, 5200)) for a, b in AGAC],
    # the three made for this road: the breath of all of them through wet cloth, a shroud that creeps through mud, a neck that turns
    "nefes": [yukselt(bant(kes(oku("nefes"), 0, len(oku("nefes")) / R, 0.4, 0.8), 90, 7000), -22)],
    "surunme": [yukselt(bant(kes(oku("surunme"), 0, len(oku("surunme")) / R, 0.2, 0.6), 70, 7500), -22)],
    "boyun": [yukselt(bant(kes(oku("boyun"), 0, len(oku("boyun")) / R, 0.02, 0.4), 90, 9000), -20)],
}
ip = bant(oku("3426"), 160, 6000)
g = np.sqrt(uniform_filter1d(ip[:, 0].astype(np.float64) ** 2, R))
yerler = []
for i in np.argsort(-g[R:-R])[::20] + R:  # the rope where it creaks most, four times a second and a half
    if all(abs(i - j) > 2 * R for j in yerler):
        yerler.append(int(i))
    if len(yerler) == 4:
        break
sesler["ip"] = [yukselt(kes(ip, i / R - 0.75, i / R + 0.75, 0.12, 0.25)) for i in yerler]
bosluk, dizi, tablo, an = np.zeros(int(0.12 * R), np.float32), [np.zeros(int(0.1 * R), np.float32)], {}, 0.1
for ad, xs in sesler.items():
    tablo[ad] = []
    for x in xs:
        tablo[ad].append([round(an, 4), round(len(x) / R, 4)])
        dizi += [x.astype(np.float32), bosluk]
        an += (len(x) + len(bosluk)) / R
yaz("yol", np.concatenate(dizi) * db(-8), "128k")
(CIKTI / "yol.json").write_text(json.dumps(tablo), encoding="utf-8")
print({ad: len(v) for ad, v in tablo.items()})
