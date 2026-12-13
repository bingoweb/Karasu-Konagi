"""The başoda's sedir cushions after fifty years (frame 4), Claude's part (docs/codex/GEOMETRY.md §5).

Each cushion is two flat sheets sewn round their edge, filled by pressure and dropped as cloth on
the sedir's own boards, so every one wrinkles, sags and leans its own way: no two are alike. The
long seat cushions have gone flat; one still carries the weight of somebody who is not there (a
hidden body presses it while the cloth settles). The back cushions have slumped, rounded at the
corners with their tops fallen in, and some have toppled to the floor. The covers are photographs:
a red weave under a real mattress's stains, and a worn quilted blanket with its own creases
(Megascans, ambientCG); a cord runs round every seam.

basoda() dresses the room's two sedirs in place; cushion() makes one.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import frames as transport, material as scans_material, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

# A cover's colour: the scan's folder and colour map, the metres it covers, its dye, saturation,
# brightness, and the metres the weave's scan covers on it (the wider, the coarser its threads).
COVERS = {
    "dokuma": ("materials/patterned_fabric_uculeewfw", "*_BaseColor.jpg", 1.0, (0.86, 0.78, 0.66), 0.52, 0.50, 0.6),
    "bordo": ("materials/fabric_clothes_cotton_plain_weave_white_xfeced0qx", "*_BaseColor.jpg", 0.6, (0.34, 0.12, 0.10), 0.80, 0.55, 0.6),
}
WEAVE = "materials/fabric_clothes_cotton_plain_weave_white_xfeced0qx"   # every cover's own threads
STAINS = ("models/urban_shanty_town_mattress_fabric_damaged_xmbgfb0", (0.13, 0.36, 0.50, 0.86))
GAP = 0.012   # settled cloth stays this far off a hard mesh (the two collision distances)


def cover(kind, turn=0):
    """The cover's material; turn lays the stains one of four ways round."""
    turn %= 4

    def fill(make):
        folder, pattern, laid, tone, vivid, bright, spun = COVERS[kind]

        def image(where, pattern, vector, data):
            return make("TexImage", {"Vector": vector}, image=scan(next((source() / where).glob(pattern)), data), extension="MIRROR").outputs["Color"]

        def part(box):
            return make("Mapping", {"Vector": make("UVMap", uv_map="Yuz").outputs["UV"], "Location": (box[0], box[1], 0.0),
                                    "Scale": (box[2] - box[0], box[3] - box[1], 1.0)}).outputs["Vector"]

        metres = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": metres, "Scale": (1 / laid, 1 / laid, 1.0)}).outputs["Vector"]
        colour = image(folder, pattern, place, False)
        threads = make("Mapping", {"Vector": metres, "Scale": (1 / spun, 1 / spun, 1.0)}).outputs["Vector"]
        rough, bend = image(WEAVE, "*_Roughness.jpg", threads, True), image(WEAVE, "*_Normal.jpg", threads, True)
        colour = make("Mix", {"Factor": 1.0, "A": colour, "B": (*tone, 1.0)}, data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]
        colour = make("HueSaturation", {"Saturation": vivid, "Value": bright, "Color": colour}).outputs["Color"]
        left, low, right, top = STAINS[1]
        box = ((left, low, right, top), (right, low, left, top), (left, top, right, low), (right, top, left, low))[turn]
        stain = make("RGBToBW", {"Color": image(STAINS[0], "*_BaseColor.jpg", part(box), False)}).outputs["Val"]
        worn = make("MapRange", {"Value": stain, "From Min": 0.04, "From Max": 0.34, "To Min": 0.20 if kind == "bordo" else 0.34, "To Max": 1.1},
                    interpolation_type="SMOOTHSTEP").outputs["Result"]
        grime = make("CombineColor", {"Red": worn, "Green": worn, "Blue": worn}).outputs["Color"]
        colour = make("Mix", {"Factor": 1.0, "A": colour, "B": grime}, data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]
        normal = make("NormalMap", {"Color": bend, "Strength": 1.6}, uv_map="UVMap").outputs["Normal"]
        # Fifty years of dust: the weave still shows, pale and grey.
        dust = make("HueSaturation", {"Saturation": 0.30, "Value": 1.5, "Color": colour}).outputs["Color"]
        dust = make("Mix", {"Factor": 0.45, "A": dust, "B": (0.135, 0.122, 0.104, 1.0)}, data_type="RGBA").outputs["Result"]
        up = make("SeparateXYZ", {"Vector": normal}).outputs["Z"]
        lies = make("MapRange", {"Value": up, "From Min": 0.35, "From Max": 1.0, "To Max": 0.6}, interpolation_type="SMOOTHSTEP").outputs["Result"]
        bsdf = make("BsdfPrincipled", {
            "Base Color": make("Mix", {"Factor": lies, "A": colour, "B": dust}, data_type="RGBA").outputs["Result"],
            "Roughness": make("Math", {0: rough, 1: 0.9}, operation="MAXIMUM").outputs[0], "Specular IOR Level": 0.04, "Normal": normal,
            "Sheen Weight": 0.25, "Sheen Roughness": 0.6, "Sheen Tint": (0.55, 0.5, 0.44, 1.0)})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(f"Parca_Minder_{kind}_{turn}", fill)


