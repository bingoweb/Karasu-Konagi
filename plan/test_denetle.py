"""Tests for plan/denetle.py (K5): one valid fixture plus one mutation per rule code."""

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

import denetle
import geometri

HIKAYE_METNI = """# Hikâye (test)

## 6. Kişiler

| 99 — Bu satır §7 dışındadır |

## 7. Mekânlar

### 7a. İlk bölüm

| Mekân | Not |
|---|---|
| 01 Avlu | 7a satırı em tire kullanmaz |

### 7b. Bütün mekânlar

| Kimlik / mekân | Not |
|---|---|
| 01 — Avlu | a |
| 02 — Kuyu | b |
| 07 — Taşlık | c |
| 09 — Hizmetkâr odası | d |
| 12 — Sofa | e |
| 13 — Başoda | f |
| 24 — Cihannüma | g |

## 8. İpuçları

## 9. Olaylar

| Olay | Mekân | Tetik |
|---|---|---|
| E01 | 01 | ilk giriş |
| E02 | 02 | kuyu |
"""


def dik(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def mekan(kimlik, ad, kat, doseme, tavan, cokgen, ic=True, icinde=None):
    sonuc = {"id": kimlik, "ad": ad, "kat": kat, "doseme": doseme, "tavan": tavan, "ic": ic, "cokgen": cokgen}
    if icinde:
        sonuc["icinde"] = icinde
    return sonuc


def duvar(kimlik, kat, a, b, alt, ust, tur="tas", kalinlik=0.4):
    return {"id": kimlik, "kat": kat, "a": a, "b": b, "kalinlik": kalinlik, "alt": alt, "ust": ust, "tur": tur}


def acik(kimlik, tur, duvar_id, merkez, genislik, yukseklik, esik, mekanlar, **ek):
    return {"id": kimlik, "tur": tur, "duvar": duvar_id, "merkez": merkez, "genislik": genislik,
            "yukseklik": yukseklik, "esik": esik, "mekanlar": mekanlar, **ek}


def bul(liste, kimlik):
    return next(oge for oge in liste if oge["id"] == kimlik)


def bosluk_kosuya_uydur(plan, merdiven_kimligi, bosluk_kimligi):
    """Make a stairwell hole exactly the run rectangle of its stair (a hole beyond the run is an obstacle)."""
    bul(plan["bosluklar"], bosluk_kimligi)["cokgen"] = [list(p) for p in geometri.merdiven_cokgeni(bul(plan["merdivenler"], merdiven_kimligi))]


def temel_plan():
    """Two-storey box with a courtyard, main and attic stairs, a sahnisin, windows and routes."""
    zemin = [
        duvar("Z-G", "zemin", [0, 0], [8, 0], 0.0, 2.6),
        duvar("Z-D", "zemin", [8, 0], [8, 7], 0.0, 2.6),
        duvar("Z-K", "zemin", [8, 7], [0, 7], 0.0, 2.6),
        duvar("Z-B", "zemin", [0, 7], [0, 0], 0.0, 2.6),
        duvar("Z-O", "zemin", [0, 4], [8, 4], 0.0, 2.6),
    ]
    ust = [
        duvar("U-G", "ust", [0, 0], [8, 0], 2.775, 5.2),
        duvar("U-D", "ust", [8, 0], [8, 7], 2.775, 5.2),
        duvar("U-K", "ust", [8, 7], [0, 7], 2.775, 5.2),
        duvar("U-B", "ust", [0, 7], [0, 0], 2.775, 5.2),
        duvar("U-O", "ust", [0, 4], [8, 4], 2.775, 5.2),
    ]
    avlu = [
        duvar("A1", "dis", [-2, -7], [10, -7], 0.0, 2.0, "avlu"),
        duvar("A2", "dis", [10, -7], [10, 0], 0.0, 2.0, "avlu"),
        duvar("A3", "dis", [-2, 0], [-2, -7], 0.0, 2.0, "avlu"),
        duvar("A4", "dis", [-2, 0], [0, 0], 0.0, 2.0, "avlu"),
        duvar("A5", "dis", [8, 0], [10, 0], 0.0, 2.0, "avlu"),
    ]
    mekanlar = [
        mekan("01", "Avlu", "dis", 0.0, None, dik(-2, -7, 10, 0), ic=False),
        mekan("02", "Kuyu", "dis", 0.0, None, dik(5.5, -4.5, 6.5, -3.5), ic=False, icinde="01"),
        mekan("07", "Taşlık", "zemin", 0.0, 2.6, dik(0, 0, 8, 4)),
        mekan("09", "Hizmetkâr odası", "zemin", 0.0, 2.6, dik(0, 4, 8, 7)),
        mekan("12", "Sofa", "ust", 2.775, 5.2, dik(0, 0, 8, 4)),
        mekan("13", "Başoda", "ust", 2.775, "cati:CT1", dik(0, 4, 8, 7)),
        mekan("24", "Cihannüma", "tavan", 5.375, 7.6, dik(1.2, 2.6, 6.6, 3.9)),
    ]
    acikliklar = [
        acik("K1", "kapi", "Z-G", 6.8, 1.6, 2.2, 0.0, ["01", "07"], kanat={"sayi": 2, "mentese": "a", "yon": "07"}),
        acik("K2", "kapi", "Z-O", 1.0, 0.9, 2.2, 0.0, ["07", "09"], kanat={"sayi": 1, "mentese": "a", "yon": "09"}),
        acik("K3", "kapi", "U-O", 6.0, 0.9, 2.2, 2.775, ["12", "13"], kanat={"sayi": 1, "mentese": "a", "yon": "13"}),
        acik("P1", "pencere", "U-G", 2.0, 1.0, 1.2, 3.775, ["12", None], kepenk="kapali"),
        acik("P2", "pencere", "U-G", 4.0, 1.0, 1.2, 3.775, ["12", None], kepenk="acik"),
        acik("P3", "pencere", "U-K", 4.0, 1.0, 1.2, 3.775, ["13", None], kepenk="sarkik"),
        acik("MZ1", "mazgal", "Z-D", 2.0, 0.2, 0.3, 1.2, ["07", None]),
    ]
    merdivenler = [
        {"id": "S1", "ad": "Ana merdiven", "tur": "ana", "alt_mekan": "07", "ust_mekan": "12",
         "baslangic": [1.7, 2.0], "yon": "D", "genislik": 1.0, "riht_sayisi": 15, "riht": 0.185,
         "basamak": 0.26, "alt_kot": 0.0, "ust_kot": 2.775, "tavan_yolu": False},
        {"id": "S2", "ad": "Tavan arası yolu", "tur": "hizmet", "alt_mekan": "12", "ust_mekan": "24",
         "baslangic": [1.4, 3.2], "yon": "D", "genislik": 0.9, "riht_sayisi": 13, "riht": 0.2,
         "basamak": 0.24, "alt_kot": 2.775, "ust_kot": 5.375, "tavan_yolu": True},
    ]
    rotalar = [
        {"id": "R1", "ad": "Avludan başodaya", "tavan_yolu": False, "noktalar": [
            {"m": "01", "p": [6.8, -2.5]},
            {"m": "07", "p": [6.8, 0.9]},
            {"m": "07", "p": [1.0, 0.9]},
            {"m": "07", "p": [1.0, 2.0]},
            {"merdiven": "S1"},
            {"m": "12", "p": [6.0, 2.0]},
            {"m": "12", "p": [6.0, 3.0]},
            {"m": "13", "p": [6.0, 5.0]},
        ]},
        {"id": "R2", "ad": "Cihannümaya", "tavan_yolu": True, "noktalar": [
            {"m": "12", "p": [0.8, 3.2]},
            {"merdiven": "S2"},
            {"m": "24", "p": [5.0, 3.2]},
        ]},
    ]
    return {
        "surum": 1,
        "katlar": [
            {"id": "dis", "ad": "Dış", "sira": 0},
            {"id": "zemin", "ad": "Zemin", "sira": 1},
            {"id": "ust", "ad": "Üst", "sira": 2},
            {"id": "tavan", "ad": "Tavan", "sira": 3},
        ],
        "mekanlar": mekanlar,
        "duvarlar": [*zemin, *ust, *avlu],
        "acikliklar": acikliklar,
        "merdivenler": merdivenler,
        "bosluklar": [
            {"id": "BS1", "kat": "ust", "cokgen": dik(1.7, 1.5, 5.34, 2.5)},
            {"id": "BS2", "kat": "tavan", "cokgen": dik(1.4, 2.75, 4.28, 3.65)},
        ],
        "kirisler": [
            {"id": "KR1", "kat": "zemin", "a": [0.2, 0.9], "b": [7.8, 0.9], "genislik": 0.2, "alt": 2.3},
        ],
        "direkler": [{"id": "DK1", "kat": "zemin", "merkez": [6.0, 5.5], "boyut": 0.3}],
        "dolgular": [{"id": "DG1", "kat": "zemin", "cokgen": dik(7.0, 6.0, 7.6, 6.6)}],
        "catilar": [
            {"id": "CT1", "tur": "kirma", "dikdortgen": [0, 4, 8, 7], "oturma": 5.2, "egim": 20,
             "sacak": 0.6, "kalinlik": 0.2, "kaplama": 0.05, "tarih": "1930"},
        ],
        "sahnisin": {
            "mekan": "12", "cokgen": dik(1.0, -0.8, 6.0, 0.0), "duvar": "Z-G",
            "payandalar": [{"x": 1.2, "ust": 2.6}, {"x": 3.5, "ust": 2.6}, {"x": 5.8, "ust": 2.6}],
            "cikma": 0.8, "genislik": 5.0,
        },
        "esyalar": [
            {"id": "ES1", "mekan": "13", "ad": "sedir", "cokgen": dik(0.5, 5.0, 2.0, 6.5), "yukseklik": 0.9},
        ],
        "su": {
            "seviyeler": {"L0": -0.5, "L1": 1.0},
            "yurunebilir_derinlik": 0.3,
            "erisim": {
                "L0": {"baslangic": "01", "mekanlar": ["01", "02", "07", "09", "12", "13", "24"]},
                "L1": {"baslangic": "12", "mekanlar": ["12", "13", "24"]},
            },
        },
        "rotalar": rotalar,
        "olaylar": [
            {"id": "E01", "mekan": "01", "nokta": [2.0, -3.0]},
            {"id": "E02", "mekan": "02", "nokta": [6.0, -4.0]},
        ],
        "ipuclari": [{"id": "I01", "mekan": "07", "nokta": [3.0, 3.0]}],
        "kesitler": [{"id": "KS1", "ad": "Boy kesiti", "a": [0.0, 3.2], "b": [8.0, 3.2]}],
        "gorusler": [
            {"id": "G1", "ad": "Ana kapıdan avluya bakış", "aciklik": "K1", "mekan": "01", "goz": 1.62, "yon": 180, "odak": 20.8,
             "sensor_yuksekligi": 24.0, "en_boy": [16, 9], "ornek": 3, "kenar_payi": 0.2,
             "hedefler": [
                 {"id": "duvar", "ad": "Karşı avlu duvarı", "noktalar": [[5.0, -6.8, 1.2], [8.0, -6.8, 1.2]]},
                 {"id": "kuyu", "ad": "Kuyu", "noktalar": [[6.0, -4.0, 0.0]]},
             ]},
        ],
        "notlar": ["Test planı."],
    }


class DenetleTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gecici = tempfile.TemporaryDirectory()
        cls.klasor = Path(cls.gecici.name)
        cls.hikaye = cls.klasor / "HIKAYE.md"
        cls.hikaye.write_text(HIKAYE_METNI, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.gecici.cleanup()

    def sonuc(self, plan):
        return denetle.denetle_plan(plan, self.hikaye)

    def kodlar(self, plan):
        ihlaller, _ = self.sonuc(plan)
        return sorted({kod for kod, _ in ihlaller})

    def mesajlar(self, plan, kod):
        ihlaller, _ = self.sonuc(plan)
        return [mesaj for k, mesaj in ihlaller if k == kod]

    def kesin(self, plan, kod):
        """Assert that exactly one rule code, `kod`, is reported."""
        self.assertEqual(self.kodlar(plan), [kod], self.sonuc(plan)[0])

    # --- the clean fixture -------------------------------------------------

    def test_temiz_plan_ihlalsiz(self):
        ihlaller, kural_sayisi = self.sonuc(temel_plan())
        self.assertEqual(ihlaller, [])
        self.assertEqual(kural_sayisi, 18)
        self.assertEqual([kod for kod, _ in denetle.KURALLAR][:2], ["SEMA", "HIKAYE"])
        self.assertEqual(len({kod for kod, _ in denetle.KURALLAR}), 18)

    # --- SEMA --------------------------------------------------------------

    def test_sema_eksik_anahtar(self):
        plan = temel_plan()
        del plan["kesitler"]
        ihlaller, kural_sayisi = self.sonuc(plan)
        self.assertEqual({kod for kod, _ in ihlaller}, {"SEMA"})
        self.assertEqual(kural_sayisi, 1)

    def test_sema_eksik_oge_anahtari(self):
        plan = temel_plan()
        del bul(plan["duvarlar"], "Z-G")["kalinlik"]
        self.kesin(plan, "SEMA")

    def test_sema_bilinmeyen_baglanti(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K2")["duvar"] = "YOK"
        self.kesin(plan, "SEMA")
        self.assertIn("YOK", self.mesajlar(plan, "SEMA")[0])

    def test_sema_yinelenen_kimlik(self):
        plan = temel_plan()
        bul(plan["duvarlar"], "Z-D")["id"] = "Z-G"
        self.kesin(plan, "SEMA")

    def test_sema_dejenere_cokgen(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "09")["cokgen"] = [[0, 4], [8, 4], [4, 4]]
        self.kesin(plan, "SEMA")

    def test_sema_merdiven_yukseklik_uyumsuz(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["riht_sayisi"] = 16
        self.kesin(plan, "SEMA")

    def test_sema_merdiven_kot_doseme_uyumsuz(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["alt_kot"] = 0.1
        bul(plan["merdivenler"], "S1")["ust_kot"] = 2.875
        self.kesin(plan, "SEMA")

    # --- HIKAYE ------------------------------------------------------------

    def test_hikaye_eksik_olay(self):
        plan = temel_plan()
        plan["olaylar"] = [o for o in plan["olaylar"] if o["id"] != "E02"]
        self.kesin(plan, "HIKAYE")
        self.assertIn("E02", self.mesajlar(plan, "HIKAYE")[0])

    def test_hikaye_eksik_mekan(self):
        plan = temel_plan()
        plan["mekanlar"] = [m for m in plan["mekanlar"] if m["id"] != "24"]
        for oge in plan["merdivenler"]:
            oge["tavan_yolu"] = False
        plan["merdivenler"] = [s for s in plan["merdivenler"] if s["id"] == "S1"]
        plan["bosluklar"] = [b for b in plan["bosluklar"] if b["id"] == "BS1"]
        plan["rotalar"] = [r for r in plan["rotalar"] if r["id"] == "R1"]
        plan["su"]["erisim"]["L0"]["mekanlar"].remove("24")
        plan["su"]["erisim"]["L1"]["mekanlar"].remove("24")
        self.kesin(plan, "HIKAYE")
        self.assertIn("24", self.mesajlar(plan, "HIKAYE")[0])

    def test_hikaye_dosyasi_yok(self):
        ihlaller, _ = denetle.denetle_plan(temel_plan(), self.klasor / "yok.md")
        self.assertEqual({kod for kod, _ in ihlaller}, {"HIKAYE"})

    # --- NOKTA -------------------------------------------------------------

    def test_nokta_olay_mekan_disinda(self):
        plan = temel_plan()
        bul(plan["olaylar"], "E01")["nokta"] = [50.0, 50.0]
        self.kesin(plan, "NOKTA")
        self.assertIn("E01", self.mesajlar(plan, "NOKTA")[0])

    def test_nokta_rota_noktasi_mekan_disinda(self):
        plan = temel_plan()
        bul(plan["rotalar"], "R1")["noktalar"][7]["p"] = [6.0, 9.0]
        self.assertIn("NOKTA", self.kodlar(plan))

    # --- YAN ---------------------------------------------------------------

    def test_yan_yanlis_mekan_cifti(self):
        plan = temel_plan()
        plan["acikliklar"].append(acik("K4", "kapi", "Z-O", 5.0, 1.0, 2.2, 0.0, ["07", "01"]))
        self.kesin(plan, "YAN")
        self.assertIn("K4", self.mesajlar(plan, "YAN")[0])

    # --- SAHANLIK ----------------------------------------------------------

    def test_sahanlik_alt_sahanlik_kisa(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["baslangic"] = [1.6, 2.0]
        self.kesin(plan, "SAHANLIK")
        self.assertIn("S1", self.mesajlar(plan, "SAHANLIK")[0])

    def test_sahanlik_1_49_metre_kalir(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["baslangic"] = [1.69, 2.0]
        self.kesin(plan, "SAHANLIK")

    def test_sahanlik_1_50_metre_gecer(self):
        # The base fixture's lower landing is exactly 1.50 m and touches the wall face.
        self.assertEqual(self.kodlar(temel_plan()), [])

    def test_sahanlik_gecit_boslugu_sayilir(self):
        # Landing that pokes through the west wall: fails without a doorway, passes with one.
        plan = temel_plan()
        bul(plan["merdivenler"], "S2")["baslangic"] = [1.0, 3.2]
        bosluk_kosuya_uydur(plan, "S2", "BS2")
        self.assertIn("SAHANLIK", self.kodlar(plan))
        plan["acikliklar"].append(acik("K6", "gecit", "U-B", 3.8, 1.0, 2.0, 2.775, ["12", "12"]))
        self.assertNotIn("SAHANLIK", self.kodlar(plan))

    # --- shared ground, icinde links, same-place passages ------------------

    def test_dis_ve_zemin_duvarlari_ortak_engel(self):
        baglam = denetle.Baglam(temel_plan(), self.hikaye)
        self.assertIn("Z-G", {e.id for e in denetle.engeller(baglam, "dis")})
        self.assertIn("A1", {e.id for e in denetle.engeller(baglam, "zemin")})
        self.assertNotIn("U-G", {e.id for e in denetle.engeller(baglam, "zemin")})
        plan = temel_plan()
        plan["rotalar"].append({"id": "R3", "ad": "Cepheye yakın", "tavan_yolu": False, "noktalar": [
            {"m": "01", "p": [2.0, -1.5]}, {"m": "01", "p": [4.0, -0.3]}]})
        self.kesin(plan, "GECIT")

    def test_icinde_bagli_mekanlar_gecitsiz_birlesir(self):
        plan = temel_plan()
        plan["rotalar"].append({"id": "R3", "ad": "Kuyuya", "tavan_yolu": False, "noktalar": [
            {"m": "01", "p": [6.0, -2.0]}, {"m": "02", "p": [6.0, -4.0]}]})
        self.assertEqual(self.kodlar(plan), [])

    def test_ayni_mekan_gecidi_acik_sayilir(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("A6", "dis", [2, -6], [2, -3], 0.0, 2.0, "avlu"))
        plan["acikliklar"].append(acik("K7", "gecit", "A6", 1.5, 1.0, 2.2, 0.0, ["01", "01"]))
        plan["rotalar"].append({"id": "R3", "ad": "Avlu içi", "tavan_yolu": False, "noktalar": [
            {"m": "01", "p": [1.0, -4.5]}, {"m": "01", "p": [3.0, -4.5]}]})
        self.assertEqual(self.kodlar(plan), [])
        plan["acikliklar"] = [a for a in plan["acikliklar"] if a["id"] != "K7"]
        self.kesin(plan, "GECIT")
        self.assertIn("A6", self.mesajlar(plan, "GECIT")[0])

    # --- BASAMAK -----------------------------------------------------------

    def test_basamak_sinir_degerleri_gecer(self):
        plan = temel_plan()
        s1, s2 = bul(plan["merdivenler"], "S1"), bul(plan["merdivenler"], "S2")
        self.assertEqual((s1["riht"], s1["basamak"]), (0.185, 0.26))
        self.assertEqual((s2["riht"], s2["basamak"]), (0.2, 0.24))
        self.assertEqual(self.kodlar(plan), [])

    def test_basamak_ana_yukseklik_asimi(self):
        plan = temel_plan()
        s1 = bul(plan["merdivenler"], "S1")
        s1["riht_sayisi"], s1["riht"] = 14, 2.775 / 14
        bosluk_kosuya_uydur(plan, "S1", "BS1")
        self.kesin(plan, "BASAMAK")

    def test_basamak_ana_0_1851_kalir(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["riht"] = 0.1851
        self.kesin(plan, "BASAMAK")

    def test_basamak_ana_derinlik_0_2599_kalir(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S1")["basamak"] = 0.2599
        bosluk_kosuya_uydur(plan, "S1", "BS1")
        self.kesin(plan, "BASAMAK")

    def test_basamak_hizmet_yukseklik_asimi(self):
        plan = temel_plan()
        s2 = bul(plan["merdivenler"], "S2")
        s2["riht_sayisi"], s2["riht"] = 12, 2.6 / 12
        bosluk_kosuya_uydur(plan, "S2", "BS2")
        self.kesin(plan, "BASAMAK")

    def test_basamak_hizmet_derinlik_asimi(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S2")["basamak"] = 0.2399
        bosluk_kosuya_uydur(plan, "S2", "BS2")
        self.kesin(plan, "BASAMAK")

    # --- MERDIVEN_BAS ------------------------------------------------------

    def test_merdiven_bas_kiris_alcak(self):
        plan = temel_plan()
        plan["kirisler"].append(
            {"id": "KR2", "kat": "ust", "a": [3.5, 0.2], "b": [3.5, 3.8], "genislik": 0.2, "alt": 3.0})
        self.kesin(plan, "MERDIVEN_BAS")
        self.assertIn("S1", self.mesajlar(plan, "MERDIVEN_BAS")[0])

    # --- ROTA_BAS ----------------------------------------------------------

    def test_rota_bas_kiris_alcak(self):
        plan = temel_plan()
        bul(plan["kirisler"], "KR1")["alt"] = 1.9
        self.kesin(plan, "ROTA_BAS")
        self.assertIn("R1", self.mesajlar(plan, "ROTA_BAS")[0])

    # --- GECIT -------------------------------------------------------------

    def test_gecit_dar_kapi(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K2")["genislik"] = 0.85
        self.kesin(plan, "GECIT")
        self.assertIn("K2", self.mesajlar(plan, "GECIT")[0])

    def test_gecit_0_8999_kalir(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K2")["genislik"] = 0.8999
        self.kesin(plan, "GECIT")

    def test_gecit_rota_engele_yakin(self):
        plan = temel_plan()
        bul(plan["rotalar"], "R1")["noktalar"][2]["p"] = [1.0, 0.5]
        self.kesin(plan, "GECIT")
        self.assertIn("R1", self.mesajlar(plan, "GECIT")[0])

    def test_gecit_rota_gecitsiz_iki_mekan(self):
        plan = temel_plan()
        plan["rotalar"].append({"id": "R3", "ad": "Duvardan", "tavan_yolu": False, "noktalar": [
            {"m": "07", "p": [4.0, 3.0]}, {"m": "09", "p": [4.0, 5.0]}]})
        self.kesin(plan, "GECIT")
        self.assertIn("R3", self.mesajlar(plan, "GECIT")[0])

    def test_gecit_merdiven_ucunda_olmayan_nokta(self):
        plan = temel_plan()
        bul(plan["rotalar"], "R1")["noktalar"][3]["p"] = [3.0, 3.0]
        self.assertIn("GECIT", self.kodlar(plan))

    # --- KANAT -------------------------------------------------------------

    def test_kanat_esya_savrulma_alaninda(self):
        plan = temel_plan()
        plan["esyalar"].append(
            {"id": "ES2", "mekan": "09", "ad": "sandık", "cokgen": dik(0.8, 4.4, 1.2, 4.8), "yukseklik": 0.5})
        self.kesin(plan, "KANAT")
        self.assertIn("K2", self.mesajlar(plan, "KANAT")[0])

    def test_kanat_iki_kanat_birbirine_deger_ama_kesismez(self):
        plan = temel_plan()
        self.assertEqual(bul(plan["acikliklar"], "K1")["kanat"]["sayi"], 2)
        self.assertEqual(self.mesajlar(plan, "KANAT"), [])

    def test_kanat_baska_kanadin_savrulmasi(self):
        plan = temel_plan()
        plan["acikliklar"].append(
            acik("K5", "kapi", "Z-O", 1.5, 0.9, 2.0, 0.0, ["07", "09"], kanat={"sayi": 1, "mentese": "b", "yon": "09"}))
        self.assertIn("KANAT", self.kodlar(plan))

    # --- PENCERE -----------------------------------------------------------

    def test_pencere_beyan_edilen_mekan_yanlis(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "P1")["mekanlar"] = ["13", None]
        self.kesin(plan, "PENCERE")
        self.assertIn("P1", self.mesajlar(plan, "PENCERE")[0])

    def test_pencere_dis_yuz_baska_mekanin_icinde(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "13")["cokgen"] = dik(0, 4, 8, 7.5)
        plan["mekanlar"].append(mekan("25", "Çıkma", "ust", 2.775, 5.2, dik(0, 7, 8, 7.5)))
        self.assertIn("PENCERE", self.kodlar(plan))

    def test_pencere_icinde_kuralinda_ic_mekan_kazanir(self):
        # Place 12 sits inside a larger place 26 with the same footprint: the window's inner set is {12} only.
        plan = temel_plan()
        plan["mekanlar"].append(mekan("26", "Üst bölüm", "ust", 2.775, 5.2, dik(0, 0, 8, 4)))
        self.assertIn("PENCERE", self.kodlar(plan))
        bul(plan["mekanlar"], "12")["icinde"] = "26"
        self.assertEqual(self.kodlar(plan), [])

    # --- TASIYICI ----------------------------------------------------------

    def test_tasiyici_altinda_duvar_yok(self):
        plan = temel_plan()
        plan["duvarlar"] = [d for d in plan["duvarlar"] if d["id"] != "Z-K"]
        self.kesin(plan, "TASIYICI")
        self.assertIn("U-K", self.mesajlar(plan, "TASIYICI")[0])

    def test_tasiyici_dolgu_tasir(self):
        plan = temel_plan()
        plan["duvarlar"] = [d for d in plan["duvarlar"] if d["id"] != "Z-K"]
        plan["dolgular"].append({"id": "DG2", "kat": "zemin", "cokgen": dik(-0.3, 6.5, 8.3, 7.5)})
        self.assertEqual(self.kodlar(plan), [])

    def test_tasiyici_sahnisin_ustundeki_duvar_gecerliyse_tasinir(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("U-S", "ust", [2.0, -0.6], [5.0, -0.6], 2.775, 5.2, "ahsap", 0.1))
        self.assertEqual(self.kodlar(plan), [])

    def test_tasiyici_gecersiz_sahnisin_tasimaz(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("U-S", "ust", [2.0, -0.6], [5.0, -0.6], 2.775, 5.2, "ahsap", 0.1))
        plan["sahnisin"]["payandalar"].pop()
        self.assertEqual(self.kodlar(plan), ["SAHNISIN", "TASIYICI"])

    # --- ERISIM ------------------------------------------------------------

    def test_erisim_ulasilamayan_mekan(self):
        plan = temel_plan()
        plan["mekanlar"].append(mekan("25", "Adacık", "dis", 0.0, None, dik(20, 20, 22, 22), ic=False))
        self.kesin(plan, "ERISIM")
        self.assertIn("25", self.mesajlar(plan, "ERISIM")[0])

    # --- CIKMAZ ------------------------------------------------------------

    def test_cikmaz_uc_mekanlik_zincir(self):
        plan = temel_plan()
        plan["mekanlar"].append(mekan("25", "Kova", "dis", 0.0, None, dik(5.8, -4.2, 6.2, -3.8), ic=False, icinde="02"))
        self.kesin(plan, "CIKMAZ")

    def test_cikmaz_iki_mekanlik_zincir_gecer(self):
        # In the base fixture the well chain 02 -> 01 has exactly two places before 07.
        self.assertEqual(self.mesajlar(temel_plan(), "CIKMAZ"), [])

    # --- TAVAN_YOLU --------------------------------------------------------

    def test_tavan_yolu_cihannuma_alcak(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "24")["tavan"] = 7.0
        self.kesin(plan, "TAVAN_YOLU")

    def test_tavan_yolu_cihannuma_2_05_gecer(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "24")["tavan"] = 5.375 + 2.05
        self.assertEqual(self.kodlar(plan), [])

    def test_tavan_yolu_rota_noktasi_1_40_alti(self):
        plan = temel_plan()
        plan["kirisler"].append(
            {"id": "KR3", "kat": "ust", "a": [0.8, 0.2], "b": [0.8, 3.8], "genislik": 0.2, "alt": 4.0})
        self.kesin(plan, "TAVAN_YOLU")

    # --- SAHNISIN ----------------------------------------------------------

    def test_sahnisin_az_payanda(self):
        plan = temel_plan()
        plan["sahnisin"]["payandalar"].pop(1)
        self.kesin(plan, "SAHNISIN")

    def test_sahnisin_payanda_araligi_2_40_gecer(self):
        plan = temel_plan()
        plan["sahnisin"]["payandalar"] = [{"x": 1.2, "ust": 2.6}, {"x": 3.6, "ust": 2.6}, {"x": 5.8, "ust": 2.6}]
        self.assertEqual(self.mesajlar(plan, "SAHNISIN"), [])

    def test_sahnisin_payanda_araligi_asildi(self):
        plan = temel_plan()
        plan["sahnisin"]["payandalar"] = [{"x": 1.2, "ust": 2.6}, {"x": 3.7, "ust": 2.6}, {"x": 5.8, "ust": 2.6}]
        self.kesin(plan, "SAHNISIN")

    def test_sahnisin_dis_payanda_uca_uzak(self):
        plan = temel_plan()
        plan["sahnisin"]["payandalar"][0]["x"] = 1.4
        self.kesin(plan, "SAHNISIN")

    def test_sahnisin_payanda_aciklik_ustunde(self):
        plan = temel_plan()
        plan["sahnisin"]["cokgen"] = dik(1.0, -0.8, 7.0, 0.0)
        plan["sahnisin"]["genislik"] = 6.0
        plan["sahnisin"]["payandalar"][2]["x"] = 6.8
        plan["sahnisin"]["payandalar"][1]["x"] = 4.0
        self.kesin(plan, "SAHNISIN")

    # --- SU ----------------------------------------------------------------

    def test_su_listelenen_mekana_ulasilamaz(self):
        plan = temel_plan()
        plan["su"]["erisim"]["L1"]["mekanlar"].append("09")
        self.kesin(plan, "SU")
        self.assertIn("L1", self.mesajlar(plan, "SU")[0])

    # --- checker-only geometry helpers (the shared lookups are tested in test_geometri.py) ---

    def test_ust_uste_mi_degme_ve_kesisme(self):
        a = dik(0, 0, 1, 1)
        self.assertFalse(denetle.ust_uste_mi(a, dik(1, 0, 2, 1)))
        self.assertTrue(denetle.ust_uste_mi(a, dik(0.99, 0, 2, 1)))
        self.assertFalse(denetle.ust_uste_mi(a, dik(3, 3, 4, 4)))

    def test_mesafeler(self):
        self.assertAlmostEqual(denetle.nokta_dis_bukey_mesafe((3, 0.5), dik(0, 0, 1, 1)), 2.0)
        self.assertEqual(denetle.nokta_dis_bukey_mesafe((0.5, 0.5), dik(0, 0, 1, 1)), 0.0)

    def test_ceyrek_disk_en_az_12_dilim(self):
        disk = denetle.ceyrek_disk((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), 0.9)
        self.assertGreaterEqual(len(disk), 13)
        self.assertTrue(all(abs(((x * x + y * y) ** 0.5) - 0.9) < 1e-9 for x, y in disk[1:]))

    def test_dikdortgen_cikar_bosluk_parcalari(self):
        bosluk = dik(0, 0, 4, 2)
        self.assertEqual(denetle.dikdortgen_cikar(bosluk, (0, 0, 4, 2)), [])  # fully inside the run
        kalan = denetle.dikdortgen_cikar(bosluk, (0, 0, 3, 2))
        self.assertAlmostEqual(sum(abs(geometri.cokgen_alani(p)) for p in kalan), 2.0)
        kalan = denetle.dikdortgen_cikar(bosluk, (1, 0.5, 3, 1.5))
        self.assertAlmostEqual(sum(abs(geometri.cokgen_alani(p)) for p in kalan), 8.0 - 2.0)
        self.assertEqual(len(denetle.dikdortgen_cikar(bosluk, (10, 10, 11, 11))), 1)

    def test_engeller_dis_ile_zemin_arasindaki_merdiven_iki_katta_engel(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "01")["doseme"] = 0.4
        bul(plan["mekanlar"], "02")["doseme"] = 0.4
        plan["merdivenler"].append(
            {"id": "S3", "ad": "Giriş basamakları", "tur": "hizmet", "alt_mekan": "07", "ust_mekan": "01",
             "baslangic": [2.0, 0.0], "yon": "G", "genislik": 1.2, "riht_sayisi": 2, "riht": 0.2,
             "basamak": 0.3, "alt_kot": 0.0, "ust_kot": 0.4, "tavan_yolu": False})
        baglam = denetle.Baglam(plan, self.hikaye)
        for kat in ("dis", "zemin"):
            self.assertIn("S3", {e.id for e in denetle.engeller(baglam, kat)}, kat)
        for kat in ("ust", "tavan"):
            self.assertNotIn("S3", {e.id for e in denetle.engeller(baglam, kat)}, kat)
        self.assertNotIn("S1", {e.id for e in denetle.engeller(baglam, "dis")})  # zemin -> ust stays on zemin
        self.assertIn("S1", {e.id for e in denetle.engeller(baglam, "zemin")})

    # --- SEMA additions: arazi, delikler, sahnisin measures ----------------

    def test_sema_arazi_yoksa_gecer_varsa_dogrulanir(self):
        plan = temel_plan()
        self.assertNotIn("arazi", plan)
        self.assertEqual(self.kodlar(plan), [])
        plan["arazi"] = [
            {"id": "T1", "ad": "Göl", "tur": "gol", "cokgen": dik(-9, -9, -8, -8), "kot": -1.0},
            {"id": "T2", "ad": "Seki", "tur": "seki", "cokgen": dik(-7, -9, -6, -8), "kot": 0.4},
            {"id": "T3", "ad": "Yol", "tur": "yol", "cokgen": dik(-5, -9, -4, -8), "kot": 0},
            {"id": "T4", "ad": "Yamaç", "tur": "yamac", "cokgen": dik(-3, -9, -2, -8), "kot": 1},
        ]
        self.assertEqual(self.kodlar(plan), [])

    def test_sema_arazi_hatalari(self):
        def arazi(**ek):
            return {"id": "T1", "ad": "Göl", "tur": "gol", "cokgen": dik(-9, -9, -8, -8), "kot": -1.0, **ek}

        for ad, oge in {
            "bilinmeyen tur": arazi(tur="orman"),
            "dejenere çokgen": arazi(cokgen=[[0, 0], [1, 1], [2, 2]]),
            "kot sayı değil": arazi(kot="alçak"),
            "kot bool": arazi(kot=True),
            "eksik anahtar": {"id": "T1", "ad": "Göl", "tur": "gol", "kot": -1.0},
        }.items():
            with self.subTest(ad):
                plan = temel_plan()
                plan["arazi"] = [oge]
                self.kesin(plan, "SEMA")
        plan = temel_plan()
        plan["arazi"] = [arazi(), arazi(cokgen=dik(-7, -9, -6, -8))]
        self.kesin(plan, "SEMA")
        self.assertIn("T1", self.mesajlar(plan, "SEMA")[0])
        plan["arazi"] = [arazi(id="01")]  # the id clashes with a place
        self.kesin(plan, "SEMA")
        plan["arazi"] = {"T1": 1}
        self.kesin(plan, "SEMA")

    def test_sema_cati_delikleri(self):
        plan = temel_plan()
        bul(plan["catilar"], "CT1")["delikler"] = [[1.0, 5.0, 2.0, 6.0]]
        self.assertEqual(self.kodlar(plan), [])
        for ad, delikler in {
            "x0 >= x1": [[2.0, 5.0, 1.0, 6.0]],
            "y0 == y1": [[1.0, 6.0, 2.0, 6.0]],
            "üç sayı": [[1.0, 5.0, 2.0]],
            "sayı değil": [[1.0, 5.0, 2.0, "a"]],
            "liste değil": "delik",
        }.items():
            with self.subTest(ad):
                plan = temel_plan()
                bul(plan["catilar"], "CT1")["delikler"] = delikler
                self.kesin(plan, "SEMA")

    def test_sema_sahnisin_olculeri_cokgenle_uyumlu(self):
        plan = temel_plan()  # console polygon 5.0 wide, 0.8 deep
        for anahtar, deger in (("cikma", 0.9), ("cikma", 0.794), ("genislik", 5.01), ("genislik", 4.99)):
            with self.subTest(anahtar=anahtar, deger=deger):
                bozuk = temel_plan()
                bozuk["sahnisin"][anahtar] = deger
                self.kesin(bozuk, "SEMA")
                self.assertIn("sahnişin", self.mesajlar(bozuk, "SEMA")[0])
        plan["sahnisin"]["cikma"], plan["sahnisin"]["genislik"] = 0.804, 5.004
        self.assertEqual(self.kodlar(plan), [])

    def test_sema_sahnisin_derinligi_duvara_dik_olculur(self):
        plan = temel_plan()  # the wall Z-G runs east-west, so the depth is the polygon's y extent (1.0 here)
        plan["sahnisin"]["cokgen"] = [[1.0, -0.8], [6.0, -0.8], [6.0, 0.2], [1.0, 0.2]]
        self.kesin(plan, "SEMA")
        plan["sahnisin"]["cikma"] = 1.0
        self.assertEqual(self.kodlar(plan), [])

    # --- SAHANLIK: run rectangle, own hole, upper end -----------------------

    def test_sahanlik_ust_ucu_mekan_disina_tasar(self):
        plan = temel_plan()
        bul(plan["merdivenler"], "S2")["baslangic"] = [2.7, 3.2]
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S2" in m and "ust ucu" in m for m in mesajlar), mesajlar)

    def test_sahanlik_ust_ucu_esyaya_degiyor(self):
        plan = temel_plan()
        plan["esyalar"].append({"id": "ES3", "mekan": "12", "ad": "sandık", "cokgen": dik(6.2, 1.6, 6.6, 2.0), "yukseklik": 0.5})
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S1" in m and "ust ucu" in m and "ES3" in m for m in mesajlar), mesajlar)

    def test_sahanlik_bosluk_yalniz_kosu_icinde_muaf(self):
        plan = temel_plan()
        self.assertEqual(self.mesajlar(plan, "SAHANLIK"), [])  # BS1 is exactly the run rectangle
        bul(plan["bosluklar"], "BS1")["cokgen"] = dik(1.7, 1.5, 6.3, 2.5)
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S1" in m and "ust ucu" in m and "BS1" in m for m in mesajlar), mesajlar)

    def test_sahanlik_bosluk_kosu_disinda_rotaya_engel(self):
        plan = temel_plan()
        bul(plan["bosluklar"], "BS1")["cokgen"] = dik(1.7, 1.5, 6.3, 2.5)
        self.assertIn("GECIT", self.kodlar(plan))  # the route point (6.0, 2.0) now lies in the stairwell
        self.assertTrue(any("BS1" in m for m in self.mesajlar(plan, "GECIT")))

    def test_sahanlik_kosu_dikdortgeni_direge_degiyor(self):
        plan = temel_plan()
        plan["direkler"].append({"id": "DK2", "kat": "zemin", "merkez": [3.0, 1.9], "boyut": 0.2})
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S1" in m and "koşu" in m and "DK2" in m for m in mesajlar), mesajlar)

    def test_sahanlik_kosu_dikdortgeni_esyaya_degiyor(self):
        plan = temel_plan()
        plan["esyalar"].append({"id": "ES4", "mekan": "07", "ad": "sandık", "cokgen": dik(3.0, 1.6, 3.4, 2.0), "yukseklik": 0.5})
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S1" in m and "koşu" in m and "ES4" in m for m in mesajlar), mesajlar)

    def test_sahanlik_kosu_dikdortgeni_duvar_govdesine_degiyor_gecit_kesilirse_degmez(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("Z-X", "zemin", [3.0, 1.0], [3.0, 3.0], 0.0, 2.6))
        mesajlar = self.mesajlar(plan, "SAHANLIK")
        self.assertTrue(any("S1" in m and "koşu" in m and "Z-X" in m for m in mesajlar), mesajlar)
        plan["acikliklar"].append(acik("K8", "gecit", "Z-X", 1.0, 1.2, 2.0, 0.0, ["07", "07"]))  # gap y 1.4..2.6 covers the run
        self.assertEqual(self.mesajlar(plan, "SAHANLIK"), [])

    def test_sahanlik_kosuya_yalniz_degen_esya_sorun_degil(self):
        plan = temel_plan()
        plan["esyalar"].append({"id": "ES4", "mekan": "07", "ad": "sandık", "cokgen": dik(3.0, 2.5, 3.4, 2.9), "yukseklik": 0.5})
        self.assertEqual(self.mesajlar(plan, "SAHANLIK"), [])

    # --- ROTA_BAS / TAVAN_YOLU: the passage head ----------------------------

    def test_rota_bas_gecit_ustlugu_sinirda_gecer(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.05
        self.assertEqual(self.kodlar(plan), [])
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.0
        self.kesin(plan, "ROTA_BAS")
        self.assertIn("K1", self.mesajlar(plan, "ROTA_BAS")[0])

    def test_rota_bas_gecit_ustlugu_esikten_olculur(self):
        plan = temel_plan()
        k1 = bul(plan["acikliklar"], "K1")
        k1["esik"], k1["yukseklik"] = 0.4, 1.65  # 0.4 m above the floors of 01 and 07: 1.65 m of clearance
        self.assertTrue(any("K1" in m and "1.65" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        k1["yukseklik"] = 2.05
        self.assertEqual(self.kodlar(plan), [])

    def test_rota_bas_rotasiz_gecit_de_denetlenir(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K2")["yukseklik"] = 1.0  # no route crosses K2, the door is still checked
        self.kesin(plan, "ROTA_BAS")
        self.assertIn("K2", self.mesajlar(plan, "ROTA_BAS")[0])

    def test_rota_bas_gecit_ustlugu_iki_mekanin_yuksek_dosemesinden_olculur(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "01")["doseme"] = 0.4  # K1 joins 01 (0.4) and 07 (0.0); its head 2.2 is 1.8 above the higher floor
        self.assertTrue(any("K1" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.45  # 2.45 - 0.4 = 2.05 passes
        self.assertEqual(self.mesajlar(plan, "ROTA_BAS"), [])

    @staticmethod
    def giris_merdiveni(baslangic, yon="G", alt="07", ust="01", alt_kot=0.0, ust_kot=0.4, riht_sayisi=2, riht=0.2):
        """A step 1.3 m wide (the gap of K1 is 1.6 m wide, its wall is 0.4 m thick on y = 0); two risers unless told otherwise."""
        return {"id": "S3", "ad": "Giriş basamakları", "tur": "hizmet", "alt_mekan": alt, "ust_mekan": ust,
                "baslangic": baslangic, "yon": yon, "genislik": 1.3, "riht_sayisi": riht_sayisi, "riht": riht,
                "basamak": 0.3, "alt_kot": alt_kot, "ust_kot": ust_kot, "tavan_yolu": False}

    def yuksek_avlu(self, merdiven=None):
        """K1 joins 01 (floor 0.4) and 07 (floor 0.0); its sill is 0.0, its head 2.2."""
        plan = temel_plan()
        bul(plan["mekanlar"], "01")["doseme"] = 0.4
        if merdiven is not None:
            plan["merdivenler"].append(merdiven)
        return plan

    def test_rota_bas_uzak_merdiven_gecidi_muaf_etmez(self):
        plan = self.yuksek_avlu(self.giris_merdiveni([2.0, -3.0]))  # joins 07 and 01, but nowhere near K1
        self.assertTrue(any("K1" in m and "1.80" in m for m in self.mesajlar(plan, "ROTA_BAS")))

    def test_rota_bas_esige_dayanan_merdiven_esikten_olcer(self):
        plan = self.yuksek_avlu(self.giris_merdiveni([6.8, -0.2]))  # first riser line on the face of the gap (y = -0.2), level 0.0
        self.assertEqual(self.mesajlar(plan, "ROTA_BAS"), [])  # 2.2 - esik 0.0 >= 2.05
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.0
        self.assertTrue(any("K1" in m and "2.00" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.2
        bul(plan["acikliklar"], "K1")["esik"] = 0.1  # the stair end is at 0.0, not at the sill: the higher floor counts again
        self.assertTrue(any("K1" in m and "1.90" in m for m in self.mesajlar(plan, "ROTA_BAS")))

    def test_rota_bas_alcak_taraftaki_merdiven_muaf_etmez(self):
        # the same step, but on the low side of the wall (07, y > 0): it does not look into the higher floor of 01
        plan = self.yuksek_avlu(self.giris_merdiveni([6.8, 0.2], yon="K"))
        self.assertTrue(any("K1" in m and "1.80" in m for m in self.mesajlar(plan, "ROTA_BAS")))

    def test_rota_bas_gecidi_ancak_bir_santim_kapsayan_merdiven_muaf_etmez(self):
        plan = self.yuksek_avlu(self.giris_merdiveni([8.24, -0.2]))  # its riser covers 1 cm of the gap (7.59 to 7.6)
        self.assertTrue(any("K1" in m and "1.80" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        plan = self.yuksek_avlu(self.giris_merdiveni([6.8, -0.2]))  # the same step centred on it covers 1.3 m of 1.6 m
        self.assertEqual(self.mesajlar(plan, "ROTA_BAS"), [])

    def test_rota_bas_baska_katin_merdiveni_kapiyi_etkilemez(self):
        def zemin_merdiveni(baslangic):
            m = self.giris_merdiveni(baslangic, yon="K", ust="30", ust_kot=3.5, riht_sayisi=7, riht=0.5)
            return m

        plan = temel_plan()
        plan["mekanlar"].append(mekan("30", "Yüksek yer", "zemin", 3.5, None, dik(-5, -5, -4, -4), ic=False))
        plan["merdivenler"].append(zemin_merdiveni([6.0, 3.9]))  # a zemin run under the gap of K3 (ust level, wall U-O)
        self.assertEqual(self.mesajlar(plan, "SEMA"), [])
        self.assertFalse(any("K3" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        plan["merdivenler"][-1] = zemin_merdiveni([1.0, 3.9])  # the same run under the gap of K2 (zemin level, wall Z-O)
        self.assertTrue(any("K2" in m for m in self.mesajlar(plan, "ROTA_BAS")))

    def test_rota_bas_gecitten_gecen_merdiven_ust_kotundan_olcer(self):
        plan = self.yuksek_avlu(self.giris_merdiveni([6.8, 0.2]))  # the run (y 0.2 to -0.1) climbs through the gap under the lintel
        self.assertTrue(any("K1" in m and "1.80" in m for m in self.mesajlar(plan, "ROTA_BAS")))
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.45
        self.assertEqual(self.mesajlar(plan, "ROTA_BAS"), [])  # 2.45 - ust_kot 0.4 = 2.05

    def test_rota_bas_ustlugu_olmayan_gecit_atlanir(self):
        plan = temel_plan()
        bul(plan["mekanlar"], "01")["doseme"] = 1.0  # 2.6 - 1.0 = 1.6 would fail
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.5
        self.assertTrue(any("K1" in m for m in self.mesajlar(plan, "ROTA_BAS")))  # wall top 2.6: a 0.1 m lintel is left
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.6  # head at the wall top: no lintel
        self.assertEqual(self.mesajlar(plan, "ROTA_BAS"), [])

    def test_sema_esik_alcak_dosemenin_altinda(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K1")["esik"] = -0.004  # within 0.005 of the lower floor (0.0)
        self.assertEqual(self.kodlar(plan), [])
        bul(plan["acikliklar"], "K1")["esik"] = -0.1
        self.kesin(plan, "SEMA")
        self.assertIn("K1", self.mesajlar(plan, "SEMA")[0])

    def test_rota_bas_gecit_tek_rapor(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K1")["yukseklik"] = 2.0  # R1 crosses K1: one line, from the passage rule
        self.assertEqual(len(self.mesajlar(plan, "ROTA_BAS")), 1)

    def test_rota_bas_tavan_duvarindaki_gecit_1_40(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("T-1", "tavan", [1.2, 3.75], [6.6, 3.75], 5.375, 7.6, "ahsap", 0.1))
        plan["acikliklar"].append(acik("T-K", "gecit", "T-1", 3.0, 1.0, 1.4, 5.375, ["24", "24"]))
        self.assertEqual(self.kodlar(plan), [])  # head 1.4 over the floor of 24 passes on a tavan wall
        bul(plan["acikliklar"], "T-K")["yukseklik"] = 1.3
        self.kesin(plan, "ROTA_BAS")
        self.assertIn("T-K", self.mesajlar(plan, "ROTA_BAS")[0])

    def test_merdiven_bas_tavan_yolu_merdiveni_2_05_kuralindan_muaf(self):
        plan = temel_plan()
        plan["kirisler"].append({"id": "KT", "kat": "ust", "a": [2.0, 0.2], "b": [2.0, 3.8], "genislik": 0.2, "alt": 4.0})
        self.assertEqual(self.mesajlar(plan, "MERDIVEN_BAS"), [])

    # --- TASIYICI: tavan walls, beams, beam ends ----------------------------

    def test_tasiyici_kiris_zemin_duvarini_degistirir(self):
        plan = temel_plan()
        plan["duvarlar"] = [d for d in plan["duvarlar"] if d["id"] != "Z-K"]
        plan["kirisler"].append({"id": "KR4", "kat": "zemin", "a": [0.0, 7.0], "b": [8.0, 7.0], "genislik": 0.3, "alt": 2.3})
        self.assertEqual(self.kodlar(plan), [])

    def test_tasiyici_tavan_duvari_ust_duvar_ya_da_kiris_ister(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("T-1", "tavan", [1.2, 2.6], [6.6, 2.6], 5.375, 7.6, "ahsap", 0.15))
        self.kesin(plan, "TASIYICI")
        self.assertIn("T-1", self.mesajlar(plan, "TASIYICI")[0])
        plan["kirisler"].append({"id": "KU", "kat": "ust", "a": [0.2, 2.6], "b": [7.8, 2.6], "genislik": 0.2, "alt": 5.0})
        self.assertEqual(self.kodlar(plan), [])

    def test_tasiyici_tavan_duvarini_zemin_kirisi_tasimaz(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("T-1", "tavan", [1.2, 2.6], [6.6, 2.6], 5.375, 7.6, "ahsap", 0.15))
        plan["kirisler"].append({"id": "KZ", "kat": "zemin", "a": [0.2, 2.6], "b": [7.8, 2.6], "genislik": 0.2, "alt": 2.3})
        self.assertIn("TASIYICI", self.kodlar(plan))

    def test_tasiyici_tavan_duvarini_ust_duvari_tasir(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("T-1", "tavan", [1.2, 3.8], [6.6, 3.8], 5.375, 7.6, "ahsap", 0.15))
        self.assertEqual(self.kodlar(plan), [])  # the ust wall U-O (y = 4.0) is within half its width plus 0.05
        plan["duvarlar"][-1]["a"], plan["duvarlar"][-1]["b"] = [1.2, 3.6], [6.6, 3.6]
        self.assertIn("TASIYICI", self.kodlar(plan))

    def test_tasiyici_dolgu_tavan_duvarini_tasimaz(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("T-1", "tavan", [1.2, 2.6], [6.6, 2.6], 5.375, 7.6, "ahsap", 0.15))
        plan["dolgular"].append({"id": "DG2", "kat": "zemin", "cokgen": dik(0.0, 2.0, 8.0, 3.2)})
        self.assertIn("TASIYICI", self.kodlar(plan))

    def test_tasiyici_kiris_ucu_havada(self):
        plan = temel_plan()
        bul(plan["kirisler"], "KR1")["b"] = [6.0, 0.9]
        self.kesin(plan, "TASIYICI")
        self.assertIn("KR1", self.mesajlar(plan, "TASIYICI")[0])

    def test_tasiyici_kiris_ucu_duvar_govdesine_oturur(self):
        plan = temel_plan()
        bul(plan["kirisler"], "KR1")["b"] = [7.8, 0.9]
        self.assertEqual(self.kodlar(plan), [])
        bul(plan["kirisler"], "KR1")["b"] = [7.7, 0.9]  # 0.3 from the wall's centreline: more than 0.2 + 0.05
        self.kesin(plan, "TASIYICI")

    def test_tasiyici_kiris_ucu_kapi_boslugunda_oturmaz(self):
        plan = temel_plan()
        plan["kirisler"].append({"id": "KG", "kat": "ust", "a": [7.0, 0.2], "b": [7.0, 3.8], "genislik": 0.2, "alt": 5.0})
        self.assertEqual(self.kodlar(plan), [])
        kg = bul(plan["kirisler"], "KG")
        kg["a"], kg["b"] = [6.0, 0.2], [6.0, 3.8]  # its end now stands over the doorway K3 (y = 4.0, x 5.55..6.45)
        self.kesin(plan, "TASIYICI")
        self.assertIn("KG", self.mesajlar(plan, "TASIYICI")[0])

    def test_tasiyici_kiris_ucu_direge_oturur(self):
        plan = temel_plan()
        plan["kirisler"].append({"id": "KA", "kat": "ust", "a": [0.2, 6.0], "b": [3.0, 6.0], "genislik": 0.2, "alt": 5.0})
        self.kesin(plan, "TASIYICI")
        plan["direkler"].append({"id": "DU", "kat": "ust", "merkez": [3.0, 6.0], "boyut": 0.2})
        self.assertEqual(self.kodlar(plan), [])
        plan["direkler"][-1]["kat"] = "zemin"  # a post of another level does not carry it
        self.assertIn("TASIYICI", self.kodlar(plan))

    def test_tasiyici_kiris_ucu_baska_kirise_oturur(self):
        plan = temel_plan()
        plan["kirisler"].append({"id": "KA", "kat": "ust", "a": [0.2, 6.0], "b": [3.0, 6.0], "genislik": 0.2, "alt": 5.0})
        plan["kirisler"].append({"id": "KB", "kat": "ust", "a": [3.0, 4.2], "b": [3.0, 6.8], "genislik": 0.2, "alt": 5.0})
        self.assertEqual(self.kodlar(plan), [])
        plan["kirisler"].pop()
        self.kesin(plan, "TASIYICI")
        self.assertIn("KA", self.mesajlar(plan, "TASIYICI")[0])

    def test_tasiyici_kiris_kendi_ucuna_oturmaz(self):
        plan = temel_plan()
        plan["kirisler"].append({"id": "KA", "kat": "ust", "a": [3.0, 5.0], "b": [3.0, 6.0], "genislik": 0.2, "alt": 5.0})
        self.assertEqual(len(self.mesajlar(plan, "TASIYICI")), 1)  # both ends hang in the air: one line for the beam

    # --- KANAT: wall, post, stair ---------------------------------------------

    def test_kanat_duvar_govdesine_carpar(self):
        plan = temel_plan()
        self.assertEqual(self.mesajlar(plan, "KANAT"), [])
        plan["duvarlar"].append(duvar("Z-Y", "zemin", [1.0, 4.6], [1.0, 6.5], 0.0, 2.6))
        self.assertTrue(any("K2" in m and "Z-Y" in m for m in self.mesajlar(plan, "KANAT")))

    def test_kanat_dik_duvar_ayni_duvarin_govdesi_sayilmaz(self):
        plan = temel_plan()  # the leaf of K2 touches only its own wall Z-O
        self.assertEqual(self.mesajlar(plan, "KANAT"), [])

    def test_kanat_direge_carpar(self):
        plan = temel_plan()
        plan["direkler"].append({"id": "DK2", "kat": "zemin", "merkez": [1.0, 4.8], "boyut": 0.2})
        self.assertTrue(any("K2" in m and "DK2" in m for m in self.mesajlar(plan, "KANAT")))

    def test_kanat_merdivene_carpar(self):
        plan = temel_plan()
        bul(plan["acikliklar"], "K2")["kanat"]["yon"] = "07"  # the leaf now swings into the taşlık, y 2.9..3.8
        self.assertEqual(self.mesajlar(plan, "KANAT"), [])
        bul(plan["merdivenler"], "S1")["baslangic"] = [0.6, 3.2]
        self.assertTrue(any("K2" in m and "S1" in m for m in self.mesajlar(plan, "KANAT")))

    # --- GORUS -------------------------------------------------------------

    def test_gorus_arkadaki_duvar_gormeyi_keser(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("A9", "dis", [3, -5], [9, -5], 0.0, 2.0, "avlu"))
        self.kesin(plan, "GORUS")
        mesajlar = self.mesajlar(plan, "GORUS")
        self.assertEqual(len(mesajlar), 3)  # every eye misses the 'duvar' group
        self.assertIn("G1", mesajlar[0])
        self.assertIn("1/3", mesajlar[0])
        self.assertIn("'duvar'", mesajlar[0])
        self.assertIn("A9", mesajlar[0])

    def test_gorus_acikliktan_gecer(self):
        plan = temel_plan()
        plan["duvarlar"].append(duvar("A9", "dis", [3, -5], [9, -5], 0.0, 2.0, "avlu"))
        plan["acikliklar"].append(acik("PX", "gecit", "A9", 3.0, 3.0, 1.2, 0.8, ["01", "01"]))  # 0.8..2.0 m cut out of the wall
        self.assertEqual(self.sonuc(plan)[0], [])
        bul(plan["acikliklar"], "PX")["esik"] = 1.9  # the sill rises above the rays
        self.kesin(plan, "GORUS")

    def test_gorus_cati_altinda_kapali_delikten_acik(self):
        plan = temel_plan()
        plan["catilar"].append({"id": "CX", "tur": "duz", "dikdortgen": [3.0, -4.0, 9.0, -1.5], "oturma": 1.5, "egim": 0,
                                "sacak": 0.0, "kalinlik": 0.3, "kaplama": 0.1})
        self.kesin(plan, "GORUS")
        plan["catilar"][-1]["delikler"] = [[2.9, -4.1, 9.1, -1.4]]
        self.assertEqual(self.sonuc(plan)[0], [])

    def test_gorus_alani_disinda_kalan_hedef(self):
        plan = temel_plan()
        plan["gorusler"][0]["yon"] = 90  # looking east: both groups lie to the south
        self.kesin(plan, "GORUS")
        self.assertIn("görüş alanı dışında", self.mesajlar(plan, "GORUS")[0])

    def test_gorus_zeminin_altindaki_hedef(self):
        plan = temel_plan()
        plan["gorusler"][0]["hedefler"][1]["noktalar"] = [[6.0, -4.0, -0.5]]
        self.kesin(plan, "GORUS")
        self.assertIn("zemin 01", self.mesajlar(plan, "GORUS")[0])

    def test_gorus_bazi_orneklerde_gorunen_hedef(self):
        plan = temel_plan()
        plan["esyalar"].append({"id": "ESX", "mekan": "01", "ad": "sandık", "cokgen": dik(6.05, -1.7, 6.25, -1.3), "yukseklik": 2.0})
        self.kesin(plan, "GORUS")
        (mesaj,) = self.mesajlar(plan, "GORUS")  # only the first of the three eyes, only the 'kuyu' group
        self.assertIn("1/3", mesaj)
        self.assertIn("'kuyu'", mesaj)
        self.assertIn("ESX", mesaj)

    def test_gorus_ornek_konumlari_mesajda(self):
        plan = temel_plan()
        plan["gorusler"][0]["yon"] = 0
        self.assertIn("(6.20, -0.20, 1.62)", self.mesajlar(plan, "GORUS")[0])

    def test_sema_gorusler_zorunlu_anahtar(self):
        plan = temel_plan()
        del plan["gorusler"]
        self.kesin(plan, "SEMA")

    def test_sema_gorus_alanlari(self):
        degisiklikler = {
            "bilinmeyen açıklık": lambda g: g.update(aciklik="YOK"),
            "açıklık bir geçit değil": lambda g: g.update(aciklik="P1", mekan="12"),
            "mekan açıklığın mekanlarından değil": lambda g: g.update(mekan="12"),
            "göz sıfır": lambda g: g.update(goz=0),
            "odak negatif": lambda g: g.update(odak=-1),
            "sensör sıfır": lambda g: g.update(sensor_yuksekligi=0),
            "en_boy sıfır": lambda g: g.update(en_boy=[16, 0]),
            "ornek sıfır": lambda g: g.update(ornek=0),
            "ornek kesirli": lambda g: g.update(ornek=2.5),
            "kenar payı negatif": lambda g: g.update(kenar_payi=-0.1),
            "kenar payı aralığı yutar": lambda g: g.update(kenar_payi=0.8),
            "hedef yok": lambda g: g.update(hedefler=[]),
            "hedefin noktası yok": lambda g: g["hedefler"][0].update(noktalar=[]),
            "nokta iki sayı": lambda g: g["hedefler"][0].update(noktalar=[[1.0, 2.0]]),
            "nokta sayı değil": lambda g: g["hedefler"][0].update(noktalar=[[1.0, 2.0, "z"]]),
            "hedef kimliği yinelenir": lambda g: g["hedefler"][1].update(id="duvar"),
            "hedef adı yok": lambda g: g["hedefler"][0].pop("ad"),
            "anahtar eksik": lambda g: g.pop("yon"),
        }
        for ad, degistir in degisiklikler.items():
            with self.subTest(ad):
                plan = temel_plan()
                degistir(plan["gorusler"][0])
                self.kesin(plan, "SEMA")

    def test_sema_gorus_mekani_duvarin_yuzunde_olmali(self):
        plan = temel_plan()
        k1 = bul(plan["acikliklar"], "K1")
        k1["mekanlar"], k1["kanat"]["yon"] = ["01", "09"], "09"  # 09 is nowhere near K1's faces; the opening itself stays valid
        plan["gorusler"][0]["mekan"] = "09"
        self.kesin(plan, "SEMA")
        self.assertTrue(any("G1" in m and "09" in m for m in self.mesajlar(plan, "SEMA")))

    # --- command line ------------------------------------------------------

    def test_komut_satiri_temiz_ve_ihlalli(self):
        plan_yolu = self.klasor / "konak.json"
        plan_yolu.write_text(json.dumps(temel_plan()), encoding="utf-8")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = denetle.main([str(plan_yolu), "--hikaye", str(self.hikaye)])
        satirlar = cikti.getvalue().strip().splitlines()
        self.assertEqual(kod, 0)
        self.assertEqual(satirlar[-1], "Plan denetimi: 18 kural, 0 ihlal.")
        self.assertEqual(len(satirlar), 2)

        bozuk = temel_plan()
        bul(bozuk["kirisler"], "KR1")["alt"] = 1.9
        plan_yolu.write_text(json.dumps(bozuk), encoding="utf-8")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = denetle.main([str(plan_yolu), "--hikaye", str(self.hikaye)])
        satirlar = cikti.getvalue().strip().splitlines()
        self.assertEqual(kod, 1)
        self.assertTrue(satirlar[0].startswith("ROTA_BAS: "))
        self.assertEqual(satirlar[-1], "Plan denetimi: 18 kural, 1 ihlal.")


KOK = Path(__file__).resolve().parent.parent
GERCEK_PLAN = json.loads((Path(__file__).resolve().parent / "konak.json").read_text(encoding="utf-8"))


class GercekPlanTestleri(unittest.TestCase):
    """plan/konak.json itself: it passes clean, and each mutation trips the rule that guards it.

    A mutation test looks at the lines the mutation adds to what the unmutated plan already reports, so one data
    defect in konak.json shows up in `test_gercek_plan_ihlalsiz` only. The one exception is the sahnisin
    `cikma`/`genislik` measures: SEMA stops every other rule, so they are set from the polygon before the checker runs.
    """

    @classmethod
    def setUpClass(cls):
        cls.taban = set(cls.ihlaller(GERCEK_PLAN))  # computed once

    @staticmethod
    def ihlaller(plan, olcu_esitle=True):
        if olcu_esitle:
            plan = copy.deepcopy(plan)
            plan["sahnisin"]["cikma"], plan["sahnisin"]["genislik"] = denetle.sahnisin_olculeri(plan)
        return denetle.denetle_plan(plan, KOK / "docs" / "HIKAYE.md")[0]

    def plan(self):
        return copy.deepcopy(GERCEK_PLAN)

    def yeni(self, plan):
        """(code, message) lines the mutated plan reports that the real plan does not."""
        return [ihlal for ihlal in self.ihlaller(plan) if ihlal not in self.taban]

    def yeni_kodlar(self, plan):
        return {kod for kod, _ in self.yeni(plan)}

    def yeni_mesajlar(self, plan, kod):
        return [m for k, m in self.yeni(plan) if k == kod]

    def test_gercek_plan_ihlalsiz(self):
        self.assertEqual(self.ihlaller(GERCEK_PLAN, olcu_esitle=False), [])

    def test_kiris_b1_silinirse_tasiyici(self):
        plan = self.plan()
        plan["kirisler"] = [k for k in plan["kirisler"] if k["id"] != "B1"]
        self.assertIn("TASIYICI", self.yeni_kodlar(plan))

    def test_ust_kiris_bu3_silinirse_cihannuma_duvari_tasiyicisiz(self):
        plan = self.plan()
        plan["kirisler"] = [k for k in plan["kirisler"] if k["id"] != "BU3"]
        self.assertTrue(any("GT-CG" in m for m in self.yeni_mesajlar(plan, "TASIYICI")))

    def test_sahnisin_bir_payanda_eksilirse(self):
        for sira in range(len(GERCEK_PLAN["sahnisin"]["payandalar"])):
            with self.subTest(silinen=sira):
                plan = self.plan()
                del plan["sahnisin"]["payandalar"][sira]
                self.assertIn("SAHNISIN", self.yeni_kodlar(plan))

    def test_ahir_kapisi_1_90(self):
        plan = self.plan()
        bul(plan["acikliklar"], "A-AHIR")["yukseklik"] = 1.90
        self.assertTrue(any("A-AHIR" in m for m in self.yeni_mesajlar(plan, "ROTA_BAS")))

    def test_baskapi_0_80(self):
        plan = self.plan()
        bul(plan["acikliklar"], "K-BAS")["genislik"] = 0.80
        self.assertTrue(any("K-BAS" in m for m in self.yeni_mesajlar(plan, "GECIT")))

    def test_su_l3_bir_metre(self):
        plan = self.plan()
        plan["su"]["seviyeler"]["L3"] = 1.0
        self.assertTrue(any(m.startswith("L3") for m in self.yeni_mesajlar(plan, "SU")))

    def test_ana_merdiven_kayarsa_sahanlik(self):
        plan = self.plan()
        bul(plan["merdivenler"], "M-ANA")["baslangic"] = [13.56, 7.15]
        self.assertTrue(any("M-ANA" in m for m in self.yeni_mesajlar(plan, "SAHANLIK")))

    def test_cati_merdiveni_basamak_0_22(self):
        plan = self.plan()
        bul(plan["merdivenler"], "M-CATI")["basamak"] = 0.22
        self.assertTrue(any("M-CATI" in m for m in self.yeni_mesajlar(plan, "BASAMAK")))

    def test_kiris_ana_merdivenin_bas_boslugunda(self):
        plan = self.plan()
        bul(plan["kirisler"], "BU1")["alt"] = 2.0
        self.assertTrue(any("M-ANA" in m for m in self.yeni_mesajlar(plan, "MERDIVEN_BAS")))

    def test_kanat_duvara_carpar(self):
        plan = self.plan()
        bul(plan["acikliklar"], "K-YUK")["genislik"] = 1.6
        self.assertTrue(any("K-YUK" in m and "GU-P10" in m for m in self.yeni_mesajlar(plan, "KANAT")))

    def test_kanat_direge_carpar(self):
        plan = self.plan()
        baglam = denetle.Baglam(plan, KOK / "docs" / "HIKAYE.md")
        savrulma = denetle.kanat_savrulmalari(baglam, bul(plan["acikliklar"], "K-BAS"))[0]
        merkez = [sum(p[i] for p in savrulma) / len(savrulma) for i in (0, 1)]
        plan["direkler"].append({"id": "P-DENEME", "kat": "ust", "merkez": merkez, "boyut": 0.2})
        self.assertTrue(any("K-BAS" in m and "P-DENEME" in m for m in self.yeni_mesajlar(plan, "KANAT")))

    def test_kanat_merdivene_carpar(self):
        plan = self.plan()
        bul(plan["acikliklar"], "A-GIRIS")["kanat"]["yon"] = "01"  # the leaves now swing out over the entrance steps
        self.assertTrue(any("A-GIRIS" in m and "M-GIRIS" in m for m in self.yeni_mesajlar(plan, "KANAT")))

    def test_giris_basamagi_kapi_araligindan_gecerse_rota_bas(self):
        plan = self.plan()
        bul(plan["merdivenler"], "M-GIRIS")["baslangic"] = [10.0, 0.7]  # the run now climbs through the A-GIRIS gap
        self.assertTrue(any("A-GIRIS" in m for m in self.yeni_mesajlar(plan, "ROTA_BAS")))

    def test_cihannuma_penceresinin_ic_mekani_24_degilse_pencere(self):
        plan = self.plan()
        bul(plan["acikliklar"], "P-CIH-G1")["mekanlar"] = ["23", None]
        self.assertTrue(any("P-CIH-G1" in m for m in self.yeni_mesajlar(plan, "PENCERE")))

    def test_cihannuma_tavani_alcalirsa_tavan_yolu(self):
        plan = self.plan()
        bul(plan["mekanlar"], "24")["tavan"] = 9.2  # 2.00 m net over the floor at +7,20
        self.assertTrue(any("cihannüma 24" in m for m in self.yeni_mesajlar(plan, "TAVAN_YOLU")))

    def test_gecit_ustlugu_asagi_inerse_rota_bas(self):
        plan = self.plan()
        bul(plan["acikliklar"], "K-CIH")["yukseklik"] = 1.0  # the attic-way door K-CIH is on a tavan wall: limit 1.40
        self.assertTrue(any("K-CIH" in m for m in self.yeni_mesajlar(plan, "ROTA_BAS")))

    def test_avlu_kapisi_eski_yerine_alinirsa_gorus(self):
        plan = self.plan()
        bul(plan["acikliklar"], "A-AVLU")["merkez"] = 2.9  # the gate back at y = -2.6: the façade is no longer 9 m away
        self.assertIn("GORUS", self.yeni_kodlar(plan))

    def test_samanlik_dami_yukselirse_gorus(self):
        plan = self.plan()
        # The outbuilding roof rises into the road and lake sight lines. (At 3.3 its underside, 2.9, passes over them: no breach.)
        bul(plan["catilar"], "C-SAMAN")["oturma"] = 1.3
        self.assertTrue(any("C-SAMAN" in m for m in self.yeni_mesajlar(plan, "GORUS")))

    def test_istinat_duvari_yukselirse_gorus(self):
        plan = self.plan()
        bul(plan["duvarlar"], "SK-1")["ust"] = 0.9  # 0.3 m more than drawn: still clear
        self.assertEqual(self.yeni_mesajlar(plan, "GORUS"), [])
        bul(plan["duvarlar"], "SK-1")["ust"] = 1.5
        self.assertTrue(any("SK-1" in m for m in self.yeni_mesajlar(plan, "GORUS")))

    def test_avlu_guney_duvari_yukselirse_gorus(self):
        plan = self.plan()
        bul(plan["duvarlar"], "AV-G")["ust"] = 1.5
        self.assertTrue(any("AV-G" in m for m in self.yeni_mesajlar(plan, "GORUS")))

    def test_kamera_kuzeydoguya_donerse_gorus(self):
        plan = self.plan()
        bul(plan["gorusler"], "G1")["yon"] = 20  # the lake and the road end drop out of the field
        self.assertTrue(any("görüş alanı dışında" in m for m in self.yeni_mesajlar(plan, "GORUS")))

    def test_dis_basamakli_merdiven_dis_ve_zemin_engeli(self):
        baglam = denetle.Baglam(self.plan(), KOK / "docs" / "HIKAYE.md")
        for kimlik in ("M-GIRIS", "M-DEPO"):
            for kat in ("dis", "zemin"):
                self.assertIn(kimlik, {e.id for e in denetle.engeller(baglam, kat)}, (kimlik, kat))
        self.assertNotIn("M-ANA", {e.id for e in denetle.engeller(baglam, "dis")})


if __name__ == "__main__":
    unittest.main()
