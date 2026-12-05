"""plan/ciz.py tests: sheet names, determinism, parseable SVG, labels, --kontrol."""

import contextlib
import copy
import io
import json
import math
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import ciz

KONAK = json.loads((Path(__file__).parent / "konak.json").read_text(encoding="utf-8"))

BEKLENEN = {
    "kat-dis.svg",
    "kat-zemin.svg",
    "kat-ust.svg",
    "kat-tavan.svg",
    "kesit-a.svg",
    "kesit-b.svg",
    "gorunus-guney.svg",
    "gorunus-kuzey.svg",
    "gorunus-dogu.svg",
    "gorunus-bati.svg",
}

KAT_DOSYA = {
    "dis": "kat-dis.svg",
    "zemin": "kat-zemin.svg",
    "ust": "kat-ust.svg",
    "tavan": "kat-tavan.svg",
}

SVG = "{http://www.w3.org/2000/svg}"


def metinler(svg: str) -> list[str]:
    kok = ET.fromstring(svg)
    return ["".join(t.itertext()) for t in kok.iter(f"{SVG}text")]


class CizTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sayfalar = ciz.uret(KONAK)

    def test_a_dosya_adlari(self):
        self.assertEqual(set(self.sayfalar), BEKLENEN)
        self.assertEqual(len(self.sayfalar), 10)

    def test_b_belirleyici(self):
        self.assertEqual(self.sayfalar, ciz.uret(KONAK))
        for ad, metin in self.sayfalar.items():
            self.assertNotIn("\r", metin, ad)
            self.assertTrue(metin.endswith("\n"), ad)
            self.assertLess(len(metin.encode("utf-8")), 400_000, ad)

    def test_c_xml_ayrisir(self):
        for ad, metin in self.sayfalar.items():
            with self.subTest(ad):
                kok = ET.fromstring(metin)
                self.assertEqual(kok.tag, f"{SVG}svg")

    def test_d_plan_mekan_numaralari(self):
        for kat, dosya in KAT_DOSYA.items():
            satirlar = metinler(self.sayfalar[dosya])
            for m in KONAK["mekanlar"]:
                if m["kat"] != kat:
                    continue
                with self.subTest(dosya=dosya, mekan=m["id"]):
                    self.assertTrue(
                        any(s.startswith(m["id"] + " ") for s in satirlar),
                        f"{m['id']} yok",
                    )

    def test_d2_baslik_ve_kunye(self):
        for dosya in KAT_DOSYA.values():
            satirlar = metinler(self.sayfalar[dosya])
            self.assertIn("Karasu Konağı — ölçülü plan (K5)", satirlar)
            self.assertIn("Ölçek 1:100 (1 m = 40 px)", satirlar)
            self.assertIn("Kaynak: plan/konak.json", satirlar)
        self.assertIn("Zemin kat planı (+0,00)", metinler(self.sayfalar["kat-zemin.svg"]))

    def test_e_kontrol(self):
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            klasor = Path(t) / "cizim"
            self.assertEqual(ciz.main(["--cikti", str(klasor)]), 0)
            self.assertEqual(ciz.main(["--kontrol", "--cikti", str(klasor)]), 0)  # the command-line path
            self.assertEqual(ciz.kontrol(klasor, self.sayfalar), [])
            (klasor / "kesit-a.svg").write_text("<svg/>\n", encoding="utf-8", newline="\n")
            self.assertEqual(ciz.kontrol(klasor, self.sayfalar), ["eski: kesit-a.svg"])
            ciz.yaz(klasor, self.sayfalar)
            (klasor / "fazla.svg").write_text("x", encoding="utf-8")
            self.assertEqual(ciz.kontrol(klasor, self.sayfalar), ["fazla: fazla.svg"])
            (klasor / "fazla.svg").unlink()
            (klasor / "kat-ust.svg").unlink()
            self.assertEqual(ciz.kontrol(klasor, self.sayfalar), ["eksik: kat-ust.svg"])
            self.assertEqual(ciz.main(["--kontrol", "--cikti", str(klasor)]), 1)

    def test_f_kesit_su_seviyeleri(self):
        for dosya in ("kesit-a.svg", "kesit-b.svg"):
            satirlar = metinler(self.sayfalar[dosya])
            for sv in ("L0", "L1", "L2", "L3", "L3b", "L4", "L5"):
                with self.subTest(dosya=dosya, seviye=sv):
                    self.assertTrue(any(s.startswith(sv + " ") for s in satirlar))

    def test_g_kesit_ve_gorunus_basliklari(self):
        for k, dosya in zip(KONAK["kesitler"], ("kesit-a.svg", "kesit-b.svg"), strict=True):
            self.assertIn(k["ad"], metinler(self.sayfalar[dosya]))
        for dosya, baslik in (
            ("gorunus-guney.svg", "Güney görünüşü (avludan, göl tarafı)"),
            ("gorunus-kuzey.svg", "Kuzey görünüşü (yamaç tarafı)"),
            ("gorunus-dogu.svg", "Doğu görünüşü"),
            ("gorunus-bati.svg", "Batı görünüşü (köy yolu tarafı)"),
        ):
            self.assertIn(baslik, metinler(self.sayfalar[dosya]))

    def test_h_kesit_cizgileri_planlarda(self):
        for dosya in KAT_DOSYA.values():
            satirlar = metinler(self.sayfalar[dosya])
            for k in KONAK["kesitler"]:
                self.assertGreaterEqual(satirlar.count(k["id"]), 2, (dosya, k["id"]))

    def test_i_ondalik_virgul(self):
        self.assertEqual(ciz.kot(0.4), "+0,40")
        self.assertEqual(ciz.kot(-1.8), "-1,80")
        self.assertEqual(ciz.kot(0), "+0,00")
        self.assertEqual(ciz.kot(7.2), "+7,20")

    def test_j_delik_yardimcisi(self):
        parcalar = ciz.parcala_deliksiz((0.0, 0.0), (10.0, 0.0), [(3.0, -1.0, 6.0, 1.0)])
        self.assertEqual(len(parcalar), 2)
        (a0, a1), (b0, b1) = parcalar
        self.assertAlmostEqual(a1[0], 3.0)
        self.assertAlmostEqual(b0[0], 6.0)
        self.assertAlmostEqual(b1[0], 10.0)
        self.assertEqual(ciz.parcala_deliksiz((0.0, 5.0), (10.0, 5.0), [(3.0, -1.0, 6.0, 1.0)]), [((0.0, 5.0), (10.0, 5.0))])

    def _delikli(self, delik):
        d = copy.deepcopy(KONAK)
        ana = next(c for c in d["catilar"] if c["id"] == "C-ANA")
        if delik is None:
            ana.pop("delikler", None)
        else:
            ana["delikler"] = delik
        return ciz.uret(d)

    def test_k_cati_deligi_her_sayfada(self):
        bos = self._delikli(None)
        tam = self._delikli([[-5.0, -5.0, 25.0, 25.0]])
        isaretler = {
            "kat-ust.svg": 'stroke-dasharray="9 4"',
            "kat-tavan.svg": 'stroke-dasharray="9 3 2 3"',
            "kesit-a.svg": 'fill="url(#tarama-cati)"',
            "kesit-b.svg": 'fill="url(#tarama-cati)"',
            "gorunus-guney.svg": 'fill="#7a4b3a"',
            "gorunus-dogu.svg": 'fill="#7a4b3a"',
        }
        for dosya, isaret in isaretler.items():
            with self.subTest(dosya):
                self.assertLess(tam[dosya].count(isaret), bos[dosya].count(isaret))
        self.assertEqual(tam["kesit-b.svg"].count('fill="url(#tarama-cati)"'), 0)

    def test_l_yazi_en_az_10_px(self):
        for ad, metin in self.sayfalar.items():
            kok = ET.fromstring(metin)
            for t in kok.iter(f"{SVG}text"):
                with self.subTest(sayfa=ad, metin="".join(t.itertext())):
                    self.assertGreaterEqual(float(t.get("font-size")), 10.0)

    def test_m_arazisiz_plan_cizilir(self):
        d = copy.deepcopy(KONAK)
        del d["arazi"]
        self.assertEqual(set(ciz.uret(d)), BEKLENEN)

    def test_n_ozel_karakterler_kacirilir(self):
        d = copy.deepcopy(KONAK)
        d["mekanlar"][0]["ad"] = "Avlu & <kuyu> 'y'"
        sayfa = ciz.uret(d)["kat-dis.svg"]
        ET.fromstring(sayfa)  # still well-formed
        self.assertIn("Avlu &amp; &lt;kuyu&gt;", sayfa)

    def test_o_cok_satirli_yazi_blogu_ortalanir(self):
        # The first baseline of a block centred on y moves up by half a line gap per extra line.
        def taban_cizgisi(satirlar):
            etiket = ET.fromstring(ciz.yazi_cok(10.0, 50.0, satirlar, 10.0).replace("<text", f'<text xmlns="{SVG[1:-1]}"', 1))
            return float(etiket.get("y"))

        self.assertAlmostEqual(taban_cizgisi(["a"]) - taban_cizgisi(["a", "b"]), 6.0)


    # --- sight lines (gorusler) and roof holes of the outbuildings on the site plan ---------------------------------

    @staticmethod
    def sinif(kok, ad):
        return [e for e in kok.iter() if e.get("class") == ad]

    def test_p_gorus_cizgileri_yalniz_vaziyet_planinda(self):
        kok = ET.fromstring(self.sayfalar["kat-dis.svg"])
        gorusler = KONAK["gorusler"]
        self.assertEqual(len(self.sinif(kok, "gorus-goz")), sum(g["ornek"] for g in gorusler))
        self.assertEqual(len(self.sinif(kok, "gorus-kama")), len(gorusler))
        farkli = {(x, y) for g in gorusler for grup in g["hedefler"] for x, y, _ in grup["noktalar"]}
        self.assertEqual(len(self.sinif(kok, "gorus-hedef")), len(farkli))
        satirlar = metinler(self.sayfalar["kat-dis.svg"])
        bitisik = [t.replace(" ", "") for t in satirlar]  # a wrapped label reads as its lines joined
        for g in gorusler:
            self.assertIn(f"{g['id']} — {g['ad']}", satirlar)  # the legend
            for grup in g["hedefler"]:
                self.assertIn(grup["ad"].replace(" ", ""), bitisik)  # the group label
        for dosya in ("kat-zemin.svg", "kat-ust.svg", "kat-tavan.svg"):
            self.assertNotIn("gorus-", self.sayfalar[dosya], dosya)

    def test_q_gorus_kamasi_sayfaya_kirpilir_ve_gozden_cikar(self):
        kok = ET.fromstring(self.sayfalar["kat-dis.svg"])
        kadraj = next(e for e in kok.iter(f"{SVG}clipPath")).find(f"{SVG}rect")
        sol, ust = float(kadraj.get("x")), float(kadraj.get("y"))
        sag, alt = sol + float(kadraj.get("width")), ust + float(kadraj.get("height"))
        (kama,) = self.sinif(kok, "gorus-kama")
        noktalar = [tuple(map(float, n.split(","))) for n in kama.get("points").split()]
        self.assertGreaterEqual(len(noktalar), 3)
        for x, y in noktalar:
            self.assertTrue(sol - 0.01 <= x <= sag + 0.01 and ust - 0.01 <= y <= alt + 0.01, (x, y))
        # the wedge starts at the middle of the eye samples and is no longer than 40 m (1600 px) from them
        gozler = self.sinif(kok, "gorus-goz")
        merkez = [sum(float(e.get(a)) for e in gozler) / len(gozler) for a in ("cx", "cy")]
        self.assertTrue(any(abs(x - merkez[0]) < 0.02 and abs(y - merkez[1]) < 0.02 for x, y in noktalar))
        self.assertTrue(all(math.hypot(x - merkez[0], y - merkez[1]) <= 40 * ciz.S + 0.02 for x, y in noktalar))

    def test_r_gorus_hedefleri_sayfanin_icinde(self):
        kok = ET.fromstring(self.sayfalar["kat-dis.svg"])
        kadraj = next(e for e in kok.iter(f"{SVG}clipPath")).find(f"{SVG}rect")
        sol, ust = float(kadraj.get("x")), float(kadraj.get("y"))
        sag, alt = sol + float(kadraj.get("width")), ust + float(kadraj.get("height"))
        for e in self.sinif(kok, "gorus-hedef") + self.sinif(kok, "gorus-goz"):
            self.assertTrue(sol < float(e.get("cx")) < sag and ust < float(e.get("cy")) < alt, e.attrib)

    def test_s_gorus_etiketleri_okunur_ve_cakismaz(self):
        kok = ET.fromstring(self.sayfalar["kat-dis.svg"])

        def kutu(t):
            boyut = float(t.get("font-size"))
            satirlar = ["".join(s.itertext()) for s in t.iter(f"{SVG}tspan")] or ["".join(t.itertext())]
            w, h = max(len(x) for x in satirlar) * boyut * ciz.HARF_EN, len(satirlar) * boyut * ciz.SATIR_ORANI
            x = float(t.get("x"))
            y = float(t.get("y")) + (len(satirlar) - 1) * boyut * ciz.SATIR_ORANI / 2 - boyut * ciz.YAZI_TABAN  # the block's middle
            x0 = {"middle": x - w / 2, "end": x - w}.get(t.get("text-anchor"), x)
            return x0, y - h / 2, x0 + w, y + h / 2

        etiketler = self.sinif(kok, "gorus-etiket")
        self.assertEqual(len(etiketler), sum(len(g["hedefler"]) for g in KONAK["gorusler"]))
        digerleri = [t for t in kok.iter(f"{SVG}text") if t.get("class") != "gorus-etiket" and t.get("transform") is None]
        for t in etiketler:
            self.assertGreaterEqual(float(t.get("font-size")), 10.0)
            a = kutu(t)
            for u in etiketler + digerleri:
                if u is t:
                    continue
                b = kutu(u)
                with self.subTest(etiket="".join(t.itertext()), ustune="".join(u.itertext())):
                    self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    def test_t_ek_yapi_cati_delikleri_vaziyet_planinda(self):
        kok = ET.fromstring(self.sayfalar["kat-dis.svg"])
        dis_mekanlar = [m["cokgen"] for m in KONAK["mekanlar"] if m["kat"] == "dis"]
        ek_catilar = [
            c for c in KONAK["catilar"]
            if any(ciz.nokta_cokgende(((c["dikdortgen"][0] + c["dikdortgen"][2]) / 2, (c["dikdortgen"][1] + c["dikdortgen"][3]) / 2), p)
                   for p in dis_mekanlar)
        ]
        self.assertEqual({c["id"] for c in ek_catilar}, {"C-AHIR", "C-SAMAN", "C-TANDIR"})
        self.assertEqual(len(self.sinif(kok, "cati-delik")), sum(len(c.get("delikler", [])) for c in ek_catilar))
        for dosya in ("kat-zemin.svg", "kat-ust.svg", "kat-tavan.svg"):
            self.assertNotIn("cati-delik", self.sayfalar[dosya], dosya)

    def test_u_gorussuz_plan_cizilir(self):
        d = copy.deepcopy(KONAK)
        d["gorusler"] = []
        sayfa = ciz.uret(d)["kat-dis.svg"]
        ET.fromstring(sayfa)
        self.assertNotIn("gorus-", sayfa)


if __name__ == "__main__":
    unittest.main()
