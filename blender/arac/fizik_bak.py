"""What in a built scene hangs in the air, goes through another thing, would tip over or shines without a lamp (user, 2026-12-27: real physics
everywhere). It only looks.

blender -b <scene.blend> -P blender/arac/fizik_bak.py -- <out.txt> [--yalniz=PREFIX,…] [--haric=PREFIX,…] [--toprak=PREFIX,…] [--su=PREFIX,…] [--butun=PREFIX+PREFIX,…] [--goster=PREFIX,…]

Every mesh is asked at points strewn over it how far they lie from the surfaces round it, and on which side. Things that touch hold each other; what
no chain of touching joins to the ground hangs (HAVADA), with the gap under it, unless it reaches into water (--su) and floats there. Two things whose faces
cut each other go through one another (ICINDE); the depth is how far the smaller part of either stands behind the other there, and how many do so by less than
a finger's breadth is said (AZ_ICINDE). What presses a thing where it is touched, straight or as far aside as friction lets it, has to be able to carry
its whole weight without turning it; else it tips or slides (DEVRILIR), or lies still only under the weight of what lies on it (YUK_ALTINDA). Into earth
everything may sink; what is one thing in many parts (--butun) may be built into itself; water, mist and plants hold nobody, and how much was not asked,
or not weighed, is said (BAKILMADI). What only one view shows has to be named (--goster). A light needs something that one sees burn within a hand of it, or the sky (KAYNAKSIZ).
"""
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
FLAGS = dict(a[2:].split("=", 1) for a in ARGS if a.startswith("--"))
ONLY, NOT, MORE, WET, SHOWN = (tuple(w for w in FLAGS.get(k, "").split(",") if w) for k in ("yalniz", "haric", "toprak", "su", "goster"))
WHOLE = [tuple(w.split("+")) for w in FLAGS.get("butun", "").split(",") if w]
EARTH = ("ZEMIN", "YOL_eski", "YOL_kenar", "KIYI_toprak", "KIYI_camur", "KIYI_don_camur", "KIYI_yol", "ARKA_toprak", "MEZAR_toprak", "SURUNME", "SAPEL_yol", "SAPEL_toprak", "teras", "TERAS", *MORE)
# no one leans on what has one of these words in its name
AIR = {"sis", "su", "gol", "gok", "isik", "golge", "yaprak", "cim", "ot", "duman", "sky", "alev", "ziyaretci", "pus", "turba"}
NEAR, DEEP, POINTS = 0.004, 0.012, 160
BEARS = 0.010  # as far off its neighbour's skin as dusur.py's shapes may leave it: four millimetres each, and the engine's one between them
RUB = 0.7  # wood on mud and on wood; stone on stone holds better


class Shape:
    def __init__(self, me):
        self.v = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get("co", self.v.ravel())
        me.calc_loop_triangles()
        self.t = np.empty((len(me.loop_triangles), 3), np.int32)
        me.loop_triangles.foreach_get("vertices", self.t.ravel())
        a, b, c = (self.v[self.t[:, k]] for k in range(3))
        self.low, self.high = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        self.area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        self.middle = ((a + b + c) / 3 * self.area[:, None]).sum(0) / max(self.area.sum(), 1e-12)
        self._tree = None

    def tree(self):
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.v.tolist(), self.t.tolist(), all_triangles=True)
        return self._tree


SHAPES = {}


