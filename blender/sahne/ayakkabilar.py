"""D1, the lake shore: the shoes of the dead (docs/HIKAYE.md §3.10, docs/ODALAR.md D1).

What the visitor sees first when he comes out of the lake: three straight rows of shoes on the mud, the way a
congregation stands, every toe to the water and so to him. They are empty and full of black water. One headlight of his
car still burns just above the lake behind him, and in its light every pair of the front row throws the shadow of the one
who stands in it, over the mud and up on the fog that hangs behind like a curtain; the shadows of the other rows merge
into theirs. In the front row one place is free: there stand only the prints of his own boots, turned to the bride's shoe
beside it, and they go on into the wood, before him.

The shoes are real scans (blender/kaba/ayakkabi_yap.py). blender/kaba/kiyi.py builds the shore round them and calls
`shore()` for the strip of mud they stand in, then `stand()`, `hair()` and `those_who_stand()`. Everything is in metres in
the frame of the Empty KIYI: +y from the water up the road, the lake's surface at LAKE_Z.
"""
import heapq
import itertools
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
ROWS = (1.00, 1.78, 2.56)  # metres from the water
LAKE_Z = 0.020
# standing water in the mud: middle, half length, half width, turn, how far under the ground round it
POOLS = ((0.42, 2.18, 0.30, 0.17, 0.35, 0.017), (-1.45, 1.42, 0.34, 0.13, -0.2, 0.016), (1.62, 1.52, 0.36, 0.14, 0.15, 0.017), (-0.35, 3.60, 0.55, 0.24, 0.3, 0.020), (2.7, 3.2, 0.7, 0.25, -0.2, 0.022))
TRODDEN, CLOD, LEAF = 1.30, 1.30, 2.0  # metres the scans really cover: mud trodden flat, mud in clods, rotten leaves
BENT = 1.2, 0.33     # over the whole shore the scans are drawn a little aside, here so far and there so far, that no clod is seen to come back every 1.3 m
STEP = 0.0045        # metres between the points of the mud, and of the scans of what water has left in it (kiyi_yap.py, TIDE)
LAPPED = 1.0, 0.5    # metres from one laid patch of scanned ripples to the next; how high they stand against the scan: higher, the low lamp made waves of a sea out of them
# where the black water out of the shoes has run back to the lake, a tree of rills to each half of the congregation: middle, turn, mirrored. The empty place has sent none.
RILLS = ((-2.25, 1.50, 0.06, False), (2.24, 1.46, -0.05, True))
HERS = -1.35  # the bride's one shoe does not look at the lake as all others do: its toe points to the empty place
# the way her hair lies, metres from where it comes down beside the shoe: the water that ran out with it went along the leather, round the toe and down to the lake;
# and the way it has gone when he looks back, after him
FLOW = (-0.012, -0.030), (-0.035, -0.085), (-0.075, -0.150), (-0.125, -0.225), (-0.180, -0.310), (-0.240, -0.400), (-0.310, -0.490), (-0.390, -0.580), (-0.480, -0.670), (-0.590, -0.760), (-0.730, -0.830)
AFTER = (-0.045, 0.02), (-0.11, 0.07), (-0.18, 0.17), (-0.26, 0.28), (-0.32, 0.41), (-0.42, 0.53), (-0.53, 0.62), (-0.62, 0.74), (-0.68, 0.88), (-0.76, 1.00), (-0.87, 1.10)
LOCKS, TRESSES, STRANDS = 104, 8, (16000, 120)  # her hair: wet it hangs together in so many locks, and these in tresses; how many strands, of how many points
# the edge of the sole in the scan of a boot's print (models/ayak_izi_hoppenstett), from the heel to the toe: metres from its middle, how far it reaches to the left and to the right
SOLE = ((-0.127, -0.012, -0.008), (-0.118, -0.034, 0.014), (-0.105, -0.044, 0.024), (-0.081, -0.052, 0.030), (-0.049, -0.048, 0.031), (-0.025, -0.041, 0.034), (-0.001, -0.039, 0.042),
        (0.023, -0.044, 0.051), (0.055, -0.048, 0.057), (0.083, -0.047, 0.057), (0.115, -0.041, 0.052), (0.135, -0.030, 0.044), (0.148, -0.012, 0.028), (0.155, 0.006, 0.010))
TROD = 0.034, 0.025  # so deep a grown man sinks into mud as wet as this, and so high the lake has seeped into his print since
SINK = {"asker_sol": 0.034, "asker_sag": 0.034, "isci": 0.034, "bot": 0.038, "batik": 0.025, "carik": 0.026, "lastik": 0.029, "gelin": 0.020, "tokali": 0.022, "iskarpin": 0.024, "kundura": 0.027}
HEEL = {"gelin": 0.12, "iskarpin": 0.06}  # the thin heel goes in deepest: how far the shoe leans back, in radians
# Who stands in the three rows, from the left: metres from the middle as the light throws them on the first row, the body (golge_yap.py), the shoes and their size, how
# far he is turned to his left. The middle belongs to nobody. Between two of the first row there is light; whoever has his shoes in a row behind stands in the light's
# own line behind one of them, so that his shadow lies in that one's and needs no body here (None). The mother holds the child by the hand: both are made for these 57 cm.
PEOPLE = (((-3.55, "kirik", "bot", 1.03, 0.05), (-2.78, "ortulu", "lastik", 0.95, -0.04), (-2.02, "kuru", "carik", 1.02, 0.06), (-1.38, "yasli", "kundura", 0.93, 0.38),
           (1.10, "gelin", "gelin", 0.97, 0.0), (1.86, "cocuk", "tokali", 1.0, 0.0), (2.43, "anne", "iskarpin", 1.0, 0.0), (3.25, "sacli", "batik", 0.96, -0.05)),
          ((-3.55, None, "isci", 1.02, 0.04), (-2.78, None, "kundura", 1.04, -0.14), (-2.02, None, "lastik", 1.04, -0.05), (-1.25, None, "isci", 1.0, 0.03),
           (1.10, None, "lastik", 0.95, -0.03), (2.43, None, "bot", 1.03, 0.06), (3.25, None, "kundura", 0.97, 0.02)),
          ((-2.78, None, "batik", 0.98, -0.06), (-2.02, None, "iskarpin", 0.97, 0.05), (1.10, None, "carik", 1.0, 0.04), (1.86, None, "lastik", 0.60, -0.03), (2.43, None, "isci", 1.01, -0.04)))
STAIN = 0.24  # metres across which the photograph of dried drops and runs lies: its drops are as large as splashed ones
CRUST = {"gelin": 0.10, "lastik": 0.38, "tokali": 0.42}  # how much of a shoe's own colour the silt covers where it lies; 0.46 of any other's
SLUMPED = 0.105, 0.085, 0.95  # an old boot that nobody's leg holds up: over this height its shaft gives way, along so many metres, and leans so far (radians)
SHROUD = 0.26        # what one layer of wet cotton lets through of the light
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

    def attribute(self, name, what="Fac"):
        n = self.add("Attribute")
        n.attribute_name = name
        return n.outputs[what]


