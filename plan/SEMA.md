# plan/konak.json — schema and checker rules (K5)

`plan/konak.json` is the single measured source of the konak (ADR 0001): walls, collisions, doors, stairs, rooms, water, routes, events and tests all come from it. `plan/denetle.py` proves it, `plan/ciz.py` draws it into `plan/cizim/`. Keys are Turkish, this file is English because the Blender pipeline (K7) and the walking engine (K6) read it.

## Frame

- Metres. `x` east, `y` north, `z` up. Origin: south-west outer corner of the main body at the taşlık floor (`z = 0`).
- Every polygon is a list of `[x, y]` points, counter-clockwise or clockwise, not closed (the last point is not repeated). Place polygons follow wall centrelines and may be non-convex; furniture, voids and fills are convex unless stated.
- Every id is unique across the whole file.

## Top level

| Key | Type | Meaning |
|---|---|---|
| `surum` | int | Schema version, `1`. |
| `katlar` | list | Levels that group obstacles and drawings: `{id, ad, sira}`; `sira` orders them bottom to top. Ids: `dis` (site and outbuildings), `zemin`, `ust`, `tavan` (attic and cihannüma). `dis` has `sira` 0 and is never stacked: a void or ceiling lookup never goes from `dis` to another level. |
| `mekanlar` | list | Places (below). |
| `duvarlar` | list | Walls. |
| `acikliklar` | list | Doors, passages, arches, windows, loopholes. |
| `merdivenler` | list | Stairs and steps. |
| `bosluklar` | list | Holes in a floor (stairwells): `{id, kat, cokgen}`. `kat` is the level whose floor has the hole. |
| `kirisler` | list | Beams under a ceiling: `{id, kat, a, b, genislik, alt}`; `kat` is the level whose ceiling they hang under, `alt` the absolute z of the beam's underside. |
| `direkler` | list | Posts: `{id, kat, merkez, boyut}` (square side). |
| `dolgular` | list | Earth fill under the upper floor: `{id, kat: "zemin", cokgen}`; the upper floor rests on the ground there. |
| `catilar` | list | Roofs (below). |
| `sahnisin` | object | The şahnişin console (below). |
| `esyalar` | list | Furniture reserves: `{id, mekan, ad, cokgen, yukseklik}` (convex). |
| `su` | object | Water levels and the places each level must leave reachable (below). |
| `rotalar` | list | Walking routes (below). |
| `olaylar`, `ipuclari` | list | Event and clue points: `{id, mekan, nokta: [x, y]}`. |
| `arazi` | list | Ground for the drawings only (the checker validates its shape, nothing else): `{id, ad, tur, cokgen, kot}`, `tur` one of `gol` (the lake at L0), `yol`, `yamac`, `seki`. A piece is drawn flat at `kot`; where a piece slopes (the road's lower legs), `notlar` says how. |
| `gorusler` | list | Required sight lines from a doorway (below). |
| `kesitler` | list | Section lines for the drawings: `{id, ad, a, b}` (`a`→`b`, the viewer looks to the left of that direction). |
| `notlar` | list | Free notes for modelling (strings). |

## Places (`mekanlar`)

`{id, ad, kat, doseme, tavan, ic, cokgen, icinde?}`

- `id`: `"01"`…`"24"` are the places of `docs/HIKAYE.md` §7 with the same numbers; more places continue at `"25"`.
- `doseme`: absolute floor z. `tavan`: absolute z of the ceiling, `null` for open sky, or `"cati:<roof id>"` for a place directly under a pitched roof.
- `ic`: `true` for an interior place.
- `icinde`: optional id of a place that wholly contains this one (the well inside the courtyard, the cihannüma inside the attic). A point that lies in both belongs to the inner place.

## Walls (`duvarlar`)

`{id, kat, a, b, kalinlik, alt, ust, tur}`; `a` and `b` are centreline ends; `alt`/`ust` the absolute z range; `tur` one of `tas`, `kerpic`, `bolme`, `ahsap`, `avlu`, `istinat`.

Wall body for collisions: the rectangle around `a`→`b`, `kalinlik` wide, each end extended by `kalinlik / 2`. Passage openings (`kapi`, `gecit`, `kemer`) cut a gap `[merkez − genislik/2, merkez + genislik/2]` measured from `a` along the centreline (the extension is not cut). Windows and loopholes cut nothing.

## Openings (`acikliklar`)

`{id, tur, duvar, merkez, genislik, yukseklik, esik, mekanlar, kanat?, kepenk?}`

- `tur`: `kapi`, `gecit` (opening without leaf), `kemer` (arched opening), `pencere`, `mazgal`, `acik` (an open side between posts, e.g. the eyvan).
- `merkez`: distance from the wall's `a` end to the opening centre. `esik`: absolute z of the sill or threshold.
- `mekanlar`: `[A, B]`. For passages both are place ids. For `pencere`, `mazgal` and `acik`: `[inside place, null]`.
- `kanat` (doors only, optional): `{sayi: 1|2, mentese: "a"|"b", yon: <place id>}`. One leaf hangs at the end nearer the wall's `a` (`"a"`) or `b` (`"b"`) and is `genislik` long; two leaves hang at both ends and are each `genislik / 2`. `yon` is the place the leaves swing into.
- `kepenk` (windows, optional): `acik`, `sarkik`, `kapali` or `civili`.

## Stairs (`merdivenler`)

`{id, ad, tur, alt_mekan, ust_mekan, baslangic, yon, genislik, riht_sayisi, riht, basamak, alt_kot, ust_kot, tavan_yolu}`

- `tur`: `ana` (main stair), `hizmet` (service, attic and outdoor steps).
- `baslangic`: `[x, y]` the midpoint of the first riser line. `yon`: travel direction going up: `D` (+x, east), `B` (−x, west), `K` (+y, north), `G` (−y, south).
- Riser `i` (1…`riht_sayisi`) stands at distance `(i − 1) · basamak` from `baslangic`; the last riser lands on the upper floor, so the run is `(riht_sayisi − 1) · basamak`. Tread `i` (1…`riht_sayisi − 1`) lies between risers `i` and `i + 1`, its top at `alt_kot + i · riht`.
- Footprint: the run × `genislik` rectangle. It is an obstacle for routes on the lower place's level, and on both `dis` and `zemin` when one end is on `dis` (conservative: nobody walks under it).
- `tavan_yolu`: `true` for the attic way to the cihannüma (head clearance 1.40 instead of 2.05).

## Roofs (`catilar`)

`{id, tur, dikdortgen: [x0, y0, x1, y1], oturma, egim, sacak, kalinlik, kaplama, tarih}`

- `tur`: `kirma` (hip) or `duz` (flat earth roof). `dikdortgen` is the wall-line rectangle the roof stands on.
- `kirma`: a planar hip roof. Underside z at `(x, y)` = `oturma + tan(egim°) · d − kalinlik`, top surface = `oturma + tan(egim°) · d + kaplama`, with `d = min(x − x0, x1 − x, y − y0, y1 − y)` everywhere: inside the rectangle the distance to the nearest edge, outside it (the eaves, up to `sacak`) negative, at an outside corner `−max(dx, dy)`. The roof has no ridge cap: the formula holds up to the ridge.
- `duz`: underside `oturma − kalinlik`, top `oturma + kaplama`.
- `delikler` (optional): rectangles `[x0, y0, x1, y1]` with `x0 < x1`, `y0 < y1`, where the roof is absent: the cihannüma rising through the main roof, the main eave cut back over the lower wing roof. Drawings leave the roof out there; the checker's ceiling lookups never reach them, because the place inside wins (`icinde`) or the point is outdoors.

## Şahnişin (`sahnisin`)

`{mekan, cokgen, duvar, payandalar: [{x, ust}], cikma, genislik}`: the projecting floor rectangle `cokgen` (`cikma` and `genislik` must equal its depth and width within 0.005, `SEMA`), the ground façade wall `duvar` that carries it, and the braces (`x` along the façade, `ust` the z where the brace meets the console).

## Water (`su`)

`{seviyeler: {L0…L5, L3b: z}, yurunebilir_derinlik, erisim: {Lx: {baslangic, mekanlar}}}`. A place is walkable at a level when `seviye − doseme ≤ yurunebilir_derinlik`.

## Routes (`rotalar`)

`{id, ad, tavan_yolu, noktalar}`; `noktalar` is a list whose items are either `{m: <place id>, p: [x, y]}` or `{merdiven: <stair id>}`. A stair item sits between a point at one end of that stair and a point at the other.

## Sight lines (`gorusler`)

`{id, ad, aciklik, mekan, goz, yon, odak, sensor_yuksekligi, en_boy: [w, h], ornek, kenar_payi, hedefler: [{id, ad, noktalar: [[x, y, z], ...]}]}`

- The eye stands on the threshold of passage `aciklik`, on the face of its wall that looks into `mekan`, `ornek` points spread evenly across the gap less `kenar_payi` at each jamb, at `esik + goz`.
- The camera is level and looks along compass bearing `yon` (degrees, 0 = north = +y, 90 = east = +x). Its full fields of view: vertical `2·atan(sensor_yuksekligi / 2 / odak)`, horizontal `2·atan(sensor_yuksekligi · w / h / 2 / odak)`.
- A target point is seen from an eye when it lies inside both fields of view and the straight segment between them meets no occluder, except within 0.05 m of the target.
- Occluders: wall bodies as boxes from `alt` to `ust`, every opening (windows and loopholes too) cutting its gap × thickness × [`esik`, `esik + yukseklik`]; roofs as solids between underside and top over their rectangle grown by `sacak`, less `delikler`; furniture as boxes from their place's `doseme` to `doseme + yukseklik`; the ground: below `doseme` inside every `dis` place and below `kot` inside every `arazi` piece. Posts, braces and the şahnişin console are thin or under the eave and are not occluders. The leaves of the sight line's own passage stand fully open, folded back flat against the inner face of its wall, and are not occluders; a scene built for the sight line must place them so (KANAT still checks the 90° swing).

## Lookups the checker and the drawings share

Both tools import them from one module, `plan/geometri.py`; neither keeps its own copy.

- **Place at a point on a level:** among the places of that level whose polygon contains the point, the one with `icinde` wins.
- **Ceiling at `(x, y)` from level K:** the place on K at that point gives its `tavan` (`null` → unlimited, a roof id → the roof underside there). If the point is inside a hole (`bosluklar`) on the next level up, the ceiling is that level's ceiling at the point instead (recursively). Then subtract nothing for beams; beams are checked separately: a beam of level K whose footprint (`a`→`b`, `genislik` wide) covers the point lowers the ceiling to its `alt`.
- **Obstacles of level K:** wall bodies of K (with passage gaps cut), posts of K, furniture of the places of K, holes of K, and the footprints of stairs whose `alt_mekan` is on K. A route or free floor that uses a stair is not blocked by that stair's own footprint, nor by its hole inside the run rectangle; outside the run the hole is an obstacle like any other. Stairs with one end on `dis` are obstacles on both `dis` and `zemin`. `dis` and `zemin` share the ground: each includes the other's wall bodies, side probes look up the wall's own level and then the other one, and a route may cross between them through a passage on a wall of either level.
- **Free floor through a doorway:** a free-floor point may lie in the end's place or in the gap rectangle (gap × wall thickness) of a passage of that place.
- **Joins without a passage:** places linked by `icinde` join directly; a route segment inside one place may cross the gap of a passage whose two places are both that place.

## Rules (`plan/denetle.py`)

Each rule has a code; the checker prints one line per breach with the code and the ids, and exits 1 if there is any. Distances below are exact limits: a value equal to the limit passes.

| Code | The checker refuses |
|---|---|
| `SEMA` | A missing key, an unknown id reference, a duplicate id, a degenerate polygon, a stair whose `riht_sayisi · riht` differs from `ust_kot − alt_kot` by more than 0.005, or whose `alt_kot`/`ust_kot` differs from its places' `doseme` by more than 0.005. |
| `HIKAYE` | A place of `docs/HIKAYE.md` §7 (`\| NN — name \|` rows) missing from `mekanlar`, or an event `E..` of §9 without a point in `olaylar`. |
| `NOKTA` | An event, clue or route point that is not inside its place. |
| `YAN` | A passage whose two side probes (0.05 m beyond each wall face, at the opening centre) do not fall in its two places. |
| `SAHANLIK` | Less than 1.50 m free floor (main stair) or 1.20 m (service) in the travel direction before the first riser or after the last, the full stair width: the rectangle must lie in the end's place and touch no obstacle. Also a run rectangle that overlaps (positive area) a wall body, a post or furniture of its lower level. |
| `BASAMAK` | A going under 0.26 or a riser over 0.185 (main); under 0.24 or over 0.20 (service). |
| `MERDIVEN_BAS` | Less than 2.05 m (1.40 on the attic way) between any point of a tread and the ceiling or a beam above it. |
| `ROTA_BAS` | Less than 2.05 m (1.40 on the attic way) between the floor and the ceiling or a beam above any route sample (every 0.05 m). Every `kapi`, `gecit` and `kemer` on its own, whether a route crosses it or not, unless it has no lintel (`esik + yukseklik` ≥ its wall's `ust` − 0.005): its head (`esik + yukseklik`) minus the floor under the lintel under 2.05 m (1.40 for a passage on a `tavan` wall, the attic way). The floor under the lintel is the highest of: `esik`; the `ust_kot` of every stair whose run rectangle overlaps the gap rectangle with positive area; and the higher `doseme` of the two places, unless a stair abuts the gap from the higher place's side: its first riser line lies on the face of the gap rectangle that looks into the higher-floor place (within 0.05, at most half the wall thickness), covers the gap along the wall for at least `min(genislik, stair width) − 0.05`, the stair rises away from the wall there, and `esik` equals that riser's level within 0.005. `SEMA` also refuses an `esik` more than 0.005 below the lower `doseme` of a passage's two places. |
| `GECIT` | A `kapi`, `gecit` or `kemer` narrower than 0.90 m, or a route sample closer than 0.45 m to an obstacle of its level (a passage under 0.90 m). A route segment between two places must cross a passage that joins them. |
| `KANAT` | A door leaf whose swing (a quarter disc on the `yon` face of the wall) overlaps furniture, a post, a stair footprint, another wall's body or another leaf's swing. |
| `PENCERE` | A window or loophole whose inner side at sill-to-head height is not its declared place (place-at-point lookup: the `icinde` place wins over the place that contains it), or whose outer side at that height lies inside any interior place of its level (vertical range `doseme` to ceiling). |
| `TASIYICI` | A point (every 0.10 m) of an `ust` wall with no `zemin` wall or `zemin` beam under it, or of a `tavan` wall with no `ust` wall or `ust` beam under it (within half their width plus 0.05), and no fill or valid şahnişin console under it. Also a beam end that rests on no wall body, post or other beam of its own level (within half their width plus 0.05). |
| `ERISIM` | A place that cannot be reached from `01` through passages, stairs and `icinde` links. |
| `CIKMAZ` | A dead-end chain of more than two places: from a place with one link, the places passed until one with three or more links. |
| `TAVAN_YOLU` | A cihannüma with less than 2.05 m net height, or an attic-way route point or stair tread under 1.40 m. |
| `SAHNISIN` | Fewer than three braces, a brace gap over 2.40 m, an outer brace more than 0.35 m from the console's end, a brace standing over an opening of its wall or outside it. |
| `GORUS` | A sight line whose eye samples do not each see at least one point of every target group. |
| `SU` | A water level at which a listed place cannot be reached from that level's start through walkable places. |
