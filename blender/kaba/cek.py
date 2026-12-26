"""Builds or renders the rough scene in a Blender of its own, without a window, so a crash never takes the open one.

blender -b <base>.blend -P blender/kaba/cek.py -- kur <out.blend>
blender -b <base>.blend -P blender/kaba/cek.py -- hafif <out.blend>      the house without the road and the clearing, to work on
blender -b <out.blend> -P blender/kaba/cek.py -- arka <out.blend> [duvar]  one step or more into a built scene
blender -b <out.blend> -P blender/kaba/cek.py -- cek <folder> KAM_yol=name [KAM_yol_fener=name ...] [--gizle=COLL,COLL]
    [--olcek=50] [--ornek=8]                                             a quick look: half the size, few samples
"""
import os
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


STEPS = {"dis": "build", "gece": "build_night", "orman": "build_forest", "yol": "build_road", "oluler": "build_dead", "dilek": "build_wish",
         "taban": "build_floor", "ev": "build_house", "arka": "build_back", "duvar": "build_wall", "sapel_yolu": "build_chapel_path",
         "kiyi": "build_shore"}
SHORE = ("KIYI_toprak", "KIYI_camur", "KIYI_su_tabakasi", "KIYI_yol_", "GOL_karasu")  # ground and water: what the road's own views see of the shore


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
    there = {int(k) for k in cam.get("tabutlar", ())}  # which of the seven coffins this view finds on its stone; 8 hangs in the air
    if "D7_sapel_yolu" in bpy.data.collections:
        for o in bpy.data.collections["D7_sapel_yolu"].objects:
            kind, _, rest = o.name.removeprefix("SAPEL_").partition("_")
            if kind in ("tabut", "kapak", "iz"):
                o.hide_render = int(rest.split("_")[0]) not in there
            elif kind == "havada":
                o.hide_render = 8 not in there
        for n in ("SAPEL_sis", "SAPEL_alt"):  # the two mists never lie over each other
            bpy.data.objects[n].hide_render = "D6_kirk_mezar" not in cam.get("gizle", ())
    for o in bpy.data.collections["D1_kiyi"].objects if "D1_kiyi" in bpy.data.collections else ():  # its own views are taken by kiyi.py
        o.hide_render = not o.name.startswith(SHORE)
    for c in globals().setdefault("AWAY", set()):  # whole regions a view does without, and shows again in the next
        bpy.data.collections[c].hide_render = False
    AWAY.clear()
    for c in cam.get("gizle", ()):
        if not bpy.data.collections[c].hide_render:
            bpy.data.collections[c].hide_render = True
            AWAY.add(c)
    drawn = 0
    dim = 0.45 if cam.name.endswith("_fener") else 1.0  # past the lantern is fog; with the fern added the card ran out of memory
    for name, reach, behind in (("ORMAN", 110.0, 18.0), ("YOL_otlar", 45.0, 5.0), ("YOL_taban", 60.0, 5.0), ("D6_otlar", 60.0, 6.0), ("D6_tuz", 14.0, 2.0), ("SAPEL_otlar", 42.0, 4.0)):
        if name not in bpy.data.collections:
            continue
        reach *= dim
        for o in bpy.data.collections[name].objects:
            to = o.location - at  # matrix_world stays at the origin in a collection hidden from the viewport
            flat = Vector((to.x, to.y))
            side = flat.dot(Vector((ahead.x, ahead.y)).normalized())
            seen = flat.length < behind or (flat.length < (min(reach, 26.0) if o.name.startswith("arka_hasir") else reach) and side > 0.45 * flat.length)  # thatch further off is finer than a pixel
            o.hide_render = not seen or o.get("bolge") in far
            drawn += 0 if o.hide_render or o.type != "MESH" else len(o.data.polygons)
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT" and o.data.type == "POINT" and o.name not in ("FENER_ziyaretci", "SIS_aydinligi"):
            o.hide_render = (o.matrix_world.translation - at).length > 60
    for o in bpy.data.collections["D6_kirk_mezar"].objects if "D6_kirk_mezar" in bpy.data.collections else ():
        if o.name.startswith("PENCERE_"):  # the lantern that burns down there only while somebody looks from the window
            o.hide_render = not cam.get("pencere")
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
        for f in ("dis", "gece", "orman", "yol"):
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


