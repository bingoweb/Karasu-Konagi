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
from itertools import pairwise
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import material, new_object, replaces, scan, seeded, tube

from sahne.ortak import UP, blur, drop, fbm, surface
from sahne.sac import Strips, _lock, _resample
from sahne.sac import material as hair_material
from sahne.tarama import DRIP, DROPS, HAND, RUN, SMEAR, SPRAY, gouge, sheet, source

TAG = "K3_suruklenme"
STEEP = 0.3  # a path segment steeper than this is stair, not floor
FINGERS = (0.30, 0.10, 0.76, 0.94)  # the hand scan's three long fingers: drawn out, a drag mark
PALM = (0.0, 0.03, 0.75, 0.62)
CORE = (0.25, 0.28, 0.75, 0.72)  # the middle of the dense spatter: solid blood


def _sampler(points):
    """Horizontal arc-length sampler along the path: s -> (point on plane z=0, direction)."""
    pts = [Vector((p[0], p[1], 0.0)) for p in points]
    lengths = [(b - a).length for a, b in pairwise(pts)]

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
        for a, b in pairwise(points):
            cut += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        points = [*cut, points[-1]]
    return points


@replaces(TAG)
def build(parent_collection=None, seed=1, path=None, targets=None, width=0.42, marks=(), name="Suruklenme",
          texel=0.0015):
    """path: world points from the top of the drag down the stair, onto the floor and into the
    dark (at least two); its steep runs are stair, its level runs floor. targets: the treads and
    the floor boards it lies on (not the stringers); a target hidden from the render is left
    out, because nothing can lie on it. width: the body's. marks: the hands' marks on the floor,
    each (fraction of the path's length, side +1 or -1, kind): "el" for a smeared print,
    "tirnak" for four short scratches, "uzun" for a deeper pull. texel: the
    trail's image, metres a pixel. Returns the trail, the stair's sheets and one sheet a mark."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    visible = [o for o in targets if not o.hide_render]
    # A downward ray on the return leg must pass under the stairs. Conversely, a
    # missing tread must not dump a second copy of the drag on the floor below it.
    treads = [o for o in visible if o.name.startswith(("Merdiven_basamak", "M-CATI_tread_"))]
    boards = [o for o in visible if o not in treads]
    timber = next((o for o in boards if o.name in ("Doseme_sofa", "Sofa_Zemin")), None)
    cut_name = name + "_oyuklar"
    previous = timber.modifiers.get(cut_name) if timber else None
    if previous:
        previous.show_viewport = False
    try:
        if timber and treads and timber.name == "Doseme_sofa":
            _pry(timber, name)
        tree = surface(boards or visible)
    finally:
        if previous:
            previous.show_viewport = True
    top = max(p[2] for p in path) + 1.0
    points = [Vector(p) for p in path]
    steep = [abs(b.z - a.z) > STEEP * max((b - a).xy.length, 1e-6) for a, b in pairwise(points)]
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
            foot, _ = at(0.24)
            c.stamp(SPRAY, foot, (1.23, 1.04), rng.uniform(-0.3, 0.3), age=0.88, strength=0.74)
            # The body, pulled on in hauls that differ: heavy and wide where it was set down and
            # bled, a narrow or broken track where an arm or the heels alone touched the floor.
            s, k = 0.025, 0
            while s < length:
                haul = min(rng.uniform(0.5, 1.15), length - s + 0.3)
                kind = ("agir", "kuru", "topuk", "agir", "kuru")[k % 5]
                wide = width * {"agir": rng.uniform(0.92, 1.14), "kuru": rng.uniform(0.72, 0.92), "topuk": 1.0}[kind]
                sway = width * rng.uniform(-0.11, 0.11)
                if kind == "topuk":  # two heels, or a heel and a hand
                    lanes = [(side * 0.30 * width + rng.uniform(-0.03, 0.03), width * rng.uniform(0.12, 0.24))
                             for side in (-1, 1) for _ in range(2)]
                else:
                    for flip, off in ((False, -0.2), (True, 0.2)):
                        c.drag(SMEAR, line, s - 0.1, haul * 1.3, wide * rng.uniform(0.7, 1.0), sway + off * wide,
                               crop=(0.05, 0.2, 0.95, 0.8), flip=flip, age=0.88, strength=0.55 if kind == "agir" else 0.32,
                               dry=0.48 if kind == "agir" else 0.74)
                    lanes = [(sway + rng.uniform(-0.42, 0.42) * wide, wide * rng.uniform(0.08, 0.26))
                             for _ in range(6 if kind == "agir" else 4)]
                for off, broad in lanes:
                    c.drag(HAND, line, s + rng.uniform(-0.15, 0.35), haul * rng.uniform(0.5, 1.25), broad, off, crop=FINGERS,
                           flip=rng.random() < 0.5, age=rng.uniform(0.80, 0.96), strength=rng.uniform(0.75, 1.2),
                           dry=0.15 if kind == "agir" else 0.45)
                if kind == "agir" and k:  # it was set down here, and it bled
                    spot, d = at(s)
                    spot += d.cross(UP) * sway
                    c.stamp(SPRAY, spot, (width * 1.2, width), rng.uniform(0.0, math.tau), age=0.9, strength=0.57)
                s += haul * rng.uniform(0.75, 0.95)
                k += 1
            # The back left a broad, broken scuff between the deeper heel tracks.
            for n, fraction in enumerate((-0.39, -0.24, -0.08, 0.04, 0.31, 0.45)):
                c.drag(HAND, line, 0.16, length * rng.uniform(0.87, 1.1), width * rng.uniform(0.11, 0.22),
                       width * fraction, crop=FINGERS, flip=n % 2 == 0, age=0.94, strength=0.89, dry=0.36)
            c.drag(HAND, line, -0.11, length * 1.12, width * 0.54, width * 0.075,
                   crop=FINGERS, age=0.92, strength=0.97, dry=0.24)
            for off in (-0.173, -0.158, -0.141):
                c.drag(HAND, line, 0.28 * length, 0.52 * length, 0.042, off,
                       crop=FINGERS, age=0.79, strength=1.45, dry=0.17)
            c.stamp(SPRAY, foot, (0.78, 0.65), 2.4, crop=CORE, age=0.97, strength=1.37, pool=True)
            for _ in range(16):
                spot, d = at(length * rng.random() ** 1.4)
                big = 0.12 + 0.45 * rng.random() ** 2
                aside = d.cross(UP) * rng.choice((-1, 1)) * width * rng.uniform(0.5, 2.2)
                c.stamp(DROPS, spot + aside, (big, big), rng.uniform(0.0, math.tau), age=0.88)
            # Preserve grain through the centre. Only a narrow meniscus catches the lamp.
            edge = blur(c.opacity, 0.005 / texel)
            c.rough[:] = np.clip(0.32 + 0.47 * c.rough - 1.47 * edge * (1 - edge), 0.18, 0.91)
            c.colour *= (1.64, 1.15, 1.12)
            c.opacity *= 0.96

        made.append(sheet(name, collection, low, Vector((1, 0, 0)), Vector((0, 1, 0)), UP, size, tree, lay_floor,
                          texel=texel, step=4 * texel, lift=0.00085, tag=TAG, bridge=True,
                          soaked=0.62, dull=0.12, tint=(0.44, 0.16, 0.087)))

    # 2. The stair: the drag over every tread seen from above, and the runs down their fronts.
    if first > 0:
        stair = surface(treads) if treads else tree
        a, b = points[0], points[first]
        d = (b - a) * Vector((1, 1, 0))
        run = d.length
        d.normalize()
        across = UP.cross(d)  # across, along d, up: a right-handed frame
        corner = Vector((a.x, a.y, 0.0)) + across * 0.45
        eu = -across

        def lay_stair(c):
            line = [(0.45, 0.0), (0.45, run)]
            for k in range(math.ceil(run / 0.37)):
                c.drag(HAND, line, 0.37 * k - 0.06, rng.uniform(0.24, 0.51), width * rng.uniform(0.21, 0.46),
                       rng.uniform(-0.16, 0.16), crop=FINGERS, flip=k % 2 == 0, age=0.92, strength=0.91, dry=0.35)
            for distance, tracks in runs:
                for x, size in tracks:
                    c.stamp(DRIP, (x, distance - 0.042), (size, 0.14), math.pi, age=0.87)
                    c.stamp(DROPS, (x, distance - 0.071), (0.33, 0.25), age=0.75, strength=1.48)
                    c.stamp(SPRAY, (x, distance - 0.015), (size * 1.65, 0.144), x * 15,
                            crop=(0.13, 0.14, 0.87, 0.86), age=0.76, strength=1.15, pool=True)
            c.drag(HAND, line, run - 0.63, 0.83, 0.265, -0.014, crop=FINGERS, age=0.86, strength=1.25)
            c.colour *= (1.44, 0.89, 0.94)

        # eu x ev must look up: the sheet's y runs down the stair, so its x runs to the drag's left.
        if eu.cross(d).z < 0.0:
            eu, corner = across, Vector((a.x, a.y, 0.0)) - across * 0.45
        lips, last = [], None
        for k in range(int(run / 0.01)):
            hit = drop(stair, a + d * (0.01 * k), top)
            if last is not None and hit is not None and last[0].z - hit[0].z > 0.08:
                lips.append(last[0].copy())
            last = hit if hit is not None else last
        if last and treads:
            lips.append(last[0].copy())
        runs = [((lip - a).dot(d), [(rng.uniform(0.24, 0.66), rng.uniform(0.07, 0.16))
                                    for _ in range(rng.randint(1, 3))]) for lip in lips]
        made.append(_stair(name + "_merdiven", collection, corner, eu, d, (0.9, run), stair, lay_stair, texel, top))
        if timber and treads:
            _drops(collection, stair, lips, runs, eu, d, name, rng)
        wide, tall = 0.6, 0.20
        for k, (lip, (_, tracks)) in enumerate(zip(lips, runs, strict=True)):

            def lay_front(c, tracks=tracks):
                for x, size in tracks:
                    c.stamp(RUN, (x - 0.15, tall - 0.044), (1.45 * size, 0.152), age=0.68, strength=1.65)
                    c.stamp(SMEAR, (x - 0.15, tall - 0.012), (size, 0.056), age=0.91, strength=1.03)
                c.colour *= (1.75, 1.49, 1.13)

            left = UP.cross(d)  # seen from the stair's foot: left x up = d
            origin = Vector((lip.x, lip.y, lip.z - tall)) + d * 0.012 - left * wide / 2
            front = sheet(f"{name}_alin{k}", collection, origin, left, UP, d, (wide, tall + 0.022), stair, lay_front,
                          texel=0.001, step=0.002, tag=TAG, lift=0.0008)
            made.append(front)

    # 3. The hands that tried to hold on.
    at, total = _sampler(points[:first] + _round(points[first:]))
    start = sum((q - p).xy.length for p, q in pairwise(points[:first + 1]))
    cuts = []
    for k, (fraction, side, kind) in enumerate(marks):
        s = fraction * total
        if s < start:
            continue
        spot, d = at(s)
        along = -d  # the sheet's y looks up the drag, so every streak runs down it
        eu = along.cross(UP)
        length = {"el": 0.27, "tirnak": rng.uniform(0.129, 0.193), "uzun": rng.uniform(0.225, 0.267)}[kind]
        box = (0.34, 0.52)
        middle = spot + d.cross(UP) * side * (width / 2 + rng.uniform(0.0, 0.076))
        under = drop(tree, middle, points[-1].z + 1.0)
        if under is None:
            continue
        origin = Vector((middle.x, middle.y, under[0].z)) - eu * box[0] / 2 - along * box[1] / 2
        lean = rng.uniform(-0.5, 0.5) if kind == "el" else rng.uniform(-0.2, 0.2)
        hard = rng.uniform(0.72, 1.15)
        nails = []

        def lay_mark(c, kind=kind, length=length, lean=lean, side=side, k=k, box=box, hard=hard, nails=nails):
            head = (box[0] / 2, box[1] - 0.14)
            if kind == "el":
                c.stamp(HAND, head, (0.193, 0.242), lean, flip=side < 0, age=0.9, strength=hard, grain=0.56)
                for j in range(3):
                    c.stamp(HAND, (head[0] + lean * 0.08 + 0.035 * (j - 1), head[1] - length * 0.49),
                            (0.069, length * rng.uniform(0.82, 1.33)), lean * 0.48, crop=FINGERS,
                            flip=side < 0, age=0.92, strength=0.55, grain=0.45)
                c.stamp(HAND, (head[0] + lean * 0.10, 0.14), (0.137, 0.135), lean, crop=PALM, flip=side < 0,
                        age=0.95, strength=0.49)
                c.colour[:] = np.minimum(c.colour, (0.11, 0.027, 0.015))
            else:
                # Keep the same fractional curvature in the scan and in the cutter.
                for f in range(4):
                    x = head[0] + (f - 1.5) * 0.019
                    x = (round(x * 431 - 0.5) + 0.5) / 431
                    nails.append((x, head[1] - 0.012 * abs(f - 1.4), length * rng.uniform(0.81, 1.0), lean * 0.28))
                gouge(c, nails, seed + k, 0.44, 1.24)
            c.rough[:] = 0.66 + 0.30 * c.rough

        made.append(sheet(f"{name}_el{k}", collection, origin, eu, along, UP, box, tree, lay_mark, texel=0.0005,
                          step=0.003, lift=0.0012, tag=TAG, bridge=True, dull=0.57))
        bsdf = next(n for n in made[-1].active_material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Specular IOR Level"].default_value = 0.035
        if nails and timber:
            cuts.append((made[-1], origin, eu, along, nails, seed + k))
    if cuts:
        _incise(collection, timber, tree, cuts, cut_name, rng)
    elif previous:
        timber.modifiers.remove(previous)
    if timber and any(o.name == "Merdiven_basamak" for o in treads):
        _stair_details(collection, tree, name, seed)
        _rag(collection, surface(treads), treads[0], name)
    return made


def _solid(bm, name, collection, mat=None):
    """Project metre UVs on each face, including the narrow sides of the fibres."""
    uv = bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        u = max(f.edges, key=lambda e: e.calc_length())
        axis = (u.verts[1].co - u.verts[0].co).normalized()
        across = f.normal.cross(axis).normalized()
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.dot(axis), loop.vert.co.dot(across))
    obj = new_object(name, bm, collection)
    obj["claude_scene"] = TAG
    if mat:
        obj.data.materials.append(mat)
    return obj


def _pry(timber, name):
    """Lift the nearest real plank end from its last fixing, before projecting the stains."""
    key = name + "_tahta"
    keys = timber.data.shape_keys
    if keys and key in keys.key_blocks:
        return
    bm = bmesh.new()
    bm.from_mesh(timber.data)
    try:
        remaining = {v for v in bm.verts if 10.19 < v.co.x < 11.03 and 2.58 < v.co.y < 3.92}
        ends = []
        while remaining:
            stack = [remaining.pop()]
            plank = set(stack)
            while stack:
                v = stack.pop()
                for edge in v.link_edges:
                    w = edge.other_vert(v)
                    if w not in plank:
                        plank.add(w)
                        stack.append(w)
            remaining.difference_update(plank)
            y0, y1 = min(v.co.y for v in plank), max(v.co.y for v in plank)
            if y1 - y0 < 0.70:
                continue
            x = sum(v.co.x for v in plank) / len(plank)
            for y in (y0, y1):
                ends.append((math.hypot(x - 10.56, y - 3.48), y, plank))
        if not ends:
            return
        _, end, plank = min(ends, key=lambda item: item[0])
        if not keys:
            timber.shape_key_add(name="Basis")
        raised = timber.shape_key_add(name=key)
        for v in plank:
            fraction = max(0, 1 - abs(v.co.y - end) / 0.65)
            raised.data[v.index].co.z += 0.048 * fraction**2
        raised.value = 1
    finally:
        bm.free()
    bpy.context.view_layer.update()


def _drops(collection, tree, lips, runs, across, down, name, rng):
    """Follow each worn lip from the top surface to the bead at its underside."""
    bm = bmesh.new()
    for lip, (_, tracks) in zip(lips, runs, strict=True):
        for x, size in tracks:
            start = lip + across * (x - 0.45)
            edge = None
            for i in range(-17, 22):
                p = start + down * (i * 0.002)
                hit = drop(tree, p, lip.z + 0.065)
                if hit and abs(hit[0].z - lip.z) < 0.035:
                    edge = hit[0]
            if edge is None:
                continue
            w = size * rng.uniform(0.034, 0.057)
            z = rng.uniform(0.038, 0.078)
            path = [edge - down * 0.023, edge - down * 0.009 + UP * 0.001, edge + down * 0.001,
                    edge + down * 0.002 - UP * 0.012, edge - UP * (z - w * 2), edge - UP * (z - w), edge - UP * z]
            tube(bm, path, [w * 1.4, w, w, w * 0.74, w * 0.46, w * 0.91, 0], 8, rng)
            spot = drop(tree, edge - down * rng.uniform(0.042, 0.154) + across * rng.uniform(-0.06, 0.06), lip.z + 0.07)
            if not spot:
                continue
            p, normal = spot
            radius = rng.uniform(0.008, 0.022)
            rings = []
            for scale, height in ((0.5, -0.0015), (1, 0.00015), (0.84, 0.0016), (0.52, 0.0008)):
                ring = []
                for j in range(16):
                    a = math.tau * j / 16
                    r = radius * scale * (1 + 0.043 * math.sin(7 * a + x))
                    h = height * (rng.uniform(0.64, 1.7) if scale == 0.84 else 1.0)
                    ring.append(bm.verts.new(p + r * (across * math.cos(a) + down * math.sin(a)) + normal * h))
                rings.append(ring)
            for a, b in pairwise(rings):
                for j in range(len(a)):
                    bm.faces.new((a[j-1], a[j], b[j], b[j-1]))
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
    if not bm.faces:
        bm.free()
        return

    def wet(make):
        photo = scan(next((source() / "materials" / RUN).glob("*_BaseColor.jpg")))
        tex = make("TexImage", image=photo)
        colour = make("Mix", {"Factor": 1.0, "A": tex.outputs["Color"], "B": (0.39, 0.09, 0.14, 1)},
                      data_type="RGBA", blend_type="MULTIPLY")
        shader = make("BsdfPrincipled", {"Base Color": colour.outputs["Result"], "Roughness": 0.27, "Coat Weight": 0.39})
        make("OutputMaterial", {"Surface": shader.outputs["BSDF"]})

    _solid(bm, name + "_damla", collection, material("Sahne_Basamak_Kan", wet))


def _rag(collection, tree, obj, name):
    """A torn, blood-soaked length of linen caught at the top nosing."""
    from sahne.kursu import LINING
    from sahne.tarama import Canvas
    from sahne.zehra import cloth_material

    pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    x = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts)) - 0.052
    y = max(p.y for p in pts) - 0.12
    high = max(p.z for p in pts) + 0.12
    hit = drop(tree, Vector((x, y, 0)), high)
    if not hit:
        return
    top = hit[0].z
    # The tail slides over successive treads and hangs into the stairwell.
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    attr = bm.verts.layers.float.new("islak")
    rows = []
    for j in range(136):
        t = j / 135
        row = []
        for i in range(33):
            u = i / 32
            phase = 23 * u + 1.8 * math.sin(6 * t + 3 * u)
            fold = math.sin(phase) + 0.38 * math.cos(2.4 * phase)
            along = 1.58 * t + t**9 * (0.062 * math.sin(19 * u) + 0.029 * math.cos(52 * u)
                                       + 0.23 * math.exp(-((u - 0.34) / 0.29)**2))
            cuff = max(0, min(1, (t - 0.57) / 0.31))
            px = x + (u - 0.5) * (0.39 + 0.062 * cuff) + 0.055 * math.sin(4 * t) - 0.052 * cuff
            py = y + 0.07 - along * 0.774 + 0.017 * fold
            support = drop(tree, Vector((px, py, 0)), high)
            z = top - max(0, along - 0.22) * 0.642 + 0.012 * fold
            if support:
                z = max(z, support[0].z + 0.009 + 0.005 * fold)
            z += 0.084 * cuff * math.exp(-((u - 0.36) / 0.3)**2)
            v = bm.verts.new((px, py, z))
            v[attr] = 0.55 + 0.19 * fold
            row.append(v)
        if rows:
            for i in range(1, len(row)):
                face = bm.faces.new((rows[-1][i-1], row[i-1], row[i], rows[-1][i]))
                for loop, coord in zip(face.loops, ((i-1,j-1),(i-1,j),(i,j),(i,j-1)), strict=True):
                    loop[uv].uv = (coord[0] / 32, coord[1] / 135)
        rows.append(row)
    rag = new_object(name + "_bez", bm, collection)
    rag["claude_scene"] = TAG
    rag.data.uv_layers.new(name="kan", do_init=True)
    canvas = Canvas((0.39, 1.58), 0.001)
    canvas.stamp(SPRAY, (0.20, 0.76), (0.55, 1.22), 0.03, crop=CORE, age=0.92, pool=True)
    canvas.stamp(RUN, (0.21, 1.27), (0.41, 0.61), math.pi, age=0.86)
    rag.data.materials.append(cloth_material("Sahne_Bez", LINING, 1.4, (0.51, 0.45, 0.36),
                                             canvas.images(name + "_bez"), soaked=True))
    rag.modifiers.new("Hem", "SOLIDIFY").thickness = 0.0028


def _incise(collection, timber, tree, cuts, name, rng):
    """One removable cut through the face of the boards. Use the scan's exact scratch paths."""
    cutter, fibres = bmesh.new(), bmesh.new()
    for _, origin, eu, along, nails, seed in cuts:
        for x, head, run, lean in nails:
            down = np.linspace(0.0, run, 41)
            line = x + (lean + 1.6 * ((x * 431) % 1 - 0.5) * down) * down
            line += 0.008 * (fbm(down / 0.07, down * 0 + x * 50, seed + 31, 2) - 0.5)
            rings = []
            for u, t in zip(line, down, strict=True):
                p = origin + eu * float(u) + along * float(head - t)
                hit = drop(tree, p, origin.z + 0.12)
                if hit and abs(hit[0].z - origin.z) < 0.04:
                    p = hit[0]
                bite = max(0.05, math.sin(math.pi * (t / run) ** 0.45)) ** 0.6
                w = 0.0023 * bite * (0.55 + 0.9 * ((x * 977) % 1))
                rings.append([cutter.verts.new(p + eu * dx + UP * dz) for dx, dz in
                              ((-w, 0.003), (-w, 0.0001), (0, -0.0018 * bite), (w, 0.0001), (w, 0.003))])
            for a, b in pairwise(rings):
                for i in range(5):
                    cutter.faces.new((a[i-1], a[i], b[i], b[i-1]))
            cutter.faces.new(rings[0][::-1])
            cutter.faces.new(rings[-1])
            for _ in range(rng.randint(1, 3)):
                root = p + eu * rng.uniform(-0.004, 0.004) - UP * 0.0009
                tip = root - along * rng.uniform(0.008, 0.029) + UP * rng.uniform(0.002, 0.006)
                tube(fibres, [root, root.lerp(tip, 0.55), tip], [0.00092, 0.00052, 0], 5, rng)
    tool = _solid(cutter, name, collection)
    tool.hide_render = True
    tool.display_type = "WIRE"
    tool.hide_set(True)
    _solid(fibres, name + "_lif", collection, timber.data.materials[0])
    mod = timber.modifiers.get(name) or timber.modifiers.new(name, "BOOLEAN")
    mod.operation, mod.solver, mod.use_self = "DIFFERENCE", "EXACT", True
    mod.object = tool
    bpy.context.view_layer.update()
    carved = surface([timber])
    for stain, *_ in cuts:
        for v in stain.data.vertices:
            hit = drop(carved, v.co, v.co.z + 0.02)
            if hit and -0.002 < v.co.z - hit[0].z < 0.008:
                v.co.z = hit[0].z + 0.00048
        stain.data.update()