def _sheets(length, width, step, wave=0.0, blunt=0.17):
    """Two sheets on the XY plane sewn round the edge. blunt: the corners' rounding, as a part
    of the width. Returns (bmesh, the seam's vertices in order round the edge, every vertex's
    distance from the seam)."""
    nx, ny = max(4, round(length / step)), max(4, round(width / step))
    bm = bmesh.new()
    uv, face_uv = bm.loops.layers.uv.new("UVMap"), bm.loops.layers.uv.new("Yuz")

    round_ = blunt * width

    def corner(i, j):   # sewn by hand: the corners are blunt, the sides not quite straight
        x, y = (i / nx - 0.5) * length, (j / ny - 0.5) * width
        dx, dy = (abs(x) - length / 2 + round_) / round_, (abs(y) - width / 2 + round_) / round_
        if dx > 0 and dy > 0:
            x = math.copysign(length / 2 - round_ + round_ * dx * math.sqrt(1 - dy * dy / 2), x)
            y = math.copysign(width / 2 - round_ + round_ * dy * math.sqrt(1 - dx * dx / 2), y)
        wander = noise.noise_vector(Vector((x * 5, y * 5, length * 31 + wave))) * 0.012
        return Vector((x + wander.x, y + wander.y, 0.0))

    def inward(i, j):
        x, y = (i / nx - 0.5) * length, (j / ny - 0.5) * width
        return min(length / 2 - abs(x), width / 2 - abs(y))

    top = {(i, j): bm.verts.new(corner(i, j)) for i in range(nx + 1) for j in range(ny + 1)}
    low = {}
    for (i, j), v in top.items():
        edge = i in (0, nx) or j in (0, ny)
        low[i, j] = v if edge else bm.verts.new(v.co - Vector((0, 0, 0.012)))
        if not edge:
            v.co.z += 0.012
    for i in range(nx):
        for j in range(ny):
            ring = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for grid, order, shift in ((top, ring, 0.0), (low, ring[::-1], 0.37)):
                face = bm.faces.new([grid[c] for c in order])
                for loop, (a, b) in zip(face.loops, order):
                    loop[uv].uv = (a / nx * length + shift, b / ny * width + shift)
                    loop[face_uv].uv = (a / nx, b / ny)
    rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    bm.verts.index_update()
    far = [0.0] * len(bm.verts)
    for grid in (top, low):
        for c, v in grid.items():
            far[v.index] = inward(*c)
    return bm, [top[c].index for c in rim], far, (nx, ny)


