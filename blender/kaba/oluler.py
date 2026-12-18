"""D2: the dead along the old road (docs/ODALAR.md), run after orman.py and yol.py in the same namespace.

User choice 2026-12-18: one silhouette at the end of the road at first, more of them the further the visitor
walks, one beside every trunk at the end. Each of them carries what the game needs to make them live:
  belirme    the metres of road the visitor has walked when this one is first there (never while looked at)
  duraklar   the places it stands at next, trunk by trunk nearer to the visitor, whenever nobody looks
  OLU_soluk  the action it stands in, OLU_donus the one it answers with when the lantern finds it
"""
import json
import math
import os
import random
import subprocess
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

LIBRARY = Path(KABA_KOK).parents[1] / "var/kaba/oluler.blend"
KINDS = ("bagli", "dusmus", "sacli", "yasli", "kuru", "kuru_kadin")
LONE = 44.0     # where on the road the first one stands
THRONG = 104.0  # from here on nobody's trunk is free
WIDE = 17.0


def load_dead():
    """The six figures, made once by sahne/orman_oluleri.py in a Blender of its own."""
    files = [LIBRARY.with_name(f"olu_{k}.blend") for k in KINDS]
    made = [subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "3", "-P",
                              str(Path(KABA_KOK).parent / "sahne/orman_oluleri.py"), "--", str(f), k], env=os.environ)
            for k, f in zip(KINDS, files) if not f.exists()]
    if any([m.wait() for m in made]):
        raise RuntimeError("the figures were not made")
    for o in [o for o in bpy.data.objects if o.name.startswith(("OLU_", "ISKELET_"))]:
        bpy.data.objects.remove(o)
    for a in [a for a in bpy.data.actions if a.name.startswith("OLU_")]:
        bpy.data.actions.remove(a)
    for f in files:
        with bpy.data.libraries.load(str(f)) as (src, dst):
            dst.objects = list(src.objects)
            dst.actions = list(src.actions)
            dst.meshes = [m for m in src.meshes if m.endswith("_uzak")]
    return {k: (bpy.data.objects[f"OLU_{k}"], bpy.data.objects[f"ISKELET_{k}"], bpy.data.meshes[f"OLU_{k}_uzak"]) for k in KINDS}


def stand(col, kit, kind, at, look, rnd, near, answering=False, far=True):
    """One of them at (x, y), facing along look. near: it breathes, a body of its own.
    Otherwise it is a still copy that shares its mesh: whole, or the light one far in the wood."""
    body, rig, still = kit[kind]
    n = len(col.objects)
    if near:
        ob, root = body.copy(), rig.copy()
        ob.parent, ob.modifiers["Iskelet"].object = root, root
        root.animation_data_clear()
        strip = root.animation_data_create().nla_tracks.new().strips
        if answering:
            strip.new("donus", -130, bpy.data.actions[f"OLU_donus_{kind}"]).extrapolation = "HOLD"
        else:
            strip.new("soluk", -rnd.randrange(336), bpy.data.actions[f"OLU_soluk_{kind}"]).repeat = 40
        col.objects.link(ob)
        ob.name = f"OLU_yol_{n:02d}_beden"
    else:
        root = bpy.data.objects.new("OLU", still if far else body.data)
    root.name = f"OLU_yol_{n:02d}_{kind}"
    col.objects.link(root)
    s = rnd.uniform(0.91, 1.08)
    root.scale = (s, s, s)
    root.location = (*at, soil(*at) - 0.02)
    root.rotation_euler = (rnd.gauss(0, 0.03), rnd.gauss(0, 0.035), math.atan2(look.x, -look.y))
    root["kind"] = kind
    return root


def view(name, eye, to, lens, lantern=None, focus=None, stop=2.0):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.data.collections["ISIK_KAMERA"].objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.clip_end = lens, 1500
    cam.data.dof.use_dof = focus is not None
    if focus:
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = focus, stop
    if lantern:
        cam["fener"] = lantern


