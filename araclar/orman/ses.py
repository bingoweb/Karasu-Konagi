"""ses.py: the forest road's own sounds for the game, out of free recordings and the three made for it (docs/KAYNAKLAR.md): the wind that goes on in the trees, laid so that end and beginning
meet, and one file with all that sounds once, with a table of where each lies in it. The library is KARASU_KAYNAK/ses; what comes out goes to KARASU_CALISMA/canli/public/yol/ses."""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).parent / "ortak"))
from ses_kes import R, bant, db, diz, halka, kes, oku, yaz, yukselt

CIKTI = Path(os.environ["KARASU_CALISMA"]) / "canli" / "public" / "yol" / "ses"

CIKTI.mkdir(parents=True, exist_ok=True)
esen = halka(bant(oku("0904", 2)[60 * R :], 90, 5200), 28)
yaz(CIKTI, "ruzgar", esen * db(-26) / np.sqrt((esen**2).mean()), "112k")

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
diz(CIKTI, "yol", sesler)
