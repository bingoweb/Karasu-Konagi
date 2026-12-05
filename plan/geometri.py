"""Shared geometry and lookups for plan/denetle.py and plan/ciz.py (plan/SEMA.md, "Lookups the checker and the drawings share").

Neither tool keeps its own copy of anything in here: point in polygon, place at a point, roof underside and top,
ceiling lookup, wall bodies with passage gaps cut, points on a wall, stair geometry, route sampling and the door-swing side.
Standard library only.
"""

import math
from functools import cached_property
from itertools import pairwise

EPS = 1e-9
ORNEK_ADIMI = 0.05  # route / free-floor sampling step (m)
YAN_PAYI = 0.05  # probe distance beyond a wall face (m)
DELIK_PAYI = 1e-6  # a point this close to a roof hole counts as inside it
YONLER = frozendict({"D": (1.0, 0.0), "B": (-1.0, 0.0), "K": (0.0, 1.0), "G": (0.0, -1.0)})
GECIT_TURLERI = frozenset({"kapi", "gecit", "kemer"})
ZEMIN_KATLARI = frozenset({"dis", "zemin"})  # these two levels share the ground and their walls


# --- polygons -----------------------------------------------------------------


def kenarlar(cokgen):
    """Closed edge pairs of a polygon."""
    return pairwise([*cokgen, cokgen[0]])


def nokta_parcaya_mesafe(p, a, b):
    """Distance from point p to the segment a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    uz2 = dx * dx + dy * dy
    if uz2 == 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / uz2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def nokta_cokgende(p, cokgen):
    """Even-odd point in polygon; points on the boundary (an edge or a corner) count as inside."""
    icerde = False
    for a, b in kenarlar(cokgen):
        ex, ey = b[0] - a[0], b[1] - a[1]
        capraz = ex * (p[1] - a[1]) - ey * (p[0] - a[0])
        # Only a point within EPS of the edge's line can be on the edge: the exact test runs for those alone.
        if capraz * capraz <= EPS * EPS * (ex * ex + ey * ey) and nokta_parcaya_mesafe(p, a, b) <= EPS:
            return True
        if (a[1] > p[1]) != (b[1] > p[1]):
            xk = a[0] + (p[1] - a[1]) * ex / ey
            if p[0] < xk:
                icerde = not icerde
    return icerde


def cokgen_alani(cokgen):
    """Signed shoelace area."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in kenarlar(cokgen)) / 2.0


def aralik_cikar(bas, son, araliklar):
    """The parts of [bas, son] left after cutting the given intervals."""
    kalan = []
    imlec = bas
    for s0, s1 in sorted(araliklar):
        if s1 <= imlec:
            continue
        if s0 > imlec:
            kalan.append((imlec, min(s0, son)))
        imlec = max(imlec, s1)
        if imlec >= son:
            break
    if imlec < son:
        kalan.append((imlec, son))
    return [(x, y) for x, y in kalan if y - x > EPS]


def dikdortgen_a_b(a, b, genislik, uzatma=0.0):
    """Rectangle around the segment a-b, `genislik` wide, each end extended by `uzatma`."""
    uz = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / uz, (b[1] - a[1]) / uz
    nx, ny = -uy * genislik / 2, ux * genislik / 2
    bx, by = a[0] - ux * uzatma, a[1] - uy * uzatma
    cx, cy = b[0] + ux * uzatma, b[1] + uy * uzatma
    return [(bx + nx, by + ny), (cx + nx, cy + ny), (cx - nx, cy - ny), (bx - nx, by - ny)]


