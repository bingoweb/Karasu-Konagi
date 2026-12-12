"""K5 hard element: the liver's path in the lohusa room (docs/KORKU-KARELER.md, Kare 5.1).

Something tore the mother's liver out and made for the nailed west window with it. At the bed a
soaked spot in dense spatter; from it a dragged trail of old blood across the floorboards, with
fallen drops along it; where the trail bends towards the window the liver itself, dropped: an
adult's, 27 cm, its torn end raw, flies on it and round it, some on their backs. From there the
trail goes on thinner to the wall and up it: hands dragged down the plaster, one over another,
runs coming over the ledge's edge, and on the lowest nailed boards the same hands again, over
fingernail gouges. It had to let go of the liver to claw at the window.

Every mark is a scan of real blood and real flesh (tarama.py; the user's rule of 2026-12-12);
the flies are a modelled housefly with photographed textures. Only the gouges are cut by code,
and their bared wood is a scan.

Measured 2026-12-12 from D5_05_lohusa: the frame must tilt 12 degrees down, as in K4. The bed is
then at (514, 914) px, the trail's foot at the wall at (1480, 990), the ledge at (1529, 685). On
the ledge a liver is 80 px wide and reads as a loaf; on the floor, lying across the view, it is
twice that and stands in the trail, so that is where it lies. The camera looks along the wall
(22 degrees off it): the niche's near side hides the boards from 7 cm north of the trail's end on.

build() returns [trail, wall, boards, stain, liver, flies].
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded

from sahne.ortak import blur, drop, fbm, finish, smooth_step, surface
from sahne.tarama import (
    DRIP,
    DROPS,
    HAND,
    RUN,
    SMEAR,
    SPRAY,
    Canvas,
    decal_material,
    flesh_material,
    fly_mesh,
)

TAG = "K5_cigerin_yolu"
UP = Vector((0.0, 0.0, 1.0))
LIVER = 0.29  # an adult's, along its length
FINGERS = (0.30, 0.10, 0.76, 0.94)  # the hand scan's three long fingers: drawn out, a drag mark


def _sheet(name, collection, origin, eu, ev, normal, size, tree, paint, texel=0.001,
           step=0.01, lift=0.0012, **look):
    """A sheet of scans lying on a surface: a grid from origin along eu and ev (eu x ev =
    normal), raycast onto the tree's surface. paint(canvas) stamps the scans, in metres along
    eu and ev. look: decal_material's settings."""
    cols, rows = int(size[0] / step) + 1, int(size[1] / step) + 1
    co = np.zeros((rows, cols, 3), np.float32)
    ok = np.zeros((rows, cols), bool)
    for j in range(rows):
        for i in range(cols):
            p = origin + eu * (i * step) + ev * (j * step)
            if tree:
                hit = tree.ray_cast(p + normal * 0.4, -normal, 0.8)
                if hit[0] is None:
                    continue
                p = hit[0]
            co[j, i] = p + normal * lift
            ok[j, i] = True
    n = round(step / texel)
    canvas = Canvas(((cols - 1) * step, (rows - 1) * step), texel)
    paint(canvas)
    images = canvas.images(name)
    inked = canvas.opacity.reshape(rows - 1, n, cols - 1, n).max(axis=(1, 3)) > 0.01
    inked = blur(inked.astype(np.float32), 1.0) > 0.0  # a cell round it, for the soaked halo
    depth = co @ np.array(normal, np.float32)  # no sheet hangs across a step in the surface
    corners = np.stack([depth[:-1, :-1], depth[:-1, 1:], depth[1:, 1:], depth[1:, :-1]])
    face = inked & (np.ptp(corners, axis=0) < 0.015) & ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    used = np.zeros((rows, cols), bool)
    for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
        used[dj:rows - 1 + dj, di:cols - 1 + di] |= face
    index = np.full((rows, cols), -1, np.int64)
    index[used] = np.arange(int(used.sum()))
    quads = np.stack([index[:-1, :-1][face], index[:-1, 1:][face], index[1:, 1:][face],
                      index[1:, :-1][face]], axis=1)
    jj, ii = np.nonzero(used)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(jj))
    mesh.vertices.foreach_set("co", co[used].ravel())
    mesh.loops.add(quads.size)
    mesh.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set("loop_start", np.arange(len(quads), dtype=np.int32) * 4)
    mesh.update(calc_edges=True)
    mesh.validate()
    uv = np.stack([ii / (cols - 1), jj / (rows - 1)], axis=1).astype(np.float32)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[loops].ravel())
    mesh.materials.append(decal_material(f"Sahne_Kan_{name}", *images, **look))
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = TAG
    obj.visible_shadow = False
    collection.objects.link(obj)
    return obj


