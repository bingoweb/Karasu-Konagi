"""K5 hard element: the liver's path in the lohusa room (docs/KORKU-KARELER.md, Kare 5.1).

Something tore the mother's liver out and made for the nailed west window with it. At the bed a
soaked spot in dense spatter; from it a dragged trail of old blood across the floorboards, with
fallen drops along it; where the trail bends towards the window the liver itself, dropped: an
adult's, 29 cm, its torn end raw, flies on it and round it, some on their backs. From there the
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
from functools import partial
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import replaces, seeded

from sahne.ortak import drop, finish, surface
from sahne.tarama import (
    DRIP,
    DROPS,
    HAND,
    RUN,
    SMEAR,
    SPRAY,
    flesh_material,
    fly_mesh,
    gouge,
    sheet,
)

TAG = "K5_cigerin_yolu"
UP = Vector((0.0, 0.0, 1.0))
LIVER = 0.321  # an adult's, along its length
FINGERS = (0.30, 0.10, 0.76, 0.94)  # the hand scan's three long fingers: drawn out, a drag mark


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
        lump = 1.0 + 0.028 * noise.noise(q * 2.2 + Vector((seed, 0, 0)))
        cleft = math.exp(-((q.x - 0.22 + 0.122 * q.y + 0.053 * q.y**2) / 0.079) ** 2)
        torn = 0.035 * noise.noise(q * 6.0 + Vector((seed, seed, 0))) * smooth(0.38, 0.94, q.y)
        x = q.x * LIVER / 2
        y = (q.y + torn) * 0.134 * (1.0 - 0.59 * left ** 2) * (1.0 - cleft * (0.14 + 0.38 * front ** 2))
        y += 0.032 * left**3 - 0.013 * (1 - q.x**2)
        tall = 0.074 * (1.0 - 0.82 * left ** 1.7) * (1.0 - 0.39 * cleft) * (1.0 - 0.81 * front ** 2)
        z = max(q.z * tall, -0.004 - 0.03 * tall)  # slumped flat where it lies
        v.co = Vector((x * (1 + (lump - 1) * (1 - q.x**2)), y * lump, z * lump))
        flat[v] = (q.x, q.y, q.z)
    for face in bm.faces:
        for loop in face.loops:
            qx, qy, _qz = flat[loop.vert]
            # Laid flat from above, inside the scan's dark muscle (its edge is bare padding).
            loop[uv].uv = (0.42 + 0.20 * qx, 0.46 + 0.12 * qy)
    turn = Matrix.Rotation(yaw, 4, "Z")
    # The short vessel folds under the heavy lobe.
    _stump(bm, uv, Vector((0.025, 0.026, 0.012)), 0.045, 0.006, seed)
    for v in bm.verts:
        p = turn @ v.co + rest
        under = drop(tree, p, rest.z + 0.3) if tree else (rest, UP)
        v.co = p + UP * ((under[0].z if under else rest.z) - rest.z + 0.0052)
    flesh = flesh_material("Sahne_Ciger", dark=0.23)
    skin = next(n for n in flesh.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tone = skin.inputs["Base Color"].links[0].from_node
    tone.inputs["B"].default_value = (0.42, 0.17, 0.26, 1)
    skin.inputs["Coat Weight"].default_value = 0.045
    skin.inputs["Coat Roughness"].default_value = 0.42
    skin.inputs["Specular IOR Level"].default_value = 0.21
    wet = skin.inputs["Roughness"].links[0].from_node
    wet.operation = "MULTIPLY_ADD"
    wet.inputs[1].default_value = 0.32
    wet.inputs[2].default_value = 0.41
    bend = next(n for n in flesh.node_tree.nodes if n.type == "NORMAL_MAP")
    bend.inputs["Strength"].default_value = 0.09
    obj = finish(name, bm, collection, flesh, TAG)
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
        centre = root + Vector((0.006 * math.sin(3.0 * t + seed), long * t, 0.008 * math.sin(4.0 * t) - 0.006 * t * t))
        ring = []
        for k in range(around):
            a = math.tau * k / around
            ragged = 0.23 * long * t ** 3 * noise.noise(Vector((3.0 * math.cos(a), 3.0 * math.sin(a), seed * 7.0)))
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
            for loop, du, dv in zip(face.loops, (k, k+1, k+1, k), (0, 0, 1, 1), strict=True):
                loop[uv].uv = (0.45 + 0.11 * du / around, v + 0.046 * dv)
    for ring in (made[0][::-1], inner[-1]):
        cap = bm.faces.new(ring)
        for loop in cap.loops:
            loop[uv].uv = (0.46 + 3 * loop.vert.co.x, 0.4 + 3 * loop.vert.co.z)
        bmesh.ops.triangulate(bm, faces=[cap])


def _flies(name, collection, spots, rng):
    """Dead flies at the spots (point, normal, lying): blowfly-sized, each turned its own way,
    those lying dead on their backs or sides. Joined into one object."""
    source_mesh = fly_mesh()
    bm = bmesh.new()
    for point, up, dead in spots:
        size = rng.uniform(0.014, 0.018)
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


@replaces(TAG)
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
    under = None
    for aside in (0.0, 0.03, -0.03, 0.07, -0.07):   # the first ray may fall through a joint between boards
        under = under or (drop(tree, b + east * 0.05 + north * aside, 9.0) if tree else None)
    floor_z = under[0].z if under else 0.0
    sill_z = sill_top if sill_top is not None else floor_z + 0.825
    on_wall = drop(wall_tree, b - east * 0.05, sill_z + 0.5) if wall_tree else None
    ledge_z = on_wall[0].z if on_wall else sill_z
    front = max(((o.matrix_world @ Vector(c)).x for o in sill for c in o.bound_box),
                default=wall_x - 0.125) if sill else (sill_x or wall_x - 0.15) - 0.07
    ledge = max(0.06, wall_x - front)  # how deep the ledge is in front of the sill
    made, lay = [], partial(sheet, tag=TAG)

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
        route = [at(t)[0] for t in np.linspace(-0.035, 1.075, 11)]
        for lane, span, pressure in ((-0.087, 0.061, 0.71), (-0.026, 0.14, 0.98), (0.046, 0.094, 0.82),
                                     (0.096, 0.037, 0.59)):
            c.drag(HAND, route, 0, length * 1.16, span, lane, crop=FINGERS,
                   flip=lane > 0, strength=pressure, dry=0.35)
        spot, turn = at(liver_at)  # it lay there and bled out
        c.stamp(SPRAY, spot, (0.46, 0.31), turn, crop=(0.25, 0.25, 0.75, 0.75), age=0.94, strength=1.25, pool=True)
        # The compact, opaque pool here used to merge with the stain at the skirting.
        spot, turn = at(0.978)
        c.stamp(SMEAR, spot, (0.44, 0.27), turn, age=0.91, strength=1.12)
        c.stamp(SPRAY, spot, (0.28, 0.42), turn, crop=(0.28, 0.22, 0.77, 0.72), age=0.95, strength=1.1, pool=True)
        c.stamp(DROPS, spot, (0.46, 0.42), 0.24, age=0.93, strength=0.75)
        for k in range(8):  # drops fell from what was carried
            spot, _ = at(0.03 + 0.13 * k + rng.uniform(-0.03, 0.03))
            big = rng.uniform(0.25, 0.45)
            c.stamp(DROPS, (spot[0], spot[1] + rng.uniform(-0.2, 0.2)), (big, big), rng.uniform(0.0, math.tau),
                    age=rng.uniform(0.8, 0.95))

        # A fresh leak follows the old streaks only where the organ came to rest.
        (cx, cy), turn = at(liver_at)
        c.stamp(SMEAR, (cx + 0.21, cy), (0.94, 0.24), turn, age=0.53, strength=1.4)
        slide = [at(t)[0] for t in np.linspace(liver_at * 0.34, liver_at, 10)]
        for lane, span in ((-0.049, 0.084), (0.046, 0.035)):
            c.drag(HAND, slide, 0, length * liver_at * 0.66, span, lane, crop=FINGERS,
                   age=0.12, strength=1.32, dry=0.13)
        y, x = np.ogrid[:c.h, :c.w]
        wet = np.exp(-(((x * c.texel - cx - 0.16) / 0.47) ** 2 + ((y * c.texel - cy) / 0.125) ** 2))
        wet *= c.opacity
        c.rough *= 1.0 - 0.93 * wet
        c.colour *= (1.14, 0.92, 1.18)
        c.colour[..., 0] *= 1.0 + 0.33 * wet

    made.append(lay(name, collection, origin, east, north, UP, size, tree, lay_floor,
                    bridge=True, step=0.005, dull=0.11, soaked=0.48, tint=(0.35, 0.115, 0.063)))

    # 2. Up the wall under the window: hands dragged down, one over another, and the runs that
    # came over the ledge's edge.
    top = ledge_z - floor_z
    middle = 0.5

    def slide(c, spot, wide, tall, lean, flip, part, hard, travel):
        # The heel slips sideways as the fingers lose their grip.
        for t in (0.94, 0.73, 0.55, 0.36, 0.22, 0.11, 0.045, 0):
            p = (spot[0] + travel * t * (lean + 0.21 * t), spot[1] - travel * t)
            c.stamp(HAND, p, (wide * (1 - 0.13 * t), tall), lean + t * 0.22, crop=part, flip=flip,
                    age=0.92, strength=(0.81 if not t else 0.33 * (1 - 0.68 * t)), spread=hard * (1 - t), grain=0.68)

    def lay_wall(c):
        # One person's hands, again and again: whole, then only the fingers, then the heel of a palm.
        full, fingers, palm = (0.0, 0.0, 1.0, 1.0), (0.28, 0.42, 1.0, 0.97), (0.0, 0.03, 0.75, 0.62)
        for off, high, wide, tall, lean, flip, part, hard in (
                (-0.31, 0.16, 0.207, 0.26, 0.33, False, full, 0.006),
                (0.04, 0.31, 0.16, 0.19, -0.54, True, fingers, 0.004),
                (0.27, 0.14, 0.235, 0.255, -0.18, True, full, 0.011),
                (-0.15, 0.51, 0.155, 0.13, 0.68, False, palm, 0.008)):
            spot = (middle + off, top - high)
            down = rng.uniform(0.26, 0.49)
            for j in range(3):
                run = down * rng.uniform(0.62, 1.14)
                u = spot[0] + (j - 1) * 0.027
                c.stamp(HAND, (u + lean * 0.13, spot[1] - run * 0.41), (wide * 0.24, run),
                        lean * 0.48, crop=FINGERS, flip=flip, age=0.89, strength=0.68, grain=0.67)
            slide(c, spot, wide, tall, lean, flip, part, hard, down * (0.31 if flip else 0.48))
        for k in range(3):
            run = rng.uniform(0.32, 0.66)
            c.stamp((DRIP, RUN)[k % 2], (middle + rng.uniform(-0.24, 0.24), top - run * 0.45), (run * 0.7, run),
                    rng.uniform(-0.02, 0.02), flip=k % 3 == 0, age=0.92)
        c.drag(HAND, [(0.57, top + 0.09), (0.49, top * 0.53), (0.51, -0.10)],
               -0.07, top + 0.29, 0.12, crop=FINGERS, age=0.96, strength=1.15, dry=0.28)
        c.stamp(DROPS, (middle, 0.025), (0.37, 0.20), 0.1, age=0.9, strength=0.68)
        c.colour *= (1.65, 1.28, 1.08)

    cell = (top - 0.0005) / round(top / 0.01) * (1.0 - 1e-6)  # whole cells, up to the very edge
    made.append(lay(name + "_duvar", collection, Vector((wall_x, b.y - middle, floor_z)), north, UP,
                       normal, (2 * middle, top - 0.0005), wall_tree, lay_wall, texel=cell / 10, step=cell,
                       lift=0.002, soaked=0.2))

    # 3. The lowest nailed boards: gouged by fingernails down to clean wood, and the hands again.
    nails = [(where + (f - 1.5) * 0.018 + rng.uniform(-0.003, 0.003), 0.245 - rng.uniform(0.0, 0.03),
              rng.uniform(0.11, 0.19), lean)
             for where, lean in ((0.07, 0.10), (0.20, -0.07), (0.33, 0.05)) for f in range(4)]

    def lay_boards(c):
        for where, high, big, lean, flip in ((0.11, 0.14, 0.18, 0.54, False), (0.34, 0.35, 0.21, -0.27, True)):
            slide(c, (where, high), big, big * 1.24, lean, flip,
                  (0.04, 0.2 if flip else 0, 0.96, 1.0), 0.007, 0.127 if flip else 0.055)
        c.stamp(RUN, (0.22, 0.13), (0.17, 0.24), 0.0, age=0.92)
        gouge(c, nails, seed)

    made.append(lay(name + "_tirnak", collection, Vector((wall_x, b.y - 0.33, sill_z + 0.005)), north,
                       UP, normal, (0.66, 0.52), board_tree, lay_boards, texel=0.0005, step=0.005, lift=0.0008))

    # 4. On the ledge, what ran off those hands.
    def lay_ledge(c):
        c.stamp(SPRAY, (0.42, ledge * 0.12), (0.78, 0.30), 0.05, crop=(0.2, 0.25, 0.8, 0.75), age=0.9, strength=1.5,
                pool=True)
        slide(c, (0.62, ledge * 0.55), 0.18, 0.21, -0.39, False, (0.0, 0.14, 1, 0.95), 0.005, 0.078)
        c.stamp(DROPS, (0.42, ledge / 2), (0.5, 0.5), 1.0, age=0.85)

    made.append(lay(name + "_sizinti", collection, Vector((wall_x - 0.0005, b.y - 0.42, ledge_z)), north, -east,
                       UP, (0.84, ledge - 0.002), wall_tree, lay_ledge, step=0.005, soaked=0.2))

    # 5. The liver in the trail, across the view, and the flies on it and round it.
    (x, y), _ = at(liver_at)
    rest = origin + east * x + north * y
    liver = _liver(name + "_ciger", collection, tree, rest, 0.025, seed)
    made.append(liver)
    skin = surface([liver])
    spots = []
    for k in range(flies):
        if k % 8 == 0:
            hit = drop(skin, rest + east * rng.uniform(-0.096, 0.088) + north * rng.uniform(-0.038, 0.049), rest.z + 0.3)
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
