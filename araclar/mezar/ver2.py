"""ver2.py, run in the built scene: what ver.py leaves out."""
import bpy, sys, math
import numpy as np
out = sys.argv[sys.argv.index("--") + 1]
for ad in ("DUVAR_dogu", "EV_kose_taslari", "KULE_kose_taslari", "EV_kesme_taslar", "ZEMIN_orman"):
    o = bpy.data.objects[ad]; me = o.data; n = len(me.vertices); p = np.empty((n, 3), np.float32); q = np.empty((n, 3), np.float32); me.vertices.foreach_get("co", p.ravel()); me.vertices.foreach_get("normal", q.ravel()); me.calc_loop_triangles()
    t = np.empty((len(me.loop_triangles), 3), np.int32); me.loop_triangles.foreach_get("vertices", t.ravel()); m = np.array(o.matrix_world); np.savez(f"{out}/w_{ad}.npz", p=(p @ m[:3, :3].T + m[:3, 3]).astype(np.float32), n=(q @ m[:3, :3].T).astype(np.float32), t=t); print("VER2", ad, n, len(t), (p @ m[:3, :3].T + m[:3, 3]).min(0).round(2), (p @ m[:3, :3].T + m[:3, 3]).max(0).round(2), [x.name for x in me.materials], flush=True)