def _near(hard, matrix, reach):
    """The hard meshes (world space) within reach of the matrix's origin: the rest cannot touch
    a cushion thrown there."""
    at = matrix.translation

    def close(mesh):
        low, high = (Vector(f(v.co[i] for v in mesh.vertices) for i in range(3)) for f in (min, max))
        return all(low[i] - reach < at[i] < high[i] + reach for i in range(3))
    return [m for m in hard if close(m)]


def _settle(mesh, matrix, hard, puff, steps, weight, lumps, far, sunk, lump=1.0, stiff=1.0):
    """Lets the sheets fill and fall on the hard meshes (world space) in a scene of their own.
    far: every vertex's distance from the seam; sunk: how much of the filling has left the +Y
    side for the other (0: none); lump: how unevenly the filling presses (1: balled together,
    0: an even filling with body); stiff: how tight the cover is pulled (1: as settled, 3: firm)."""
    scene = bpy.data.scenes.new("Minder_gecici")
    try:
        scene.gravity = (0.0, 0.0, -9.81)
        body = bpy.data.objects.new("Minder_kumas", mesh)
        body.matrix_world = matrix
        width = max(v.co.y for v in mesh.vertices) * 2
        scene.collection.objects.link(body)
        for m in hard:
            obj = bpy.data.objects.new("Minder_engel", m)
            scene.collection.objects.link(obj)
            obj.modifiers.new("Collision", "COLLISION")
            obj.collision.thickness_outer = GAP / 2
            obj.collision.cloth_friction = 22.0
            obj.collision.damping = 0.8
        cloth = body.modifiers.new("Cloth", "CLOTH")
        s = cloth.settings
        s.quality = 8
        s.mass = weight
        s.tension_stiffness = s.compression_stiffness = 22.0 * stiff
        s.shear_stiffness = 9.0 * stiff
        s.bending_stiffness = 0.35 * stiff
        s.tension_damping = s.compression_damping = 12.0
        s.air_damping = 4.0
        s.use_pressure = True
        s.uniform_pressure_force = puff * weight
        # The filling has balled together: it presses in some places and is gone from others.
        # A seat is limp at its seam; a back's filling has sunk towards one side.
        group = body.vertex_groups.new(name="dolgu")
        band, least = (0.13, 0.25) if width > 0.5 else (0.07, 0.3)
        for v, d in zip(mesh.vertices, far):
            full = noise.noise(Vector((v.co.x * 7, v.co.y * 7, lumps)))
            left = 1.0 - sunk * max(0.0, min(1.0, v.co.y / width + 0.5)) ** 1.5
            group.add([v.index], max(0.0, min(1.0, 0.72 + lump * 1.1 * full)) * max(least, min(1.0, d / band)) * left, "REPLACE")
        s.vertex_group_pressure = "dolgu"
        cloth.collision_settings.distance_min = GAP / 2
        cloth.collision_settings.collision_quality = 4
        cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, steps
        for f in range(1, steps + 1):
            scene.frame_set(f)
        graph = scene.view_layers[0].depsgraph
        settled = bpy.data.meshes.new_from_object(body.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        settled.transform(body.matrix_world)
        return settled
    finally:
        for obj in list(scene.collection.objects):
            bpy.data.objects.remove(obj)
        bpy.data.scenes.remove(scene)
        bpy.data.meshes.remove(mesh)


def _sag(mesh, far, hard, reach, keep=0.0):
    """Under its own weight: within reach of the seam the cloth (world space) sinks towards what
    carries it (the hard meshes, as far as a hand's width under it), at the seam to keep of its
    height above that; where the seam hangs over an edge it droops a little below it."""
    trees = [BVHTree.FromPolygons([v.co for v in m.vertices], [p.vertices for p in m.polygons]) for m in hard]
    down, limp, floors = Vector((0.0, 0.0, -1.0)), [], {}
    carried = KDTree(len(mesh.vertices))
    for v, d in zip(mesh.vertices, far):
        if d >= reach:
            continue
        limp.append((v, d))
        hits = [hit.z for hit in (tree.ray_cast(v.co + Vector((0.0, 0.0, 0.002)), down, 0.14)[0] for tree in trees) if hit]
        if hits:
            floors[v.index] = max(hits)
            carried.insert(v.co.xy.to_3d(), v.index)
    if not floors:
        return
    carried.balance()
    for v, d in limp:
        floor = floors.get(v.index)
        if floor is None:
            _, index, away = carried.find(v.co.xy.to_3d())
            floor = floors[index] - min(0.02, 0.6 * away)
        t = d / reach
        high = v.co.z - floor - GAP
        if high > 0.0:
            v.co.z = floor + GAP + high * (keep + (1.0 - keep) * t * t * (3.0 - 2.0 * t))


def _shape(mesh, rim, size, tag, reach=0.14):
    """Rounds the four top corners into a slump: near a corner the cloth is pulled down to the
    middle of the higher edge beside it, so a filled corner never stands up like a cat's ear.
    Prints the worst corner above that middle (must not be positive)."""
    nx, ny = size
    cuts = (0, nx, nx + ny, 2 * nx + ny, len(rim))
    edges = [rim[cuts[k]:cuts[k + 1]] for k in range(4)]
    pts = mesh.vertices

    def middle(edge):
        band = edge[max(1, len(edge) // 3):max(2, 2 * len(edge) // 3)]
        return sum(pts[i].co.z for i in band) / len(band)

    mids = [middle(e) for e in edges]
    corners = [pts[e[0]].co.copy() for e in edges]
    caps = [max(mids[k], mids[k - 1]) for k in range(4)]
    for v in pts:
        for c, cap in zip(corners, caps):
            if (v.co.xy - c.xy).length < reach and v.co.z > cap:
                v.co.z = cap
    worst = max(max((v.co.z for v in pts if (v.co.xy - c.xy).length < reach), default=-9.9) - cap
                for c, cap in zip(corners, caps))
    print(f"{tag}: corner above edge middle {worst:+.3f} m {'ok' if worst <= 1e-6 else 'HIGH'}")


def _seat(mesh, rim, hard, tag, reach=0.15):
    """Settles the seam onto the deck and measures it. Rays straight down from every rim vertex
    find what carries it; a rim vertex standing over 12 mm above that is pulled down to 12 mm and
    the cloth just inside follows with a falloff. A vertex whose ray finds nothing within reach
    hangs over the edge and is not counted. Prints the worst gap and the share of the rim over
    the deck within 15 mm of it (at least 90 % must be)."""
    trees = [BVHTree.FromPolygons([v.co for v in m.vertices], [p.vertices for p in m.polygons]) for m in hard]
    pts = mesh.vertices

    def gap(at):
        best = None
        for tree in trees:
            hit = tree.ray_cast(at, Vector((0.0, 0.0, -1.0)), reach)
            if hit[0] is not None and (best is None or hit[3] < best):
                best = hit[3]
        return best

    for _ in range(2):   # the falloff moves the seam a little too: a second pass takes that back
        fixes = []
        for i in rim:
            at = pts[i].co.copy()
            d = gap(at)
            if d is not None and d > 0.012:
                pts[i].co.z -= d - 0.012
                fixes.append((at.xy, d - 0.012))
        if not fixes:
            break
        tree = KDTree(len(fixes))
        for k, (at, _) in enumerate(fixes):
            tree.insert(at.to_3d(), k)
        tree.balance()
        for v in pts:
            _, k, away = tree.find(v.co.xy.to_3d())
            if away < 0.06:
                v.co.z -= fixes[k][1] * (1.0 - away / 0.06) * 0.7
    gaps = [g for i in rim if (g := gap(pts[i].co.copy())) is not None]
    gaps.sort()
    if not gaps:
        print(f"{tag}: rim over no deck")
        return
    share = sum(g <= 0.015 for g in gaps) / len(gaps)
    print(f"{tag}: rim gap worst {gaps[-1]:.3f} m, within 15 mm {share:.0%} of {len(gaps)} "
          f"{'ok' if share >= 0.9 else 'HOVER'}")


def _body(mesh, matrix, rim, tag):
    """The pillow's body: its thickness through the middle along its own normal, and how deep the
    outline dips inside its convex hull seen along that normal. Prints both; a body needs 0.10 m
    or more of thickness and a notch no deeper than 0.03 m."""
    normal = (matrix.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    side = normal.orthogonal().normalized()
    up = normal.cross(side)
    pts = [v.co for v in mesh.vertices]
    middle = sum(pts, Vector()) / len(pts)
    flat = [((p - middle).dot(side), (p - middle).dot(up)) for p in pts]
    depth = [(p - middle).dot(normal) for p in pts]
    near = [d for d, (x, y) in zip(depth, flat) if math.hypot(x, y) < 0.06]
    thick = max(near) - min(near) if near else 0.0
    # The outline: the seam, seen along the pillow's normal, against its convex hull.
    ring = sorted({flat[i] for i in rim})
    hull = []
    for p in ring:
        while len(hull) > 1 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                 - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) <= 0:
            hull.pop()
        hull.append(p)
    lower = len(hull)
    for p in reversed(ring):
        while len(hull) > lower and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                     - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) <= 0:
            hull.pop()
        hull.append(p)
    if len(hull) > 1:
        hull.pop()

    def to_edge(p, a, b):
        span = (b[0] - a[0], b[1] - a[1])
        long = span[0] ** 2 + span[1] ** 2
        t = 0.0 if long < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * span[0] + (p[1] - a[1]) * span[1]) / long))
        return math.hypot(p[0] - a[0] - span[0] * t, p[1] - a[1] - span[1] * t)
    notch = max((min(to_edge(p, hull[k], hull[(k + 1) % len(hull)]) for k in range(len(hull)))
                 for p in ring), default=0.0) if len(hull) > 2 else 0.0
    print(f"{tag}: middle thickness {thick:.3f} m, outline notch {notch:.3f} m "
          f"{'ok' if thick >= 0.10 and notch <= 0.03 else 'WEAK'}")