def _over_edge(collection, string, name):
    """The wrist rests on the outer string just past the last baluster."""
    from sahne.figur import SKIN, Figure

    figure = Figure("adam")
    pose = {bone: (-1, 0, 0) for bone in ("upperarm_r", "lowerarm_r", "hand_r")}
    figure.pose(pose)
    across = figure.at("index_01_r") - figure.at("pinky_01_r")
    curls = {f"{digit}_0{i}_r": (across, bend * weight)
             for digit, weight in zip(("index", "middle", "ring", "pinky"), (0.37, 0.75, 1, 1.44), strict=True)
             for i, bend in enumerate((0.19, 0.36, 0.21), 1)}
    points = figure.pose(pose, curls) - figure.at("hand_r")
    bones = [b for b in figure.bones if b.endswith("_r") and b.split("_")[0] in
             {"lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"}]
    keep = figure.part(bones)
    forward = figure.at("middle_01_r") - figure.at("hand_r")
    forward /= np.linalg.norm(forward)
    back = np.cross(forward, across)
    back /= np.linalg.norm(back)
    along, lateral, depth = (points @ np.array((forward, np.cross(back, forward), back)).T).T
    edge = string.matrix_world.translation + Vector((-0.35, 2.56, 0))
    support, _ = drop(surface([string]), edge, edge.z + 4)
    # Turn the palm down over a rounded wrist, keeping the fingers at full length.
    angle = np.clip((along + 0.018) / 0.054, 0, 1) * 1.43
    tail = np.maximum(0, along - 0.036)
    arm = np.minimum(0, along + 0.018)
    x = support.x - 0.028 - arm - 0.038 * np.sin(angle) - tail * 0.14 - depth * np.sin(angle)
    y = support.y - lateral - 1.25 * arm - 0.21 * tail
    z = support.z + 0.024 - 0.58 * arm - 0.038 * (1 - np.cos(angle)) - tail + depth * np.cos(angle)
    mesh = figure.mesh(name, np.column_stack((x, y, z)), keep)
    # Blood wicked up from the cloth, leaving only the fingers pale.
    soaked = mesh.attributes.new("soaked", "FLOAT", "POINT")
    for v in mesh.vertices:
        soaked.data[v.index].value = max(0, min(1, (v.co.x - support.x + 0.032) / 0.107))
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["claude_scene"] = TAG
    obj.modifiers.new("Knuckles", "SUBSURF").render_levels = 2

    def skin(make):
        photo = make("TexImage", image=scan(SKIN)).outputs["Color"]
        pale = make("HueSaturation", {"Color": photo, "Saturation": 0.26, "Value": 1.28})
        stain = make("TexImage", image=scan(next((source() / "materials" / RUN).glob("*_BaseColor.jpg"))))
        dark = make("VectorMath", {0: stain.outputs["Color"], 1: (0.31, 0.11, 0.087)}, operation="MULTIPLY")
        amount = make("Attribute", attribute_name="soaked").outputs["Fac"]
        colour = make("Mix", {"Factor": amount, "A": pale.outputs["Color"], "B": dark.outputs[0]}, data_type="RGBA")
        shader = make("BsdfPrincipled", {"Base Color": colour.outputs["Result"], "Roughness": 0.53})
        make("OutputMaterial", {"Surface": shader.outputs["BSDF"]})

    mesh.materials.append(material("Sahne_Sofa_Kanli_El", skin))