def _liver(name, collection, tree, rest, yaw, seed):
    """An adult's liver lying on its flat side on the surface at rest, its length turned by yaw:
    the big right lobe at -x, the left lobe thinning to a wedge at +x, the cleft between them
    and the torn stump of its vessels in the cleft. Its skin is the flesh scan: the dark muscle
    over the lobes, the sinew and fat at the stump."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    flat = {}
    for v in bm.verts:
        q = v.co.copy()
        left = 0.5 + 0.5 * q.x  # 0 at the right lobe's end, 1 at the left lobe's tip
        front = 0.5 - 0.5 * q.y  # 1 at the sharp lower edge
        lump = 1.0 + 0.07 * noise.noise(q * 2.2 + Vector((seed, 0, 0))) \
            + 0.03 * noise.noise(q * 6.0 + Vector((0, seed, 0))) + 0.012 * noise.noise(q * 17.0)
        cleft = math.exp(-((q.x - 0.18) / 0.08) ** 2)
        torn = 0.10 * noise.noise(q * 9.0 + Vector((seed, seed, 0))) * smooth(0.55, 1.0, q.y)
        x = q.x * LIVER / 2
        y = (q.y + torn) * 0.102 * (1.0 - 0.45 * left ** 1.6) * (1.0 - 0.45 * cleft * front ** 2)
        tall = 0.062 * (1.0 - 0.62 * left ** 1.3) * (1.0 - 0.35 * cleft) * (1.0 - 0.75 * front ** 2)
        z = max(q.z * tall, -0.004 - 0.03 * tall)  # slumped flat where it lies
        v.co = Vector((x * lump, y * lump, z * lump))
        flat[v] = (q.x, q.y, q.z)
    for face in bm.faces:
        for loop in face.loops:
            qx, qy, _qz = flat[loop.vert]
            # Laid flat from above, inside the scan's dark muscle (its edge is bare padding).
            loop[uv].uv = (0.42 + 0.20 * qx, 0.46 + 0.12 * qy)
    turn = Matrix.Rotation(yaw, 4, "Z")
    for k, (at, long, thick) in enumerate(((0.16, 0.030, 0.0125), (0.34, 0.022, 0.0090), (0.02, 0.018, 0.0070))):
        _stump(bm, uv, Vector((at * LIVER / 2, 0.058, 0.018)), long, thick, seed + k)
    for v in bm.verts:
        p = turn @ v.co + rest
        under = drop(tree, p, rest.z + 0.3) if tree else (rest, UP)
        v.co = p + UP * ((under[0].z if under else rest.z) - rest.z + 0.0065)
    obj = finish(name, bm, collection, flesh_material(), TAG)
    return obj


def smooth(lo, hi, x):
    t = min(1.0, max(0.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def _stump(bm, uv, root, long, thick, seed):
    """A torn vessel: a short limp tube with a ragged open end, skinned with the scan's sinew."""
    rings, around = 9, 14
    made = []
    for i in range(rings + 1):
        t = i / rings
        centre = root + Vector((0.006 * math.sin(3.0 * t + seed), long * t, -0.016 * t * t))
        ring = []
        for k in range(around):
            a = math.tau * k / around
            ragged = (0.35 * long * noise.noise(Vector((3.0 * math.cos(a), 3.0 * math.sin(a), seed * 7.0)))
                      if i == rings else 0.0)
            r = thick * (1.25 - 0.45 * t + 0.35 * max(0.0, t - 0.8) / 0.2)
            ring.append(bm.verts.new(centre + Vector((r * math.cos(a), ragged, 0.7 * r * math.sin(a)))))
        made.append(ring)
    for i in range(rings):
        for k in range(around):
            j = (k + 1) % around
            face = bm.faces.new((made[i][k], made[i][j], made[i + 1][j], made[i + 1][k]))
            for loop, (u, v) in zip(face.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1)), strict=True):
                loop[uv].uv = (0.83 + 0.06 * u / around, 0.44 + 0.08 * v / rings)
    # Its mouth: the wall turns in and the tube runs back into the dark.
    inner = [[bm.verts.new(v.co.lerp(centre, 0.28) - Vector((0.0, back * long, 0.0))) for v in made[-1]]
             for back in (0.02, 0.75)]
    for one, two, v in ((made[-1], inner[0], 0.40), (inner[0], inner[1], 0.50)):
        for k in range(around):
            j = (k + 1) % around
            face = bm.faces.new((one[k], one[j], two[j], two[k]))
            for loop in face.loops:
                loop[uv].uv = (0.52, v)  # dark flesh


