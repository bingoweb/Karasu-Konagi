"""Builds or renders the rough scene in a Blender of its own, without a window, so a crash never takes the open one.

blender -b <base>.blend -P blender/kaba/cek.py -- kur <out.blend>
blender -b <base>.blend -P blender/kaba/cek.py -- hafif <out.blend>      the house without the road and the clearing, to work on
blender -b <out.blend> -P blender/kaba/cek.py -- arka <out.blend> [duvar]  one step or more into a built scene
blender -b <out.blend> -P blender/kaba/cek.py -- cek <folder> KAM_yol=name [KAM_yol_fener=name ...] [--gizle=COLL,COLL]
    [--olcek=50] [--ornek=8]                                             a quick look: half the size, few samples
"""
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
# How far ahead on the road the pale fog stands and how bright, where 50 m puts it behind the bend.
FOG_GLOW = {"KAM_yol_orta": (40, 1.25), "KAM_dilek": (38, 1.3), "KAM_taban": (30, 1.1)}


def share_textures():
    """Each LOD of a tree is appended with its own copy of the same files; together with 8K maps on twigs they
    filled the graphics memory and took Blender down (2026-12-18). One copy of each file is enough."""
    first, gone = {}, 0
    for im in list(bpy.data.images):
        if im.source != "FILE" or not im.filepath:
            continue
        key = (Path(bpy.path.abspath(im.filepath, library=im.library)).resolve(), im.colorspace_settings.name, im.alpha_mode)
        if key in first:
            im.user_remap(first[key])
            bpy.data.images.remove(im)
            gone += 1
        else:
            first[key] = im
    small = 0
    for im in first.values():
        if max(im.size) > 4096 and "/models/" in Path(bpy.path.abspath(im.filepath)).as_posix():
            im.scale(*(round(s * 4096 / max(im.size)) for s in im.size))  # a branch as thick as a finger
            im.pack()
            small += 1
    print("DOKU ortak:", gone, "kopya silindi,", small, "kucultuldu", flush=True)


STEPS = {"dis": "build", "orman": "build_forest", "yol": "build_road", "oluler": "build_dead", "dilek": "build_wish",
         "taban": "build_floor", "ev": "build_house", "arka": "build_back", "duvar": "build_wall"}


def build(out, steps=tuple(STEPS), **extra):
    """Every file is read, only the named steps are built: later ones use what earlier ones define."""
    g = {"HERE": HERE, "KABA_KOK": str(HERE), "KABA_TEK": False, "__name__": "kaba", **extra}
    for name, call in STEPS.items():
        t = time.time()
        exec(compile((HERE / f"{name}.py").read_text(encoding="utf-8"), name, "exec"), g)
        if name == "dis" and name not in steps:  # the scene is there already: take its materials, make none
            make, g["mat"] = g["mat"], lambda title, *a, **k: bpy.data.materials.get(title) or make(title, *a, **k)
            g["materials"]()
            g["mat"] = make
        if name in steps:
            g[call]()
            print("KUR", name, round(time.time() - t), "s", flush=True)
    if len(steps) > 1:
        share_textures()
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)


def steady(ob):
    """The light's own strength: each view scales it anew, not on top of the view before."""
    return globals().setdefault("OWN", {}).setdefault(ob.name, ob.data.energy)


