"""Shared geometry and lookups for plan/denetle.py and plan/ciz.py (plan/SEMA.md, "Lookups the checker and the drawings share").

Neither tool keeps its own copy of anything in here: point in polygon, place at a point, roof underside and top,
ceiling lookup, wall bodies with passage gaps cut, points on a wall, stair geometry, route sampling and the door-swing side.
Standard library only.
"""

import math
from dataclasses import dataclass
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


# --- sight lines --------------------------------------------------------------

GORUS_ADIMI = 0.05  # sampling step along a ray inside a roof (m)
HEDEF_PAYI = 0.05  # the last stretch before a target that no occluder counts in (m)
KESISIM_PAYI = 1e-7  # an overlap shorter than this is only a touch (m)


def isin_dilimi(o, d, alt, ust, t_son):
    """Distance interval (t0, t1) that the ray `o + t d` (|d| = 1) spends inside the open box `alt`..`ust`, clipped to 0..`t_son`.

    Exact slab test; None when the overlap is no longer than KESISIM_PAYI, so a ray that only grazes a face or starts on one
    and leaves does not hit it.
    """
    t0, t1 = 0.0, t_son
    for oi, di, lo, hi in zip(o, d, alt, ust, strict=True):
        if abs(di) < EPS:
            if not lo < oi < hi:
                return None
            continue
        ta, tb = sorted(((lo - oi) / di, (hi - oi) / di))
        t0, t1 = max(t0, ta), min(t1, tb)
        if t1 - t0 <= KESISIM_PAYI:
            return None
    return t0, t1


def gorus_alaninda_mi(gorus, goz, hedef):
    """True when the target lies inside both fields of view of the level camera at `goz` that looks along bearing `yon`.

    Camera frame: forward is the compass bearing, right 90 degrees clockwise from it; the image plane sits at depth `forward`,
    so the target is inside when |right| <= forward * w / 2 / odak and |up| <= forward * sensor_yuksekligi / 2 / odak.
    """
    yon = math.radians(gorus["yon"])
    vx, vy, vz = hedef[0] - goz[0], hedef[1] - goz[1], hedef[2] - goz[2]
    ileri = vx * math.sin(yon) + vy * math.cos(yon)
    if ileri <= EPS:
        return False
    sag = vx * math.cos(yon) - vy * math.sin(yon)
    yukseklik = gorus["sensor_yuksekligi"]
    genislik = yukseklik * gorus["en_boy"][0] / gorus["en_boy"][1]
    sinir = ileri / 2 / gorus["odak"]
    return abs(sag) <= genislik * sinir + EPS and abs(vz) <= yukseklik * sinir + EPS


@dataclass(slots=True, frozen=True)
class DuvarEngeli:
    """A wall as a sight-line occluder: its frame (origin, along, across, half thickness), the local boxes (s0, s1, z0, z1)
    tiling its body with every opening cut over its sill-head range, and the world box that holds them."""

    etiket: str
    baslangic: tuple
    boyuna: tuple
    enine: tuple
    yari: float
    kutular: list
    alt: tuple
    ust: tuple


@dataclass(slots=True, frozen=True)
class CatiEngeli:
    """A roof as a sight-line occluder: the roof and the world box of its footprint grown by `sacak`, over the solid's height range."""

    etiket: str
    cati: dict
    alt: tuple
    ust: tuple


@dataclass(slots=True, frozen=True)
class EsyaEngeli:
    """A furniture box: counter-clockwise polygon between floor z and top z."""

    etiket: str
    cokgen: list
    z0: float
    z1: float


@dataclass(slots=True, frozen=True)
class ZeminEngeli:
    """Ground: solid below `kot` inside the polygon."""

    etiket: str
    cokgen: list
    kot: float


