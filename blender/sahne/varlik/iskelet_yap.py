"""Makes iskelet.npz, the real human skeleton that lies under the skin of the wasted dead (kemik.py).

Source: "Skeleton - Realistic" of Blender Studio's Human Base Meshes 1.4.1 (CC0). Run once:
    blender -b human_base_meshes_bundle.blend --disable-autoexec -P iskelet_yap.py
co: metres, x the body's left, -y its front, z up; tris; part: per vertex, an index into parts.
"""
from pathlib import Path

import bpy
import numpy as np

PARTS = {"upperarm": ("humerus",), "lowerarm": ("radius", "ulna"), "clavicle": ("clavicle", "scapula"), "thigh": ("femur",),
         "calf": ("tibia", "tibula", "fibula", "patella"), "trunk": ()}
SKIP = ("hand", "foot", "distal", "proximal", "middle", "metacarpal", "metatarsal", "skull", "jaw", "toe", "teeth", "phalan", "intermediate", "hyoid")

objs = [o for o in bpy.data.collections["Skeleton - Realistic"].all_objects if o.type == "MESH"]
names = [f"{p}_{s}" for p in PARTS if p != "trunk" for s in "lr"] + ["trunk"]
co, tris, part, count, used = [], [], [], 0, {}
view = bpy.context.view_layer
for o in objs:
    if o.name not in view.objects:
        bpy.context.scene.collection.objects.link(o)
    o.hide_viewport = False
    o.hide_set(False)
    for m in o.modifiers:
        if m.type == "SUBSURF":
            m.levels = 1
dg = bpy.context.evaluated_depsgraph_get()
for o in objs:
    low = o.name.lower()
    if any(s in low for s in SKIP):
        continue
    kind = next((p for p, keys in PARTS.items() if any(k in low for k in keys)), "trunk")
    if kind != "trunk":
        kind += "_l" if o.name.endswith(".L") else "_r"
    used.setdefault(kind, []).append(o.name.split(".", 1)[1])
    ev = o.evaluated_get(dg)
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    v = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", v)
    m = np.array(o.matrix_world)
    v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    t = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", t)
    co.append(v)
    tris.append(t.reshape(-1, 3) + count)
    part.append(np.full(len(v), names.index(kind), np.uint8))
    count += len(v)
    ev.to_mesh_clear()
co = np.concatenate(co)
part = np.concatenate(part)
co[:, 0] -= co[part == names.index("trunk"), 0].mean()
if co[part == names.index("upperarm_l"), 0].mean() < 0:
    raise ValueError("left and right are swapped")
np.savez_compressed(Path(__file__).resolve().parent / "iskelet.npz", co=co.astype(np.float32), tris=np.concatenate(tris).astype(np.int32), part=part, parts=np.array(names))
for k, v in used.items():
    print("ISK", k, v)
print("ISK toplam", count, co.min(axis=0), co.max(axis=0))
