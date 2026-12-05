"""Karasu Konağı ölçülü çizim üreticisi (K5).

plan/konak.json -> plan/cizim/*.svg (4 plan, 2 kesit, 4 görünüş).
Yalnız standart kütüphane. Çıktı bayt bayt belirleyicidir.

    uv run --no-project --python 3.15 python plan/ciz.py            # yazar
    uv run --no-project --python 3.15 python plan/ciz.py --kontrol  # eksik/eski/fazla -> 1
"""

import argparse
import json
import math
import sys
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import partial
from html import escape
from itertools import pairwise
from pathlib import Path

from geometri import (
    Dizin,
    aralik_cikar,
    cati_alt_d,
    cati_ust,
    cati_ust_d,
    cati_uzaklik,
    delikler,
    delikte_mi,
    duvar_birim,
    duvar_govde_araliklari,
    duvar_noktasi,
    kenarlar,
    kirp_yari_duzlem,
    merdiven_cokgeni,
    merdiven_noktasi,
    merdiven_olculeri,
    nokta_cokgende,
    payanda_konumu,
    riht_cizgileri,
    yuz_noktalari,
)

# ---------------------------------------------------------------- sabitler

S = 40.0  # 1 m = 40 px
M = 60.0  # kenar boşluğu, px
SAG = 110.0  # kesit ve görünüşlerde sağdaki etiket şeridi, px

KOYU = "#3a3530"
AKTI_ZEMIN = "#f4efe6"
KIRMIZI = "#8b1e1e"
OKRA = "#9a6a00"
SU_MAVI = "#2f5d7c"
GOL_RENK = "#c9d5dc"
YOL_RENK = "#ead9a8"
YAMAC_RENK = "#efefef"
CATI_RENK = "#7a4b3a"
ROTA_RENKLERI = ("#1b6ca8", "#2a8a5a", "#a23b8f", "#c77d12", "#0f8b8d", "#6b4fbb", "#b5651d")
KESIT_RENK = "#1f3a5f"
GORUS_RENK = "#d9480f"
GRI = "#888888"
KOSELI = 15.0  # derece: merdiven boyuna kesit eşiği

BASLIK_SATIRI = "Karasu Konağı — ölçülü plan (K5)"
OLCEK_SATIRI = "Ölçek 1:100 (1 m = 40 px)"
KAYNAK_SATIRI = "Kaynak: plan/konak.json"

KAMA_UZUNLUGU = 40.0  # görüş kamasının yarıçapı, m
KAMA_ADIMI = 24  # kamanın yayındaki dilim sayısı
GORUS_PAYI = 2.0  # vaziyet planı, hedef noktalarının dışında bırakılan pay, m

ENAZ_YAZI = 10.0  # hiçbir yazı bunun altında olmaz, px
YAZI_MEKAN = 11.0  # mekân etiketi, px
YAZI_ARAZI = ENAZ_YAZI  # arazi etiketi, px
HARF_EN = 0.52  # ortalama harf genişliği / yazı boyu
SATIR_ORANI = 1.2  # satır aralığı / yazı boyu
YAZI_TABAN = 0.35  # yazı ortası ile taban çizgisi arası / yazı boyu

PLAN_BASLIK = frozendict({
    "dis": "Vaziyet planı: avlu, ek yapılar, kıyı ve yol",
    "zemin": "Zemin kat planı (+0,00)",
    "ust": "Üst kat planı (+3,00)",
    "tavan": "Tavan arası (+6,55) ve cihannüma (+7,20)",
})
PLAN_DOSYA = frozendict({
    "dis": "kat-dis.svg",
    "zemin": "kat-zemin.svg",
    "ust": "kat-ust.svg",
    "tavan": "kat-tavan.svg",
})
# (x0, y0, x1, y1) dünya metresi
PLAN_PENCERE = frozendict({
    "dis": (-13.0, -19.2, 22.5, 14.5),
    "zemin": (-2.5, -12.5, 22.5, 14.5),
    "ust": (-2.5, -12.5, 22.5, 14.5),
    "tavan": (-2.5, -12.5, 22.5, 14.5),
})
KESIT_DOSYA = frozendict({"A": "kesit-a.svg", "B": "kesit-b.svg"})
ARAZI_RENK = frozendict({"gol": GOL_RENK, "yol": YOL_RENK, "yamac": YAMAC_RENK})


# ---------------------------------------------------------------- biçim yardımcıları


def f(v: float) -> str:
    s = f"{v:.2f}"
    return "0.00" if s == "-0.00" else s


