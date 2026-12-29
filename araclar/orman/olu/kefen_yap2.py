"""kefen_yap.py -- <in.glb> <out.blend> <name> <height m> <preview.png>: a generated standing figure as one object: upright, front to -y, its hem on the ground, so tall."""
import bpy, sys, numpy as np, math
from mathutils import Matrix, Vector
src, out, name, tall, pre, turn = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene; ms = [o for o in sc.objects if o.type == "MESH"]
for o in ms:
    m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix.Identity(4)
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
o = bpy.context.view_layer.objects.active; o.name = name; me = o.data
co = np.zeros(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
print("KEFEN once", len(me.vertices), len(me.polygons), co.min(0).round(3), co.max(0).round(3), [m.name for m in me.materials])
q = int(turn) % 4
for _ in range(q): co = np.stack([-co[:, 1], co[:, 0], co[:, 2]], -1)  # quarter turns until its front looks to -y
k = float(tall) / (co[:, 2].max() - np.percentile(co[:, 2], 0.2)); co *= k; co[:, 2] -= np.percentile(co[:, 2], 0.2)
g = (co[:, 2] < 0.10 * float(tall)); ay = (co[g, :2].min(0) + co[g, :2].max(0)) / 2; co[:, :2] -= ay
me.vertices.foreach_set("co", co.ravel()); me.update()
print("KEFEN", "agirlik ortasi", co[:, :2].mean(0).round(3), "etek", co[g, :2].min(0).round(3), co[g, :2].max(0).round(3), "kutu", co.min(0).round(3), co.max(0).round(3))
for x in list(sc.objects):
    if x is not o: bpy.data.objects.remove(x)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (1, 1, 1, 1); b.inputs[1].default_value = 0.35
s = bpy.data.lights.new("g", "SUN"); s.energy = 2.5; s.angle = 0.2; so = bpy.data.objects.new("g", s); so.rotation_euler = (math.radians(55), 0, math.radians(50)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = float(tall) * 1.08; c = bpy.data.objects.new("c", cam); sc.collection.objects.link(c); sc.camera = c
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 340, 720; r.image_settings.file_format = "PNG"
for i, a in enumerate((0, 90, 180, 270)):
    d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); c.location = d * 6 + Vector((0, 0, float(tall) / 2)); c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); r.filepath = pre.replace(".png", f"_{i}.png"); bpy.ops.render.render(write_still=True)
print("KEFEN bitti")
