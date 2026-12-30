"""yol_duz.py, run in a copy of the scene: makes the pictures' paths whole again."""
import bpy, os, sys
kok, out = sys.argv[sys.argv.index("--") + 1:]
for i in bpy.data.images:
    f = i.filepath
    if i.source == 'FILE' and f:
        yol = os.path.normpath(os.path.join(kok, f[2:])) if f.startswith('//') else bpy.path.abspath(f); var = os.path.exists(yol)
        if not var and i.packed_file is None:
            y2 = os.path.normpath(bpy.path.abspath(f)); yol, var = (y2, True) if os.path.exists(y2) else (yol, False)
        print("RESIM", var, i.packed_file is not None, f[-90:], flush=True)
        if var: i.filepath = yol
for o in bpy.data.objects:
    o.use_fake_user = True
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=False, compress=True)
