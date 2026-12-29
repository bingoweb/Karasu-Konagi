"""Lâl on the chapel path (docs/ODALAR.md, D7): the seventh coffin has fallen, and she sits up in it before the visitor.

She sits in the path itself: his lantern, the moon and the fog light her as they light the coffin and the wood behind her (blender/kaba/bakis.py), and her
shadow falls where it falls. Two steps, each in its own Blender: her, as she is at the end of her rising, out of her own file; then the path with her in it.

    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_yolda.py -- beden <lal_tabut_kumas.npz> <lal_tabutta.blend>
    blender -b <scene> -P blender/sahne/lal_yolda.py -- yol <lal_tabutta.blend> <folder> [percent] [samples] [part: x0,x1,y0,y1]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "varlik")]
import lal
import lal_bindalli_yap as gown
import lal_tabut as seat
import lal_yolda_dusus as dusus

# Where the coffin came down: metres along the path, between the sixth and the seventh stone, and how many degrees its foot
# points past the way to the chapel. The path is a hollow a metre and a half wide between banks as high as the coffin: of
# all places and angles measured, here it lies on the ground (to 6 cm) and still stands across the visitor's way.
AT, ASKEW = 45.6, 24.0
LID = 0.92, -0.80, 17.0  # its lid flew off on the bank at her feet, whose slope turns it to the lantern: its middle, and turned by so much
EYE, AIM, LENS = (-1.62, -2.10, 1.45), (-0.10, -0.02, 0.70), 26  # of the visitor, from the coffin
LAMP = -0.90, 0.10  # when it fell he set his lantern down on the bank, where it is flat enough for it, and never took it up again: it lights her whole cheek, the side the lake took is left to the dark
HEAVY = 115.0, 14.0  # kg: the coffin with her and the lake's water in it; its lid, soaked


def seated(fallen, out):
    """Her body on its bones, her eyes, gown, cord and hair, and the black water in the coffin, as they are when she sits: one collection, to be set down anywhere."""
    d = seat.worn(fallen)
    seat.rig().animation_data_clear()
    seat.black_water()
    seat.pose(1.0)
    if not seat.wear(d, 1.0):
        raise SystemExit("the gown was not carried to the end of her rising")
    beside = Path(fallen)
    seat.lay_hair(np.load(beside.with_name("lal_bindalli.npz")), d, np.load(beside.with_name("lal_tabut_sac.npz")), 1.0)
    her = bpy.data.collections.new("LAL_tabutta")
    for o in bpy.data.objects:
        if o is seat.rig() or o.type in ("MESH", "CURVES", "CURVE") and not o.hide_render and o.name != "Fon":
            her.objects.link(o)
    bpy.data.libraries.write(str(Path(out).resolve()), {her}, path_remap="ABSOLUTE", fake_user=True, compress=True)
    print("YOLDA beden", len(her.objects), "parça", flush=True)


def inside(p, ring):
    """Whether a place lies in this convex ring of places."""
    turns = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(ring, ring[1:] + ring[:1], strict=True)]
    return all(t <= 0 for t in turns) or all(t >= 0 for t in turns)


def come_down(name, of, kg, at, turn, ground):
    """A piece of the seventh coffin once more, lying as its weight lays it on the ground there. Gives back its place, its foot towards -y as in her own file."""
    from kaba import otur
    body = otur.Body(*otur.skin(bpy.data.objects[of].data), 500.0, 6000)
    body.kg = kg
    how, middle, left, _, _ = body.rest(np.array(Matrix.Rotation(turn, 3, "Z")), 1.0, np.array(at), ground)
    lies = Matrix(how.tolist()).to_4x4()
    lies.translation = Vector(middle - how @ body.middle)
    ob = bpy.data.objects.new(name, bpy.data.objects[of].data)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = lies
    print("YOLDA", name, "eğim", round(math.degrees(math.acos(min(1.0, how[2, 2]))), 1), "derece, dengeden kalan", round(left, 4), flush=True)
    return lies @ Matrix.Rotation(math.pi / 2, 4, "Z")


def path(her, folder, percent, samples, part=None):
    """The path as he sees it, the open coffin and her in it."""
    from kaba import bakis, otur
    sc = bpy.context.scene
    line = np.array(json.loads(bpy.data.objects["SAPEL_YOLU"]["yol"]))
    s = np.arange(len(line)) * 0.8
    here, ahead = (np.array([np.interp(q, s, line[:, k]) for k in range(3)]) for q in (AT, AT + 1.2))
    toes = math.atan2(ahead[1] - here[1], ahead[0] - here[0]) + math.radians(ASKEW)
    flat = Matrix.Translation((here[0], here[1], 0)) @ Matrix.Rotation(toes + math.pi / 2, 4, "Z")
    ground, back = bpy.data.objects["SAPEL_toprak"], flat.inverted()
    tree = [BVHTree.FromObject(ground, bpy.context.evaluated_depsgraph_get())]

    def soil(x, y):
        p = tree[0].ray_cast(Vector((x, y, here[2] + 3.0)), Vector((0, 0, -1)))[0]
        return p.z if p else float("nan")

    # the coffin came down on the grass and swung through it: none stands under it, nor between it and him
    rings = [[(EYE[0], EYE[1]), (-0.75, 1.15), (0.45, 1.15), (0.60, -0.40), (0.50, -1.45)],
             [(LID[0] + x, LID[1] + y) for x, y in ((-0.42, -1.05), (-0.42, 1.05), (0.42, 1.05), (0.42, -1.05))]]
    trodden = [o for o in bpy.data.objects if (o.name.startswith("sapel_") or o.name.startswith("SAPEL_") and "yaprak" in o.name)
               and any(inside(back @ Vector((*o.location.xy, 0)), ring) for ring in rings)]
    print("YOLDA ezilen ot", len(trodden), flush=True)
    for o in trodden:
        bpy.data.objects.remove(o)

    lid = flat @ Vector((*LID[:2], 0))
    bed = otur.Ground(("SAPEL_toprak", "ZEMIN_orman"), np.array((here[:2], lid.xy)), 2.5)
    place = come_down("LAL_yol_tabut", "SAPEL_tabut_7", HEAVY[0], here[:2], toes, bed)
    come_down("LAL_yol_kapak", "SAPEL_kapak_7", HEAVY[1], lid.xy, toes + math.radians(LID[2]), bed)
    half = seat.bottom()  # the coffin of the path came without its bottom
    n = len(half)
    boards = gown.quad_mesh("LAL_yol_dip", np.array([(x, y, seat.BOARDS - 0.004) for x, y in half]), np.array([(i, n - 1 - i, n - 2 - i, i + 1) for i in range(n // 2 - 1)]))
    boards.matrix_world = place
    boards.data.materials.append(bpy.data.objects["LAL_yol_tabut"].data.materials[0])

    g, col = dusus.tools(), sc.collection
    ring = dusus.outline(bpy.data.objects["LAL_yol_tabut"], back)
    dusus.press(ground, ring, flat, g["drift"])
    bpy.context.view_layer.update()
    tree[0] = BVHTree.FromObject(ground, bpy.context.evaluated_depsgraph_get())
    dusus.spill(g, col, ring, flat, soil, place.translation.z)
    dusus.slack(g, col, flat, soil)
    dusus.thrown(col, ring, flat, soil)

    with bpy.data.libraries.load(str(Path(her).resolve())) as (_, into):
        into.collections = ["LAL_tabutta"]
    col.children.link(into.collections[0])
    for o in into.collections[0].objects:
        if o.parent is None:
            o.matrix_basis = place @ o.matrix_basis

    eye, aim = flat @ Vector(EYE), place @ Vector(AIM)
    eye.z = place.translation.z + EYE[2]
    cam = bpy.data.objects.new("KAM_sapel_lal", bpy.data.cameras.new("KAM_sapel_lal"))
    col.objects.link(cam)
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = LENS, 0.05, 400.0
    cam.location, cam.rotation_euler = eye, (aim - eye).to_track_quat("-Z", "Y").to_euler()
    cam["gizle"], cam["sonuk"] = bpy.data.objects["KAM_sapel_son"].get("gizle", ["YERALTI"]), True  # as before the last stone, but for the coffins behind him
    cam["konan"] = json.dumps([*(place @ Vector((*LAMP, 0))).xy])
    bpy.context.view_layer.update()
    lal.mood(cam)
    bakis.draw(folder, [("KAM_sapel_lal", "yolda")], percent, samples, part)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "beden":
        seated(*a[1:3])
    else:
        path(*a[1:3], int(a[3]) if len(a) > 3 else 100, int(a[4]) if len(a) > 4 else 24, [float(v) for v in a[5].split(",")] if len(a) > 5 else None)