class Thing:
    def __init__(self, ob, dg):
        self.name, self.turn = ob.name, np.array(ob.matrix_world, float)
        key = ob.data.name if ob.type == "MESH" and not ob.modifiers else f"*{ob.name}"
        if key not in SHAPES:
            SHAPES[key] = Shape(ob.data if key == ob.data.name else ob.evaluated_get(dg).to_mesh())
        self.shape = SHAPES[key]
        self.back = np.linalg.inv(self.turn)
        v = self.world(self.shape.v)
        self.low, self.high = v.min(0), v.max(0)
        self.feet = v[np.argpartition(v[:, 2], min(60, len(v) - 1))[:60]]
        self.earth, self.rooted = ob.name.startswith(EARTH), bool(ob.get("koklu"))
        self.of = next((k for k, w in enumerate(WHOLE) if ob.name.startswith(w)), None)

    def world(self, p):
        return p @ self.turn[:3, :3].T + self.turn[:3, 3]

    def within(self, lo, hi):
        """Its faces that reach into a box."""
        s = self.shape
        corner = np.array([[(lo, hi)[k >> a & 1][a] for a in range(3)] for k in range(8)]) @ self.back[:3, :3].T + self.back[:3, 3]
        return np.flatnonzero(((s.low <= corner.max(0)) & (s.high >= corner.min(0))).all(1))

    def strewn(self, lo, hi, rng, n=POINTS):
        """Points of its surface within a box."""
        s, k = self.shape, self.within(lo, hi)
        if not len(k):
            return np.empty((0, 3))
        k = k[np.minimum(np.searchsorted(np.cumsum(s.area[k]), rng.random(2 * n) * s.area[k].sum()), len(k) - 1)]
        a, b = rng.random((2, len(k), 1))
        a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
        p, q, r = (s.v[s.t[k, i]] for i in range(3))
        p = np.concatenate([self.feet, self.world(p + a * (q - p) + b * (r - p))])
        return p[((p > lo) & (p < hi)).all(1)]


def asked(p, b):
    """Of points: how far from b (behind its surface less than nothing), whether b is straight before them, not its rim, and which way b looks there."""
    find = b.shape.tree().find_nearest
    near = [find(q) for q in (p @ b.back[:3, :3].T + b.back[:3, 3]).tolist()]
    on, way = (np.array([k[i] for k in near], float).reshape(-1, 3) for i in (0, 1))
    way = way @ b.back[:3, :3]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    from_it = p - b.world(on)
    far, along = np.linalg.norm(from_it, axis=1), (from_it * way).sum(1)
    return np.where(along >= 0, far, -far), np.abs(along) > 0.96 * far, way


def cut(a, b, lo, hi):
    """Where faces of a and b go through each other: the box round it, or nothing."""
    if len(k := a.within(lo, hi)) > len(b.within(lo, hi)):
        return cut(b, a, lo, hi)
    if not len(k):
        return None
    p = a.world(a.shape.v[a.shape.t[k]].reshape(-1, 3))
    small = BVHTree.FromPolygons((p @ b.back[:3, :3].T + b.back[:3, 3]).tolist(), np.arange(len(p)).reshape(-1, 3).tolist(), all_triangles=True)
    if not (hits := small.overlap(b.shape.tree())):
        return None
    i, j = np.array(hits).T
    p, q = p.reshape(-1, 3, 3)[i], b.world(b.shape.v[b.shape.t[j]].reshape(-1, 3)).reshape(-1, 3, 3)
    return np.maximum(p.min(1), q.min(1)).min(0), np.minimum(p.max(1), q.max(1)).max(0)


def meet(a, b, rng):
    """How near a comes to b, and where b can bear it: the places, and which way it presses there."""
    lo, hi = np.maximum(a.low, b.low) - BEARS, np.minimum(a.high, b.high) + BEARS
    p = a.strewn(lo, hi, rng)
    if not len(p):
        return 9.0, np.empty((0, 6))
    d, _, way = asked(p, b)
    near = np.abs(d).min()
    if NEAR < near < 0.06:  # ask again round the nearest place
        q = p[np.abs(d).argmin()]
        more = a.strewn(np.maximum(lo, q - 2 * near), np.minimum(hi, q + 2 * near), rng)
        if len(more):
            e, _, look = asked(more, b)
            p, d, way = np.concatenate([p, more]), np.concatenate([d, e]), np.concatenate([way, look])
    on = np.abs(d) < BEARS
    return np.abs(d).min(), np.concatenate([p, way], 1)[on]


