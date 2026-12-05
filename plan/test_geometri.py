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


def gorus_plani():
    """A gate in the wall x = 0 (gap y -0.6..0.6, 0..2.2 m) looking east over an open court; five eyes 0.15 m apart."""
    return {
        "katlar": [{"id": "dis", "ad": "d", "sira": 0}],
        "mekanlar": [
            mekan("A", "dis", dik(0, -10, 30, 10)),
            mekan("B", "dis", dik(-10, -10, 0, 10)),
        ],
        "duvarlar": [
            {"id": "W", "kat": "dis", "a": [0, -5], "b": [0, 5], "kalinlik": 0.4, "alt": 0.0, "ust": 3.0, "tur": "avlu"},
        ],
        "acikliklar": [
            {"id": "K", "tur": "kapi", "duvar": "W", "merkez": 5.0, "genislik": 1.2, "yukseklik": 2.2, "esik": 0.0,
             "mekanlar": ["B", "A"]},
        ],
        "esyalar": [],
        "catilar": [],
        "arazi": [],
        "gorusler": [{
            "id": "G", "ad": "g", "aciklik": "K", "mekan": "A", "goz": 1.62, "yon": 90, "odak": 20.8,
            "sensor_yuksekligi": 24.0, "en_boy": [16, 9], "ornek": 5, "kenar_payi": 0.3, "hedefler": [],
        }],
    }