def cushion(collection, name, length, width, matrix, hard, puff=95.0, kind="dokuma", step=0.02, steps=80,
            weight=0.03, turn=0, cord=0.0034, blunt=0.17, sunk=0.0, sag=0.0, lump=1.0, stiff=1.0):
    """One cushion, its length on X, thrown from matrix on the hard meshes. puff: how much filling
    is left in it (60: flat and slack, 95: worn, 130: still plump). Returns the object in world
    space, smooth, with its corded seam (cord: the cord's radius, 0 for a plain seam).
    blunt: the corners' rounding. sunk: how much of the filling has sunk from the +Y side to the
    other. sag: how far in from the seam the cloth has sagged onto what carries it (for one lying
    flat; 0: not at all). lump: how unevenly the filling presses (1: balled together, 0: even).
    stiff: how tight the cover is pulled (1: as settled, 3: firm)."""
    wave = 7.3 * turn + 0.4
    bm, rim, far, size = _sheets(length, width, step, wave, blunt)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    hard = _near(hard, matrix, max(length, width) / 2 + 0.25)
    settled = _settle(mesh, matrix, hard, puff, steps, weight, wave + 3.1, far, sunk, lump, stiff)
    if sag:
        _sag(settled, far, hard, sag)
    _shape(settled, rim, size, name)
    if sag:
        _seat(settled, rim, hard, name)
    else:
        _body(settled, matrix, rim, name)
    seam = [settled.vertices[i].co.copy() for i in rim]
    bm = bmesh.new()
    bm.from_mesh(settled)
    uv = bm.loops.layers.uv["UVMap"]
    # The cord: five-sided, round the whole seam, worn thin in places.
    rings = []
    closed = seam + seam[:2]
    for p, (_, n, b) in zip(closed[:-1] if cord else [], transport(closed)[:-1]):
        thick = cord * (1.0 + 0.7 * noise.noise(p * 23))
        rings.append([bm.verts.new(p + (n * math.cos(t) + b * math.sin(t)) * thick) for t in (math.tau * k / 5 for k in range(5))])
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        for q in range(5):
            face = bm.faces.new((a[q], a[(q + 1) % 5], b[(q + 1) % 5], b[q]))
            for loop, (along, round_) in zip(face.loops, ((k, q), (k, q + 1), (k + 1, q + 1), (k + 1, q))):
                loop[uv].uv = (along * step, round_ * 0.007)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(settled)
    bm.free()
    settled.name = name
    settled.shade_smooth()
    obj = bpy.data.objects.new(name, settled)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    settled.materials.clear()
    settled.materials.append(cover(kind, turn))
    collection.objects.link(obj)
    return obj


