"""The visitor's Murat 124, from two sources (docs/KAYNAKLAR.md, "Göl kıyısı"). Nobody has scanned a Murat 124; its body is the Fiat 124's,
and a wreck with that body has been scanned (a Lada 2101, built under the same licence).

The wreck gives everything that is real about an old car: its rust, peeled paint, moss and dents. A clean car with the same body gives
what the wreck has lost: grille, headlights, bumper, glass. The two lie on each other within a hand's breadth of paint (FIT, a similarity
found by iterated closest points, half of all points nearer than 8 mm). The wreck is photographed flat from five sides, its roof rack,
sheet, writing and number plate are painted out with its own paint, and the pictures are laid back onto the clean body, which is bent
to the wreck's dents. The front follows the photograph of the first Murat 124: bars across, round lamps, clear indicators below them.

Metres, nose towards -y, ground at z 0. Written as models/murat124/murat124.blend with its pictures beside it.

    blender -b --factory-startup -P blender/kaba/murat_yap.py -- <kaynak> [bak=<folder>]
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.ortak import blur, smooth_step

from sahne import ayakkabilar as ay

ARGS = sys.argv[sys.argv.index("--") + 1:]
KAYNAK = Path(ARGS[0])
BAK = next((a[4:] for a in ARGS if a.startswith("bak=")), None)
OUT = KAYNAK / "models/murat124"
KAT = 1.335  # the clean car in metres: 2.42 m between the wheels
FIT = ((1.652224, 0.028181, -0.020156, 0.772172), (-0.029078, 1.650592, -0.075793, 3.287461), (0.018839, 0.076131, 1.650725, -1.416521), (0, 0, 0, 1))
# side: from where, width and height in metres, middle height
SIDES = {"sol": ((1, 0, 0), 4.2, 1.5, 0.68), "sag": ((-1, 0, 0), 4.2, 1.5, 0.68), "on": ((0, -1, 0), 1.7, 1.5, 0.68), "arka": ((0, 1, 0), 1.7, 1.5, 0.68), "ust": ((0, 0, 1), 1.7, 4.2, 0.0)}
GROUPS = {  # the clean car's materials, what becomes of them and how many faces they may keep
    "boya": (("Car_paint",), 170000), "krom": (("Car_chrome",), 130000), "lastik": (("Rubber_tile", "Car_paint.001", "Material.012"), 50000),
    "cam": (("Car_windshield_glass", "Material.001"), 20000), "fitil": (("Material.004", "Material.014"), 40000), "ic": (("Scene_-_Root.003", "Scene_-_Root.005", "Material.002", "Material.011"), 60000),
    "far": (("Material.003",), 4000), "ayna": (("Carlight_line_chrome_white",), 4000), "sinyal": (("Material", "Material.006", "Carlight_triangle_chrome_red"), 12000)}
WIPERS = "Object_437"
AWAY = ("Cube.013", "Cube.031", "Cube.032", "Cube.024", "Cube.027", "Cube.030", "polySurface")  # badges and plates


def bring(folder):
    bpy.ops.import_scene.gltf(filepath=str(KAYNAK / "models" / folder / "scene.gltf"))
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("bitti")]


def settle(o, m):
    """The mesh itself in metres, the object at the origin."""
    o.data.transform(m @ o.matrix_world)
    o.parent, o.matrix_world = None, Matrix.Identity(4)


def points(me):
    v = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", v.ravel())
    return v


def joined(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    obs[0].name = obs[0].data.name = name
    return obs[0]


def clean_car():
    parts = {}
    for o in bring("araba_on_panderlaike"):
        kind = next((k for k, (names, _) in GROUPS.items() if o.data.materials[0].name in names), None)
        if o.name.startswith(WIPERS):
            kind = "silecek"
        if kind and not o.name.startswith(AWAY):
            settle(o, Matrix.Scale(KAT, 4))
            parts.setdefault(kind, []).append(o)
        else:
            bpy.data.objects.remove(o)
    out = {k: joined(v, f"MURAT_{k}") for k, v in parts.items()}
    # each wiper by itself, and the right headlight, which the crash has torn out of its socket: its glass hangs on the cable in the lake
    for kind, border, left, right in (("silecek", -0.12, "silecek_sol", "silecek_sag"), ("far", 0.0, "far", "far_sag"), ("ayna", 0.0, "ayna", None)):
        o = out.pop(kind)
        other = o.copy()
        other.data = o.data.copy()
        bpy.context.scene.collection.objects.link(other)
        for ob, name, keep_left in ((o, left, True), (other, right, False)):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().x > border) != keep_left], context="FACES")
            bm.to_mesh(ob.data)
            bm.free()
            if name:
                ob.name = ob.data.name = f"MURAT_{name}"
                out[name] = ob
            else:
                bpy.data.objects.remove(ob)
    for o in out.values():
        o["bitti"] = True
        for a in list(o.data.color_attributes):
            o.data.color_attributes.remove(a)
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return out


def tree_of(obs):
    V, F, n = [], [], 0
    for o in obs:
        v = points(o.data)
        o.data.calc_loop_triangles()
        t = np.empty((len(o.data.loop_triangles), 3), np.int32)
        o.data.loop_triangles.foreach_get("vertices", t.ravel())
        V.append(v)
        F.append(t + n)
        n += len(v)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)


def wreck(car):
    """The scan laid over the clean car; what hangs farther off its skin than a dent goes is not the car."""
    skin = tree_of([car["boya"], car["lastik"]])
    lay = Matrix.Scale(KAT, 4) @ Matrix(FIT).inverted()
    obs = bring("araba_murat124_mrunity")
    for o in obs:
        settle(o, lay)
        v = points(o.data)
        far = np.array([hit[3] if hit[0] else 1.0 for hit in (skin.find_nearest(Vector(p), 0.1) for p in v)], np.float32)
        door = (np.abs(v[:, 0]) > 0.62) & (v[:, 2] < 0.98)  # the wreck's doors are pressed in
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(far > np.where(door, 0.065, 0.032))[0]], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return obs


def photograph(obs, car):
    """Five flat pictures of the wreck's own colour, a millimetre to the point."""
    sc = bpy.context.scene
    for o in car.values():
        o.hide_render = True
    for m in {m for o in obs for m in o.data.materials}:
        nt = m.node_tree
        glow = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(next(n for n in nt.nodes if n.type == "TEX_IMAGE").outputs[0], glow.inputs[0])
        nt.links.new(glow.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = "CPU", 6, False, 0
    sc.render.film_transparent, sc.view_settings.view_transform = True, "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    cam = bpy.data.objects.new("foto", bpy.data.cameras.new("foto"))
    cam.data.type, cam.data.clip_end = "ORTHO", 30
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {}
    for name, (d, w, h, mid) in SIDES.items():
        cam.location = Vector((0, 0, mid)) + Vector(d) * 8
        cam.rotation_euler = (0, 0, 0) if name == "ust" else (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y, cam.data.ortho_scale = round(w * 1000), round(h * 1000), max(w, h)
        sc.render.filepath = str(OUT / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        shots[name] = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
        bpy.data.images.remove(im)
        (OUT / f"{name}.png").unlink()
    bpy.data.objects.remove(cam)
    return shots


# --- Painting out what does not belong to the car, with its own paint ----------------------------------------

def inside(shape, *polygons):
    """Which points lie in one of the polygons (x, y from the upper left)."""
    out = np.zeros(shape, bool)
    for p in polygons:
        p = np.asarray(p, float)
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, (shape[1], shape[0]))
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        odd = np.zeros(X.shape, bool)
        for (ax, ay_), (bx, by) in zip(p, np.roll(p, -1, 0), strict=True):
            if ay_ != by:
                odd ^= ((ay_ > Y) != (by > Y)) & ((bx - ax) * (Y - ay_) / (by - ay_) + ax > X)
        out[y0:y1, x0:x1] |= odd
    return out


def box(x0, y0, x1, y1):
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def soft(mask, r):
    return blur(mask.astype(np.float32), r)


def cover(a, mask, with_, feather=9):
    """The mask filled from another picture, its light brought to what surrounds it."""
    m = np.clip(soft(mask, feather) * 1.7, 0, 1)
    ring = (soft(mask, feather * 5) > 0.02) & ~mask & (a[..., 3] > 0.99)
    ok = mask & (with_[..., 3] > 0.99)
    lift = np.clip(a[ring][:, :3].mean(0) / np.maximum(with_[ok][:, :3].mean(0), 1e-3), 0.7, 1.4) if ring.any() and ok.any() else 1.0
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + with_[..., :3] * lift * m[..., None]
    a[..., 3] = np.maximum(a[..., 3], (m > 0.5).astype(np.float32))


def shifted(a, dx, dy):
    return np.roll(a, (-round(dy), -round(dx)), (0, 1))


def tiled(a, x0, y0, x1, y1):
    """One clean piece of paint, mirrored on and on over the whole picture."""
    p = a[y0:y1, x0:x1]
    p = np.concatenate([p, p[:, ::-1]], 1)
    p = np.concatenate([p, p[::-1]], 0)
    h, w = a.shape[:2]
    return np.tile(p, (h // p.shape[0] + 1, w // p.shape[1] + 1, 1))[:h, :w]


def strokes(a, where, limit=0.035, grow=5):
    """Dark lines thinner than a finger: writing. They get the paint beside them."""
    grey = a[..., :3].mean(-1)
    line = where & (grey < soft(grey, 28) - limit)
    line = soft(line, grow) > 0.10
    m = line.astype(np.float32)
    fill, weight = a[..., :3] * (1 - m[..., None]), 1 - m
    for r in (10, 24):
        near = np.stack([blur(fill[..., k], r) for k in range(3)], -1) / np.maximum(blur(weight, r), 1e-3)[..., None]
        have = blur(weight, r) > 0.12
        a[..., :3] = np.where((line & have)[..., None], near, a[..., :3])
        if r == 10:
            line = line & ~have
    grain = shifted(a, 130, 0)[..., :3].mean(-1)
    a[..., :3] += (np.clip(grain - soft(grain, 12), -0.06, 0.06) * soft(m > 0, 2))[..., None]


def cleaned(shots):
    two = lambda p: [(2 * x, 2 * y) for x, y in p]
    left, right, top = shots["sol"], shots["sag"], np.rot90(shots["ust"]).copy()
    size = left.shape[:2]
    # the driver's side: writing on door, pillar and gutter, the rack's feet, the sheet over the scuttle
    strokes(left, inside(size, two(box(725, 312, 1062, 482)), two(box(1445, 125, 1605, 295)), two(box(935, 48, 1310, 90))))
    for x0, x1 in ((905, 950), (1098, 1138), (1294, 1336)):
        cover(left, inside(size, two(box(x0, 30, x1, 100))), shifted(left, 110, 0))
    cover(left, inside(size, two(((725, 20), (930, 20), (930, 104), (725, 104)))), shifted(left, 420, 0))
    cover(left, inside(size, two(((640, 88), (782, 88), (800, 285), (555, 285)))), shifted(left, 2360, 400))
    cover(left, inside(size, two(((540, 240), (1065, 240), (1065, 318), (760, 345), (585, 338)))), shifted(left, 1080, 0))
    # the other side: the same sheet hangs far down, children have drawn on the wing
    strokes(right, inside(size, two(box(1565, 318, 1885, 412)), two(box(1300, 240, 1470, 480))), 0.03)
    for x0, x1 in ((762, 800), (962, 1004), (1158, 1196)):
        cover(right, inside(size, two(box(x0, 30, x1, 108))), shifted(right, -110, 0))
    cover(right, inside(size, two(((940, 48), (1370, 28), (1370, 104), (940, 108)))), shifted(right, -660, 0))
    cover(right, inside(size, two(((1275, 240), (1640, 240), (1640, 492), (1490, 492), (1300, 450)))), shifted(right, -1200, 0))
    # from above: the lines of the rack, the torn sheet over roof and scuttle, writing
    k, size = 2.1, top.shape[:2]
    at = lambda *b: box(*(k * v for v in b))
    roof = tiled(top, *(round(k * v) for v in (560, 175, 718, 520)))
    boot = tiled(top, *(round(k * v) for v in (110, 300, 330, 530)))
    cover(top, inside(size, at(1572, 100, 1900, 255)), shifted(top, 0, k * 300))
    cover(top, inside(size, at(752, 100, 1105, 172)), roof)
    cover(top, inside(size, at(690, 515, 1130, 700), at(1100, 85, 1292, 712)), roof, 16)
    for x0, x1 in ((730, 758), (832, 845), (916, 944), (1018, 1030)):
        cover(top, inside(size, at(x0, 95, x1, 705)), roof, 6)
    cover(top, inside(size, at(1290, 0, 1512, 810), at(1100, 700, 1560, 810), at(950, 0, 1300, 90)), boot, 14)
    shots["ust"] = np.rot90(top, -1).copy()
    # behind: the number plate, although the lake hides it
    rear = shots["arka"]
    cover(rear, inside(rear.shape[:2], box(560, 800, 1140, 960)), shifted(rear, 0, 190))
    for a in shots.values():  # where the wreck has nothing, plain paint: the clean car may be a finger wider there
        gone = soft(a[..., 3] < 0.995, 2) > 0.02
        plain = boot if a.shape[:2] == boot.shape[:2] else np.tile(boot, (2, 2, 1))[:a.shape[0], :a.shape[1]] if a.shape[0] <= 2 * boot.shape[0] and a.shape[1] <= 2 * boot.shape[1] else np.tile(boot, (4, 4, 1))[:a.shape[0], :a.shape[1]]
        a[..., :3] = np.where(gone[..., None], plain[..., :3], a[..., :3])
        a[..., 3] = 1
    return shots


def keep(shots):
    out = {}
    for name, a in shots.items():
        im = bpy.data.images.new(f"murat_{name}", a.shape[1], a.shape[0])
        im.pixels.foreach_set(np.clip(a[::-1], 0, 1).astype(np.float32).ravel())
        im.filepath_raw, im.file_format = str(OUT / f"murat_{name}.jpg"), "JPEG"
        im.save(quality=94)
        bpy.data.images.remove(im)
        out[name] = bpy.data.images.load(str(OUT / f"murat_{name}.jpg"))
        out[name].name = f"murat_{name}"
    return out


# --- Dents --------------------------------------------------------------------------------------------------

def dented(car, obs):
    """How far the wreck's skin lies from the clean one, gathered in cells of 2.5 cm and given to every part that sits there."""
    skin, me = tree_of(obs), car["boya"].data
    v = points(me)
    nor = np.empty((len(v), 3), np.float32)
    me.vertex_normals.foreach_get("vector", nor.ravel())
    lo, cell = np.array([-0.95, -2.2, -0.1]), 0.025
    shape = tuple(np.ceil((np.array([0.95, 2.2, 1.5]) - lo) / cell).astype(int) + 1)
    total, count = np.zeros((*shape, 3), np.float32), np.zeros(shape, np.float32)
    for i in range(0, len(v), 2):
        hit = skin.find_nearest(Vector(v[i]), 0.06)
        if not hit[0]:
            continue
        _, y, z = v[i]
        if z > 1.22 or (y > -1.15 and y < -0.35 and z > 0.72) or z > 0.95 and y < 0.2:
            continue  # rack and sheet
        push = float(np.dot(np.array(hit[0]) - v[i], nor[i]))
        c = tuple(((v[i] - lo) / cell).astype(int))
        if abs(push) < 0.040:
            total[c] += nor[i] * push
            count[c] += 1
    for axis in (0, 1, 2, 0, 1, 2, 1, 2):  # a dent is a hand wide, not a finger
        for a in (total, count):
            a += np.roll(a, 1, axis) + np.roll(a, -1, axis)
    mean = total / np.maximum(count, 1)[..., None] * smooth_step(0, 300, count)[..., None]
    for o in car.values():
        if o.name in ("MURAT_lastik", "MURAT_ic"):
            continue
        p = points(o.data)
        u = np.clip((p - lo) / cell - 0.5, 0, np.array(shape) - 1.001)
        i, f = u.astype(int), u - u.astype(int)
        move = np.zeros_like(p)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    move += mean[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz] * w[:, None]
        o.data.vertices.foreach_set("co", (p + move * 0.85).astype(np.float32).ravel())
        o.data.update()


# --- What it is made of -------------------------------------------------------------------------------------

def pictures(n, folder, size):
    """A scan of metal laid on from three sides, in the car's own frame."""
    out = {}
    for k in ("diff", "rough", "disp"):
        at = n.add("VectorMath")
        at.operation = "SCALE"
        n.put(at.inputs[0], n.add("TexCoord").outputs["Object"])
        at.inputs["Scale"].default_value = 1 / size
        x = n.add("TexImage", Vector=at.outputs[0])
        x.image, x.projection, x.projection_blend = ay.picture(next((KAYNAK / "materials" / folder).glob(f"*_{k}_2k.*")), k != "diff"), "BOX", 0.3
        out[k] = x.outputs[0]
    return out


def wreck_colour(n, images):
    """The five pictures laid back onto the body, each where the skin looks its way."""
    co = n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Object"]).outputs
    nor = n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Normal"]).outputs
    x, y, z = co

    def shot(name, across, along):
        im = n.add("TexImage", Vector=n.add("CombineXYZ", X=across, Y=along, Z=0.0).outputs[0])
        im.image, im.extension = images[name], "EXTEND"
        return im.outputs[0]

    side = lambda v, w, middle=0.0, sign=1: n.calc("ADD", n.calc("MULTIPLY", n.calc("SUBTRACT", v, middle), sign / w), 0.5)
    high = side(z, 1.5, 0.68)
    lr = n.mix(n.calc("GREATER_THAN", nor[0], 0.0), shot("sag", side(y, 4.2, 0, -1), high), shot("sol", side(y, 4.2), high))
    fb = n.mix(n.calc("GREATER_THAN", nor[1], 0.0), shot("on", side(x, 1.7), high), shot("arka", side(x, 1.7, 0, -1), high))
    up = shot("ust", side(x, 1.7), side(y, 4.2))
    wx, wy, wz = (n.calc("POWER", n.calc("ABSOLUTE", nor[k]), 5.0) for k in range(3))
    ab = n.mix(n.calc("DIVIDE", wy, n.calc("ADD", n.calc("ADD", wx, wy), 1e-5)), lr, fb)
    return n.mix(n.calc("DIVIDE", wz, n.calc("ADD", n.calc("ADD", wx, wy), n.calc("ADD", wz, 1e-5))), ab, up)


def finish(n, shader):
    n.put(n.add("OutputMaterial").inputs[0], shader)


def materials(images):
    here = lambda n: n.add("TexCoord").outputs["Object"]
    out = {}
    m, n = ay.fresh("MURAT_boya")
    skin = wreck_colour(n, images)
    light = n.add("RGBToBW", Color=skin).outputs[0]
    # wet from the lake up to the doors, running with drops above: dark paint with a film of water over it
    wet = n.ramp(n.noise(7.0, 4.0, here(n)), 0.35, 0.65, 0.35, 1.0)
    b = n.add("BsdfPrincipled", Base_Color=n.mix(wet, n.mix(1.0, skin, (0.80, 0.80, 0.78), "MULTIPLY"), n.mix(1.0, skin, (0.50, 0.50, 0.48), "MULTIPLY")),
              Roughness=n.mix(wet, 0.42, 0.16), Coat_Weight=0.5, Coat_Roughness=0.08)
    n.put(b.inputs["Normal"], n.add("Bump", Height=light, Distance=0.004, Strength=0.5).outputs[0])
    finish(n, b.outputs[0])
    out["boya"] = m
    m, n = ay.fresh("MURAT_krom")
    rust = pictures(n, "rusty_metal_02", 0.55)
    eaten = n.ramp(n.calc("ADD", n.noise(11.0, 8.0, here(n)), n.calc("MULTIPLY", n.calc("SUBTRACT", rust["disp"], 0.5), 0.35)), 0.50, 0.60)
    dim = n.ramp(n.noise(38.0, 5.0, here(n)), 0.35, 0.70, 0.16, 0.42)
    b = n.add("BsdfPrincipled", Base_Color=n.mix(eaten, (0.50, 0.50, 0.49), n.mix(1.0, rust["diff"], (0.26, 0.21, 0.19), "MULTIPLY")), Metallic=n.mix(eaten, 1.0, 0.0), Roughness=n.mix(eaten, dim, 0.55))
    n.put(b.inputs["Normal"], n.add("Bump", Height=n.calc("ADD", n.calc("MULTIPLY", eaten, 0.6), n.calc("MULTIPLY", rust["disp"], eaten)), Distance=0.0015, Strength=0.8).outputs[0])
    finish(n, b.outputs[0])
    out["krom"] = m
    m, n = ay.fresh("MURAT_lastik")
    b = n.add("BsdfPrincipled", Base_Color=n.mix(1.0, wreck_colour(n, images), (0.42, 0.42, 0.41), "MULTIPLY"), Roughness=0.38)
    finish(n, b.outputs[0])
    out["lastik"] = m
    m, n = ay.fresh("MURAT_fitil")
    finish(n, n.add("BsdfPrincipled", Base_Color=(0.012, 0.012, 0.012), Roughness=n.ramp(n.noise(30.0, 4.0, here(n)), 0.3, 0.7, 0.25, 0.65)).outputs[0])
    out["fitil"] = m
    m, n = ay.fresh("MURAT_ic")
    finish(n, n.add("BsdfPrincipled", Base_Color=(0.010, 0.009, 0.008), Roughness=0.45).outputs[0])
    out["ic"] = m
    # glass the lake has fogged from inside
    m, n = ay.fresh("MURAT_cam")
    dirt = n.ramp(n.noise(5.0, 6.0, here(n)), 0.40, 0.75, 0.10, 0.75)
    clear = n.add("BsdfTransparent", Color=(0.42, 0.46, 0.44)).outputs[0]
    film = n.add("BsdfPrincipled", Base_Color=(0.055, 0.058, 0.050), Roughness=0.5).outputs[0]
    wiped = n.add("MixShader", Fac=dirt)
    n.put(wiped.inputs[1], clear)
    n.put(wiped.inputs[2], film)
    pane = n.add("MixShader", Fac=n.add("Fresnel", IOR=1.5).outputs[0])
    n.put(pane.inputs[1], wiped.outputs[0])
    n.put(pane.inputs[2], n.add("BsdfAnisotropic", Color=(1.0, 1.0, 1.0), Roughness=0.06).outputs[0])
    finish(n, pane.outputs[0])
    out["cam"] = m
    m, n = ay.fresh("MURAT_ayna")
    finish(n, n.add("BsdfPrincipled", Base_Color=(0.45, 0.45, 0.42), Metallic=1.0, Roughness=0.30).outputs[0])
    out["ayna"] = m
    m, n = ay.fresh("MURAT_sinyal")
    finish(n, n.add("BsdfPrincipled", Base_Color=n.mix(n.noise(16.0, 4.0, here(n)), (0.16, 0.15, 0.13), (0.05, 0.05, 0.04)), Roughness=0.22).outputs[0])
    out["sinyal"] = m
    # his left lamp burns behind fluted glass, the other is blind
    m, n = ay.fresh("MURAT_far")
    at = n.add("SeparateXYZ", Vector=here(n)).outputs
    flute = n.calc("SINE", n.calc("MULTIPLY", at[0], 620.0))
    rx, rz = n.calc("SUBTRACT", at[0], 0.574), n.calc("SUBTRACT", at[2], 0.627)
    mid = n.ramp(n.calc("SQRT", n.calc("ADD", n.calc("MULTIPLY", rx, rx), n.calc("MULTIPLY", rz, rz))), 0.012, 0.095, 1.0, 0.10)
    burns = n.calc("GREATER_THAN", at[0], 0.0)
    glass = n.add("BsdfPrincipled", Base_Color=(0.06, 0.065, 0.055), Roughness=0.12)
    n.put(glass.inputs["Normal"], n.add("Bump", Height=flute, Distance=0.0015, Strength=0.8).outputs[0])
    n.put(glass.inputs["Emission Color"], (0.80, 1.0, 0.80, 1.0))
    power = n.calc("MULTIPLY", n.calc("MULTIPLY", burns, mid), n.calc("ADD", 1.0, n.calc("MULTIPLY", flute, 0.35)))
    strong = n.calc("MULTIPLY", n.calc("POWER", power, 2.6), 26.0)  # a burning middle, a dull rim
    n.put(glass.inputs["Emission Strength"], strong)
    finish(n, glass.outputs[0])
    out["far"] = m
    return out


def main():
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    car = clean_car()
    print("MURAT temiz", {k: len(o.data.polygons) for k, o in car.items()}, flush=True)
    obs = wreck(car)
    shots = photograph(obs, car)
    dented(car, obs)
    images = keep(cleaned(shots))
    for o in obs:
        bpy.data.objects.remove(o)
    skins = materials(images)
    for kind, o in car.items():
        o.hide_render = False
        o.data.materials.clear()
        o.data.materials.append(skins["krom" if kind.startswith("silecek") else kind.split("_")[0]])
        want = GROUPS[kind.split("_")[0]][1] if kind.split("_")[0] in GROUPS else 9000
        if len(o.data.polygons) > want:
            thin = o.modifiers.new("ince", "DECIMATE")
            thin.ratio = want / len(o.data.polygons)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="ince")
        for uv in list(o.data.uv_layers):
            o.data.uv_layers.remove(uv)
        for k in set(o.keys()) - {"bitti"}:
            del o[k]
        o.data.shade_smooth()
    print("MURAT son", {k: len(o.data.polygons) for k, o in car.items()}, flush=True)
    for _ in range(3):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "murat124.blend"), relative_remap=True)
    if BAK:
        look(Path(BAK))


def look(folder):
    """The car alone under an even sky, to be judged."""
    sc = bpy.context.scene
    world = bpy.data.worlds.new("bak")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg, to = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], to.inputs[0])
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.72, 0.85, 1), 0.55
    sun = bpy.data.objects.new("bak", bpy.data.lights.new("bak", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 1.6, 0.3, (0.9, 0.0, 0.5)
    cam = bpy.data.objects.new("bak_kam", bpy.data.cameras.new("bak"))
    for o in (sun, cam):
        sc.collection.objects.link(o)
    sc.camera, sc.render.film_transparent = cam, False
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 32, True, 5, 12
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 640
    for name, eye, to, lens in (("on", (1.9, -5.2, 1.25), (0.05, -0.9, 0.62), 50), ("yan", (6.6, -1.4, 1.3), (0, 0, 0.62), 50), ("arka_sag", (-4.6, -3.6, 1.9), (0, -0.1, 0.6), 45), ("yuz", (0.75, -3.3, 0.85), (0.28, -1.8, 0.55), 60)):
        cam.location = eye
        cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.filepath = str(folder / f"murat_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("MURAT kare", name, flush=True)


if __name__ == "__main__":
    main()