def kirp_yari_duzlem(cokgen, eksen, deger, buyuk):
    """Sutherland-Hodgman against one axis-aligned half-plane: the part of the polygon whose coordinate on `eksen` (0 = x, 1 = y)
    is >= `deger` (`buyuk`) or <= `deger`. Exact for convex polygons, a fair clip for concave ones."""
    if len(cokgen) < 3:
        return []
    isaret = 1.0 if buyuk else -1.0
    sonuc = []
    for p, q in kenarlar(cokgen):
        dp, dq = isaret * (p[eksen] - deger), isaret * (q[eksen] - deger)
        if dp >= 0:
            sonuc.append(tuple(p))
        if (dp >= 0) != (dq >= 0):
            t = dp / (dp - dq)
            sonuc.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return sonuc


# --- walls --------------------------------------------------------------------


def duvar_birim(duvar):
    """Wall start, unit direction, length and left normal."""
    a, b = duvar["a"], duvar["b"]
    uz = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / uz, (b[1] - a[1]) / uz
    return a, (ux, uy), uz, (-uy, ux)


def duvar_noktasi(duvar, s, yanal=0.0):
    """Point at distance `s` from the wall's `a` end along the centreline, `yanal` to its left."""
    a, u, _, n = duvar_birim(duvar)
    return (a[0] + u[0] * s + n[0] * yanal, a[1] + u[1] * s + n[1] * yanal)


def yuz_noktalari(duvar, merkez):
    """The two probe points 0.05 m beyond the wall faces at `merkez`: (minus side, plus side)."""
    uzaklik = duvar["kalinlik"] / 2 + YAN_PAYI
    return duvar_noktasi(duvar, merkez, -uzaklik), duvar_noktasi(duvar, merkez, uzaklik)


def duvar_govde_araliklari(duvar, araliklar):
    """Intervals along the centreline that the wall body occupies: the ends extended by half the thickness, `araliklar` cut."""
    yari = duvar["kalinlik"] / 2
    return aralik_cikar(-yari, math.dist(duvar["a"], duvar["b"]) + yari, araliklar)


def duvar_govdeleri(a, b, kalinlik, araliklar):
    """Wall body rectangles (ends extended by half the thickness) with the passage gaps cut."""
    duvar = {"a": a, "b": b, "kalinlik": kalinlik}
    return [
        dikdortgen_a_b(duvar_noktasi(duvar, s0), duvar_noktasi(duvar, s1), kalinlik)
        for s0, s1 in duvar_govde_araliklari(duvar, araliklar)
    ]


def sahnisin_ekseni(duvar):
    """Coordinate index (0 = x, 1 = y) the wall runs along."""
    return 0 if abs(duvar["b"][0] - duvar["a"][0]) >= abs(duvar["b"][1] - duvar["a"][1]) else 1


def payanda_konumu(duvar, x):
    """Distance from the wall's `a` end of the brace at coordinate `x` (along the wall's axis)."""
    eksen = sahnisin_ekseni(duvar)
    a, b = duvar["a"], duvar["b"]
    return (x - a[eksen]) / (b[eksen] - a[eksen]) * math.dist(a, b)


# --- roofs --------------------------------------------------------------------


def cati_uzaklik(dikdortgen, x, y):
    """d = min(x - x0, x1 - x, y - y0, y1 - y): distance to the nearest edge, negative outside (`-max(dx, dy)` at a corner)."""
    x0, y0, x1, y1 = dikdortgen
    return min(x - x0, x1 - x, y - y0, y1 - y)


def cati_alt_d(cati, d):
    """Roof underside z at signed edge distance d."""
    egimli = math.tan(math.radians(cati["egim"])) * d if cati["tur"] == "kirma" else 0.0
    return cati["oturma"] + egimli - cati["kalinlik"]


def cati_ust_d(cati, d):
    """Roof top surface z at signed edge distance d."""
    egimli = math.tan(math.radians(cati["egim"])) * d if cati["tur"] == "kirma" else 0.0
    return cati["oturma"] + egimli + cati["kaplama"]


def delikler(cati):
    """The roof's holes as (x0, y0, x1, y1) tuples."""
    return [tuple(r) for r in cati.get("delikler", [])]