class GorusTestleri(unittest.TestCase):
    def goruyor(self, plan, hedef, gorus=None):
        """Per eye sample: True when the target is in the field of view and nothing blocks the segment."""
        dizin = geometri.Dizin(plan)
        g = gorus or plan["gorusler"][0]
        return [
            geometri.gorus_alaninda_mi(g, goz, hedef) and dizin.gorus_engeli(goz, hedef) is None
            for goz in dizin.gorus_gozleri(g)
        ]

    def test_goz_noktalari_kapi_esiginde_mekan_yuzunde(self):
        plan = gorus_plani()
        gozler = geometri.Dizin(plan).gorus_gozleri(plan["gorusler"][0])
        self.assertEqual([tuple(round(v, 9) for v in goz) for goz in gozler],
                         [(0.2, y, 1.62) for y in (-0.3, -0.15, 0.0, 0.15, 0.3)])
        tek = {**plan["gorusler"][0], "ornek": 1}
        self.assertEqual(geometri.Dizin(plan).gorus_gozleri(tek), [(0.2, 0.0, 1.62)])
        plan["gorusler"][0]["mekan"] = "B"  # the other face of the wall
        self.assertAlmostEqual(geometri.Dizin(plan).gorus_gozleri(plan["gorusler"][0])[2][0], -0.2)

    def test_acik_alanda_hepsi_gorur(self):
        self.assertEqual(self.goruyor(gorus_plani(), (10.0, 0.0, 1.6)), [True] * 5)

    def test_gorus_alani_yatay_ve_dusey(self):
        g = gorus_plani()["gorusler"][0]
        goz = (0.2, 0.0, 1.62)
        self.assertTrue(geometri.gorus_alaninda_mi(g, goz, (10.0, 9.0, 1.62)))  # 9.8 ahead, 9 aside: 42.6 degrees
        self.assertFalse(geometri.gorus_alaninda_mi(g, goz, (10.0, 11.0, 1.62)))  # 48.3 degrees: past the half field of 45.7
        self.assertFalse(geometri.gorus_alaninda_mi(g, goz, (-5.0, 0.0, 1.62)))  # behind the camera
        self.assertFalse(geometri.gorus_alaninda_mi({**g, "yon": 0}, goz, (10.0, 0.0, 1.62)))  # looking north
        self.assertTrue(geometri.gorus_alaninda_mi(g, goz, (10.0, 0.0, 7.0)))  # 5.38 up over 9.8 ahead: inside tan 30
        self.assertFalse(geometri.gorus_alaninda_mi(g, goz, (10.0, 0.0, 8.0)))  # 6.38 over 9.8: past it

    def test_duvarin_arkasi_gorunmez_pencereden_gorunur(self):
        plan = gorus_plani()
        hedef = (10.0, 0.0, 1.6)
        plan["duvarlar"].append({"id": "W3", "kat": "dis", "a": [2, -5], "b": [2, 5], "kalinlik": 0.4, "alt": 0.0, "ust": 3.0, "tur": "tas"})
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.0, 1.62), hedef), "duvar W3")
        self.assertEqual(self.goruyor(plan, hedef), [False] * 5)
        plan["acikliklar"].append({"id": "P", "tur": "pencere", "duvar": "W3", "merkez": 5.0, "genislik": 2.0, "yukseklik": 1.2,
                                   "esik": 0.8, "mekanlar": ["A", None]})
        self.assertEqual(self.goruyor(plan, hedef), [True] * 5)
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 6.0)), [False] * 5)  # over the head of the window: the wall
        plan["acikliklar"][-1]["esik"] = 1.8  # the sill above the rays
        self.assertEqual(self.goruyor(plan, hedef), [False] * 5)

    def test_duvarin_ustunden_gorunur_kapi_ustlugu_kapatir(self):
        plan = gorus_plani()
        plan["duvarlar"].append({"id": "W2", "kat": "dis", "a": [5, -5], "b": [5, 5], "kalinlik": 0.4, "alt": 0.0, "ust": 1.0, "tur": "tas"})
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [True] * 5)  # the wall ends below the eye
        plan["duvarlar"][-1]["ust"] = 3.0
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [False] * 5)
        plan["acikliklar"].append({"id": "K2", "tur": "kapi", "duvar": "W2", "merkez": 5.0, "genislik": 2.0, "yukseklik": 2.0,
                                   "esik": 0.0, "mekanlar": ["A", "A"]})
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [True] * 5)  # through the open door
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 3.2)), [False] * 5)  # the lintel part stays a wall

    def test_cati_altinda_kapali_delikten_acik(self):
        plan = gorus_plani()
        plan["catilar"] = [{"id": "CD", "tur": "duz", "dikdortgen": [4.0, -5.0, 8.0, 5.0], "oturma": 3.0, "egim": 0, "sacak": 0.0,
                            "kalinlik": 0.3, "kaplama": 0.1}]
        hedef = (10.0, 0.0, 5.0)  # the rays climb through the solid z 2.7..3.1 at x 4..4.5
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.0, 1.62), hedef), "çatı CD")
        self.assertEqual(self.goruyor(plan, hedef), [False] * 5)
        plan["catilar"][0]["delikler"] = [[3.5, -1.0, 8.5, 1.0]]
        self.assertEqual(self.goruyor(plan, hedef), [True] * 5)
        plan["catilar"][0]["delikler"] = [[3.5, -1.0, 8.5, 0.05]]  # the rays of the eyes at y 0.15 and 0.3 cross the roof beside it
        self.assertEqual(self.goruyor(plan, hedef), [True, True, True, False, False])
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [True] * 5)  # a target level with the eye passes under the roof

    def test_duz_cati_sacagi_da_gorusu_keser(self):
        plan = gorus_plani()
        plan["catilar"] = [{"id": "CD", "tur": "duz", "dikdortgen": [4.0, -5.0, 8.0, 5.0], "oturma": 3.0, "egim": 0, "sacak": 1.0,
                            "kalinlik": 0.3, "kaplama": 0.1}]
        hedef = (6.0, 0.0, 4.5)  # the rays are inside the solid z 2.7..3.1 at x 2.4..3.2: only the eave (x 3..4) can hold them
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.0, 1.62), hedef), "çatı CD")
        self.assertEqual(self.goruyor(plan, hedef), [False] * 5)
        plan["catilar"][0]["sacak"] = 0.0
        self.assertEqual(self.goruyor(plan, hedef), [True] * 5)
        del plan["catilar"][0]["sacak"]  # `sacak` is optional on a flat roof: no eave
        self.assertEqual(self.goruyor(plan, hedef), [True] * 5)

    def test_kirma_cati_egim_ve_sacak(self):
        plan = gorus_plani()
        plan["catilar"] = [{"id": "CK", "tur": "kirma", "dikdortgen": [5.0, -3.0, 9.0, 3.0], "oturma": 1.0, "egim": 30, "sacak": 1.0,
                            "kalinlik": 0.2, "kaplama": 0.05}]
        # solid at signed edge distance d: z 0.8 + 0.577 d .. 1.05 + 0.577 d; the level 1.62 m ray is inside it for d 0.99..1.42
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 1.62)), [False] * 5)
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 6.0)), [True] * 5)  # climbing, the rays pass over the ridge (top 2.2)
        plan["catilar"][0]["oturma"] = 0.0  # a metre lower the whole roof lies under the rays (top at most 1.2)
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 1.62)), [True] * 5)

    def test_zemin_altina_bakis_kapali(self):
        plan = gorus_plani()
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, -1.0)), [False] * 5)  # dips under the court floor at doseme 0
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.0, 1.62), (10.0, 0.0, -1.0)), "zemin A")
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 0.0)), [True] * 5)  # a target on the floor is seen
        plan["arazi"] = [{"id": "T", "ad": "t", "tur": "yamac", "cokgen": dik(6, -10, 30, 10), "kot": 1.0}]
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 0.5)), [False] * 5)  # the rays dip under 1.0 at x 6.8
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.0, 1.62), (12.0, 0.0, 0.5)), "arazi T")
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 1.0)), [True] * 5)  # a target on the ground is seen
        self.assertEqual(self.goruyor(plan, (12.0, 0.0, 1.62)), [True] * 5)

    def test_esya_bazi_gozleri_keser(self):
        plan = gorus_plani()
        plan["esyalar"] = [{"id": "ES", "mekan": "A", "ad": "e", "cokgen": dik(4.9, 0.1, 5.1, 0.2), "yukseklik": 2.0}]
        # at x = 5 a ray from an eye at y = e is at 0.51 e: only e = 0.3 lands in 0.1..0.2
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [True, True, True, True, False])
        self.assertEqual(geometri.Dizin(plan).gorus_engeli((0.2, 0.3, 1.62), (10.0, 0.0, 1.6)), "eşya ES")

    def test_hedefin_son_5_cm_sayilmaz(self):
        plan = gorus_plani()
        plan["duvarlar"].append({"id": "W4", "kat": "dis", "a": [10.06, -5], "b": [10.06, 5], "kalinlik": 0.2, "alt": 0.0, "ust": 3.0, "tur": "tas"})
        # the wall's near face is at x = 9.96: the target at x = 10 sits 0.04 m inside it, within the skipped 0.05 m
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [True] * 5)
        plan["duvarlar"][-1]["a"] = [9.8, -5]
        plan["duvarlar"][-1]["b"] = [9.8, 5]
        self.assertEqual(self.goruyor(plan, (10.0, 0.0, 1.6)), [False] * 5)


if __name__ == "__main__":
    unittest.main()