def cull(cam, far):
    """Only what this camera can meet: the fog closes by a hundred metres, and shadows of things far behind it
    never reach the frame. Without this the card hung on the shadows of 156 M corners under 24 lights."""
    at, ahead = cam.matrix_world.translation, cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    drawn = 0
    dim = 0.45 if cam.name.endswith("_fener") else 1.0  # past the lantern is fog; with the fern added the card ran out of memory
    for name, reach, behind in (("ORMAN", 110.0, 18.0), ("YOL_otlar", 45.0, 5.0), ("YOL_taban", 60.0, 5.0), ("D6_otlar", 60.0, 6.0), ("D6_tuz", 14.0, 2.0)):
        if name not in bpy.data.collections:
            continue
        reach *= dim
        for o in bpy.data.collections[name].objects:
            to = o.location - at  # matrix_world stays at the origin in a collection hidden from the viewport
            flat = Vector((to.x, to.y))
            side = flat.dot(Vector((ahead.x, ahead.y)).normalized())
            seen = flat.length < behind or (flat.length < reach and side > 0.45 * flat.length)
            o.hide_render = not seen or o.get("bolge") in far
            drawn += 0 if o.hide_render or o.type != "MESH" else len(o.data.polygons)
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT" and o.data.type == "POINT" and o.name not in ("FENER_ziyaretci", "SIS_aydinligi"):
            o.hide_render = (o.matrix_world.translation - at).length > 60
    glow, own = bpy.data.objects.get("SIS_aydinligi"), cam.get("sis")
    if own:  # a view with its own pale place in the fog stands by the house, not on the road
        if glow:
            glow.location, glow.data.energy = own[:3], steady(glow) * own[3]
        for o in bpy.data.collections["D2_olular"].objects:
            o.hide_render = True
        print("CEKILDI gorunen", round(drawn / 1e6, 1), "M yuz", flush=True)
        return
    road = globals().setdefault("ROAD_S", [])
    if not road:  # how far along the road this view stands: only those are there whom the visitor has met by then
        g = {"KABA_KOK": str(HERE), "KABA_TEK": False, "__name__": "kaba"}
        for f in ("dis", "orman", "yol"):
            exec(compile((HERE / f"{f}.py").read_text(encoding="utf-8"), f, "exec"), g)
        road += g["road_curve"]()
    walked = min(road, key=lambda c: (c[0].x - at.x) ** 2 + (c[0].y - at.y) ** 2)[2]
    if glow:  # the pale place in the fog is always ahead of the visitor, never reached
        away, strong = FOG_GLOW.get(cam.name, (50, 1.0))
        c = min(road, key=lambda q: abs(q[2] - walked - away))[0]
        glow.data.energy = steady(glow) * strong
        glow.location = (c.x, c.y, at.z + 2.5)
    here = 0
    for o in bpy.data.collections["D2_olular"].objects:
        root = o.parent or o
        to = root.location - at
        o.hide_render = root.get("belirme", 0) > walked or to.length > (24 if dim < 1 else 80) or to.dot(ahead) < -3 or to.length < 2.2  # nobody cut off by the edge
        here += 0 if o.hide_render or o.type != "MESH" else 1
    print("CEKILDI yolda", round(walked), "m,", here, "olu", flush=True)
    print("CEKILDI gorunen", round(drawn / 1e6, 1), "M yuz", flush=True)


def lit(path):
    """Whether anything at all was drawn."""
    im = bpy.data.images.load(path, check_existing=False)
    px = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(-1, 4)[:, :3].max() > 0.02


def render(folder, views, hidden, percent=100, samples=32):
    far = {n.removeprefix("ORMAN_") for n in hidden if n.startswith("ORMAN_")}
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 640, percent  # the wide screen
    sc.eevee.taa_render_samples = samples
    for n in hidden:
        bpy.data.collections[n].hide_render = True
    lamp = bpy.data.objects.get("FENER_ziyaretci")
    for cam, name in views:
        t = time.time()
        if lamp:
            own = bpy.data.objects[cam].get("fener")
            if own:
                lamp.location, lamp.data.color = own[:3], (1.0, 0.76, 0.54)
                lamp.data.volume_factor = 0.15  # it lights the dead, not the fog between
                lamp.data.energy = steady(lamp) * own[3]
                if len(own) > 4:
                    lamp.data.color, lamp.data.shadow_soft_size = own[4:7], 0.09
                if len(own) > 7:  # a lantern held beside the eye whitens the fog in front of it
                    lamp.data.volume_factor = own[7]
            lamp.hide_render = not cam.endswith("_fener")  # the visitor's lantern burns only in its own view
        sc.camera = bpy.data.objects[cam]
        rim = bpy.data.objects.get("AY_kenar")
        if rim:  # the moon behind the dead one the lantern finds
            rim.hide_render = not sc.camera.get("fener")
        cull(sc.camera, far)
        sc.render.filepath = str(Path(folder) / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        if not lit(sc.render.filepath):  # the card was lost: every frame after this one would be black as well
            Path(sc.render.filepath).unlink()
            raise SystemExit(f"CEKILMEDI {name}: ekran karti dustu")
        print("CEKILDI", name, round(time.time() - t), "s", flush=True)


args = sys.argv[sys.argv.index("--") + 1:]
if args[0] == "kur":
    build(args[1])
elif args[0] == "hafif":
    build(args[1], ("dis", "orman", "ev"), ORMAN_BITEN=())
elif args[0] in STEPS:
    build(args[1], tuple(a for a in args if a in STEPS))
else:
    flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
    render(args[1], [a.split("=", 1) for a in args[2:] if not a.startswith("--")],
           [n for n in flags.get("gizle", "").split(",") if n], int(flags.get("olcek", 100)), int(flags.get("ornek", 32)))
