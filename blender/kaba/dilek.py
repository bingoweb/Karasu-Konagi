"""D2: the wishing tree set over the old road (docs/ODALAR.md), run after oluler.py in the same namespace.

User choice 2026-12-19: a dead tree that closes over the road, so the visitor has to walk under it. It stands
between the lone silhouette and the crowd, on the left; everything that hangs on it is drawn towards the visitor.
"""
import math
import os
import subprocess
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

TREE_AT, TREE_OFF = 60.0, 3.6  # metres along the road, and from its middle to the trunk


def build_wish():
    file = Path(KABA_KOK).parents[1] / "var/kaba/dilek.blend"
    if not file.exists():
        subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "3", "-P",
                        str(Path(KABA_KOK).parent / "sahne/dilek_agaci.py"), "--", str(file)], env=os.environ, check=True)
    old = bpy.data.collections.get("DILEK")
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(old)
    for o in [o for o in bpy.data.objects if o.name.startswith(("D2_dilek", "D2_caput", "D2_dal"))]:
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(str(file)) as (src, dst):
        dst.collections = ["DILEK"]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)

    curve = road_curve()

    def on_road(s):
        return curve[min(round(s / STEP), len(curve) - 1)]

    c, d, _ = on_road(TREE_AT)
    d = d.normalized()
    foot = c + Vector((-d.y, d.x)) * TREE_OFF
    place = Matrix.Translation((*foot, soil(*foot) - 0.22)) @ Matrix.Rotation(math.atan2(d.y, d.x) - math.pi / 2, 4, "Z")
    for o in col.objects:
        o.matrix_world = place @ o.matrix_basis
    back, gone = place.inverted(), 0
    for name in ("ORMAN", "D2_olular"):  # nothing grows through its crown and nobody stands in it
        for o in list(bpy.data.collections[name].objects):
            if o.parent:
                continue
            q = back @ Vector((*o.location[:2], place.translation.z))
            if -3.2 < q.x < 9.2 and -5.8 < q.y < 5.4 or name == "D2_olular" and q.xy.length < 13:  # it stands alone
                for part in (*o.children, o):
                    bpy.data.objects.remove(part)
                gone += 1
    a, b = on_road(TREE_AT - 8.6)[0], on_road(TREE_AT + 3)[0]
    view("KAM_dilek", (*a, soil(*a) + 1.62), (*b, soil(*b) + 2.75), 22)
    cap = min((o for o in col.objects if o.get("asili") == "baslik"), key=lambda o: o.name)
    look = cap.matrix_world @ Vector((0, 0, -1.44))
    a = look.xy - d * 1.25 + Vector((d.y, -d.x)) * 0.10
    eye = Vector((*a, soil(*a) + 1.62))
    lamp = eye + place.to_3x3() @ Vector((-0.80, 0.35, -0.10))  # low and to the side: it also finds the grass behind
    view("KAM_dilek_fener", eye, look + place.to_3x3() @ Vector((0.18, 0, -0.02)), 40, [*lamp, 3.0, 1.0, 0.80, 0.60], (look - eye).length, 3.2)
    print("DILEK yola kondu,", gone, "agac ve olu kaldirildi, baslik", round(look.z - soil(*c), 2), "m yukarida", flush=True)
