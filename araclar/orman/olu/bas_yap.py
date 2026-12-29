"""bas_yap.py -- <in.glb> <out.blend> <name> <head height m, cord to crown> <nx,ny,nz: the body's neck> <quarter turns> <preview.png> [cut below the cord, m]: the wrapped head stands on the body's neck, front to -y, cut a little under its cord."""
import bpy, sys, bmesh, math, numpy as np
from mathutils import Matrix, Vector
src, out, name, tall, boyun, turn, pre, alt = (sys.argv[sys.argv.index("--") + 1:] + ["0.055"])[:8]
N = [float(a) for a in boyun.split(",")]; tall = float(tall); alt = float(alt)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene; ms = [o for o in sc.objects if o.type == "MESH"]
for o in ms:
    m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix.Identity(4)
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
o = bpy.context.view_layer.objects.active; o.name = name; me = o.data; me.name = name
co = np.zeros(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(float)
for _ in range(int(turn) % 4): co = np.stack([-co[:, 1], co[:, 0], co[:, 2]], -1)
H = np.ptp(co[:, 2]); z0 = co[:, 2].min(); print("BAS once", len(co), len(me.polygons), co.min(0).round(3), co.max(0).round(3))
# the narrowest ring in the lower half is where the cord ties
en = []
for z in np.arange(z0 + 0.10 * H, z0 + 0.55 * H, H / 120):
    a = co[np.abs(co[:, 2] - z) < H / 200]
    if len(a) > 40: q = np.percentile(a[:, :2], [3, 97], 0); en.append((float(np.prod(q[1] - q[0])), float(z), q.mean(0)))
b = min(en, key=lambda x: x[0]); zc = b[1]; k = tall / (co[:, 2].max() - zc); print("BAS boyun", round((zc - z0) / H, 3), "olcek", round(k, 4), "orta", b[2].round(3))
co = (co - [b[2][0], b[2][1], zc]) * k + N
me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, N[2] - alt), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(me); bm.free(); me.update()
co = np.zeros(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); print("BAS", len(me.vertices), len(me.polygons), co.min(0).round(3), co.max(0).round(3), [m.name for m in me.materials])
for x in list(sc.objects):
    if x is not o: bpy.data.objects.remove(x)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.35
s = bpy.data.lights.new("g", "SUN"); s.energy = 2.5; s.angle = 0.2; so = bpy.data.objects.new("g", s); so.rotation_euler = (math.radians(55), 0, math.radians(50)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = tall * 1.5; c = bpy.data.objects.new("c", cam); sc.collection.objects.link(c); sc.camera = c
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; r.resolution_x = r.resolution_y = 560; r.image_settings.file_format = "PNG"
M = Vector((N[0], N[1], N[2] + tall * 0.42))
for i, a in enumerate((0, 90, 180, 270)):
    d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); c.location = M + d * 3; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); r.filepath = pre.replace(".png", f"_{i}.png"); bpy.ops.render.render(write_still=True)
print("BAS bitti")
