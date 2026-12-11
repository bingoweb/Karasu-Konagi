"""K3 hard element: the drag down the stair (docs/KORKU-KARELER.md, Kare 3.1), Claude's scene.

A body was dragged down the stair half a century ago. What is left is a 35-45 cm band of dried
mud and blood crust: thicker and lumpy in the middle, scored by drag lines, breaking up at its
ragged edges. On every nosing it runs over the edge, down the front of the tread, and hangs
in dried drips. Beside it, on both sides, smeared handprints grip the tread edges: fingers to
the nosing, the smear behind them where the hand slid. The band does not stop between
treads; it runs off the bottom tread onto the floor and on into the dark.

Everything is raycast onto the target objects (treads, floor), so it follows ChatGPT's stair
exactly. Two objects: the band with its curtains and drips, and the handprints.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded, tube  # noqa: E402
from sahne.ortak import UP, DOWN, crust_material, drop, finish, surface  # noqa: E402

TAG = "K3_suruklenme"
CRUST = (0.012, 0.005, 0.004)
PRINT = (0.048, 0.015, 0.010)
MID = (0.030, 0.008, 0.005)
MUD = (0.062, 0.024, 0.013)


def _sampler(points):
    """Horizontal arc-length sampler along the path: s -> (point on plane z=0, direction)."""
    pts = [Vector((p[0], p[1], 0.0)) for p in points]
    lengths = [(b - a).length for a, b in zip(pts, pts[1:])]

    def at(s):
        for i, length in enumerate(lengths):
            if s <= length or i == len(lengths) - 1:
                f = min(max(s / length, 0.0), 1.0) if length > 0 else 0.0
                return pts[i].lerp(pts[i + 1], f), (pts[i + 1] - pts[i]).normalized()
            s -= length
        return pts[-1], (pts[-1] - pts[-2]).normalized()

    return at, sum(lengths)


def _n(x, y=0.0, z=0.0):
    return noise.noise(Vector((x, y, z)))


def band(bm, tree, at, total, half, seed, ztop, pools=(), ds=0.005, dt=0.005):
    """The crust heightfield; returns the edge records for the curtains.

    Coverage is not a runner: the body touched the nosings hardest, so the crust is heavy at
    each front edge and thins towards the back of the tread; it is scored by drag streaks,
    broken by bare patches and ragged at its sides. On the floor it is one continuous smear."""
    cols = int(round(half * 2.1 / dt))
    rows = int(total / ds) + 1
    hits = []
    for i in range(rows):
        s = i * ds
        centre, d = at(s)
        side = d.cross(UP).normalized()
        hits.append([(drop(tree, centre + side * (j * dt), ztop), s, j * dt, d)
                     for j in range(-cols, cols + 1)])
    width = len(hits[0])
    ahead = [[None] * width for _ in range(rows)]
    for j in range(width):
        nxt = None
        for i in range(rows - 1, -1, -1):
            a, b = hits[i][j][0], hits[i + 1][j][0] if i + 1 < rows else None
            if a and b and a[0].z - b[0].z > 0.03:
                nxt = hits[i][j][1]
            ahead[i][j] = None if nxt is None else nxt - hits[i][j][1]

    grid = []
    for i in range(rows):
        row = []
        for j in range(width):
            hit, s, t, d = hits[i][j]
            if hit is None:
                row.append(None)
                continue
            loc, normal = hit
            pool = max([math.exp(-((s - p) / 0.22) ** 2) for p in pools] or [0.0])
            edge = (half * (0.78 + 0.3 * (0.5 + 0.5 * _n(s * 0.9, seed)) + 0.45 * pool)
                    + 0.04 * _n(s * 9.0, seed + 1.3))
            streak = _n(t * 70.0, s * 5.0, seed + 2)  # stretched along the drag
            r = (abs(t) / max(edge, 0.05) + 0.07 * _n(loc.x * 14, loc.y * 14, seed + 2)
                 + 0.12 * streak)
            lateral = max(0.0, 1.0 - r ** 3)
            a = ahead[i][j]
            near = 0.75 if a is None or a > 0.5 else math.exp(-a / 0.16)
            drag = min(1.0, max(0.0, 0.55 + 0.45 * _n(t * 38.0, s * 0.8, seed + 5)
                                + 0.3 * _n(t * 120.0, s * 2.0, seed + 6)))
            patch = 0.5 + 0.5 * _n(loc.x * 11, loc.y * 11, seed + 4)
            cover = lateral * (0.6 + 0.4 * near) * (0.6 + 0.4 * drag) * (0.7 + 0.6 * patch)
            cover += 0.18 * lateral * _n(t * 90.0, s * 7.0, seed + 12)  # scraped lines
            cover += 0.35 * pool * lateral
            lump = max(0.0, _n(loc.x * 26, loc.y * 26, seed + 3) - 0.45)
            h = 0.0003 + 0.0026 * min(cover, 1.2) + 0.004 * lump * lateral + 0.0015 * pool
            row.append((loc, normal, h, cover > 0.3, s, t, d, cover, r))
        grid.append(row)

    thin = bm.verts.layers.float.get("incelik") or bm.verts.layers.float.new("incelik")
    cov = bm.verts.layers.float.get("kaplama") or bm.verts.layers.float.new("kaplama")
    verts = [[None] * len(grid[0]) for _ in grid]
    for i, row in enumerate(grid):
        for j, cell in enumerate(row):
            if cell and cell[8] < 1.25:
                loc, normal, h = cell[0], cell[1], cell[2]
                verts[i][j] = bm.verts.new(loc + normal * h)
                verts[i][j][cov] = cell[7]
                verts[i][j][thin] = max(0.0, min(1.0, 1.05 - (h - 0.0003) / 0.0034
                                                 + 0.25 * _n(loc.x * 40, loc.y * 40, seed + 13)
                                                 + 0.35 * _n(cell[5] * 55, cell[4] * 2.5, seed + 16)))
    for i in range(rows - 1):
        for j in range(len(grid[0]) - 1):
            quad = (verts[i][j], verts[i][j + 1], verts[i + 1][j + 1], verts[i + 1][j])
            if all(quad) and max(v[cov] for v in quad) > 0.15:
                zs = [v.co.z for v in quad]
                if max(zs) - min(zs) < 0.02:
                    bm.faces.new(quad)

    edges = []
    for i in range(rows - 1):
        for j in range(len(grid[0])):
            a, b = grid[i][j], grid[i + 1][j]
            if not (a and b and a[3]) or a[0].z - b[0].z < 0.03:
                continue
            lo, hi = a[4], b[4]
            for _ in range(10):
                mid = (lo + hi) / 2
                c, d = at(mid)
                hit = drop(tree, c + d.cross(UP).normalized() * a[5], ztop)
                if hit and abs(hit[0].z - a[0].z) < 0.01:
                    lo = mid
                else:
                    hi = mid
            c, d = at(lo)
            top = drop(tree, c + d.cross(UP).normalized() * a[5], ztop)
            if top is None:
                continue
            under, _, _, _ = tree.ray_cast(top[0] - d * 0.012 + DOWN * 0.003, DOWN)
            if under is None or top[0].z - under.z > 0.2:
                continue
            edges.append((j, top[0], under.z, a[2], d, c, a[5], a[7]))
    return edges


def curtains(bm, rng, edges, seed):
    """Crust running over each nosing and down the front of the tread, with dried drips."""
    thin = bm.verts.layers.float.get("incelik") or bm.verts.layers.float.new("incelik")
    cov = bm.verts.layers.float.get("kaplama") or bm.verts.layers.float.new("kaplama")
    by_lip = {}
    for j, top, under_z, h, d, _, _, c in edges:
        by_lip.setdefault((round(top.z, 2), j), (top, under_z, h, d, c))
    columns = {}
    for (lip, j), (top, under_z, h, d, c) in by_lip.items():
        # How far the flow ran down the face: smooth along the nosing, a few long tongues.
        run = min(1.0, max(0.0, 0.45 + 0.55 * _n(top.x * 22, top.y * 22, seed + 8)
                           + 0.35 * _n(top.x * 75, top.y * 75, seed + 7)))
        reach = 1.0 if run > 0.85 else 0.5
        bottom = under_z - 0.001
        out = d * 0.0009
        ring = [top + UP * h, top + out * 0.7 + UP * h * 0.6 + d * 0.0015]
        for k in range(1, 8):
            z = top.z - 0.004 - (top.z - 0.004 - bottom) * k / 7
            ring.append(Vector((top.x, top.y, z)) + out * (1.0 - 0.06 * k) + d * 0.002)
        columns[(lip, j)] = [bm.verts.new(p) for p in ring]
        for k, vert in enumerate(columns[(lip, j)]):
            depth = k / (len(ring) - 1)
            vert[cov] = c * (0.85 + 0.3 * run) - max(0.0, depth - run) * 2.5
            vert[thin] = min(1.0, 0.45 + 0.4 * depth
                             + 0.3 * abs(_n(top.x * 45, vert.co.z * 45, seed + 14)))
        if reach > 0.97 and rng.random() < 0.06:
            length = min(0.03, 0.004 + rng.expovariate(1 / 0.008))
            r = rng.uniform(0.003, 0.005)
            start = Vector((top.x, top.y, bottom)) + d * (0.002 + r)
            steps = 7
            pts = [start + DOWN * (length * k / steps) for k in range(steps + 1)]
            radii = [r * (1.0 - 0.55 * k / steps) for k in range(steps + 1)]
            radii[-2] = r * 0.75  # the dried bead at the end
            rings = tube(bm, pts, radii, 6, rng, wobble=0.15, cap_base=False)
            for ring in rings:
                for vert in ring:
                    vert[cov] = 1.0
            tip =min((e.other_vert(rings[-1][0]) for e in rings[-1][0].link_edges),
                      key=lambda v: v.co.z)
            tip[cov] = 1.0
    for (lip, j), col in columns.items():
        nxt = columns.get((lip, j + 1))
        if nxt is None:
            continue
        for k in range(len(col) - 1):
            bm.faces.new((col[k], nxt[k], nxt[k + 1], col[k + 1]))


def _capsule(u, v, a, b, radius):
    ab = (b[0] - a[0], b[1] - a[1])
    ap = (u - a[0], v - a[1])
    f = max(0.0, min(1.0, (ap[0] * ab[0] + ap[1] * ab[1]) / (ab[0] ** 2 + ab[1] ** 2)))
    dist = math.hypot(ap[0] - ab[0] * f, ap[1] - ab[1] * f)
    return max(0.0, min(1.0, (radius - dist) / 0.003 + 0.5))


def hand(u, v, palm_down=True):
    """An adult palm-down handprint: palm centre at the origin, fingers towards +v (~19 cm).
    Without the palm it is the four fingertips of a clawing hand."""
    palm = math.hypot(u / 0.043, v / 0.052)
    m = max(0.0, min(1.0, (1.0 - palm) / 0.08 + 0.5)) if palm_down else 0.0
    if not palm_down:
        for fu, length in ((-0.029, 0.060), (-0.010, 0.074), (0.010, 0.071), (0.028, 0.056)):
            tip = (fu * 1.5, 0.042 + length)
            m = max(m, _capsule(u, v, (tip[0], tip[1] - 0.03), tip, 0.011))
        return m
    for fu, length, spread in ((-0.029, 0.060, -0.008), (-0.010, 0.074, -0.003),
                               (0.010, 0.071, 0.002), (0.028, 0.056, 0.007)):
        m = max(m, _capsule(u, v, (fu, 0.042), (fu + spread, 0.042 + length), 0.0088))
    m = max(m, _capsule(u, v, (0.036, -0.012), (0.072, 0.030), 0.0105))
    hollow = math.hypot((u - 0.004) / 0.026, (v - 0.008) / 0.03)
    if hollow < 1.0 and v < 0.04:
        m *= 0.35 + 0.65 * hollow  # the palm's hollow barely touches
    return m


def handprint(bm, tree, rng, centre, d, mirror, ztop, seed, smear, palm_down=True):
    """One smeared print raycast onto the surface; fingers along d, the smear behind it."""
    angle = rng.uniform(-0.35, 0.35)
    fv = Vector((d.x * math.cos(angle) - d.y * math.sin(angle),
                 d.x * math.sin(angle) + d.y * math.cos(angle), 0.0)).normalized()
    fu = fv.cross(UP).normalized() * (-1 if mirror else 1)
    step = 0.003
    thin = bm.verts.layers.float.get("incelik") or bm.verts.layers.float.new("incelik")
    cov = bm.verts.layers.float.get("kaplama") or bm.verts.layers.float.new("kaplama")
    us = [k * step for k in range(int(-0.06 / step), int(0.09 / step) + 1)]
    vs = [k * step for k in range(int((-0.07 - smear) / step), int(0.14 / step) + 1)]
    grid = []
    for v in vs:
        row = []
        for u in us:
            m = 0.0
            steps = max(8, int(smear / 0.012))
            for k in range(steps + 1):
                back = smear * k / steps
                fade = (1.0 - k / (steps + 1)) ** 0.8 * (0.55 + 0.45 * _n(u * 70, seed + k))
                m = max(m, hand(u, v + back, palm_down) * (1.0 if k == 0 else fade))
            m *= 0.45 + 0.75 * (0.5 + 0.5 * _n(u * 55, v * 55, seed + 9))
            m *= 0.7 + 0.45 * (0.5 + 0.5 * _n(u * 160, v * 30, seed + 10))
            if m < 0.12:
                row.append(None)
                continue
            hit = drop(tree, centre + fu * u + fv * v, ztop)
            vert = bm.verts.new(hit[0] + hit[1] * (0.0003 + 0.0011 * m)) if hit else None
            if vert:
                vert[thin] = max(0.0, min(1.0, 1.0 - 0.8 * m))
                vert[cov] = m
            row.append(vert)
        grid.append(row)
    for i in range(len(grid) - 1):
        for j in range(len(us) - 1):
            quad = (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])
            if all(quad):
                zs = [p.co.z for p in quad]
                if max(zs) - min(zs) < 0.01:
                    bm.faces.new(quad)


def build(parent_collection=None, seed=1, path=None, targets=None, width=0.34, hands=4,
          hand_offset=0.17, marks=(), name="Suruklenme"):
    """path: world points from the top of the drag down the stair, onto the floor and into the
    dark (at least two; the band follows their horizontal line). targets: the treads and the
    floor it lies on (not the stringers). hands: smeared prints, alternating sides, their palm
    centres hand_offset from the band's centre line: keep them inside the free tread width,
    where they lie half on the crust and half on bare wood. marks: more prints anywhere on the
    path, each (fraction of its length, side +1 or -1, "el" for a smeared palm print or
    "tirnak" for four fingertips clawed along the floor); put them where the camera sees."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    tree = surface(targets)
    ztop = max(p[2] for p in path) + 1.0
    at, total = _sampler(path)
    half = width / 2
    mat = crust_material("Sahne_Kurumus_Kan_Camur", CRUST, MID, MUD)

    bm = bmesh.new()
    flat = [Vector((p[0], p[1], 0.0)) for p in path]
    corners, run = [], 0.0
    for a, b, c in zip(flat, flat[1:], flat[2:]):
        run += (b - a).length
        if (b - a).normalized().dot((c - b).normalized()) < 0.95 or b == flat[1]:
            corners.append(run)  # where the body stopped: the stair's foot and each turn
    edges = band(bm, tree, at, total, half, seed, ztop, pools=corners)
    curtains(bm, rng, edges, seed)
    trail = finish(name, bm, collection, mat, TAG)
    tree = surface(list(targets) + [trail])

    by_lip = {}
    for e in sorted(edges, key=lambda e: abs(e[6])):
        by_lip.setdefault(round(e[1].z, 2), e)
    lips = [by_lip[z] for z in sorted(by_lip, reverse=True)]
    bm = bmesh.new()
    if lips and hands:
        chosen = [lips[int(k * (len(lips) - 1) / max(hands - 1, 1))] for k in range(hands)]
        for k, (_, top, _, _, d, line, _, _) in enumerate(chosen):
            side = 1 if k % 2 == 0 else -1
            across = d.cross(UP).normalized()
            offset = hand_offset + rng.uniform(-0.02, 0.02)
            centre = line + across * (side * offset) - d * rng.uniform(0.11, 0.14)
            handprint(bm, tree, rng, centre, d, side < 0, ztop, seed + 11 * k,
                      rng.uniform(0.05, 0.12))
    for k, (fraction, side, kind) in enumerate(marks):
        line, d = at(total * fraction)
        across = d.cross(UP).normalized()
        offset = half + rng.uniform(0.02, 0.08)
        if kind == "tirnak":
            centre = line + across * (side * offset)
            handprint(bm, tree, rng, centre, -d, side > 0, ztop, seed + 31 * k,
                      rng.uniform(0.3, 0.45), palm_down=False)
        else:
            centre = line + across * (side * (offset + 0.04))
            handprint(bm, tree, rng, centre, d, side < 0, ztop, seed + 31 * k,
                      rng.uniform(0.06, 0.14))
    prints = finish(name + "_el_izleri", bm, collection, mat, TAG)
    prints.data.materials.clear()
    prints.data.materials.append(crust_material("Sahne_Kan_El_Izi", CRUST, PRINT, MUD))
    return [trail, prints]
