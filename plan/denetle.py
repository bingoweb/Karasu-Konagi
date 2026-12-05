"""Plan checker for plan/konak.json (K5). The schema and the rule table live in plan/SEMA.md.

Usage: uv run --no-project --python 3.15 python plan/denetle.py [plan path] [--hikaye path]
One line per breach ("KOD: message"), then "Plan denetimi: N kural, M ihlal."; exit 1 on any breach.
"""

import argparse
import json
import math
import re
import sys
from collections import Counter, deque
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations, pairwise
from pathlib import Path

from geometri import (
    EPS,
    GECIT_TURLERI,
    ORNEK_ADIMI,
    YONLER,
    ZEMIN_KATLARI,
    Dizin,
    basamak_noktalari,
    cokgen_alani,
    duvar_birim,
    duvar_govdeleri,
    duvar_noktasi,
    gorus_alaninda_mi,
    kenarlar,
    kirp_yari_duzlem,
    merdiven_cokgeni,
    nokta_cokgende,
    nokta_parcaya_mesafe,
    ornek_mesafeleri,
    payanda_konumu,
    riht_cizgileri,
    sahanlik_dikdortgeni,
    sahanlik_uzunlugu,
    sahnisin_ekseni,
    yuz_noktalari,
)

ENGEL_MESAFESI = 0.45  # clearance between a route sample and an obstacle (m)
KANAT_DILIM = 16  # arc segments of a door swing
KANAT_KUCULTME = 0.01
TASIYICI_ADIMI = 0.10
TASIYICI_PAYI = 0.05
KOT_TOLERANSI = 0.005
OLCU_TOLERANSI = 0.005  # sahnisin cikma / genislik against the polygon (m)
ALAN_TOLERANSI = 1e-9  # smaller areas are no area (m²)
ACIKLIK_TURLERI = frozenset({"kapi", "gecit", "kemer", "pencere", "mazgal", "acik"})
DUVAR_TURLERI = frozenset({"tas", "kerpic", "bolme", "ahsap", "avlu", "istinat"})
ARAZI_TURLERI = frozenset({"gol", "yol", "yamac", "seki"})
KEPENK_DURUMLARI = frozenset({"acik", "sarkik", "kapali", "civili"})


# --- checker-only geometry helpers --------------------------------------------------------


def nokta_dis_bukey_mesafe(p, cokgen):
    """Distance from p to a convex polygon, 0 when p lies inside or on it."""
    if nokta_cokgende(p, cokgen):
        return 0.0
    return min(nokta_parcaya_mesafe(p, a, b) for a, b in kenarlar(cokgen))


def disbukey_mi(cokgen):
    isaretler = set()
    kose_sayisi = len(cokgen)
    for i in range(kose_sayisi):
        a, b, c = cokgen[i], cokgen[(i + 1) % kose_sayisi], cokgen[(i + 2) % kose_sayisi]
        capraz = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(capraz) > 1e-12:
            isaretler.add(capraz > 0)
    return len(isaretler) <= 1


def _izdusum(cokgen, nx, ny):
    degerler = [x * nx + y * ny for x, y in cokgen]
    return min(degerler), max(degerler)


def ust_uste_mi(p, q, tolerans=EPS):
    """Convex SAT: True when the interiors overlap by more than `tolerans` metres."""
    for cokgen in (p, q):
        for a, b in kenarlar(cokgen):
            ex, ey = b[0] - a[0], b[1] - a[1]
            uz = math.hypot(ex, ey)
            if uz == 0.0:
                continue
            nx, ny = -ey / uz, ex / uz
            p_alt, p_ust = _izdusum(p, nx, ny)
            q_alt, q_ust = _izdusum(q, nx, ny)
            if min(p_ust, q_ust) - max(p_alt, q_alt) <= tolerans:
                return False
    return True


def kesisim(p, q, r, s):
    """Fractions (t, u) with p + t(q-p) = r + u(s-r) when the two segments meet, else None."""
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = s[0] - r[0], s[1] - r[1]
    payda = rx * sy - ry * sx
    if abs(payda) < 1e-12:
        return None
    qpx, qpy = r[0] - p[0], r[1] - p[1]
    t = (qpx * sy - qpy * sx) / payda
    u = (qpx * ry - qpy * rx) / payda
    if -EPS <= t <= 1 + EPS and -EPS <= u <= 1 + EPS:
        return t, u
    return None


def ceyrek_disk(mente, u, m, yaricap, parca=KANAT_DILIM):
    """Quarter disc fan: hinge point, then arc points from direction u to direction m."""
    yay = []
    for k in range(parca + 1):
        aci = math.pi / 2 * k / parca
        yay.append((
            mente[0] + yaricap * (math.cos(aci) * u[0] + math.sin(aci) * m[0]),
            mente[1] + yaricap * (math.cos(aci) * u[1] + math.sin(aci) * m[1]),
        ))
    return [tuple(mente), *yay]


def kucult(cokgen, mesafe):
    """Shrink a convex polygon inward by `mesafe` (every edge moved in)."""
    kose = list(cokgen)
    if cokgen_alani(kose) < 0:
        kose.reverse()
    sonuc = list(kose)
    for a, b in kenarlar(kose):
        ex, ey = b[0] - a[0], b[1] - a[1]
        uz = math.hypot(ex, ey)
        if uz == 0.0 or not sonuc:
            continue
        nx, ny = -ey / uz, ex / uz  # inward for counter-clockwise polygons
        yeni = []
        for p, q in kenarlar(sonuc):
            dp = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny - mesafe
            dq = (q[0] - a[0]) * nx + (q[1] - a[1]) * ny - mesafe
            if dp >= 0:
                yeni.append(p)
            if (dp >= 0) != (dq >= 0):
                t = dp / (dp - dq)
                yeni.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        sonuc = yeni
    return sonuc


def dikdortgen_cikar(cokgen, kutu):
    """A convex polygon minus an axis-aligned box (x0, y0, x1, y1): up to four convex pieces with positive area."""
    x0, y0, x1, y1 = kutu
    orta = kirp_yari_duzlem(kirp_yari_duzlem(cokgen, 0, x0, True), 0, x1, False)
    parcalar = [
        kirp_yari_duzlem(cokgen, 0, x0, False),
        kirp_yari_duzlem(cokgen, 0, x1, True),
        kirp_yari_duzlem(orta, 1, y0, False),
        kirp_yari_duzlem(orta, 1, y1, True),
    ]
    return [p for p in parcalar if len(p) >= 3 and abs(cokgen_alani(p)) > ALAN_TOLERANSI]


def altinda_mi(p, a, b, yari, pay=TASIYICI_PAYI):
    """True when p lies within `yari + pay` of the centreline a-b and within its extent plus `yari`."""
    uz = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / uz, (b[1] - a[1]) / uz
    s = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
    dik = abs((p[0] - a[0]) * uy - (p[1] - a[1]) * ux)
    return dik <= yari + pay + EPS and -yari - EPS <= s <= uz + yari + EPS


def dikdortgen_ornekleri(dikdortgen, adim=ORNEK_ADIMI):
    """A grid of points over a rectangle given as c0, c1, c2, c3 (c0-c1 and c0-c3 are its sides)."""
    c0, c1, _, c3 = dikdortgen
    n = max(1, math.ceil(math.dist(c0, c1) / adim))
    m = max(1, math.ceil(math.dist(c0, c3) / adim))
    return [
        (
            c0[0] + (c1[0] - c0[0]) * i / n + (c3[0] - c0[0]) * j / m,
            c0[1] + (c1[1] - c0[1]) * i / n + (c3[1] - c0[1]) * j / m,
        )
        for i in range(n + 1)
        for j in range(m + 1)
    ]


def kosu_kutusu(m):
    """Axis-aligned bounding box (x0, y0, x1, y1) of a stair's run rectangle (the four directions keep it axis-aligned)."""
    koseler = merdiven_cokgeni(m)
    xs, ys = [p[0] for p in koseler], [p[1] for p in koseler]
    return min(xs), min(ys), max(xs), max(ys)


# --- obstacles -------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Engel:
    tur: str  # duvar, direk, esya, bosluk, merdiven
    id: str
    cokgen: tuple
    kutu: tuple


def engel_yap(tur, kimlik, cokgen):
    xs, ys = [p[0] for p in cokgen], [p[1] for p in cokgen]
    return Engel(tur, kimlik, tuple(tuple(p) for p in cokgen), (min(xs), min(ys), max(xs), max(ys)))


def yakin_engeller(p, engel_listesi, sinir):
    """Obstacles closer than `sinir` to point p, as (distance, obstacle)."""
    sonuc = []
    for engel in engel_listesi:
        x0, y0, x1, y1 = engel.kutu
        if p[0] < x0 - sinir or p[0] > x1 + sinir or p[1] < y0 - sinir or p[1] > y1 + sinir:
            continue
        mesafe = nokta_dis_bukey_mesafe(p, engel.cokgen)
        if mesafe < sinir:
            sonuc.append((mesafe, engel))
    return sonuc


# --- context: the shared index plus the checker's own caches -------------------