def fresh(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Nodes(m.node_tree)


def let_in(n, swallows=None):
    """How much of a lamp's light the skin of still water lets down to its bed. Cycles asks from the bed straight up to the lamp and so meets the skin from
    beneath, where nothing so flat would ever get out: the turned index asks it the way the light really comes. `swallows` is what a metre of this water takes
    of each colour; the light, bent by the skin, goes down as far as the bed is deep over the cosine it has in the water, not the long flat way of the question."""
    passes = n.calc("SUBTRACT", 1.0, n.add("Fresnel", IOR=1 / 1.33).outputs[0])
    if not swallows:
        return passes
    at, steep = n.add("NewGeometry"), n.add("VectorMath")
    steep.operation = "DOT_PRODUCT"
    n.put(steep.inputs[0], at.outputs["Incoming"])
    n.put(steep.inputs[1], at.outputs["Normal"])
    steep = n.calc("ABSOLUTE", steep.outputs["Value"])
    bent = n.calc("SQRT", n.calc("SUBTRACT", 1.0, n.calc("DIVIDE", n.calc("SUBTRACT", 1.0, n.calc("MULTIPLY", steep, steep)), 1.33 ** 2)))
    way = n.calc("DIVIDE", n.calc("MULTIPLY", n.add("LightPath").outputs["Ray Length"], steep), bent)
    return n.add("CombineColor", **{c: n.calc("MULTIPLY", passes, n.calc("EXPONENT", n.calc("MULTIPLY", way, -a))) for c, a in zip(("Red", "Green", "Blue"), swallows, strict=True)}).outputs[0]


def picture(path, data=False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im


def mud_maps(n, kaynak, size, name="brown_mud_03", aside=None):
    folder = kaynak / "materials" / name
    at = n.add("VectorMath")
    at.operation = "SCALE"
    here = n.here()
    if aside:
        moved = n.add("VectorMath")
        n.put(moved.inputs[0], here)
        n.put(moved.inputs[1], aside)
        here = moved.outputs[0]
    n.put(at.inputs[0], here)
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
        if self.name in ("carik", "gelin") or self.name.startswith("asker"):  # straw in the first, the second lies open; what a boot holds shows when it stands (`brim`)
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
        me = bpy.data.meshes.new(f"KIYI_su_{self.name}")
        me.from_pydata([(heel.x, heel.y, z), *((heel.x + a, heel.y + b, z) for a, b in r)], [], [(0, 1 + k, 1 + (k + 1) % 72) for k in range(72)])
        me.materials.append(black_water())
        self.water = me
        print("SU", self.name, "yükseklik", round(float(z), 3), "genişlik", np.ptp(r, axis=0).round(3), flush=True)

    def brim(self, place, cell=0.003):
        """The water in a boot that stands: as high as the lowest place of its rim holds it, found as a flood finds it, from outside inwards over the leather."""
        co = np.array([place @ Vector(p) for p in self.co])
        tree = BVHTree.FromPolygons([Vector(p) for p in co], [p.vertices for p in self.me.polygons])
        x, y = (np.arange(co[:, k].min() - 2 * cell, co[:, k].max() + 2 * cell, cell) for k in (0, 1))
        top, down = co[:, 2].max() + 0.01, Vector((0, 0, -1))
        h = np.full((len(x), len(y)), -1.0)
        for i, a in enumerate(x):
            for j, b in enumerate(y):
                p = tree.ray_cast(Vector((a, b, top)), down, 1.0)[0]
                if p is not None:
                    h[i, j] = p.z
        level = np.full_like(h, np.inf)
        edge = [(-1.0, i, j) for i in range(len(x)) for j in range(len(y)) if i in (0, len(x) - 1) or j in (0, len(y) - 1)]
        heapq.heapify(edge)
        while edge:
            z, i, j = heapq.heappop(edge)
            if level[i, j] <= z:
                continue
            level[i, j] = z
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < len(x) and 0 <= b < len(y) and level[a, b] == np.inf:
                    heapq.heappush(edge, (max(z, h[a, b]), a, b))
        deep = level - h
        i, j = np.unravel_index(np.argmax(deep), deep.shape)
        z, mid = level[i, j] - 0.004, np.array([x[i], y[j]])
        wet = (h < z) & (np.abs(level - level[i, j]) < 1e-9)
        mid = np.array([(x[:, None] * wet).sum(), (y[None] * wet).sum()]) / wet.sum()
        ring = []
        for k in range(72):
            way, r = np.array([math.cos(math.tau * k / 72), math.sin(math.tau * k / 72)]), 0.0
            while r < 0.12:
                a, b = np.round((mid + way * r - [x[0], y[0]]) / cell).astype(int)
                if not wet[a, b]:
                    break
                r += cell / 3
            ring.append(mid + way * (r + 0.004))
        me = bpy.data.meshes.new(f"KIYI_su_{self.name}")
        me.from_pydata([(*mid, z), *((*p, z) for p in ring)], [], [(0, 1 + k, 1 + (k + 1) % 72) for k in range(72)])
        me.materials.append(black_water())
        print("SU", self.name, "derinlik", round(float(deep[i, j]), 3), "yükseklik", round(float(z - co[:, 2].min()), 3), "genişlik", np.ptp(np.array(ring), axis=0).round(3), flush=True)
        return me


def drench(m, name, kaynak):
    """The scan's own colour, wet through: darker, shining unevenly, mud drawn up from below. On all that looks up or to the lake lies what every flood has left there: a
    thin pale silt, wet and smooth (its photograph); seams, eyelets and folds show through it. The light of the headlight comes back from it."""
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
    wet = {"gelin": (0.84, 0.80, 0.72), "carik": (0.34, 0.28, 0.22), "batik": (0.34, 0.31, 0.28), "asker_sol": (0.86, 0.84, 0.80), "asker_sag": (0.86, 0.84, 0.80)}.get(name, (0.66, 0.65, 0.62))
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
        old = n.add("HueSaturation", Color=source, Saturation=0.85 if name == "gelin" else 0.48, Value=n.calc("ADD", 0.78, n.calc("MULTIPLY", own, 0.40))).outputs[0]
        leather = n.mix(1.0, old, wet, "MULTIPLY")
        rough = n.ramp(patches, 0.38, 0.68, *((0.40, 0.66) if name == "bot" else (0.30, 0.58) if name.startswith("asker") else (0.20, 0.52)))
    mud = mud_maps(n, kaynak, 0.7)
    dirt = n.mix(1.0, mud["diff"], (0.62, 0.59, 0.55), "MULTIPLY")
    height = n.add("SeparateXYZ", Vector=here).outputs[2]
    line = n.calc("ADD", SINK.get(name, 0.0) + 0.004, n.calc("MULTIPLY", patches, 0.026))  # how high it has stood in the mud, here and there
    low = n.ramp(n.calc("SUBTRACT", line, height), -0.010, 0.006)
    facing = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2]
    settled = n.calc("MULTIPLY", n.ramp(facing, 0.35, 0.95), n.ramp(n.calc("ADD", patches, n.calc("MULTIPLY", fine, 0.35)), 0.54, 0.76, 0.0, 0.80))
    splash = n.calc("MULTIPLY", n.ramp(n.noise(95.0, 2.0, at), 0.60, 0.66), n.ramp(height, 0.03, 0.12, 0.9, 0.0))
    cover = n.calc("MAXIMUM", n.calc("MAXIMUM", n.calc("MULTIPLY", low, n.ramp(fine, 0.30, 0.50, 0.55, 1.0)), n.calc("MULTIPLY", settled, 0.25 if name == "gelin" else 1.0)), splash)
    far = n.add("VectorMath")
    far.operation = "SCALE"
    n.put(far.inputs[0], at)
    far.inputs["Scale"].default_value = 1 / STAIN
    stain = n.add("TexImage", Vector=far.outputs[0])
    stain.image, stain.projection, stain.projection_blend = picture(kaynak / "materials/surfaceimperfections_011/SurfaceImperfections011_2K-JPG_Opacity.jpg", True), "BOX", 0.25
    dried = mud_maps(n, kaynak, 0.42, "damp_sand")
    uneven = n.calc("ADD", n.calc("MULTIPLY", n.calc("SUBTRACT", patches, 0.5), 1.9), n.calc("MULTIPLY", stain.outputs[0], 0.30))
    bloom = n.calc("MULTIPLY", n.ramp(n.calc("ADD", facing, uneven), -0.20, 0.55), CRUST.get(name, 0.46))
    bloom = n.calc("MULTIPLY", bloom, n.calc("SUBTRACT", 1.0, n.ramp(n.calc("SUBTRACT", line, height), -0.004, 0.004)))  # not where the wet mud stands
    which = n.add("ObjectInfo").outputs["Object Index"]
    bloom = n.calc("MULTIPLY", bloom, n.calc("SUBTRACT", 1.0, n.calc("COMPARE", which, 1.0, 0.1)))  # nor on the boots he has worn today
    pale = n.add("HueSaturation", Color=dried["diff"], Saturation=0.42, Value=n.calc("ADD", 0.70, n.calc("MULTIPLY", fine, 0.50))).outputs[0]
    soaked = n.calc("GREATER_THAN", which, 0.5)  # when he looks back they drip, as if they had come out of the lake only now, his own with them
    skin_ = n.mix(bloom, n.mix(cover, leather, dirt), pale)
    b = n.add("BsdfPrincipled", Base_Color=n.mix(soaked, skin_, n.mix(1.0, skin_, (0.40, 0.37, 0.34), "MULTIPLY")),
              Roughness=n.calc("MULTIPLY", n.mix(bloom, n.mix(cover, rough, 0.62), 0.55), n.calc("SUBTRACT", 1.0, n.calc("MULTIPLY", 0.55, soaked))),
              Coat_Weight=n.calc("MULTIPLY", 0.7, soaked), Coat_Roughness=0.07)
    b.inputs["Specular IOR Level"].default_value = 0.55
    bump = n.add("Bump", Height=n.calc("ADD", n.calc("ADD", n.calc("MULTIPLY", cover, 0.8), n.calc("MULTIPLY", fine, 0.25)), n.calc("MULTIPLY", bloom, n.calc("MULTIPLY", 0.3, dried["disp"]))), Distance=0.0012, Strength=0.8)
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
    mix = n.add("MixShader", Fac=n.calc("MULTIPLY", edge, n.add("Fresnel", IOR=1.33, Normal=wave).outputs[0]))
    n.put(mix.inputs[1], n.add("BsdfTransparent", Color=n.mix(edge, (1.0, 1.0, 1.0), (0.62, 0.66, 0.60))).outputs[0])
    n.put(mix.inputs[2], n.add("BsdfAnisotropic", Color=(1.0, 1.0, 1.0), Roughness=0.09, Normal=wave).outputs[0])
    whole = n.add("MixShader", Fac=n.add("LightPath").outputs["Is Shadow Ray"])
    n.put(whole.inputs[1], mix.outputs[0])
    n.put(whole.inputs[2], n.add("BsdfTransparent", Color=n.calc("SUBTRACT", 1.0, n.calc("MULTIPLY", edge, n.calc("SUBTRACT", 1.0, let_in(n))))).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], whole.outputs[0])
    return m


