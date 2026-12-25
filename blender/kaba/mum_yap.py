"""The wax of the candles from one real scan (docs/KAYNAKLAR.md, "Candle scan"): its side unrolled into a texture that
closes on itself, and its burnt tops as stubs of several heights.

    blender -b --factory-startup -P blender/kaba/mum_yap.py -- <candle_scan.glb> <kaynak>
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC, OUT = (Path(p) for p in sys.argv[sys.argv.index("--") + 1:][:2])
WIDE, HIGH = 2048, 512  # once round the candle, and the pale upper part of its side
RADIUS = 0.021  # metres: a thick household candle


def pixels(image):
    a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)[:, :, :3]


def save(a, path, colour):
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        a = np.repeat(a[:, :, None], 3, 2)
    im = bpy.data.images.new(path.stem, a.shape[1], a.shape[0], alpha=False)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    im.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2])]).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(path), "PNG" if path.suffix == ".png" else "JPEG"
    im.save()


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
scan = next(o for o in bpy.data.objects if o.type == "MESH")
me = scan.data
me.transform(scan.matrix_world)
scan.parent, scan.matrix_world = None, __import__("mathutils").Matrix()
co = np.empty((len(me.vertices), 3))
me.vertices.foreach_get("co", co.ravel())
long = int(np.argmax(np.ptp(co, axis=0)))
assert long == 2, "the candle does not stand"
mid = (np.percentile(co, 2, axis=0) + np.percentile(co, 98, axis=0)) / 2
side = np.hypot(co[:, 0] - mid[0], co[:, 1] - mid[1])
scale = RADIUS / np.percentile(side, 70)
co = (co - [mid[0], mid[1], co[:, 2].min()]) * scale
me.vertices.foreach_set("co", co.ravel())
me.update()
tall = co[:, 2].max()
print("MUM", "boy", round(tall, 4), "doku", [(i.name, tuple(i.size)) for i in bpy.data.images], flush=True)

# --- the side, unrolled
me.calc_loop_triangles()
tri = np.empty((len(me.loop_triangles), 3), int)
me.loop_triangles.foreach_get("vertices", tri.ravel())
own = np.empty((len(me.loop_triangles), 3), int)
me.loop_triangles.foreach_get("loops", own.ravel())
uv = np.empty((len(me.loops), 2))
me.uv_layers[0].data.foreach_get("uv", uv.ravel())
tree = BVHTree.FromPolygons([Vector(p) for p in co], tri.tolist())
lo, hi = tall * 0.56, tall * 0.80
at, hit, face = np.zeros((HIGH, WIDE, 3)), np.zeros((HIGH, WIDE)), np.full((HIGH, WIDE), -1)
for j in range(HIGH):
    z = lo + (hi - lo) * (j + 0.5) / HIGH
    for i in range(WIDE):
        a = 6.283185 * (i + 0.5) / WIDE
        d = Vector((np.cos(a), np.sin(a), 0))
        p, _, f, _ = tree.ray_cast(Vector((0, 0, z)) + d * 0.2, -d)
        if f is not None:
            at[j, i], face[j, i], hit[j, i] = p, f, np.hypot(p.x, p.y)
t = np.maximum(face, 0)
A, B, C = (co[tri[t][..., k]] for k in range(3))
u_, v_, w_ = B - A, C - A, at - A
d00, d01, d11, d20, d21 = (np.einsum("...i,...i", p, q) for p, q in ((u_, u_), (u_, v_), (v_, v_), (w_, u_), (w_, v_)))
den = np.where(abs(d00 * d11 - d01 * d01) < 1e-30, 1e-30, d00 * d11 - d01 * d01)
b, c = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
U = uv[own[t][..., 0]] * (1 - b - c)[..., None] + uv[own[t][..., 1]] * b[..., None] + uv[own[t][..., 2]] * c[..., None]
out = OUT / "materials/candle_scan"
out.mkdir(parents=True, exist_ok=True)


def blur(f, r):
    """Round the candle without a seam, mirrored above and below."""
    for axis in (0, 1):
        n = f.shape[axis]
        pad = np.take(f, np.arange(-r, n + r) % n, axis) if axis else np.concatenate([f[r:0:-1], f, f[-2:-r - 2:-1]], 0)
        c = np.cumsum(np.concatenate([np.zeros_like(np.take(pad, [0], axis)), pad], axis), axis)
        f = (np.take(c, np.arange(2 * r + 1, c.shape[axis]), axis) - np.take(c, np.arange(0, c.shape[axis] - 2 * r - 1), axis)) / (2 * r + 1)
    return f


colour = next(im for im in bpy.data.images if im.colorspace_settings.name == "sRGB" and im.size[0] > 64)
src = pixels(colour)
h, w = src.shape[:2]
got = src[np.clip(U[..., 1] * h, 0, h - 1).astype(int), np.clip(U[..., 0] * w, 0, w - 1).astype(int)].astype(float)
# the daylight of the photograph and the yellowing lower down go, the wax with its specks and runs stays
wide = blur(blur(got, 120), 120)
wax = np.percentile(wide.reshape(-1, 3), 80, axis=0)
skin = got * (wax / wide) ** 0.85
rel = hit - blur(blur(hit, 26), 26)
rel = np.tanh(rel / 0.00025) * 0.5 + 0.5  # a quarter of a millimetre up and down; the big run of the scan stays with the stubs
dirt = np.clip((skin.mean(2) / skin.mean() - 0.75) / 0.35, 0, 1)
two = lambda f: np.concatenate([f, f[::-1]], 0)  # up and back again, so it closes
gx = np.gradient(two(rel) * 0.0005, 6.283185 * RADIUS / WIDE, axis=1)
gy = np.gradient(two(rel) * 0.0005, (hi - lo) / HIGH, axis=0)
n = np.dstack([-gx, -gy, np.ones_like(gx)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
save(two(skin), out / "candle_scan_diff_2k.jpg", True)
save(two(0.62 - 0.30 * dirt), out / "candle_scan_rough_2k.jpg", False)
save(n * 0.5 + 0.5, out / "candle_scan_nor_gl_2k.jpg", False)
save(two(rel), out / "candle_scan_disp_2k.png", False)
print("MUM renk", wax.round(3), "kuşak", round(hi - lo, 4), "çevre", round(6.283185 * RADIUS, 4), flush=True)

# --- the burnt tops, as they stand at five heights
colour.scale(4096, 4096)
colour.filepath_raw, colour.file_format = str(out / "candle_scan_atlas_4k.jpg"), "JPEG"
colour.save()
keep = []
for k, left in enumerate((0.020, 0.027, 0.035, 0.045, 0.058)):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, tall - left), plane_no=(0, 0, -1), clear_outer=True)
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, left - tall))
    new = bpy.data.meshes.new(f"mum_kutuk_{k}")
    bm.to_mesh(new)
    bm.free()
    new.shade_smooth()
    new.materials.clear()
    foot = [v.co for v in new.vertices if v.co.z < 0.001]
    floor = min((v.co.z for v in new.vertices if v.co.x ** 2 + v.co.y ** 2 < 0.004 ** 2), default=0)
    new["dip"], new["boy"] = floor, left  # where the cup ends, for the wick
    print("MUM kütük", k, len(new.vertices), "dip", round(floor, 4), "taban", round(max(p.xy.length for p in foot), 4), flush=True)
    ob = bpy.data.objects.new(new.name, new)
    keep.append(ob)
bpy.data.libraries.write(str(OUT / "models/candle_scan/kutukler.blend"), set(keep), fake_user=True, compress=True)
