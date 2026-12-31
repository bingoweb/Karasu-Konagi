"""The stains ran down the coffin as if cut out of paper: the scan of the leakage and the noise that breaks it were driven to black and white. Here both keep their own halftones. blender -b parca.blend -P leke_yumusat.py -- <out.blend>"""
import bpy, sys
t = bpy.data.materials["SAPEL_tabut"].node_tree.nodes
def sayi(ad, carpan, ek=None):
    n = t[ad]; bos = [i for i in n.inputs if not i.is_linked and hasattr(i, "default_value")]
    print("LEKE", ad, n.operation, [round(i.default_value, 2) for i in bos]); bos[0].default_value = carpan
    if ek is not None: n.inputs[2].default_value = ek
k = [i for i in t["Matematik.032"].inputs]
sayi("Matematik.015", 0.75); sayi("Matematik.032", 2.7, -2.77); sayi("Matematik.033", 3.0)
for o in bpy.data.objects: o.use_fake_user = True
bpy.data.libraries.write(sys.argv[-1], set(bpy.data.objects), path_remap="ABSOLUTE", fake_user=True)
