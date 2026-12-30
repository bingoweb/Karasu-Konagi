"""ses_kes.py: how a place's sounds are cut out of the library KARASU_KAYNAK/ses: one after another into one file, with a table of where each lies in it."""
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
KITAPLIK = Path(os.environ["KARASU_KAYNAK"]) / "ses"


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


def yaz(cikti, ad, x, hiz):
    x = x.reshape(len(x), -1)
    f = cikti / f"{ad}.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(R), "-ac", str(x.shape[1]), "-i", "-", "-c:a", "aac", "-b:a", hiz, "-movflags", "+faststart", str(f)], input=x.astype(np.float32).tobytes(), check=True)
    print(f"{ad:8s} {len(x) / R:6.2f} s  tepe {20 * math.log10(np.abs(x).max()):6.1f} dB  etkin {20 * math.log10(np.sqrt((x**2).mean())):6.1f} dB  {f.stat().st_size / 1024:6.0f} KB")


def diz(cikti, ad, sesler):
    """All that sounds once in a place: `ad`.m4a and `ad`.json."""
    bosluk, dizi, tablo, an = np.zeros(int(0.12 * R), np.float32), [np.zeros(int(0.1 * R), np.float32)], {}, 0.1
    for ne, xs in sesler.items():
        tablo[ne] = []
        for x in xs:
            tablo[ne].append([round(an, 4), round(len(x) / R, 4)])
            dizi += [x.astype(np.float32), bosluk]
            an += (len(x) + len(bosluk)) / R
    yaz(cikti, ad, np.concatenate(dizi) * db(-8), "128k")
    (cikti / f"{ad}.json").write_text(json.dumps(tablo), encoding="utf-8")
    print({ne: len(v) for ne, v in tablo.items()})