class GorusEngelleri:
    """The occluders of a plan for sight lines (plan/SEMA.md, "Sight lines"), indexed for fast segment tests."""

    def __init__(self, dizin):
        plan = dizin.plan
        duvar_acikliklari = {}
        for a in plan["acikliklar"]:
            duvar_acikliklari.setdefault(a["duvar"], []).append(a)
        self.duvarlar = [self._duvar(d, duvar_acikliklari.get(d["id"], [])) for d in plan["duvarlar"]]
        self.catilar = [self._cati(c) for c in plan["catilar"]]
        self.esyalar = [self._esya(dizin, e) for e in plan.get("esyalar", [])]
        self.zeminler = [
            ZeminEngeli(f"zemin {m['id']}", m["cokgen"], m["doseme"]) for m in dizin.mekan_kat.get("dis", [])
        ] + [ZeminEngeli(f"arazi {p['id']}", p["cokgen"], p["kot"]) for p in plan.get("arazi", [])]

    @staticmethod
    def _duvar(duvar, acikliklar):
        """The wall body (ends extended by half the thickness) as boxes with every opening cut over its sill-head range."""
        a, u, uz, n = duvar_birim(duvar)
        yari = duvar["kalinlik"] / 2
        kesikler = [
            (max(g["merkez"] - g["genislik"] / 2, -yari), min(g["merkez"] + g["genislik"] / 2, uz + yari),
             g["esik"], g["esik"] + g["yukseklik"])
            for g in acikliklar
        ]
        kirilimlar = sorted({-yari, uz + yari, *(*kesik[:2] for kesik in kesikler)})
        kutular = []
        for s0, s1 in pairwise(kirilimlar):
            if s1 - s0 <= EPS:
                continue
            orta = (s0 + s1) / 2
            kesik_z = [(z0, z1) for c0, c1, z0, z1 in kesikler if c0 <= orta <= c1]
            kutular.extend((s0, s1, z0, z1) for z0, z1 in aralik_cikar(duvar["alt"], duvar["ust"], kesik_z))
        koseler = dikdortgen_a_b(duvar["a"], duvar["b"], duvar["kalinlik"], yari)
        alt = (min(p[0] for p in koseler), min(p[1] for p in koseler), duvar["alt"])
        ust = (max(p[0] for p in koseler), max(p[1] for p in koseler), duvar["ust"])
        return DuvarEngeli(f"duvar {duvar['id']}", a, u, n, yari, kutular, alt, ust)

    @staticmethod
    def _cati(cati):
        """The box holds the roof grown by its eaves (`sacak`, flat roofs too), over the full height range of the solid."""
        x0, y0, x1, y1 = cati["dikdortgen"]
        sacak = cati.get("sacak", 0.0)
        uclar = (-sacak, min(x1 - x0, y1 - y0) / 2)  # the roof formulas are linear in d: the extremes sit at its ends
        alt = min(cati_alt_d(cati, d) for d in uclar)
        ust = max(cati_ust_d(cati, d) for d in uclar)
        return CatiEngeli(f"çatı {cati['id']}", cati, (x0 - sacak, y0 - sacak, alt), (x1 + sacak, y1 + sacak, ust))

    @staticmethod
    def _esya(dizin, esya):
        cokgen = esya["cokgen"] if cokgen_alani(esya["cokgen"]) > 0 else esya["cokgen"][::-1]
        doseme = dizin.mekan[esya["mekan"]]["doseme"]
        return EsyaEngeli(f"eşya {esya['id']}", cokgen, doseme, doseme + esya["yukseklik"])

    # tests: each returns the distance along the ray at which the occluder is first met, or None

    @staticmethod
    def _duvar_ilk(duvar, o, d, t_son):
        if isin_dilimi(o, d, duvar.alt, duvar.ust, t_son) is None:
            return None
        a, u, n, yari = duvar.baslangic, duvar.boyuna, duvar.enine, duvar.yari
        ox, oy = o[0] - a[0], o[1] - a[1]
        yerel_o = (ox * u[0] + oy * u[1], ox * n[0] + oy * n[1], o[2])
        yerel_d = (d[0] * u[0] + d[1] * u[1], d[0] * n[0] + d[1] * n[1], d[2])
        ilk = None
        for s0, s1, z0, z1 in duvar.kutular:
            dilim = isin_dilimi(yerel_o, yerel_d, (s0, -yari, z0), (s1, yari, z1), t_son)
            if dilim is not None and (ilk is None or dilim[0] < ilk):
                ilk = dilim[0]
        return ilk

    @staticmethod
    def _cati_ilk(engel, o, d, t_son):
        cati = engel.cati
        dilim = isin_dilimi(o, d, engel.alt, engel.ust, t_son)
        if dilim is None:
            return None
        t0, t1 = dilim
        adet = math.ceil((t1 - t0) / GORUS_ADIMI)
        for k in range(adet):
            t = t0 + (k + 0.5) * (t1 - t0) / adet
            x, y, z = o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t
            if delikte_mi(cati, x, y):
                continue
            uzaklik = cati_uzaklik(cati["dikdortgen"], x, y)
            if cati_alt_d(cati, uzaklik) <= z <= cati_ust_d(cati, uzaklik):
                return t
        return None

    @staticmethod
    def _esya_ilk(esya, o, d, t_son):
        dilim = isin_dilimi((o[2],), (d[2],), (esya.z0,), (esya.z1,), t_son)
        if dilim is None:
            return None
        t0, t1 = dilim
        for p, q in kenarlar(esya.cokgen):
            ex, ey = q[0] - p[0], q[1] - p[1]
            sabit = ex * (o[1] - p[1]) - ey * (o[0] - p[0])  # cross(edge, o - p) >= 0 on the inner side
            egim = ex * d[1] - ey * d[0]
            if abs(egim) < EPS:
                if sabit <= 0:
                    return None
                continue
            t = -sabit / egim
            if egim > 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t1 - t0 <= KESISIM_PAYI:
                return None
        return t0

    @staticmethod
    def _zemin_ilk(zemin, o, d, t_son):
        """First distance at which the ray is below `kot` inside the polygon: the box test clips to the part below `kot`
        within the polygon's bounding box, the crossings with the polygon edges split that into inside and outside stretches."""
        cokgen = zemin.cokgen
        xler, yler = [p[0] for p in cokgen], [p[1] for p in cokgen]
        dilim = isin_dilimi(o, d, (min(xler), min(yler), -math.inf), (max(xler), max(yler), zemin.kot), t_son)
        if dilim is None:
            return None
        t0, t1 = dilim
        kirilimlar = {t0, t1}
        for p, q in kenarlar(cokgen):
            ex, ey = q[0] - p[0], q[1] - p[1]
            payda = d[0] * ey - d[1] * ex
            if abs(payda) < EPS:
                continue
            t = ((p[0] - o[0]) * ey - (p[1] - o[1]) * ex) / payda
            s = ((p[0] - o[0]) * d[1] - (p[1] - o[1]) * d[0]) / payda
            if t0 < t < t1 and -EPS <= s <= 1 + EPS:
                kirilimlar.add(t)
        for ta, tb in pairwise(sorted(kirilimlar)):
            orta = (ta + tb) / 2
            if tb - ta > KESISIM_PAYI and nokta_cokgende((o[0] + d[0] * orta, o[1] + d[1] * orta), cokgen):
                return ta
        return None

    def ilk_engel(self, o, hedef):
        """(distance, label) of the nearest occluder on the segment `o` to `hedef`, ignoring the last HEDEF_PAYI m; None when it is clear."""
        uzunluk = math.dist(o, hedef)
        t_son = uzunluk - HEDEF_PAYI
        if t_son <= KESISIM_PAYI:
            return None
        d = tuple((h - c) / uzunluk for h, c in zip(hedef, o, strict=True))
        bulunan = []
        for ilk, liste in ((self._duvar_ilk, self.duvarlar), (self._cati_ilk, self.catilar), (self._esya_ilk, self.esyalar),
                             (self._zemin_ilk, self.zeminler)):
            for oge in liste:
                t = ilk(oge, o, d, t_son)
                if t is not None:
                    bulunan.append((t, oge.etiket))
        return min(bulunan, default=None)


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
    def aciklik(self):
        return {a["id"]: a for a in self.plan["acikliklar"]}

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

    # sight lines

    @cached_property
    def gorus_engelleri(self):
        return GorusEngelleri(self)

    def gorus_yuz_isareti(self, duvar, aciklik, mekan):
        """Side of the wall (+1 = left of a->b, -1 = right) whose face looks into place `mekan`, or None when neither does."""
        eksi, arti = yuz_noktalari(duvar, aciklik["merkez"])
        for isaret, nokta in ((1.0, arti), (-1.0, eksi)):
            yer = self.yuz_mekani(nokta, duvar["kat"])
            if yer is not None and yer["id"] == mekan:
                return isaret
        return None

    def gorus_gozleri(self, gorus):
        """The `ornek` eye points of a sight line: spread evenly along the gap less `kenar_payi` at each jamb (in order from the
        wall's `a` end), on the face of the wall that looks into `mekan`, at `esik + goz`."""
        aciklik = self.aciklik[gorus["aciklik"]]
        duvar = self.duvar[aciklik["duvar"]]
        isaret = self.gorus_yuz_isareti(duvar, aciklik, gorus["mekan"]) or 1.0
        yari = aciklik["genislik"] / 2 - gorus["kenar_payi"]
        adet = gorus["ornek"]
        konumlar = [aciklik["merkez"]] if adet == 1 else [aciklik["merkez"] - yari + 2 * yari * k / (adet - 1) for k in range(adet)]
        z = aciklik["esik"] + gorus["goz"]
        return [(*duvar_noktasi(duvar, s, isaret * duvar["kalinlik"] / 2), z) for s in konumlar]

    def gorus_engeli(self, goz, hedef):
        """Label of the nearest occluder between an eye and a target (the last HEDEF_PAYI m excepted); None when clear."""
        engel = self.gorus_engelleri.ilk_engel(goz, hedef)
        return None if engel is None else engel[1]
