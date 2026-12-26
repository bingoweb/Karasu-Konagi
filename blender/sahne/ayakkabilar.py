"""D1, the lake shore: the shoes of the dead (docs/HIKAYE.md §3.10, docs/ODALAR.md D1).

What the visitor sees first when he comes out of the lake: three straight rows of shoes on the mud, the way a
congregation stands, every toe to the water and so to him. They are empty and full of black water. One headlight of his
car still burns just above the lake behind him, and in its light every pair throws the shadow of the one who stands in
it, over the mud and up on the fog. In the front row one place is free: there stand only the prints of his own boots,
and they go on into the wood, before him.

The shoes are real scans (blender/kaba/ayakkabi_yap.py). blender/kaba/kiyi.py builds the shore round them and calls
`shore()` for the strip of mud they stand in, then `stand()`, `hair()` and `those_who_stand()`. Everything is in metres in
the frame of the Empty KIYI: +y from the water up the road, the lake's surface at LAKE_Z.
"""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.ortak import blur, fbm, smooth_step

SEED = "kiyi"
STRIP = (-4.2, 4.2, -0.9, 5.8)  # x0, x1, y0, y1: the ground this file lays, a plane that rises SLOPE per metre
SLOPE = 0.052
LANE = 0.36          # half the width of the way that stays free in the middle
ROWS = (1.00, 1.78, 2.56)  # metres from the water
FILES = (0.70, 1.52, 2.36)  # one behind the other as the light sees them: between two files the mud stays lit
LAKE_Z = 0.020
# standing water in the mud: middle, half length, half width, turn, how far under the ground round it
POOLS = ((0.42, 2.18, 0.30, 0.17, 0.35, 0.017), (-1.45, 1.42, 0.34, 0.13, -0.2, 0.016), (1.62, 1.52, 0.36, 0.14, 0.15, 0.017), (-0.35, 3.60, 0.55, 0.24, 0.3, 0.020), (2.7, 3.2, 0.7, 0.25, -0.2, 0.022))
FOG = 14.0           # how thick the fog stands behind them, per metre
SILT, CLOD, LEAF = 2.04, 1.30, 2.0  # metres the scans of mud and of rotten leaves really cover
STEP = 0.0045        # metres between the points of the mud
SINK = {"isci": 0.034, "bot": 0.038, "batik": 0.025, "carik": 0.026, "lastik": 0.029, "gelin": 0.020, "ziyaretci": 0.0}
HEEL = {"gelin": 0.12}  # the thin heel goes in deepest: how far the shoe leans back, in radians
# who stands in the files, from the left; the shoes of those who stand one behind the other, front to back; how far the body is turned
PEOPLE = (("paltolu", ("lastik", "bot", "isci"), 0.45), ("ittiri", ("batik", "lastik", "carik"), -0.35), ("kasketli", ("isci", "carik", "batik"), 0.95),
          ("yazmali", ("gelin", "batik", "lastik"), -0.30), ("kasketli", ("carik", "isci", "bot"), -1.05), ("fesli", ("lastik", "carik", "batik"), -0.55))
CHILDREN = ((2, 0, "lastik", 0.62, "ittiri", 0.40), (4, 1, "isci", 0.62, "kasketli", 0.42))  # file, row, shoes, size, body, how far beside
FAR = 18600.0
LAMP = Vector((-0.55, -10.5, 0.78))  # the car slid in backwards: its tail lies in the deep, its nose has caught on a sunken trunk, one headlight looks out over the water


# --- Nodes --------------------------------------------------------------------------------------------------