def delikte_mi(cati, x, y, pay=DELIK_PAYI):
    """True when (x, y) lies in a hole of the roof (its boundary included)."""
    return any(x0 - pay <= x <= x1 + pay and y0 - pay <= y <= y1 + pay for x0, y0, x1, y1 in cati.get("delikler", ()))


def cati_alt(cati, x, y):
    """Roof underside z at (x, y); None where the roof is absent (a hole)."""
    if delikte_mi(cati, x, y):
        return None
    return cati_alt_d(cati, cati_uzaklik(cati["dikdortgen"], x, y))


def cati_ust(cati, x, y):
    """Roof top surface z at (x, y); None where the roof is absent (a hole)."""
    if delikte_mi(cati, x, y):
        return None
    return cati_ust_d(cati, cati_uzaklik(cati["dikdortgen"], x, y))


# --- stairs -------------------------------------------------------------------


def merdiven_olculeri(m):
    """Travel direction, left normal and run length of a stair."""
    d = YONLER[m["yon"]]
    return d, (-d[1], d[0]), (m["riht_sayisi"] - 1) * m["basamak"]


def merdiven_noktasi(m, kosu, yan=0.0):
    """Point `kosu` metres along the travel direction from the first riser midpoint and `yan` to its left."""
    d, n, _ = merdiven_olculeri(m)
    b = m["baslangic"]
    return (b[0] + d[0] * kosu + n[0] * yan, b[1] + d[1] * kosu + n[1] * yan)


def merdiven_cokgeni(m):
    """The run x width rectangle."""
    _, _, kosu = merdiven_olculeri(m)
    yari = m["genislik"] / 2
    return [merdiven_noktasi(m, 0.0, yari), merdiven_noktasi(m, kosu, yari), merdiven_noktasi(m, kosu, -yari), merdiven_noktasi(m, 0.0, -yari)]


def riht_cizgileri(m):
    """Per riser i (1..riht_sayisi): the riser line across the width as (left end, right end)."""
    yari = m["genislik"] / 2
    return [
        (merdiven_noktasi(m, (i - 1) * m["basamak"], yari), merdiven_noktasi(m, (i - 1) * m["basamak"], -yari))
        for i in range(1, m["riht_sayisi"] + 1)
    ]


def sahanlik_uzunlugu(m):
    return 1.50 if m["tur"] == "ana" else 1.20


def sahanlik_dikdortgeni(m, uc):
    """Free-floor rectangle before the first riser (uc='alt') or after the last (uc='ust'): c0, c1 along travel."""
    d, n, kosu = merdiven_olculeri(m)
    boy, yari = sahanlik_uzunlugu(m), m["genislik"] / 2
    c0 = merdiven_noktasi(m, -boy if uc == "alt" else kosu, -yari)
    c1 = (c0[0] + d[0] * boy, c0[1] + d[1] * boy)
    c2 = (c1[0] + n[0] * 2 * yari, c1[1] + n[1] * 2 * yari)
    c3 = (c0[0] + n[0] * 2 * yari, c0[1] + n[1] * 2 * yari)
    return [c0, c1, c2, c3]


def basamak_noktalari(m):
    """Per tread: (index, top z, sample points at front, middle and back edge across the width)."""
    yari = m["genislik"] / 2
    for i in range(1, m["riht_sayisi"]):
        noktalar = [
            merdiven_noktasi(m, kosu, yan)
            for kosu in ((i - 1) * m["basamak"], (i - 0.5) * m["basamak"], i * m["basamak"])
            for yan in (-yari, 0.0, yari)
        ]
        yield i, m["alt_kot"] + i * m["riht"], noktalar


# --- route sampling -----------------------------------------------------------


def ornek_mesafeleri(uzunluk, adim=ORNEK_ADIMI):
    """Distances along a segment at which it is sampled: every `adim` and the end; a lone point gives [0]."""
    if uzunluk < EPS:
        return [0.0]
    mesafeler = [k * adim for k in range(int(uzunluk / adim + EPS) + 1)]
    if uzunluk - mesafeler[-1] > EPS:
        mesafeler.append(uzunluk)
    else:
        mesafeler[-1] = uzunluk
    return mesafeler


