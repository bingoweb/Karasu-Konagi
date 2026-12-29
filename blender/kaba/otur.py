"""How what lies and grows in the wood stands on the ground that is really under it (user, 2026-12-27: its place comes from physics, never from the eye).

A stone, a log, a branch is a heavy body on soft soil: it sinks and rolls until the soil bears its weight and nothing turns it any more (`Body.rest`). The
soil gives way like a spring, up to the pressure it can bear at all: a thin branch goes straight in, a broad stone hardly; and a twig that would have to
carry a whole tree snaps. What lies in the lake is pressed up by the water as well, on every bit of its skin as the depth has it. What has roots does not move; it
stands so deep that nowhere round its foot daylight shows under it (`how_deep`). `seat_wood` does this for all that the builders of the wood have set
down, once everything is there; `run_aground` for the trunks the lake has carried. What has fallen loose on the shore is the work of dusur.py.
"""
import math
import random
import re

import bmesh
import bpy
import numpy as np
from kaba.yatik import Pile
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

SPRING, BEARS = 1.5e6, 1.5e5  # N/m3 and N/m2: leaf mould over loam gives way by 7 mm under 10 kPa, and breaks under 150
STIFF, CRUSHED = 5e8, 5e6  # the same of what lies there already: wood on wood gives way by less than a millimetre, and is bruised under 5 MPa
SNAPS = 4.8e8  # N/m2 times (thickness / reach)2: harder than that nothing can press on a dead branch before it breaks (30 MPa in bending)
WOOD, STONE, EARTH = 550.0, 2600.0, 900.0  # kg/m3: a branch that has lain in the wet, rock, soil full of roots and holes
LIFT = 9810.0  # N/m3: how the water's push grows with the depth
# what lies loose, and how much of its height has gone under: worms bury a stone by two millimetres a year, and roots washed free are still half in the soil
LIES = {"dead_branches_qjuwd": (WOOD, 0.0), "dry_branches_medium_01": (WOOD, 0.0), "bark_debris_01": (WOOD, 0.0), "rock_07": (STONE, 0.15), "rock_09": (STONE, 0.15),
        "boulder_01": (STONE, 0.15), "pine_roots": (WOOD, 0.4)}
ROWS = {"shrub_01": (4, 7), "shrub_04": (2, 4)}  # these scans are single sprouts in a row: so many of them make a patch
SHEETS = ("ZEMIN_orman", "YOL_eski_araba_yolu", "SURUNME_toprak", "KIYI_toprak", "SEKI_ust", "MEZAR_toprak", "SAPEL_toprak")
WOODS = ("ORMAN", "ORMAN_BOLGELER", "YOL_otlar", "YOL_taban")
ROUND = 24  # so many ways one looks at the foot of a tree
CELL = 0.05


def turned(x, y):
    """A small turn about two level axes."""
    a = math.hypot(x, y)
    if a < 1e-12:
        return np.eye(3)
    k = np.array(((0, 0, y), (0, 0, -x), (-y, x, 0))) / a
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def skin(me):
    """Its points and its triangles."""
    me.calc_loop_triangles()
    v, t = np.empty((len(me.vertices), 3), np.float32), np.empty((len(me.loop_triangles), 3), np.int32)
    me.vertices.foreach_get("co", v.ravel())
    me.loop_triangles.foreach_get("vertices", t.ravel())
    return v.astype(float), t


def closed(v, t):
    """The same with every rim closed: a trunk that was scanned where it lay is open underneath, and water would push only on what is there."""
    at, same = np.unique(v.round(5), axis=0, return_inverse=True)  # seams of its picture are no rims
    e = same.ravel()[t][:, ((0, 1), (1, 2), (2, 0))].reshape(-1, 2)
    e = e[e[:, 0] != e[:, 1]]
    key = np.sort(e, axis=1) @ (len(at), 1)
    _, first, many = np.unique(key, return_inverse=True, return_counts=True)
    way = np.bincount(first, np.where(e[:, 0] < e[:, 1], 1, -1))  # an edge between two faces is gone along once each way
    rim = e[(many[first] == 1) & (way[first] != 0)]
    whose = np.arange(len(at))
    while (whose[rim[:, 0]] != whose[rim[:, 1]]).any():
        low = whose[rim].min(1)
        np.minimum.at(whose, rim[:, 0], low)
        np.minimum.at(whose, rim[:, 1], low)
    loops, of = np.unique(whose[rim[:, 0]], return_inverse=True)
    weight = np.linalg.norm(at[rim[:, 0]] - at[rim[:, 1]], axis=1)
    middle = np.stack([np.bincount(of, weight * at[rim].mean(1)[:, k]) for k in range(3)], 1) / np.bincount(of, weight)[:, None]
    return np.concatenate([at, middle]), np.concatenate([same.ravel()[t], np.stack([rim[:, 1], rim[:, 0], len(at) + of], 1)]), len(loops)


