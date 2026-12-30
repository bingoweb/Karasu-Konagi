"""ses.py: what sounds in the graveyard only, out of two free recordings (docs/KAYNAKLAR.md): earth that trickles down a wall, a shovelful that falls on earth, a few stones that roll after it.
The library is KARASU_KAYNAK/ses; what comes out goes to KARASU_CALISMA/canli/public/mezar/ses. Wind, steps, wood and rope are the road's, water and breath the shore's."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "orman" / "ortak"))
from ses_kes import R, bant, diz, kes, oku, yukselt

CIKTI = Path(os.environ["KARASU_CALISMA"]) / "canli" / "public" / "mezar" / "ses"
CIKTI.mkdir(parents=True, exist_ok=True)
assert R == 48000
diz(CIKTI, "mezar", {
    "akar": [yukselt(bant(kes(oku("1305"), a, b, 0.25, 0.5), 220, 9000), -22) for a, b in ((1.9, 3.0), (6.95, 8.6), (12.45, 14.6), (16.75, 18.3), (25.0, 26.6))],
    "kurek": [yukselt(bant(kes(oku("1305"), a, b, 0.01, 0.45), 45, 4200)) for a, b in ((16.2, 17.7), (19.9, 21.6), (24.35, 25.5), (28.6, 30.4), (38.85, 40.3))],
    "tas": [yukselt(bant(kes(oku("1022"), a, b, 0.01, 0.3), 120, 5200)) for a, b in ((4.6, 5.3), (8.2, 9.2), (22.0, 23.1), (23.4, 24.7), (26.35, 27.3))],
})