class Baglam(Dizin):
    def __init__(self, plan, hikaye_yolu):
        super().__init__(plan)
        self.hikaye_yolu = Path(hikaye_yolu)
        self._engeller = {}
        self._engel_listeleri = {}
        self._rotalar = {}

    @cached_property
    def gecit_bosluklari(self):
        """Per place: (passage, gap rectangle) of the passages that have that place as one of their two places."""
        sonuc = {}
        for g in self.gecitler:
            bosluk = self.gecit_boslugu(g)
            for kimlik in set(g["mekanlar"]):
                sonuc.setdefault(kimlik, []).append((g, bosluk))
        return sonuc

    @cached_property
    def komsular(self):
        """Place graph: passages, stairs and `icinde` links."""
        sonuc = {m["id"]: set() for m in self.plan["mekanlar"]}

        def bagla(a, b):
            if a != b:
                sonuc[a].add(b)
                sonuc[b].add(a)

        for g in self.gecitler:
            bagla(*g["mekanlar"])
        for m in self.plan["merdivenler"]:
            bagla(m["alt_mekan"], m["ust_mekan"])
        for m in self.plan["mekanlar"]:
            if m.get("icinde"):
                bagla(m["id"], m["icinde"])
        return sonuc

    @cached_property
    def duvar_engelleri(self):
        return {
            d["id"]: [
                engel_yap("duvar", d["id"], p)
                for p in duvar_govdeleri(d["a"], d["b"], d["kalinlik"], self.gecit_araliklari.get(d["id"], []))
            ]
            for d in self.plan["duvarlar"]
        }

    @cached_property
    def merdiven_bosluklari(self):
        """Per stair: ids of the holes that overlap its footprint (its own stairwell)."""
        return {
            m["id"]: {b["id"] for b in self.plan["bosluklar"] if ust_uste_mi(merdiven_cokgeni(m), b["cokgen"])}
            for m in self.plan["merdivenler"]
        }


def duvar_katlari(kat):
    return ZEMIN_KATLARI if kat in ZEMIN_KATLARI else frozenset({kat})


def merdiven_engel_katlari(ctx, m):
    """Levels on which a stair's footprint is an obstacle: its lower place's level, and both ground levels when an end is on `dis`."""
    alt, ust = ctx.mekan[m["alt_mekan"]]["kat"], ctx.mekan[m["ust_mekan"]]["kat"]
    katlar = {alt}
    if "dis" in (alt, ust):
        katlar |= ZEMIN_KATLARI
    return katlar


def engeller(ctx, kat):
    """Obstacles of a level. `dis` and `zemin` share the ground, so both include the walls of both."""
    if kat in ctx._engeller:
        return ctx._engeller[kat]
    plan, liste = ctx.plan, []
    katlar = duvar_katlari(kat)
    for d in plan["duvarlar"]:
        if d["kat"] in katlar:
            liste.extend(ctx.duvar_engelleri[d["id"]])
    for d in plan["direkler"]:
        if d["kat"] == kat:
            x, y, yari = d["merkez"][0], d["merkez"][1], d["boyut"] / 2
            liste.append(engel_yap("direk", d["id"], [(x - yari, y - yari), (x + yari, y - yari), (x + yari, y + yari), (x - yari, y + yari)]))
    liste.extend(engel_yap("esya", e["id"], e["cokgen"]) for e in plan["esyalar"] if ctx.mekan[e["mekan"]]["kat"] == kat)
    liste.extend(engel_yap("bosluk", b["id"], b["cokgen"]) for b in plan["bosluklar"] if b["kat"] == kat)
    liste.extend(
        engel_yap("merdiven", m["id"], merdiven_cokgeni(m))
        for m in plan["merdivenler"] if kat in merdiven_engel_katlari(ctx, m)
    )
    ctx._engeller[kat] = liste
    return liste


def engeller_birlesik(ctx, katlar):
    """Obstacles of several levels without duplicates."""
    gorulen, sonuc = set(), []
    for kat in sorted(katlar):
        for engel in engeller(ctx, kat):
            if id(engel) not in gorulen:
                gorulen.add(id(engel))
                sonuc.append(engel)
    return sonuc


def engel_listesi(ctx, katlar, merdivenler=frozenset()):
    """Obstacles of the levels for a route or landing that uses `merdivenler`.

    Such a stair's own footprint is no obstacle, and its own holes are obstacles only outside its run rectangle.
    """
    anahtar = (frozenset(katlar), frozenset(merdivenler))
    if anahtar in ctx._engel_listeleri:
        return ctx._engel_listeleri[anahtar]
    sonuc = []
    for engel in engeller_birlesik(ctx, katlar):
        kullanilan = [k for k in sorted(merdivenler) if engel.tur == "bosluk" and engel.id in ctx.merdiven_bosluklari[k]]
        if engel.tur == "merdiven" and engel.id in merdivenler:
            continue
        if not kullanilan:
            sonuc.append(engel)
            continue
        parcalar = [engel.cokgen]
        for k in kullanilan:
            kutu = kosu_kutusu(ctx.merdiven[k])
            parcalar = [*dikdortgen_cikar(p, kutu) for p in parcalar]
        sonuc.extend(engel_yap("bosluk", engel.id, p) for p in parcalar)
    ctx._engel_listeleri[anahtar] = sonuc
    return sonuc


# --- routes ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Parca:
    """A route segment (or a lone point as a degenerate segment) with its samples."""

    bas_m: str
    son_m: str
    bas: tuple
    son: tuple
    haric: frozenset  # stair ids whose footprint and holes do not block this segment
    ornekler: tuple  # (x, y, place id)
    gecit_yok: bool  # two unlinked places with no crossing of a joining passage


