"""kesek.py -- <parca2.blend's folder> <disp.png>: clods of dug clay as a spade leaves them: broken along a few planes, crumbling at the edges, their skin the scanned dry earth's; run on parca2.blend, writes kesek.blend."""
import bpy, sys
import numpy as np
from mathutils import noise, Vector
kok, disp = sys.argv[sys.argv.index("--") + 1:]
im = bpy.data.images.load(disp); im.colorspace_settings.name = "Non-Color"; w, h = im.size; H = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(H); H = H.reshape(h, w, 4)[..., 0]; lo, hi = np.percentile(H, [2, 98]); H = np.clip((H - lo) / (hi - lo), 0, 1)
say = lambda u, v: H[(v % 1 * h).astype(int) % h, (u % 1 * w).astype(int) % w]
for k in (0, 2, 4):
    es = bpy.data.objects[f"kesek_{k}"]; boy = np.array(es.dimensions); mat = es.data.materials[0]; co = np.array([v.co for v in es.data.vertices]); orta = (co.max(0) + co.min(0)) / 2; yari = (co.max(0) - co.min(0)) / 2
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1); o = bpy.context.object; me = o.data; n = len(me.vertices); d = np.empty((n, 3), np.float32); me.vertices.foreach_get("co", d.ravel()); d = d.astype(np.float64) / np.linalg.norm(d, axis=1)[:, None]
    r = np.random.default_rng(11 + k); m = r.normal(size=(17, 3)); m /= np.linalg.norm(m, axis=1)[:, None]; c = r.uniform(0.62, 1.0, 17)
    with np.errstate(divide="ignore", invalid="ignore"): q = np.where(d @ m.T > 0.05, c / (d @ m.T), 9)
    s = 26; R = -np.log(np.exp(-s * np.minimum(q, 3)).sum(1)) / s; R = np.minimum(R, 1.25)      # broken planes, their edges a little crumbled
    P = d * R[:, None]; kaba = np.array([noise.fractal(Vector(x * 2.3 + k * 7), 0.9, 2.1, 5) for x in P]); A = np.abs(d) ** 4; A /= A.sum(1)[:, None]; Q = P * 0.22 + k * 0.31; t = say(Q[:, 1], Q[:, 2]) * A[:, 0] + say(Q[:, 0], Q[:, 2]) * A[:, 1] + say(Q[:, 0], Q[:, 1]) * A[:, 2]
    P = d * (R * (1 + 0.10 * kaba) + 0.13 * (t - 0.5))[:, None]; P = (P - (P.max(0) + P.min(0)) / 2) / ((P.max(0) - P.min(0)) / 2) * yari + orta; me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.append(mat); me.update(); o.matrix_world = es.matrix_world; o.name = f"yeni_{k}"; o.data.name = f"yeni_{k}"
bpy.data.libraries.write(kok + "/kesek.blend", {bpy.data.objects[f"yeni_{k}"] for k in (0, 2, 4)}, path_remap="ABSOLUTE", fake_user=True); print("KESEK bitti", flush=True)