def strewn(v, t, many):
    """So many points over its skin, and on which triangle each lies."""
    a, b, c = (v[t[:, k]] for k in range(3))
    area, rng = np.linalg.norm(np.cross(b - a, c - a), axis=1), np.random.default_rng(1)
    k = np.minimum(np.searchsorted(np.cumsum(area), rng.random(many) * area.sum()), len(area) - 1)
    p, q = rng.random((2, many, 1))
    p, q = np.where(p + q > 1, 1 - p, p), np.where(p + q > 1, 1 - q, q)
    return a[k] + p * (b[k] - a[k]) + q * (c[k] - a[k]), k


def yields(deep, arm, spring, most, load, stiff, reach, enough):
    """How far a body goes (up, and round two axes) until what is under it bears its load. deep: how deep each point is in; arm: how far each one goes with it;
    spring, most: how hard it is pressed back per metre, and at most. Newton's way down to the least energy, never farther than that still falls and never
    out of reach. Gives back the way, the forces and how firmly they hold it."""
    go = np.zeros(3)

    def met(go):
        f = np.clip(spring * (deep - go @ arm), 0, most)
        return f, arm @ f + load - stiff @ go

    for _ in range(60):
        f, pull = met(go)
        bears = (arm * (spring * ((f > 0) & (f < most)))) @ arm.T + stiff
        if np.abs(pull).max() < enough:
            break
        step = np.linalg.solve(bears + np.eye(3) * 1e-9 * np.trace(bears), pull)
        if step @ pull <= 0:  # water can want to turn it over: then simply after the force
            step = pull * reach / np.abs(pull).max()
        step *= min(1.0, 2 * reach / np.abs(step).max())
        lo, hi = 0.0, 1.0
        if met(go + step)[1] @ step < 0:
            for _ in range(12):
                far = (lo + hi) / 2
                lo, hi = (far, hi) if met(go + far * step)[1] @ step > 0 else (lo, far)
        go = go + hi * step
        if np.abs(go).max() > reach:
            go *= reach / np.abs(go).max()
            f, pull = met(go)
            break
    return go, f, bears