def _parca_yap(ctx, noktalar, i, j):
    """Segment between point items i and j (j may equal i); stair neighbours are exempt."""
    a, b = noktalar[i], noktalar[j]
    komsu = [k for k in (i - 1, j + 1) if 0 <= k < len(noktalar) and "merdiven" in noktalar[k]]
    haric = frozenset(noktalar[k]["merdiven"] for k in komsu)
    p, q = tuple(a["p"]), tuple(b["p"])
    uzunluk = math.dist(p, q)
    gecit_yok, kesen = False, None
    if a["m"] != b["m"] and not ctx.icinde_bagli_mi(a["m"], b["m"]):
        for g in ctx.gecitler:
            if set(g["mekanlar"]) != {a["m"], b["m"]}:
                continue
            duvar, yari = ctx.duvar[g["duvar"]], g["genislik"] / 2
            sonuc = kesisim(p, q, duvar_noktasi(duvar, g["merkez"] - yari), duvar_noktasi(duvar, g["merkez"] + yari))
            if sonuc is not None and (kesen is None or sonuc[0] < kesen):
                kesen = sonuc[0]
        gecit_yok = kesen is None
    ornekler = []
    kat = ctx.mekan[a["m"]]["kat"]
    for mesafe in ornek_mesafeleri(uzunluk):
        t = mesafe / uzunluk if uzunluk >= EPS else 0.0
        x, y = (q[0], q[1]) if uzunluk >= EPS and mesafe == uzunluk else (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        if a["m"] == b["m"]:
            yer = a["m"]
        elif kesen is not None:
            yer = a["m"] if t <= kesen else b["m"]
        else:
            bulunan = ctx.yerinde_mekan(x, y, kat)
            yer = bulunan["id"] if bulunan and bulunan["id"] in (a["m"], b["m"]) else (a["m"] if t <= 0.5 else b["m"])
        ornekler.append((x, y, yer))
    return Parca(a["m"], b["m"], p, q, haric, tuple(ornekler), gecit_yok)


def rota_parcalari(ctx, rota):
    if rota["id"] in ctx._rotalar:
        return ctx._rotalar[rota["id"]]
    noktalar, parcalar = rota["noktalar"], []
    for i, oge in enumerate(noktalar):
        if "m" not in oge:
            continue
        sonraki_nokta = i + 1 < len(noktalar) and "m" in noktalar[i + 1]
        onceki_nokta = i > 0 and "m" in noktalar[i - 1]
        if sonraki_nokta:
            parcalar.append(_parca_yap(ctx, noktalar, i, i + 1))
        elif not onceki_nokta:
            parcalar.append(_parca_yap(ctx, noktalar, i, i))
    ctx._rotalar[rota["id"]] = parcalar
    return parcalar


def rota_net_bosluk(ctx, rota):
    """Smallest floor-to-ceiling/beam height over a route's samples, with its place and point."""
    en_az = (math.inf, None, None)
    for parca in rota_parcalari(ctx, rota):
        for x, y, yer in parca.ornekler:
            mekan = ctx.mekan[yer]
            net = ctx.net_tavan(x, y, mekan["kat"], mekan["doseme"]) - mekan["doseme"]
            if net < en_az[0]:
                en_az = (net, yer, (x, y))
    return en_az


def merdiven_net_bosluk(ctx, m):
    """Smallest head clearance over a stair's treads: (clearance, tread index)."""
    kat = ctx.mekan[m["alt_mekan"]]["kat"]
    en_az = (math.inf, 0)
    for i, z, noktalar in basamak_noktalari(m):
        for x, y in noktalar:
            net = ctx.net_tavan(x, y, kat, z) - z
            if net < en_az[0]:
                en_az = (net, i)
    return en_az


# --- rule: SEMA (structure, references, ids, polygons, stairs) ---------------


def sayi_mi(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def nokta_mi(v):
    return isinstance(v, list | tuple) and len(v) == 2 and all(sayi_mi(c) for c in v)


def dik_mi(v):
    return isinstance(v, list | tuple) and len(v) == 4 and all(sayi_mi(c) for c in v)


TIPLER = frozendict({
    "s": lambda v: isinstance(v, str),
    "n": sayi_mi,
    "i": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "b": lambda v: isinstance(v, bool),
    "p": nokta_mi,
    "poly": lambda v: isinstance(v, list | tuple) and all(nokta_mi(p) for p in v),
    "dik": dik_mi,
    "dikler": lambda v: isinstance(v, list | tuple) and all(dik_mi(r) for r in v),
    "l": lambda v: isinstance(v, list),
    "o": lambda v: isinstance(v, dict),
    "p3": lambda v: isinstance(v, list | tuple) and len(v) == 3 and all(sayi_mi(c) for c in v),
    "tavan": lambda v: v is None or sayi_mi(v) or isinstance(v, str),
    "mek2": lambda v: isinstance(v, list) and len(v) == 2 and all(x is None or isinstance(x, str) for x in v),
    "a": lambda v: True,
})

UST_ANAHTARLAR = frozendict({
    "surum": "i", "katlar": "l", "mekanlar": "l", "duvarlar": "l", "acikliklar": "l", "merdivenler": "l",
    "bosluklar": "l", "kirisler": "l", "direkler": "l", "dolgular": "l", "catilar": "l", "sahnisin": "o",
    "esyalar": "l", "su": "o", "rotalar": "l", "olaylar": "l", "ipuclari": "l", "gorusler": "l", "kesitler": "l", "notlar": "l",
})

# list name -> (required keys, optional keys)
ISTEGE_BAGLI_UST_ANAHTARLAR = frozendict({"arazi": "l"})  # validated only when present

LISTE_SEMALARI = frozendict({
    "katlar": ({"id": "s", "ad": "s", "sira": "n"}, {}),
    "mekanlar": ({"id": "s", "ad": "s", "kat": "s", "doseme": "n", "tavan": "tavan", "ic": "b", "cokgen": "poly"}, {"icinde": "s"}),
    "duvarlar": ({"id": "s", "kat": "s", "a": "p", "b": "p", "kalinlik": "n", "alt": "n", "ust": "n", "tur": "s"}, {}),
    "acikliklar": (
        {"id": "s", "tur": "s", "duvar": "s", "merkez": "n", "genislik": "n", "yukseklik": "n", "esik": "n", "mekanlar": "mek2"},
        {"kanat": "o", "kepenk": "s"},
    ),
    "merdivenler": (
        {"id": "s", "ad": "s", "tur": "s", "alt_mekan": "s", "ust_mekan": "s", "baslangic": "p", "yon": "s", "genislik": "n",
         "riht_sayisi": "i", "riht": "n", "basamak": "n", "alt_kot": "n", "ust_kot": "n", "tavan_yolu": "b"},
        {},
    ),
    "bosluklar": ({"id": "s", "kat": "s", "cokgen": "poly"}, {}),
    "kirisler": ({"id": "s", "kat": "s", "a": "p", "b": "p", "genislik": "n", "alt": "n"}, {}),
    "direkler": ({"id": "s", "kat": "s", "merkez": "p", "boyut": "n"}, {}),
    "dolgular": ({"id": "s", "kat": "s", "cokgen": "poly"}, {}),
    "catilar": (
        {"id": "s", "tur": "s", "dikdortgen": "dik", "oturma": "n", "kalinlik": "n", "kaplama": "n"},
        {"egim": "n", "sacak": "n", "tarih": "a", "delikler": "dikler"},
    ),
    "esyalar": ({"id": "s", "mekan": "s", "ad": "s", "cokgen": "poly", "yukseklik": "n"}, {}),
    "rotalar": ({"id": "s", "ad": "s", "tavan_yolu": "b", "noktalar": "l"}, {}),
    "olaylar": ({"id": "s", "mekan": "s", "nokta": "p"}, {}),
    "ipuclari": ({"id": "s", "mekan": "s", "nokta": "p"}, {}),
    "kesitler": ({"id": "s", "ad": "s", "a": "p", "b": "p"}, {}),
    "gorusler": (
        {"id": "s", "ad": "s", "aciklik": "s", "mekan": "s", "goz": "n", "yon": "n", "odak": "n", "sensor_yuksekligi": "n",
         "en_boy": "p", "ornek": "i", "kenar_payi": "n", "hedefler": "l"},
        {},
    ),
    "arazi": ({"id": "s", "ad": "s", "tur": "s", "cokgen": "poly", "kot": "n"}, {}),
})

NESNE_SEMALARI = frozendict({
    "sahnisin": {"mekan": "s", "cokgen": "poly", "duvar": "s", "payandalar": "l", "cikma": "n", "genislik": "n"},
    "su": {"seviyeler": "o", "yurunebilir_derinlik": "n", "erisim": "o"},
})

KONVEKS_LISTELER = ("esyalar", "bosluklar", "dolgular")


def etiket(liste, oge, sira):
    kimlik = oge.get("id") if isinstance(oge, dict) else None
    return f"{liste} {kimlik}" if isinstance(kimlik, str) else f"{liste}[{sira}]"


def _anahtar_kontrol(ad, oge, zorunlu, istege_bagli):
    mesaj = []
    for anahtar, tip in zorunlu.items():
        if anahtar not in oge:
            mesaj.append(f"{ad}: '{anahtar}' anahtarı eksik")
        elif not TIPLER[tip](oge[anahtar]):
            mesaj.append(f"{ad}: '{anahtar}' değeri geçersiz ({tip})")
    for anahtar, tip in istege_bagli.items():
        if anahtar in oge and not TIPLER[tip](oge[anahtar]):
            mesaj.append(f"{ad}: '{anahtar}' değeri geçersiz ({tip})")
    return mesaj


def _sema_hedefler(ad, hedefler):
    """Structure of the target groups of one sight line: at least one group, each with an id, a name and 1+ points of 3 numbers."""
    if not hedefler:
        return [f"{ad}: en az bir hedef grubu olmalı"]
    mesaj = []
    for sira, grup in enumerate(hedefler):
        grup_ad = f"{ad} hedefler[{sira}]"
        if not isinstance(grup, dict):
            mesaj.append(f"{grup_ad}: nesne olmalı")
            continue
        mesaj += _anahtar_kontrol(grup_ad, grup, {"id": "s", "ad": "s", "noktalar": "l"}, {})
        noktalar = grup.get("noktalar")
        if isinstance(noktalar, list):
            if not noktalar:
                mesaj.append(f"{grup_ad}: en az bir nokta olmalı")
            mesaj.extend(
                f"{grup_ad} noktalar[{n}]: [x, y, z] üç sayı olmalı" for n, nokta in enumerate(noktalar) if not TIPLER["p3"](nokta)
            )
    return mesaj


def _sema_yapi(plan):
    mesaj = []
    for anahtar, tip in UST_ANAHTARLAR.items():
        if anahtar not in plan:
            mesaj.append(f"üst düzey '{anahtar}' anahtarı eksik")
        elif not TIPLER[tip](plan[anahtar]):
            mesaj.append(f"üst düzey '{anahtar}' değeri geçersiz ({tip})")
    mesaj.extend(
        f"üst düzey '{anahtar}' değeri geçersiz ({tip})"
        for anahtar, tip in ISTEGE_BAGLI_UST_ANAHTARLAR.items()
        if anahtar in plan and not TIPLER[tip](plan[anahtar])
    )
    if mesaj:
        return mesaj
    if plan["surum"] != 1:
        mesaj.append(f"surum 1 olmalı, bulunan {plan['surum']}")
    for liste, (zorunlu, istege_bagli) in LISTE_SEMALARI.items():
        for sira, oge in enumerate(plan.get(liste, [])):
            if not isinstance(oge, dict):
                mesaj.append(f"{liste}[{sira}]: nesne olmalı")
                continue
            ad = etiket(liste, oge, sira)
            mesaj += _anahtar_kontrol(ad, oge, zorunlu, istege_bagli)
            if liste == "acikliklar" and isinstance(oge.get("kanat"), dict):
                mesaj += _anahtar_kontrol(f"{ad} kanat", oge["kanat"], {"sayi": "i", "mentese": "s", "yon": "s"}, {})
    for sira, g in enumerate(plan["gorusler"]):
        if isinstance(g, dict) and isinstance(g.get("hedefler"), list):
            mesaj += _sema_hedefler(etiket("gorusler", g, sira), g["hedefler"])
    for ad, sema in NESNE_SEMALARI.items():
        mesaj += _anahtar_kontrol(ad, plan[ad], sema, {})
    payandalar = plan["sahnisin"].get("payandalar")
    for sira, p in enumerate(payandalar if isinstance(payandalar, list) else []):
        if not (isinstance(p, dict) and sayi_mi(p.get("x")) and sayi_mi(p.get("ust"))):
            mesaj.append(f"sahnisin payandalar[{sira}]: {{x, ust}} olmalı")
    su = plan["su"]
    if isinstance(su.get("seviyeler"), dict):
        mesaj += [f"su seviyeler '{k}' sayı olmalı" for k, v in su["seviyeler"].items() if not sayi_mi(v)]
    if isinstance(su.get("erisim"), dict):
        for seviye, e in su["erisim"].items():
            if not (isinstance(e, dict) and isinstance(e.get("baslangic"), str) and isinstance(e.get("mekanlar"), list)
                    and all(isinstance(k, str) for k in e["mekanlar"])):
                mesaj.append(f"su erisim '{seviye}': {{baslangic, mekanlar}} olmalı")
    for rota in plan["rotalar"]:
        if not isinstance(rota, dict) or not isinstance(rota.get("noktalar"), list):
            continue
        for sira, oge in enumerate(rota["noktalar"]):
            if not isinstance(oge, dict) or not (
                (isinstance(oge.get("m"), str) and nokta_mi(oge.get("p"))) or isinstance(oge.get("merdiven"), str)
            ):
                mesaj.append(f"rota {rota.get('id')} noktalar[{sira}]: {{m, p}} ya da {{merdiven}} olmalı")
    return mesaj


def _sema_kimlikler(plan):
    sayac = {}
    for liste in ("katlar", "mekanlar", "duvarlar", "acikliklar", "merdivenler", "bosluklar", "kirisler", "direkler",
                  "dolgular", "catilar", "esyalar", "rotalar", "olaylar", "ipuclari", "gorusler", "kesitler", "arazi"):
        for oge in plan.get(liste, []):
            sayac.setdefault(oge["id"], []).append(liste)
    mesaj = [f"yinelenen kimlik '{k}' ({', '.join(yerler)})" for k, yerler in sayac.items() if len(yerler) > 1]
    for g in plan["gorusler"]:
        mesaj.extend(
            f"görüş {g['id']}: yinelenen hedef grubu '{k}'" for k, adet in Counter(h["id"] for h in g["hedefler"]).items() if adet > 1
        )
    return mesaj


def _sema_baglantilar(plan):
    kat = {k["id"] for k in plan["katlar"]}
    mekan = {m["id"] for m in plan["mekanlar"]}
    duvar = {d["id"] for d in plan["duvarlar"]}
    cati = {c["id"] for c in plan["catilar"]}
    merdiven = {m["id"] for m in plan["merdivenler"]}
    mesaj = []

    def var(deger, kume, ne, nerede):
        if deger not in kume:
            mesaj.append(f"bilinmeyen {ne} '{deger}' ({nerede})")

    for liste in ("mekanlar", "duvarlar", "bosluklar", "kirisler", "direkler", "dolgular"):
        for oge in plan[liste]:
            var(oge["kat"], kat, "kat", f"{liste} {oge['id']}")
    for m in plan["mekanlar"]:
        if m.get("icinde") is not None:
            var(m["icinde"], mekan, "mekan", f"mekan {m['id']} icinde")
        tavan = m["tavan"]
        if isinstance(tavan, str):
            if tavan.startswith("cati:"):
                var(tavan.removeprefix("cati:"), cati, "çatı", f"mekan {m['id']} tavan")
            else:
                mesaj.append(f"mekan {m['id']}: tavan 'cati:<id>' biçiminde olmalı")
    for a in plan["acikliklar"]:
        var(a["duvar"], duvar, "duvar", f"açıklık {a['id']}")
        if a["tur"] not in ACIKLIK_TURLERI:
            mesaj.append(f"açıklık {a['id']}: bilinmeyen tur '{a['tur']}'")
        var(a["mekanlar"][0], mekan, "mekan", f"açıklık {a['id']}")
        if a["tur"] in GECIT_TURLERI:
            if a["mekanlar"][1] is None:
                mesaj.append(f"açıklık {a['id']}: geçidin iki mekanı da olmalı")
            else:
                var(a["mekanlar"][1], mekan, "mekan", f"açıklık {a['id']}")
        elif a["mekanlar"][1] is not None:
            mesaj.append(f"açıklık {a['id']}: ikinci mekan null olmalı")
        kanat = a.get("kanat")
        if kanat is not None:
            if a["tur"] != "kapi":
                mesaj.append(f"açıklık {a['id']}: kanat yalnız kapıda olur")
            if kanat["sayi"] not in (1, 2):
                mesaj.append(f"açıklık {a['id']}: kanat sayisi 1 ya da 2 olmalı")
            if kanat["mentese"] not in ("a", "b"):
                mesaj.append(f"açıklık {a['id']}: mentese 'a' ya da 'b' olmalı")
            var(kanat["yon"], mekan, "mekan", f"açıklık {a['id']} kanat yon")
            if kanat["yon"] not in a["mekanlar"]:
                mesaj.append(f"açıklık {a['id']}: kanat yon '{kanat['yon']}' kapının mekanlarından biri değil")
        if a.get("kepenk") is not None and a["kepenk"] not in KEPENK_DURUMLARI:
            mesaj.append(f"açıklık {a['id']}: bilinmeyen kepenk '{a['kepenk']}'")
    for m in plan["merdivenler"]:
        var(m["alt_mekan"], mekan, "mekan", f"merdiven {m['id']}")
        var(m["ust_mekan"], mekan, "mekan", f"merdiven {m['id']}")
    aciklik = {a["id"]: a for a in plan["acikliklar"]}
    for g in plan["gorusler"]:
        var(g["aciklik"], aciklik, "açıklık", f"görüş {g['id']}")
        var(g["mekan"], mekan, "mekan", f"görüş {g['id']}")
        a = aciklik.get(g["aciklik"])
        if a is not None and a["tur"] not in GECIT_TURLERI:
            mesaj.append(f"görüş {g['id']}: açıklık {a['id']} bir geçit (kapi, gecit, kemer) olmalı")
        elif a is not None and g["mekan"] in mekan and g["mekan"] not in a["mekanlar"]:
            mesaj.append(f"görüş {g['id']}: mekan {g['mekan']} açıklık {a['id']} mekanlarından biri değil")
    for liste in ("esyalar", "olaylar", "ipuclari"):
        for oge in plan[liste]:
            var(oge["mekan"], mekan, "mekan", f"{liste} {oge['id']}")
    sah = plan["sahnisin"]
    var(sah["mekan"], mekan, "mekan", "sahnisin")
    var(sah["duvar"], duvar, "duvar", "sahnisin")
    su = plan["su"]
    for seviye, e in su["erisim"].items():
        if seviye not in su["seviyeler"]:
            mesaj.append(f"su erisim '{seviye}' seviyeler içinde yok")
        var(e["baslangic"], mekan, "mekan", f"su erisim {seviye}")
        for k in e["mekanlar"]:
            var(k, mekan, "mekan", f"su erisim {seviye}")
    for rota in plan["rotalar"]:
        for oge in rota["noktalar"]:
            if "m" in oge:
                var(oge["m"], mekan, "mekan", f"rota {rota['id']}")
            else:
                var(oge["merdiven"], merdiven, "merdiven", f"rota {rota['id']}")
    return mesaj


def _sema_geometri(plan):
    mesaj = []
    for liste in ("mekanlar", "bosluklar", "dolgular", "esyalar", "arazi"):
        for oge in plan.get(liste, []):
            cokgen = oge["cokgen"]
            if len(cokgen) < 3 or abs(cokgen_alani(cokgen)) < 1e-9:
                mesaj.append(f"{liste} {oge['id']}: çokgen dejenere")
            elif liste in KONVEKS_LISTELER and not disbukey_mi(cokgen):
                mesaj.append(f"{liste} {oge['id']}: çokgen dışbükey değil")
    if len(plan["sahnisin"]["cokgen"]) < 3 or abs(cokgen_alani(plan["sahnisin"]["cokgen"])) < 1e-9:
        mesaj.append("sahnisin: çokgen dejenere")
    for d in plan["duvarlar"]:
        if math.dist(d["a"], d["b"]) < 1e-9 or d["kalinlik"] <= 0:
            mesaj.append(f"duvar {d['id']}: uzunluk ya da kalınlık sıfır")
        if d["tur"] not in DUVAR_TURLERI:
            mesaj.append(f"duvar {d['id']}: bilinmeyen tur '{d['tur']}'")
    mesaj.extend(
        f"kiriş {k['id']}: uzunluk ya da genişlik sıfır"
        for k in plan["kirisler"] if math.dist(k["a"], k["b"]) < 1e-9 or k["genislik"] <= 0
    )
    mesaj.extend(f"direk {d['id']}: boyut sıfır" for d in plan["direkler"] if d["boyut"] <= 0)
    mesaj.extend(
        f"arazi {a['id']}: bilinmeyen tur '{a['tur']}'" for a in plan.get("arazi", []) if a["tur"] not in ARAZI_TURLERI
    )
    mesaj.extend(f"açıklık {a['id']}: genişlik sıfır" for a in plan["acikliklar"] if a["genislik"] <= 0)
    for g in plan["gorusler"]:
        pozitif = {"goz": g["goz"], "odak": g["odak"], "sensor_yuksekligi": g["sensor_yuksekligi"], "en_boy[0]": g["en_boy"][0],
                   "en_boy[1]": g["en_boy"][1]}
        mesaj.extend(f"görüş {g['id']}: {ad} pozitif olmalı" for ad, deger in pozitif.items() if deger <= 0)
        if g["ornek"] < 1:
            mesaj.append(f"görüş {g['id']}: ornek en az 1 olmalı")
        if g["kenar_payi"] < 0:
            mesaj.append(f"görüş {g['id']}: kenar_payi negatif olamaz")
    for c in plan["catilar"]:
        x0, y0, x1, y1 = c["dikdortgen"]
        if x1 <= x0 or y1 <= y0:
            mesaj.append(f"çatı {c['id']}: dikdörtgen x0<x1 ve y0<y1 olmalı")
        mesaj.extend(
            f"çatı {c['id']}: delikler[{sira}] x0<x1 ve y0<y1 olmalı"
            for sira, (hx0, hy0, hx1, hy1) in enumerate(c.get("delikler", []))
            if hx1 <= hx0 or hy1 <= hy0
        )
        if c["tur"] not in ("kirma", "duz"):
            mesaj.append(f"çatı {c['id']}: bilinmeyen tur '{c['tur']}'")
        elif c["tur"] == "kirma" and not (sayi_mi(c.get("egim")) and sayi_mi(c.get("sacak"))):
            mesaj.append(f"çatı {c['id']}: kırma çatıda egim ve sacak gerekir")
    return mesaj


def sahnisin_olculeri(plan):
    """(depth perpendicular to the façade wall, width along it) of the console polygon."""
    duvar = next(d for d in plan["duvarlar"] if d["id"] == plan["sahnisin"]["duvar"])
    _, (ux, uy), _, (nx, ny) = duvar_birim(duvar)
    cokgen = plan["sahnisin"]["cokgen"]
    boylamasina = [x * ux + y * uy for x, y in cokgen]
    dikine = [x * nx + y * ny for x, y in cokgen]
    return max(dikine) - min(dikine), max(boylamasina) - min(boylamasina)


def _sema_sahnisin_olculeri(plan):
    sah = plan["sahnisin"]
    derinlik, genislik = sahnisin_olculeri(plan)
    return [
        f"sahnişin: {anahtar} {sah[anahtar]} m, çokgenin {ad} {olculen:.3f} m (en çok {OLCU_TOLERANSI} m fark olur)"
        for anahtar, ad, olculen in (("cikma", "derinliği", derinlik), ("genislik", "genişliği", genislik))
        if abs(sah[anahtar] - olculen) > OLCU_TOLERANSI + EPS
    ]


def _sema_gorus_gozleri(plan):
    """Checks that need valid references: the jamb margin leaves room for an eye and the wall has a face looking into `mekan`."""
    dizin = Dizin(plan)
    mesaj = []
    for g in plan["gorusler"]:
        a = dizin.aciklik[g["aciklik"]]
        if g["kenar_payi"] >= a["genislik"] / 2:
            mesaj.append(f"görüş {g['id']}: kenar_payi {g['kenar_payi']} açıklık {a['id']} genişliğinin yarısından ({a['genislik'] / 2}) az olmalı")
        if dizin.gorus_yuz_isareti(dizin.duvar[a["duvar"]], a, g["mekan"]) is None:
            mesaj.append(f"görüş {g['id']}: duvar {a['duvar']} üzerinde mekan {g['mekan']}'e bakan bir yüz bulunamadı")
    return mesaj


def _sema_ileri(plan):
    """Checks that need valid references: icinde cycles, stairs, route structure."""
    mekan = {m["id"]: m for m in plan["mekanlar"]}
    mesaj = []
    for m in plan["mekanlar"]:
        gorulen, simdiki = set(), m
        while simdiki.get("icinde") is not None:
            if simdiki["id"] in gorulen:
                mesaj.append(f"mekan {m['id']}: icinde zincirinde döngü")
                break
            gorulen.add(simdiki["id"])
            simdiki = mekan[simdiki["icinde"]]
    for s in plan["merdivenler"]:
        ad = f"merdiven {s['id']}"
        if s["tur"] not in ("ana", "hizmet"):
            mesaj.append(f"{ad}: bilinmeyen tur '{s['tur']}'")
        if s["yon"] not in YONLER:
            mesaj.append(f"{ad}: yon D, B, K ya da G olmalı")
        if s["genislik"] <= 0 or s["basamak"] <= 0 or s["riht"] <= 0 or s["riht_sayisi"] < 2:
            mesaj.append(f"{ad}: genislik, basamak, riht pozitif ve riht_sayisi en az 2 olmalı")
            continue
        fark = abs(s["riht_sayisi"] * s["riht"] - (s["ust_kot"] - s["alt_kot"]))
        if fark > KOT_TOLERANSI:
            mesaj.append(f"{ad}: riht_sayisi·riht ile ust_kot−alt_kot arasında {fark:.4f} m fark var")
        for anahtar, mekan_anahtari in (("alt_kot", "alt_mekan"), ("ust_kot", "ust_mekan")):
            doseme = mekan[s[mekan_anahtari]]["doseme"]
            if abs(s[anahtar] - doseme) > KOT_TOLERANSI:
                mesaj.append(f"{ad}: {anahtar} {s[anahtar]} mekan {s[mekan_anahtari]} döşemesinden ({doseme}) farklı")
    for a in plan["acikliklar"]:
        if a["tur"] in GECIT_TURLERI:
            alt = min(mekan[kimlik]["doseme"] for kimlik in a["mekanlar"])
            if a["esik"] < alt - KOT_TOLERANSI:
                mesaj.append(f"açıklık {a['id']}: esik {a['esik']} iki mekanın alçak döşemesinden ({alt}) aşağıda")
    mesaj += _sema_sahnisin_olculeri(plan)
    mesaj += _sema_gorus_gozleri(plan)
    for rota in plan["rotalar"]:
        noktalar = rota["noktalar"]
        if not noktalar or "m" not in noktalar[0] or "m" not in noktalar[-1]:
            mesaj.append(f"rota {rota['id']}: bir noktayla başlayıp bir noktayla bitmeli")
        mesaj.extend(
            f"rota {rota['id']}: iki merdiven arka arkaya, arada nokta yok"
            for onceki, sonraki in pairwise(noktalar) if "merdiven" in onceki and "merdiven" in sonraki
        )
    return mesaj


def kural_sema(plan, ctx):
    if not isinstance(plan, dict):
        return ["plan bir JSON nesnesi olmalı"]
    mesaj = _sema_yapi(plan)
    if mesaj:
        return mesaj
    mesaj = [*_sema_kimlikler(plan), *_sema_baglantilar(plan), *_sema_geometri(plan)]
    if mesaj:
        return mesaj
    return _sema_ileri(plan)


# --- rule: HIKAYE ------------------------------------------------------------


def bolum_eslesmeleri(metin, bolum, desen):
    """First-group matches of `desen` on the lines of top-level section `bolum` (`## N.`)."""
    gecerli, sonuc = False, []
    for satir in metin.splitlines():
        baslik = re.prefixmatch(r"## (\d+)\.", satir)
        if baslik:
            gecerli = baslik.group(1) == bolum
        elif gecerli and (eslesme := re.prefixmatch(desen, satir)):
            sonuc.append(eslesme.group(1))
    return sonuc


def kural_hikaye(plan, ctx):
    yol = Path(ctx.hikaye_yolu)
    try:
        metin = yol.read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        return [f"{yol} okunamadı"]
    mesaj = []
    mekanlar = bolum_eslesmeleri(metin, "7", r"\| (\d\d) — ")
    olaylar = bolum_eslesmeleri(metin, "9", r"\| (E\d\d) \|")
    if not mekanlar:
        mesaj.append("HIKAYE §7 içinde '| NN — ' mekân satırı yok")
    if not olaylar:
        mesaj.append("HIKAYE §9 içinde '| ENN |' olay satırı yok")
    var_mekan = {m["id"] for m in plan["mekanlar"]}
    var_olay = {o["id"] for o in plan["olaylar"]}
    mesaj += [f"HIKAYE §7 mekanı {k} mekanlar içinde yok" for k in dict.fromkeys(mekanlar) if k not in var_mekan]
    mesaj += [f"HIKAYE §9 olayı {k} için olaylar içinde nokta yok" for k in dict.fromkeys(olaylar) if k not in var_olay]
    return mesaj


# --- rule: NOKTA ---------------------------------------------------------------


def kural_nokta(plan, ctx):
    mesaj = []
    for liste in ("olaylar", "ipuclari"):
        mesaj.extend(
            f"{liste} {oge['id']}: nokta {tuple(oge['nokta'])} mekan {oge['mekan']} içinde değil"
            for oge in plan[liste] if not nokta_cokgende(oge["nokta"], ctx.mekan[oge["mekan"]]["cokgen"])
        )
    for rota in plan["rotalar"]:
        for sira, oge in enumerate(rota["noktalar"]):
            if "m" in oge and not nokta_cokgende(oge["p"], ctx.mekan[oge["m"]]["cokgen"]):
                mesaj.append(f"rota {rota['id']}: noktalar[{sira}] {tuple(oge['p'])} mekan {oge['m']} içinde değil")
    return mesaj


# --- rule: YAN -----------------------------------------------------------------


def kural_yan(plan, ctx):
    mesaj = []
    for g in ctx.gecitler:
        d = ctx.duvar[g["duvar"]]
        eksi, arti = yuz_noktalari(d, g["merkez"])
        m1, m2 = ctx.yuz_mekani(eksi, d["kat"]), ctx.yuz_mekani(arti, d["kat"])
        bulunan = (m1["id"] if m1 else None, m2["id"] if m2 else None)
        a, b = g["mekanlar"]
        if bulunan not in ((a, b), (b, a)):
            mesaj.append(f"açıklık {g['id']} ({g['tur']}, duvar {d['id']}): iki yüz {bulunan[0]}/{bulunan[1]} mekanlarında, bildirilen {a}/{b}")
    return mesaj


# --- rule: SAHANLIK ------------------------------------------------------------


def kural_sahanlik(plan, ctx):
    mesaj = []
    for m in plan["merdivenler"]:
        ad = f"merdiven {m['id']} ({m['tur']})"
        boy = sahanlik_uzunlugu(m)
        kosu = merdiven_cokgeni(m)
        alt_kat = ctx.mekan[m["alt_mekan"]]["kat"]
        # The run itself may not stand on a wall body, post or furniture of its lower level.
        kosuda = sorted({
            e.id for e in engeller(ctx, alt_kat)
            if e.tur in ("duvar", "direk", "esya") and ust_uste_mi(kosu, e.cokgen)
        })
        if kosuda:
            mesaj.append(f"{ad}: koşu dikdörtgeni engele değiyor ({', '.join(kosuda)})")
        for uc, mekan_kimligi in (("alt", m["alt_mekan"]), ("ust", m["ust_mekan"])):
            mekan = ctx.mekan[mekan_kimligi]
            dikdortgen = sahanlik_dikdortgeni(m, uc)
            bosluklar = [bosluk for _, bosluk in ctx.gecit_bosluklari.get(mekan_kimligi, [])]
            disarida = [
                p for p in dikdortgen_ornekleri(dikdortgen)
                if not nokta_cokgende(p, mekan["cokgen"]) and not any(nokta_cokgende(p, b) for b in bosluklar)
            ]
            engel_idleri = sorted({
                e.id for e in engel_listesi(ctx, {mekan["kat"]}, {m["id"]})
                if ust_uste_mi(dikdortgen, e.cokgen)
            })
            if disarida:
                mesaj.append(f"{ad} {uc} ucu: {boy:.2f} m sahanlık mekan {mekan_kimligi} dışına taşıyor (örn. {tuple(round(c, 2) for c in disarida[0])})")
            if engel_idleri:
                mesaj.append(f"{ad} {uc} ucu: {boy:.2f} m sahanlık engele değiyor ({', '.join(engel_idleri)})")
    return mesaj


# --- rule: BASAMAK -------------------------------------------------------------


def kural_basamak(plan, ctx):
    mesaj = []
    for m in plan["merdivenler"]:
        en_az_derinlik, en_cok_yukseklik = (0.26, 0.185) if m["tur"] == "ana" else (0.24, 0.20)
        if m["basamak"] < en_az_derinlik - EPS:
            mesaj.append(f"merdiven {m['id']} ({m['tur']}): basamak derinliği {m['basamak']} m < {en_az_derinlik} m")
        if m["riht"] > en_cok_yukseklik + EPS:
            mesaj.append(f"merdiven {m['id']} ({m['tur']}): rıht {m['riht']:.4f} m > {en_cok_yukseklik} m")
    return mesaj


# --- rules: MERDIVEN_BAS, ROTA_BAS, TAVAN_YOLU ---------------------------------

ASGARI_BOSLUK = 2.05
TAVAN_YOLU_BOSLUK = 1.40


def kural_merdiven_bas(plan, ctx):
    mesaj = []
    for m in plan["merdivenler"]:
        if m["tavan_yolu"]:
            continue
        net, basamak = merdiven_net_bosluk(ctx, m)
        if net < ASGARI_BOSLUK - EPS:
            mesaj.append(f"merdiven {m['id']}: {basamak}. basamakta baş boşluğu {net:.2f} m < {ASGARI_BOSLUK} m")
    return mesaj


DAYANMA_PAYI = 0.05  # a riser line within this of a gap face abuts the gap, and may fall this short of covering it


def yuksek_yuz_isaretleri(ctx, g):
    """Signs (+1 = left of the wall's a->b, -1 = right) of the gap faces that look into the higher-floor place of `g`."""
    duvar = ctx.duvar[g["duvar"]]
    en_yuksek = max(ctx.mekan[kimlik]["doseme"] for kimlik in g["mekanlar"])
    yuksekler = {kimlik for kimlik in g["mekanlar"] if ctx.mekan[kimlik]["doseme"] >= en_yuksek - KOT_TOLERANSI}
    eksi, arti = yuz_noktalari(duvar, g["merkez"])
    return [
        isaret
        for isaret, nokta in ((-1.0, eksi), (1.0, arti))
        if (yer := ctx.yuz_mekani(nokta, duvar["kat"])) is not None and yer["id"] in yuksekler
    ]


def merdiven_gecide_dayanir(ctx, m, g):
    """True when stair `m` abuts the gap of passage `g` from the higher-floor place's side (SEMA ROTA_BAS): its first
    riser line lies on that face (within DAYANMA_PAYI, at most half the wall thickness), covers the gap along the wall by
    at least min(genislik, stair width) - DAYANMA_PAYI, the stair rises away from the wall there, and the riser's level is
    the passage's `esik` (within KOT_TOLERANSI). A last riser never matters: its level is the higher floor itself."""
    duvar = ctx.duvar[g["duvar"]]
    if abs(g["esik"] - m["alt_kot"]) > KOT_TOLERANSI or ctx.mekan[m["alt_mekan"]]["kat"] not in duvar_katlari(duvar["kat"]):
        return False
    a, u, _, n = duvar_birim(duvar)
    yon = YONLER[m["yon"]]
    yari_gecit, yari_kalinlik = g["genislik"] / 2, duvar["kalinlik"] / 2
    pay = min(DAYANMA_PAYI, yari_kalinlik)
    # (distance along the wall, distance from its axis) of both ends of the first riser line
    (s0, t0), (s1, t1) = (
        ((q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1], (q[0] - a[0]) * n[0] + (q[1] - a[1]) * n[1])
        for q in riht_cizgileri(m)[0]
    )
    ortak = min(max(s0, s1), g["merkez"] + yari_gecit) - max(min(s0, s1), g["merkez"] - yari_gecit)
    if ortak < min(g["genislik"], m["genislik"]) - DAYANMA_PAYI - EPS:
        return False
    return any(
        all(abs(t - isaret * yari_kalinlik) <= pay for t in (t0, t1)) and (yon[0] * n[0] + yon[1] * n[1]) * isaret > EPS
        for isaret in yuksek_yuz_isaretleri(ctx, g)
    )


def gecit_zemini(ctx, g):
    """The floor under the lintel of passage `g` (SEMA ROTA_BAS): its `esik`; the `ust_kot` of a stair running through the
    gap; and the higher floor of its two places unless a stair abuts the gap from that place's side at the level of `esik`."""
    duvar = ctx.duvar[g["duvar"]]
    bosluk = ctx.gecit_boslugu(g)
    katlar = duvar_katlari(duvar["kat"])
    seviye = g["esik"]
    dayanir = False
    for m in ctx.plan["merdivenler"]:
        if ctx.mekan[m["alt_mekan"]]["kat"] in katlar and ust_uste_mi(bosluk, merdiven_cokgeni(m)):
            seviye = max(seviye, m["ust_kot"])
        dayanir = dayanir or merdiven_gecide_dayanir(ctx, m, g)
    if not dayanir:
        seviye = max(seviye, *(ctx.mekan[kimlik]["doseme"] for kimlik in g["mekanlar"]))
    return seviye


def kural_rota_bas(plan, ctx):
    mesaj = []
    # Every passage on its own, route or not (SEMA ROTA_BAS): its head over the floor under the lintel; a passage
    # whose head reaches the top of its wall has no lintel to hit.
    for g in ctx.gecitler:
        duvar = ctx.duvar[g["duvar"]]
        if g["esik"] + g["yukseklik"] >= duvar["ust"] - KOT_TOLERANSI:
            continue
        sinir = TAVAN_YOLU_BOSLUK if duvar["kat"] == "tavan" else ASGARI_BOSLUK
        net = g["esik"] + g["yukseklik"] - gecit_zemini(ctx, g)
        if net < sinir - EPS:
            mesaj.append(f"açıklık {g['id']} ({g['tur']}, duvar {g['duvar']}): üstlük yüksekliği {net:.2f} m < {sinir} m")
    for rota in plan["rotalar"]:
        if rota["tavan_yolu"]:
            continue
        net, yer, nokta = rota_net_bosluk(ctx, rota)
        if net < ASGARI_BOSLUK - EPS:
            mesaj.append(f"rota {rota['id']}: mekan {yer} {tuple(round(c, 2) for c in nokta)} yüksekliği {net:.2f} m < {ASGARI_BOSLUK} m")
    return mesaj


def kural_tavan_yolu(plan, ctx):
    mesaj = []
    cihannuma = ctx.mekan.get("24")
    if cihannuma is not None:
        koseler = list(cihannuma["cokgen"])
        merkez = (sum(p[0] for p in koseler) / len(koseler), sum(p[1] for p in koseler) / len(koseler))
        net = min(
            min(ctx.tavan_degeri(cihannuma, x, y), ctx.kiris_siniri(x, y, cihannuma["doseme"])) - cihannuma["doseme"]
            for x, y in [*koseler, merkez]
        )
        if net < ASGARI_BOSLUK - EPS:
            mesaj.append(f"cihannüma 24: net yükseklik {net:.2f} m < {ASGARI_BOSLUK} m")
    for rota in plan["rotalar"]:
        if rota["tavan_yolu"]:
            net, yer, nokta = rota_net_bosluk(ctx, rota)
            if net < TAVAN_YOLU_BOSLUK - EPS:
                mesaj.append(f"rota {rota['id']} (tavan yolu): mekan {yer} {tuple(round(c, 2) for c in nokta)} yüksekliği {net:.2f} m < {TAVAN_YOLU_BOSLUK} m")
    for m in plan["merdivenler"]:
        if m["tavan_yolu"]:
            net, basamak = merdiven_net_bosluk(ctx, m)
            if net < TAVAN_YOLU_BOSLUK - EPS:
                mesaj.append(f"merdiven {m['id']} (tavan yolu): {basamak}. basamakta baş boşluğu {net:.2f} m < {TAVAN_YOLU_BOSLUK} m")
    return mesaj


# --- rule: GECIT ---------------------------------------------------------------


def _rota_gecit(ctx, rota):
    mesaj = []
    gorulen = {}
    parcalar = rota_parcalari(ctx, rota)
    for parca in parcalar:
        ad = f"rota {rota['id']}"
        if parca.gecit_yok:
            mesaj.append(f"{ad}: {parca.bas_m} → {parca.son_m} parçası bu iki mekanı bağlayan bir geçidi kesmiyor")
        elif parca.bas_m == parca.son_m and math.dist(parca.bas, parca.son) > EPS:
            kat = ctx.mekan[parca.bas_m]["kat"]
            for d in ctx.plan["duvarlar"]:
                if d["kat"] not in duvar_katlari(kat):
                    continue
                sonuc = kesisim(parca.bas, parca.son, d["a"], d["b"])
                if sonuc is None:
                    continue
                s = sonuc[1] * duvar_birim(d)[2]
                acik = any(
                    g["duvar"] == d["id"] and g["mekanlar"] == [parca.bas_m, parca.bas_m]
                    and abs(s - g["merkez"]) <= g["genislik"] / 2 + EPS
                    for g in ctx.gecitler
                )
                if not acik:
                    mesaj.append(f"{ad}: mekan {parca.bas_m} içindeki parça duvar {d['id']} eksenini geçit dışında kesiyor")
        katlar = {ctx.mekan[parca.bas_m]["kat"], ctx.mekan[parca.son_m]["kat"]}
        liste = engel_listesi(ctx, katlar, parca.haric)
        for x, y, _ in parca.ornekler:
            for mesafe, engel in yakin_engeller((x, y), liste, ENGEL_MESAFESI - EPS):
                if engel.id not in gorulen or mesafe < gorulen[engel.id][0]:
                    gorulen[engel.id] = (mesafe, (x, y))
    for engel_kimligi, (mesafe, nokta) in gorulen.items():
        mesaj.append(f"rota {rota['id']}: {tuple(round(c, 2) for c in nokta)} noktası {engel_kimligi} engeline {mesafe:.3f} m <{ENGEL_MESAFESI} m")
    noktalar = rota["noktalar"]
    for i, oge in enumerate(noktalar):
        if "merdiven" not in oge or i == 0 or i + 1 >= len(noktalar):
            continue
        m = ctx.merdiven[oge["merdiven"]]
        onceki, sonraki = noktalar[i - 1], noktalar[i + 1]
        alt, ust = sahanlik_dikdortgeni(m, "alt"), sahanlik_dikdortgeni(m, "ust")
        yukari = (onceki["m"], sonraki["m"]) == (m["alt_mekan"], m["ust_mekan"]) and nokta_cokgende(onceki["p"], alt) and nokta_cokgende(sonraki["p"], ust)
        asagi = (onceki["m"], sonraki["m"]) == (m["ust_mekan"], m["alt_mekan"]) and nokta_cokgende(onceki["p"], ust) and nokta_cokgende(sonraki["p"], alt)
        if not (yukari or asagi):
            mesaj.append(f"rota {rota['id']}: merdiven {m['id']} öğesinin iki yanındaki nokta merdivenin uçlarındaki sahanlıkta değil")
    return mesaj


def kural_gecit(plan, ctx):
    mesaj = [
        f"açıklık {g['id']} ({g['tur']}): genişlik {g['genislik']} m < 0.90 m"
        for g in ctx.gecitler if g["genislik"] < 0.90 - EPS
    ]
    for rota in plan["rotalar"]:
        mesaj += _rota_gecit(ctx, rota)
    return mesaj


# --- rule: KANAT ---------------------------------------------------------------


def kanat_savrulmalari(ctx, a):
    """Shrunk swing polygons of a door's leaves, or an error text when the swing side is unknown."""
    d = ctx.duvar[a["duvar"]]
    _, u, _, n = duvar_birim(d)
    kanat = a["kanat"]
    taraf = ctx.kanat_tarafi(d, a)
    if taraf is None:
        return None
    m_yonu = (n[0] * taraf, n[1] * taraf)
    yari = a["genislik"] / 2
    if kanat["sayi"] == 2:
        kanatlar = [(a["merkez"] - yari, u, yari), (a["merkez"] + yari, (-u[0], -u[1]), yari)]
    elif kanat["mentese"] == "a":
        kanatlar = [(a["merkez"] - yari, u, a["genislik"])]
    else:
        kanatlar = [(a["merkez"] + yari, (-u[0], -u[1]), a["genislik"])]
    sonuc = []
    for s, yon, boy in kanatlar:
        mente = duvar_noktasi(d, s, taraf * d["kalinlik"] / 2)
        sonuc.append(kucult(ceyrek_disk(mente, yon, m_yonu, boy), KANAT_KUCULTME))
    return sonuc


def kural_kanat(plan, ctx):
    mesaj, savrulmalar = [], []
    for a in plan["acikliklar"]:
        if a["tur"] != "kapi" or "kanat" not in a:
            continue
        d = ctx.duvar[a["duvar"]]
        polyler = kanat_savrulmalari(ctx, a)
        if polyler is None:
            mesaj.append(f"kapı {a['id']}: kanat yon mekanı {a['kanat']['yon']} duvarın iki yüzünde de değil")
            continue
        katlar = {d["kat"], ctx.mekan[a["kanat"]["yon"]]["kat"]}
        liste = [e for e in engeller_birlesik(ctx, katlar) if e.tur != "bosluk" and e.id != d["id"]]
        for sira, poly in enumerate(polyler, 1):
            vurulan = sorted({e.id for e in liste if ust_uste_mi(poly, e.cokgen)})
            if vurulan:
                mesaj.append(f"kapı {a['id']}: {sira}. kanadın savrulması {', '.join(vurulan)} ile çakışıyor")
            savrulmalar.append((a["id"], sira, poly, katlar))
    for (id1, s1, p1, k1), (id2, s2, p2, k2) in combinations(savrulmalar, 2):
        if k1 & k2 and ust_uste_mi(p1, p2):
            mesaj.append(f"kapı {id1} {s1}. kanat ile kapı {id2} {s2}. kanadın savrulmaları çakışıyor")
    return mesaj


# --- rule: PENCERE -------------------------------------------------------------


def pencere_kumesi(ctx, nokta, kat, alt_z, ust_z):
    """Interior places of the level containing the probe whose [floor, ceiling] range overlaps [alt_z, ust_z]."""
    tavan = ctx.tavan_yuksekligi(nokta[0], nokta[1], kat)
    kume = {
        m["id"] for m in ctx.mekan_kat.get(kat, [])
        if m["ic"] and nokta_cokgende(nokta, m["cokgen"]) and m["doseme"] < ust_z - EPS and tavan > alt_z + EPS
    }
    # A point in both an outer and an inner (`icinde`) place belongs to the inner one only.
    return {k for k in kume if not any(k != j and ctx.icinde_bagli_mi(k, j) and ctx.derinlik[j] > ctx.derinlik[k] for j in kume)}


def kural_pencere(plan, ctx):
    mesaj = []
    for a in plan["acikliklar"]:
        if a["tur"] not in ("pencere", "mazgal"):
            continue
        d = ctx.duvar[a["duvar"]]
        beyan = ctx.mekan[a["mekanlar"][0]]
        alt_z, ust_z = a["esik"], a["esik"] + a["yukseklik"]
        probe = yuz_noktalari(d, a["merkez"])
        ic_sira = next((i for i, p in enumerate(probe) if nokta_cokgende(p, beyan["cokgen"])), None)
        if ic_sira is None:
            mesaj.append(f"{a['tur']} {a['id']}: iki yüzü de bildirilen mekan {beyan['id']} içinde değil")
            continue
        ic = pencere_kumesi(ctx, probe[ic_sira], d["kat"], alt_z, ust_z)
        dis = pencere_kumesi(ctx, probe[1 - ic_sira], d["kat"], alt_z, ust_z)
        if ic != {beyan["id"]}:
            mesaj.append(f"{a['tur']} {a['id']}: iç yüz mekanları {sorted(ic)}, olması gereken [{beyan['id']}]")
        if dis:
            mesaj.append(f"{a['tur']} {a['id']}: dış yüz {sorted(dis)} iç mekanlarının içinde")
    return mesaj


# --- rule: TASIYICI ------------------------------------------------------------


def dayanaklar_kat(plan, kat):
    """Centreline supports of a level as (a, b, half width): its walls and its beams."""
    return [
        *((d["a"], d["b"], d["kalinlik"] / 2) for d in plan["duvarlar"] if d["kat"] == kat),
        *((k["a"], k["b"], k["genislik"] / 2) for k in plan["kirisler"] if k["kat"] == kat),
    ]


def duvar_govdesine_oturur(ctx, p, duvar):
    """True when p stands on the wall body: within half the thickness plus 0.05 of its centreline, not over a passage gap."""
    if not altinda_mi(p, duvar["a"], duvar["b"], duvar["kalinlik"] / 2):
        return False
    a, (ux, uy), _, _ = duvar_birim(duvar)
    s = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
    return not any(s0 + EPS < s < s1 - EPS for s0, s1 in ctx.gecit_araliklari.get(duvar["id"], []))


def kiris_ucu_oturur(ctx, kiris, p):
    """True when the end `p` of a beam rests on a wall body, post or other beam of the beam's own level."""
    plan, kat = ctx.plan, kiris["kat"]
    return (
        any(duvar_govdesine_oturur(ctx, p, d) for d in plan["duvarlar"] if d["kat"] == kat)
        or any(
            max(abs(p[0] - d["merkez"][0]), abs(p[1] - d["merkez"][1])) <= d["boyut"] / 2 + TASIYICI_PAYI + EPS
            for d in plan["direkler"] if d["kat"] == kat
        )
        or any(
            altinda_mi(p, k["a"], k["b"], k["genislik"] / 2)
            for k in plan["kirisler"] if k["kat"] == kat and k["id"] != kiris["id"]
        )
    )


def kural_tasiyici(plan, ctx):
    mesaj = []
    # What carries a wall: `ust` walls stand on `zemin` walls, beams, fill or a valid console; `tavan` walls on `ust` walls or beams.
    zemin_dayanak, ust_dayanak = dayanaklar_kat(plan, "zemin"), dayanaklar_kat(plan, "ust")
    dolgular = [f["cokgen"] for f in plan["dolgular"] if f["kat"] == "zemin"]
    sahnisin_gecerli = not kural_sahnisin(plan, ctx)
    cikma = plan["sahnisin"]["cokgen"]
    for d in plan["duvarlar"]:
        if d["kat"] not in ("ust", "tavan"):
            continue
        ust_duvar = d["kat"] == "ust"
        dayanaklar = zemin_dayanak if ust_duvar else ust_dayanak
        _, _, uz, _ = duvar_birim(d)
        mesafeler = [k * TASIYICI_ADIMI for k in range(int(uz / TASIYICI_ADIMI + EPS) + 1)]
        if uz - mesafeler[-1] > EPS:
            mesafeler.append(uz)
        desteksiz = []
        for s in mesafeler:
            p = duvar_noktasi(d, s)
            destekli = (
                any(altinda_mi(p, a, b, yari) for a, b, yari in dayanaklar)
                or (ust_duvar and any(nokta_cokgende(p, f) for f in dolgular))
                or (ust_duvar and sahnisin_gecerli and nokta_dis_bukey_mesafe(p, cikma) <= TASIYICI_PAYI + EPS)
            )
            if not destekli:
                desteksiz.append(p)
        if desteksiz:
            ilk, son = desteksiz[0], desteksiz[-1]
            alt_ad = "zemin duvarı, kirişi, dolgu ya da geçerli şahnişin" if ust_duvar else "üst kat duvarı ya da kirişi"
            mesaj.append(
                f"duvar {d['id']}: {len(desteksiz)} noktanın altında {alt_ad} yok "
                f"(ilk {tuple(round(c, 2) for c in ilk)}, son {tuple(round(c, 2) for c in son)})"
            )
    for k in plan["kirisler"]:
        havada = [(ad, tuple(k[ad])) for ad in ("a", "b") if not kiris_ucu_oturur(ctx, k, k[ad])]
        if havada:
            uclar = ", ".join(f"{ad} ucu {tuple(round(c, 2) for c in p)}" for ad, p in havada)
            mesaj.append(f"kiriş {k['id']} ({k['kat']}): {uclar} duvar gövdesi, direk ya da kiriş üzerinde değil")
    return mesaj


# --- rules: ERISIM, CIKMAZ, SU -------------------------------------------------


def ulasilanlar(komsular, baslangic, izinli=None):
    """BFS over the place graph, optionally only through the places in `izinli`."""
    if izinli is not None and baslangic not in izinli:
        return set()
    gorulen, sira = {baslangic}, deque([baslangic])
    while sira:
        for komsu in komsular[sira.popleft()]:
            if komsu not in gorulen and (izinli is None or komsu in izinli):
                gorulen.add(komsu)
                sira.append(komsu)
    return gorulen


def kural_erisim(plan, ctx):
    if "01" not in ctx.mekan:
        return ["başlangıç mekanı 01 mekanlar içinde yok"]
    erisilen = ulasilanlar(ctx.komsular, "01")
    return [f"mekan {m['id']} 01'den geçit, merdiven ya da icinde bağıyla ulaşılamıyor" for m in plan["mekanlar"] if m["id"] not in erisilen]


def kural_cikmaz(plan, ctx):
    mesaj = []
    for yaprak in sorted(k for k, v in ctx.komsular.items() if len(v) == 1):
        zincir = [yaprak]
        onceki = yaprak
        (simdiki,) = ctx.komsular[yaprak]
        while len(ctx.komsular[simdiki]) == 2 and simdiki not in zincir:
            zincir.append(simdiki)
            ilk, ikinci = ctx.komsular[simdiki]
            onceki, simdiki = simdiki, (ikinci if ilk == onceki else ilk)
        if len(ctx.komsular[simdiki]) == 1 and simdiki not in zincir:
            zincir.append(simdiki)
        if len(zincir) > 2:
            mesaj.append(f"çıkmaz zincir: {' → '.join(zincir)} ({len(zincir)} mekan)")
    return mesaj


def kural_su(plan, ctx):
    mesaj = []
    su = plan["su"]
    for seviye, erisim in su["erisim"].items():
        yurunebilir = {
            m["id"] for m in plan["mekanlar"]
            if su["seviyeler"][seviye] - m["doseme"] <= su["yurunebilir_derinlik"] + EPS
        }
        baslangic = erisim["baslangic"]
        if baslangic not in yurunebilir:
            mesaj.append(f"{seviye}: başlangıç mekanı {baslangic} bu seviyede yürünebilir değil")
            continue
        erisilen = ulasilanlar(ctx.komsular, baslangic, yurunebilir)
        eksik = [k for k in erisim["mekanlar"] if k not in erisilen]
        if eksik:
            mesaj.append(f"{seviye}: {baslangic} başlangıcından yürünebilir mekanlarla {', '.join(eksik)} ulaşılamıyor")
    return mesaj


# --- rule: SAHNISIN ------------------------------------------------------------


def kural_sahnisin(plan, ctx):
    mesaj = []
    sah = plan["sahnisin"]
    d = ctx.duvar[sah["duvar"]]
    eksen = sahnisin_ekseni(d)
    xs = sorted(p["x"] for p in sah["payandalar"])
    if len(xs) < 3:
        mesaj.append(f"şahnişin: {len(xs)} payanda var, en az 3 olmalı")
    for onceki, sonraki in pairwise(xs):
        if sonraki - onceki > 2.40 + EPS:
            mesaj.append(f"şahnişin: payanda aralığı {sonraki - onceki:.2f} m > 2.40 m ({onceki} ile {sonraki})")
    uclar = [p[eksen] for p in sah["cokgen"]]
    if xs:
        if xs[0] - min(uclar) > 0.35 + EPS:
            mesaj.append(f"şahnişin: ilk payanda {xs[0]} konsol ucundan {xs[0] - min(uclar):.2f} m > 0.35 m uzakta")
        if max(uclar) - xs[-1] > 0.35 + EPS:
            mesaj.append(f"şahnişin: son payanda {xs[-1]} konsol ucundan {max(uclar) - xs[-1]:.2f} m > 0.35 m uzakta")
    _, _, uz, _ = duvar_birim(d)
    aciklar = [a for a in plan["acikliklar"] if a["duvar"] == d["id"]]
    for x in xs:
        s = payanda_konumu(d, x)
        if s < -EPS or s > uz + EPS:
            mesaj.append(f"şahnişin: payanda {x} duvar {d['id']} dışında")
        mesaj.extend(
            f"şahnişin: payanda {x} duvar {d['id']} üzerindeki {a['tur']} {a['id']} açıklığının üstünde"
            for a in aciklar if abs(s - a["merkez"]) < a["genislik"] / 2 - EPS
        )
    return mesaj


# --- rule: GORUS ---------------------------------------------------------------


def gorus_grup_durumu(ctx, g, goz, grup):
    """(seen, points outside the field of view, blocking occluder labels) of one target group from one eye; stops at the first seen point."""
    alan_disi, engeller = 0, Counter()
    for hedef in grup["noktalar"]:
        if not gorus_alaninda_mi(g, goz, hedef):
            alan_disi += 1
        elif (engel := ctx.gorus_engeli(goz, hedef)) is None:
            return True, alan_disi, engeller
        else:
            engeller[engel] += 1
    return False, alan_disi, engeller


def kural_gorus(plan, ctx):
    mesaj = []
    for g in plan["gorusler"]:
        gozler = ctx.gorus_gozleri(g)
        for sira, goz in enumerate(gozler, 1):
            for grup in g["hedefler"]:
                goruldu, alan_disi, engeller = gorus_grup_durumu(ctx, g, goz, grup)
                if goruldu:
                    continue
                nedenler = [f"{alan_disi} nokta görüş alanı dışında"] if alan_disi else []
                if engeller:
                    sayilar = ", ".join(f"{etiket_} ({adet})" for etiket_, adet in engeller.most_common(3))
                    nedenler.append(f"{sum(engeller.values())} nokta engelli: {sayilar}")
                mesaj.append(
                    f"görüş {g['id']}: örnek {sira}/{len(gozler)} ({goz[0]:.2f}, {goz[1]:.2f}, {goz[2]:.2f}) konumundan "
                    f"'{grup['id']}' hedef grubunun ({grup['ad']}) hiçbir noktası görünmüyor ({'; '.join(nedenler)})"
                )
    return mesaj


# --- driver --------------------------------------------------------------------

KURALLAR = (
    ("SEMA", kural_sema),
    ("HIKAYE", kural_hikaye),
    ("NOKTA", kural_nokta),
    ("YAN", kural_yan),
    ("SAHANLIK", kural_sahanlik),
    ("BASAMAK", kural_basamak),
    ("MERDIVEN_BAS", kural_merdiven_bas),
    ("ROTA_BAS", kural_rota_bas),
    ("GECIT", kural_gecit),
    ("KANAT", kural_kanat),
    ("PENCERE", kural_pencere),
    ("TASIYICI", kural_tasiyici),
    ("ERISIM", kural_erisim),
    ("CIKMAZ", kural_cikmaz),
    ("TAVAN_YOLU", kural_tavan_yolu),
    ("SAHNISIN", kural_sahnisin),
    ("GORUS", kural_gorus),
    ("SU", kural_su),
)


def denetle_plan(plan, hikaye_yolu):
    """Run the rules in order; returns ([(code, message)], number of rules run)."""
    ctx = Baglam(plan, Path(hikaye_yolu))
    sema = KURALLAR[0][1](plan, ctx)
    if sema:
        return [("SEMA", m) for m in sema], 1
    ihlaller = []
    for kod, kural in KURALLAR[1:]:
        ihlaller.extend((kod, m) for m in kural(plan, ctx))
    return ihlaller, len(KURALLAR)


def ozet(plan):
    return (
        f"Plan: {len(plan['mekanlar'])} mekan, {len(plan['duvarlar'])} duvar, {len(plan['acikliklar'])} açıklık, "
        f"{len(plan['merdivenler'])} merdiven, {len(plan['rotalar'])} rota."
    )


def main(argv=None):
    kok = Path(__file__).resolve().parent.parent
    ayrac = argparse.ArgumentParser(description="plan/konak.json denetleyicisi")
    ayrac.add_argument("plan", nargs="?", default=str(kok / "plan" / "konak.json"))
    ayrac.add_argument("--hikaye", default=str(kok / "docs" / "HIKAYE.md"))
    secenekler = ayrac.parse_args(argv)
    try:
        plan = json.loads(Path(secenekler.plan).read_text(encoding="utf-8"))
    except OSError, ValueError:
        print(f"SEMA: {secenekler.plan} okunamadı ya da geçerli JSON değil")
        print("Plan denetimi: 1 kural, 1 ihlal.")
        return 1
    ihlaller, kural_sayisi = denetle_plan(plan, secenekler.hikaye)
    for kod, mesaj in ihlaller:
        print(f"{kod}: {mesaj}")
    if not ihlaller:
        print(ozet(plan))
    print(f"Plan denetimi: {kural_sayisi} kural, {len(ihlaller)} ihlal.")
    return 1 if ihlaller else 0


if __name__ == "__main__":
    sys.exit(main())