def mirror(cam, far, size=512):
    """What the still water of this view gives back: the wood and its fog, photographed round about and straight up from
    the surface, laid into one picture all round. Kept beside the scene until that is built anew."""
    place, blank = cam.get("ayna"), bpy.data.images.get("MEZAR_ayna")
    pools = [m.node_tree.nodes for m in map(bpy.data.materials.get, ("MEZAR_su", "SAPEL_toprak")) if m and "ayna_yeri" in m.node_tree.nodes]
    if not place or not pools:
        for nodes in pools:
            next(n for n in nodes if n.type == "TEX_ENVIRONMENT").image = blank
        return
    sc, scene = bpy.context.scene, Path(bpy.data.filepath)
    kept = scene.with_name(f"ayna_{scene.stem}_{cam.name}.npy")  # another scene has other trees round the same water
    if not kept.exists() or kept.stat().st_mtime < scene.stat().st_mtime and not os.environ.get("AYNA_TUT"):  # AYNA_TUT=1: a cheap look may use the old one
        was = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath, sc.eevee.taa_render_samples, sc.render.image_settings.file_format)
        # whatever the view before this one had hidden: cull() below shows it again from here
        gone = [o for c in ("D6_otlar", "D6_tuz") for o in bpy.data.collections[c].objects]
        water = [o for o in bpy.data.collections["D6_kirk_mezar"].objects if o.name.endswith("_su")]
        eye = bpy.data.objects.new("AYNA", bpy.data.cameras.new("AYNA"))
        sc.collection.objects.link(eye)
        eye.data.angle, eye.data.clip_end, eye.location = 1.5707963, 400.0, place
        eye["sis"] = cam["sis"]
        for k in ("pencere", "gizle", "tabutlar"):
            if k in cam:
                eye[k] = cam[k]
        sc.render.resolution_x = sc.render.resolution_y = size
        sc.render.resolution_percentage, sc.eevee.taa_render_samples, sc.render.image_settings.file_format = 100, 8, "OPEN_EXR"
        sc.camera, faces = eye, {}
        for name, d in (("x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("y", (0, 1, 0)), ("-y", (0, -1, 0)), ("z", (0, 0, 1))):
            eye.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            cull(eye, far)
            for o in gone + water:
                o.hide_render = True
            sc.render.filepath = str(scene.with_name("ayna_yuz.exr"))
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(sc.render.filepath, check_existing=False)
            px = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(px)
            bpy.data.images.remove(im)
            faces[name] = (px.reshape(size, size, -1)[..., :3], np.array(eye.matrix_world.to_3x3()))
        for o in water:  # the rest is set anew by cull() for the view itself
            o.hide_render = False
        Path(sc.render.filepath).unlink()
        v, u = np.mgrid[0:size, 0:2 * size]
        az, up = ((u + 0.5) / (2 * size) - 0.5) * 2 * np.pi, ((v + 0.5) / size - 0.5) * np.pi
        ray = np.stack([np.cos(az) * np.cos(up), -np.sin(az) * np.cos(up), np.sin(up)], -1)  # the middle of the picture looks along +x
        out = np.zeros((size, 2 * size, 4), np.float32)
        out[..., 3] = 1
        best = np.zeros(out.shape[:2])
        for px, turn in faces.values():
            q = ray @ turn  # in the camera's own axes: it looks along -z
            ahead = -q[..., 2]
            x, y = q[..., 0] / np.maximum(ahead, 1e-6), q[..., 1] / np.maximum(ahead, 1e-6)
            seen = (ahead > best) & (np.abs(x) <= 1.0) & (np.abs(y) <= 1.0)
            i, j = (np.clip(((c + 1) / 2 * size).astype(int), 0, size - 1) for c in (y, x))
            out[seen, :3] = px[i[seen], j[seen]]
            best = np.where(seen, ahead, best)
        np.save(kept, out)
        bpy.data.objects.remove(eye)
        sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath, sc.eevee.taa_render_samples, sc.render.image_settings.file_format = was
    px = np.load(kept)
    im = bpy.data.images.new("MEZAR_ayna_" + cam.name, px.shape[1], px.shape[0], float_buffer=True)
    im.pixels.foreach_set(px.ravel())
    im.update()
    for nodes in pools:
        next(n for n in nodes if n.type == "TEX_ENVIRONMENT").image = im
        nodes["ayna_yeri"].inputs[1].default_value = place
    print("CEKILDI ayna", cam.name, "parlaklik", np.round(np.percentile(px[..., :3].mean(-1)[px.shape[0] // 2:], (5, 50, 95)), 4), flush=True)


def render(folder, views, hidden, percent=100, samples=32):
    far = {n.removeprefix("ORMAN_") for n in hidden if n.startswith("ORMAN_")}
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 640, percent  # the wide screen
    sc.eevee.taa_render_samples = samples
    sc.eevee.clamp_surface_direct = 6.0  # single wet grains flashed white under the lamp
    for n in hidden:
        bpy.data.collections[n].hide_render = True
    lamp = bpy.data.objects.get("FENER_ziyaretci")
    if lamp:
        built = lamp.location.copy(), steady(lamp), tuple(lamp.data.color), lamp.data.shadow_soft_size, lamp.data.volume_factor
    for cam, name in views:
        t = time.time()
        if lamp:
            lamp.location, lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size, lamp.data.volume_factor = built  # nothing of the view before
            own = bpy.data.objects[cam].get("fener")
            if own:
                lamp.location, lamp.data.color = own[:3], (1.0, 0.76, 0.54)
                lamp.data.volume_factor = 0.15  # it lights the dead, not the fog between
                lamp.data.energy = steady(lamp) * own[3]
                if len(own) > 4:
                    lamp.data.color, lamp.data.shadow_soft_size = own[4:7], 0.09
                if len(own) > 7:  # a lantern held beside the eye whitens the fog in front of it
                    lamp.data.volume_factor = own[7]
                if len(own) > 8:  # looked at in water from close by it is a flame, not a ball
                    lamp.data.shadow_soft_size = own[8]
            lamp.hide_render = not (own or cam.endswith("_fener"))  # the visitor's lamp burns only in the views that carry it
        sc.camera = bpy.data.objects[cam]
        rim = bpy.data.objects.get("AY_kenar")
        if rim:  # the moon behind the dead one the lantern finds
            rim.hide_render = not sc.camera.get("fener")
        mirror(sc.camera, far)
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
    build(args[1], ("dis", "gece", "orman", "ev"), ORMAN_BITEN=())
elif args[0] in STEPS:
    build(args[1], tuple(a for a in args if a in STEPS))
else:
    flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
    render(args[1], [a.split("=", 1) for a in args[2:] if not a.startswith("--")],
           [n for n in flags.get("gizle", "").split(",") if n], int(flags.get("olcek", 100)), int(flags.get("ornek", 32)))