def carries(places, middle):
    """How much of its weight is left over when it is pressed at these places as well as it can be, straight and by friction (Lawson and Hanson's least
    squares without negative numbers: nothing pulls)."""
    if len(places) > 90:
        places = places[np.linspace(0, len(places) - 1, 90).astype(int)]
    p, way = places[:, :3] - middle, places[:, 3:]
    side = np.cross(way, np.where(np.abs(way[:, :1]) < 0.9, (1.0, 0, 0), (0, 1.0, 0)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    turn = np.arange(6) * math.pi / 3
    push = way[:, None] + RUB * (np.cos(turn)[:, None] * side[:, None] + np.sin(turn)[:, None] * np.cross(way, side)[:, None])
    push = (push / math.hypot(1, RUB)).reshape(-1, 3)
    each = np.concatenate([push, np.cross(np.repeat(p / max(np.linalg.norm(p, axis=1).max(), 1e-3), 6, axis=0), push)], 1).T
    weight, much, used = np.array((0, 0, 1.0, 0, 0, 0)), np.zeros(each.shape[1]), np.zeros(each.shape[1], bool)
    for _ in range(100):
        helps = np.where(used, 0, each.T @ (weight - each @ much))
        if helps.max() < 1e-4:
            break
        used[helps.argmax()] = True
        while True:
            want = np.zeros(len(much))
            want[used] = np.linalg.lstsq(each[:, used], weight, rcond=None)[0]
            pulls = used & (want <= 0)
            if not pulls.any():
                break
            much += (much[pulls] / np.maximum(much[pulls] - want[pulls], 1e-12)).min() * (want - much)
            used &= much > 1e-9
            much[~used] = 0
        much = want
    return float(np.linalg.norm(weight - each @ much))


def behind(a, b, box, rng):
    """How far the smaller part of a stands behind b where they cut each other."""
    p = a.strewn(box[0] - 0.03, box[1] + 0.03, rng)
    if not len(p):
        return 0.0
    d, straight, _ = asked(p, b)
    return min(d[straight].max(initial=0), -d[straight].min(initial=0))


def burns(m):
    """Whether one sees a material shine by itself."""
    for n in m.node_tree.nodes if m and m.node_tree else ():
        how = n.inputs.get("Emission Strength") if n.type == "BSDF_PRINCIPLED" else n.inputs["Strength"] if n.type == "EMISSION" else None
        if how is not None and (how.is_linked or how.default_value > 0):
            return True
    return False


def lights(dg):
    """Lamps with nothing that burns beside them."""
    flames = []
    for ob in bpy.context.scene.objects:
        if ob.type in {"MESH", "CURVE"} and not ob.hide_render and (which := [k for k, m in enumerate(ob.data.materials) if burns(m)]):
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            if t := [f.vertices[:] for f in me.loop_triangles if f.material_index in which]:
                flames.append((ob.name, BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], t, all_triangles=True)))
    for ob in bpy.context.scene.objects:
        if ob.type == "LIGHT" and ob.data.type != "SUN" and ob.data.energy > 0:
            far, name = min(((tree.find_nearest(ob.matrix_world.translation)[3], n) for n, tree in flames), default=(99.0, "-"))
            if far > 0.2 or ob.data.type == "AREA":
                yield f"KAYNAKSIZ\t{ob.data.energy:.0f} W\t{ob.name}\t{ob.data.type}{', çekimde kapalı' if ob.hide_render else ''}\ten yakın alev {name} {far:.2f} m"


def awake(layer):
    """What is hidden from the window only is drawn all the same, but knows nothing of its place until it is shown."""
    layer.hide_viewport = layer.collection.hide_viewport = False
    for below in layer.children:
        awake(below)


