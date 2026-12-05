"""Tests for plan/geometri.py (K5): the lookups the checker and the drawings share."""

import math
import unittest

import geometri


def dik(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def mekan(kimlik, kat, cokgen, doseme=0.0, tavan=None, icinde=None):
    sonuc = {"id": kimlik, "ad": kimlik, "kat": kat, "doseme": doseme, "tavan": tavan, "ic": True, "cokgen": cokgen}
    if icinde:
        sonuc["icinde"] = icinde
    return sonuc


KIRMA = {"id": "C", "tur": "kirma", "dikdortgen": [0.0, 0.0, 10.0, 10.0], "oturma": 5.0, "egim": 20, "sacak": 1.0,
         "kalinlik": 0.2, "kaplama": 0.05}


def kucuk_plan():
    return {
        "katlar": [{"id": "dis", "ad": "d", "sira": 0}, {"id": "zemin", "ad": "z", "sira": 1},
                   {"id": "ust", "ad": "u", "sira": 2}, {"id": "tavan", "ad": "t", "sira": 3}],
        "mekanlar": [
            mekan("A", "dis", dik(0, -10, 10, 0)),
            mekan("B", "dis", dik(4, -6, 6, -4), icinde="A"),
            mekan("Z", "zemin", dik(0, 0, 10, 10), 0.0, 2.6),
            mekan("U", "ust", dik(0, 0, 10, 10), 3.0, 5.5),
            mekan("T", "tavan", dik(0, 0, 10, 10), 6.0, "cati:C"),
        ],
        "duvarlar": [{"id": "W", "kat": "zemin", "a": [0, 0], "b": [8, 0], "kalinlik": 0.4, "alt": 0.0, "ust": 2.6, "tur": "tas"}],
        "acikliklar": [{"id": "K", "tur": "kapi", "duvar": "W", "merkez": 4.0, "genislik": 1.0, "yukseklik": 2.0, "esik": 0.0,
                        "mekanlar": ["Z", "A"], "kanat": {"sayi": 1, "mentese": "a", "yon": "A"}}],
        "bosluklar": [{"id": "V", "kat": "ust", "cokgen": dik(2, 2, 3, 3)}],
        "kirisler": [{"id": "BK", "kat": "zemin", "a": [7, 1], "b": [7, 3], "genislik": 0.2, "alt": 2.2}],
        "catilar": [KIRMA],
    }


class GeometriTestleri(unittest.TestCase):
    def test_nokta_cokgende_kenar_icerde_sayilir(self):
        kare = dik(0, 0, 2, 2)
        self.assertTrue(geometri.nokta_cokgende((1, 0), kare))  # on an edge
        self.assertTrue(geometri.nokta_cokgende((2, 2), kare))  # on a corner
        self.assertTrue(geometri.nokta_cokgende((1, 1), kare))
        self.assertFalse(geometri.nokta_cokgende((2.001, 1), kare))
        l_sekli = [[0, 0], [4, 0], [4, 1], [1, 1], [1, 4], [0, 4]]
        self.assertTrue(geometri.nokta_cokgende((0.5, 3.0), l_sekli))
        self.assertFalse(geometri.nokta_cokgende((2.0, 2.0), l_sekli))

    def test_aralik_cikar_ve_duvar_govdeleri(self):
        self.assertEqual(geometri.aralik_cikar(0.0, 10.0, [(2.0, 3.0), (2.5, 4.0), (9.0, 12.0)]), [(0.0, 2.0), (4.0, 9.0)])
        parcalar = geometri.duvar_govdeleri([0, 0], [8, 0], 0.4, [(3.2, 4.8)])
        self.assertEqual(len(parcalar), 2)
        self.assertAlmostEqual(max(x for parca in parcalar for x, _ in parca), 8.2)  # the end extension is not cut
        self.assertEqual(len(geometri.duvar_govdeleri([0, 0], [8, 0], 0.4, [])), 1)

    def test_duvar_noktasi_ve_yuzler(self):
        duvar = {"a": [1.0, 1.0], "b": [1.0, 5.0], "kalinlik": 0.4}
        self.assertEqual(geometri.duvar_noktasi(duvar, 2.0), (1.0, 3.0))
        eksi, arti = geometri.yuz_noktalari(duvar, 2.0)
        self.assertAlmostEqual(arti[0], 1.0 - 0.25)  # left of a north-running wall is west
        self.assertAlmostEqual(eksi[0], 1.0 + 0.25)

    def test_cati_uzaklik_kosede_hipot_yok(self):
        kutu = [0.0, 0.0, 10.0, 10.0]
        self.assertEqual(geometri.cati_uzaklik(kutu, 4.0, 3.0), 3.0)
        self.assertEqual(geometri.cati_uzaklik(kutu, -1.0, 5.0), -1.0)
        self.assertEqual(geometri.cati_uzaklik(kutu, -1.0, -1.0), -1.0)  # -max(dx, dy), not -hypot
        self.assertEqual(geometri.cati_uzaklik(kutu, 12.0, -0.5), -2.0)

    def test_cati_alt_ve_ust_duzlemsel(self):
        tg = math.tan(math.radians(20))
        self.assertAlmostEqual(geometri.cati_alt(KIRMA, 5.0, 5.0), 5.0 + tg * 5 - 0.2)  # the formula holds up to the ridge
        self.assertAlmostEqual(geometri.cati_ust(KIRMA, 5.0, 5.0), 5.0 + tg * 5 + 0.05)
        self.assertAlmostEqual(geometri.cati_alt(KIRMA, -0.8, -0.8), 5.0 - tg * 0.8 - 0.2)  # eave corner
        duz = {"tur": "duz", "dikdortgen": [0, 0, 4, 4], "oturma": 3.0, "kalinlik": 0.4, "kaplama": 0.1}
        self.assertAlmostEqual(geometri.cati_alt(duz, 2.0, 2.0), 2.6)
        self.assertAlmostEqual(geometri.cati_ust(duz, 2.0, 2.0), 3.1)

    def test_cati_deligi_catiyi_kaldirir(self):
        delikli = {**KIRMA, "delikler": [[3.0, 3.0, 5.0, 5.0]]}
        self.assertIsNone(geometri.cati_alt(delikli, 4.0, 4.0))
        self.assertIsNone(geometri.cati_ust(delikli, 3.0, 4.0))  # the boundary belongs to the hole
        self.assertIsNotNone(geometri.cati_alt(delikli, 6.0, 4.0))
        self.assertIsNotNone(geometri.cati_alt(KIRMA | {"delikler": []}, 4.0, 4.0))

    def test_yerinde_mekan_icinde_kazanir_ve_kenar_icerde(self):
        dizin = geometri.Dizin(kucuk_plan())
        self.assertEqual(dizin.yerinde_mekan(5, -5, "dis")["id"], "B")
        self.assertEqual(dizin.yerinde_mekan(4, -5, "dis")["id"], "B")  # on B's edge: B still wins
        self.assertEqual(dizin.yerinde_mekan(1, -1, "dis")["id"], "A")
        self.assertIsNone(dizin.yerinde_mekan(11, -1, "dis"))
        self.assertIsNone(dizin.yerinde_mekan(1, -1, "yok"))

    def test_tavan_yuksekligi_bosluk_ve_cati(self):
        dizin = geometri.Dizin(kucuk_plan())
        self.assertEqual(dizin.tavan_yuksekligi(8, 8, "zemin"), 2.6)
        self.assertEqual(dizin.tavan_yuksekligi(2.5, 2.5, "zemin"), 5.5)  # hole in the ust floor above
        self.assertAlmostEqual(dizin.tavan_yuksekligi(5, 5, "tavan"), geometri.cati_alt(KIRMA, 5, 5))
        self.assertEqual(dizin.tavan_yuksekligi(5, -5, "dis"), math.inf)
        self.assertEqual(dizin.tavan_yuksekligi(50, 50, "zemin"), math.inf)

    def test_tavan_cati_deliginde_sinirsiz(self):
        plan = kucuk_plan()
        plan["catilar"] = [{**KIRMA, "delikler": [[3.0, 3.0, 5.0, 5.0]]}]
        dizin = geometri.Dizin(plan)
        self.assertEqual(dizin.tavan_yuksekligi(4, 4, "tavan"), math.inf)
        self.assertLess(dizin.tavan_yuksekligi(6, 4, "tavan"), math.inf)

    def test_kiris_siniri_ve_net_tavan(self):
        dizin = geometri.Dizin(kucuk_plan())
        self.assertEqual(dizin.kiris_siniri(7.0, 2.0, 0.0), 2.2)
        self.assertEqual(dizin.kiris_siniri(7.0, 2.0, 2.2), math.inf)  # the beam is not above a floor at its own underside
        self.assertEqual(dizin.kiris_siniri(7.5, 2.0, 0.0), math.inf)
        self.assertEqual(dizin.net_tavan(7.0, 2.0, "zemin", 0.0), 2.2)
        self.assertEqual(dizin.net_tavan(8.0, 8.0, "zemin", 0.0), 2.6)

    def test_gecit_araliklari_ve_govde(self):
        dizin = geometri.Dizin(kucuk_plan())
        self.assertEqual(dizin.gecit_araliklari, {"W": [(3.5, 4.5)]})
        self.assertEqual(dizin.govde_araliklari(dizin.duvar["W"]), [(-0.2, 3.5), (4.5, 8.2)])
        self.assertAlmostEqual(abs(geometri.cokgen_alani(dizin.gecit_boslugu(dizin.gecitler[0]))), 1.0 * 0.4)

    def test_kanat_tarafi(self):
        dizin = geometri.Dizin(kucuk_plan())
        duvar, kapi = dizin.duvar["W"], dizin.plan["acikliklar"][0]
        # W runs east along y = 0: Z (zemin) is on its north face (the left of a->b), A (dis) on the south face.
        self.assertEqual(dizin.kanat_tarafi(duvar, kapi), -1.0)
        kapi_z = {**kapi, "kanat": {**kapi["kanat"], "yon": "Z"}}
        self.assertEqual(dizin.kanat_tarafi(duvar, kapi_z), 1.0)
        kapi_yok = {**kapi, "kanat": {**kapi["kanat"], "yon": "U"}}
        self.assertIsNone(dizin.kanat_tarafi(duvar, kapi_yok))

    def test_merdiven_geometrisi(self):
        m = {"yon": "D", "baslangic": [1.0, 2.0], "genislik": 1.0, "riht_sayisi": 5, "riht": 0.2, "basamak": 0.25,
             "alt_kot": 0.0, "ust_kot": 1.0, "tur": "ana"}
        d, n, kosu = geometri.merdiven_olculeri(m)
        self.assertEqual((d, n), ((1.0, 0.0), (-0.0, 1.0)))
        self.assertAlmostEqual(kosu, 1.0)
        self.assertEqual(geometri.merdiven_cokgeni(m), [(1.0, 2.5), (2.0, 2.5), (2.0, 1.5), (1.0, 1.5)])
        cizgiler = geometri.riht_cizgileri(m)
        self.assertEqual(len(cizgiler), 5)
        self.assertEqual(cizgiler[0], ((1.0, 2.5), (1.0, 1.5)))
        self.assertEqual(cizgiler[-1][0], (2.0, 2.5))
        alt, ust = geometri.sahanlik_dikdortgeni(m, "alt"), geometri.sahanlik_dikdortgeni(m, "ust")
        self.assertEqual((alt[0], alt[2]), ((-0.5, 1.5), (1.0, 2.5)))
        self.assertEqual((ust[0], ust[2]), ((2.0, 1.5), (3.5, 2.5)))
        self.assertEqual(geometri.sahanlik_uzunlugu({**m, "tur": "hizmet"}), 1.20)
        basamaklar = list(geometri.basamak_noktalari(m))
        self.assertEqual([i for i, _, _ in basamaklar], [1, 2, 3, 4])
        self.assertAlmostEqual(basamaklar[0][1], 0.2)
        self.assertAlmostEqual(basamaklar[-1][1], 0.8)
        self.assertEqual(len(basamaklar[0][2]), 9)

    def test_ornek_mesafeleri(self):
        self.assertEqual(geometri.ornek_mesafeleri(0.0), [0.0])
        mesafeler = geometri.ornek_mesafeleri(0.12)
        self.assertEqual(len(mesafeler), 4)
        self.assertEqual(mesafeler[-1], 0.12)
        tam = geometri.ornek_mesafeleri(1.0)
        self.assertEqual(len(tam), 21)
        self.assertEqual(tam[-1], 1.0)

    def test_payanda_konumu(self):
        yatay = {"a": [2.0, 0.0], "b": [10.0, 0.0]}
        dikey = {"a": [0.0, 10.0], "b": [0.0, 2.0]}
        self.assertAlmostEqual(geometri.payanda_konumu(yatay, 5.0), 3.0)
        self.assertAlmostEqual(geometri.payanda_konumu(dikey, 7.0), 3.0)
        self.assertEqual((geometri.sahnisin_ekseni(yatay), geometri.sahnisin_ekseni(dikey)), (0, 1))

    def test_iki_arac_paylasilan_aramalarin_kopyasini_tutmaz(self):
        import ciz
        import denetle

        paylasilan = {
            ad: nesne for ad, nesne in vars(geometri).items()
            if callable(nesne) and getattr(nesne, "__module__", None) == "geometri" and not ad.startswith("_")
        }
        self.assertGreater(len(paylasilan), 20)
        for modul in (ciz, denetle):
            for ad, nesne in paylasilan.items():
                if ad in vars(modul):
                    with self.subTest(modul=modul.__name__, ad=ad):
                        self.assertIs(vars(modul)[ad], nesne)
        self.assertTrue(issubclass(ciz.Konak, geometri.Dizin))
        self.assertTrue(issubclass(denetle.Baglam, geometri.Dizin))


if __name__ == "__main__":
    unittest.main()