# --- Who stands where ---------------------------------------------------------------------------------------

def congregation():
    """The places: kind, x, y, turn, size, the dead one in it. Three rows, a free way in the middle."""
    rnd = random.Random(SEED)
    out = []
    for y, row in zip(ROWS, PEOPLE, strict=True):
        for at, who, kind, size, turn in row:
            x = LAMP.x + (at - LAMP.x) * (y - LAMP.y) / (ROWS[0] - LAMP.y)
            off = (0, 0) if who in ("cocuk", "anne") else (rnd.gauss(0, 0.015), rnd.gauss(0, 0.04))
            out.append((kind, x + off[0], y + off[1], turn, size, who))
    return out


HIS = "asker"  # the boots he wears himself, old ones of an army; they stand last in `turned`. Of them both feet have been scanned


def pairs(places):
    """Every single shoe: kind, x, y, heading of the toe, mirrored, size. The toes point to the water, -y, until they have `turned`."""
    rnd = random.Random(SEED + "-cift")
    for kind, x, y, turn, size, *_ in places:
        if kind == "gelin" and abs(turn) < 1:
            turn = HERS
        gap = {"carik": 0.068, "tokali": 0.056}.get(kind, 0.074) * size
        for left in ((True,) if kind == "gelin" else (True, False)):
            s = 1 if left else -1
            at = x + math.copysign(gap + rnd.uniform(0, 0.012), s * math.cos(turn)), y + rnd.gauss(0, 0.014), math.pi + turn + s * 0.12 + rnd.gauss(0, 0.05)
            yield (f"{kind}_{'sol' if left else 'sag'}", *at, True, size) if kind == HIS else (kind, *at, left, size)


def turned(places):
    """What he finds when he looks back from the edge of the wood: every pair has turned about where it stood, its toes to him, and in the empty place stand his own boots."""
    return [(kind, x, y, turn + math.pi, size, who) for kind, x, y, turn, size, who in places] + [(HIS, 0.02, ROWS[0], math.pi - 0.05, 1.03, None)]