def _box(low, high):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    low, high = Vector(low), Vector(high)
    for v in bm.verts:
        v.co = (low + high) / 2 + Vector(v.co[i] * (high - low)[i] for i in range(3))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    mesh = bpy.data.meshes.new("Minder_engel")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _sitter(at, facing):
    """Somebody's seat and thighs, sitting on a cushion at that point, the knees towards facing."""
    bm = bmesh.new()
    turn = Matrix.Translation(at) @ Matrix.Rotation(facing, 4, "Z")
    for x, y, rx, ry, rz in ((-0.09, -0.02, 0.135, 0.16, 0.12), (0.09, -0.02, 0.135, 0.16, 0.12),
                             (-0.12, 0.22, 0.085, 0.26, 0.08), (0.12, 0.22, 0.085, 0.26, 0.08)):
        part = turn @ Matrix.Translation((x, y, rz)) @ Matrix.Diagonal((rx, ry, rz, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=part)
    mesh = bpy.data.meshes.new("Minder_oturan")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _boards(deck, floor):
    """The sedirs' boards as (low corner, high corner), each at its own height; without the
    board objects, the two sedirs as drawn."""
    boards = []
    for o in deck:
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        boards.append(tuple(Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max)))
    return boards or [(Vector((0.40, 0.40, floor + 0.2)), Vector((1.145, 4.40, floor + 0.30))),
                      (Vector((0.40, 0.40, floor + 0.2)), Vector((4.22, 1.145, floor + 0.30)))]