def tr(x: float, nd: int = 2, isaret: bool = False) -> str:
    """Türkçe ondalık virgül; isaret=True ise açık işaret."""
    d = Decimal(repr(round(x, 9))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    govde = f"{abs(d):.{nd}f}".replace(".", ",")
    if d < 0:
        return "-" + govde
    return "+" + govde if isaret else govde


def kot(z: float) -> str:
    return tr(z, 2, True)


def kisa(x: float) -> str:
    s = tr(x, 1)
    return s.removesuffix(",0")


def nit(a: dict) -> str:
    out = []
    for k, v in a.items():
        if v is None:
            continue
        ad = k.rstrip("_").replace("_", "-")
        if isinstance(v, float):
            v = f(v)
        out.append(f' {ad}="{escape(str(v))}"')
    return "".join(out)


def el(etiket: str, ic: str | None = None, **a) -> str:
    n = nit(a)
    return f"<{etiket}{n}/>" if ic is None else f"<{etiket}{n}>{ic}</{etiket}>"


def pts(noktalar) -> str:
    return " ".join(f"{f(x)},{f(y)}" for x, y in noktalar)


def yol_d(noktalar, kapat: bool = False) -> str:
    parcalar = [f"{'M' if i == 0 else 'L'}{f(x)} {f(y)}" for i, (x, y) in enumerate(noktalar)]
    return " ".join(parcalar) + (" Z" if kapat else "")


def yazi(x, y, metin, boyut=11.0, renk=KOYU, ankraj="start", kalin=False, don=None, halo=False, **ek) -> str:
    a = {"x": x, "y": y, "font_size": boyut, "fill": renk}
    if ankraj != "start":
        a["text_anchor"] = ankraj
    if kalin:
        a["font_weight"] = "bold"
    if halo:
        a.update(stroke="#ffffff", stroke_width=2.6, paint_order="stroke", stroke_linejoin="round")
    if don is not None:
        a["transform"] = f"rotate({f(don)} {f(x)} {f(y)})"
    a.update(ek)
    return el("text", escape(metin), **a)


def yazi_cok(x, y, satirlar, boyut=11.0, renk=KOYU, ankraj="middle", aralik=None, halo=True, don=None, **ek) -> str:
    """Birden çok satır, (x, y) bloğun ortası."""
    aralik = aralik or boyut * SATIR_ORANI
    ilk = y - (len(satirlar) - 1) * aralik / 2 + boyut * YAZI_TABAN
    ic = "".join(
        f'<tspan x="{f(x)}" dy="{f(0.0 if i == 0 else aralik)}">{escape(s)}</tspan>' for i, s in enumerate(satirlar)
    )
    a = {"x": x, "y": ilk, "font_size": boyut, "fill": renk, "text_anchor": ankraj}
    if halo:
        a.update(stroke="#ffffff", stroke_width=2.6, paint_order="stroke", stroke_linejoin="round")
    if don is not None:
        a["transform"] = f"rotate({f(don)} {f(x)} {f(y)})"
    a.update(ek)
    return el("text", ic, **a)


def yazi_kutusu(satirlar, boyut) -> tuple[float, float]:
    """Çok satırlı bir etiketin yaklaşık (genişlik, yükseklik) değeri, px."""
    return max((len(t) for t in satirlar), default=0) * boyut * HARF_EN, len(satirlar) * boyut * SATIR_ORANI


def sar(metin: str, en_cok: int) -> list[str]:
    en_cok = max(en_cok, 6)
    satirlar, cur = [], ""
    for kelime in metin.split():
        if cur and len(cur) + 1 + len(kelime) > en_cok:
            satirlar.append(cur)
            cur = kelime
        else:
            cur = f"{cur} {kelime}".strip()
    if cur:
        satirlar.append(cur)
    return satirlar


# ---------------------------------------------------------------- geometri


def agirlik_merkezi(poly) -> tuple[float, float]:
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in kenarlar(poly):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if abs(a) < 1e-12:
        return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    return cx / (3 * a), cy / (3 * a)


def yatay_kesisler(poly, y) -> list[float]:
    xs = []
    j = len(poly) - 1
    for i, (xi, yi) in enumerate(poly):
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xs.append(xi + (y - yi) * (xj - xi) / (yj - yi))
        j = i
    return sorted(xs)


def yatay_aralik(poly, y, x) -> tuple[float, float]:
    xs = yatay_kesisler(poly, y)
    for xa, xb in zip(xs[0::2], xs[1::2], strict=False):
        if xa <= x <= xb:
            return xa, xb
    return x, x


def en_buyuk_dikdortgen(poly, adim=0.1):
    """0,1 m ızgarada poligonun içine sığan en büyük eksen hizalı dikdörtgen (x0, y0, x1, y1)."""
    bx0 = min(p[0] for p in poly)
    bx1 = max(p[0] for p in poly)
    by0 = min(p[1] for p in poly)
    by1 = max(p[1] for p in poly)
    nx = max(1, math.ceil((bx1 - bx0) / adim))
    ny = max(1, math.ceil((by1 - by0) / adim))
    hist = [0] * nx
    en_iyi = (0, 0, 0, 0, 0)
    for j in range(ny):
        yc = by0 + (j + 0.5) * adim
        satir = [False] * nx
        xs = yatay_kesisler(poly, yc)
        for xa, xb in zip(xs[0::2], xs[1::2], strict=False):
            i_lo = max(0, math.ceil((xa - bx0) / adim - 0.5))
            i_hi = min(nx - 1, math.floor((xb - bx0) / adim - 0.5))
            for i in range(i_lo, i_hi + 1):
                satir[i] = True
        for i in range(nx):
            hist[i] = hist[i] + 1 if satir[i] else 0
        yigin: list[tuple[int, int]] = []
        for i in range(nx + 1):
            h = hist[i] if i < nx else 0
            bas = i
            while yigin and yigin[-1][1] > h:
                st, hh = yigin.pop()
                alan = hh * (i - st)
                if alan > en_iyi[0]:
                    en_iyi = (alan, st, j - hh + 1, i - st, hh)
                bas = st
            if not yigin or yigin[-1][1] < h:
                yigin.append((bas, h))
    alan, i0, j0, w, h = en_iyi
    if alan == 0:
        return bx0, by0, bx1, by1
    return bx0 + i0 * adim, by0 + j0 * adim, bx0 + (i0 + w) * adim, by0 + (j0 + h) * adim


def etiket_noktasi(poly) -> tuple[float, float, float]:
    """(x, y, kullanılabilir genişlik m): ağırlık merkezi içerideyse o, değilse en büyük dikdörtgenin merkezi."""
    c = agirlik_merkezi(poly)
    if nokta_cokgende(c, poly):
        xa, xb = yatay_aralik(poly, c[1], c[0])
        return c[0], c[1], xb - xa
    x0, y0, x1, y1 = en_buyuk_dikdortgen(poly)
    return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0


def kirp_dikdortgen(poly, x0, y0, x1, y1):
    """Çokgeni dikdörtgen pencereye keser: geometri.kirp_yari_duzlem dört kez."""
    sonuc = list(poly)
    for eksen, deger, buyuk in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        sonuc = kirp_yari_duzlem(sonuc, eksen, deger, buyuk)
    return sonuc


def kirp_dogru(p, q, x0, y0, x1, y1):
    """Liang–Barsky: (t0, t1) ya da None."""
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if abs(pp) < 1e-12:
            if qq < 0:
                return None
            continue
        r = qq / pp
        if pp < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
    return (t0, t1) if t0 < t1 else None


def aralik_kesistir(l1, l2):
    sonuc = []
    for a, b in l1:
        for c, d in l2:
            lo, hi = max(a, c), min(b, d)
            if hi - lo > 1e-9:
                sonuc.append((lo, hi))
    return sonuc


def kesit_t(poly, A, U, L) -> list[float]:
    """A + U·t doğrusunun çokgen kenarlarıyla kesişim parametreleri (0 ≤ t ≤ L)."""
    ts = {0.0, float(L)}
    for p, q in kenarlar(poly):
        ex, ey = q[0] - p[0], q[1] - p[1]
        den = U[0] * ey - U[1] * ex
        wx, wy = p[0] - A[0], p[1] - A[1]
        if abs(den) < 1e-12:
            if abs(wx * U[1] - wy * U[0]) < 1e-9:
                ts.add(wx * U[0] + wy * U[1])
                ts.add((q[0] - A[0]) * U[0] + (q[1] - A[1]) * U[1])
            continue
        t = (wx * ey - wy * ex) / den
        u = (wx * U[1] - wy * U[0]) / den
        if -1e-9 <= u <= 1 + 1e-9:
            ts.add(t)
    return sorted(t for t in ts if -1e-9 <= t <= L + 1e-9)


def kesit_aralik(poly, A, U, L) -> list[tuple[float, float]]:
    ts = kesit_t(poly, A, U, L)
    sonuc: list[tuple[float, float]] = []
    for t0, t1 in pairwise(ts):
        if t1 - t0 < 1e-9:
            continue
        mid = (t0 + t1) / 2
        if nokta_cokgende((A[0] + U[0] * mid, A[1] + U[1] * mid), poly):
            if sonuc and abs(sonuc[-1][1] - t0) < 1e-9:
                sonuc[-1] = (sonuc[-1][0], t1)
            else:
                sonuc.append((t0, t1))
    return sonuc


# ---------------------------------------------------------------- veri


class Konak(Dizin):
    """The plan's shared index (geometri.Dizin) plus what the drawings derive from it."""

    def __init__(self, d: dict):
        super().__init__(d)
        self.katlar = [k["id"] for k in sorted(d["katlar"], key=lambda k: k["sira"])]
        self.acik_of: dict[str, list[dict]] = {w["id"]: [] for w in d["duvarlar"]}
        for o in d["acikliklar"]:
            self.acik_of[o["duvar"]].append(o)

    def seviye_doseme(self, kat: str) -> float:
        return min(m["doseme"] for m in self.plan["mekanlar"] if m["kat"] == kat)


def serit(w, s0, s1):
    t = w["kalinlik"] / 2
    return [duvar_noktasi(w, s0, t), duvar_noktasi(w, s1, t), duvar_noktasi(w, s1, -t), duvar_noktasi(w, s0, -t)]


def duvar_govdesi(K: Konak, w):
    """(gövde parçaları [(s0, s1)], açık aralıklar [(s0, s1)]): geçitler gövdeyi keser; çizimde `acik` ayrıca kesilir."""
    acik = [
        (o["merkez"] - o["genislik"] / 2, o["merkez"] + o["genislik"] / 2)
        for o in K.acik_of[w["id"]]
        if o["tur"] == "acik"
    ]
    return duvar_govde_araliklari(w, [*K.gecit_araliklari.get(w["id"], []), *acik]), acik


def cati_dogrusal(c, A, U):
    x0, y0, x1, y1 = c["dikdortgen"]
    return [(A[0] - x0, U[0]), (x1 - A[0], -U[0]), (A[1] - y0, U[1]), (y1 - A[1], -U[1])]


def cati_pencere(c, A, U, lo, hi):
    """Doğrunun saçak dahil çatı dikdörtgeni içinde kalan (lo, hi) aralığı ya da None."""
    for alfa, beta in cati_dogrusal(c, A, U):
        limit = -c["sacak"] - alfa
        if abs(beta) < 1e-12:
            if limit > 0:
                return None
        elif beta > 0:
            lo = max(lo, limit / beta)
        else:
            hi = min(hi, limit / beta)
    return (lo, hi) if hi - lo > 1e-9 else None


def cati_profil(c, A, U, lo, hi):
    """[(s, d)]: d(s) = çatı dikdörtgeninin kenarlarına işaretli en küçük uzaklık (parçalı doğrusal)."""
    fs = cati_dogrusal(c, A, U)
    ss = {lo, hi}
    for i, (a1, b1) in enumerate(fs):
        for a2, b2 in fs[i + 1 :]:
            if abs(b1 - b2) > 1e-12:
                s = (a2 - a1) / (b1 - b2)
                if lo < s < hi:
                    ss.add(s)
    return [(s, min(a + b * s for a, b in fs)) for s in sorted(ss)]


def cati_d_nokta(c, x, y) -> float | None:
    """(x, y) noktasında kenara işaretli uzaklık (geometri.cati_uzaklik); saçak dışında ya da delikte (sınır dahil) None."""
    d = cati_uzaklik(c["dikdortgen"], x, y)
    if d < -c["sacak"] - 1e-6 or delikte_mi(c, x, y):
        return None
    return d


def cati_ust_nokta(c, x, y) -> float | None:
    """(x, y) noktasındaki çatı üst yüzeyi; saçak dışında ve deliklerde None."""
    return None if cati_d_nokta(c, x, y) is None else cati_ust(c, x, y)


def parcala_deliksiz(p, q, delik_listesi) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """p–q doğru parçasının deliklerin (sınır dahil) dışında kalan parçaları."""
    kesilecek = []
    for x0, y0, x1, y1 in delik_listesi:
        t = kirp_dogru(p, q, x0, y0, x1, y1)
        if t is not None:
            kesilecek.append(t)
    kalan = aralik_cikar(0.0, 1.0, kesilecek)

    def nokta(t):
        return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t

    return [(nokta(a), nokta(b)) for a, b in kalan]


def cati_siluet(c, b, adim=0.1):
    """Delikli çatının görünüşteki gövdesi: her h için (h, alt z, üst z): alt kenar bakana en yakın çatı noktasından; delik yüzünden kopan yerler ayrı koşu."""
    gx0, gy0, gx1, gy1 = cati_buyutulmus(c)
    kose = ((gx0, gy0), (gx1, gy1), (gx0, gy1), (gx1, gy0))
    h0, h1 = min(b.h(p) for p in kose), max(b.h(p) for p in kose)
    d0, d1 = min(b.d(p) for p in kose), max(b.d(p) for p in kose)
    nh, nd = max(1, math.ceil((h1 - h0) / adim)), max(1, math.ceil((d1 - d0) / adim))
    kosular: list[list[tuple[float, float, float]]] = []
    cur: list[tuple[float, float, float]] = []
    for i in range(nh + 1):
        h = h0 + (h1 - h0) * i / nh
        alt = ust = None
        for j in range(nd + 1):
            dd = d0 + (d1 - d0) * j / nd
            d = cati_d_nokta(c, h * b.hx + dd * b.dx, h * b.hy + dd * b.dy)
            if d is None:
                continue
            zl = cati_alt_d(c, d)
            zu = cati_ust_d(c, d)
            if alt is None:  # alt kenar: bakana en yakın çatı noktası
                alt = zl
            ust = zu if ust is None else max(ust, zu)
        if alt is None:
            if cur:
                kosular.append(cur)
                cur = []
        else:
            cur.append((h, alt, ust))
    if cur:
        kosular.append(cur)
    return kosular


def cati_buyutulmus(c):
    x0, y0, x1, y1 = c["dikdortgen"]
    s = c["sacak"]
    return x0 - s, y0 - s, x1 + s, y1 + s


def sirt_kotu(c) -> float:
    x0, y0, x1, y1 = c["dikdortgen"]
    return cati_ust_d(c, min(x1 - x0, y1 - y0) / 2)


def en_yuksek_sirt(K: Konak) -> float:
    return max(sirt_kotu(c) for c in K.plan["catilar"] if c["tur"] == "kirma")


# ---------------------------------------------------------------- sayfa iskeleti


@dataclass(slots=True)
class Sayfa:
    dw: float
    dh: float
    govde: list[str]  # kadraja kırpılır
    ust: list[str]  # kadrajın dışında kalanlar (cetveller, etiketler)
    baslik: str
    ek: list[str]
    lejant: list[tuple[str, str]]
    defs: list[str]
    sag: float = 0.0


def desenler(y0: float = 0.0) -> list[str]:
    return [
        '<pattern id="tarama-cati" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<rect width="6" height="6" fill="#efe0d6"/>'
        f'<line x1="0" y1="0" x2="0" y2="6" stroke="{CATI_RENK}" stroke-width="1"/></pattern>',
        '<pattern id="tarama-dolgu" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<rect width="6" height="6" fill="#f6f2ea"/>'
        '<line x1="0" y1="0" x2="0" y2="6" stroke="#bdb3a0" stroke-width="0.8"/></pattern>',
        f'<pattern id="tas" y="{f(y0 % 12.0)}" width="12" height="12" patternUnits="userSpaceOnUse">'
        '<rect width="12" height="12" fill="#b9ad99"/>'
        '<line x1="0" y1="0.3" x2="12" y2="0.3" stroke="#a39781" stroke-width="0.6"/></pattern>',
    ]


def cetvel_yatay(vmin, vmax, px, y_ust, y_alt, her=5, bicim=lambda v: tr(v, 0)) -> list[str]:
    out = []
    for v in range(math.ceil(vmin - 1e-9), math.floor(vmax + 1e-9) + 1):
        x = px(v)
        uzun = v % her == 0
        boy = 7.0 if uzun else 4.0
        out.append(el("line", x1=x, y1=y_alt, x2=x, y2=y_alt + boy, stroke="#cfcfcf", stroke_width=0.8))
        out.append(el("line", x1=x, y1=y_ust, x2=x, y2=y_ust - boy, stroke="#cfcfcf", stroke_width=0.8))
        if uzun:
            out.append(yazi(x, y_alt + 18, bicim(v), ENAZ_YAZI, GRI, "middle"))
            out.append(yazi(x, y_ust - 11, bicim(v), ENAZ_YAZI, GRI, "middle"))
    return out


def cetvel_dikey(vmin, vmax, py, x_sol, x_sag, adim=1.0, her=5.0, bicim=lambda v: tr(v, 0), sag=True) -> list[str]:
    out = []
    k0, k1 = math.ceil(vmin / adim - 1e-9), math.floor(vmax / adim + 1e-9)
    for k in range(k0, k1 + 1):
        v = k * adim
        y = py(v)
        uzun = abs(v / her - round(v / her)) < 1e-9
        boy = 7.0 if uzun else 4.0
        out.append(el("line", x1=x_sol, y1=y, x2=x_sol - boy, y2=y, stroke="#cfcfcf", stroke_width=0.8))
        if sag:
            out.append(el("line", x1=x_sag, y1=y, x2=x_sag + boy, y2=y, stroke="#cfcfcf", stroke_width=0.8))
        if uzun:
            out.append(yazi(x_sol - 10, y + 3, bicim(v), ENAZ_YAZI, GRI, "end"))
            if sag:
                out.append(yazi(x_sag + 10, y + 3, bicim(v), ENAZ_YAZI, GRI, "start"))
    return out


def sayfa_yaz(s: Sayfa) -> str:
    W = 2 * M + s.dw + s.sag
    Yb = M + s.dh
    blok_y = Yb + 50
    satirlar = [s.baslik, BASLIK_SATIRI, OLCEK_SATIRI, KAYNAK_SATIRI, *s.ek]
    boyutlar = [14.0] + [11.0] * (len(satirlar) - 1)
    blok_w = max(len(t) * b * 0.56 for t, b in zip(satirlar, boyutlar, strict=True)) + 24
    blok_h = 14 + 20 + 16 * (len(satirlar) - 1)
    W = max(W, 2 * M + blok_w)
    govde = [
        el("rect", x=M, y=blok_y, width=blok_w, height=blok_h, fill="#ffffff", stroke="#555555", stroke_width=1.0),
    ]
    y = blok_y + 24
    for i, (t, b) in enumerate(zip(satirlar, boyutlar, strict=True)):
        govde.append(yazi(M + 12, y, t, b, KOYU, kalin=(i == 0)))
        y += 20 if i == 0 else 16
    # ölçek çubuğu 0–1–2–5 m
    sx, sy = M + blok_w + 36, blok_y + 34
    for k, (a, b) in enumerate(((0, 1), (1, 2), (2, 5))):
        govde.append(
            el(
                "rect",
                x=sx + a * S,
                y=sy,
                width=(b - a) * S,
                height=7.0,
                fill=KOYU if k % 2 == 0 else "#ffffff",
                stroke=KOYU,
                stroke_width=0.8,
            )
        )
    govde.extend(yazi(sx + m * S, sy + 22, f"{m} m" if m == 5 else str(m), 10, KOYU, "middle") for m in (0, 1, 2, 5))
    ly = blok_y + blok_h + 20
    for renk, metin in s.lejant:
        govde.append(el("line", x1=M, y1=ly - 3, x2=M + 26, y2=ly - 3, stroke=renk, stroke_width=2.0))
        govde.append(yazi(M + 34, ly, metin, 10, KOYU))
        ly += 15
    H = max(blok_y + blok_h, ly - 15) + 36
    kadraj = el("rect", x=M, y=M, width=s.dw, height=s.dh)
    parcalar = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(W)}" height="{f(H)}" viewBox="0 0 {f(W)} {f(H)}"'
        ' font-family="Segoe UI, Arial, sans-serif">',
        "<defs>",
        *s.defs,
        f'<clipPath id="kadraj">{kadraj}</clipPath>',
        "</defs>",
        el("rect", x=0.0, y=0.0, width=W, height=H, fill="#ffffff"),
        '<g clip-path="url(#kadraj)">',
        *s.govde,
        "</g>",
        el("rect", x=M, y=M, width=s.dw, height=s.dh, fill="none", stroke="#777777", stroke_width=1.0),
        *s.ust,
        *govde,
        "</svg>",
    ]
    return "\n".join(parcalar) + "\n"