def main():
    t0, rng = time.time(), np.random.default_rng(1)
    awake(bpy.context.view_layer.layer_collection)
    for ob in bpy.context.scene.objects:
        ob.hide_viewport = False
        if SHOWN and ob.name.startswith(SHOWN):  # what only one of the views has
            ob.hide_render = False
    bpy.context.view_layer.update()
    dg, there = bpy.context.evaluated_depsgraph_get(), {o.name for o in bpy.context.view_layer.objects}
    things, left_out, waters = [], defaultdict(Counter), []

    def why_not(ob):
        """Why a thing is not measured, or nothing: a clean report must say what it knows nothing of."""
        if ONLY and not ob.name.startswith(ONLY + EARTH):
            return "başka yerin parçası"
        if ob.type in {"LIGHT", "CAMERA"}:
            return "lamba ve kamera"
        if ob.name not in there or ob.hide_render or all(c.hide_render for c in ob.users_collection):
            return "resimde gizli"
        if ob.type not in {"MESH", "CURVE"}:
            return {"CURVES": "saç", "EMPTY": "kopya öbeği ya da yer işareti", "VOLUME": "sis"}.get(ob.type, ob.type)
        if AIR & set(re.split(r"[_.\d]+", ob.name.lower())):
            return "su, sis, gölge"
        if NOT and ob.name.startswith(NOT):
            return "istenmedi (--haric)"
        return "yüzeyi yok" if ob.type == "MESH" and not len(ob.data.polygons) else ""

    for ob in bpy.context.scene.objects:
        if WET and ob.name.startswith(WET) and ob.type == "MESH" and len(ob.data.vertices):
            box = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
            waters.append((*box.min(0)[:2], *box.max(0)))
        thing = None if (why := why_not(ob)) else Thing(ob, dg)
        if thing and len(thing.shape.t):
            things.append(thing)
        else:
            left_out[why or "yüzeyi yok"][re.sub(r"[_.\d]+$", "", ob.name)] += 1
    if all(t.earth for t in things):
        raise SystemExit(f"FIZIK: ölçülecek nesne yok; --yalniz={','.join(ONLY)} hiçbir şeye uymuyor")
    low, high = np.array([t.low for t in things]), np.array([t.high for t in things])
    pairs = [(i, j) for i in range(len(things)) for j in np.nonzero(((low[i] - NEAR < high[i + 1:]) & (high[i] + NEAR > low[i + 1:])).all(1))[0] + i + 1]
    print("FIZIK", len(things), "nesne", len(pairs), "komşu çift", round(time.time() - t0), "s", flush=True)
    group, held, crossed, shallow = list(range(len(things))), defaultdict(list), defaultdict(list), Counter()

    def root(i):
        while group[i] != i:
            i = group[i]
        return i

    for i, j in pairs:
        a, b = things[i], things[j]
        if (a.earth and b.earth) or (a.of is not None and a.of == b.of):
            group[root(i)] = root(j)
            continue
        box = cut(a, b, np.maximum(a.low, b.low) - NEAR, np.minimum(a.high, b.high) + NEAR)
        found = [(k, m, *meet(things[k], things[m], rng)) for k, m in ((i, j), (j, i)) if not things[k].earth]  # the earth itself is not asked
        for k, m, _, places in found:  # one presses the other as it is pressed itself
            held[k].append(places)
            held[m].append(places * (1, 1, 1, -1, -1, -1))
        if box or min(f[2] for f in found) < NEAR:
            group[root(i)] = root(j)
            if box and not (a.earth or b.earth):
                deep, kind = max(behind(a, b, box, rng), behind(b, a, box, rng)), tuple(sorted(re.sub(r"[_.]?\d+", "", t.name) for t in (a, b)))
                if deep > DEEP:
                    crossed[kind].append((deep, a.name, b.name))
                else:
                    shallow[" / ".join(kind)] += 1
    rows = [f"ICINDE\t{1000 * max(v)[0]:.0f} mm\t{' / '.join(kind)}\t{len(v)} çift\t" + ", ".join(f"{p} / {q} {1000 * d:.0f}" for d, p, q in sorted(v, reverse=True)[:4])
            for kind, v in sorted(crossed.items(), key=lambda kv: -max(kv[1])[0])]
    if shallow:
        rows.append(f"AZ_ICINDE\t{1000 * DEEP:.0f} mm'den az\t{shallow.total()} çift\t" + ", ".join(f"{k} {n}" for k, n in shallow.most_common(8)))

    def under_water(t):
        """The share of its skin that is under water."""
        level = max((z for x0, y0, x1, y1, z in waters if t.low[2] < z and (t.low[:2] < (x1, y1)).all() and (t.high[:2] > (x0, y0)).all()), default=None)
        return 0.0 if level is None else float((t.world(t.shape.v[t.shape.t].mean(1))[:, 2] < level) @ t.shape.area / max(t.shape.area.sum(), 1e-12))

    wet = [0.0 if t.earth else under_water(t) for t in things]
    ground, loose = {root(i) for i, t in enumerate(things) if t.earth}, defaultdict(list)
    for i in range(len(things)):
        if root(i) not in ground:
            loose[root(i)].append(i)
    for members in loose.values():
        if max(wet[i] for i in members) > 0.3:  # what is lighter than water has a third of itself in it at least
            left_out["suda yüzüyor"].update(re.sub(r"[_.\d]+$", "", things[i].name) for i in members)
            continue
        lowest, gap = things[min(members, key=lambda i: things[i].low[2])], 99.0
        for j in np.nonzero(((low[:, :2] < lowest.high[:2]) & (high[:, :2] > lowest.low[:2])).all(1) & (low[:, 2] < lowest.low[2] + 0.02))[0]:
            if j not in members:
                b = things[j]
                for w in lowest.feet[::6]:
                    hit = b.shape.tree().ray_cast(Vector(b.back[:3, :3] @ w + b.back[:3, 3]), Vector(b.back[:3, :3] @ np.array((0, 0, -1.0))))[0]
                    if hit is not None:
                        gap = min(gap, float(w[2] - b.world(np.array(hit))[2]))
        rows.append(f"HAVADA\t{1000 * gap:.0f} mm\t{lowest.name}\t{len(members)} parça\t" + ", ".join(things[i].name for i in members[:4]))
    for i, t in enumerate(things):
        if t.earth or root(i) not in ground:
            continue
        if why := "kökünden tutuyor" if t.rooted else "bir bütünün parçası" if t.of is not None else "su da taşıyor" if wet[i] > 0.05 else "":
            left_out[f"dengesi: {why}"][re.sub(r"[_.\d]+$", "", t.name)] += 1
            continue
        places, middle = np.concatenate([np.empty((0, 6)), *held[i]]), t.world(t.shape.middle)
        under = places[places[:, 5] > 0]
        if (left := carries(under, middle) if len(under) else 1.0) > 0.05:
            loaded = len(under) < len(places) and carries(places, middle) < 0.05
            rows.append(f"{'YUK_ALTINDA' if loaded else 'DEVRILIR'}\tağırlığının %{100 * min(left, 1):.0f}'i taşınmıyor\t{t.name}")
    rows += lights(dg)
    rows += [f"BAKILMADI\t{why}\t{sum(who.values())} nesne\t" + ", ".join(f"{k} {n}" for k, n in who.most_common(12)) for why, who in left_out.items()]
    Path(ARGS[0]).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("FIZIK bitti", {k: sum(r.startswith(k) for r in rows) for k in ("HAVADA", "ICINDE", "DEVRILIR", "YUK_ALTINDA", "KAYNAKSIZ")}, "ölçülen", len(things), "bakılmayan",
          {k: sum(v.values()) for k, v in left_out.items()}, round(time.time() - t0), "s", flush=True)


main()