class Body:
    """A mesh as the ground feels it: points strewn over its skin, which way the skin looks there, its middle of weight and what it weighs.
    thin: its thin parts snap before they carry the rest."""

    def __init__(self, v, t, heavy, points=1400, thin=False):
        """points: how many; none: one on every triangle, as water wants it, whose pushes from all sides must cancel out."""
        a, b, c = (v[t[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        size = np.maximum(np.linalg.norm(n, axis=1), 1e-15)
        area, box = size / 2, np.ptp(v, axis=0)
        litre = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        full = litre.sum()
        if 0.01 * box.prod() < abs(full) < 1.001 * box.prod():  # a closed skin
            self.middle, self.kg = (litre[:, None] * (a + b + c) / 4).sum(0) / full, heavy * abs(full)
            n = n * math.copysign(1.0, full)
        else:  # an open scan: its skin tells where its weight is, a tenth of its box how much
            self.middle, self.kg = (area[:, None] * (a + b + c) / 3).sum(0) / area.sum(), heavy * 0.1 * float(np.maximum(box, 0.01).prod())
        k = np.arange(len(t))
        if points:
            p, k = strewn(v, t, points)
            self.p, self.n, self.a = p - self.middle, n[k] / size[k, None], np.full(points, area.sum() / points)
        else:
            self.p, self.n, self.a = (a + b + c) / 3 - self.middle, n / size[:, None], area
        most = np.full(len(t), BEARS)
        if thin:
            tree, reach, way = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True), np.linalg.norm(self.p, axis=1).max(), n / size[:, None]
            thick = [tree.ray_cast(Vector(p), Vector(-w))[3] or reach for p, w in zip((a + b + c) / 3 - 1e-4 * way, way, strict=True)]
            most = np.minimum(BEARS, SNAPS * (np.array(thick) / reach) ** 2)
        self.most, self.v, self.t = most[k], v - self.middle, t[most >= BEARS]  # what lies on it lies on what does not snap

    def with_(self, other, place):
        """Both as one body. place: how the other's mesh is turned, sized and set in this one's."""
        out, m = object.__new__(Body), np.array(place)
        size, at = float(np.linalg.norm(m[:3, 0])), m[:3, 3]
        turn, kg = m[:3, :3] / size, other.kg * size ** 3
        out.kg, there = self.kg + kg, size * other.middle @ turn.T + at
        out.middle = (self.kg * self.middle + kg * there) / out.kg
        out.p = np.concatenate([self.p + self.middle, size * (other.p + other.middle) @ turn.T + at]) - out.middle
        out.n, out.a, out.most = (np.concatenate(k) for k in ((self.n, other.n @ turn.T), (self.a, other.a * size ** 2), (self.most, other.most)))
        out.v = np.concatenate([self.v + self.middle, size * (other.v + other.middle) @ turn.T + at]) - out.middle
        out.t = np.concatenate([self.t, other.t + len(self.v)])
        return out

    def bears(self, size, cell):
        """Points over all of it that bears something, close enough that seen from above no cell of that size is left out."""
        v = self.v * size
        a, b, c = (v[self.t[:, k]] for k in range(3))
        return strewn(v, self.t, math.ceil(2 * np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / cell ** 2))[0]

    def rest(self, turn, size, at, ground, turns=300, water=None, hard=None):
        """turn: how it comes down; size: along its own axes; at: over which place its middle comes to lie; ground(p): how high it is at many places; water:
        how high the lake stands; hard(p): where it is not the soil that bears it. Gives back how it lies: the turn, the place of its middle, what is left of
        forces against its weight, the way downhill under it, as long as it is steep, and whether it leans on anything hard."""
        turn, size = np.array(turn, float), np.broadcast_to(np.asarray(size, float), 3)
        p, n, grows = self.p * size, self.n / size, float(size.prod())
        a, n, force = self.a * grows ** (2 / 3), n / np.linalg.norm(n, axis=1, keepdims=True), 9.81 * self.kg * grows
        wide = float(np.sqrt((p ** 2).sum(1).mean()))
        r = p @ turn.T
        z = float((ground(r[:, :2] + at) - r[:, 2]).max())  # from where it only just touches
        reach, calm = 0.06 * wide, 0
        for _ in range(turns):
            r = p @ turn.T
            deep = ground(r[:, :2] + at) - r[:, 2] - z
            near = np.flatnonzero(deep > -reach * (1 + np.abs(r[:, :2]).sum(1) / wide))  # what can touch within one step
            x, y, h = r[near].T
            face = a[near] * np.clip(-(n[near] @ turn[2]), 0.05, 1.0)
            firm = hard(r[near, :2] + at) if hard else np.zeros(len(near), bool)
            spring, most = np.where(firm, STIFF, SPRING) * face, self.most[near] * np.where(firm, CRUSHED / BEARS, 1.0) * face
            arm, load, stiff, tips = np.stack([np.ones(len(near)), y / wide, -x / wide]), np.array((-force, 0.0, 0.0)), np.eye(3) * 1e-4 * force / wide, 0.0
            if water is not None:
                wet = np.flatnonzero(r[:, 2] + z < water)
                (u, v, w), way = r[wet].T, -(n[wet] @ turn.T).T * a[wet]
                push = LIFT * (water - z - w) * way
                load += push[2].sum(), (v * push[2] - w * push[1]).sum() / wide, (w * push[0] - u * push[2]).sum() / wide
                lever = np.stack([np.ones(len(wet)), v / wide, -u / wide])
                stiff += (lever * LIFT * way[2]) @ lever.T
                tips = -LIFT * float((((water - z) ** 2 - w ** 2) / 2 * way[2]).sum())  # what lifts it stands lower than its weight
            go, f, bears = yields(deep[near], arm, spring, most, load, stiff, reach, 1e-3 * force)
            left = float(np.abs(arm @ np.clip(spring * deep[near], 0, most) + load).max()) / force  # as it stands now
            calm = calm + 1 if left < 5e-3 or np.abs(go).max() < 1e-5 * wide else 0
            if calm > 2:
                tips = (tips - f @ h) / wide ** 2  # leaning over, its weight wanders out over what bears it
                how, which = np.linalg.eigh(bears - np.diag((0.0, tips, tips)))
                if how[0] > -0.1 * abs(tips):
                    break
                go, calm = 0.02 * wide * which[:, 0], 0  # like a pencil on its tip: the least breath, and it falls
            z += go[0]
            turn = turned(go[1] / wide, go[2] / wide) @ turn
        else:  # it still moves
            left = max(left, 1.0)
        u, _, w = np.linalg.svd(turn)
        on, e = f > 0, 0.04
        r, f, way = (p[near[on]] @ (u @ w).T)[:, :2] + at, f[on], n[near[on]] @ (u @ w).T
        slope = np.stack([ground(r + d) - ground(r - d) for d in np.array(((e, 0), (0, e)))]) / (2 * e)
        own = -way[:, :2].T / np.minimum(way[:, 2], -0.05)  # a board on an edge slides along the board, a foot on a bank along the bank
        lean = np.where((own ** 2).sum(0) < (slope ** 2).sum(0), own, slope) @ f / max(f.sum(), 1e-9)
        return u @ w, np.array((*at, z)), left, -lean, bool(firm[on].any())


class Ground:
    """How high the ground that is drawn is at many places, seen from above. Of a finely drawn sheet only what is near one of the spots is asked."""

    def __init__(self, names, spots, near=2.0):
        lo, k = spots.min(0) - near - 1, math.ceil(2 * near)
        known = np.zeros(np.ceil((np.ptp(spots, axis=0) + 2 * near + 2) * 2).astype(int) + 1, bool)
        i, j = np.unique((2 * (spots - lo)).astype(int), axis=0).T
        for a in range(-k, k + 1):
            for b in range(-k, k + 1):
                if math.hypot(a, b) <= k + 0.5:
                    known[i + a, j + b] = True
        corners, faces, n = [], [], 0
        for name in names:
            ob = bpy.data.objects.get(name)
            if not ob or ob.hide_render:
                continue
            v, t = skin(ob.data)
            m = ob.matrix_basis.copy()
            while ob.parent:  # what is hidden from the viewport does not know its own place in the world
                ob, m = ob.parent, ob.parent.matrix_basis @ ob.matrix_parent_inverse @ m
            v = v @ np.array(m.to_3x3()).T + np.array(m.translation)
            if len(t) > 400000:
                cell = np.floor(2 * (v[t[:, 0], :2] - lo)).astype(int)
                inside = ((cell >= 0) & (cell < known.shape)).all(1)
                t = t[inside][known[tuple(cell[inside].T)]]
            used, t = np.unique(t, return_inverse=True)
            corners.append(v[used])
            faces.append(t.reshape(-1, 3) + n)
            n += len(used)
        self.tree = BVHTree.FromPolygons(np.concatenate(corners).tolist(), np.concatenate(faces).tolist(), all_triangles=True)

    def __call__(self, p):
        down, out = Vector((0, 0, -1)), np.empty(len(p))
        for k, (x, y) in enumerate(p.tolist()):
            hit = self.tree.ray_cast(Vector((x, y, 90.0)), down)[0]
            out[k] = hit.z if hit else -99.0
        return out


class Floor(Pile):
    """The ground and what has come to lie on it, smooth between the middles of its cells."""

    def smooth(self, p, ask=None):
        q = (p - (self.x0, self.y0)) / self.cell - 0.5
        k = np.floor(q)
        (u, v), k = (q - k).T, (k + 0.5) * self.cell + (self.x0, self.y0)
        a, b, c, d = ((ask or self.at)(k + np.array(s) * self.cell) for s in ((0, 0), (1, 0), (0, 1), (1, 1)))
        return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v

    def bare_smooth(self, p):
        """The ground alone."""
        return self.smooth(p, self.below)

    def holds(self, p):
        """Where something lies on it."""
        return self.smooth(p) - self.bare_smooth(p) > 0.002


def foot(me, near, tall):
    """The skin of what grows close round its stem and close to its lowest point: per ring and direction only the lowest of it."""
    v = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", v.ravel())
    r = np.hypot(v[:, 0], v[:, 1])
    k = r < near
    k &= v[:, 2] < v[k, 2].min() + tall
    v, r = v[k].astype(float), r[k]
    key = np.floor(r / 0.04).astype(int) * 64 + (np.arctan2(v[:, 1], v[:, 0]) / (2 * math.pi) * 64).astype(int) % 64
    order = np.lexsort((v[:, 2], key))
    return v[order[np.unique(key[order], return_index=True)[1]]]


def how_deep(p, high, into=0.02):
    """p: the foot of what grows, round its stem; high: the ground under each of its points. How far down it has to go until its lowest is in the soil on
    every side."""
    way = ((np.arctan2(p[:, 1], p[:, 0]) + math.pi) / (2 * math.pi) * ROUND).astype(int) % ROUND
    over = p[:, 2] - high
    return max(over[way == k].min() for k in range(ROUND) if (way == k).any()) + into


def sprouts(me, name):
    """A scan of single sprouts in a row, taken apart: each a mesh of its own round its own foot."""
    v = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", v.ravel())
    e = np.empty((len(me.edges), 2), np.int64)
    me.edges.foreach_get("vertices", e.ravel())
    part = np.arange(len(v))
    while True:  # what hangs together gets one number
        new, low = part.copy(), np.minimum(part[e[:, 0]], part[e[:, 1]])
        for k in (0, 1):
            np.minimum.at(new, e[:, k], low)
        new = new[new]
        if (new == part).all():
            break
        part = new
    names, part = np.unique(part, return_inverse=True)
    low = np.full(len(names), 9.0)
    np.minimum.at(low, part, v[:, 2])
    down = v[:, 2] < v[:, 2].min() + 0.02
    at = np.sort(v[down, 0])
    middles = np.array([np.median(g) for g in np.split(at, np.flatnonzero(np.diff(at) > 0.04) + 1)])
    stems = np.flatnonzero(low < v[:, 2].min() + 0.02)
    whose, tree = {k: int(np.abs(middles - np.median(v[down & (part == k), 0])).argmin()) for k in stems}, KDTree(int(np.isin(part, stems).sum()))
    for i in np.flatnonzero(np.isin(part, stems)):
        tree.insert(v[i], int(i))
    tree.balance()
    order = np.argsort(part, kind="stable")
    for k, mine in enumerate(np.split(order, np.flatnonzero(np.diff(part[order])) + 1)):  # a leaf belongs to the stem it is nearest to
        if k not in whose:
            whose[k] = whose[part[min((tree.find(v[i])[1:] for i in mine[:: max(1, len(mine) // 12)]), key=lambda q: q[1])[0]]]
    owner, out = np.array([whose[k] for k in range(len(names))])[part], []
    for g in range(len(middles)):
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(owner != g)], context="VERTS")
        mine = v[owner == g]
        root = mine[mine[:, 2] < mine[:, 2].min() + 0.02]
        bmesh.ops.translate(bm, verts=bm.verts, vec=(*-root[:, :2].mean(0).astype(float), -float(mine[:, 2].min())))
        c = me.copy()
        bm.to_mesh(c)
        bm.free()
        c.name, c.use_fake_user = f"{name}_filiz_{g}", True
        out.append(c)
    return out


class Litter:
    """What lies on a floor, and how one thing after another comes to lie on it."""

    def __init__(self, floor):
        self.floor, self.slid, self.moved, self.restless = floor, 0, [0.0], []

    def lay(self, o, b, old, years, water=None):
        """Lets it come to rest near its place and marks what lies there now. old: how high what bears it is."""
        turn, size, rnd = np.array(o.matrix_basis.to_3x3().normalized()), np.array(o.scale), random.Random(o.name)
        home = at = (np.array(o.location) + (b.middle * size) @ turn.T)[:2]
        reach, best = float(np.linalg.norm(b.p * size, axis=1).max()), (9.0,)
        for k in range(20):
            way, place, left, down, leans = b.rest(turn, size, at, old, water=water, hard=self.floor.holds if old == self.floor.smooth else None)
            steep = float(np.hypot(*down))
            best = min(best, (max(left - 0.02, 0.0) + max(steep - 0.7, 0.0), k, way, place, leans), key=lambda q: q[:2])
            if best[0] == 0.0:  # it lies still, and friction holds it there
                break
            if k < 9 and steep > 0.7:  # it slides off, and comes to rest further down
                at = at + down / steep * max(0.08, 0.35 * min(reach, 0.6))
                self.slid += 1
            else:  # wedged against something: it has fallen beside it
                a = rnd.uniform(0, 6.283)
                at = home + np.array((math.cos(a), math.sin(a))) * rnd.uniform(0.2, 0.3 + 0.08 * k)
        rough, _, way, place, leans = best
        if rough > 0.05:
            self.restless.append(o)
        under = 0.0 if leans else min(0.12, years * float(np.ptp(b.p * size @ way[2])))  # into the soil, not into its neighbour
        spot = place - (b.middle * size) @ way.T - (0, 0, under)
        self.moved.append(float(np.linalg.norm(spot - np.array(o.location))))
        o.matrix_basis = Matrix.LocRotScale(Vector(spot), Matrix(way.tolist()), Vector(size))
        p = b.bears(size, self.floor.cell) @ way.T + place
        self.floor.put(p[:, :2], p[:, 2] - under)


def run_aground(o, bed, heavy, water):
    """A trunk the lake has carried until it touched: the water bears what it can of it, the bed the rest. Gives back how much that is, in newtons."""
    v, t, _ = closed(*skin(o.data))
    spots = v[::29] @ np.array(o.matrix_basis.to_3x3()).T + np.array(o.location)
    (x0, y0), (x1, y1) = np.floor(spots.min(0)[:2]) - 2, np.ceil(spots.max(0)[:2]) + 2
    litter, b = Litter(Floor(x0, x1, y0, y1, Ground(bed, spots[:, :2], 1.5), 0.02)), Body(v, t, heavy, 0)
    litter.lay(o, b, litter.floor.smooth, 0.0, water)
    if litter.restless:
        raise SystemExit(f"OTUR: {o.name} suda dengeye gelmiyor")
    p = (b.p * np.array(o.scale)) @ np.array(o.matrix_basis.to_3x3().normalized()).T
    p += np.array(o.location) + (b.middle * np.array(o.scale)) @ np.array(o.matrix_basis.to_3x3().normalized()).T
    n = b.n @ np.array(o.matrix_basis.to_3x3().normalized()).T
    grown = float(o.scale.x)
    return 9.81 * b.kg * grown ** 3 + float((LIFT * np.maximum(water - p[:, 2], 0) * n[:, 2] * b.a).sum()) * grown ** 2


def seat_wood(only=None):
    """Trees first, then what is heavy, then what is light: each comes to lie on the ground and on all that lay there before it. only: some things, that
    have got other ground under them."""
    things = only if only is not None else [o for c in WOODS if c in bpy.data.collections for o in bpy.data.collections[c].all_objects if o.type == "MESH" and not o.get("oturdu")]
    scan = {o.data.name: o.get("ph") or o.get("fab") for o in bpy.data.objects if o.type == "MESH" and (o.get("ph") or o.get("fab"))}

    def kind(o):
        return scan.get(re.sub(r"(_uzak|_taban_\d+)$", "", o.data.name), "")

    trees = [o for o in things if o.name.startswith("agac_") and not o.data.name.startswith("PROTO") or kind(o) == "tree_stump_02"]
    logs = [o for o in things if o.name.startswith(("taban_govde", "taban_agac"))]
    loose = [o for o in things if kind(o) in LIES and o not in logs]
    rows = [o for o in things if kind(o) in ROWS]
    along = [(o.matrix_basis @ o.data.vertices[i].co)[:2] for o in logs for i in range(0, len(o.data.vertices), max(1, len(o.data.vertices) // 80))]
    spots = np.array([o.location[:2] for o in trees + loose + rows] + along)
    if not len(spots):
        return
    ground = Ground(SHEETS, spots)
    (x0, y0), (x1, y1) = np.floor(spots.min(0)) - 4, np.ceil(spots.max(0)) + 4
    floor = Floor(x0, x1, y0, y1, ground, CELL)

    # ---- what grows
    feet, sunk, near = {}, [0.0], [o.location[:2] for o in loose] + along
    beside = KDTree(max(1, len(near)))
    for k, p in enumerate(near):
        beside.insert((*p, 0), k)
    beside.balance()
    for o in trees:
        key = o.data.name, round(o.scale.x, 1)
        if key not in feet:
            feet[key] = foot(o.data, 1.2 / o.scale.x, 0.45)
        m = np.array(o.matrix_basis)
        p = feet[key] @ m[:3, :3].T
        at = p[:, :2] + m[:2, 3]
        high = ground(at)
        z = max(min(-how_deep(p, high), o.location.z), float(np.median(high)) - 0.45)
        sunk.append(o.location.z - z)
        o.location.z, o["koklu"] = z, True
        if near and beside.find((*o.location[:2], 0))[2] < 2.0:
            floor.put(at, p[:, 2] + z)

    # ---- what lies
    bodies, litter = {}, Litter(floor)

    def body(o):
        if o.data.name not in bodies:
            heavy = LIES.get(kind(o), (WOOD,))[0]
            crown = o.name.startswith("taban_agac")  # its branches are thin, and far apart
            bodies[o.data.name] = Body(*skin(o.data), heavy, 12000 if crown else 3000 if o in logs else 800 if heavy == STONE else 240, crown)
        return bodies[o.data.name]

    plates = {o["agaci"]: o for o in bpy.data.objects if o.get("agaci")}
    for o in sorted(logs, key=lambda o: -body(o).kg * o.scale.x ** 3):
        q = plates.get(o.name)
        if q:  # the plate of roots it tore out of the soil hangs on it: they came down as one
            home = o.matrix_basis.inverted() @ q.matrix_basis
            litter.lay(o, body(o).with_(Body(*skin(q.data), EARTH, 4000), home), floor.smooth, 0.04)
            q.matrix_basis = o.matrix_basis @ home
        else:
            litter.lay(o, body(o), floor.smooth, 0.12)
    for o in sorted(loose, key=lambda o: -body(o).kg * o.scale.x ** 3):
        litter.lay(o, body(o), floor.smooth, LIES[kind(o)][1])
    print("OTUR", len(trees), "ağacın kökü toprağa indi: ortanca", round(1000 * float(np.median(sunk))), "en çok", round(1000 * max(sunk)), "mm;", len(logs), "kütük,", len(loose),
          "taş ve dal ağırlığıyla yerini buldu: ortanca", round(1000 * float(np.median(litter.moved))), "en çok", round(1000 * max(litter.moved)), "mm oynadı,", litter.slid, "kez kaydı; dengeye gelmeyen", len(litter.restless), [o.name for o in litter.restless[:12]], flush=True)

    # ---- sprouts that stood in a row like soldiers
    apart, made = {}, 0
    for o in rows:
        what, rnd, at, size = kind(o), random.Random(o.name), np.array(o.location[:2]), o.scale.x
        if what not in apart:
            apart[what] = sprouts(next(q for q in bpy.data.objects if q.type == "MESH" and q.get("ph") == what).data, what)
        for k in range(rnd.randint(*ROWS[what])):
            q = o if k == 0 else o.copy()
            if k:
                q.name = f"{o.name}_f{k}"
                for c in o.users_collection:
                    c.objects.link(q)
            here = at + (rnd.gauss(0, 0.26), rnd.gauss(0, 0.26)) if k else at
            q.data, grown = rnd.choice(apart[what]), size * rnd.uniform(0.7, 1.1)
            q.location, q.scale = (*here, float(ground(here[None])[0]) - 0.012), (grown, grown, grown)
            q.rotation_euler = rnd.gauss(0, 0.08), rnd.gauss(0, 0.08), rnd.uniform(0, 6.283)
            q["oturdu"], made = True, made + 1
    for o in things:
        o["oturdu"] = True
    if rows:
        print("OTUR", len(rows), "sıra filiz", made, "ayrı filize ayrıldı", flush=True)