class Yerlesim:
    """Etiket çakışmasını azaltır: kullanılan kutuları tutar, çakışırsa aşağı/yukarı kaydırır."""

    def __init__(self):
        self.kutular: list[tuple[float, float, float, float]] = []

    def yerles(self, cx, cy, w, h):
        adim = h + 2.0
        for k in (0, 1, -1, 2, -2, 3, -3, 4, -4):
            y = cy + k * adim
            kutu = (cx - w / 2, y - h / 2, cx + w / 2, y + h / 2)
            if all(
                kutu[2] <= b[0] or kutu[0] >= b[2] or kutu[3] <= b[1] or kutu[1] >= b[3] for b in self.kutular
            ):
                self.kutular.append(kutu)
                return cx, y
        self.kaydet(cx, cy, w, h)
        return cx, cy

    def kaydet(self, cx, cy, w, h):
        """Yeri değişmeyen bir etiketin kutusunu işler; sonraki etiketler ondan kaçar."""
        self.kutular.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))


# ---------------------------------------------------------------- plan sayfaları


def mekan_etiketi(m) -> list[str]:
    ikinci = kot(m["doseme"])
    t = m["tavan"]
    if isinstance(t, str):
        ikinci += " · h çatı altı"
    elif t is not None:
        ikinci += f" · h {tr(t - m['doseme'])}"
    return [f"{m['id']} {m['ad']}", ikinci]


def kanat_yonu(K: Konak, w, o) -> float:
    """Kanadın açıldığı taraf: +1 (duvar normali yönü) ya da -1; yon duvarın iki yüzünde de değilse +1 (denetleyici bunu KANAT diye bildirir)."""
    taraf = K.kanat_tarafi(w, o)
    return 1.0 if taraf is None else taraf


def dis_taraf(K: Konak, w, o) -> float:
    """Pencerenin dış tarafı: +1/-1 (duvar normaline göre)."""
    eksi, arti = yuz_noktalari(w, o["merkez"])
    poly = K.mekan[o["mekanlar"][0]]["cokgen"]
    if nokta_cokgende(arti, poly) and not nokta_cokgende(eksi, poly):
        return -1.0
    return 1.0


def merdiven_katlari(K: Konak, m) -> set[str]:
    return {K.mekan[m["alt_mekan"]]["kat"], K.mekan[m["ust_mekan"]]["kat"]}


def rota_parcalari(K: Konak, rota, kat):
    parcalar, cur = [], []
    for it in rota["noktalar"]:
        if "merdiven" in it or K.mekan[it["m"]]["kat"] != kat:
            if len(cur) > 1:
                parcalar.append(cur)
            cur = []
            continue
        cur.append(tuple(it["p"]))
    if len(cur) > 1:
        parcalar.append(cur)
    return parcalar


def dis_cephe_duvarlari(K: Konak):
    """Zemin duvarlarından, bir yüzü hiçbir zemin mekânına/dolguya düşmeyenler (dış hat)."""
    alanlar = [m["cokgen"] for m in K.plan["mekanlar"] if m["kat"] == "zemin"] + [d["cokgen"] for d in K.plan["dolgular"]]
    sonuc = []
    for w in K.plan["duvarlar"]:
        if w["kat"] != "zemin":
            continue
        _, _, L, _ = duvar_birim(w)
        t = w["kalinlik"]
        for ofs in (t / 2 + 0.05, -(t / 2 + 0.05)):
            if not any(nokta_cokgende(duvar_noktasi(w, L / 2, ofs), p) for p in alanlar):
                sonuc.append(w)
                break
    return sonuc


def plan_penceresi(K: Konak, kat: str) -> tuple[float, float, float, float]:
    """Sayfanın dünya penceresi; vaziyet planı görüş hedeflerinin hepsini (GORUS_PAYI pay ile, tam metreye yuvarlanmış) içine alır."""
    x0, y0, x1, y1 = PLAN_PENCERE[kat]
    if kat == "dis":
        for g in K.plan.get("gorusler", []):
            for grup in g["hedefler"]:
                for x, y, _ in grup["noktalar"]:
                    x0, y0 = min(x0, math.floor(x - GORUS_PAYI)), min(y0, math.floor(y - GORUS_PAYI))
                    x1, y1 = max(x1, math.ceil(x + GORUS_PAYI)), max(y1, math.ceil(y + GORUS_PAYI))
    return x0, y0, x1, y1


def gorus_merkezi(gozler) -> tuple[float, float]:
    """Göz örneklerinin plandaki ortası."""
    return sum(g[0] for g in gozler) / len(gozler), sum(g[1] for g in gozler) / len(gozler)


def gorus_kamasi(g: dict, merkez, x0, y0, x1, y1) -> list[tuple[float, float]]:
    """Yatay görüş alanı: merkezden `yon` doğrultusunda, yarı açısı atan(sensör genişliği / 2 / odak), KAMA_UZUNLUGU yarıçaplı dilim; pencereye kırpılır."""
    yari = math.atan(g["sensor_yuksekligi"] * g["en_boy"][0] / g["en_boy"][1] / 2 / g["odak"])
    yon = math.radians(g["yon"])
    yay = [
        (merkez[0] + KAMA_UZUNLUGU * math.sin(yon + yari * (2 * k / KAMA_ADIMI - 1)),
         merkez[1] + KAMA_UZUNLUGU * math.cos(yon + yari * (2 * k / KAMA_ADIMI - 1)))
        for k in range(KAMA_ADIMI + 1)
    ]
    return kirp_dikdortgen([tuple(merkez), *yay], x0, y0, x1, y1)


def ek_yapi_catilari(K: Konak) -> list[dict]:
    """Ek yapı damları: dikdörtgenlerinin ortası bir `dis` mekânının içinde kalanlar (vaziyet planında çizilir)."""
    dis = [m["cokgen"] for m in K.mekan_kat.get("dis", [])]
    return [
        c for c in K.plan["catilar"]
        if any(nokta_cokgende(((c["dikdortgen"][0] + c["dikdortgen"][2]) / 2, (c["dikdortgen"][1] + c["dikdortgen"][3]) / 2), p) for p in dis)
    ]