def frame_of(x, y, heading, left, size):
    """Both feet from the one that was scanned: the other is its mirror picture."""
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Diagonal((size * (1 if left else -1), size, size, 1))


def slumped(me):
    """The same boot after its shaft has given way to the side."""
    from_, along, far = SLUMPED
    me = me.copy()
    co = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", co.ravel())
    s = np.linspace(0, 0.5, 501)
    lean = far * smooth_step(0, along, s)
    aside, up = (np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) * 0.001]) for v in (np.sin(lean), np.cos(lean)))
    over = co[:, 2] > from_
    h, mid = co[over, 2] - from_, np.median(co[over, 0])
    a = np.interp(h, s, lean)
    co[over, 0], co[over, 2] = mid + np.interp(h, s, aside) + (co[over, 0] - mid) * np.cos(a), from_ + np.interp(h, s, up) - (co[over, 0] - mid) * np.sin(a)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    return me


def stand(col, shoes, places, ground, name="KIYI", his=False):
    """Sets them on any ground: `ground(x, y)` gives its height. his: as he finds them when he looks back. The last pair is his own, just taken off: no silt has dried on it and
    both boots are full of the lake. All others drip, and the old boots whose shafts had given way stand up as if there were legs in them."""
    out, last = [], 2 * len(places) - 1 - sum(p[0] == "gelin" for p in places)
    for k, (kind, x, y, heading, left, size) in enumerate(pairs(places)):
        s = shoes[kind]
        d = Vector((-math.sin(heading), math.cos(heading)))
        toe, heel = (ground(x + d.x * a, y + d.y * a) for a in (0.09 * size, -0.09 * size))
        place = frame_of(x, y, heading, left, size)
        place = Matrix.Translation((0, 0, (toe + heel) / 2 - SINK[kind])) @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Rotation(math.atan2(toe - heel, 0.18 * size) + HEEL.get(kind, 0.0), 4, "X") @ Matrix.Rotation(0.035 * math.sin(7.3 * k), 4, "Y") @ Matrix.Rotation(heading, 4, "Z").inverted() @ Matrix.Translation((-x, -y, 0)) @ place
        worn_today = his and k >= last - 1
        gave_way = kind == "bot" and left and not his
        ob = bpy.data.objects.new(f"{name}_ayakkabi_{k:02d}_{kind}", slumped(s.me) if gave_way else s.me)
        ob.pass_index = 1 if worn_today else 2 * his
        lean = Matrix.Identity(4)
        lean[0][2], lean[1][2] = 0.22 * math.sin(5.1 * k + 1), 0.16 * math.sin(3.3 * k)
        ob.matrix_world = place @ lean
        col.objects.link(ob)
        out.append(ob)
        if kind.startswith(HIS):
            col.objects.link(bpy.data.objects.new(f"{name}_ayakkabi_{k:02d}_su", s.brim(ob.matrix_world)))
        elif s.water and not gave_way:
            su = bpy.data.objects.new(f"{name}_ayakkabi_{k:02d}_su", s.water)
            level = place.copy()
            level = Matrix.Translation(level @ Vector((0, 0, 0))) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Diagonal((size * (1 if left else -1), size, size, 1))  # water stays level
            su.matrix_world = level
            col.objects.link(su)
    return out


def only_a_shadow(col, ob):
    ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_volume_scatter = False
    col.objects.link(ob)


def those_who_stand(col, kaynak, places, ground):
    """The dead themselves: nothing of them is seen but what they keep from the light. It comes through a wet shirt, not through who is in it. They stand
    here twice, with bowed and with raised heads (`KIYI_golge_…_kalkik`); every view shows one of the two."""
    with bpy.data.libraries.load(str(kaynak / "models/golgeler/golgeler.blend"), link=False) as (src, dst):
        names = [m for m in src.meshes if m.startswith("golge_")]
        dst.meshes = list(names)
    kinds = {name.removeprefix("golge_"): m for name, m in zip(names, dst.meshes, strict=True)}
    for cloth in {m for me in dst.meshes for m in me.materials if m.name.startswith("golge_kefen")}:
        cloth.use_nodes = True
        cloth.node_tree.nodes.clear()
        n = Nodes(cloth.node_tree)
        light = SHROUD ** (2 if cloth.name.startswith("golge_kefen_cift") else 1)
        n.put(n.add("OutputMaterial").inputs[0], n.add("BsdfTransparent", Color=(light, light, light)).outputs[0])
    for k, (_, x, y, turn, _, who) in enumerate(places):
        if not who:
            continue
        place = Matrix.Translation((x, y, ground(x, y) + 0.01)) @ Matrix.Rotation(turn, 4, "Z")
        for state in ("egik", "kalkik"):
            ob = bpy.data.objects.new(f"KIYI_golge_{k:02d}_{state}", kinds[f"{who}_{state}"])
            ob.matrix_world, ob.hide_render = place, state == "kalkik"
            only_a_shadow(col, ob)
    him = bpy.data.objects.new("KIYI_ziyaretci", kinds["ziyaretci"])  # his own; kiyi.py stands him where each view is taken from, and near the fog holds his lantern farther out
    him["uzak"], him["yakin"] = kinds["ziyaretci"], kinds["ziyaretci_yakin"]
    only_a_shadow(col, him)


# --- A piece of shore to see them on -------------------------------------------------------------------------

def deep(col, me):
    """Water that is deep up to its edge."""
    ob = bpy.data.objects.new(me.name, me)
    ob.pass_index = 1
    col.objects.link(ob)