def _flies(name, collection, spots, rng):
    """Dead flies at the spots (point, normal, lying): blowfly-sized, each turned its own way,
    those lying dead on their backs or sides. Joined into one object."""
    source_mesh = fly_mesh()
    bm = bmesh.new()
    for point, up, dead in spots:
        size = rng.uniform(0.013, 0.016)
        tip = math.pi + rng.uniform(-0.5, 0.5) if dead else rng.uniform(-0.12, 0.12)
        lie = up.to_track_quat("Z", "Y").to_matrix().to_4x4()
        rot = lie @ Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "Z") @ Matrix.Rotation(tip, 4, "Y")
        height = 0.30 * size if dead else 0.0
        place = Matrix.Translation(point + up * (height + 0.0004)) @ rot @ Matrix.Scale(size, 4)
        start = len(bm.verts)
        bm.from_mesh(source_mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.transform(bm, matrix=place, verts=bm.verts[start:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(source_mesh.materials[0])
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = TAG
    collection.objects.link(obj)
    return obj


def build(parent_collection=None, seed=1, start=(16.05, -8.25), end=(13.42, -8.4),
          floor=None, wall=None, boards=None, sill=None, wall_x=13.4, liver_at=0.62,
          width=0.3, sill_top=None, sill_x=None, flies=26, name="Cigerin_yolu"):
    """start: where the trail leaves the bed (floor xy). end: where it meets the window wall.
    floor, wall, boards, sill: lists of objects (the room's floor, the west wall under the
    window, the nailed shutter boards, the sill), raycast to sit each piece on them; the wall
    faces +x, its face at wall_x, and its top under the window is the ledge in front of the sill
    (without a wall object the ledge is at sill_top; without a sill object the sill is taken to
    lie round sill_x). sill_top: the sill's top, above which the boards are gouged (0.825 m above
    the floor if not given). liver_at: where along the trail the liver was dropped, 0 at the bed,
    1 at the wall. width: the trail's. flies: how many."""
    rng = seeded(seed)
    collection = parent_collection or bpy.context.scene.collection
    normal = Vector((1.0, 0.0, 0.0))  # the west wall faces +x into the room
    east, north = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    tree = surface(floor) if floor else None
    wall_tree = surface(wall) if wall else None
    board_tree = surface(boards) if boards else None
    a, b = Vector((*start, 0.0)), Vector((*end, 0.0))
    b.x = wall_x  # the trail ends in the wall
    under = drop(tree, b + east * 0.05, 9.0) if tree else None
    floor_z = under[0].z if under else 0.0
    sill_z = sill_top if sill_top is not None else floor_z + 0.825
    on_wall = drop(wall_tree, b - east * 0.05, sill_z + 0.5) if wall_tree else None
    ledge_z = on_wall[0].z if on_wall else sill_z
    front = max(((o.matrix_world @ Vector(c)).x for o in sill for c in o.bound_box),
                default=wall_x - 0.125) if sill else (sill_x or wall_x - 0.15) - 0.07
    ledge = max(0.06, wall_x - front)  # how deep the ledge is in front of the sill
    made = []

    # 1. The trail on the floor, in a sheet along x: from 0.6 m behind its start to the wall.
    back, reach = 0.6, 0.6
    origin = Vector((b.x + 0.001, min(a.y, b.y) - reach, floor_z))
    size = (a.x + back - b.x, abs(a.y - b.y) + 2 * reach)
    bend = 0.10  # the trail bows to the camera's side

    def at(t):
        """The trail at t (0 bed, 1 wall) in the sheet's metres, and its direction's angle."""
        p = a.lerp(b, t) + north * bend * math.sin(math.pi * t)
        q = a.lerp(b, t + 0.01) + north * bend * math.sin(math.pi * (t + 0.01))
        return (p.x - origin.x, p.y - origin.y), math.atan2(q.y - p.y, q.x - p.x)

    length = (b - a).length

    def lay_floor(c):
        spot, _ = at(0.0)
        c.stamp(SPRAY, spot, (1.05, 0.80), rng.uniform(-0.3, 0.3), age=0.9, strength=0.9)
        c.stamp(SPRAY, (spot[0] - 0.02, spot[1]), (0.85, 0.62), 2.4, crop=(0.25, 0.28, 0.75, 0.72),
                age=0.95, strength=1.6, pool=True)
        # What was dragged: the scan's fingers drawn out along the trail, each piece another cut,
        # lapped over the last; it was set down, pulled on, and thinned out each time.
        for k in range(7):
            t = 0.07 + 0.135 * k
            spot, turn = at(t + 0.05)
            thin = (1.0, 0.6, 0.85, 0.5, 1.0, 0.6, 0.45)[k]
            if k in (1, 4):
                c.stamp(SMEAR, spot, (length * 0.30, width * 1.3), turn + rng.uniform(-0.1, 0.1),
                        flip=k == 4, age=0.92, strength=0.8)
            for lane in range(2 if thin < 0.7 else 3):
                off = (lane - 0.8 + rng.uniform(-0.3, 0.3)) * 0.28 * width * thin
                c.stamp(HAND, (spot[0] - math.sin(turn) * off, spot[1] + math.cos(turn) * off),
                        (width * thin * rng.uniform(0.4, 0.7), length * rng.uniform(0.15, 0.25)),
                        turn - math.pi / 2 + rng.uniform(-0.09, 0.09), crop=FINGERS, flip=rng.random() < 0.5,
                        age=rng.uniform(0.85, 0.97), strength=1.1)
        spot, turn = at(liver_at)  # it lay there and bled out
        c.stamp(SPRAY, spot, (0.66, 0.50), turn, crop=(0.25, 0.25, 0.75, 0.75), age=0.94, strength=1.7, pool=True)
        spot, turn = at(0.97)  # and pooled against the wall
        c.stamp(SPRAY, (spot[0] + 0.03, spot[1]), (0.44, 0.62), 0.2, crop=(0.22, 0.25, 0.75, 0.75), age=0.95,
                strength=1.6, pool=True)
        for k in range(8):  # drops fell from what was carried
            spot, _ = at(0.03 + 0.13 * k + rng.uniform(-0.03, 0.03))
            big = rng.uniform(0.25, 0.45)
            c.stamp(DROPS, (spot[0], spot[1] + rng.uniform(-0.2, 0.2)), (big, big), rng.uniform(0.0, math.tau),
                    age=rng.uniform(0.8, 0.95))

    made.append(_sheet(name, collection, origin, east, north, UP, size, tree, lay_floor))

    # 2. Up the wall under the window: hands dragged down, one over another, and the runs that
    # came over the ledge's edge.
    top = ledge_z - floor_z
    middle = 0.5

    def lay_wall(c):
        # One person's hands, again and again: whole, then only the fingers, then the heel of a palm.
        full, fingers, palm = (0.0, 0.0, 1.0, 1.0), (0.28, 0.42, 1.0, 0.97), (0.0, 0.03, 0.75, 0.62)
        for off, high, wide, tall, lean, flip, part, hard in (
                (-0.22, 0.20, 0.21, 0.25, 0.22, False, full, 0.014), (0.07, 0.15, 0.17, 0.17, -0.30, True, fingers, 0.010),
                (-0.07, 0.36, 0.20, 0.29, -0.05, True, full, 0.018), (0.22, 0.33, 0.18, 0.15, 0.35, False, palm, 0.012),
                (-0.25, 0.50, 0.15, 0.22, 0.10, True, fingers, 0.008), (0.14, 0.53, 0.21, 0.20, -0.42, False, full, 0.016)):
            spot = (middle + off, top - high)
            down = rng.uniform(0.20, 0.42)
            c.stamp(HAND, (spot[0] + lean * 0.1, spot[1] - 0.06 - down / 2), (wide * 0.66, down), lean * 0.3,
                    crop=FINGERS, flip=flip, age=0.92, strength=0.7, spread=hard, grain=0.8)  # dragged on down
            c.stamp(HAND, spot, (wide, tall), lean, crop=part, flip=flip, age=0.9,
                    strength=rng.uniform(0.95, 1.4), spread=hard, grain=0.55)
        for k in range(6):
            run = rng.uniform(0.32, 0.66)
            c.stamp((DRIP, RUN)[k % 2], (middle + rng.uniform(-0.24, 0.24), top - run * 0.45), (run * 0.7, run),
                    rng.uniform(-0.02, 0.02), flip=k % 3 == 0, age=0.92)
        c.stamp(SPRAY, (middle, 0.0), (0.72, 0.32), 0.1, crop=(0.2, 0.25, 0.8, 0.75), age=0.9, strength=1.5, pool=True)

    cell = (top - 0.0005) / round(top / 0.01) * (1.0 - 1e-6)  # whole cells, up to the very edge
    made.append(_sheet(name + "_duvar", collection, Vector((wall_x, b.y - middle, floor_z)), north, UP,
                       normal, (2 * middle, top - 0.0005), wall_tree, lay_wall, texel=cell / 10, step=cell, soaked=0.2))

    # 3. The lowest nailed boards: gouged by fingernails down to clean wood, and the hands again.
    nails = [(where + (f - 1.5) * 0.018 + rng.uniform(-0.003, 0.003), 0.245 - rng.uniform(0.0, 0.03),
              rng.uniform(0.11, 0.19), lean)
             for where, lean in ((0.07, 0.10), (0.20, -0.07), (0.33, 0.05)) for f in range(4)]

    def lay_boards(c):
        for where, high, big, lean, flip in ((0.10, 0.15, 0.20, 0.18, False), (0.33, 0.33, 0.21, -0.12, True), (0.20, 0.36, 0.19, 0.3, False)):
            c.stamp(HAND, (where, high), (big, big * 1.2), lean, flip=flip, age=0.95, strength=1.1, spread=0.012, grain=0.45)
        c.stamp(RUN, (0.22, 0.13), (0.17, 0.24), 0.0, age=0.92)
        _gouge(c, nails, seed)

    made.append(_sheet(name + "_tirnak", collection, Vector((wall_x, b.y - 0.33, sill_z + 0.005)), north,
                       UP, normal, (0.66, 0.52), board_tree, lay_boards, texel=0.0005, step=0.005, lift=0.0008))

    # 4. On the ledge, what ran off those hands.
    def lay_ledge(c):
        c.stamp(SPRAY, (0.42, ledge * 0.12), (0.78, 0.30), 0.05, crop=(0.2, 0.25, 0.8, 0.75), age=0.9, strength=1.5,
                pool=True)
        c.stamp(DROPS, (0.42, ledge / 2), (0.5, 0.5), 1.0, age=0.85)

    made.append(_sheet(name + "_sizinti", collection, Vector((wall_x - 0.0005, b.y - 0.42, ledge_z)), north, -east,
                       UP, (0.84, ledge - 0.002), wall_tree, lay_ledge, step=0.005, soaked=0.2))

    # 5. The liver in the trail, across the view, and the flies on it and round it.
    (x, y), _ = at(liver_at)
    rest = origin + east * x + north * y
    liver = _liver(name + "_ciger", collection, tree, rest, rng.uniform(-0.15, 0.15), seed)
    made.append(liver)
    skin = surface([liver])
    spots = []
    for k in range(flies):
        if k % 3 != 2:
            hit = drop(skin, rest + east * rng.uniform(-0.11, 0.11) + north * rng.uniform(-0.05, 0.055), rest.z + 0.3)
            dead = False
        else:
            turn = rng.uniform(0.0, math.tau)
            p = rest + (east * math.cos(turn) * 1.5 + north * math.sin(turn)) * rng.uniform(0.14, 0.22)
            hit = drop(tree, p, rest.z + 0.3) if tree else (p, UP)
            dead = True
        if hit is not None:
            spots.append((hit[0], hit[1].normalized(), dead))
    made.append(_flies(name + "_sinekler", collection, spots, rng))
    return made


def _gouge(canvas, nails, seed):
    """Cuts fingernail grooves into the canvas: their bared wood is the rotten-wood scan, darkest
    where they are deepest; the canvas's normals slope into them."""
    wood = _bared_wood()
    n = wood.shape[0]
    U, V = np.meshgrid((np.arange(canvas.w) + 0.5) * canvas.texel, (np.arange(canvas.h) + 0.5) * canvas.texel)
    depth, low = np.zeros(U.shape, np.float32), np.zeros(U.shape, np.float32)
    for x, top_at, run, lean in nails:
        down = top_at - V
        t = np.clip(down / run, 0.0, 1.0)
        line = x + (lean + 1.6 * ((x * 431.0) % 1.0 - 0.5) * down) * down + 0.008 * (fbm(down / 0.07, 0.0 * V + x * 50.0, seed + 31, 2) - 0.5)
        wide = 0.0052 * np.sin(np.pi * t ** 0.45) ** 0.6  # bites in wide, runs out to a scratch
        wide = wide * (0.55 + 0.9 * ((x * 977.0) % 1.0))  # each finger bit differently
        torn = 0.9 * (fbm(U / 0.004, down / 0.09, seed + 34, 2) - 0.5)  # splinters along the grain
        groove = (down > 0.0) * (down < run) * (1.0 - smooth_step(0.25, 1.0, np.abs(U - line) / np.maximum(wide, 1e-4) + torn))
        low = np.where(groove > depth, t, low)
        depth = np.maximum(depth, groove)
    i, j = (U / 0.5 * n).astype(np.int64) % n, (V / 4.0 * n).astype(np.int64) % n  # drawn out: fibres
    cut = np.clip(depth * 4.0, 0.0, 1.0).astype(np.float32)
    # The face has weathered grey; under it the wood is still warm. The scan gives its grain.
    grain = wood[j, i].mean(axis=-1, keepdims=True)
    bared = np.clip(grain / grain.mean(), 0.5, 1.5) * np.array((0.34, 0.22, 0.125), np.float32)
    bared = bared * (1.0 - 0.88 * smooth_step(0.6, 1.0, depth))[..., None]
    red = (0.85 * smooth_step(0.35, 0.8, low))[..., None]  # the nails bled into the end of each
    bared = bared * (1.0 - red) + np.array((0.05, 0.012, 0.008), np.float32) * red
    canvas.colour = canvas.colour * (1.0 - cut[..., None]) + bared * cut[..., None]
    canvas.opacity = np.maximum(canvas.opacity, cut)
    gy, gx = np.gradient(blur(depth, 1.5) * 0.0015, canvas.texel)
    groove = np.stack([gx, gy, np.ones_like(gx)], axis=-1).astype(np.float32)
    groove /= np.linalg.norm(groove, axis=-1, keepdims=True)
    canvas.normal = np.where(cut[..., None] > 0.05, groove, canvas.normal)


def _bared_wood():
    from sahne.tarama import _read, linear, source
    folder = source() / "materials" / "old_rotten_wood_vlzhfekn"
    return linear(_read(next(folder.glob("*_BaseColor.jpg")), 1024)).astype(np.float32)