class Nodes:
    """A material's tree with the few calls this file needs."""
    def __init__(self, tree):
        self.t = tree

    def add(self, kind, **inputs):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in inputs.items():
            self.put(n.inputs[k.replace("_", " ")], v)
        return n

    def put(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, socket)
        else:
            if socket.type == "RGBA":
                v = (*v, 1)[:4] if isinstance(v, tuple) else (v, v, v, 1)
            socket.default_value = v

    def calc(self, op, *values):
        n = self.add("Math")
        n.operation = op
        for s, v in zip(n.inputs, values):
            self.put(s, v)
        return n.outputs[0]

    def ramp(self, v, a, b, lo=0.0, hi=1.0):
        n = self.add("MapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for k, x in enumerate((v, a, b, lo, hi)):
            self.put(n.inputs[k], x)
        return n.outputs[0]

    def mix(self, f, a, b, kind="MIX"):
        n = self.add("MixRGB")
        n.blend_type = kind
        for s, v in zip(n.inputs, (f, a, b)):
            self.put(s, v)
        return n.outputs[0]

    def here(self):
        """The place in the shore's own frame, whatever object it lies on: photographs and the shape under them stay together."""
        n = self.add("TexCoord")
        n.object = bpy.data.objects.get("KIYI")
        return n.outputs["Object"]

    def noise(self, scale, detail=5.0, at=None):
        n = self.add("TexNoise", Scale=scale, Detail=detail)
        self.put(n.inputs["Vector"], at or self.here())
        return n.outputs[0]

    def attribute(self, name):
        n = self.add("Attribute")
        n.attribute_name = name
        return n.outputs["Fac"]


def fresh(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Nodes(m.node_tree)


def picture(path, data=False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im


def mud_maps(n, kaynak, size, name="brown_mud_03"):
    folder = kaynak / "materials" / name
    at = n.add("VectorMath")
    at.operation = "SCALE"
    n.put(at.inputs[0], n.here())
    at.inputs["Scale"].default_value = 1 / size
    out = {}
    for k, other in (("diff", "Color"), ("rough", "Roughness"), ("disp", "Displacement")):  # Poly Haven's names, ambientCG's names
        x = n.add("TexImage", Vector=at.outputs[0])
        x.image, x.projection, x.projection_blend = picture(next(iter([*folder.glob(f"*_{k}_4k.*"), *folder.glob(f"*_{other}.jpg")])), k != "diff"), "BOX", 0.3
        out[k] = x.outputs[0]
    return out


# --- The shoes ----------------------------------------------------------------------------------------------

class Shoe:
    """One scan: its mesh wet and muddied, the level of the water in it, the shape of its sole."""
    def __init__(self, name, kaynak):
        self.name = name
        with bpy.data.libraries.load(str(kaynak / f"models/ayakkabilar/{name}.blend"), link=False) as (src, dst):
            dst.objects = list(src.objects)
        self.me = dst.objects[0].data
        co = np.empty((len(self.me.vertices), 3))
        self.me.vertices.foreach_get("co", co.ravel())
        self.co, self.tall = co, co[:, 2].max()
        self.tree = BVHTree.FromPolygons([Vector(p) for p in co], [p.vertices for p in self.me.polygons])
        for m in self.me.materials:
            drench(m, name, kaynak)
        self.sole()
        self.filled()

    def sole(self, cell=0.003):
        """How high the sole hangs over the level it stands on, seen from below."""
        x, y = np.arange(-0.10, 0.1001, cell), np.arange(-0.18, 0.1801, cell)
        up = Vector((0, 0, 1))
        h = np.full((len(x), len(y)), 1.0)
        for i, a in enumerate(x):
            for j, b in enumerate(y):
                p = self.tree.ray_cast(Vector((a, b, -0.05)), up, 0.20)[0]
                if p is not None:
                    h[i, j] = p.z
        self.x, self.y, self.under = x, y, h

    def filled(self):
        """The black water in it: at the height of the lowest place of its rim a level cut from wall to wall."""
        self.water = None
        if self.name in ("carik", "gelin"):  # straw in the first, the other lies open
            return
        heel, best = Vector((0, -0.055 * np.ptp(self.co[:, 1]) / 0.29, 0)), None
        for z in np.arange(0.030, self.tall, 0.003):
            ring = []
            for k in range(72):
                a = 2 * math.pi * k / 72
                p = self.tree.ray_cast(heel + Vector((0, 0, z)), Vector((math.cos(a), math.sin(a), 0)), 0.20)[0]
                if p is None:
                    break
                ring.append(p)
            if len(ring) < 72:
                if best:
                    break
                continue
            best = ring
        if best is None:
            print("SU YOK", self.name)
            return
        r = np.array([(p.x, p.y) for p in best]) - np.array(heel.xy)
        far = np.linalg.norm(r, axis=1)
        far = np.minimum(far, 1.6 * np.median(far))  # not out through a torn seam
        r = r / np.linalg.norm(r, axis=1)[:, None] * (far + 0.002)[:, None]
        z = best[0].z - 0.004
        me = bpy.data.meshes.new(f"su_{self.name}")
        me.from_pydata([(heel.x, heel.y, z), *((heel.x + a, heel.y + b, z) for a, b in r)], [], [(0, 1 + k, 1 + (k + 1) % 72) for k in range(72)])
        me.materials.append(black_water())
        self.water = me
        print("SU", self.name, "yükseklik", round(float(z), 3), "genişlik", np.ptp(r, axis=0).round(3), flush=True)


def drench(m, name, kaynak):
    """The scan's own colour, wet through: darker, shining unevenly, mud drawn up from below and silt dried on the top."""
    n = Nodes(m.node_tree)
    skin = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED") if any(x.type == "BSDF_PRINCIPLED" for x in m.node_tree.nodes) else None
    source = None
    if skin and skin.inputs["Base Color"].links:
        source = skin.inputs["Base Color"].links[0].from_socket
    if source is None:
        x = next((x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and "nor" not in x.image.name.lower()), None)
        if x:
            source = x.outputs[0]
        else:
            v = n.add("VertexColor")
            v.layer_name = "Color"
            source = v.outputs[0]
    wet = {"gelin": (0.66, 0.68, 0.64), "carik": (0.34, 0.28, 0.22), "ziyaretci": (0.70, 0.67, 0.62), "batik": (0.34, 0.31, 0.28)}.get(name, (0.66, 0.65, 0.62))
    here = n.add("TexCoord").outputs["Object"]
    own = n.add("ObjectInfo").outputs["Random"]
    at = n.add("VectorMath")
    n.put(at.inputs[0], here)
    n.put(at.inputs[1], n.add("CombineXYZ", X=n.calc("MULTIPLY", own, 37.0), Y=n.calc("MULTIPLY", own, 91.0)).outputs[0])
    at = at.outputs[0]
    patches, fine = n.noise(17.0, 6.0, at), n.noise(140.0, 4.0, at)
    if name == "lastik":  # the rubber shoe of every village: moulded after a sewn one, seams and bow and all
        grey = n.add("HueSaturation", Color=source, Saturation=0.0).outputs[0]
        leather = n.mix(0.25, (0.010, 0.010, 0.011), n.mix(1.0, grey, (0.05, 0.05, 0.05), "MULTIPLY"))
        rough = n.ramp(patches, 0.35, 0.70, 0.22, 0.50)
    else:
        old = n.add("HueSaturation", Color=source, Saturation=0.48, Value=n.calc("ADD", 0.78, n.calc("MULTIPLY", own, 0.40))).outputs[0]
        leather = n.mix(1.0, old, wet, "MULTIPLY")
        rough = n.ramp(patches, 0.38, 0.68, *((0.40, 0.66) if name == "bot" else (0.20, 0.52)))
    mud = mud_maps(n, kaynak, 0.7)
    dirt = n.mix(1.0, mud["diff"], (0.30, 0.27, 0.24), "MULTIPLY")
    height = n.add("SeparateXYZ", Vector=here).outputs[2]
    line = n.calc("ADD", SINK.get(name, 0.0) + 0.004, n.calc("MULTIPLY", patches, 0.050))  # how high it has stood in the mud, here and there
    low = n.ramp(n.calc("SUBTRACT", line, height), -0.010, 0.006)
    facing = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2]
    settled = n.calc("MULTIPLY", n.ramp(facing, 0.35, 0.95), n.ramp(n.calc("ADD", patches, n.calc("MULTIPLY", fine, 0.35)), 0.66, 0.80, 0.0, 0.62))
    cover = n.calc("MAXIMUM", n.calc("MULTIPLY", low, n.ramp(fine, 0.30, 0.50, 0.55, 1.0)), settled)
    b = n.add("BsdfPrincipled", Base_Color=n.mix(cover, leather, dirt), Roughness=n.mix(cover, rough, 0.62))
    b.inputs["Specular IOR Level"].default_value = 0.55
    bump = n.add("Bump", Height=n.calc("ADD", n.calc("MULTIPLY", cover, 0.8), n.calc("MULTIPLY", fine, 0.25)), Distance=0.0012, Strength=0.8)
    if skin and skin.inputs["Normal"].links:
        n.put(bump.inputs["Normal"], skin.inputs["Normal"].links[0].from_socket)
    n.put(b.inputs["Normal"], bump.outputs[0])
    out = next((x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"), None) or n.add("OutputMaterial")
    n.put(out.inputs[0], b.outputs[0])


def black_water():
    m = bpy.data.materials.get("KIYI_kara_su")
    if m:
        return m
    m, n = fresh("KIYI_kara_su")
    wave = n.add("Bump", Height=n.noise(26.0, 2.0), Distance=0.0010, Strength=0.5)
    b = n.add("BsdfPrincipled", Base_Color=(0.004, 0.005, 0.005), Roughness=0.03, Normal=wave.outputs[0])
    b.inputs["IOR"].default_value = 1.33
    n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
    return m


def clear_water():
    """Shallow water on mud: the ground shows through it, and at a low look it mirrors the fog and those who stand in it."""
    m = bpy.data.materials.get("KIYI_sig_su")
    if m:
        return m
    m, n = fresh("KIYI_sig_su")
    wave = n.add("Bump", Height=n.noise(7.0, 3.0), Distance=0.0055, Strength=0.55).outputs[0]
    edge = n.ramp(n.attribute("derin"), 0.0, 0.0130)  # 0 as well where a mesh has no depth: see `deep`
    edge = n.calc("MAXIMUM", edge, n.ramp(n.add("ObjectInfo").outputs["Object Index"], 0.0, 1.0))
    mix = n.add("MixShader", Fac=n.calc("MULTIPLY", edge, n.add("Fresnel", IOR=1.75, Normal=wave).outputs[0]))
    n.put(mix.inputs[1], n.add("BsdfTransparent", Color=n.mix(edge, (1.0, 1.0, 1.0), (0.62, 0.66, 0.60))).outputs[0])
    n.put(mix.inputs[2], n.add("BsdfAnisotropic", Color=(1.0, 1.0, 1.0), Roughness=0.09, Normal=wave).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], mix.outputs[0])
    return m


# --- Who stands where ---------------------------------------------------------------------------------------

def congregation():
    """The places: kind, x, y, turn, size, the dead one in it, how tall and how far turned. Three rows, a free way in the middle."""
    rnd = random.Random(SEED)
    files = [-f for f in reversed(FILES)] + list(FILES)
    places = {}
    for r, y in enumerate(ROWS):
        for k, (who, shoes, look) in enumerate(PEOPLE):
            x = LAMP.x + (files[k] - LAMP.x) * (y - LAMP.y) / (ROWS[0] - LAMP.y) + rnd.gauss(0, 0.012)
            places[k, r] = [shoes[r], x, y + rnd.gauss(0, 0.05), rnd.gauss(0, 0.08), rnd.uniform(0.94, 1.05), who, (1.04, 1.0, 1.02, 1.0, 1.05, 0.98)[k], look]
    out = list(places.values())
    for k, r, kind, size, who, beside in CHILDREN:  # a child holds on to somebody
        _, x, y, turn, *_ = places[k, r]
        out.append([kind, x + beside, y - 0.10, turn + 0.10, size, who, 0.64, 0.5 if beside > 0.41 else -0.4])
    return out


def pairs(places):
    """Every single shoe: kind, x, y, heading of the toe, mirrored, size. The toes point to the water, -y."""
    rnd = random.Random(SEED + "-cift")
    for kind, x, y, turn, size, *_ in places:
        gap = {"carik": 0.068}.get(kind, 0.074) * size
        for left in ((True,) if kind == "gelin" else (True, False)):
            s = 1 if left else -1
            yield kind, x + s * (gap + rnd.uniform(0, 0.012)), y + rnd.gauss(0, 0.014), math.pi + turn + s * 0.12 + rnd.gauss(0, 0.05), left, size


def frame_of(x, y, heading, left, size):
    """Both feet from the one that was scanned: the other is its mirror picture."""
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Diagonal((size * (1 if left else -1), size, size, 1))


def stand(col, shoes, places, ground):
    """Sets them on any ground: `ground(x, y)` gives its height."""
    out = []
    for k, (kind, x, y, heading, left, size) in enumerate(pairs(places)):
        s = shoes[kind]
        d = Vector((-math.sin(heading), math.cos(heading)))
        toe, heel = (ground(x + d.x * a, y + d.y * a) for a in (0.09 * size, -0.09 * size))
        place = frame_of(x, y, heading, left, size)
        place = Matrix.Translation((0, 0, (toe + heel) / 2 - SINK[kind])) @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Rotation(math.atan2(toe - heel, 0.18 * size) + HEEL.get(kind, 0.0), 4, "X") @ Matrix.Rotation(0.035 * math.sin(7.3 * k), 4, "Y") @ Matrix.Rotation(heading, 4, "Z").inverted() @ Matrix.Translation((-x, -y, 0)) @ place
        ob = bpy.data.objects.new(f"KIYI_ayakkabi_{k:02d}_{kind}", s.me)
        lean = Matrix.Identity(4)
        lean[0][2], lean[1][2] = 0.22 * math.sin(5.1 * k + 1), 0.16 * math.sin(3.3 * k)
        ob.matrix_world = place @ lean
        col.objects.link(ob)
        out.append(ob)
        if s.water:
            su = bpy.data.objects.new(f"KIYI_ayakkabi_{k:02d}_su", s.water)
            level = place.copy()
            level = Matrix.Translation(level @ Vector((0, 0, 0))) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Diagonal((size * (1 if left else -1), size, size, 1))  # water stays level
            su.matrix_world = level
            col.objects.link(su)
    return out


def those_who_stand(col, kaynak, places, ground):
    """The dead themselves: nothing of them is seen but what they keep from the light."""
    with bpy.data.libraries.load(str(kaynak / "models/golgeler/golgeler.blend"), link=False) as (src, dst):
        dst.meshes = [m for m in src.meshes if m.startswith("golge_")]
    kinds = {m.name.split("_")[1]: m for m in dst.meshes}
    for k, (_, x, y, turn, _, who, tall, look) in enumerate(places):
        ob = bpy.data.objects.new(f"KIYI_golge_{k:02d}", kinds[who])
        ob.matrix_world = Matrix.Translation((x, y + 0.10, ground(x, y) + 0.01)) @ Matrix.Rotation(turn + look, 4, "Z") @ Matrix.Scale(tall, 4)
        ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_volume_scatter = False
        col.objects.link(ob)


# --- A piece of shore to see them on -------------------------------------------------------------------------

def deep(col, me):
    """Water that is deep up to its edge."""
    ob = bpy.data.objects.new(me.name, me)
    ob.pass_index = 1
    col.objects.link(ob)


def grid_mesh(col, name, X, Y, Z, material, point=None, there=None):
    """A sheet through a grid of points, with what each of them knows; `there` says which cells are laid."""
    me, (r, c) = bpy.data.meshes.new(name), Z.shape
    i, j = np.mgrid[0:r - 1, 0:c - 1]
    quads = np.stack([i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1], -1).reshape(-1, 4)
    if there is not None:
        quads = quads[there.ravel()]
    me.vertices.add(Z.size)
    me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    for key, value in (point or {}).items():
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", np.asarray(value, np.float32).ravel())
    me.update(calc_edges=True)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def scan_height(path, size, res=1024):
    im = bpy.data.images.load(str(path))
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, im.channels)[..., 0]
    bpy.data.images.remove(im)
    k = w // res
    px = px[:res * k, :res * k].reshape(res, k, res, k).mean((1, 3))
    lo, hi = np.percentile(px, (2, 98))
    px = np.clip((px - lo) / (hi - lo), 0, 1) - 0.5
    return lambda x, y: px[(np.asarray(y) / size * res).astype(int) % res, (np.asarray(x) / size * res).astype(int) % res]


class Land:
    """How the shore lies before anybody has set a foot on it. `lie(x, y)` is the shape of the land itself."""
    def __init__(self, kaynak, lie=None):
        self.lie = lie or (lambda a, b: SLOPE * np.asarray(b))
        # smooth silt that the lake has laid down, and clods where the bank shows through it
        self.silt = scan_height(kaynak / "materials/damp_sand/damp_sand_disp_4k.png", SILT)
        self.clod = scan_height(kaynak / "materials/brown_mud_03/brown_mud_03_disp_4k.png", CLOD)

    def base(self, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return self.lie(a, b) + 0.045 * (fbm(a * 0.7, b * 0.8, 11, 3) - 0.5) + 0.010 * (fbm(a * 4, b * 4, 12, 3) - 0.5)

    def patch(self, a, b):
        """Where the clods are."""
        return smooth_step(0.56, 0.72, fbm(a * 0.85, b * 1.1, 21, 4) + 0.030 * (np.minimum(b, 6.0) - 2.0))

    def relief(self, a, b, base, patch):
        return base + 0.0026 * self.silt(a, b) + patch * (0.007 + 0.016 * self.clod(a, b))

    def sheet(self, a, b, base):
        """What the lake has left behind: water as thin as a coin in every hollow, thinner the higher the shore."""
        s = base + 0.0028 * smooth_step(4.6, 0.6, b) - 0.0052 + 0.0170 * (fbm(a * 1.25, b * 1.7, 31, 4) - 0.5)
        return s - 0.013 * np.exp(-((a - 0.02) / 0.40) ** 2) * smooth_step(0.55, 0.95, b)  # the free way lies a finger higher: his prints stay clear of it

    def wet(self, z, base, sheet, pool=0.0):
        return np.clip(smooth_step(0.003, -0.001, z - sheet) + smooth_step(LAKE_Z + 0.05, LAKE_Z, z) + 0.9 * pool + 0.55 * smooth_step(0.02, -0.03, z - base - 0.006), 0, 1)


def seam(x, y):
    """How far inside the strip a point lies, along a border that wanders: at 0.20 m the strip and the land round it pass through each other."""
    x0, x1, y0, y1 = STRIP
    return np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) + 0.16 * (fbm(x * 2.3, y * 2.3, 15, 4) - 0.5)


def mud_material(kaynak):
    """Two scans of mud, soaked where `islak` says so; where `yaprak` says so the wood's rotten leaves lie on it."""
    m = bpy.data.materials.get("KIYI_camur")
    if m:
        return m
    m, n = fresh("KIYI_camur")
    fine, rough = mud_maps(n, kaynak, SILT, "damp_sand"), mud_maps(n, kaynak, CLOD)
    where = n.attribute("kesek")
    grey = n.mix(where, n.add("HueSaturation", Color=fine["diff"], Saturation=0.30, Value=0.80).outputs[0], n.add("HueSaturation", Color=rough["diff"], Saturation=0.45, Value=1.10).outputs[0])
    soaked = n.ramp(n.calc("ADD", n.attribute("islak"), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(4.0), 0.5), 1.1)), 0.15, 0.70)
    colour = n.mix(soaked, n.mix(1.0, grey, (0.52, 0.50, 0.46), "MULTIPLY"), n.mix(1.0, grey, (0.30, 0.295, 0.275), "MULTIPLY"))
    # where the lake licks the mud it is nearly as dark as the lake, and what lies under the water sinks into its peat
    high = n.calc("ADD", n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], LAKE_Z), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(9.0), 0.5), 0.014))
    colour = n.mix(1.0, colour, n.mix(n.ramp(high, -0.030, 0.002), (0.05, 0.05, 0.045), n.mix(n.ramp(high, 0.0, 0.030), (0.42, 0.42, 0.42), (1.0, 1.0, 1.0))), "MULTIPLY")
    dull = n.mix(soaked, n.mix(where, 0.42, n.calc("MULTIPLY", rough["rough"], 0.75)), 0.09)
    height, strong = n.mix(where, fine["disp"], rough["disp"]), n.ramp(soaked, 0.4, 1.0, 1.0, 0.25)
    leaf = mud_maps(n, kaynak, LEAF, "decay_leaves")
    lies = n.ramp(n.calc("ADD", n.attribute("yaprak"), n.calc("MULTIPLY", n.calc("SUBTRACT", leaf["disp"], 0.5), 0.9)), 0.44, 0.56)  # the highest leaves reach out furthest over the mud
    brown = n.mix(1.0, n.add("HueSaturation", Color=leaf["diff"], Saturation=0.55).outputs[0], (0.34, 0.31, 0.28), "MULTIPLY")
    # a film of water stands on the soaked places and lies smooth over the grain
    b = n.add("BsdfPrincipled", Base_Color=n.mix(lies, colour, brown), Roughness=n.mix(lies, dull, n.calc("MULTIPLY", leaf["rough"], 0.70)))
    b.inputs["Specular IOR Level"].default_value = 0.5
    grainy = n.add("Bump", Height=n.mix(lies, height, leaf["disp"]), Distance=0.006, Strength=n.mix(lies, strong, 1.0))
    n.put(b.inputs["Normal"], grainy.outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
    return m


def steps_of_his():
    """The prints of his own boots: side by side in the free place, then one after the other into the wood."""
    out = [(0.085, ROWS[0], math.pi - 0.10, True), (-0.085, ROWS[0] + 0.01, math.pi + 0.10, False)]
    y, left = ROWS[0] + 0.42, True
    while y < 5.2:
        out.append(((0.085 if left else -0.085) + 0.05 * math.sin(y * 1.3), y, -0.08 if left else 0.08, not left))
        y, left = y + 0.62, not left
    return out


def shore(col, kaynak, shoes, places, land=None):
    """The strip of mud at the water, pressed by every shoe and by his boots."""
    alone, land = land is None, land or Land(kaynak)
    x, y = np.arange(STRIP[0], STRIP[1], STEP), np.arange(STRIP[2], STRIP[3], STEP)
    X, Y = np.meshgrid(x, y, indexing="ij")
    B, patch = land.base(X, Y), land.patch(X, Y)
    Z = land.relief(X, Y, B, patch)
    level = lambda a, b: float(land.base(np.array([a]), np.array([b]))[0])

    def under_sole(s, px, py, heading, left, size, r=0.24):
        i0, i1, j0, j1 = (int(np.clip(v, 0, n)) for v, n in (((px - r - x[0]) / STEP, len(x)), ((px + r - x[0]) / STEP, len(x)), ((py - r - y[0]) / STEP, len(y)), ((py + r - y[0]) / STEP, len(y))))
        P, Q = X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py
        c, t = math.cos(-heading), math.sin(-heading)
        a, b = (P * c - Q * t) / size * (1 if left else -1), (P * t + Q * c) / size
        ia, ib = np.round((a - s.x[0]) / 0.003).astype(int), np.round((b - s.y[0]) / 0.003).astype(int)
        ok = (ia >= 0) & (ia < len(s.x)) & (ib >= 0) & (ib < len(s.y))
        h = np.where(ok, s.under[np.clip(ia, 0, len(s.x) - 1), np.clip(ib, 0, len(s.y) - 1)], 1.0) * size
        return i0, i1, j0, j1, h

    def press(s, px, py, heading, left, size, z0, deep):
        i0, i1, j0, j1, h = under_sole(s, px, py, heading, left, size)
        if h.size == 0:
            return
        part = Z[i0:i1, j0:j1]
        under = h < deep
        part[under] = np.minimum(part[under], z0 + h[under])
        body = blur((h < 0.05).astype(float), 3)
        rim = np.clip(blur(body, 4) - body, 0, 1) * 1.6
        part += rim * (0.016 + 0.045 * np.clip(fbm(X[i0:i1, j0:j1] * 23, Y[i0:i1, j0:j1] * 23, 41, 3) - 0.35, 0, 1))  # what the weight has pushed out

    iz = np.load(kaynak / "models/ayak_izi_hoppenstett/iz.npy")  # the scan of a boot's print in soil, 2 mm a step, toe towards +y
    low = blur(iz, 5)
    iz = 0.80 * np.clip(low, -0.013, 0.002) + 0.70 * np.clip(iz - low, -0.004, 0.003)

    def step_into(px, py, heading, left):
        """One print of his boot, as deep and as torn as the earth of the scan had kept it."""
        r = 0.21
        i0, i1, j0, j1 = (int(np.clip(v, 0, n)) for v, n in (((px - r - x[0]) / STEP, len(x)), ((px + r - x[0]) / STEP, len(x)), ((py - r - y[0]) / STEP, len(y)), ((py + r - y[0]) / STEP, len(y))))
        P, Q = X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py
        c, q = math.cos(-heading), math.sin(-heading)
        a, b = (P * c - Q * q) * (1 if left else -1), P * q + Q * c
        u, v = np.clip(a / 0.002 + iz.shape[0] / 2, 0, iz.shape[0] - 1.01), np.clip(b / 0.002 + iz.shape[1] / 2, 0, iz.shape[1] - 1.01)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        h = (iz[i, j] * (1 - u) + iz[i + 1, j] * u) * (1 - v) + (iz[i, j + 1] * (1 - u) + iz[i + 1, j + 1] * u) * v
        torn = 0.22 * (fbm(X[i0:i1, j0:j1] * 14, Y[i0:i1, j0:j1] * 14, 52, 3) - 0.5)
        inside = smooth_step(1.0, 0.74, (np.abs(a / 0.074) ** 3 + np.abs(b / 0.172) ** 3) ** (1 / 3) + torn)  # further out his weight had moved nothing
        ground = blur(Z[i0:i1, j0:j1], 6)
        lip = 0.0045 * smooth_step(0.05, 0.45, inside) * smooth_step(0.95, 0.55, inside)  # the mud his weight has pushed out stands round it
        Z[i0:i1, j0:j1] = Z[i0:i1, j0:j1] * (1 - inside) + (ground + h) * inside + lip
        sole = smooth_step(1.0, 0.8, np.hypot(a / 0.050, b / 0.145))
        pool[i0:i1, j0:j1] = np.maximum(pool[i0:i1, j0:j1], 0.95 * smooth_step(0.4, 0.9, inside))
        trod[i0:i1, j0:j1] = np.maximum(trod[i0:i1, j0:j1], inside)
        return float((ground * sole).sum() / sole.sum()) - 0.0045

    pool, still, trod = np.zeros_like(Z), np.full_like(Z, -1.0), np.zeros_like(Z)
    for cx, cy, long, wide, turn, down in POOLS:
        a, b = (X - cx) * math.cos(turn) + (Y - cy) * math.sin(turn), -(X - cx) * math.sin(turn) + (Y - cy) * math.cos(turn)
        d = np.hypot(a / long, b / wide) + 0.9 * (fbm(X * 3.1 + cx, Y * 3.1, 13, 3) - 0.5)
        z0 = level(cx, cy) - down
        d += 0.35 * (fbm(X * 11 + cx, Y * 11, 14, 4) - 0.5)
        hollow = smooth_step(1.55, 0.45, d)
        Z = Z * (1 - hollow) + (np.minimum(Z, z0 - 0.012 + 0.35 * (Z - B))) * hollow
        pool = np.maximum(pool, 0.75 * smooth_step(1.6, 0.9, d))
        still[d < 1.5] = z0
    for kind, px, py, heading, left, size in pairs(places):
        press(shoes[kind], px, py, heading, left, size, level(px, py) - SINK[kind], SINK[kind] + 0.004)
    prints = []
    for px, py, heading, left in steps_of_his():
        prints.append((px, py, heading, step_into(px, py, heading, left)))
    sheet = np.maximum(land.sheet(X, Y, B), still) - 0.022 * trod  # his steps are minutes old: the lake has not risen in them yet
    into = np.ones_like(Z) if alone else seam(X, Y)
    grid_mesh(col, "KIYI_camur", X, Y, Z - 0.030 * smooth_step(0.20, 0.02, into), mud_material(kaynak), {"kesek": patch, "islak": land.wet(Z, B, sheet, pool)})
    for k, (px, py, heading, z0) in enumerate(prints):  # the lake has seeped into heel and ball; the arch between them stays above it
        c, t = math.cos(heading), math.sin(heading)
        film = bpy.data.meshes.new(f"KIYI_iz_su_{k}")
        film.from_pydata([(px + a * c - b * t, py + a * t + b * c, z0 + SLOPE * (a * t + b * c)) for a, b in ((-0.062, -0.155), (0.062, -0.155), (0.062, 0.155), (-0.062, 0.155))], [], [(0, 1, 2, 3)])
        film.materials.append(clear_water())
        deep(col, film)
    grid_mesh(col, "KIYI_su_tabakasi", X[::3, ::3], Y[::3, ::3], sheet[::3, ::3], clear_water(), {"derin": ((sheet - Z) * smooth_step(0.10, 0.26, into))[::3, ::3]})
    top = lambda a, b: float(Z[int(np.clip(round((a - x[0]) / STEP), 0, len(x) - 1)), int(np.clip(round((b - y[0]) / STEP), 0, len(y) - 1))])
    return level, top


def hair(col, place, top):
    """Long black hair wells out of the bride's shoe, falls over its edge and finds its way down to the water, in wet locks."""
    rnd = np.random.default_rng(7)
    near = -1 if (place @ Vector((-0.05, 0, 0))).x < (place @ Vector((0.05, 0, 0))).x else 1  # the side of the shoe next to the free way
    points = [np.array(place @ Vector((near * a, b, c))) for a, b, c in ((-0.004, 0.030, 0.026), (0.002, 0.000, 0.042), (0.014, -0.030, 0.064), (0.040, -0.040, 0.062), (0.062, -0.040, 0.030))]
    x, y = points[-1][:2]
    for dx, dy in ((-0.050, -0.045), (-0.080, -0.060), (-0.095, -0.015), (-0.090, -0.035), (-0.095, -0.045), (-0.105, 0.010), (-0.100, 0.005), (-0.085, -0.045), (-0.050, -0.090), (0.00, -0.13), (0.03, -0.16)):
        x, y = x + dx, y + dy
        points.append(np.array((x, y, 0.0)))
    points = np.array(points)
    laid = 5  # from this point on it lies on the ground
    N = 90
    along = np.linspace(0, len(points) - 1, N)

    def curve(p):  # Catmull-Rom through the points
        i = np.clip(along.astype(int), 0, len(p) - 2)
        t = (along - i)[:, None]
        g = lambda k: p[np.clip(i + k, 0, len(p) - 1)]
        return 0.5 * (2 * g(0) + (g(1) - g(-1)) * t + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * t ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * t ** 3)

    lines = []

    def lay(way, height):
        """Down on to the mud or the water, whichever is higher; what still hangs in the air sinks to it softly."""
        out = way.copy()
        for k, u in enumerate(along):
            down = np.clip((u - (laid - 1.2)) / 1.2, 0, 1)
            floor = max(top(out[k, 0], out[k, 1]), LAKE_Z) + 0.0015 + height
            out[k, 2] = max(out[k, 2] * (1 - down) + floor * down, floor) if u > laid - 1.2 else out[k, 2]
        return out

    tangle = lambda c, k, size: np.stack([fbm(c[:, 0] * size + 7 * k, c[:, 1] * size + 3 * k, 60 + q, 2) - 0.5 for q in (0, 1)], -1)
    for lock in range(21):
        if lock % 3 == 0:  # three thin locks lie together, seven such run side by side and part
            away = np.cumsum(rnd.normal(0, 0.013, (len(points), 2)), axis=0) * np.linspace(0, 1.5, len(points))[:, None]
            away[:, 1] += (lock / 9 - 1) * 0.022 * np.clip(np.arange(len(points)) - 4, 0, 4)
        drift = away + np.cumsum(rnd.normal(0, 0.0022, (len(points), 2)), axis=0)
        p = points.copy()
        p[:, :2] += drift + rnd.normal(0, 0.004, 2)
        p[:laid, 2] += rnd.normal(0, 0.003)
        mid = curve(p)
        end = rnd.uniform(0.62, 1.0) if lock > 11 else 1.0
        way = np.gradient(mid[:, :2], axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
        across = np.stack([-way[:, 1], way[:, 0]], -1)
        s = np.linspace(0, 1, N)
        wide = rnd.uniform(0.0022, 0.0042) * (0.65 + 0.35 * np.sin(s * rnd.uniform(9, 17) + rnd.uniform(0, 6))) * (1 - 0.75 * smooth_step(end - 0.25, end, s))
        for _ in range(48):
            r, high = rnd.normal(0, 0.55), abs(rnd.normal(0, 0.5))
            twist = r * np.cos(s * 6.0 + lock) + 0.3 * high * np.sin(s * 6.0 + lock)
            strand = mid.copy()
            strand[:, :2] += across * (twist * wide * (1.0 + 1.6 * s))[:, None]
            strand[:, :2] += tangle(mid, rnd.normal(0, 0.12) + lock, 26.0) * 0.020 * smooth_step(0.30, 0.55, s)[:, None] + tangle(mid, rnd.uniform(0, 9), 60.0) * 0.0035 * smooth_step(0.25, 0.5, s)[:, None]
            strand = lay(strand, 0.0028 * high)
            stop = int(N * np.clip(end * rnd.uniform(0.90, 1.0), 0, 1))
            grid = np.linspace(0, stop - 1, N)
            lines.append(np.stack([np.interp(grid, np.arange(N), strand[:, c]) for c in range(3)], -1))
    for _ in range(260):  # single hairs that stuck where they fell
        p = points.copy()
        p[:, :2] += np.cumsum(rnd.normal(0, 0.021, (len(points), 2)), axis=0) * np.linspace(0, 1.6, len(points))[:, None]
        lines.append(lay(curve(p), 0.0))
    data = bpy.data.hair_curves.new("KIYI_sac")
    data.add_curves([N] * len(lines))
    data.points.foreach_set("position", np.array(lines, np.float32).ravel())
    data.points.foreach_set("radius", np.tile(np.linspace(0.00020, 0.00011, N), len(lines)).astype(np.float32))
    m, n = fresh("KIYI_sac")
    # black, wet and full of mud: a glint here and there, never a bright bar
    b = n.add("BsdfHairPrincipled", Color=(0.010, 0.008, 0.007), Roughness=0.36, Radial_Roughness=0.45, Coat=0.0, IOR=1.45)
    some = n.ramp(n.noise(45.0, 3.0), 0.40, 0.66, 0.10, 0.85)
    mix = n.add("MixShader", Fac=some)
    n.put(mix.inputs[1], n.add("BsdfDiffuse", Color=(0.006, 0.005, 0.0045)).outputs[0])
    n.put(mix.inputs[2], b.outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], mix.outputs[0])
    data.materials.append(m)
    col.objects.link(bpy.data.objects.new("KIYI_sac", data))


def only(name, objects, state):
    """A collection for light linking: only these, or all but these."""
    c = bpy.data.collections.new(name)
    for o in objects:
        c.objects.link(o)
    for link in c.collection_objects:
        link.light_linking.link_state = state
    return c