def grid_mesh(col, name, X, Y, Z, material, point=None, there=None):
    """A sheet through a grid of points, with what each of them knows, one number or three; `there` says which cells are laid."""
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
        value = np.asarray(value, np.float32)
        if value.ndim == 3:
            me.attributes.new(key, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", value.ravel())
        else:
            me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", value.ravel())
    me.update(calc_edges=True)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def scan_height(folder, size, res=1024):
    """A scanned piece of ground as it really stands, in metres round its own middle. Its picture of heights has no measure, but its normal map knows every slope: the
    height is the one at which both agree (2026-12-28; before, 41 mm of clods lay pressed down to 16, and under the low lamp the mud looked like a cloth). It lies as `mud_maps` lays its photograph: a picture
    thrown on a floor from above is turned by a quarter there. A coarse grid, or a mesh whose
    points lie `step` metres apart, is given the mean of what lies between them."""
    def read(*kinds):
        im = bpy.data.images.load(str(next(f for k in kinds for f in sorted(folder.glob(f"*_{k}*")))))
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        px = np.empty(w * h * im.channels, np.float32)
        im.pixels.foreach_get(px)
        px, k = px.reshape(h, w, im.channels), w // res
        bpy.data.images.remove(im)
        return px[:res * k, :res * k].reshape(res, k, res, k, -1).mean((1, 3))

    high, way = read("disp_4k", "disp_2k", "Displacement")[..., 0], read("nor_gl_4k", "nor_gl_2k", "NormalGL")[..., :3] * 2 - 1
    lean = [-way[..., c] / np.maximum(way[..., 2], 0.2) for c in (0, 1)]
    seen = [(np.roll(high, -1, a) - np.roll(high, 1, a)) * res / (2 * size) for a in (1, 0)]
    tall = float(sum((p * q).sum() for p, q in zip(lean, seen, strict=True)) / sum((q * q).sum() for q in seen))
    coarser = [(high - np.median(high)) * tall]
    while coarser[-1].shape[0] > 32:
        h = coarser[-1]
        coarser.append((h[::2, ::2] + h[1::2, ::2] + h[::2, 1::2] + h[1::2, 1::2]) / 4)
    print("BOY", folder.name, "gerçek kabartı", round(1000 * tall), "mm", flush=True)

    def at(x, y, step=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if x.ndim == 2 and x.shape[0] > 1:
            step = float(np.abs(x[1, 0] - x[0, 0]) + np.abs(y[1, 0] - y[0, 0]))
        h = coarser[int(np.clip(math.log2(max(step / size * res, 1e-6)), 0, len(coarser) - 1))]
        n = h.shape[0]
        u, v = -y / size * n - 0.5, x / size * n - 0.5
        i, j = np.floor(v).astype(int), np.floor(u).astype(int)
        v, u = v - i, u - j
        return (h[i % n, j % n] * (1 - u) + h[i % n, (j + 1) % n] * u) * (1 - v) + (h[(i + 1) % n, j % n] * (1 - u) + h[(i + 1) % n, (j + 1) % n] * u) * v

    return at


def scanned(h, a, b, edge):
    """A scanned piece of ground under points that lie a and b metres from its middle: its height there, and 0 to 1 how far inside its border they are."""
    u, v = np.asarray(a) / STEP + h.shape[0] / 2 - 0.5, np.asarray(b) / STEP + h.shape[1] / 2 - 0.5
    inside = smooth_step(0, edge / STEP, np.minimum(np.minimum(u, h.shape[0] - 1 - u), np.minimum(v, h.shape[1] - 1 - v)))
    u, v = np.clip(u, 0, h.shape[0] - 1.001), np.clip(v, 0, h.shape[1] - 1.001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    return (h[i, j] * (1 - u) + h[i + 1, j] * u) * (1 - v) + (h[i, j + 1] * (1 - u) + h[i + 1, j + 1] * u) * v, inside


class Land:
    """How the shore lies before anybody has set a foot on it. `lie(x, y)` is the shape of the land itself."""
    def __init__(self, kaynak, lie):
        self.lie = lie
        # mud that feet and rain have flattened, and mud that they have turned up in clods: both scanned in the same yard
        self.trodden = scan_height(kaynak / "materials/brown_mud_02", TRODDEN)
        self.clod = scan_height(kaynak / "materials/brown_mud_03", CLOD)
        self.ripples, self.rills = (np.nan_to_num(np.load(kaynak / "models" / f / "iz.npy")) for f in ("gelgit_dalga_geoscotia", "gelgit_agaci_metazeon"))

    def base(self, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return self.lie(a, b) + 0.045 * (fbm(a * 0.7, b * 0.8, 11, 3) - 0.5) + 0.010 * (fbm(a * 4, b * 4, 12, 3) - 0.5)

    def patch(self, a, b):
        """Where the clods are."""
        return smooth_step(0.42, 0.58, fbm(a * 0.85, b * 1.1, 21, 4) + 0.020 * (np.minimum(b, 6.0) - 2.0))

    def aside(self, a, b):
        """So far aside the scans are drawn at a place (BENT)."""
        far, slow = BENT
        return [far * (fbm(a * slow, b * slow, k, 2) - 0.5) for k in (71, 72)]

    def kept(self, a, b):
        """How much of its own relief the mud has kept: the lake has licked it smooth along the water, and where the free way lies nobody has trodden, there his own prints must be read."""
        way = np.exp(-(((a - 0.02) / 0.44) ** 4)) * smooth_step(0.5, 0.9, b) * smooth_step(6.5, 5.5, b)
        return (0.30 + 0.70 * smooth_step(0.05, 0.75, b)) * (1 - 0.40 * way)

    def lapped(self, a, b):
        """The ripples the lake has left where it stood last, crests along the water, worn down the higher the shore."""
        (every, high), total, weight = LAPPED, 0.0, 1e-6
        for k in (0, 1):  # the two patches that reach a point
            n = np.floor(a / every) + k
            h, inside = scanned(self.ripples, (a - n * every) * np.where(n % 2, -1.0, 1.0), b - 0.35 + 0.23 * np.sin(2.4 * n), 0.22)
            total, weight = total + h * inside, weight + inside
        left = smooth_step(1.05, 0.45, b) * smooth_step(0.34, 0.50, fbm(a * 0.9, b * 1.4, 23, 3))
        return high * total / weight * np.minimum(weight, 1.0) * left

    def drained(self, a, b):
        """The rills in which water has run down to the lake."""
        total = 0.0
        for x, y, turn, mirrored in RILLS:
            u, v = (a - x) * math.cos(turn) + (b - y) * math.sin(turn), (b - y) * math.cos(turn) - (a - x) * math.sin(turn)
            h, inside = scanned(self.rills, -u if mirrored else u, v, 0.15)
            total = total + np.clip(h, -0.030, 0.003) * inside
        return total

    def relief(self, a, b, base, patch):
        da, db = self.aside(a, b)
        return base + self.kept(a, b) * ((1 - patch) * self.trodden(a + da, b + db) + patch * self.clod(a + da, b + db)) + self.lapped(a, b) + self.drained(a, b)

    def sheet(self, a, b, base):
        """What the lake has left behind: water as thin as a coin in every hollow, thinner the higher the shore."""
        s = base + 0.0060 * smooth_step(4.6, 0.6, b) - 0.0105 + 0.0170 * (fbm(a * 1.25, b * 1.7, 31, 4) - 0.5)
        return s - 0.013 * np.exp(-((a - 0.02) / 0.40) ** 2) * smooth_step(0.55, 0.95, b)  # the free way lies a finger higher: his prints stay clear of it

    def film(self, z, sheet, pool=0.0):
        """Where the water in the mud stands up to its skin, and lies over the grain; from what is a finger higher it has run off."""
        return np.clip(smooth_step(0.007, 0.0, z - np.maximum(sheet, LAKE_Z)) + 0.5 * pool, 0, 1)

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
    aside = n.attribute("kayma", "Vector")  # nothing where a mesh does not know it
    fine, rough = mud_maps(n, kaynak, TRODDEN, "brown_mud_02", aside), mud_maps(n, kaynak, CLOD, "brown_mud_03", aside)
    where = n.attribute("kesek")
    grey = n.mix(where, *(n.add("HueSaturation", Color=k["diff"], Saturation=0.60, Value=1.0).outputs[0] for k in (fine, rough)))
    soaked = n.ramp(n.calc("ADD", n.attribute("islak"), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(4.0), 0.5), 1.1)), -0.05, 0.50)
    colour = n.mix(soaked, n.mix(1.0, grey, (0.86, 0.84, 0.78), "MULTIPLY"), n.mix(1.0, grey, (0.55, 0.54, 0.50), "MULTIPLY"))
    # where the lake licks the mud a film of water stands on it and mirrors most of the low lamp's light away; lower down the lake's own skin does that, and its peat the rest
    high = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], LAKE_Z)
    licked = n.ramp(n.calc("ADD", high, n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(9.0), 0.5), 0.014)), 0.0, 0.030, 0.42)
    above = n.ramp(high, -0.0005, 0.0)
    colour = n.mix(1.0, colour, n.mix(above, (1.0, 1.0, 1.0), licked), "MULTIPLY")
    dry = n.mix(where, n.calc("MULTIPLY", fine["rough"], 0.80), n.calc("MULTIPLY", rough["rough"], 1.25))
    film = n.ramp(n.calc("ADD", n.calc("MAXIMUM", n.attribute("film"), n.ramp(high, 0.007, 0.0)), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(17.0), 0.5), 0.5)), 0.15, 0.75)
    dull = n.mix(film, n.mix(soaked, dry, n.calc("MULTIPLY", dry, 0.52)), 0.09)
    height, strong = n.mix(where, fine["disp"], rough["disp"]), n.ramp(film, 0.4, 1.0, 1.0, 0.25)
    leaf = mud_maps(n, kaynak, LEAF, "decay_leaves")
    lies = n.ramp(n.calc("ADD", n.attribute("yaprak"), n.calc("MULTIPLY", n.calc("SUBTRACT", leaf["disp"], 0.5), 0.9)), 0.44, 0.56)  # the highest leaves reach out furthest over the mud
    brown = n.mix(1.0, n.add("HueSaturation", Color=leaf["diff"], Saturation=0.55).outputs[0], (0.34, 0.31, 0.28), "MULTIPLY")
    # wet mud is dark, but its grain breaks the light; where water stands in it, that lies smooth over the grain (`film`)
    b = n.add("BsdfPrincipled", Base_Color=n.mix(lies, colour, brown), Roughness=n.mix(lies, dull, n.calc("MULTIPLY", leaf["rough"], 0.70)))
    # water against wet mud mirrors next to nothing; mud without its film is full of pores and mirrors half of what water does
    n.put(b.inputs["Specular IOR Level"], n.calc("ADD", 0.045, n.calc("MULTIPLY", n.mix(soaked, 0.205, 0.455), above)))
    grainy = n.add("Bump", Height=n.mix(lies, height, leaf["disp"]), Distance=0.012, Strength=n.mix(lies, strong, 0.5))
    n.put(b.inputs["Normal"], grainy.outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
    return m


def steps_of_his():
    """The prints of his own boots, full of water, before he has ever set foot here: in the empty place he has stood in the row like all the others, his toes to the lake, and then he went
    into the wood, and not straight. When he looks back from there his boots stand in these two (`turned`)."""
    out = [(0.115, ROWS[0] - 0.005, math.pi + 0.10, True), (-0.065, ROWS[0] + 0.015, math.pi - 0.13, False)]
    y, left = ROWS[0] + 0.52, True
    while y < 5.2:
        side, lean = 1 if left else -1, -0.16 * 1.9 * math.cos((y - 1.0) * 1.9)
        out.append((-0.16 * math.sin((y - 1.0) * 1.9) - 0.08 * side, y, -math.atan(lean) + 0.13 * side, left))
        y, left = y + 0.60, not left
    return out


def shore(col, kaynak, shoes, places, land, steps, name="KIYI"):
    """The strip of mud at the water, pressed by every shoe and by his boots."""
    x, y = np.arange(STRIP[0], STRIP[1], STEP), np.arange(STRIP[2], STRIP[3], STEP)
    X, Y = np.meshgrid(x, y, indexing="ij")
    B, patch = land.base(X, Y), land.patch(X, Y)
    Z = land.relief(X, Y, B, patch)
    worn = blur(Z, 7)  # where the lake's little waves lap at it they have worn the mud round, a hand's breadth at a time
    licked = 0.90 * np.exp(-((worn - LAKE_Z - 0.001) / 0.011) ** 2)
    Z = Z * (1 - licked) + worn * licked
    flat = np.zeros_like(Z)
    for _, px, py, *_ in pairs(places):  # whoever has stood there has trodden it flat
        flat = np.maximum(flat, np.exp(-(((X - px) ** 2 + (Y - py) ** 2) / 0.21 ** 2) ** 2))
    bride = next((p for p in places if p[0] == "gelin"), None)
    washed = np.zeros_like(Z)
    if bride:  # the water that ran out of her shoe with the hair has washed the mud smooth under it
        way = np.array(way_of(frame_of(*next(p for p in pairs([bride]))[1:]), abs(bride[3]) > 1)[1])
        for a, b in itertools.pairwise(way):
            s = np.clip(((X - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / ((b - a) @ (b - a)), 0, 1)
            washed = np.maximum(washed, smooth_step(0.19, 0.07, np.hypot(X - a[0] - s * (b[0] - a[0]), Y - a[1] - s * (b[1] - a[1])) + 0.05 * (fbm(X * 7, Y * 7, 61, 3) - 0.5)))
    Z = B + (Z - B) * (1 - 0.6 * flat) * (1 - 0.50 * washed) - 0.006 * washed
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
        held = h < 0.012  # it has sunk until the whole sole was carried: there the mud reaches up to it
        part[held] = z0 + h[held]
        body = blur((h < 0.05).astype(float), 3)
        rim = np.clip(blur(body, 4) - body, 0, 1) * 1.6
        part += rim * (0.016 + 0.045 * np.clip(fbm(X[i0:i1, j0:j1] * 23, Y[i0:i1, j0:j1] * 23, 41, 3) - 0.35, 0, 1))  # what the weight has pushed out

    iz = np.load(kaynak / "models/ayak_izi_hoppenstett/iz.npy")  # the scan of a boot's print in soil, 2 mm a step, toe towards +y
    low = blur(iz, 5)
    iz = np.clip(low + 0.013, -0.002, 0.008) + 1.4 * np.clip(iz - low, -0.004, 0.004)  # its tread, and the arch that stands higher
    outline = np.array(SOLE)

    def step_into(px, py, heading, left):
        """One print of his boot: the tread as the earth of the scan had kept it, at the bottom of a hole as deep as this mud lets him sink. Gives the height of the water in it."""
        r = 0.21
        i0, i1, j0, j1 = (int(np.clip(v, 0, n)) for v, n in (((px - r - x[0]) / STEP, len(x)), ((px + r - x[0]) / STEP, len(x)), ((py - r - y[0]) / STEP, len(y)), ((py + r - y[0]) / STEP, len(y))))
        P, Q = X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py
        c, q = math.cos(-heading), math.sin(-heading)
        a, b = (P * c - Q * q) * (1 if left else -1), P * q + Q * c
        u, v = np.clip(a / 0.002 + iz.shape[0] / 2, 0, iz.shape[0] - 1.01), np.clip(b / 0.002 + iz.shape[1] / 2, 0, iz.shape[1] - 1.01)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        h = (iz[i, j] * (1 - u) + iz[i + 1, j] * u) * (1 - v) + (iz[i, j + 1] * (1 - u) + iz[i + 1, j + 1] * u) * v
        far = np.minimum(np.minimum(a - np.interp(b, outline[:, 0], outline[:, 1]), np.interp(b, outline[:, 0], outline[:, 2]) - a), np.minimum(b - outline[0, 0], outline[-1, 0] - b))  # inside its edge, metres
        far = far + 0.012 * (fbm(X[i0:i1, j0:j1] * 17, Y[i0:i1, j0:j1] * 17, 52, 4) - 0.5)  # it is torn
        inside, here = smooth_step(-0.002, 0.009, far), Z[i0:i1, j0:j1]
        bed = float((here * inside).sum() / inside.sum())  # the stiff sole has made it level
        calm = 0.6 * smooth_step(-0.120, -0.010, far)
        around = here * (1 - calm) + (bed + SLOPE * Q) * calm
        lip = 0.011 * (0.3 + 1.4 * fbm(X[i0:i1, j0:j1] * 19, Y[i0:i1, j0:j1] * 19, 53, 3)) * smooth_step(-0.034, -0.004, far)  # the mud his weight has pushed out stands round it
        Z[i0:i1, j0:j1] = (around + lip) * (1 - inside) + (bed + SLOPE * Q - TROD[0] + h) * inside
        pool[i0:i1, j0:j1] = np.maximum(pool[i0:i1, j0:j1], 0.9 * smooth_step(-0.02, 0.0, far))
        trod[i0:i1, j0:j1] = np.maximum(trod[i0:i1, j0:j1], inside)
        return bed - TROD[0] + TROD[1]

    pool, still, trod = 0.55 * washed, np.full_like(Z, -1.0), np.zeros_like(Z)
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
    for px, py, heading, left in steps:
        prints.append((px, py, heading, 1 if left else -1, step_into(px, py, heading, left)))
    sheet = np.maximum(land.sheet(X, Y, B), still) - 0.045 * trod  # they hold water of their own
    into = seam(X, Y)
    grid_mesh(col, f"{name}_camur", X, Y, Z - 0.030 * smooth_step(0.20, 0.02, into), mud_material(kaynak), {"kesek": patch, "islak": land.wet(Z, B, sheet, pool), "film": land.film(Z, sheet, pool), "kayma": np.stack([*land.aside(X, Y), np.zeros_like(X)], -1)})
    for k, (px, py, heading, side, z0) in enumerate(prints):  # the lake has seeped into them: a boot of still water, and in it the light of the fog
        c, t = math.cos(heading), math.sin(heading)
        round_ = [(side * r, b) for b, _, r in SOLE] + [(side * q, b) for b, q, _ in reversed(SOLE)]
        film = bpy.data.meshes.new(f"{name}_iz_su_{k}")
        film.from_pydata([(px + a * c - b * t, py + a * t + b * c, z0) for a, b in round_], [], [tuple(range(len(round_)))[::side]])  # its skin looks up under either foot
        film.materials.append(clear_water())
        deep(col, film)
    grid_mesh(col, f"{name}_su_tabakasi", X[::3, ::3], Y[::3, ::3], sheet[::3, ::3], clear_water(), {"derin": ((sheet - Z) * smooth_step(0.10, 0.26, into) * (sheet > LAKE_Z))[::3, ::3]})

    def top(a, b):
        """How high the mud stands at a place, or at many."""
        u, v = np.clip((np.asarray(a) - x[0]) / STEP, 0, len(x) - 1.001), np.clip((np.asarray(b) - y[0]) / STEP, 0, len(y) - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return (Z[i, j] * (1 - u) + Z[i + 1, j] * u) * (1 - v) + (Z[i, j + 1] * (1 - u) + Z[i + 1, j + 1] * u) * v

    return level, top


def wander(u, seed, waves):
    """A soft unrest along every strand, 0 where it begins: sines of its own, about so many turns over its length. seed: six numbers from 0 to 1 for each strand."""
    turns = [2 * np.pi * (w * u * (0.75 + 0.5 * seed[:, k:k + 1]) + seed[:, k + 3:k + 4]) for k, w in enumerate(waves)]
    return sum(np.sin(t) - np.sin(2 * np.pi * seed[:, k + 3:k + 4]) for k, t in enumerate(turns)) / len(waves)


# from the heel of her shoe over the lowest place of its rim to the mud beside it, in the shoe's own frame, x towards the side it falls over
OVER = (-0.004, -0.080, 0.070), (-0.004, -0.044, 0.060), (0.003, -0.004, 0.053), (0.031, 0.016, 0.0560), (0.054, 0.020, 0.030)


def way_of(place, ashore):
    """The bride's hair: over which side of the shoe it falls (the one that looks to where it runs), and its way on the ground from there."""
    on = AFTER if ashore else FLOW
    near = max((-1, 1), key=lambda s: np.array(place @ Vector((0.05 * s, 0, 0)))[:2] @ on[5])
    x, y, _ = place @ Vector((near * OVER[-1][0], *OVER[-1][1:]))
    return near, [(x + a, y + b) for a, b in on]


def hair(col, place, top, name="KIYI_sac", ashore=False):
    """Long black hair wells out of the bride's shoe, falls over its edge and lies on the mud as the water that ran out with it has laid it. Wet strands cling together in
    locks and these in tresses: the whole opens like a hand, every tress goes its own way and every lock in it another, between them one sees the mud, and each runs out
    into a point, no two at the same place. Where it reaches the lake it floats. ashore: it has crept after him instead."""
    rnd = np.random.default_rng(7)
    near, way = way_of(place, ashore)
    points = [np.array(place @ Vector((near * a, b, c))) for a, b, c in OVER]
    laid, (m, n) = len(points), STRANDS  # from the sixth point on it lies on the ground
    points = np.array(points + [np.array((*p, 0.0)) for p in way])

    def curve(u):  # Catmull-Rom through the points
        i = np.clip(u.astype(int), 0, len(points) - 2)
        t, g = (u - i)[..., None], lambda k: points[np.clip(i + k, 0, len(points) - 1)]
        return 0.5 * (2 * g(0) + (g(1) - g(-1)) * t + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * t ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * t ** 3)

    thick = rnd.gamma(1.6, 1.0, LOCKS) + 0.25  # thick locks and thin ones
    lock, tress = rnd.choice(LOCKS, m, p=thick / thick.sum()), np.sort(rnd.integers(0, TRESSES, LOCKS))
    fan, beside = np.linspace(-1, 1, TRESSES) + rnd.normal(0, 0.10, TRESSES), rnd.normal(0, 0.55, LOCKS)  # where each lies: a tress in the whole, a lock in its tress
    ends = rnd.uniform(0.62, 1.0, TRESSES)[tress] * rnd.uniform(0.62, 1.0, LOCKS)
    part = rnd.integers(0, 3, m)  # towards its end a lock falls apart into three
    ends = ends[:, None] * rnd.uniform(0.80, 1.0, (LOCKS, 3))
    apart = rnd.normal(0, 1.0, (LOCKS, 3))
    alone = rnd.random(m) < 0.018  # single hairs that stuck where they fell
    end = np.where(alone, rnd.uniform(0.35, 1.0, m), ends[lock, part] * (1 - 0.22 * rnd.random(m) ** 3))
    last = np.linspace(0, 1, n)[None]
    u, of = last * end[:, None], tress[lock]
    along = u * (len(points) - 1)
    mid, ahead = curve(along), curve(np.minimum(along + 0.02, len(points) - 1)) - curve(np.maximum(along - 0.02, 0))
    way = ahead[..., :2] / (np.linalg.norm(ahead[..., :2], axis=-1, keepdims=True) + 1e-9)
    across = np.stack([-way[..., 1], way[..., 0]], -1)
    free, afloat = smooth_step(0.30, 0.55, u), smooth_step(0.66, 0.85, u) * (0.4 if ashore else 1.0)
    whims = [rnd.random((k, 6)) for k in (TRESSES, LOCKS, m)]
    off = fan[of][:, None] * (0.020 + 0.050 * smooth_step(0.26, 0.60, u) + 0.080 * smooth_step(0.60, 1.0, u)) + free * 0.050 * wander(u, whims[0][of], (1.6, 2.7))
    off += beside[lock][:, None] * (0.006 + 0.016 * smooth_step(0.28, 0.55, u) + 0.030 * smooth_step(0.55, 1.0, u)) + free * 0.020 * wander(u, whims[1][lock], (3.0, 5.2, 8.1))
    hook = np.where(rnd.random(LOCKS) < 0.5, -1, 1) * rnd.uniform(0.008, 0.045, LOCKS)  # its point curls to one side
    off += apart[lock, part][:, None] * 0.009 * smooth_step(0.35, 1.0, last) * free
    off += hook[lock][:, None] * smooth_step(0.72, 1.0, last) ** 2 * free + afloat * 0.018 * wander(u, whims[1][lock], (5.0, 7.0))
    q = rnd.normal(0, 0.42, m)  # where a strand lies in its lock
    wide = 0.00027 * np.sqrt(np.bincount(lock, minlength=LOCKS)[lock])[:, None] * (1 + 0.9 * smooth_step(0.0, 0.25, u) * (1 - smooth_step(0.25, 0.5, u)))
    wide = wide * (1 - 0.86 * smooth_step(0.55, 1.0, last) ** 1.5) * (1 + 0.5 * wander(u, whims[1][lock], (6.0, 9.0)))
    off += np.where(alone, 0, q)[:, None] * wide + free * np.where(alone, 0.032, 0.0011)[:, None] * wander(u, whims[2], (2.2, 4.6, 9.0))
    off += (1 - free) * 0.006 * wander(u, whims[2], (6.0, 11.0, 17.0))  # in the shoe it is a tangle
    at = mid + np.concatenate([across * off[..., None], np.zeros((m, n, 1))], -1)
    held = np.linalg.inv(np.array(place))  # between the shoe's walls it has no more room than they leave
    own = at @ held[:3, :3].T + held[:3, 3]
    own[..., 0] = np.where(along < 2.3, np.clip(own[..., 0], -0.0195, 0.0195), own[..., 0])
    at = own @ np.array(place)[:3, :3].T + np.array(place)[:3, 3]
    dome = np.sqrt(np.clip(1 - (q / 1.1) ** 2, 0, 1)) * rnd.random(m)  # a lock is round: what lies in its middle lies on top
    pile = rnd.random(LOCKS)[lock]  # and locks lie over each other
    floor = np.maximum(top(at[..., 0], at[..., 1]), LAKE_Z) + 0.0004 + (0.9 * dome[:, None] * wide + 0.0050 * pile[:, None] * (1 - 0.7 * u)) * ~alone[:, None]
    down = np.clip((along - (laid - 1.2)) / 1.2, 0, 1)
    hung = at[..., 2] + 0.0045 * rnd.random(m)[:, None]
    at[..., 2] = np.where(down > 0, np.maximum(hung * (1 - down) + floor * down, floor), hung)
    data = bpy.data.hair_curves.new(name)
    data.add_curves([n] * m)
    data.points.foreach_set("position", at.astype(np.float32).ravel())
    data.points.foreach_set("radius", np.tile(np.linspace(0.000055, 0.000030, n), m).astype(np.float32))
    m, n = fresh("KIYI_sac")
    # black and wet: water fills the scales of a hair, so it mirrors the lamp in a narrow glint where it bends the right way, and is black beside it
    b = n.add("BsdfHairPrincipled", Color=(0.010, 0.008, 0.007), Roughness=0.11, Radial_Roughness=0.20, Coat=0.0, IOR=1.55)
    some = n.ramp(n.noise(26.0, 3.0), 0.30, 0.50, 0.72, 1.0)  # duller where mud sticks to it
    mix = n.add("MixShader", Fac=some)
    n.put(mix.inputs[1], n.add("BsdfDiffuse", Color=(0.006, 0.005, 0.0045)).outputs[0])
    n.put(mix.inputs[2], b.outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], mix.outputs[0])
    data.materials.append(m)
    col.objects.link(bpy.data.objects.new(name, data))


def only(name, objects, state):
    """A collection for light linking: only these, or all but these."""
    c = bpy.data.collections.new(name)
    for o in objects:
        c.objects.link(o)
    for link in c.collection_objects:
        link.light_linking.link_state = state
    return c
