"""K3 hard element: the drag down the stair (docs/KORKU-KARELER.md, Kare 3.1).

A body was dragged down the attic stair and across the sofa's floor. At the stair's foot it lay
and bled out: a pool, cracked into flakes. From there the drag itself curves over the boards
into the dark under the stair, streaked along its length, heavier where the body was set down
and pulled on again. Beside it are the marks of hands that tried to hold on: whole prints drawn
out along the floor, and fingernail gouges through the boards' grey face into the wood.

Every mark is a photographed one (Megascans, tarama.py): the code only bends, turns, ages and
places them. The sheets are raycast onto the treads and floor boards, so they follow ChatGPT's
stair and floor.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded

from sahne.ortak import UP, drop, surface
from sahne.tarama import DRIP, DROPS, HAND, RUN, SMEAR, SPRAY, gouge, sheet

TAG = "K3_suruklenme"
STEEP = 0.3  # a path segment steeper than this is stair, not floor
FINGERS = (0.30, 0.10, 0.76, 0.94)  # the hand scan's three long fingers: drawn out, a drag mark
PALM = (0.0, 0.03, 0.75, 0.62)
CORE = (0.25, 0.28, 0.75, 0.72)  # the middle of the dense spatter: solid blood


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


def _round(points, rounds=3):
    """The path with its corners cut: a dragged body swings round them."""
    for _ in range(rounds):
        cut = [points[0]]
        for a, b in zip(points, points[1:]):
            cut += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        points = [*cut, points[-1]]
    return points


def build(parent_collection=None, seed=1, path=None, targets=None, width=0.42, marks=(), name="Suruklenme",
          texel=0.0015):
    """path: world points from the top of the drag down the stair, onto the floor and into the
    dark (at least two); its steep runs are stair, its level runs floor. targets: the treads and
    the floor boards it lies on (not the stringers); a target hidden from the render is left
    out, because nothing can lie on it. width: the body's. marks: the hands' marks on the floor,
    each (fraction of the path's length, side +1 or -1, kind): "el" for a smeared print,
    "tirnak" for one drawn out to fingernail gouges, "uzun" for a desperate one, a metre long; put them where the camera sees. texel: the
    trail's image, metres a pixel. Returns the trail, the stair's sheets and one sheet a mark."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    tree = surface([o for o in targets if not o.hide_render] or list(targets))
    top = max(p[2] for p in path) + 1.0
    points = [Vector(p) for p in path]
    steep = [abs(b.z - a.z) > STEEP * max((b - a).xy.length, 1e-6) for a, b in zip(points, points[1:])]
    first = steep.index(False) if False in steep else len(points) - 1  # where the floor begins
    made = []

    # 1. The floor, one sheet over the whole drag.
    floor = [Vector((p.x, p.y, 0.0)) for p in points[first:]]
    if len(floor) > 1:
        reach = 0.75
        low = Vector((min(p.x for p in floor) - reach, min(p.y for p in floor) - reach, points[-1].z))
        size = (max(p.x for p in floor) + reach - low.x, max(p.y for p in floor) + reach - low.y)
        bent = _round([Vector((p.x - low.x, p.y - low.y, 0.0)) for p in floor])
        line = [(p.x, p.y) for p in bent]
        at, length = _sampler(bent)

        def lay_floor(c):
            foot, _ = at(0.22)
            c.stamp(SPRAY, foot, (1.55, 1.25), rng.uniform(-0.3, 0.3), age=0.88, strength=1.0)
            # The body, pulled on in hauls that differ: heavy and wide where it was set down and
            # bled, a narrow or broken track where an arm or the heels alone touched the floor.
            s, k = 0.15, 0
            while s < length:
                haul = min(rng.uniform(0.5, 1.15), length - s + 0.3)
                kind = ("agir", "kuru", "topuk", "agir", "kuru")[k % 5]
                wide = width * {"agir": rng.uniform(1.05, 1.35), "kuru": rng.uniform(0.6, 0.8), "topuk": 1.0}[kind]
                sway = width * rng.uniform(-0.22, 0.22)
                if kind == "topuk":  # two heels, or a heel and a hand
                    lanes = [(side * 0.30 * width + rng.uniform(-0.03, 0.03), width * rng.uniform(0.2, 0.32)) for side in (-1, 1)] * 3
                else:
                    for flip, off in ((False, -0.2), (True, 0.2)):
                        c.drag(SMEAR, line, s - 0.1, haul * 1.3, wide * rng.uniform(0.7, 1.0), sway + off * wide,
                               crop=(0.05, 0.2, 0.95, 0.8), flip=flip, age=0.88, strength=0.95 if kind == "agir" else 0.5,
                               dry=0.2 if kind == "agir" else 0.6)
                    lanes = [(sway + rng.uniform(-0.42, 0.42) * wide, wide * rng.uniform(0.2, 0.5))
                             for _ in range(8 if kind == "agir" else 4)]
                for off, broad in lanes:
                    c.drag(HAND, line, s + rng.uniform(-0.15, 0.35), haul * rng.uniform(0.5, 1.25), broad, off, crop=FINGERS,
                           flip=rng.random() < 0.5, age=rng.uniform(0.80, 0.96), strength=rng.uniform(0.75, 1.2),
                           dry=0.15 if kind == "agir" else 0.45)
                if kind == "agir" and k:  # it was set down here, and it bled
                    spot, d = at(s)
                    spot += d.cross(UP) * sway
                    c.stamp(SPRAY, spot, (width * 2.0, width * 1.6), rng.uniform(0.0, math.tau), age=0.9, strength=0.9)
                    c.stamp(SPRAY, spot, (width * 1.5, width * 1.15), rng.uniform(0.0, math.tau), crop=CORE, age=0.95,
                            strength=1.5, pool=True)
                s += haul * rng.uniform(0.75, 0.95)
                k += 1
            for turn, off, size in ((2.4, 0.0, (1.45, 1.15)), (0.6, 0.18, (1.15, 0.95)), (4.1, -0.1, (1.0, 0.85))):
                c.stamp(SPRAY, foot + Vector((off, -0.4 * off, 0)), size, turn, crop=CORE, age=0.97, strength=1.9, pool=True)
            for _ in range(16):
                spot, d = at(length * rng.random() ** 1.4)
                big = 0.12 + 0.45 * rng.random() ** 2
                aside = d.cross(UP) * rng.choice((-1, 1)) * width * rng.uniform(0.5, 2.2)
                c.stamp(DROPS, spot + aside, (big, big), rng.uniform(0.0, math.tau), age=0.88)

        made.append(sheet(name, collection, low, Vector((1, 0, 0)), Vector((0, 1, 0)), UP, size, tree, lay_floor,
                          texel=texel, step=10 * texel, tag=TAG, bridge=True))

    # 2. The stair: the drag over every tread seen from above, and the runs down their fronts.
    if first > 0:
        a, b = points[0], points[first]
        d = (b - a) * Vector((1, 1, 0))
        run = d.length
        d.normalize()
        across = UP.cross(d)  # across, along d, up: a right-handed frame
        corner = Vector((a.x, a.y, 0.0)) + across * 0.45
        eu = -across

        def lay_stair(c):
            line = [(0.45, 0.0), (0.45, run)]
            for k in range(math.ceil(run / 0.5)):
                c.drag(SMEAR, line, 0.5 * k - 0.1, 0.8, width, crop=(0.05, 0.2, 0.95, 0.8), flip=k % 2 == 0, age=0.9,
                       strength=1.2)
                for lane in range(5):
                    c.drag(HAND, line, 0.5 * k + rng.uniform(-0.15, 0.15), rng.uniform(0.5, 0.9), width * 0.35,
                           (lane / 4 - 0.5) * 0.8 * width, crop=FINGERS, flip=lane % 2 == 0, age=0.92, strength=1.25)

        # eu x ev must look up: the sheet's y runs down the stair, so its x runs to the drag's left.
        if eu.cross(d).z < 0.0:
            eu, corner = across, Vector((a.x, a.y, 0.0)) - across * 0.45
        made.append(_stair(name + "_merdiven", collection, corner, eu, d, (0.9, run), tree, lay_stair, texel, top))
        lips, last = [], None
        for k in range(int(run / 0.01)):
            hit = drop(tree, a + d * (0.01 * k), top)
            if last is not None and hit is not None and last[0].z - hit[0].z > 0.08:
                lips.append(last[0].copy())
            last = hit if hit is not None else last
        for k, lip in enumerate(lips):
            wide, tall = 0.6, 0.20

            def lay_front(c, k=k):
                for n in range(4):
                    long = rng.uniform(0.12, 0.26)
                    c.stamp((RUN, DRIP)[(n + k) % 2], (0.3 + rng.uniform(-0.2, 0.2), tall - 0.42 * long), (long * 0.8, long),
                            flip=n % 2 == 0, age=0.92, strength=1.2)
                c.stamp(SPRAY, (0.3, tall), (0.55, 0.10), 0.0, crop=CORE, age=0.93, strength=1.4, pool=True)

            left = UP.cross(d)  # seen from the stair's foot: left x up = d
            origin = Vector((lip.x, lip.y, lip.z - tall)) + d * 0.012 - left * wide / 2
            made.append(sheet(f"{name}_alin{k}", collection, origin, left, UP, d, (wide, tall + 1e-6), tree, lay_front,
                              texel=0.001, step=0.005, tag=TAG))

    # 3. The hands that tried to hold on.
    at, total = _sampler(points)
    start = sum((q - p).xy.length for p, q in zip(points[:first], points[1:first + 1]))
    for k, (fraction, side, kind) in enumerate(marks):
        s = fraction * total
        if s < start:
            continue
        spot, d = at(s)
        along = -d  # the sheet's y looks up the drag, so every streak runs down it
        eu = along.cross(UP)
        length = {"el": 0.22, "tirnak": rng.uniform(0.32, 0.45), "uzun": rng.uniform(0.85, 1.05)}[kind]
        box = (0.40, 1.3 if kind == "uzun" else 0.6)
        middle = spot + d.cross(UP) * side * (width / 2 + rng.uniform(-0.06, 0.24))
        under = drop(tree, middle, points[-1].z + 1.0)
        if under is None:
            continue
        origin = Vector((middle.x, middle.y, under[0].z)) - eu * box[0] / 2 - along * box[1] / 2
        lean = rng.uniform(-0.5, 0.5) if kind == "el" else rng.uniform(-0.2, 0.2)
        hard = rng.uniform(0.9, 1.4)

        def lay_mark(c, kind=kind, length=length, lean=lean, side=side, k=k, box=box, hard=hard):
            head = (box[0] / 2, box[1] - 0.14)
            c.stamp(HAND, head, (0.20, 0.23), lean, flip=side < 0, age=0.9, strength=1.1 * hard, spread=0.010 * hard)
            c.stamp(HAND, (head[0] + lean * 0.1, head[1] - length / 2), (0.14, length), lean * 0.4, crop=FINGERS,
                    flip=side < 0, age=0.92, strength=1.0, spread=0.01)
            if kind == "uzun":
                for n in range(4):
                    c.stamp(HAND, (head[0] + rng.uniform(-0.03, 0.03), head[1] - 0.15 - 0.22 * n), (0.15, 0.34), lean * 0.3,
                            crop=FINGERS, flip=n % 2 == 0, age=0.9, strength=1.15 - 0.15 * n, spread=0.008)
            if kind != "el":
                gouge(c, [(head[0] + (f - 1.5) * 0.020 + rng.uniform(-0.003, 0.003), head[1] + 0.05 - 0.012 * abs(f - 1.4),
                           length * rng.uniform(0.75, 1.0), lean * 0.12) for f in range(4)], seed + k,
                      1.35 if kind == "uzun" else 1.1, 0.5)
            else:
                c.stamp(HAND, (head[0] - 0.02, 0.12), (0.16, 0.15), lean - 0.4, crop=PALM, flip=side < 0, age=0.9, strength=1.0)

        made.append(sheet(f"{name}_el{k}", collection, origin, eu, along, UP, box, tree, lay_mark, texel=0.0005,
                          step=0.005, lift=0.0024, tag=TAG, bridge=True))
    return made


def _stair(name, collection, corner, eu, ev, size, tree, paint, texel, top):
    """A sheet laid on the treads from above: the sheet's rays start over the stair."""

    class Above:  # the treads climb further than one sheet's rays reach
        @staticmethod
        def ray_cast(origin, direction, _):
            return tree.ray_cast(Vector((origin.x, origin.y, top)), direction, top + 50.0)

    return sheet(name, collection, corner, eu, ev, UP, size, Above, paint, texel=texel, step=10 * texel, tag=TAG)
