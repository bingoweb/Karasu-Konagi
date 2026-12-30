"""exr_oku.py -- <picture> <out.npy> [side]: a height picture kept as EXR, read by Blender, one channel, row 0 lowest."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; i = bpy.data.images.load(a[0]); i.colorspace_settings.name = "Non-Color"; w, h = i.size; p = np.empty(w * h * i.channels, np.float32); i.pixels.foreach_get(p); p = p.reshape(h, w, i.channels)[..., 0]
s = int(a[2]) if len(a) > 2 else w; k = w // s; p = p[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k).mean((1, 3)); np.save(a[1], p); print("EXR", p.shape, float(p.min()), float(p.max()), flush=True)
