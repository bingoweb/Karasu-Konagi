"""The people whose shadows stand in the empty shoes (docs/KAYNAKLAR.md, "Ölülerin ayakkabıları").

Five real scans of clothed people and museum figures. Only their shadow is ever drawn, so they keep neither colour nor
fine relief: metres, standing on z 0, facing -y, the museum's plinth cut away. Written as golgeler.blend, one mesh each.

    blender -b --factory-startup -P blender/kaba/golge_yap.py -- <kaynak> [picture.png]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:]
KAYNAK = Path(ARGS[0])
FACES = 24000
# name: folder, turn about z that makes them face -y (degrees), height in metres, part of the height that is plinth
PEOPLE = {
    "yazmali": ("insan_banjara_malopolska", -90, 1.58, 0.0),
    "ittiri": ("insan_ittiri_langella", -90, 1.60, 0.0),
    "kasketli": ("insan_sapkali_overseerthuror", 90, 1.72, 0.0),
    "paltolu": ("insan_kislik_peel3d", 90, 1.76, 0.0),
    "fesli": ("insan_fesli_iedu360", 90, 1.74, 0.055),
}


def person(name, folder, turn, tall, plinth):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(KAYNAK / "models" / folder / "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    bm = bmesh.new()
    for o in new:
        if o.type == "MESH":
            part = bmesh.new()
            part.from_mesh(o.data)
            part.transform(o.matrix_world)
            me = bpy.data.meshes.new("parca")
            part.to_mesh(me)
            bm.from_mesh(me)
            part.free()
    for o in new:
        bpy.data.objects.remove(o)
    co = np.array([v.co for v in bm.verts])
    lo, hi = co.min(0), co.max(0)
    print("KISI", name, "köşe", len(co), "boyut", (hi - lo).round(3), flush=True)
    cut = lo[2] + plinth * (hi[2] - lo[2])
    if plinth:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut], context="VERTS")
    size = tall / (hi[2] - cut)
    co = np.array([v.co for v in bm.verts])
    mid = (co[:, :2].min(0) + co[:, :2].max(0)) / 2
    bm.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation((-mid[0], -mid[1], -cut)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    me = bpy.data.meshes.new(f"golge_{name}")
    bm.to_mesh(me)
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    if len(me.polygons) > FACES:
        d = ob.modifiers.new("seyrelt", "DECIMATE")
        d.ratio = FACES / len(me.polygons)
        dg = bpy.context.evaluated_depsgraph_get()
        thin = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        ob.data = thin
        bpy.data.meshes.remove(me)
        thin.name = f"golge_{name}"
    ob.data.materials.clear()
    while ob.data.uv_layers:
        ob.data.uv_layers.remove(ob.data.uv_layers[0])
    print("   yüz", len(ob.data.polygons), "boyut", tuple(round(v, 2) for v in ob.dimensions), flush=True)
    return ob


def picture(people, out):
    """Everybody from the front and from the side, to see that they stand and which way they look."""
    sc = bpy.context.scene
    for k, ob in enumerate(people):
        twin = bpy.data.objects.new(ob.name + "_yan", ob.data)
        sc.collection.objects.link(twin)
        ob.location.x = k * 1.1
        twin.location.x, twin.rotation_euler.z = (k + len(people)) * 1.1, math.radians(90)
    n = 2 * len(people)
    cam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", n * 1.1
    cam.location, cam.rotation_euler = ((n - 1) * 0.55, -10, 0.92), (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1500, 300
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    people = [person(name, *what) for name, what in PEOPLE.items()]
    out = KAYNAK / "models/golgeler"
    out.mkdir(exist_ok=True)
    bpy.data.libraries.write(str(out / "golgeler.blend"), set(people), compress=True)
    if len(ARGS) > 1:
        picture(people, ARGS[1])


main()