# --- the index of a plan ------------------------------------------------------


class Dizin:
    """Indexes and lookups over a plan dict, shared by the checker and the drawings."""

    def __init__(self, plan):
        self.plan = plan

    @cached_property
    def mekan(self):
        return {m["id"]: m for m in self.plan["mekanlar"]}

    @cached_property
    def duvar(self):
        return {d["id"]: d for d in self.plan["duvarlar"]}

    @cached_property
    def merdiven(self):
        return {m["id"]: m for m in self.plan["merdivenler"]}

    @cached_property
    def cati(self):
        return {c["id"]: c for c in self.plan["catilar"]}

    @cached_property
    def kat_sirasi(self):
        """Stacked levels bottom to top; `dis` is never stacked."""
        katlar = [k for k in self.plan["katlar"] if k["id"] != "dis"]
        return [k["id"] for k in sorted(katlar, key=lambda k: k["sira"])]

    def ust_kat(self, kat):
        if kat not in self.kat_sirasi:
            return None
        sira = self.kat_sirasi.index(kat) + 1
        return self.kat_sirasi[sira] if sira < len(self.kat_sirasi) else None

    @cached_property
    def mekan_kat(self):
        sonuc = {}
        for m in self.plan["mekanlar"]:
            sonuc.setdefault(m["kat"], []).append(m)
        return sonuc

    @cached_property
    def mekan_kutulari(self):
        """Per level: (place, bounding box) pairs, a cheap first filter for point lookups."""
        sonuc = {}
        for kat, mekanlar in self.mekan_kat.items():
            sonuc[kat] = [
                (m, (min(p[0] for p in m["cokgen"]), min(p[1] for p in m["cokgen"]),
                     max(p[0] for p in m["cokgen"]), max(p[1] for p in m["cokgen"])))
                for m in mekanlar
            ]
        return sonuc

    @cached_property
    def derinlik(self):
        """Nesting depth through `icinde` (the inner place wins a point lookup)."""
        sonuc = {}
        for m in self.plan["mekanlar"]:
            sayi, simdiki, gorulen = 0, m, set()
            while simdiki.get("icinde") in self.mekan and simdiki["id"] not in gorulen:
                gorulen.add(simdiki["id"])
                simdiki = self.mekan[simdiki["icinde"]]
                sayi += 1
            sonuc[m["id"]] = sayi
        return sonuc

    def icinde_bagli_mi(self, a, b):
        """True when one place is (transitively) inside the other."""
        for bas, hedef in ((a, b), (b, a)):
            simdiki, gorulen = self.mekan.get(bas), set()
            while simdiki is not None and simdiki["id"] not in gorulen:
                if simdiki.get("icinde") == hedef:
                    return True
                gorulen.add(simdiki["id"])
                simdiki = self.mekan.get(simdiki.get("icinde"))
        return False

    # passages

    @cached_property
    def gecitler(self):
        return [a for a in self.plan["acikliklar"] if a["tur"] in GECIT_TURLERI]

    @cached_property
    def gecit_araliklari(self):
        """Per wall id: the gap intervals its passages cut, measured from the wall's `a` end."""
        sonuc = {}
        for g in self.gecitler:
            yari = g["genislik"] / 2
            sonuc.setdefault(g["duvar"], []).append((g["merkez"] - yari, g["merkez"] + yari))
        return sonuc

    def gecit_boslugu(self, g):
        """Gap rectangle (gap length x wall thickness) of a passage."""
        d = self.duvar[g["duvar"]]
        yari = g["genislik"] / 2
        return dikdortgen_a_b(duvar_noktasi(d, g["merkez"] - yari), duvar_noktasi(d, g["merkez"] + yari), d["kalinlik"])

    def govde_araliklari(self, duvar):
        """Body intervals of a wall with its passage gaps cut."""
        return duvar_govde_araliklari(duvar, self.gecit_araliklari.get(duvar["id"], []))

    # lookups

    def yerinde_mekan(self, x, y, kat):
        """Place at a point on a level; among several that contain it the one with `icinde` (the deepest) wins."""
        adaylar = [
            m for m, (x0, y0, x1, y1) in self.mekan_kutulari.get(kat, [])
            if x0 - EPS <= x <= x1 + EPS and y0 - EPS <= y <= y1 + EPS and nokta_cokgende((x, y), m["cokgen"])
        ]
        if not adaylar:
            return None
        return max(adaylar, key=lambda m: self.derinlik[m["id"]])

    def yuz_mekani(self, p, duvar_kati):
        """Place at a wall-face probe: the wall's own level first, then the other ground level."""
        siralama = [duvar_kati]
        if duvar_kati in ZEMIN_KATLARI:
            siralama.extend(sorted(ZEMIN_KATLARI - {duvar_kati}))
        for kat in siralama:
            m = self.yerinde_mekan(p[0], p[1], kat)
            if m is not None:
                return m
        return None

    def kanat_tarafi(self, duvar, aciklik):
        """Side of the wall (+1 = left of a->b, -1 = right) the door's leaves swing into, or None when `yon` is on neither face."""
        eksi, arti = yuz_noktalari(duvar, aciklik["merkez"])
        for isaret, nokta in ((1.0, arti), (-1.0, eksi)):
            yer = self.yuz_mekani(nokta, duvar["kat"])
            if yer is not None and yer["id"] == aciklik["kanat"]["yon"]:
                return isaret
        return None

    def tavan_degeri(self, mekan, x, y):
        """The ceiling z a place itself gives at (x, y): infinity for open sky or where its roof has a hole."""
        tavan = mekan["tavan"]
        if tavan is None:
            return math.inf
        if isinstance(tavan, str):
            alt = cati_alt(self.cati[tavan.removeprefix("cati:")], x, y)
            return math.inf if alt is None else alt
        return float(tavan)

    def bosluk_icinde(self, x, y, kat):
        return any(b["kat"] == kat and nokta_cokgende((x, y), b["cokgen"]) for b in self.plan["bosluklar"])

    def tavan_yuksekligi(self, x, y, kat):
        """Ceiling at (x, y) from level `kat`: a hole on the next level up opens it to that level's ceiling, recursively."""
        ust = self.ust_kat(kat)
        while ust is not None and self.bosluk_icinde(x, y, ust):
            kat, ust = ust, self.ust_kat(ust)
        mekan = self.yerinde_mekan(x, y, kat)
        return math.inf if mekan is None else self.tavan_degeri(mekan, x, y)

    @cached_property
    def kiris_cokgenleri(self):
        """(underside z, polygon, bounding box) per beam; the box rejects most points before the polygon test."""
        sonuc = []
        for k in self.plan["kirisler"]:
            cokgen = dikdortgen_a_b(k["a"], k["b"], k["genislik"])
            xler, yler = [n[0] for n in cokgen], [n[1] for n in cokgen]
            sonuc.append((k["alt"], cokgen, (min(xler) - EPS, min(yler) - EPS, max(xler) + EPS, max(yler) + EPS)))
        return sonuc

    def kiris_siniri(self, x, y, taban_z):
        """Lowest underside of a beam (any level) covering (x, y) that lies above `taban_z`."""
        return min(
            (
                alt
                for alt, cokgen, (x0, y0, x1, y1) in self.kiris_cokgenleri
                if alt > taban_z and x0 <= x <= x1 and y0 <= y <= y1 and nokta_cokgende((x, y), cokgen)
            ),
            default=math.inf,
        )

    def net_tavan(self, x, y, kat, taban_z):
        """Ceiling or beam underside above a floor or tread at `taban_z`."""
        return min(self.tavan_yuksekligi(x, y, kat), self.kiris_siniri(x, y, taban_z))
