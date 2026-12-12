"""Headless smoke test for Claude's critical scenes: blender -b --factory-startup --python dene.py

Builds each scene onto a small stand-in (a stair of boxes and a floor) and checks that it made
real geometry with its attributes and material. It does not judge the look: that is done from
the frame's camera."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne import beden_izi, cigerin_yolu, kursu, sac, suruklenme  # noqa: E402

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
scene = bpy.context.scene
targets = []
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
targets.append(bpy.context.object)
for k in range(8):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.0 + 0.24 * k, 0.2 + 0.19 * k))
    tread = bpy.context.object
    tread.scale = (0.5, 0.12, 0.03)
    targets.append(tread)

made = suruklenme.build(None, seed=2, path=[(0, 3.0, 2.0), (0, 1.0, 0.2), (-0.8, -1.5, 0.0)],
                        targets=targets, marks=[(0.7, 1, "el"), (0.8, -1, "tirnak"), (0.9, 1, "uzun")])
bad = 0
for obj in made:
    images = [n.image for n in obj.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"]
    ok = len(obj.data.polygons) > 30 and obj.data.uv_layers and images and all(i.packed_file for i in images)
    ok = ok and obj.get("claude_scene") == suruklenme.TAG
    print(obj.name, len(obj.data.polygons), "OK" if ok else "BAD")
    bad += 0 if ok else 1
print("suruklenme bad:", bad)

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
quilt, foot = kursu.build(None, seed=2, top_centre=(0, 0, 0.535), floor_z=0.0, frames=30)
checks = {
    "quilt mesh": len(quilt.data.polygons) > 5000 and all(a in quilt.data.attributes for a in ("dikis", "camur", "islak", "astar")),
    "quilt drapes below the table top": min(v.co.z for v in quilt.data.vertices) < 0.15,
    "quilt material": bool(quilt.data.materials),
    "foot mesh": len(foot.data.polygons) > 1000 and all(a in foot.data.attributes for a in ("morluk", "burkulma")),
    "foot on the floor": -0.01 < min((foot.matrix_world @ v.co).z
                                     for v in foot.data.vertices) < 0.06,
    "stand-ins removed": not [o for o in bpy.data.objects if o.name.startswith("_")],
    "tags": quilt.get("claude_scene") == foot.get("claude_scene") == kursu.TAG,
}
for name, ok in checks.items():
    print("kursu", name, "OK" if ok else "BAD")
    bad += 0 if ok else 1

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.25, 1.5))
wall = bpy.context.object
wall.scale = (8, 0.5, 3)
crust, body = beden_izi.build(None, seed=2, feet=(0, 0, 0), normal=(0, -1, 0), targets=[wall])
marks = ("islak", "kaplama", "kenar", "yigin", "golge", "ince", "beden")
out = [(crust.matrix_world @ v.co).y for v in crust.data.vertices]
figure = [body.matrix_world @ v.co for v in body.data.vertices]
checks = {
    "crust mesh": len(crust.data.polygons) > 20000,
    "body mesh": len(body.data.polygons) > 10000,
    "attributes": all(a in o.data.attributes for a in marks for o in (crust, body)),
    "crust stands on the wall": min(out) > -0.55 and max(out) < 0.0,
    "an adult, reaching into the room": max(v.z for v in figure) > 1.6 and min(v.y for v in figure) < -0.45,
    "the mouth is dark": max(d.value for d in body.data.attributes["golge"].data) > 0.8,
    "material": all(o.data.materials for o in (crust, body)),
    "tag": all(o.get("claude_scene") == beden_izi.TAG for o in (crust, body)),
}
for name, ok in checks.items():
    print("beden_izi", name, "OK" if ok else "BAD")
    bad += 0 if ok else 1

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
stand_ins = []
for location, size in (((2.0, 0.0, -0.05), (6.0, 4.0, 0.1)), ((-0.2, 0.0, 0.375), (0.4, 0.8, 0.75)),
                       ((-0.2, 0.0, 1.4), (0.066, 0.64, 1.144)), ((-0.2, 0.0, 0.7875), (0.15, 0.65, 0.075))):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    bpy.context.object.scale = size
    stand_ins.append(bpy.context.object)
floor, wall, boards, sill = stand_ins
made = cigerin_yolu.build(None, seed=5, start=(2.6, 0.15), end=(0.0, 0.0), floor=[floor], wall=[wall],
                          boards=[boards], sill=[sill], wall_x=0.0, sill_top=0.825, sill_x=-0.2)
trail, smear, gouges, stain, liver, flies = made


def span(obj, axis):
    values = [v.co[axis] for v in obj.data.vertices]
    return min(values), max(values)


sheets = (trail, smear, gouges, stain)
checks = {
    "six pieces": all(o.data.materials and o.get("claude_scene") == cigerin_yolu.TAG for o in made),
    "scan sheets": all(len(o.data.polygons) > 300 and o.data.uv_layers for o in sheets),
    "images packed": all(n.image.packed_file for o in sheets for n in o.data.materials[0].node_tree.nodes
                         if n.type == "TEX_IMAGE"),
    "trail from the bed to the wall": span(trail, 0)[0] < 0.03 and span(trail, 0)[1] > 2.6,
    "trail lies on the floor": span(trail, 2)[0] > -0.001 and span(trail, 2)[1] < 0.005,
    "wall from the floor to the ledge": span(smear, 2)[0] < 0.03 and span(smear, 2)[1] > 0.745,
    "gouges on the boards": span(gouges, 0)[0] > -0.17 and span(gouges, 0)[1] < -0.16,
    "blood on the ledge": span(stain, 2)[0] > 0.75 and span(stain, 2)[1] < 0.755,
    "liver is an adult's": 0.25 < span(liver, 0)[1] - span(liver, 0)[0] < 0.33,
    "liver lies on the floor": -0.005 < span(liver, 2)[0] < 0.01 and span(liver, 2)[1] < 0.12,
    "flies": len(flies.data.polygons) // 6024 >= 20,
}
for name, ok in checks.items():
    print("cigerin_yolu", name, "OK" if ok else "BAD")
    bad += 0 if ok else 1

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
stand_ins = []
for location, size in (((0.0, 2.0, -0.05), (8.0, 8.0, 0.1)), ((0.0, 0.35, 0.2), (6.0, 0.6, 0.4)),
                       ((0.0, 0.0, 0.385), (6.0, 0.16, 0.77))):  # the floor, the sedir, the wall under the window
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    bpy.context.object.scale = size
    stand_ins.append(bpy.context.object)
(hair,) = sac.build(None, seed=3, window=(-0.2, 0.2, 0.77, 1.57), wall=(-0.08, 0.08), targets=stand_ins,
                    gaps=((0.5, 0.8, 1.15, 1.15),), goal=(-1.2, 2.1), hanks=40, through=5)
sedir = [v.co for v in hair.data.vertices if 0.15 < v.co.y < 0.6 and abs(v.co.x) < 2.9]
checks = {
    "strands": len(hair.data.polygons) > 50000 and "kenar" in hair.data.attributes,
    "hangs from above the window": span(hair, 2)[1] > 1.65,
    "creeps across the floor": span(hair, 1)[1] > 1.0 and span(hair, 2)[0] < 0.03,
    "lies on the sedir": sum(p.z < 0.395 for p in sedir) < 0.02 * len(sedir),
    "photograph packed": all(n.image.packed_file for n in hair.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"),
    "tag": hair.get("claude_scene") == sac.TAG,
}
for name, ok in checks.items():
    print("sac", name, "OK" if ok else "BAD")
    bad += 0 if ok else 1
print("bad:", bad)
sys.exit(1 if bad else 0)