def plan_sayfasi(K: Konak, kat: str) -> str:
    x0, y0, x1, y1 = plan_penceresi(K, kat)
    dw, dh = (x1 - x0) * S, (y1 - y0) * S

    def X(x):
        return M + (x - x0) * S

    def Y(y):
        return M + (y1 - y) * S

    def P(p):
        return X(p[0]), Y(p[1])

    def poligon(poly, **a):
        return el("polygon", points=pts([P(p) for p in poly]), **a)

    g: list[str] = []
    etiketler: list[str] = []
    yer = Yerlesim()
    mekanlar = [m for m in K.plan["mekanlar"] if m["kat"] == kat]
    duvarlar = [w for w in K.plan["duvarlar"] if w["kat"] == kat]

    # arazi (yalnız vaziyet planı)
    arazi_etiket: list[tuple[str, tuple]] = []
    if kat == "dis":
        for a in K.plan.get("arazi", []):
            kirpik = kirp_dikdortgen([tuple(p) for p in a["cokgen"]], x0, y0, x1, y1)
            if len(kirpik) < 3:
                continue
            g.append(poligon(kirpik, fill=ARAZI_RENK.get(a["tur"], "#e8e4dc"), stroke="#b9b2a4", stroke_width=0.6))
            arazi_etiket.append((a["id"], tuple(kirpik)))

    # mekân poligonları
    for m in mekanlar:
        if m["ic"]:
            g.append(poligon(m["cokgen"], fill=AKTI_ZEMIN, stroke="#b5ab98", stroke_width=0.8))
        else:
            g.append(poligon(m["cokgen"], fill="none", stroke="#9a9284", stroke_width=0.8, stroke_dasharray="2 3"))

    # dolgular
    g.extend(
        poligon(d["cokgen"], fill="url(#tarama-dolgu)", stroke="#bdb3a0", stroke_width=0.6)
        for d in K.plan["dolgular"]
        if d["kat"] == kat
    )

    # görüş kamaları (vaziyet planında): yatay görüş alanı, duvarların altında
    gorusler = K.plan.get("gorusler", []) if kat == "dis" else []
    for gr in gorusler:
        kama = gorus_kamasi(gr, gorus_merkezi(K.gorus_gozleri(gr)), x0, y0, x1, y1)
        if len(kama) >= 3:
            g.append(poligon(kama, fill=GORUS_RENK, fill_opacity=0.09, stroke=GORUS_RENK, stroke_width=1.0, stroke_dasharray="7 4",
                             class_="gorus-kama"))

    # dış hat (ana gövde + kanat), vaziyet planında
    if kat == "dis":
        g.extend(
            poligon(serit(w, -w["kalinlik"] / 2, duvar_birim(w)[2] + w["kalinlik"] / 2), fill="#9a9285")
            for w in dis_cephe_duvarlari(K)
        )

    # boşluklar ve şahnişin çıkması
    for b in K.plan["bosluklar"]:
        if b["kat"] == kat:
            g.append(poligon(b["cokgen"], fill="none", stroke=KOYU, stroke_width=1.0, stroke_dasharray="6 3"))
            c = b["cokgen"]
            xs, ys = [p[0] for p in c], [p[1] for p in c]
            for (ax, ay), (bx, by) in (((min(xs), min(ys)), (max(xs), max(ys))), ((min(xs), max(ys)), (max(xs), min(ys)))):
                (pa, pb) = (P((ax, ay)), P((bx, by)))
                g.append(el("line", x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke=KOYU, stroke_width=0.6))
    sah = K.plan["sahnisin"]
    if kat in ("zemin", "ust"):
        g.append(poligon(sah["cokgen"], fill="none", stroke="#6b4a2f", stroke_width=1.0, stroke_dasharray="5 3"))

    # eşyalar
    for e in K.plan["esyalar"]:
        if K.mekan[e["mekan"]]["kat"] != kat:
            continue
        c = e["cokgen"]
        g.append(poligon(c, fill="none", stroke="#9a9a9a", stroke_width=0.7))
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        wpx, hpx = (max(xs) - min(xs)) * S, (max(ys) - min(ys)) * S
        cx, cy = P(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
        dikey = hpx > 1.5 * wpx
        kullan = hpx if dikey else wpx
        satirlar = sar(e["ad"], int(kullan / (ENAZ_YAZI * HARF_EN)))
        etiketler.append(
            yazi_cok(cx, cy, satirlar, ENAZ_YAZI, "#8a8a8a", halo=False, don=-90.0 if dikey else None)
        )
        kutu_w, kutu_h = yazi_kutusu(satirlar, ENAZ_YAZI)
        yer.kaydet(cx, cy, *((kutu_h, kutu_w) if dikey else (kutu_w, kutu_h)))

    # kirişler
    for k in K.plan["kirisler"]:
        if k["kat"] != kat:
            continue
        (ax, ay), (bx, by) = k["a"], k["b"]
        L = math.hypot(bx - ax, by - ay)
        u = ((bx - ax) / L, (by - ay) / L)
        n = (-u[1], u[0])
        h = k["genislik"] / 2
        poly = [(ax + n[0] * h, ay + n[1] * h), (bx + n[0] * h, by + n[1] * h), (bx - n[0] * h, by - n[1] * h), (ax - n[0] * h, ay - n[1] * h)]
        g.append(poligon(poly, fill="none", stroke="#6b4a2f", stroke_width=1.0, stroke_dasharray="12 4"))

    # merdivenler (alt ya da üst mekânı bu katta olanlar)
    merdiven_ciz: list[str] = []
    for m in K.plan["merdivenler"]:
        if kat not in merdiven_katlari(K, m):
            continue
        D, _, kosu = merdiven_olculeri(m)
        gw, poly, nk = m["genislik"], merdiven_cokgeni(m), partial(merdiven_noktasi, m)
        merdiven_ciz.append(poligon(poly, fill="#ffffff", fill_opacity=0.55, stroke=KOYU, stroke_width=1.1))
        for sol, sag in riht_cizgileri(m):
            a, b = P(sol), P(sag)
            merdiven_ciz.append(el("line", x1=a[0], y1=a[1], x2=b[0], y2=b[1], stroke=KOYU, stroke_width=0.6))
        ok = max(kosu, 0.5)
        pa, pb = P(nk(0, 0)), P(nk(ok, 0))
        merdiven_ciz.append(el("line", x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke="#1f1f1f", stroke_width=1.6))
        dx, dy = D[0], -D[1]  # ekran yönü
        nx_, ny_ = -dy, dx
        uc = [(pb[0], pb[1]), (pb[0] - dx * 9 + nx_ * 4.5, pb[1] - dy * 9 + ny_ * 4.5), (pb[0] - dx * 9 - nx_ * 4.5, pb[1] - dy * 9 - ny_ * 4.5)]
        merdiven_ciz.append(el("polygon", points=pts(uc), fill="#1f1f1f"))
        etiketler.append(yazi(pb[0] + dx * 22, pb[1] + dy * 14 + 3, "çıkış", ENAZ_YAZI, "#1f1f1f", "middle", halo=True))
        yer.kaydet(pb[0] + dx * 22, pb[1] + dy * 14 + 3 - ENAZ_YAZI * YAZI_TABAN, *yazi_kutusu(["çıkış"], ENAZ_YAZI))
        yazi_m = f"{m['riht_sayisi']} × {kisa(m['riht'] * 100)} / {kisa(m['basamak'] * 100)}"
        orta = P(nk(kosu / 2, gw / 2 + 0.3))
        dikey = m["yon"] in ("K", "G")
        etiket_x, etiket_y = orta[0] + (-6 if dikey else 0), orta[1] + (0 if dikey else -2)
        etiketler.append(
            yazi(etiket_x, etiket_y, yazi_m, ENAZ_YAZI, "#1f1f1f", "middle", halo=True, don=-90.0 if dikey else None)
        )
        yazi_w, yazi_h = yazi_kutusu([yazi_m], ENAZ_YAZI)
        yer.kaydet(etiket_x, etiket_y - ENAZ_YAZI * YAZI_TABAN, *((yazi_h, yazi_w) if dikey else (yazi_w, yazi_h)))
    g.extend(merdiven_ciz)

    # duvarlar
    govde_d: list[str] = []
    acik_ciz: list[str] = []
    for w in duvarlar:
        parcalar, acik = duvar_govdesi(K, w)
        for s0, s1 in parcalar:
            govde_d.append(yol_d([P(p) for p in serit(w, s0, s1)], True))
        for s0, s1 in acik:
            acik_ciz.append(poligon(serit(w, s0, s1), fill="none", stroke=KOYU, stroke_width=0.8, stroke_dasharray="4 3"))
    g.append(el("path", d=" ".join(govde_d), fill=KOYU))
    g.extend(acik_ciz)

    # açıklıklar
    for w in duvarlar:
        a, u, L, n = duvar_birim(w)
        t = w["kalinlik"]
        for o in K.acik_of[w["id"]]:
            c, ow = o["merkez"], o["genislik"]
            lo, hi = c - ow / 2, c + ow / 2
            match o["tur"]:
                case "pencere" | "mazgal":
                    yarim = ow / 2 if o["tur"] == "pencere" else ow * 0.3
                    kutu = [duvar_noktasi(w, c - yarim, t / 2), duvar_noktasi(w, c + yarim, t / 2), duvar_noktasi(w, c + yarim, -t / 2), duvar_noktasi(w, c - yarim, -t / 2)]
                    g.append(poligon(kutu, fill="#f7f3ea"))
                    for ofs in (t / 2, 0.0, -t / 2):
                        pa, pb = P(duvar_noktasi(w, c - yarim, ofs)), P(duvar_noktasi(w, c + yarim, ofs))
                        g.append(el("line", x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke=KOYU, stroke_width=0.7))
                    if o.get("kepenk") == "civili":
                        yon = dis_taraf(K, w, o)
                        px, py = P(duvar_noktasi(w, c, yon * (t / 2 + 0.22)))
                        etiketler.append(yazi(px, py + 3.5, "ç", 11, KIRMIZI, "middle", halo=True))
                case "gecit" | "kemer":
                    pa, pb = P(duvar_noktasi(w, lo)), P(duvar_noktasi(w, hi))
                    g.append(el("line", x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke=KOYU, stroke_width=0.7, stroke_dasharray="4 3"))
                case "kapi" if "kanat" in o:
                    yon = kanat_yonu(K, w, o)
                    k = o["kanat"]
                    if k["sayi"] == 2:
                        kanatlar = [(lo, lo + ow / 2), (hi, hi - ow / 2)]
                    elif k["mentese"] == "a":
                        kanatlar = [(lo, hi)]
                    else:
                        kanatlar = [(hi, lo)]
                    for hs, ce in kanatlar:
                        r = abs(ce - hs)
                        menteşe = duvar_noktasi(w, hs, yon * t / 2)
                        uc = duvar_noktasi(w, hs, yon * (t / 2 + r))
                        kapali = duvar_noktasi(w, ce, yon * t / 2)
                        ph, pu, pk = P(menteşe), P(uc), P(kapali)
                        cross = (pu[0] - ph[0]) * (pk[1] - ph[1]) - (pu[1] - ph[1]) * (pk[0] - ph[0])
                        g.append(el("line", x1=ph[0], y1=ph[1], x2=pu[0], y2=pu[1], stroke=KOYU, stroke_width=1.2))
                        g.append(
                            el(
                                "path",
                                d=f"M{f(pu[0])} {f(pu[1])} A{f(r * S)} {f(r * S)} 0 0 {1 if cross > 0 else 0} {f(pk[0])} {f(pk[1])}",
                                fill="none",
                                stroke=KOYU,
                                stroke_width=0.6,
                            )
                        )
                case "kapi":
                    pa, pb = P(duvar_noktasi(w, lo)), P(duvar_noktasi(w, hi))
                    g.append(el("line", x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke=KOYU, stroke_width=0.7, stroke_dasharray="4 3"))

    # direkler
    for d in K.plan["direkler"]:
        if d["kat"] != kat:
            continue
        cx, cy = d["merkez"]
        h = d["boyut"] / 2
        g.append(poligon([(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)], fill=KOYU))

    # şahnişin payandaları (zemin planı)
    if kat == "zemin":
        w = K.duvar[sah["duvar"]]
        a, u, L, n = duvar_birim(w)
        t = w["kalinlik"]
        merkez = agirlik_merkezi([tuple(p) for p in sah["cokgen"]])
        yon = 1.0 if ((merkez[0] - a[0]) * n[0] + (merkez[1] - a[1]) * n[1]) > 0 else -1.0
        for pay in sah["payandalar"]:
            s = payanda_konumu(w, pay["x"])
            taban1 = duvar_noktasi(w, s - 0.12, yon * t / 2)
            taban2 = duvar_noktasi(w, s + 0.12, yon * t / 2)
            uc = duvar_noktasi(w, s, yon * (t / 2 + 0.45))
            g.append(poligon([taban1, taban2, uc], fill="#6b4a2f"))

    # çatı çizgileri
    if kat == "ust":
        for c in K.plan["catilar"]:
            if c["id"] in ("C-ANA", "C-HAREM"):
                bx0, by0, bx1, by1 = cati_buyutulmus(c)
                koseler = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
                for p, q in pairwise([*koseler, koseler[0]]):
                    for pa, pb in parcala_deliksiz(p, q, delikler(c)):
                        qa, qb = P(pa), P(pb)
                        g.append(el("line", x1=qa[0], y1=qa[1], x2=qb[0], y2=qb[1], stroke=CATI_RENK, stroke_width=1.2, stroke_dasharray="9 4"))
    if kat == "dis":
        for c in ek_yapi_catilari(K):
            for hx0, hy0, hx1, hy1 in delikler(c):
                g.append(poligon([(hx0, hy0), (hx1, hy0), (hx1, hy1), (hx0, hy1)], fill="none", stroke=CATI_RENK, stroke_width=1.6,
                                 stroke_dasharray="5 2", class_="cati-delik"))
    if kat == "tavan":
        for c in K.plan["catilar"]:
            if c["tur"] != "kirma":
                continue
            rx0, ry0, rx1, ry1 = c["dikdortgen"]
            r = min(rx1 - rx0, ry1 - ry0) / 2
            if rx1 - rx0 >= ry1 - ry0:  # sırt x yönünde: batı ucu s0, doğu ucu s1
                s0, s1 = (rx0 + r, (ry0 + ry1) / 2), (rx1 - r, (ry0 + ry1) / 2)
                kose = [((rx0, ry0), s0), ((rx0, ry1), s0), ((rx1, ry0), s1), ((rx1, ry1), s1)]
            else:  # sırt y yönünde: güney ucu s0, kuzey ucu s1
                s0, s1 = ((rx0 + rx1) / 2, ry0 + r), ((rx0 + rx1) / 2, ry1 - r)
                kose = [((rx0, ry0), s0), ((rx1, ry0), s0), ((rx0, ry1), s1), ((rx1, ry1), s1)]
            for p, q in [(s0, s1), *kose]:
                for pa, pb in parcala_deliksiz(p, q, delikler(c)):
                    pp, pq = P(pa), P(pb)
                    g.append(el("line", x1=pp[0], y1=pp[1], x2=pq[0], y2=pq[1], stroke=CATI_RENK, stroke_width=0.8, stroke_dasharray="9 3 2 3"))
        tavan_mekan = next(m for m in mekanlar if isinstance(m["tavan"], str))
        ana = K.cati[tavan_mekan["tavan"].removeprefix("cati:")]
        bx0, by0, bx1, by1 = ana["dikdortgen"]
        egim = math.tan(math.radians(ana["egim"]))
        for h in (1.40, 2.05):
            d = (h + tavan_mekan["doseme"] - ana["oturma"] + ana["kalinlik"]) / egim
            if d >= min(bx1 - bx0, by1 - by0) / 2:
                continue
            koseler = [(bx0 + d, by0 + d), (bx1 - d, by0 + d), (bx1 - d, by1 - d), (bx0 + d, by1 - d)]
            for p, q in pairwise([*koseler, koseler[0]]):
                for pa, pb in parcala_deliksiz(p, q, delikler(ana)):
                    qa, qb = P(pa), P(pb)
                    g.append(el("line", x1=qa[0], y1=qa[1], x2=qb[0], y2=qb[1], stroke="#2f7d5d", stroke_width=0.9, stroke_dasharray="5 3"))
            if cati_d_nokta(ana, bx0 + d + 0.2, by0 + d + 0.15) is not None:
                px, py = P((bx0 + d + 0.2, by0 + d + 0.15))
                etiketler.append(yazi(px, py - 3, f"baş yüksekliği {tr(h)}", ENAZ_YAZI, "#2f7d5d", halo=True))

    # rotalar
    lejant: list[tuple[str, str]] = []
    for i, r in enumerate(K.plan["rotalar"]):
        renk = ROTA_RENKLERI[i % len(ROTA_RENKLERI)]
        parcalar = rota_parcalari(K, r, kat)
        if not parcalar:
            continue
        lejant.append((renk, f"{r['id']} — {r['ad']}"))
        g.extend(
            el("polyline", points=pts([P(p) for p in pc]), fill="none", stroke=renk, stroke_width=1.5, stroke_opacity=0.9, stroke_linejoin="round")
            for pc in parcalar
        )

    # olaylar ve ipuçları
    def kimlik_etiketi(px, py, kimlik, renk, dy):
        w, h = yazi_kutusu([kimlik], ENAZ_YAZI)
        w += 2
        _, orta_y = yer.yerles(px + 6 + w / 2, py + dy - ENAZ_YAZI * YAZI_TABAN, w, h)
        etiketler.append(yazi(px + 6, orta_y + ENAZ_YAZI * YAZI_TABAN, kimlik, ENAZ_YAZI, renk, halo=True))

    for e in K.plan["olaylar"]:
        if K.mekan[e["mekan"]]["kat"] == kat:
            px, py = P(e["nokta"])
            g.append(el("circle", cx=px, cy=py, r=4.5, fill=KIRMIZI, stroke="#ffffff", stroke_width=0.8))
            kimlik_etiketi(px, py, e["id"], KIRMIZI, -5)
    for e in K.plan["ipuclari"]:
        if K.mekan[e["mekan"]]["kat"] == kat:
            px, py = P(e["nokta"])
            g.append(el("polygon", points=pts([(px, py - 5.5), (px + 4.5, py), (px, py + 5.5), (px - 4.5, py)]), fill=OKRA, stroke="#ffffff", stroke_width=0.8))
            kimlik_etiketi(px, py, e["id"], OKRA, 11)

    # görüş çizgileri: göz örnekleri, hedef noktaları ve hedef grubu etiketleri
    for gr in gorusler:
        lejant.append((GORUS_RENK, f"{gr['id']} — {gr['ad']}"))
        gorulen: set[tuple[float, float]] = set()
        for grup in gr["hedefler"]:
            for hx, hy, _ in grup["noktalar"]:
                if (hx, hy) not in gorulen:
                    gorulen.add((hx, hy))
                    px, py = P((hx, hy))
                    g.append(el("circle", cx=px, cy=py, r=3.4, fill="#ffffff", stroke=GORUS_RENK, stroke_width=1.6, class_="gorus-hedef"))
        for goz in K.gorus_gozleri(gr):
            px, py = P(goz)
            g.append(el("circle", cx=px, cy=py, r=3.6, fill=GORUS_RENK, stroke="#ffffff", stroke_width=0.9, class_="gorus-goz"))
        for grup in gr["hedefler"]:
            noktalar = [P(n) for n in grup["noktalar"]]
            satirlar = sar(grup["ad"], 24)
            kw, kh = yazi_kutusu(satirlar, ENAZ_YAZI)
            ortx, orty = sum(n[0] for n in noktalar) / len(noktalar), min(n[1] for n in noktalar)
            if max(n[0] for n in noktalar) - min(n[0] for n in noktalar) > kw:  # dağınık grup: ortaya en yakın noktanın üstüne
                ortx, orty = min(noktalar, key=lambda n: math.hypot(n[0] - ortx, n[1] - sum(m[1] for m in noktalar) / len(noktalar)))
            ortx = min(max(ortx, M + kw / 2 + 4), M + dw - kw / 2 - 4)
            px, py = yer.yerles(ortx, orty - 10 - kh / 2, kw, kh)
            etiketler.append(yazi_cok(px, py, satirlar, ENAZ_YAZI, GORUS_RENK, class_="gorus-etiket"))

    # kesit çizgileri
    for k in K.plan["kesitler"]:
        a, b = tuple(k["a"]), tuple(k["b"])
        t = kirp_dogru(a, b, x0, y0, x1, y1)
        if t is None:
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        pa = (a[0] + dx * t[0], a[1] + dy * t[0])
        pb = (a[0] + dx * t[1], a[1] + dy * t[1])
        qa, qb = P(pa), P(pb)
        g.append(el("line", x1=qa[0], y1=qa[1], x2=qb[0], y2=qb[1], stroke=KESIT_RENK, stroke_width=3.0, stroke_dasharray="16 4 3 4"))
        L = math.hypot(qb[0] - qa[0], qb[1] - qa[1])
        ux, uy = (qb[0] - qa[0]) / L, (qb[1] - qa[1]) / L
        for q, isar, kirpik in ((qa, -1.0, t[0] > 0), (qb, 1.0, t[1] < 1)):
            yon = -isar if kirpik else isar
            etiketler.append(yazi(q[0] + ux * yon * 14, q[1] + uy * yon * 14 + 5, k["id"], 15, KESIT_RENK, "middle", kalin=True, halo=True))

    # mekân etiketleri
    for m in mekanlar:
        cx, cy, genislik = etiket_noktasi([tuple(p) for p in m["cokgen"]])
        l1, l2 = mekan_etiketi(m)
        satirlar = [*sar(l1, int(genislik * S * 0.92 / (YAZI_MEKAN * HARF_EN))), l2]
        px, py = P((cx, cy))
        px, py = yer.yerles(px, py, *yazi_kutusu(satirlar, YAZI_MEKAN))
        etiketler.append(yazi_cok(px, py, satirlar, YAZI_MEKAN, "#2b2723"))
    for aid, kirpik in arazi_etiket:
        a = next(t for t in K.plan.get("arazi", []) if t["id"] == aid)
        cx, cy, genislik = etiket_noktasi(list(kirpik))
        satirlar = [*sar(a["ad"], int(max(genislik, 2.0) * S * 0.92 / (YAZI_ARAZI * HARF_EN))), kot(a["kot"])]
        px, py = P((cx, cy))
        px, py = yer.yerles(px, py, *yazi_kutusu(satirlar, YAZI_ARAZI))
        etiketler.append(yazi_cok(px, py, satirlar, YAZI_ARAZI, "#5f6b73"))
    g.extend(etiketler)

    # kuzey oku
    nx_, ny_ = M + dw - 38, M + 62
    g.append(el("polygon", points=pts([(nx_, ny_ - 30), (nx_ + 9, ny_ + 8), (nx_, ny_ + 2), (nx_ - 9, ny_ + 8)]), fill=KOYU))
    g.append(yazi(nx_, ny_ - 36, "K", 16, KOYU, "middle", kalin=True))

    ust = cetvel_yatay(x0, x1, X, M, M + dh) + cetvel_dikey(y0, y1, Y, M, M + dw)
    return sayfa_yaz(
        Sayfa(dw, dh, g, ust, PLAN_BASLIK[kat], [], lejant, desenler())
    )


# ---------------------------------------------------------------- kesitler


def kesit_sayfasi(K: Konak, kes: dict) -> str:
    A = tuple(kes["a"])
    B = tuple(kes["b"])
    L = math.hypot(B[0] - A[0], B[1] - A[1])
    U = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
    sev = K.plan["su"]["seviyeler"]
    zmin = sev["L0"] - 1.0
    zmax = math.ceil((en_yuksek_sirt(K) + 0.5) * 2) / 2
    dw, dh = L * S, (zmax - zmin) * S

    def X(s):
        return M + s * S

    def Z(z):
        return M + (zmax - z) * S

    def nokta(s):
        return A[0] + U[0] * s, A[1] + U[1] * s

    def araliklar(poly):
        return kesit_aralik([tuple(p) for p in poly], A, U, L)

    def kutu(s0, s1, z0, z1, **a):
        return el("rect", x=X(s0), y=Z(z1), width=(s1 - s0) * S, height=(z1 - z0) * S, **a)

    def cizgi_h(s0, s1, z, **a):
        return el("line", x1=X(s0), y1=Z(z), x2=X(s1), y2=Z(z), **a)

    g: list[str] = []
    ust_kat: list[str] = []

    # göl bandı ve diğer arazi çizgileri
    for a in K.plan.get("arazi", []):
        for s0, s1 in araliklar(a["cokgen"]):
            if a["tur"] == "gol":
                g.append(kutu(s0, s1, zmin, a["kot"], fill=GOL_RENK))
            else:
                g.append(cizgi_h(s0, s1, a["kot"], stroke="#8a7f70", stroke_width=1.4))

    # dolgular
    ust_taban = K.seviye_doseme("ust")
    for d in K.plan["dolgular"]:
        for s0, s1 in araliklar(d["cokgen"]):
            g.append(kutu(s0, s1, 0.0, ust_taban, fill="url(#tarama-dolgu)", stroke="#bdb3a0", stroke_width=0.6))

    # seviye dilimleri: yer döşemesi, tavan
    dilim_kayitlari: list[tuple[str, float, float, dict, bool, bool]] = []
    for ki, kat in enumerate(K.katlar):
        polys = [m["cokgen"] for m in K.plan["mekanlar"] if m["kat"] == kat]
        delik = [b["cokgen"] for b in K.plan["bosluklar"] if b["kat"] == kat]
        ust_kat_id = K.katlar[ki + 1] if kat != "dis" and ki + 1 < len(K.katlar) else None
        delik_ust = [b["cokgen"] for b in K.plan["bosluklar"] if b["kat"] == ust_kat_id] if ust_kat_id else []
        ts = {0.0, float(L)}
        for p in [*polys, *delik, *delik_ust]:
            ts.update(kesit_t([tuple(q) for q in p], A, U, L))
        satirlar: list[list] = []
        for t0, t1 in pairwise(sorted(ts)):
            if t1 - t0 < 1e-6:
                continue
            pt = nokta((t0 + t1) / 2)
            m = K.yerinde_mekan(pt[0], pt[1], kat)
            if m is None:
                continue
            h_burada = any(nokta_cokgende(pt, h) for h in delik)
            h_ust = any(nokta_cokgende(pt, h) for h in delik_ust)
            if satirlar and satirlar[-1][3]["id"] == m["id"] and satirlar[-1][4] == h_burada and satirlar[-1][5] == h_ust and abs(satirlar[-1][2] - t0) < 1e-6:
                satirlar[-1][2] = t1
            else:
                satirlar.append([kat, t0, t1, m, h_burada, h_ust])
        # satır: [kat, t0, t1, mekan, bu katın döşemesinde boşluk, üst katın döşemesinde boşluk]
        dilim_kayitlari.extend((kat_, t0, t1, m, h_b, h_u) for kat_, t0, t1, m, h_b, h_u in satirlar)

    for _, t0, t1, m, h_b, _ in dilim_kayitlari:
        if m["ic"]:
            if not h_b:
                g.append(kutu(t0, t1, m["doseme"] - 0.10, m["doseme"], fill="#6b625a"))
        else:
            g.append(cizgi_h(t0, t1, m["doseme"], stroke=KOYU, stroke_width=1.6))

    # çatılar
    for c in K.plan["catilar"]:
        pen = cati_pencere(c, A, U, 0.0, L)
        if pen is None:
            continue
        delik_ar = [*araliklar([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]) for r in delikler(c)]
        for lo, hi in aralik_cikar(pen[0], pen[1], delik_ar):
            if c["tur"] == "kirma":
                prof = cati_profil(c, A, U, lo, hi)
                ust_n = [(X(s), Z(cati_ust_d(c, d))) for s, d in prof]
                alt_n = [(X(s), Z(cati_alt_d(c, d))) for s, d in reversed(prof)]
                g.append(el("polygon", points=pts(ust_n + alt_n), fill="url(#tarama-cati)", stroke=CATI_RENK, stroke_width=0.9))
            else:
                g.append(kutu(lo, hi, cati_alt_d(c, 0), cati_ust_d(c, 0), fill="url(#tarama-cati)", stroke=CATI_RENK, stroke_width=0.9))

    # merdivenler
    for m in K.plan["merdivenler"]:
        D, _, kosu = merdiven_olculeri(m)
        p0, poly = m["baslangic"], merdiven_cokgeni(m)
        ar = araliklar(poly)
        if not ar:
            continue
        s0, s1 = ar[0]
        udd = U[0] * D[0] + U[1] * D[1]
        riht, bas, N = m["riht"], m["basamak"], m["riht_sayisi"]
        if abs(udd) >= math.cos(math.radians(KOSELI)):
            def ds(s):
                px, py = nokta(s)
                return (px - p0[0]) * D[0] + (py - p0[1]) * D[1]

            da, db = sorted((ds(s0), ds(s1)))
            ds0 = ds(0.0)

            def s_of(d):
                return (d - ds0) / udd

            profil: list[tuple[float, float]] = []
            if da <= 1e-9:
                profil.append((0.0, m["alt_kot"]))
            for i in range(1, N):
                sa, sb = max(da, (i - 1) * bas), min(db, i * bas)
                if sb - sa > 1e-9:
                    z = m["alt_kot"] + i * riht
                    profil += [(sa, z), (sb, z)]
            if db >= kosu - 1e-9:
                profil.append((kosu, m["ust_kot"]))
            ust_n = [(X(s_of(d)), Z(z)) for d, z in profil]
            alt_n = [(X(s_of(d)), Z(z - riht)) for d, z in reversed(profil)]
            if len(ust_n) > 1:
                g.append(el("polygon", points=pts(ust_n + alt_n), fill="#9a8f80", stroke=KOYU, stroke_width=0.9))
        else:
            d_c = ((nokta((s0 + s1) / 2)[0] - p0[0]) * D[0] + (nokta((s0 + s1) / 2)[1] - p0[1]) * D[1])
            i = min(N - 1, max(1, math.floor(d_c / bas) + 1))
            z = m["alt_kot"] + i * riht
            g.append(kutu(s0, s1, z - riht, z, fill="#9a8f80", stroke=KOYU, stroke_width=0.9))

    # duvarlar (kesilenler)
    for w in K.plan["duvarlar"]:
        a_, u_, Lw, n_ = duvar_birim(w)
        t = w["kalinlik"]
        for s0, s1 in araliklar(serit(w, -t / 2, Lw + t / 2)):
            d_parca = f"M{f(X(s0))} {f(Z(w['ust']))} L{f(X(s1))} {f(Z(w['ust']))} L{f(X(s1))} {f(Z(w['alt']))} L{f(X(s0))} {f(Z(w['alt']))} Z"
            for o in K.acik_of[w["id"]]:
                lo, hi = o["merkez"] - o["genislik"] / 2, o["merkez"] + o["genislik"] / 2
                for g0, g1 in aralik_kesistir(araliklar(serit(w, lo, hi)), [(s0, s1)]):
                    z0 = max(o["esik"], w["alt"])
                    z1 = min(o["esik"] + o["yukseklik"], w["ust"])
                    d_parca += f" M{f(X(g0))} {f(Z(z1))} L{f(X(g1))} {f(Z(z1))} L{f(X(g1))} {f(Z(z0))} L{f(X(g0))} {f(Z(z0))} Z"
            g.append(el("path", d=d_parca, fill=KOYU, fill_rule="evenodd"))

    # kirişler
    for k in K.plan["kirisler"]:
        (ax, ay), (bx, by) = k["a"], k["b"]
        Lk = math.hypot(bx - ax, by - ay)
        uk = ((bx - ax) / Lk, (by - ay) / Lk)
        nk_ = (-uk[1], uk[0])
        h = k["genislik"] / 2
        poly = [(ax + nk_[0] * h, ay + nk_[1] * h), (bx + nk_[0] * h, by + nk_[1] * h), (bx - nk_[0] * h, by - nk_[1] * h), (ax - nk_[0] * h, ay - nk_[1] * h)]
        for s0, s1 in araliklar(poly):
            g.append(kutu(s0, s1, k["alt"], k["alt"] + 0.25, fill="#6b4a2f"))

    # tavan çizgileri
    for kat_, t0, t1, m, h_b, h_u in dilim_kayitlari:
        tv = m["tavan"]
        if h_u or tv is None:
            continue
        if isinstance(tv, str):
            c = K.cati[tv.removeprefix("cati:")]
            prof = cati_profil(c, A, U, t0, t1)
            g.append(el("polyline", points=pts([(X(s), Z(cati_alt_d(c, d))) for s, d in prof]), fill="none", stroke=KOYU, stroke_width=1.2))
        else:
            g.append(cizgi_h(t0, t1, tv, stroke=KOYU, stroke_width=1.2))

    # su seviyeleri
    sirali = sorted(sev.items(), key=lambda kv: -kv[1])
    onceki = None
    for ad, z in sirali:
        g.append(cizgi_h(0.0, L, z, stroke=SU_MAVI, stroke_width=0.9, stroke_dasharray="7 4"))
        y_etiket = Z(z)
        if onceki is not None and y_etiket < onceki + 11:
            y_etiket = onceki + 11
        onceki = y_etiket
        ust_kat.append(el("polyline", points=pts([(M + dw, Z(z)), (M + dw + 6, Z(z)), (M + dw + 14, y_etiket)]), fill="none", stroke=SU_MAVI, stroke_width=0.6))
        ust_kat.append(yazi(M + dw + 17, y_etiket + 3, f"{ad} {kot(z)}", ENAZ_YAZI, SU_MAVI))

    # mekan numaraları: bitişik dilimler (boşluk ayrımı olmadan) tek etiket
    birlesik: list[list] = []
    for kat_, t0, t1, m, _, _ in dilim_kayitlari:
        if birlesik and birlesik[-1][0] == kat_ and birlesik[-1][3]["id"] == m["id"] and abs(birlesik[-1][2] - t0) < 1e-6:
            birlesik[-1][2] = t1
        else:
            birlesik.append([kat_, t0, t1, m])
    for _, t0, t1, m in birlesik:
        if (t1 - t0) * S < 34:
            continue
        tv = m["tavan"]
        mid = (t0 + t1) / 2
        if isinstance(tv, str):
            c = K.cati[tv.removeprefix("cati:")]
            ust_z = min(cati_alt_d(c, d) for _, d in cati_profil(c, A, U, t0, t1))
        elif tv is None:
            ust_z = m["doseme"] + 2.0
        else:
            ust_z = tv
        g.append(yazi(X(mid), Z((m["doseme"] + ust_z) / 2) + 4, m["id"], 11, "#6b625a", "middle", halo=True))

    # kesit kimlikleri
    for s, yon in ((0.0, "start"), (L, "end")):
        g.append(yazi(X(s) + (6 if yon == "start" else -6), M + 20, kes["id"], 15, KESIT_RENK, yon, kalin=True))

    # z cetveli: sol kenar, 0,5 m çentik, 1 m etiket
    ust_kat += cetvel_dikey(zmin, zmax, Z, M, M + dw, 0.5, 1.0, kot, sag=False)
    ust_kat += cetvel_yatay(0.0, L, X, M, M + dh)
    return sayfa_yaz(Sayfa(dw, dh, g, ust_kat, kes["ad"], [], [], desenler(), SAG))


# ---------------------------------------------------------------- görünüşler


@dataclass(frozen=True, slots=True)
class Bakis:
    dosya: str
    baslik: str
    hx: float
    hy: float
    dx: float
    dy: float
    vx: float
    vy: float
    hlim: tuple[float, float]

    def h(self, p) -> float:
        return self.hx * p[0] + self.hy * p[1]

    def d(self, p) -> float:
        return self.dx * p[0] + self.dy * p[1]


BAKISLAR = (
    Bakis("gorunus-guney.svg", "Güney görünüşü (avludan, göl tarafı)", 1, 0, 0, 1, 0, -1, (-9.5, 21.5)),
    Bakis("gorunus-kuzey.svg", "Kuzey görünüşü (yamaç tarafı)", -1, 0, 0, -1, 0, 1, (-21.5, 9.5)),
    Bakis("gorunus-dogu.svg", "Doğu görünüşü", 0, 1, -1, 0, 1, 0, (-16.5, 12.5)),
    Bakis("gorunus-bati.svg", "Batı görünüşü (köy yolu tarafı)", 0, -1, 1, 0, -1, 0, (-12.5, 16.5)),
)

DUVAR_RENK = frozendict({"kerpic": "#e6dccb", "ahsap": "#8a6a4a", "avlu": "#a89c88", "istinat": "#a89c88"})
KEPENK_RENK = "#b48a5a"


def gorunus_sayfasi(K: Konak, b: Bakis) -> str:
    h0, h1 = b.hlim
    sev = K.plan["su"]["seviyeler"]
    zmin = sev["L0"] - 1.0
    sirt = en_yuksek_sirt(K)
    zmax = math.ceil((sirt + 0.5) * 2) / 2
    dw, dh = (h1 - h0) * S, (zmax - zmin) * S

    def HX(h):
        return M + (h - h0) * S

    def Z(z):
        return M + (zmax - z) * S

    ogeler: list[tuple[int, float, int, str]] = []  # (grup, -derinlik anahtarı, sıra, svg)
    defs = desenler(Z(0.0))

    def ekle(grup, derinlik, svg):
        ogeler.append((grup, -derinlik, len(ogeler), svg))

    # zemin ve göl
    zeminler = [(a["cokgen"], a["kot"], a["tur"]) for a in K.plan.get("arazi", [])]
    zeminler += [(m["cokgen"], m["doseme"], "yer") for m in K.plan["mekanlar"] if m["kat"] == "dis" and not m["ic"]]
    for poly, z, tur in zeminler:
        hs = [b.h(p) for p in poly]
        lo, hi = max(min(hs), h0), min(max(hs), h1)
        if hi <= lo:
            continue
        derin = min(b.d(p) for p in poly)
        if tur == "gol":
            ekle(0, derin, el("rect", x=HX(lo), y=Z(z), width=(hi - lo) * S, height=(z - zmin) * S, fill=GOL_RENK))
        else:
            ekle(
                0,
                derin,
                el("rect", x=HX(lo), y=Z(z), width=(hi - lo) * S, height=(z - zmin) * S, fill="#d9d0bd", stroke="#8a7f70", stroke_width=0.8),
            )

    ana_cati = None
    for m in K.plan["mekanlar"]:
        if isinstance(m["tavan"], str):
            ana_cati = K.cati[m["tavan"].removeprefix("cati:")]
            break

    # duvarlar
    for w in K.plan["duvarlar"]:
        if w["tur"] == "bolme":
            continue
        a, u, Lw, n = duvar_birim(w)
        t = w["kalinlik"]
        kose = serit(w, -t / 2, Lw + t / 2)
        hs = [b.h(p) for p in kose]
        hlo, hhi = min(hs), max(hs)
        ztop, zalt = w["ust"], w["alt"]
        tavan_duvar = w["kat"] == "tavan" and ana_cati is not None
        parcalar: list[str] = []
        klip = None
        if tavan_duvar:
            # çatıdan çıkan kutu: görünen kısım, duvarla bakan arasındaki çatı yüzeyinin üstü
            n_ornek = max(1, math.ceil((hhi - hlo) / 0.1))
            d_yakin = min(b.d(p) for p in kose)
            gx0, gy0, gx1, gy1 = cati_buyutulmus(ana_cati)
            d_cati = min(b.d(p) for p in ((gx0, gy0), (gx1, gy1), (gx0, gy1), (gx1, gy0)))
            alt_nokta = []
            for k in range(n_ornek + 1):
                hh = hlo + (hhi - hlo) * k / n_ornek
                zb, dd = zalt, d_yakin
                while dd >= d_cati - 1e-9:
                    zc = cati_ust_nokta(ana_cati, hh * b.hx + dd * b.dx, hh * b.hy + dd * b.dy)
                    if zc is not None:
                        zb = max(zb, zc)
                    dd -= 0.1
                alt_nokta.append((HX(hh), Z(min(zb, ztop))))
            poli = [*alt_nokta, (HX(hhi), Z(ztop)), (HX(hlo), Z(ztop))]
            klip = f"k-{w['id']}"
            defs.append(f'<clipPath id="{klip}">{el("polygon", points=pts(poli))}</clipPath>')
        dolgu = "url(#tas)" if w["tur"] == "tas" else DUVAR_RENK[w["tur"]]
        parcalar.append(el("rect", x=HX(hlo), y=Z(ztop), width=(hhi - hlo) * S, height=(ztop - zalt) * S, fill=dolgu, stroke="#6b625a", stroke_width=0.6))

        yuz = abs(n[0] * b.vx + n[1] * b.vy) >= math.cos(math.radians(45)) - 1e-9
        if yuz:
            for o in K.acik_of[w["id"]]:
                hc = b.h(duvar_noktasi(w, o["merkez"]))
                ow = o["genislik"]
                xa, ya = HX(hc - ow / 2), Z(o["esik"] + o["yukseklik"])
                wp, hp = ow * S, o["yukseklik"] * S
                if o["tur"] == "kemer":
                    r = min(wp / 2, hp)
                    parcalar.append(
                        el("path", d=f"M{f(xa)} {f(ya + hp)} L{f(xa)} {f(ya + r)} A{f(wp / 2)} {f(r)} 0 0 1 {f(xa + wp)} {f(ya + r)} L{f(xa + wp)} {f(ya + hp)} Z", fill="#2a2622")
                    )
                else:
                    parcalar.append(el("rect", x=xa, y=ya, width=wp, height=hp, fill="#2a2622"))
                if o["tur"] == "acik":
                    for d_ in K.plan["direkler"]:
                        if d_["kat"] != w["kat"]:
                            continue
                        dc = d_["merkez"]
                        yakin_ = abs((dc[0] - a[0]) * n[0] + (dc[1] - a[1]) * n[1])
                        al = (dc[0] - a[0]) * u[0] + (dc[1] - a[1]) * u[1]
                        if yakin_ < 0.3 and o["merkez"] - ow / 2 - 1e-6 <= al <= o["merkez"] + ow / 2 + 1e-6:
                            hh = b.h(dc)
                            parcalar.append(el("rect", x=HX(hh - d_["boyut"] / 2), y=ya, width=d_["boyut"] * S, height=hp, fill="#6b4a2f"))
                kep = o.get("kepenk")
                if o["tur"] == "pencere" and kep:
                    stroke = {"stroke": "#7a5a38", "stroke_width": 0.7}
                    match kep:
                        case "civili":
                            parcalar.append(el("rect", x=xa, y=ya, width=wp, height=hp, fill=KEPENK_RENK, **stroke))
                            parcalar.append(el("line", x1=xa, y1=ya, x2=xa + wp, y2=ya + hp, stroke="#5b3d22", stroke_width=2.2))
                            parcalar.append(el("line", x1=xa, y1=ya + hp, x2=xa + wp, y2=ya, stroke="#5b3d22", stroke_width=2.2))
                        case "kapali":
                            parcalar.append(el("rect", x=xa, y=ya, width=wp, height=hp, fill=KEPENK_RENK, **stroke))
                            parcalar.append(el("line", x1=xa + wp / 2, y1=ya, x2=xa + wp / 2, y2=ya + hp, stroke="#7a5a38", stroke_width=0.8))
                        case "acik":
                            parcalar.append(el("rect", x=xa - wp / 2, y=ya, width=wp / 2, height=hp, fill=KEPENK_RENK, **stroke))
                            parcalar.append(el("rect", x=xa + wp, y=ya, width=wp / 2, height=hp, fill=KEPENK_RENK, **stroke))
                        case "sarkik":
                            parcalar.append(
                                el("rect", x=xa + wp, y=ya, width=wp / 2, height=hp, fill=KEPENK_RENK, transform=f"rotate(22 {f(xa + wp)} {f(ya)})", **stroke)
                            )
        icerik = "".join(parcalar) if klip is None else f'<g clip-path="url(#{klip})">' + "".join(parcalar) + "</g>"
        ekle(1 if w["kat"] == "tavan" else 0, b.d(duvar_noktasi(w, Lw / 2)), icerik)

    # çatılar
    for c in K.plan["catilar"]:
        rx0, ry0, rx1, ry1 = c["dikdortgen"]
        gx0, gy0, gx1, gy1 = cati_buyutulmus(c)
        gh = [b.h(p) for p in ((gx0, gy0), (gx1, gy1))]
        glo, ghi = min(gh), max(gh)
        rh = [b.h(p) for p in ((rx0, ry0), (rx1, ry1))]
        rlo, rhi = min(rh), max(rh)
        derin = min(b.d(p) for p in ((gx0, gy0), (gx1, gy1), (gx0, gy1), (gx1, gy0)))
        if delikler(c):
            svg = ""
            for kosu in cati_siluet(c, b):
                ust_n = [(HX(h), Z(zu)) for h, _, zu in kosu]
                alt_n = [(HX(h), Z(zl)) for h, zl, _ in reversed(kosu)]
                svg += el("polygon", points=pts(ust_n + alt_n), fill=CATI_RENK if c["tur"] == "kirma" else "#8c7a5e", stroke="#4a2c22", stroke_width=0.9)
                svg += el("polyline", points=pts([(HX(h), Z(zl)) for h, zl, _ in kosu]), fill="none", stroke="#4a2c22", stroke_width=1.6)
        elif c["tur"] == "kirma":
            tg = math.tan(math.radians(c["egim"]))
            ze = c["oturma"] - tg * c["sacak"]
            zr = sirt_kotu(c)
            hw = rhi - rlo
            hd = (ry1 - ry0) if abs(b.hx) > 0 else (rx1 - rx0)
            if hw >= hd:
                r0, r1 = rlo + hd / 2, rhi - hd / 2
            else:
                r0 = r1 = (rlo + rhi) / 2
            poli = [(HX(glo), Z(ze)), (HX(glo), Z(ze + c["kaplama"])), (HX(r0), Z(zr)), (HX(r1), Z(zr)), (HX(ghi), Z(ze + c["kaplama"])), (HX(ghi), Z(ze))]
            svg = (
                el("polygon", points=pts(poli), fill=CATI_RENK, stroke="#4a2c22", stroke_width=0.9)
                + el("line", x1=HX(glo), y1=Z(ze), x2=HX(ghi), y2=Z(ze), stroke="#4a2c22", stroke_width=1.6)
                + el("line", x1=HX(r0), y1=Z(zr), x2=HX(r1), y2=Z(zr), stroke="#4a2c22", stroke_width=1.0)
            )
        else:
            svg = el(
                "rect",
                x=HX(glo),
                y=Z(c["oturma"] + c["kaplama"]),
                width=(ghi - glo) * S,
                height=(c["kalinlik"] + c["kaplama"]) * S,
                fill="#8c7a5e",
                stroke="#4a3f2c",
                stroke_width=0.8,
            )
        ekle(1 if c["id"] == "C-CIH" else 0, derin, svg)

    # şahnişin payandaları
    sah = K.plan["sahnisin"]
    w = K.duvar[sah["duvar"]]
    a, u, Lw, n = duvar_birim(w)
    t = w["kalinlik"]
    merkez = agirlik_merkezi([tuple(p) for p in sah["cokgen"]])
    yon = 1.0 if ((merkez[0] - a[0]) * n[0] + (merkez[1] - a[1]) * n[1]) > 0 else -1.0
    for pay in sah["payandalar"]:
        s = payanda_konumu(w, pay["x"])
        p0 = duvar_noktasi(w, s, yon * t / 2)
        p1 = duvar_noktasi(w, s, yon * (t / 2 + sah["cikma"]))
        ekle(
            0,
            min(b.d(p0), b.d(p1)),
            el("line", x1=HX(b.h(p0)), y1=Z(2.0), x2=HX(b.h(p1)), y2=Z(pay["ust"]), stroke="#5b3d22", stroke_width=4.0, stroke_linecap="round"),
        )

    g = [s for _, _, _, s in sorted(ogeler)]

    # su seviyesi L0
    g.append(el("line", x1=M, y1=Z(sev["L0"]), x2=M + dw, y2=Z(sev["L0"]), stroke=SU_MAVI, stroke_width=1.0, stroke_dasharray="7 4"))

    # seviye işaretleri
    ust: list[str] = []
    isaretler = [(m_, K.seviye_doseme(m_)) for m_ in ("zemin", "ust", "tavan")]
    for _, z in isaretler:
        g.append(el("line", x1=M, y1=Z(z), x2=M + dw, y2=Z(z), stroke="#c9c9c9", stroke_width=0.6, stroke_dasharray="2 4"))
        ust.append(el("line", x1=M + dw, y1=Z(z), x2=M + dw + 12, y2=Z(z), stroke=KOYU, stroke_width=1.0))
        ust.append(yazi(M + dw + 16, Z(z) + 3, kot(z), 10, KOYU))
    g.append(el("line", x1=M, y1=Z(sirt), x2=M + dw, y2=Z(sirt), stroke="#c9c9c9", stroke_width=0.6, stroke_dasharray="2 4"))
    ust.append(el("line", x1=M + dw, y1=Z(sirt), x2=M + dw + 12, y2=Z(sirt), stroke=CATI_RENK, stroke_width=1.0))
    ust.append(yazi(M + dw + 16, Z(sirt) + 3, f"{kot(sirt)} sırt", 10, CATI_RENK))
    ust.append(yazi(M + dw + 16, Z(sev["L0"]) + 3, f"L0 {kot(sev['L0'])}", ENAZ_YAZI, SU_MAVI))

    ust += cetvel_dikey(zmin, zmax, Z, M, M + dw, 0.5, 1.0, kot, sag=False)
    # yatay cetvel: dünya koordinatı (h işaretli olduğundan x ya da y değeri)
    deger_lo, deger_hi = (h0, h1) if (b.hx + b.hy) > 0 else (-h1, -h0)

    def px_dunya(v):
        h = v if (b.hx + b.hy) > 0 else -v
        return HX(h)

    ust += cetvel_yatay(deger_lo, deger_hi, px_dunya, M, M + dh)
    return sayfa_yaz(Sayfa(dw, dh, g, ust, b.baslik, [f"en yüksek sırt {kot(sirt)}"], [], defs, SAG))


# ---------------------------------------------------------------- üretim, yazma, kontrol


def uret(d: dict) -> dict[str, str]:
    K = Konak(d)
    sayfalar: dict[str, str] = {}
    for kat in ("dis", "zemin", "ust", "tavan"):
        sayfalar[PLAN_DOSYA[kat]] = plan_sayfasi(K, kat)
    for kes in K.plan["kesitler"]:
        sayfalar[KESIT_DOSYA[kes["id"]]] = kesit_sayfasi(K, kes)
    for b in BAKISLAR:
        sayfalar[b.dosya] = gorunus_sayfasi(K, b)
    return sayfalar


def yaz(klasor: Path, sayfalar: dict[str, str]) -> None:
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, metin in sayfalar.items():
        (klasor / ad).write_bytes(metin.encode("utf-8"))


def kontrol(klasor: Path, sayfalar: dict[str, str]) -> list[str]:
    sorunlar = []
    for ad, metin in sayfalar.items():
        yol = klasor / ad
        if not yol.is_file():
            sorunlar.append(f"eksik: {ad}")
        elif yol.read_bytes() != metin.encode("utf-8"):
            sorunlar.append(f"eski: {ad}")
    if klasor.is_dir():
        sorunlar += [f"fazla: {p.name}" for p in sorted(klasor.iterdir()) if p.name not in sayfalar]
    return sorunlar


def main(argv: list[str] | None = None) -> int:
    ana = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kontrol", action="store_true", help="bellekte üret, plan/cizim ile karşılaştır; fark varsa 1")
    ap.add_argument("--cikti", type=Path, default=ana / "cizim", help="çıktı klasörü")
    ap.add_argument("--konak", type=Path, default=ana / "konak.json", help="konak.json yolu")
    args = ap.parse_args(argv)
    sayfalar = uret(json.loads(args.konak.read_text(encoding="utf-8")))
    if args.kontrol:
        sorunlar = kontrol(args.cikti, sayfalar)
        for s in sorunlar:
            print(s)
        if sorunlar:
            return 1
        print(f"tamam: {len(sayfalar)} dosya güncel")
        return 0
    yaz(args.cikti, sayfalar)
    print(f"{len(sayfalar)} dosya yazıldı: {args.cikti}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