def _stair_details(collection, floor, name, seed):
    """Snagged hair under the outer string, a smear on the rail and torn wood below."""
    rail = bpy.data.objects.get("Merdiven_korkuluk")
    string = bpy.data.objects.get("Merdiven_limon")
    if not rail or not string:
        return
    _over_edge(collection, string, name + "_el")
    outward = Vector((-1, 0, 0))
    rising = Vector((0, 1, 0.88)).normalized()
    side = outward.cross(rising)

    def grip(c):
        c.drag(HAND, [(0.67, 0.08), (0.03, 0.081)], 0.04, 0.59, 0.092,
               crop=FINGERS, age=0.71, strength=1.25, dry=0.32)
        c.stamp(HAND, (0.62, 0.063), (0.149, 0.183), 0.16, age=0.66, strength=1.75)
        c.colour *= (2.1, 0.76, 0.74)

    sheet(name + "_kupeste", collection, rail.matrix_world.translation + Vector((-0.43, 0.18, 1.15)) - side * 0.08,
          rising, side, outward, (0.81, 0.16), surface([rail]), grip, step=0.002, texel=0.001, tag=TAG,
          soaked=0.26, dull=0.07)
    pos = string.matrix_world.translation + Vector((-0.64, 0.98, 0.81))
    anchor = surface([string]).ray_cast(pos, -outward, 0.48)[0]
    if anchor is None:
        return
    rng = seeded(seed + 94)
    metal = bmesh.new()
    pin = anchor + outward * 0.044 + UP * 0.009
    tube(metal, [anchor - outward * 0.011, anchor, pin, pin + outward * 0.006, pin + outward * 0.009],
         [0.0034, 0.0034, 0.0037, 0.008, 0], 9, rng)

    def rust(make):
        path = next((source() / "materials" / "rust_009").glob("*_Color.jpg"))
        photo = make("TexImage", image=scan(path))
        shader = make("BsdfPrincipled", {"Base Color": photo.outputs["Color"], "Roughness": 0.72})
        make("OutputMaterial", {"Surface": shader.outputs["BSDF"]})

    _solid(metal, name + "_civi", collection, material("Sahne_Pasli_Civi", rust))
    strips = Strips()
    rand = np.random.default_rng(seed + 94)
    for k in range(37):
        length = rng.uniform(0.27, 0.58)
        root = anchor.lerp(pin, rng.uniform(0.37, 0.96))
        sweep = rng.gauss(0, 0.024)
        path = [(root.x + 0.009 * math.sin(7*t), root.y + sweep*t + 0.021 * math.sin(5*t + k % 3) * min(1.0, 8*t),
                 root.z + 0.006 - length*t) for t in np.linspace(0, 1, 36)]
        _lock(strips, _resample(path, 0.014), 0.005, 0.002, 9, rand, seed + k, spread=0.62)
    hair = bpy.data.objects.new(name + "_sac", strips.mesh(name + "_sac"))
    hair.data.materials.append(hair_material())
    hair["claude_scene"] = TAG
    collection.objects.link(hair)
    scraps = bmesh.new()
    for _ in range(12):
        start = anchor + Vector((rng.uniform(-0.23, 0.44), rng.uniform(-0.53, 0.71), 0))
        delta = Vector((rng.uniform(-0.23, 0.23), rng.uniform(0.08, 0.21), 0))
        ends = [drop(floor, start + delta * i, anchor.z) for i in (0, 1)]
        if all(ends):
            a, b = (hit[0] for hit in ends)
            tube(scraps, [a + UP * 0.001, a.lerp(b, 0.23) + UP * 0.003, a.lerp(b, 0.8) + UP * 0.0017, b],
                 [0.0011, 0.003, 0.0017, 0], 5, rng, wobble=0.32)
    if len(scraps.faces):
        _solid(scraps, name + "_kiymik", collection, string.active_material)
    else:
        scraps.free()


def _stair(name, collection, corner, eu, ev, size, tree, paint, texel, top):
    """A sheet laid on the treads from above: the sheet's rays start over the stair."""

    class Above:  # the treads climb further than one sheet's rays reach
        @staticmethod
        def ray_cast(origin, direction, _):
            return tree.ray_cast(Vector((origin.x, origin.y, top)), direction, top + 50.0)

    return sheet(name, collection, corner, eu, ev, UP, size, Above, paint, texel=texel, step=4 * texel, tag=TAG)