@replaces("minder")
def basoda(collection, seed=1, deck=None, floor=3.0, wall=0.43, name="Minder"):
    """Dresses the başoda's two sedirs (the west one along Y, the south one along X) and returns
    the cushions; an earlier call's are replaced.
    deck: the sedirs' board objects (default: every mesh in the scene named *SEDIR-B?_Deck*);
    their world shape carries the cushions."""
    bpy.context.view_layer.update()
    rng = seeded(seed)
    if deck is None:
        deck = [o for o in bpy.context.scene.objects if o.type == "MESH" and "SEDIR-B" in o.name and "_Deck" in o.name]
    boards = _boards(deck, floor)
    # The cloth stops GAP short of a hard mesh: each stands back by that, so the cloth touches.
    hard = [_box((lo.x - 0.004, lo.y - 0.004, lo.z - 0.06), hi + Vector((0.004, 0.004, 0.002 - GAP))) for lo, hi in boards]
    hard += [_box((0.2, 0.2, floor), (wall + 0.004 - GAP, 5.5, floor + 1.6)), _box((0.2, 0.2, floor), (4.4, wall + 0.004 - GAP, floor + 1.6)),
             _box((0.2, 0.2, floor - 0.2), (4.4, 5.5, floor + 0.004 - GAP)),
             _box((0.40, 1.10, floor), (1.10, 4.38, floor + 0.2)), _box((0.40, 0.40, floor), (4.20, 1.10, floor + 0.2))]
    out, top = [], floor + 0.31

    def lay(tag, length, width, at, turn, **how):
        matrix = Matrix.Translation(at) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()
        extra = how.pop("press", None)
        if tag.startswith(("arka", "yerde")):   # a back: a thin seam, blunt corners, finer folds
            how = {"cord": 0.0024, "blunt": 0.24, "step": 0.016, **how}
        else:
            how.setdefault("sag", 0.09)
        how.setdefault("steps", 60)
        obj = cushion(collection, f"{name}_{tag}", length, width, matrix, hard + ([extra] if extra else []), turn=len(out), **how)
        out.append(obj)
        if extra:
            bpy.data.meshes.remove(extra)
        hard.append(obj.data)
        return obj

    r = rng.uniform
    # Seats. West: along Y, the front edge to +X (turned by 90: the sheet's -Y is the front).
    lay("bati_1", 1.08, 0.72, (0.80, 1.72, top + 0.07), (0, 0, 90 + r(-2, 2)), puff=88)
    lay("bati_2", 1.12, 0.72, (0.81, 2.80, top + 0.06), (0, 0, 90 + r(-2, 2)), puff=118,
        press=_sitter((0.74, 2.83, floor + 0.335), math.radians(-90)))
    # The whole one on the north end is worn flat.
    lay("bati_3", 1.08, 0.72, (0.775, 3.88, top + 0.07), (0, 0, 92), puff=92)
    for k, (x, long, puff) in enumerate(((1.80, 1.20, 80), (2.98, 1.16, 102))):
        lay(f"guney_{k + 1}", long, 0.72, (x, 0.80, top + 0.07), (0, 0, 180 + r(-2.5, 2.5)), puff=puff)
    lay("guney_3", 0.66, 0.70, (3.88, 0.81, top + 0.07), (0, 0, 184), puff=84)
    # Backs. Upright ones lean on the wall, slumped; the others have had decades to fall: one
    # lies on the seat in front of its place, one on the north seat, one on the floor.
    high = floor + 0.66
    lay("arka_1", 0.70, 0.42, (0.60, 1.55, high), (74, 0, 90 + 4), puff=70, kind="dokuma", lump=0.0, stiff=3.0, weight=0.03, blunt=0.30)
    lay("arka_2", 0.68, 0.42, (0.93, 1.93, floor + 0.56), (6, -4, 90 + 16), puff=75, kind="bordo", lump=0.0, stiff=3.0, weight=0.03, blunt=0.30)
    lay("arka_3", 0.72, 0.42, (0.83, 3.62, floor + 0.60), (14, 5, 90 + 24), puff=108, kind="dokuma", sunk=0.3)
    lay("arka_4", 0.70, 0.42, (1.50, 0.60, high), (72, 0, 180 - 5), puff=114, kind="bordo", sunk=0.3, blunt=0.34)
    lay("arka_5", 0.66, 0.42, (2.70, 0.63, high), (64, -15, 180 + 7), puff=116, kind="dokuma", sunk=0.3, blunt=0.34)
    lay("yerde", 0.70, 0.42, (2.62, 1.44, floor + 0.30), (38, 4, 180 - 14), puff=104, kind="dokuma", sunk=0.3)

    for mesh in hard:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    return out


@replaces("minder")
def build(parent_collection=None, seed=1, name="Minder_tek", **options):
    """One loose cushion at the origin on a bare floor; options as for cushion(). An earlier one of the
    same name is replaced."""
    collection = parent_collection or bpy.context.scene.collection
    options = {"length": 1.1, "width": 0.72, "matrix": Matrix.Translation((0, 0, 0.06)), "turn": seed, **options}
    ground = _box((-2, -2, -0.1), (2, 2, 0))
    obj = cushion(collection, name, hard=[ground], **options)
    bpy.data.meshes.remove(ground)
    return [obj, *obj.children]


if __name__ == "__main__":
    demo = bpy.data.collections.new("Minder_ornek")
    bpy.context.scene.collection.children.link(demo)
    basoda(demo)