def build_dead():
    col = bpy.data.collections["D2_olular"]
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    kit, curve = load_dead(), road_curve()
    rnd = random.Random(f"{SEED}-oluler")

    def on_road(s):
        return curve[min(round(s / STEP), len(curve) - 1)]

    trunks = []
    for t in bpy.data.collections["ORMAN"].objects:
        p = Vector(t.location[:2])
        c, d, s = min(curve[::4], key=lambda q: (q[0] - p).length_squared)
        if 1.5 < (p - c).length < WIDE and LONE - 8 < s < 128:
            spot = p + (c - p).normalized() * rnd.uniform(0.55, 0.85) - d * rnd.uniform(-0.2, 0.35)
            trunks.append((s, (p - c).length, spot, d))
    edge = ((97.0, 2.3, "dusmus", False), (99.5, -2.2, "kuru", False), (101.5, 2.5, "sacli", True))
    beside = [on_road(s)[0] + Vector((-on_road(s)[1].y, on_road(s)[1].x)) * side for s, side, _, _ in edge]
    trunks = [t for t in trunks if min((t[2] - q).length for q in beside) > 3.2]  # nobody crowds those three
    trunks.sort(key=lambda t: t[0])

    c, d, _ = on_road(LONE)
    stand(col, kit, "sacli", c, d, rnd, True)["belirme"] = 0.0
    total = 1
    for k, (s, off, spot, d) in enumerate(trunks):
        if rnd.random() > 0.25 + 0.8 * smooth(LONE - 5, THRONG, s):
            continue
        look = Vector((d.x, d.y))
        look.rotate(Matrix.Rotation(rnd.uniform(-0.4, 0.4), 2))
        root = stand(col, kit, KINDS[(k * 5 + rnd.randrange(2)) % 6], spot, look, rnd, False, far=off > 7)
        root["belirme"] = round(max(22.0, s - rnd.uniform(26, 42)), 1)  # at first only the lone one
        path = [t[2] for t in reversed(trunks) if t[0] < s - 1.0][:6]
        root["duraklar"] = json.dumps([[round(q.x, 2), round(q.y, 2)] for q in path])
        total += 1
        for _ in range(3):  # towards the end they stand in huddles, shoulder to shoulder, all looking the same way
            if rnd.random() < 0.75 * smooth(52, THRONG, s):
                a, r = rnd.uniform(0, 6.283), rnd.uniform(0.75, 2.6)
                q = spot + Vector((math.cos(a), math.sin(a))) * r
                if min((c[0] - q).length for c in curve[::4]) > 2.0 and min((q - b).length for b in beside) > 2.4:
                    more = stand(col, kit, rnd.choice(KINDS), q, look, rnd, False)
                    more["belirme"] = round(root["belirme"] + rnd.uniform(0, 9), 1)
                    total += 1
    # Three that stand at the very edge of the road, where the visitor has to pass between them.
    for s, side, kind, answering in edge:
        c, d, _ = on_road(s)
        root = stand(col, kit, kind, c + Vector((-d.y, d.x)) * side, d, rnd, True, answering)
        root["belirme"], root["yakin_gecis"] = s - 18, True
        total += 1
    for name, s, ahead in (("KAM_yol_orta", 66.0, 18.0), ("KAM_yol_son", 89.0, 14.0)):
        a, b = on_road(s)[0], on_road(s + ahead)[0]
        view(name, (*a, soil(*a) + 1.62), (*b, soil(*b) + 1.5), 24)
    c, d, _ = on_road(93.4)
    side = Vector((-d.y, d.x))
    eye, man = c + side * 0.9, beside[0]
    lamp = man - d * 0.75 - side * 1.45  # held out and high: it rakes down across the back and leaves no pool in the grass
    view("KAM_olu_fener", (*eye, soil(*eye) + 1.45), (*(man + d * 2.0 - side * 0.72), soil(*man) + 1.30), 42,
         [*lamp, soil(*lamp) + 2.05, 1.15], (man - eye).length, 1.6)
    rim = bpy.data.objects.get("AY_kenar")
    if rim is None:
        rim = bpy.data.objects.new("AY_kenar", bpy.data.lights.new("AY_kenar", "AREA"))
        bpy.data.collections["ISIK_KAMERA"].objects.link(rim)
    rim.data.energy, rim.data.color, rim.data.size, rim.hide_render = 160, (0.55, 0.70, 1.0), 1.6, True
    far = man + d * 4.5 + side * 1.2
    rim.location = (*far, soil(*far) + 4.6)
    rim.rotation_euler = (Vector((*man, soil(*man) + 1.2)) - rim.location).to_track_quat("-Z", "Y").to_euler()
    print("OLU yol:", total, "kisi,", len(trunks), "govde")
