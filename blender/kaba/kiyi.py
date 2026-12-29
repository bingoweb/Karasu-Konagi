"""D1, the lake shore, where the game begins (docs/HIKAYE.md §3.10, docs/ODALAR.md D1), run after yol.py in the same namespace.

The visitor comes out of the black lake where the old road goes under it. His car has slid in backwards; one headlight still
burns just above the water and lights a strip of mud with the shoes of the dead (blender/sahne/ayakkabilar.py) and the fog
that stands behind them.

One frame for everything: the Empty KIYI stands where the road goes under, +y up the road into the wood, +x to the right,
metres. The lake's surface is LAKE_Z in it. It carries what the game needs: the strip, the headlight, the channel's mouth.

It is judged in Cycles, the only engine here that throws a shadow into fog and mirrors it in water:
    blender -b <wood with its road>.blend -P blender/kaba/kiyi.py -- kur <out.blend> [part ...]
    blender -b <out.blend> -P blender/kaba/kiyi.py -- cek <folder> KAM_kiyi_su=name ... [--olcek=50 --ornek=48 --alan=x0,x1,y0,y1]
"""
import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree

KOK = Path(globals().get("KABA_KOK") or Path(__file__).resolve().parent)
sys.path.insert(0, str(KOK.parent))
from kaba import bugu, dusur, fener, otur, sis, su, yatik
from kaba.denge import HOLD, Rest
from sahne.ortak import blur, fbm, smooth_step

from sahne import ayakkabilar as ay

KUTUP = Path(globals().get("LIB") or r"C:\Users\tayla\Repos\Karasu-Konagi\kaynak")
KIYI_AT, KIYI_YON = (-87.3, -100.0), (0.692, 0.722)  # where the road goes under, and its way into the wood
GOL_Z = -5.6  # WATER_Z of dis.py
GOL_ORTA, GOL_R = (-140.0, -140.0), 88.0  # farther out no point of the land lies under the water
YAKIN = (-22.0, 22.0, -14.0, 26.0)  # x0, x1, y0, y1: laid anew, fine enough to walk on
INCE = 0.025
FAR = tuple(ay.LAMP)
AGIZ = (9.5, -1.5)
# what must stay in sight: the trunk, the fallen tree, the mouth and the way his eye takes to it. From one place to another, and so far on both sides
ACIK = (((5.6, -2.4), (8.4, -4.4), 0.7), ((-10.3, -5.9), (-6.9, -0.7), 0.6), ((4.6, -0.6), AGIZ, 1.25), ((AGIZ[0] + 1.0, AGIZ[1] + 0.3), (AGIZ[0] + 3.0, AGIZ[1] + 0.7), 2.1),
        ((6.6, -2.5), (9.2, -2.0), 0.9))
KAMIS = 330  # bunches of reed on both banks
FLOTSAM, DROWNED = 6, 0.64  # bunches the lake has pushed against the car; so much of a soaked reed, half of whose chambers have filled, floats under water
YAPRAK = 1500, 700  # leaves, twigs and crumbs that have come down on the lake, and those that crowd round the stone mouth
DAMLALAR = ((2.284, -10.10, 0.55, 0.009), (0.62, -10.62, 1.9, 0.010), (3.07, -10.58, 3.1, 0.010))  # where fog has dripped into the lake, seconds ago, how large a hole
HALKA = 2400, 0.0025  # the square of water that shows their rings: points along its side, metres between them
PARLAK = ay.FAR / (4 * math.pi) / (math.pi * 0.07**2)  # how bright the glass of a burning headlight is to who looks into its middle: its whole beam out of a disc of fourteen centimetres
CAM = 400.0  # and where wet mud or paint mirrors it: they have their glint from the lamp itself
HALE = 0.6, 6.0  # the veil lens() lays round a lamp: so many times its light at the eye over the square of the angle in degrees; through a good lens, and through one the fog has wetted
# One measure for every lamp and for the night: 78 W are one candela, so 1.0 is what a sixth of a lux lays on a leaf. The beam has 240 candela where a sound one
# has a hundred times as many: rust has blinded the mirror behind the bulb, and the lake empties the battery.
TAVAN = 9.0  # watts of the little lamp in its roof: a five watt bulb on what the headlight leaves of the battery. Stronger, it outshone the hands on the misted panes
KUTUK_FENER = 85.0  # and of the lantern on the trunk: its wick is turned down
AGIZ_FENER = 95.0  # the same lantern where he looks into the mouth: brighter it burnt its own stones white
# Light of the headlight: a tungsten bulb for an eye that has got used to it, through the green film the lake has left on the glass; as much light in all as FAR says. Yellower,
# the fog before it looked like a sunset (2026-12-28): it is a pale, sick light between the orange of the lanterns and the blue of the moon
AMPUL = (0.905, 0.850, 0.480)
# The lake's water: what it swallows of red, green and blue per metre (as brown as peat makes a lake: 19 per metre at 440 nm, less by e in every 67 nm, and
# water's own red), and the share of the light from above that its fine silt sends back out of it
TURBA, SUT = (1.8, 4.0, 13.2), (0.0030, 0.0013, 0.0004)
SAKIN = 0.30  # how much of the measured waves is left on a pond that the wood keeps the wind from
OT = 150  # bunches of water weed on it
SIS_SAF, SIS_ADIM, SIS = 0.0042, 0.15, 4.0  # the fog where the first row stands, per metre; in how many metres it grows to 2.7 times that; and its most
SIS_ETEK = 0.10, 0.36  # metres over the mud: its hem. The mud is warmer than the night and dries the air over it, so the shoes stand under the fog as under a curtain
ESINTI = 2.2  # the air was reckoned with a breeze of a quarter of a metre a second (esinti.py); as slow as this it whirls alike at any speed, only sooner
# The night against the lamp: the full moon stands behind the wood, 28 degrees high, and comes through the fog towards who looks from the lake: a cold light behind
# everything the warm lamp lights from the front. Its blue is the eye's own, which in the dark takes the moon for bluer than it is.
AY, AY_RENK = 1.5, (0.46, 0.68, 1.0)  # what it lays on a square metre that faces it: a quarter of a lux
GECE, GECE_RENK = 0.39, (0.66, 0.85, 1.0)  # the sky, and what the same eye makes of its grey
GOK_SISTE = 0.29  # how bright the clouds are over the fog on the whole (measured on the sky of gece.py)
GOK = 1.5  # the brightest cloud as the eye sees it, in the same measure
IZLER, SPUR = (6.4, 21.0), 0.76  # from where to where the scan of a flooded rut lies in the road, and half the car's track
HAVA = KUTUP / "hava/kiyi_esintisi.npz"  # how the air moves over the shore (esinti.py)
KEPT = {}  # what is worked out once for all pictures
YOL_BAS = 7.0  # from here on the road's own ruts show, before that the lake has washed them away


# --- The frame ----------------------------------------------------------------------------------------------

def frame():
    """KIYI's place in the world: the lake's surface lies at LAKE_Z in it."""
    c, s = KIYI_YON[1], -KIYI_YON[0]
    size = math.hypot(c, s)
    m = Matrix(((c / size, -s / size, 0, KIYI_AT[0]), (s / size, c / size, 0, KIYI_AT[1]), (0, 0, 1, GOL_Z - ay.LAKE_Z), (0, 0, 0, 1)))
    return m


def world(x, y):
    m = frame()
    return m[0][0] * x + m[0][1] * y + m[0][3], m[1][0] * x + m[1][1] * y + m[1][3]


def local(x, y):
    m = frame()
    a, b = np.asarray(x) - m[0][3], np.asarray(y) - m[1][3]
    return m[0][0] * a + m[1][0] * b, m[0][1] * a + m[1][1] * b


class Wood:
    """The forest floor as it is drawn, asked for in the shore's frame."""
    CELL, X0, Y0, NX, NY = 0.5, -26.0, -18.0, 105, 97

    def __init__(self):
        me = bpy.data.meshes.get("ZEMIN_ham") or bpy.data.objects["ZEMIN_orman"].data  # before the road was sunk into it
        co = np.empty((len(me.vertices), 3))
        me.vertices.foreach_get("co", co.ravel())
        self.floor = tree = BVHTree.FromPolygons(co.tolist(), [tuple(p.vertices) for p in me.polygons])
        grid = np.empty((self.NX, self.NY))
        for i in range(self.NX):
            for j in range(self.NY):
                x, y = world(self.X0 + i * self.CELL, self.Y0 + j * self.CELL)
                grid[i, j] = tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))[0].z - GOL_Z + ay.LAKE_Z
        self.sharp, self.round = grid, blur(grid, 2)  # the mesh is flat between points 2.5 m apart: that shows only at a lake

    def at(self, x, y, grid=None):
        g = self.round if grid is None else grid
        u, v = np.clip((np.asarray(x, float) - self.X0) / self.CELL, 0, self.NX - 1.001), np.clip((np.asarray(y, float) - self.Y0) / self.CELL, 0, self.NY - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        u, v = u * u * (3 - 2 * u) * 0.5 + u * 0.5, v * v * (3 - 2 * v) * 0.5 + v * 0.5
        return (g[i, j] * (1 - u) + g[i + 1, j] * u) * (1 - v) + (g[i, j + 1] * (1 - u) + g[i + 1, j + 1] * u) * v

    def lie(self, x, y):
        """The strip is a plane, eased into the land over the two metres outside it; at the rim everything ends in the wood's own floor."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        x0, x1, y0, y1 = ay.STRIP
        off = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
        plane = smooth_step(2.0, 0.0, off)
        a0, a1, b0, b1 = YAKIN
        rim = np.minimum(np.minimum(x - a0, a1 - x), np.minimum(y - b0, b1 - y))
        land = self.at(x, y) * smooth_step(0.5, 4.0, rim) + self.at(x, y, self.sharp) * (1 - smooth_step(0.5, 4.0, rim))
        return ay.SLOPE * y * plane + land * (1 - plane)


# --- Ground and lake ----------------------------------------------------------------------------------------

def rows(mid):
    """How many rows of the road's grid there are before the finer patches with the footprints begin."""
    jump = np.flatnonzero(np.hypot(*np.diff(mid[:, :2], axis=0).T) > 0.2)
    return int(jump[0]) + 1 if len(jump) else len(mid)


def road_line():
    """The middle of the old road in this frame."""
    old = bpy.data.objects["YOL_eski_araba_yolu"].data
    across = 151  # points from one shoulder to the other, yol.py: 2 * HALF / DU + 1
    co = np.empty((len(old.vertices), 3), np.float32)
    old.vertices.foreach_get("co", co.ravel())
    mid = co[across // 2::across]
    mid = mid[:rows(mid)]
    return np.stack(local(mid[:, 0], mid[:, 1]), -1)


def road_meshes():
    return [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("YOL_eski_araba_yolu", "YOL_su_"))]


def off_road(x, y, line):
    near = line[(line[:, 1] > -20) & (line[:, 1] < 32)][::6]
    out = np.full(x.shape, 99.0)
    for p in near:
        out = np.minimum(out, np.hypot(x - p[0], y - p[1]))
    return out


def lay_shore(col, land, line):
    """Lake mud between the reeds, the wood's rotten leaves above it; under the road's ruts it is let down. Gives back how high it lies at any points."""
    x0, x1, y0, y1 = YAKIN
    x, y = np.arange(x0, x1 + 1e-6, INCE), np.arange(y0, y1 + 1e-6, INCE)
    X, Y = np.meshgrid(x, y, indexing="ij")
    B, patch = land.base(X, Y), land.patch(X, Y)
    leaves = smooth_step(0.36, 0.62, B + 0.30 * (fbm(X * 0.55, Y * 0.55, 61, 4) - 0.5))
    litter = ay.scan_height(KUTUP / "materials/decay_leaves", ay.LEAF)
    Z = land.relief(X, Y, B, patch * (1 - leaves)) + leaves * (0.010 + 2.0 * litter(X, Y))
    way = off_road(X[::8, ::8], Y[::8, ::8], line).repeat(8, 0).repeat(8, 1)[:len(x), :len(y)]
    Z -= 0.42 * smooth_step(2.0, 1.5, blur(way, 4)) * smooth_step(YOL_BAS, YOL_BAS + 1.5, Y)
    rim = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y))
    Z -= 0.12 * smooth_step(0.6, 0.0, rim)
    sheet = land.sheet(X, Y, B) - 0.02 * leaves
    into = ay.seam(X, Y)
    inside = into[:-1, :-1] > 0.5
    high = Z - 0.020 * smooth_step(0.20, 0.38, into)
    ay.grid_mesh(col, "KIYI_toprak", X, Y, high, ay.mud_material(KUTUP),
                 {"kesek": patch * (1 - leaves), "islak": land.wet(Z, B, sheet) * (1 - leaves), "film": land.film(Z, sheet) * (1 - leaves), "yaprak": leaves, "kayma": np.stack([*land.aside(X, Y), np.zeros_like(X)], -1)}, ~inside)
    s = 2
    low = ((sheet - Z) * smooth_step(0.26, 0.10, into) * (sheet > ay.LAKE_Z))[::s, ::s]  # under the lake's own skin it is the lake
    here = (low[:-1, :-1] > -0.02) & ~inside[::s, ::s][:low.shape[0] - 1, :low.shape[1] - 1] & (Y[::s, ::s][:-1, :-1] > -1.5)
    ay.grid_mesh(col, "KIYI_su_tabakasi_dis", X[::s, ::s], Y[::s, ::s], sheet[::s, ::s], ay.clear_water(), {"derin": low}, here)
    print("KIYI toprak", Z.size, "nokta", flush=True)

    def ground(p):
        a, b = (p[:, 0] - x0) / INCE, (p[:, 1] - y0) / INCE
        i, j = np.clip(a.astype(int), 0, len(x) - 2), np.clip(b.astype(int), 0, len(y) - 2)
        a, b = a - i, b - j
        return (high[i, j] * (1 - a) + high[i + 1, j] * a) * (1 - b) + (high[i, j + 1] * (1 - a) + high[i + 1, j + 1] * a) * b

    return ground


def in_sight(x, y, reach=0.0):
    """Whether something that stands there, and reaches so far, would hide what must be seen."""
    for (ax, ay_), (bx, by), wide in ACIK:
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay_) * (by - ay_)) / ((bx - ax) ** 2 + (by - ay_) ** 2)))
        if math.hypot(x - ax - t * (bx - ax), y - ay_ - t * (by - ay_)) < wide + reach:
            return True
    return False


def of_the_wood(wood, line, ground):
    """What was set on the wood's own floor here before the lake washed it out stands on the shore's ground now; what the water has taken is gone."""
    x0, x1, y0, y1 = YAKIN
    roots = {o["agaci"]: o for o in bpy.data.objects if o.get("agaci", "") in bpy.data.objects}  # the plate of soil a fallen tree has torn out goes where the tree goes
    moved, gone = [], 0
    for name in ("YOL_taban", "YOL_otlar", "ORMAN"):
        for o in [o for o in bpy.data.collections[name].objects if o.get("agaci") not in roots] if name in bpy.data.collections else ():
            u, v = (float(k) for k in local(*o.location[:2]))
            if o.type != "MESH" or not (x0 + 0.1 < u < x1 - 0.1 and y0 + 0.1 < v < y1 - 0.1) or o.name.startswith(("SURUNME", "yolot_")) and np.hypot(*(line - (u, v)).T).min() < 2.4:
                continue  # on the road itself it lies on the road
            whole = [o, roots[o.name]] if o.name in roots else [o]
            reach = max(o.scale) * float(np.ptp(np.array(o.bound_box)[:, :2], axis=0).max()) / 2
            if ay.STRIP[0] - reach < u < ay.STRIP[1] + reach and v < ay.STRIP[3] + reach or in_sight(u, v, 0.5 * reach):
                gone += len(whole)
                bpy.data.batch_remove(whole)  # where the congregation stands the lake has left nothing of the wood, nor where the mouth pours over the bank
                continue
            here, was = float(ground(np.array([[u, v]]))[0]), wood.floor.ray_cast(Vector((*o.location[:2], 60.0)), Vector((0, 0, -1)))[0].z - GOL_Z + ay.LAKE_Z
            if here < ay.LAKE_Z - 0.04:
                gone += len(whole)
                bpy.data.batch_remove(whole)
            else:
                for p in whole:
                    p["kiyidan_once"] = [w for row in p.matrix_basis for w in row]  # clear_away() puts it back there before the next shore is built
                    p.location.z += here - was
                moved += whole
    print("KIYI ormandan kalan", len(moved), "parça kıyının toprağına oturdu,", gone, "parça göle gitti", flush=True)
    return moved


def field(name, *channels):
    """Numbers as a picture that travels inside the scene file."""
    im = bpy.data.images.new(name, *channels[0].shape[::-1], float_buffer=True, is_data=True)
    px = np.ones((*channels[0].shape, 4), np.float32)
    for k, c in enumerate(channels):
        px[..., k] = c
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def passing(node, name, *channels):
    """Numbers as a picture for this moment only, in place of the one the node shows: a file, for Cycles sees a new path, but not new pixels."""
    import OpenImageIO as oiio
    folder = sis.workshop()
    turn = sum(1 for _ in folder.glob(f"{name}_*.exr"))
    path = folder / f"{name}_{turn}.exr"
    px = np.stack([*channels, *[np.ones_like(channels[0])] * (3 - len(channels))], -1).astype(np.float32)[::-1]
    out = oiio.ImageOutput.create(str(path))
    if not out or not out.open(str(path), oiio.ImageSpec(px.shape[1], px.shape[0], 3, "half")) or not out.write_image(np.ascontiguousarray(px)):
        raise SystemExit(f"KIYI: {path} yazılamadı")
    out.close()
    if node.image.source == "FILE" and not node.image.packed_file:
        node.image.filepath = str(path)
    else:  # the scene's own, still one: it lies packed in its file
        node.image = bpy.data.images.load(str(path))
        node.image.name, node.image.colorspace_settings.name = name, "Non-Color"
    if turn > 1:
        (folder / f"{name}_{turn - 2}.exr").write_bytes(b"")


def let(thing, **so):
    """Sets only what is not so already: a thing told to be as it is counts as changed, and Blender would read the whole wood again."""
    for k, v in so.items():
        old = getattr(thing, k)
        if not (math.isclose(old, v, rel_tol=1e-6) if isinstance(v, float) else old == v):
            setattr(thing, k, v)


def round_the_drops():
    """The corner of the square of water in which the fog's drops fall."""
    x, y = zip(*(d[:2] for d in DAMLALAR), strict=True)
    half = HALKA[0] * HALKA[1] / 2
    return (min(x) + max(x)) / 2 - half, (min(y) + max(y)) / 2 - half


# By so much the breaths of air on the lake are shifted that one lies wherever a picture sees the lamp mirrored: before the car, on the way to it from the bank and in the look back.
# On still water its image is a hard white disc.
ESEN = 22.25, -15.0, 0.0


def lake_water():
    """Its skin leans as a real water was measured to lean in the least of winds, and in rings where drops have fallen (su.py). It mirrors what Fresnel has
    it mirror; the rest goes in, bent, and there the peat swallows it (`peat`). A lamp's light is asked for straight, but weighed as the bent light it is (`let_in`)."""
    m, n = ay.fresh("KIYI_gol")
    deep, here = n.attribute("derin"), n.here()
    corner, wide = round_the_drops(), 512 * su.KARE
    breath = n.add("VectorMath", Vector=here)
    breath.inputs[1].default_value = ESEN
    air = n.ramp(n.noise(0.32, 3.0, breath.outputs[0]), 0.42, 0.64, 0.9, 2.6)  # here and there a breath of air lies on it and roughens it
    waves, circles = field("KIYI_dalga", *su.measured(KUTUP / "su/asit2019_kosu188.npz")), field("KIYI_halka", *su.rings(DAMLALAR, *corner, *HALKA))
    lean = [0.0, 0.0]
    for im, at, size, strong, beyond in ((waves, (0.0, 0.0), wide, n.calc("MULTIPLY", n.ramp(deep, 0.0, 0.20, 0.3 * SAKIN, SAKIN), air), "REPEAT"), (circles, corner, HALKA[0] * HALKA[1], 1.0, "CLIP")):
        x = n.add("TexImage", Vector=n.add("Mapping", Vector=here, Location=(-at[0] / size, -at[1] / size, 0.0), Scale=(1 / size, 1 / size, 1.0)).outputs[0])
        x.image, x.interpolation, x.extension = im, "Cubic", beyond
        lean = [n.calc("ADD", a, n.calc("MULTIPLY", b, strong)) for a, b in zip(lean, n.add("SeparateColor", Color=x.outputs[0]).outputs, strict=False)]
    up = n.add("VectorTransform", Vector=n.add("CombineXYZ", X=n.calc("MULTIPLY", lean[0], -1.0), Y=n.calc("MULTIPLY", lean[1], -1.0), Z=1.0).outputs[0])
    up.vector_type, up.convert_from, up.convert_to = "NORMAL", "OBJECT", "WORLD"
    wave = n.add("VectorMath", Vector=up.outputs[0])
    wave.operation = "NORMALIZE"
    wave = wave.outputs[0]
    inside = n.add("AddShader")
    n.put(inside.inputs[0], n.add("BsdfRefraction", Color=n.mix(n.ramp(deep, 1.0, 1.8), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)), Roughness=0.0, IOR=1.33, Normal=wave).outputs[0])
    n.put(inside.inputs[1], n.add("BsdfDiffuse", Color=n.mix(n.ramp(deep, 0.0, 0.5), (0.0, 0.0, 0.0), SUT)).outputs[0])
    skin = n.add("MixShader", Fac=n.add("Fresnel", IOR=1.33, Normal=wave).outputs[0])
    n.put(skin.inputs[1], inside.outputs[0])
    n.put(skin.inputs[2], n.add("BsdfAnisotropic", Color=(1.0, 1.0, 1.0), Roughness=0.02, Normal=wave).outputs[0])
    whole = n.add("MixShader", Fac=n.add("LightPath").outputs["Is Shadow Ray"])
    n.put(whole.inputs[1], skin.outputs[0])
    n.put(whole.inputs[2], n.add("BsdfTransparent", Color=ay.let_in(n, TURBA)).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], whole.outputs[0])
    return m


def peat(col):
    """The body of the water down to its bed: what it swallows of the light on every metre of its way."""
    me = box("KIYI_turba", YAKIN[1], YAKIN[2], 10.0, ay.LAKE_Z - 3.0, ay.LAKE_Z - 0.0005)
    m, n = ay.fresh("KIYI_turba")
    swallows = n.calc("MULTIPLY", max(TURBA), n.calc("SUBTRACT", 1.0, n.add("LightPath").outputs["Is Shadow Ray"]))  # what a lamp's light loses the skin has reckoned already
    n.put(n.add("OutputMaterial").inputs["Volume"], n.add("VolumeAbsorption", Color=tuple(1.0 - a / max(TURBA) for a in TURBA), Density=swallows).outputs[0])
    me.materials.append(m)
    col.objects.link(bpy.data.objects.new(me.name, me))


def lay_lake(col, land):
    """A disc that runs under the land: the ground itself draws the shoreline."""
    m = lake_water()
    x0, x1, y0, y1 = YAKIN[0], YAKIN[1], YAKIN[2], 10.0
    s = 0.05
    X, Y = np.meshgrid(np.arange(x0, x1 + 1e-6, s), np.arange(y0, y1 + 1e-6, s), indexing="ij")
    B = land.base(X, Y)
    down = ay.LAKE_Z - land.relief(X, Y, B, land.patch(X, Y))
    here = np.maximum.reduce([down[:-1, :-1], down[1:, :-1], down[:-1, 1:], down[1:, 1:]]) > -0.02
    ay.grid_mesh(col, "GOL_karasu", X, Y, np.full(X.shape, ay.LAKE_Z), m, {"derin": down}, here)
    mx, my = (float(v) for v in local(*GOL_ORTA))
    U, V = np.meshgrid(np.arange(-200, 121, 2.0), np.arange(-180, 61, 2.0), indexing="ij")
    cx, cy = U[:-1, :-1] + 1, V[:-1, :-1] + 1
    out = (np.hypot(cx - mx, cy - my) < GOL_R) & ~((cx > x0) & (cx < x1) & (cy > y0) & (cy < y1))
    ay.grid_mesh(col, "GOL_karasu_uzak", U, V, np.full(U.shape, ay.LAKE_Z), m, {"derin": np.full(U.shape, 2.0)}, out)


def cut_road(line):
    """Below YOL_BAS the lake has washed the ruts out: road, water and weeds begin above it. The wood's floor sinks under the new shore."""
    x0, x1, y0, y1 = YAKIN
    for ob in road_meshes():
        me = ob.data
        raw = me.copy()  # clear_away() gives it back before the next shore is cut
        raw.name, raw.use_fake_user, me["kiyi_ham"] = f"KIYI_ham_{ob.name}", True, ob.name
        co = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get("co", co.ravel())
        u, v = local(co[:, 0], co[:, 1])
        way = "kenar" if "kenar" in me.attributes else "derinlik"
        was = np.empty(len(co), np.float32)
        me.attributes[way].data.foreach_get("value", was)
        torn = v + 1.6 * (fbm(u * 0.9, v * 0.9, 71, 3) - 0.5)
        was = was * smooth_step(YOL_BAS + 0.4, YOL_BAS + 2.0, torn) if way == "kenar" else was - 0.10 * smooth_step(YOL_BAS + 2.4, YOL_BAS + 1.0, torn)
        me.attributes[way].data.foreach_set("value", was.astype(np.float32))
        co[:, 2] -= 0.6 * smooth_step(YOL_BAS, YOL_BAS - 0.8, v)
        me.vertices.foreach_set("co", co.ravel())
        if "islak" in me.attributes:  # near the lake everything is soaked: a dry bank lights up like snow in the headlight
            me.attributes["islak"].data.foreach_get("value", was)
            me.attributes["islak"].data.foreach_set("value", np.maximum(was, smooth_step(20.0, 13.0, torn)).astype(np.float32))
        me.update()
    floor = bpy.data.objects["ZEMIN_orman"].data
    co = np.empty((len(floor.vertices), 3), np.float32)
    floor.vertices.foreach_get("co", co.ravel())
    u, v = local(co[:, 0], co[:, 1])
    inner = (u > x0 + 2.6) & (u < x1 - 2.6) & (v > y0 + 2.6) & (v < y1 - 2.6)
    if not floor.get("kiyi_indi"):
        co[inner, 2] -= 0.8
        floor["kiyi_indi"] = True
    floor.vertices.foreach_set("co", co.ravel())
    floor.update()
    gone = 0
    for name in ("YOL_otlar", "ORMAN"):
        for o in list(bpy.data.collections[name].objects) if name in bpy.data.collections else ():
            u, v = (float(k) for k in local(*o.location[:2]))
            if name == "YOL_otlar" and v < YOL_BAS + 0.5 and abs(u) < 30 or name == "ORMAN" and v < 7.5 and abs(u) < 14:
                bpy.data.objects.remove(o)
                gone += 1
    print("KIYI yoldan kalkan", gone, flush=True)


def running_water():
    """Black water that creeps down a rut: drawn out along its way, it mirrors what stands over the lake as two long ribbons."""
    m, n = ay.fresh("KIYI_kosan_su")
    way = n.add("CombineXYZ", X=n.calc("MULTIPLY", n.attribute("boy"), 0.30), Y=n.attribute("en")).outputs[0]
    wave = n.add("Bump", Height=n.calc("ADD", n.noise(9.0, 3.0, way), n.calc("MULTIPLY", n.noise(34.0, 2.0, way), 0.25)), Distance=0.004, Strength=0.5)
    b = n.add("BsdfPrincipled", Base_Color=(0.004, 0.005, 0.005), Roughness=0.03, Normal=wave.outputs[0])
    b.inputs["IOR"].default_value = 1.33
    n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
    return m


def wheel_tracks(col):
    """The last fifteen metres to the lake are the scan of a flooded wheel rut, bent along the road's two ruts; a film of black water creeps
    down them to the lake."""
    old = bpy.data.objects["YOL_eski_araba_yolu"].data
    co = np.empty((len(old.vertices), 3), np.float32)
    old.vertices.foreach_get("co", co.ravel())
    n = rows(co[75::151])
    u, v = local(co[:n * 151, 0], co[:n * 151, 1])
    road = np.stack([u, v, co[:n * 151, 2] - GOL_Z + ay.LAKE_Z], -1).reshape(n, 151, 3)
    road = road[(road[:, 75, 1] > IZLER[0] - 3) & (road[:, 75, 1] < IZLER[1] + 3)]
    if road[0, 75, 1] > road[-1, 75, 1]:
        road = road[::-1]
    mid = road[:, 75, :2]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(mid, axis=0).T))])
    side = np.stack([np.gradient(mid[:, 1], s), -np.gradient(mid[:, 0], s)], -1)
    side /= np.linalg.norm(side, axis=1)[:, None]
    begin, end = np.interp(IZLER, mid[:, 1], s)
    across = ((road[:, :, :2] - mid[:, None]) * side[:, None]).sum(-1)
    scan = scanned("camur_yol_matousekfoto", shade=(0.40, 0.38, 0.35), middle=False)[0]
    shape = np.empty((len(scan.vertices), 3), np.float32)
    scan.vertices.foreach_get("co", shape.ravel())
    long = float(np.ptp(shape[:, 0]))
    water, pieces = running_water(), 0
    for k in (-1, 1):
        near = np.abs(across - k * SPUR) < 0.55
        lie = np.array([np.median(z[m]) for z, m in zip(road[:, :, 2], near, strict=True)])
        lie = np.convolve(np.pad(lie, 12, "edge"), np.hanning(25) / np.hanning(25).sum(), "valid")

        def bed(a, lie=lie):
            """How high the rut lies there before the scan's own shape comes on top."""
            return np.interp(a, s, lie) - 0.035

        all_, start, flip = [], begin - 0.2, k > 0
        while start < end:
            me = scan.copy()
            x, t, h = shape[:, 0] - shape[:, 0].min(), shape[:, 1], shape[:, 2]
            if flip:
                x, t = long - x, -t
            a = start + x
            dive = 0.16 * smooth_step(0.50, 0.66, np.abs(t)) + 0.10 * smooth_step(begin + 0.7, begin - 0.2, a) + 0.05 * smooth_step(0.25, 0.0, np.minimum(x, long - x))
            z = bed(a) + h - dive
            c = np.stack([np.interp(a, s, mid[:, q]) + np.interp(a, s, side[:, q]) * (k * SPUR + t) for q in (0, 1)] + [z], -1)
            me.vertices.foreach_set("co", c.astype(np.float32).ravel())
            me.update()
            me.name = "KIYI_yol_izi"
            col.objects.link(bpy.data.objects.new("KIYI_yol_izi", me))
            all_.append(np.stack([a, t, z], -1))
            start, flip, pieces = start + long - 0.22, not flip, pieces + 1
        all_ = np.concatenate(all_)
        cell = 0.03
        A, T = np.meshgrid(np.arange(begin, end, cell), np.arange(-0.54, 0.54, cell), indexing="ij")
        i, j = np.round((all_[:, 0] - begin) / cell).astype(int), np.round((all_[:, 1] + 0.54) / cell).astype(int)
        ok = (i >= 0) & (i < A.shape[0]) & (j >= 0) & (j < A.shape[1])
        many = np.bincount(i[ok] * A.shape[1] + j[ok], minlength=A.size).reshape(A.shape)
        high = np.bincount(i[ok] * A.shape[1] + j[ok], weights=all_[ok, 2], minlength=A.size).reshape(A.shape)
        high = np.where(many > 0, high / np.maximum(many, 1), bed(A))
        # running water has one even fall, whatever the ground does under it: every fold in it mirrored like the edge of a board
        even = np.arange(s[0], s[-1], 0.05)
        fall = np.convolve(np.pad(np.interp(even, s, lie), 30, "edge"), np.hanning(61) / np.hanning(61).sum(), "valid")
        level = np.interp(A, even, fall) - 0.035 + 0.042
        X, Y = (np.interp(A, s, mid[:, q]) + np.interp(A, s, side[:, q]) * (k * SPUR + T) for q in (0, 1))
        low = level - high
        ay.grid_mesh(col, f"KIYI_yol_su_{k}", X, Y, level, water, {"derin": low, "boy": A, "en": T}, np.maximum.reduce([low[:-1, :-1], low[1:, :-1], low[:-1, 1:], low[1:, 1:]]) > 0)
    # what the scan covers sinks: the old ruts and the water that stood in them
    for ob in road_meshes():
        co = np.empty((len(ob.data.vertices), 3), np.float32)
        ob.data.vertices.foreach_get("co", co.ravel())
        u, v = local(co[:, 0], co[:, 1])
        over = (np.abs(u) < 6) & (v > IZLER[0] - 1) & (v < IZLER[1] + 1)
        tree = KDTree(len(mid))
        for q, p in enumerate(mid):
            tree.insert((*p, 0), q)
        tree.balance()
        at = np.array([tree.find((a, b, 0))[1] for a, b in zip(u[over], v[over], strict=True)], int)
        if len(at):
            t = (u[over] - mid[at, 0]) * side[at, 0] + (v[over] - mid[at, 1]) * side[at, 1]
            down = 0.30 * smooth_step(0.55, 0.42, np.abs(np.abs(t) - SPUR)) * smooth_step(end + 0.1, end - 0.4, s[at])
            co[over, 2] -= down if ob.name.startswith("YOL_eski") else 0.4 * smooth_step(end + 0.1, end - 0.4, s[at])
            ob.data.vertices.foreach_set("co", co.ravel())
            ob.data.update()
    print("KIYI yol izi", pieces, "parca", flush=True)


def thick_ears():
    """With a lamp behind it an ear of grass stays dark and only its fringe glows; the road's grass let the light through like a leaf. Forty
    metres round the shore the mist has soaked it."""
    m = bpy.data.materials.get("kuru_ot_basak")
    if not m or m.get("kiyi_kalin"):
        return
    m["kiyi_kalin"] = True
    n = ay.Nodes(m.node_tree)
    leaf = next(k for k in n.t.nodes if k.type == "MIX_SHADER" and any(w.from_node.type == "BSDF_TRANSLUCENT" for w in k.inputs[2].links))
    seen = n.add("TexImage")
    seen.image = ay.picture(KUTUP / "materials/foliage_002/kalinlik.png", True)
    n.put(leaf.inputs[0], n.ramp(seen.outputs[0], 0.25, 0.75, 0.50, 0.02))
    off = n.add("VectorMath", Vector=n.add("NewGeometry").outputs["Position"])
    off.operation, off.inputs[1].default_value = "DISTANCE", (*KIYI_AT, GOL_Z)
    wet = n.add("MixRGB", Fac=n.ramp(off.outputs["Value"], 30.0, 48.0, 1.0, 0.0), Color2=(0.40, 0.36, 0.31, 1.0))
    wet.blend_type = "MULTIPLY"
    dry = next(k for k in n.t.nodes if k.type == "BSDF_DIFFUSE").inputs["Color"]
    n.put(wet.inputs[1], dry.links[0].from_socket)
    for k in [k for k in n.t.nodes if k.type in ("BSDF_DIFFUSE", "BSDF_TRANSLUCENT")]:
        n.put(k.inputs["Color"], wet.outputs[0])


def soak(materials, shade=(0.30, 0.29, 0.28)):
    """Wet wood is dark and has a dull shine."""
    for m in {m for m in materials if m and not m.get("islatildi")}:
        nt, m["islatildi"] = m.node_tree, True
        skin = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for socket, by in (("Base Color", (*shade, 1)), ("Roughness", (0.62, 0.62, 0.62, 1))):
            link = next(iter(skin.inputs[socket].links), None)
            if link:
                dark = nt.nodes.new("ShaderNodeMixRGB")
                dark.blend_type, dark.inputs[0].default_value, dark.inputs[2].default_value = "MULTIPLY", 1.0, by
                nt.links.new(link.from_socket, dark.inputs[1])
                nt.links.new(dark.outputs[0], skin.inputs[socket])


def drowned(name):
    """A dead tree of the wood, black with water: a copy, the ones on dry land stay as they are."""
    me = bpy.data.meshes[name].copy()
    me.name = f"KIYI_{name}"
    for k, m in enumerate(me.materials):
        me.materials[k] = m.copy()
        me.materials[k].name = f"KIYI_{m.name}"
    soak(me.materials, (0.085, 0.085, 0.085))
    return me


def scanned(name, wanted="", shade=(0.30, 0.29, 0.28), middle=True):
    """The scans of one library file as meshes at their real size, middle over the origin; wet through, as everything is here (shade None: dry)."""
    have = sorted((m for m in bpy.data.meshes if m.get("kiyi_tarama") == name), key=lambda m: m["sira"])
    if have and len(have) == have[0].get("kac"):
        return have
    for m in have:  # only a part of the scan has come along into this file
        del m["kiyi_tarama"]
    file = next((KUTUP / "models" / name).glob("*.blend"), None)
    if file:
        with bpy.data.libraries.load(str(file)) as (src, dst):
            dst.objects = [o for o in src.objects if wanted in o]
        found = [o for o in dst.objects if o]
    else:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(next((KUTUP / "models" / name).glob("*.gltf"))))
        found = [o for o in bpy.data.objects if o not in before]
    out = []
    for o in found:
        if o.type == "MESH":
            me = o.data
            me.transform(o.matrix_basis)
            co = np.empty((len(me.vertices), 3), np.float32)
            me.vertices.foreach_get("co", co.ravel())
            if middle:
                me.transform(Matrix.Translation((-(co[:, 0].min() + co[:, 0].max()) / 2, -(co[:, 1].min() + co[:, 1].max()) / 2, 0)))
            me.name, me["kiyi_tarama"], me.use_fake_user = f"KIYI_{me.name}", name, True
            out.append(me)
        bpy.data.objects.remove(o)
    if shade:
        soak([m for me in out for m in me.materials], shade)
    out.sort(key=lambda m: m.name)
    for k, me in enumerate(out):
        me["sira"], me["kac"] = k, len(out)
    return out


SOAKED = 700.0  # kg/m3 of wood that has long been in the lake and has not sunk yet


def driftwood(col, land):
    """A dark line a hand above the water, as on every lake, and what is too heavy for the lake to carry farther."""
    rnd = random.Random(23)

    def ground(x, y):
        a, b = np.array([x]), np.array([y])
        return float(land.base(a, b)[0])

    def lay(me, x, y, z, turn, tilt=0.0, roll=0.0, size=1.0):
        o = bpy.data.objects.new("KIYI_suruntu", me)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y") @ Matrix.Rotation(roll, 3, "X"), (size, size, size))
        col.objects.link(o)
        return o

    # the lake has risen since these trees stood on land, and their roots still hold them; one of them holds its last branch out over the shoes
    tall, forked, rooted = drowned("Aset_tree_L_rlthg_LOD0"), drowned("Aset_tree_stump_L_qlEtl_LOD0"), []
    for me, x, y, turn, size in ((tall, -6.0, 1.4, -0.15, 0.80), (forked, 8.2, -7.6, 1.1, 0.95), (tall, -14.5, -9.0, 2.2, 1.0), (forked, 15.5, -3.5, 4.0, 1.1), (forked, -10.5, -13.0, 5.2, 0.8)):
        o = lay(me, x, y, ground(x, y) - 0.10, turn, 0.05, -0.04, size)
        foot = otur.foot(me, 1.2 / size, 0.45) @ np.array(o.matrix_world.to_3x3()).T
        o.location.z = min(o.location.z, -otur.how_deep(foot, land.base(foot[:, 0] + x, foot[:, 1] + y)))
        o["koklu"] = True
        rooted.append(o)
    # three things a real shore has given (kiyi_yap.py): a trunk the waves have rounded, a tree that fell in, and the crumbling edge of a swamp
    log = scanned("kiyi_kutuk_envirest", shade=(0.13, 0.13, 0.13))[0]
    fallen = scanned("kiyi_agac_cihiris", shade=(0.22, 0.21, 0.20))[0]
    edge = scanned("bataklik_kenari_emcderm", shade=(0.24, 0.22, 0.20))[0]
    big = [lay(log, 7.0, -3.4, ay.LAKE_Z - 0.20, 2.5, 0.04, 0.3, 0.95), lay(fallen, -8.6, -3.2, ay.LAKE_Z - 0.16, 0.95, -0.07, 0.15, 1.0)]
    for o in big:
        o["kutuk"] = True
        print("KIYI", o.data.name, "karaya oturdu, dibe binen yük", round(otur.run_aground(o, ["KIYI_toprak"], SOAKED, ay.LAKE_Z)), "N", flush=True)
    for x, y, turn, size in ((-5.7, -0.5, 0.3, 1.15), (-8.0, 0.3, 2.6, 1.4), (-11.6, 0.2, 0.5, 1.5)):
        big.append(lay(edge, x, y, ground(x, y) - 0.11 * size, turn, rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), size))
    twigs = scanned("dry_branches_medium_01")
    bark = scanned("bark_debris_01", "LOD2")
    roots = scanned("single_root", "LOD2")
    x0, x1, y0, y1 = ay.STRIP

    def kept_free(x, y):
        """The strip of the shoes, and before the mouth."""
        return x0 - 0.5 < x < x1 + 0.5 and y0 - 0.6 < y < y1 + 0.4 or math.hypot(x - AGIZ[0], y - AGIZ[1]) < 1.3

    small = []
    for _ in range(60000):
        if len(small) >= 230:
            break
        x, y = rnd.uniform(-17, 17), rnd.uniform(-9, 7)
        if kept_free(x, y):
            continue
        h = ground(x, y) - ay.LAKE_Z
        if rnd.random() > math.exp(-((h - 0.15) / 0.05) ** 2) * float(smooth_step(0.42, 0.62, fbm(np.array([x * 0.45]), np.array([y * 0.45]), 81, 2))[0]):
            continue
        slope = math.atan2(ground(x, y + 0.3) - ground(x, y - 0.3), ground(x + 0.3, y) - ground(x - 0.3, y))  # uphill: what floats comes to lie across it
        kind = rnd.random()
        me = rnd.choice(twigs if kind < 0.62 else bark if kind < 0.92 else roots)
        small.append(lay(me, x, y, h + ay.LAKE_Z, slope + rnd.gauss(0, 0.45), rnd.uniform(-0.06, 0.06), rnd.uniform(-0.3, 0.3), rnd.uniform(0.55, 1.15)))
    lost = dusur.settle(small, [(bpy.data.objects["KIYI_toprak"], 0.015), *((o, 0.0) for o in [*rooted, *big])], weigh=SOAKED, rub=0.7,
                        stays=lambda o: not kept_free(*o.matrix_world.translation.xy))
    print("KIYI suruntu", len(small) - len(lost), "parça düşüp durdu,", len(lost), "kaldırıldı", flush=True)
    for o in lost:
        bpy.data.objects.remove(o)


# --- The mouth of the water channel -------------------------------------------------------------------------

ESIK = -0.12  # its sill under the lake: the black water goes on inside
COKUK = 0.30, 0.80  # behind the sill the floor has broken in: how deep, and how far in
BAKIS = 193.0  # where it looks, degrees from the frame's +x
WAY_IN = -0.80, 0.42, 1.40  # what stands out of the lake here is in the way of his eye: from one side to the other, so far out of it
STAND = 0.74, 0.74  # where he puts his lantern down to look in: so far to the right of the mouth's middle, so far out of it, at the water's edge


def mouth_frame():
    turn = math.radians(BAKIS)
    return Matrix.Translation((*AGIZ, ay.LAKE_Z + ESIK)) @ Matrix.Rotation(turn, 4, "Z"), np.array([math.cos(turn), math.sin(turn)]), np.array([-math.sin(turn), math.cos(turn)])


def channel(x, y):
    """How deep seventy years of water have worn the ground before the mouth."""
    _, out, left = mouth_frame()
    x, y = np.asarray(x, float) - AGIZ[0], np.asarray(y, float) - AGIZ[1]
    u, v = x * out[0] + y * out[1], x * left[0] + y * left[1]
    return 0.55 * smooth_step(-2.4, -2.1, u) * smooth_step(7.0, 3.0, u) * smooth_step(1.0 + 0.35 * np.clip(u, 0, 6), 0.45 + 0.30 * np.clip(u, 0, 6), np.abs(v - 0.1))


def weathered(m):
    """Stones that stand in the lake: slime and wet dark up to where it reaches, moss where rain lies on them."""
    nt = m.node_tree
    skin = next(k for k in nt.nodes if k.type == "BSDF_PRINCIPLED")
    n = ay.Nodes(nt)
    was = n.add("HueSaturation", Color=skin.inputs["Base Color"].links[0].from_socket, Saturation=0.42).outputs[0]  # the scan's stream had been orange with iron
    high = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z)
    torn = n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(4.0, 6.0), 0.5), 0.30)
    wet = n.ramp(n.calc("ADD", high, torn), 0.05, 0.34, 1.0, 0.0)
    slime = n.ramp(n.calc("ADD", high, n.calc("MULTIPLY", torn, 0.5)), 0.01, 0.10, 1.0, 0.0)
    moss = ay.mud_maps(n, KUTUP, 0.45, "moss_001")
    up = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2]
    grown = n.ramp(n.calc("ADD", n.calc("ADD", up, n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(3.0, 5.0), 0.5), 1.5)), n.calc("MULTIPLY", moss["disp"], 0.3)), 0.78, 0.98)
    green = n.mix(1.0, n.add("HueSaturation", Color=moss["diff"], Saturation=0.6).outputs[0], (0.26, 0.26, 0.20), "MULTIPLY")
    colour = n.mix(grown, was, green)
    colour = n.mix(wet, colour, n.mix(1.0, colour, (0.34, 0.34, 0.31), "MULTIPLY"))
    colour = n.mix(slime, colour, (0.010, 0.011, 0.007))
    n.put(skin.inputs["Base Color"], colour)
    rough = skin.inputs["Roughness"]
    dry = rough.links[0].from_socket if rough.links else rough.default_value
    # from as near as he bends the scan is smooth: the grain of a real rock lies over it and breaks the shine along its edges
    rock = ay.mud_maps(n, KUTUP, 0.55, "rock_wall_05")
    n.put(rough, n.mix(wet, n.mix(grown, dry, 0.85), n.ramp(rock["rough"], 0.35, 0.85, 0.24, 0.62)))
    grain = n.add("Bump", Height=n.calc("ADD", rock["disp"], n.calc("MULTIPLY", n.calc("MULTIPLY", moss["disp"], grown), 0.8)), Distance=0.006, Strength=0.8)
    for k in skin.inputs["Normal"].links:
        n.put(grain.inputs["Normal"], k.from_socket)
    n.put(skin.inputs["Normal"], grain.outputs[0])


def washed(co, back):
    """How deep the water that comes and goes at the mouth has taken the earth away before it; what stood on the left has slid after it. `back` leads into the
    frame of the mouth."""
    u, v = (co @ back[k, :3] + back[k, 3] for k in (0, 1))
    return 0.55 * smooth_step(-0.60, -0.36, v + 0.12 * (fbm(u * 5, v * 5, 97, 3) - 0.5)) * smooth_step(0.34, 0.14, v)


FINE_EARTH, LUMPS_GO = 0.011, 0.024  # metres: the mesh of a heap; how far the scan's own lumps are smoothed out, for a heap of its real size


def crumbled(pile, where, clod, earth, back):
    """A scanned pile of earth where it lies, larger than it was: of its form only the heap is kept (its lumps, blown up with it, hung in folds like leather), and the clods on
    it are those of the scanned mud, as high as they are there."""
    bm = bmesh.new()
    bm.from_mesh(pile)
    bm.transform(where)
    for _ in range(3):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > FINE_EARTH], cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new("KIYI_agiz_toprak")
    bm.to_mesh(me)
    bm.free()
    co, no = np.empty((len(me.vertices), 3), np.float32), np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", co.ravel())
    ends, sides = np.empty((len(me.edges), 2), np.int32), np.empty(len(me.loops), np.int32)
    me.edges.foreach_get("vertices", ends.ravel())
    me.loops.foreach_get("edge_index", sides)
    inner = np.ones(len(co), bool)
    inner[ends[np.bincount(sides, minlength=len(ends)) < 2].ravel()] = False
    far = np.linalg.norm(co[ends[:, 0]] - co[ends[:, 1]], axis=1).mean()
    many = np.maximum(np.bincount(ends.ravel(), minlength=len(co)), 1)
    for _ in range(round(2 * (LUMPS_GO * where.to_scale().x / far) ** 2)):
        mean = np.stack([(np.bincount(ends[:, 0], co[ends[:, 1], k], len(co)) + np.bincount(ends[:, 1], co[ends[:, 0], k], len(co))) / many for k in range(3)], 1)
        co[inner] = mean[inner]
    co[:, 2] -= washed(co, back)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    me.vertices.foreach_get("normal", no.ravel())
    side = np.abs(no) ** 4 + 1e-6
    side /= side.sum(1, keepdims=True)
    out = 0.0
    for size in (1.0, 2.6):  # as high as they were scanned, and once more, smaller, on their backs
        x, y, z = (co * size).T
        out = out + (side[:, 0] * clod(y, z, 0.012 * size) + side[:, 1] * clod(x, z, 0.012 * size) + side[:, 2] * clod(x, y, 0.012 * size)) / size
    co += no * out[:, None]
    me.vertices.foreach_set("co", co.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    leaves = smooth_step(0.45, 0.80, no[:, 2]) * smooth_step(ay.LAKE_Z + 0.01, ay.LAKE_Z + 0.07, co[:, 2]) * (0.10 + 0.95 * smooth_step(0.36, 0.60, fbm(co[:, 0] * 3.2, co[:, 1] * 3.2, 99, 3)))
    for key, value in (("kesek", np.ones(len(co))), ("yaprak", leaves), ("islak", 1.0 * smooth_step(ay.LAKE_Z + 0.05, ay.LAKE_Z, co[:, 2]) - 0.45)):
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", value.astype(np.float32))
    me.materials.clear()
    me.materials.append(earth)
    me.update()
    return me


def pressed(heaps, spot):
    """Where he puts his lantern down, he has pressed the loose earth flat with his hand. The heap gives way, its clods stay; only under the foot they are crushed."""
    co = []
    for o in heaps:
        co.append(np.empty((len(o.data.vertices), 3), np.float32))
        o.data.vertices.foreach_get("co", co[-1].ravel())
    off = [np.hypot(*(p[:, :2] - spot).T) for p in co]
    bm = bmesh.new()
    for o in heaps:
        bm.from_mesh(o.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    seen = [tree.ray_cast(Vector((spot[0] + r * math.cos(k), spot[1] + r * math.sin(k), 9.0)), Vector((0, 0, -1)))[0] for r in np.arange(0.02, 0.44, 0.03) for k in range(12)]
    seen = np.array([(q.x - spot[0], q.y - spot[1], q.z) for q in seen if q])
    flat = float(np.median(seen[np.hypot(seen[:, 0], seen[:, 1]) < 0.09, 2]))
    form = lambda x, y: np.stack([x**i * y**j for i in range(4) for j in range(4 - i)], 1)
    fit = np.linalg.lstsq(form(seen[:, 0], seen[:, 1]), seen[:, 2] - flat, rcond=None)[0]
    for o, p, d in zip(heaps, co, off, strict=True):
        near = d < 0.40
        p[near, 2] -= smooth_step(0.34, 0.15, d[near]) * (form(*(p[near, :2] - spot).T) @ fit)
        p[near, 2] -= 0.90 * smooth_step(0.115, 0.070, d[near]) * (p[near, 2] - flat)
        o.data.vertices.foreach_set("co", p.ravel())
        o.data.update()
    return flat


def drowned_skin(me):
    """The hand in the mouth and its arm: a photograph of living skin close by, on the forearm with the tones of the scanned one, the blood gone out of it and
    sunk into the finger tips; mud of the bed in every fold and round the nails, and down the arm in the paths of a photographed leak, water running over
    it. The scans themselves bring wrinkles, sinews and nails."""
    m, n = ay.fresh("KIYI_agiz_el")

    def three(name):
        k = n.add("Attribute")
        k.attribute_name = name
        return k.outputs["Vector"]

    at = three("yer")  # its place on the open hand, in metres, and which way it looks there
    x, y, z = n.add("SeparateXYZ", Vector=at).outputs
    side, end, back = (n.calc("POWER", n.calc("ABSOLUTE", k), 4.0) for k in n.add("SeparateXYZ", Vector=three("yon")).outputs)
    flat, both = n.calc("DIVIDE", end, n.calc("ADD", n.calc("ADD", side, end), 1e-6)), n.calc("DIVIDE", back, n.calc("ADD", n.calc("ADD", side, end), back))

    def photo(file, wide, data=True, high=None, moved=0.0):
        """A photograph so many metres wide (and high), laid on from three sides, upright along the arm."""
        seen, up = [], (n.calc("MULTIPLY_ADD", k, 1 / (high or wide), moved) for k in (y, z, y))
        for u, v in zip((z, x, x), up, strict=True):
            k = n.add("TexImage", Vector=n.add("CombineXYZ", X=n.calc("MULTIPLY_ADD", u, 1 / wide, moved), Y=v).outputs[0])
            k.image = ay.picture(KUTUP / "materials" / file, data)
            seen.append(k.outputs[0])
        return n.mix(both, n.mix(flat, seen[0], seen[1]), seen[2])

    hand, twice = n.ramp(y, -0.045, 0.010), n.ramp(n.noise(13.0, 3.0, at), 0.44, 0.56)  # twice, or it would show that it repeats along the arm
    folds, tips, nail = (n.attribute(k) for k in ("kiris", "uc", "tirnak"))
    folds = n.calc("MULTIPLY", folds, hand)  # on the forearm only the seam and gaps of the scan are as deep: mud drew a line and a square there
    skins = [n.mix(twice, photo(file, 0.055, data), photo(file, 0.073, data, moved=0.37)) for file, data in (("human_materials_1/ten_ince.png", True), ("human_materials_1/ten_renk.png", False))]
    grain = n.add("RGBToBW", Color=skins[0]).outputs[0]
    pale = n.mix(1.0, n.add("HueSaturation", Color=skins[1], Saturation=0.18).outputs[0], (0.78, 1.00, 1.06), "MULTIPLY")
    pale = n.mix(1.0, n.mix(1.0, pale, three("ton"), "MULTIPLY"), n.ramp(grain, 0.22, 0.62, 0.45, 1.25), "MULTIPLY")  # its pores and fine lines
    blotch = n.noise(38.0, 5.0, at)
    livid = n.calc("MULTIPLY", n.ramp(n.calc("ADD", tips, n.calc("MULTIPLY", n.calc("SUBTRACT", blotch, 0.5), 1.6)), 0.15, 0.80), 0.85)
    skin = n.mix(livid, pale, n.mix(1.0, pale, (0.42, 0.33, 0.46), "MULTIPLY"))
    skin = n.mix(n.calc("MULTIPLY", nail, 0.85), skin, n.mix(1.0, pale, (0.72, 0.60, 0.55), "MULTIPLY"))
    skin = n.mix(n.calc("MULTIPLY", folds, 0.55), skin, n.mix(1.0, skin, (0.40, 0.30, 0.27), "MULTIPLY"))
    mud = ay.mud_maps(n, KUTUP, 0.35)
    rough = n.calc("MULTIPLY", n.calc("SUBTRACT", mud["disp"], 0.5), 0.45)
    lies = n.calc("ADD", n.calc("ADD", n.noise(26.0, 6.0, at), rough), n.calc("ADD", n.calc("MULTIPLY", folds, 0.18), n.calc("MULTIPLY", tips, 0.07)))
    soil = n.calc("MULTIPLY", n.ramp(lies, 0.56, 0.78, 0.0, 0.80), n.calc("SUBTRACT", hand, n.calc("MULTIPLY", nail, 0.6)))
    runs = photo("leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg", 0.30, high=0.42, moved=0.96)  # from the wrist into the water: begun anew at the elbow it read as a sleeve
    soil = n.calc("MAXIMUM", soil, n.calc("MULTIPLY", n.ramp(n.calc("ADD", runs, n.calc("MULTIPLY", n.calc("SUBTRACT", blotch, 0.5), 0.5)), 0.35, 1.00, 0.0, 0.34), n.calc("SUBTRACT", 1.0, hand)))
    earth = n.mix(1.0, mud["diff"], (0.20, 0.18, 0.155), "MULTIPLY")
    film = n.ramp(photo("leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg", 0.16), 0.08, 0.40)  # the water it came out of
    film = n.calc("MAXIMUM", film, n.ramp(n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z + 0.09, ay.LAKE_Z + 0.03))
    dull = n.mix(soil, n.mix(nail, n.ramp(grain, 0.30, 0.70, 0.46, 0.30), 0.20), n.calc("ADD", 0.35, n.calc("MULTIPLY", mud["rough"], 0.3)))
    b = n.add("BsdfPrincipled", Base_Color=n.mix(soil, skin, earth))
    n.put(b.inputs["Roughness"], n.mix(film, dull, 0.12))
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = 0.12, 0.004
    high = n.calc("ADD", n.calc("MULTIPLY", grain, 0.35), n.calc("ADD", n.calc("MULTIPLY", soil, 0.9), n.calc("MULTIPLY", film, 0.35)))
    n.put(b.inputs["Normal"], n.add("Bump", Height=high, Distance=0.0010, Strength=1.0).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
    me.materials.clear()
    me.materials.append(m)
    return me


# where scanned piles of earth lie before the wall: along it, out of it, how high, how large, how they are turned and lean
HEAPS = ((-0.96, 0.36, 0.06, 1.6, 1.45, 0.10), (-1.55, 0.42, 0.00, 1.7, 0.06, 0.20), (-1.90, 1.00, 0.02, 1.6, 0.25, 0.10), (-1.45, 1.25, -0.16, 1.5, 0.2, 0.0),
         (1.62, 0.36, 0.10, 2.4, 1.35, 0.0), (1.42, 0.98, -0.08, 2.0, 1.95, 0.0), (2.25, 1.15, -0.04, 1.8, 0.1, 0.0), (-2.45, 1.45, 0.02, 1.8, 0.3, 0.0), (-3.30, 1.60, 0.05, 2.0, -0.2, 0.0),
         (-2.90, 2.05, 0.02, 1.5, 0.5, 0.0), (3.2, 1.35, 0.0, 1.9, -0.3, 0.0), (*STAND, 0.10, 1.0, -2.97, 0.0))


def mouth(col, land):
    """A culvert of big dressed stones in a hump of the bank, as wide as a man who crawls. Beside it the bank has broken off and shows its
    roots: a scan too. The hump is a sheet that begins at the edges of both."""
    place, out, left = mouth_frame()
    turn = math.radians(BAKIS)
    stone = scanned("su_agzi_landofiron", shade=(0.40, 0.40, 0.38), middle=False)[0]
    for m in stone.materials:
        weathered(m)
    bm = bmesh.new()  # its lowest stones stand in the water; the scan ends three centimetres above it
    bm.from_mesh(stone)
    foot = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary and max(k.co.z for k in e.verts) < 0.25])["geom"]
    for k in foot:
        if isinstance(k, bmesh.types.BMVert):
            k.co.z -= 0.40
    # whoever holds on to its edge hangs in the water: there has to be room under the arm (the scan's floor lay in its way)
    for k in bm.verts:
        u, v, z = k.co
        if z < 0.08 and -0.37 < v < 0.44:
            k.co.z -= COKUK[0] * float(smooth_step(-0.03, -0.07, u) * smooth_step(-COKUK[1] - 0.04, -COKUK[1] + 0.02, u))
    bm.to_mesh(stone)
    bm.free()
    ob = bpy.data.objects.new("KIYI_agiz", stone)
    ob.matrix_world = place
    col.objects.link(ob)
    bank = scanned("root_cluster_01", shade=(0.30, 0.29, 0.28), middle=False)[0].copy()
    # towards the stones the scan ends in a clean edge that stood in the air before the wall: there the bank breaks down to the water
    v = np.empty((len(bank.vertices), 3), np.float32)
    bank.vertices.foreach_get("co", v.ravel())
    row = np.clip(((v[:, 1] + 1.8) / 0.05).astype(int), 0, 59)
    end = np.full(60, -9.0)
    np.maximum.at(end, row, v[:, 0])
    left_ = end[row] - v[:, 0] + 0.30 * (fbm(v[:, 0] * 2.5, v[:, 1] * 2.5, 97, 4) - 0.5)
    gone = smooth_step(0.42, 0.02, left_) * smooth_step(0.42, 0.05, v[:, 1])
    v[:, 2] -= gone * (0.95 + 0.5 * (fbm(v[:, 0] * 6, v[:, 1] * 6, 98, 4) - 0.5))
    bank.vertices.foreach_set("co", v.ravel())
    bank.attributes.new("koptu", "FLOAT", "POINT").data.foreach_set("value", smooth_step(0.10, 0.35, gone).astype(np.float32))
    bank.update()
    for m in bank.materials:
        skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        n = ay.Nodes(m.node_tree)
        # where it broke away its own photograph is drawn long: there, and in patches all over it, lies the scan of a dug wall of earth
        clods = laid(n, "excavated_soil_wall", 1.6)
        gone = n.calc("MAXIMUM", n.attribute("koptu"), n.ramp(n.noise(2.6, 5.0), 0.42, 0.62, 0.0, 0.75))
        fresh_ = n.mix(1.0, n.add("HueSaturation", Color=clods["diff"], Saturation=0.45).outputs[0], (0.19, 0.18, 0.165), "MULTIPLY")
        n.put(skin.inputs["Base Color"], n.mix(gone, n.add("HueSaturation", Color=skin.inputs["Base Color"].links[0].from_socket, Saturation=0.45, Value=0.8).outputs[0], fresh_))
        rough_ = n.add("Bump", Height=clods["disp"], Distance=0.025, Strength=gone)
        for k in skin.inputs["Normal"].links:
            n.put(rough_.inputs["Normal"], k.from_socket)
        n.put(skin.inputs["Normal"], rough_.outputs[0])
        n.put(skin.inputs["Roughness"], n.calc("MINIMUM", n.calc("MULTIPLY", skin.inputs["Roughness"].links[0].from_socket, 1.7), 0.95))  # damp earth, not foil
        for k in m.node_tree.nodes:
            if k.type == "NORMAL_MAP":
                k.inputs["Strength"].default_value = 0.5
        strewn(m)
    banks = []
    for v, u, z, size, side in ((-3.05, 0.26, 0.02, 1.0, 1), (3.05, 0.30, -0.12, 0.86, -1)):
        o = bpy.data.objects.new("KIYI_agiz_kokler", bank)
        o.matrix_world = place @ Matrix.LocRotScale(Vector((u, v, z)), Matrix.Rotation(math.radians(90 - 6 * side), 3, "Z"), (size * side, size, size))
        col.objects.link(o)
        banks.append(o)
    s = 0.035
    X, Y = np.meshgrid(np.arange(AGIZ[0] - 3.8, AGIZ[0] + 6.6, s), np.arange(AGIZ[1] - 6.8, AGIZ[1] + 7.2, s), indexing="ij")
    # the scan ends in a torn edge; from there on the land takes over its height and comes down to the shore
    me = stone.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x < -0.30], context="FACES")  # not the passage behind the wall
    bm.transform(ob.matrix_world)
    trees = [BVHTree.FromBMesh(bm)]
    bm.clear()
    for o in banks:
        me2 = bank.copy()
        me2.transform(o.matrix_world)
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
    trees.append(BVHTree.FromBMesh(bm))
    bm.free()
    bpy.data.meshes.remove(me)
    walls, slopes = (np.array([(tree.ray_cast(Vector((x, y, 5.0)), Vector((0, 0, -1)))[0] or (0, 0, np.nan))[2] for x, y in zip(X.ravel(), Y.ravel(), strict=True)]).reshape(X.shape) for tree in trees)
    H = np.fmax(walls, slopes)
    hit = ~np.isnan(H)
    pin = ~hit & (blur((~hit).astype(np.float32), 5) < 0.45)  # a crack between two stones is not the edge
    H = np.where(pin, blur(np.where(hit, H, 0.0), 4) / np.maximum(blur(hit.astype(np.float32), 4), 1e-3), H)
    hit |= pin
    B = land.base(X, Y)
    fill, have = np.where(hit, H, 0.0), hit.copy()
    for r in (2, 5, 12, 30, 60):
        weight = blur(have.astype(np.float32), r)
        new = ~have & (weight > 0.02)
        fill[new] = (blur(np.where(have, fill, 0.0), r) / np.maximum(weight, 1e-4))[new]
        have |= new
    for _ in range(3):
        fill = np.where(hit, H, blur(fill, 3))
    edge = hit & (blur(hit.astype(np.float32), 1) < 0.99)
    near = KDTree(int(edge.sum()))
    for i, (x, y) in enumerate(zip(X[edge], Y[edge], strict=True)):
        near.insert((x, y, 0), i)
    near.balance()
    away = np.array([near.find((x, y, 0))[2] for x, y in zip(X.ravel(), Y.ravel(), strict=True)]).reshape(X.shape)
    wander = 1.2 * (fbm(X * 0.6, Y * 0.6, 91, 3) - 0.5)
    rise = np.where(have, np.clip(fill - B, 0, None), 0) * smooth_step(4.2, 0.0, away + wander * smooth_step(0, 1.0, away))
    lump = (0.24 * (fbm(X * 1.3, Y * 1.3, 92, 4) - 0.5) + 0.05 * (fbm(X * 5, Y * 5, 93, 3) - 0.5)) * smooth_step(0.0, 0.6, away) * smooth_step(0.0, 0.5, rise)
    litter = ay.scan_height(KUTUP / "materials/decay_leaves", ay.LEAF)
    steep = blur(np.hypot(*np.gradient(np.where(have, B + rise, B), s)), 3)
    leaves = smooth_step(0.12, 0.40, rise) * smooth_step(0.75, 0.40, steep + 0.5 * (fbm(X * 2.2, Y * 2.2, 94, 4) - 0.5))  # on a steep place none stay lying
    Z = B - 0.05 * smooth_step(0.10, 0.0, rise) + rise + lump + leaves * 2.0 * litter(X, Y)
    goes, known = np.where(hit, 0.0, Z), ~hit
    for r in (2, 4, 8):
        weight = blur(known.astype(np.float32), r)
        new = ~known & (weight > 0.02)
        goes[new] = (blur(np.where(known, goes, 0.0), r) / np.maximum(weight, 1e-4))[new]
        known |= new
    # before the stones the way stays open: only what crumbles off the banks lies there
    U, V = -((X - AGIZ[0]) * out[0] + (Y - AGIZ[1]) * out[1]), (X - AGIZ[0]) * left[0] + (Y - AGIZ[1]) * left[1]
    front = (U < 0.12) & (V > -1.6) & (V < 1.9) & np.isnan(slopes)
    heap = np.where(np.isnan(slopes), -9.0, slopes - 0.02)
    for k in range(40):
        for axis in (0, 1):
            for by in (1, -1):
                heap = np.maximum(heap, np.roll(heap, by, axis) - s * (0.4 if k < 4 else 2.0))
    # and towards him it runs out as steep as damp earth lies
    heap = np.minimum(heap - 0.60, B - 0.04 + np.clip(0.16 + U, 0, None))
    heap += 0.16 * (fbm(X * 3.0, Y * 3.0, 95, 4) - 0.5) + 0.07 * (fbm(X * 9.0, Y * 9.0, 96, 3) - 0.5) + 1.7 * land.clod(X * 1.6, Y * 1.6)
    Z = np.where(front, heap, Z)
    goes, hit = np.where(front, heap, goes), hit & ~front
    leaves = np.where(front, 0.0, leaves)
    tucked = hit & (blur((~hit).astype(np.float32), 7) > 0.02)
    Z = np.where(hit, np.where(tucked & (goes - 0.25 < H), np.minimum(goes, H - 0.02), H - 0.03), Z)
    c = lambda a: np.maximum.reduce([a[:-1, :-1], a[1:, 1:], a[1:, :-1], a[:-1, 1:]])
    # it reaches two fingers under the scan, but never hangs down over the face of its wall
    all_hit = hit[:-1, :-1] & hit[1:, 1:] & hit[1:, :-1] & hit[:-1, 1:]
    there = (~all_hit | (c(tucked) > 0) & (c(Z) + c(-Z) < 0.12)) & (c(rise) > 0.02) & (c(Z) + c(-Z) < 0.30) & (c(Z) > ay.LAKE_Z - 0.6)
    earth = ay.mud_material(KUTUP).copy()  # the mud of the lake is grey; what comes off this bank is as brown as the bank
    earth.name = "KIYI_agiz_toprak"
    n = ay.Nodes(earth.node_tree)
    skin = next(k for k in earth.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    n.put(skin.inputs["Base Color"], n.mix(1.0, skin.inputs["Base Color"].links[0].from_socket, (0.62, 0.50, 0.42), "MULTIPLY"))
    hump = ay.grid_mesh(col, "KIYI_agiz_tumsek", X, Y, Z, earth, {"kesek": 1 - leaves, "islak": np.where(front, 1.5 * smooth_step(ay.LAKE_Z + 0.10, ay.LAKE_Z + 0.01, Z) - 0.6, 0.35 + 0.65 * smooth_step(0.25, 0.05, rise)), "yaprak": leaves}, there)
    # on a slope no water stands: what crumbled is damp and dull, only the lake's own edge on it shines
    fallen = earth.copy()
    fallen.name = "KIYI_agiz_kesek"
    n = ay.Nodes(fallen.node_tree)
    skin = next(k for k in fallen.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    high = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z)
    n.put(skin.inputs["Roughness"], n.calc("MAXIMUM", skin.inputs["Roughness"].links[0].from_socket, n.ramp(n.calc("ADD", high, n.calc("MULTIPLY", n.noise(14.0), 0.03)), 0.012, 0.03, 0.25, 0.78)))
    n.put(skin.inputs["Specular IOR Level"], n.calc("MULTIPLY", skin.inputs["Specular IOR Level"].links[0].from_socket, 0.56))
    clods, grain, dug = ay.mud_maps(n, KUTUP, ay.CLOD)["disp"], ay.mud_maps(n, KUTUP, 0.55, "damp_sand"), ay.mud_maps(n, KUTUP, 0.9, "excavated_soil_wall")
    earthy = n.mix(1.0, n.add("HueSaturation", Color=dug["diff"], Saturation=0.35).outputs[0], (0.150, 0.142, 0.130), "MULTIPLY")
    n.put(skin.inputs["Base Color"], n.mix(1.0, n.mix(0.75, skin.inputs["Base Color"].links[0].from_socket, earthy), n.mix(n.ramp(clods, 0.30, 0.62), (0.40, 0.39, 0.38), (1.0, 1.0, 1.0)), "MULTIPLY"))
    coarse = n.add("Bump", Height=dug["disp"], Distance=0.022, Strength=1.0, Normal=skin.inputs["Normal"].links[0].from_socket).outputs[0]
    n.put(skin.inputs["Normal"], n.add("Bump", Height=grain["disp"], Distance=0.005, Strength=0.8, Normal=coarse).outputs[0])
    strewn(fallen)
    pile = scanned("dirt_pile_coozy")[0]
    clod = ay.scan_height(KUTUP / "materials/brown_mud_03", ay.CLOD)
    heaps = []
    for v, u, z, size, turned, lean in HEAPS:
        way = place @ Matrix.LocRotScale(Vector((u, v, z - 0.09)), Matrix.Rotation(lean, 3, "Y") @ Matrix.Rotation(turned, 3, "Z"), (size, size * 0.9, size * 1.05))
        heaps.append(bpy.data.objects.new("KIYI_agiz_toprak", crumbled(pile, way, clod, fallen, np.array(place.inverted()))))
        col.objects.link(heaps[-1])
    spot = np.array(AGIZ) + STAND[1] * out + STAND[0] * left
    print("KIYI agiz: fenerin yeri suyun", round(1000 * (pressed(heaps, spot) - ay.LAKE_Z)), "mm üstünde", flush=True)
    # from inside, somebody holds on to the stone: a left hand scanned as it grasps, its pads on the scanned edge (kiyi_yap.py), bled white
    # by the lake; its arm comes up out of the black water
    hand = bpy.data.objects.new("KIYI_agiz_el", drowned_skin(scanned("el_kavrayan_thunk3d", middle=False)[0]))
    hand.matrix_world = place
    col.objects.link(hand)
    for m in stone.materials:  # the water that ran from it down the stone
        skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        n = ay.Nodes(m.node_tree)
        at = n.add("TexCoord")
        at.object = hand
        x, y, z = n.add("SeparateXYZ", Vector=n.add("Mapping", Vector=at.outputs["Object"], Location=(0.0, 0.385, -0.495)).outputs[0]).outputs
        run = n.noise(1.0, 4.0, n.add("Mapping", Vector=at.outputs["Object"], Scale=(3.0, 24.0, 3.2)).outputs[0])
        beside = n.calc("ABSOLUTE", y)
        under = n.calc("MULTIPLY", n.ramp(z, 0.075, 0.01), n.ramp(n.calc("ADD", beside, n.calc("MULTIPLY", n.calc("SUBTRACT", run, 0.5), 0.16)), 0.115, 0.080))
        wet = n.calc("MULTIPLY", n.calc("MULTIPLY", under, n.ramp(x, -0.05, 0.0)), n.ramp(n.calc("ADD", run, n.calc("MULTIPLY", z, 0.45)), 0.26, 0.52))
        n.put(skin.inputs["Base Color"], n.mix(wet, skin.inputs["Base Color"].links[0].from_socket, n.mix(1.0, skin.inputs["Base Color"].links[0].from_socket, (0.42, 0.42, 0.40), "MULTIPLY")))
        n.put(skin.inputs["Roughness"], n.mix(wet, skin.inputs["Roughness"].links[0].from_socket, 0.14))
    # after a metre and three quarters of stone comes nothing
    end = bpy.data.meshes.new("KIYI_agiz_dip")
    end.from_pydata([(-1.75, -0.9, -0.4), (-1.75, 0.9, -0.4), (-1.75, 0.9, 1.1), (-1.75, -0.9, 1.1)], [], [(0, 1, 2, 3)])
    m, n = ay.fresh("KIYI_agiz_dip")
    n.put(n.add("OutputMaterial").inputs[0], n.add("BsdfDiffuse", Color=(0.0, 0.0, 0.0)).outputs[0])
    end.materials.append(m)
    hole = bpy.data.objects.new("KIYI_agiz_dip", end)
    hole.matrix_world = ob.matrix_world
    col.objects.link(hole)
    # what grows on it hangs over its stones
    rnd = random.Random(77)
    grid = lambda a, x, y: float(a[min(max(round((x - X[0, 0]) / s), 0), X.shape[0] - 1), min(max(round((y - Y[0, 0]) / s), 0), X.shape[1] - 1)])
    grass = [g for k, shade in (("grass_medium_01", (0.30, 0.25, 0.18)), ("grass_medium_02", (0.32, 0.26, 0.19))) for g in scanned(k, "LOD0", shade) or scanned(k, shade=shade) if len(g.polygons) > 60]
    for m in {m for g in grass for m in g.materials}:  # its small white flowers have withered: in the lantern they were white specks
        skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        n = ay.Nodes(m.node_tree)
        n.put(skin.inputs["Base Color"], n.mix(1.0, skin.inputs["Base Color"].links[0].from_socket, (0.075, 0.066, 0.045), "DARKEN"))
        for k in skin.inputs["Metallic"].links:
            m.node_tree.links.remove(k)
        n.put(skin.inputs["Roughness"], n.calc("MAXIMUM", skin.inputs["Roughness"].links[0].from_socket, 0.6))
        skin.inputs["Specular IOR Level"].default_value = 0.25
    litter_ = [*scanned("bark_debris_01", "LOD2"), *scanned("dry_branches_medium_01")]
    n_ = 0
    for _ in range(12000):
        if n_ >= 900:
            break
        u, v = rnd.triangular(-1.0, 4.5, 0.2), rnd.uniform(-6.0, 5.2)
        x, y = AGIZ[0] - u * out[0] + v * left[0], AGIZ[1] - u * out[1] + v * left[1]
        on_stone = grid(hit, x, y)
        z = grid(H if on_stone else Z, x, y)
        if grid(rise, x, y) < 0.25 and not on_stone or z < ay.LAKE_Z + 0.30 or on_stone and (grid(steep, x, y) > 1.6 or rnd.random() < 0.4):
            continue
        wood_ = rnd.random() < 0.10 and not on_stone
        o = bpy.data.objects.new("KIYI_agiz_dal" if wood_ else "KIYI_agiz_ot", rnd.choice(litter_ if wood_ else grass))
        lean = 0.0 if wood_ else (0.75 if -0.1 < u < 0.7 else 0.20) + rnd.gauss(0, 0.15)
        size = rnd.uniform(0.35, 0.6) if wood_ else rnd.uniform(0.6, 1.25)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.02)), Matrix.Rotation(turn + rnd.gauss(0, 0.5), 3, "Z") @ Matrix.Rotation(lean, 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        col.objects.link(o)
        n_ += 1
    # stones that have fallen out of it lie in what came down before them
    rocks = [r for k in ("rock_moss_set_01", "rock_moss_set_02") for r in scanned(k, shade=(0.23, 0.22, 0.20))]
    for m in {m for r in rocks for m in r.materials}:
        weathered(m)
        strewn(m)
    bm = bmesh.new()
    for o in heaps:
        bm.from_mesh(o.data)
    under = BVHTree.FromBMesh(bm)
    bm.free()
    span = {r.name: np.ptp(np.array([c.co for c in r.vertices]), axis=0) for r in rocks}
    lies, mud = [], bpy.data.objects["KIYI_toprak"]

    def bottom(x, y):
        """How high the bed of the lake is there."""
        hit, over = mud.ray_cast(Vector((x, y, 9.0)), Vector((0, 0, -1)))[:2]
        return over.z if hit else -9.0

    def lay_stone(v, u, wide, limit):
        """Holds one over what lies there already; over the limit nothing stays lying."""
        x, y = AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1]
        top = under.ray_cast(Vector((x, y, 4.0)), Vector((0, 0, -1)))[0]
        z = max(top.z if top else -9.0, bottom(x, y), grid(np.fmax(Z, np.nan_to_num(slopes, nan=-9.0)), x, y),
                *(q[3] + 0.42 * math.sqrt(max(q[2] ** 2 - (2 * math.hypot(v - q[0], u - q[1])) ** 2, 0.0)) if math.hypot(v - q[0], u - q[1]) < q[2] / 2 else -9.0 for q in lies))
        if z > ay.LAKE_Z + limit:
            return
        rock = rnd.choice(rocks)
        size = wide / max(span[rock.name])
        o = bpy.data.objects.new("KIYI_agiz_tas", rock)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.14 * wide)), Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.45), 3, "X") @ Matrix.Rotation(rnd.gauss(0, 0.45), 3, "Y"), (size, size, size))
        col.objects.link(o)
        lies.append((v, u, wide, z, o))

    for _ in range(20000):
        if len(lies) >= 190:
            break
        v, u = rnd.choice((rnd.uniform(-1.75, -0.30), rnd.uniform(-1.30, -0.40), rnd.uniform(0.42, 2.0), rnd.uniform(0.42, 1.6), rnd.uniform(-0.35, 0.60))), 0.08 + 1.7 * rnd.random() ** 1.3
        wide = (rnd.triangular(0.26, 0.60, 0.36) if len(lies) < 34 else rnd.triangular(0.08, 0.30, 0.15)) * (0.50 if -0.40 < v < 0.52 else 1.0)  # the way in stays open
        if any(math.hypot(v - q[0], u - q[1]) < 0.36 * (wide + q[2]) for q in lies) or -0.55 < v < 0.40 and u - wide / 2 < 0.16:
            continue
        lay_stone(v, u, wide, 0.75)
    # in the corner between the wall and the broken bank they lie on each other
    for k in range(90):
        v, u = -1.16 + rnd.gauss(0, 0.17), 0.10 + abs(rnd.gauss(0, 0.22))
        lay_stone(v, u, rnd.triangular(0.16, 0.44, 0.26) if k < 45 else rnd.triangular(0.07, 0.20, 0.12), 1.02 - 1.1 * abs(v + 1.16) - 0.8 * u)
    # let go, they fall, roll and lean on each other until they lie still; what would block the way in, the lake has long since taken

    def skin_of(o):
        return otur.skin(o.data)[0] @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)

    def clear_of_it(o):
        """Whether it leaves him the place for his lantern."""
        q = skin_of(o)
        return not ((np.hypot(q[:, 0] - spot[0], q[:, 1] - spot[1]) < 0.12) & (q[:, 2] > ay.LAKE_Z)).any()

    def open_way(o):
        """Whether nothing of it stands out of the water between him who kneels there and the hand: there the lake lies open and black."""
        q = skin_of(o)
        q = q[q[:, 2] > ay.LAKE_Z - 0.01]
        u, v = ((q[:, 0] - AGIZ[0]) * k[0] + (q[:, 1] - AGIZ[1]) * k[1] for k in (out, left))
        return not ((v > WAY_IN[0]) & (v < WAY_IN[1]) & (u < WAY_IN[2])).any()

    def beside(o):
        return open_way(o) and clear_of_it(o)

    bed = [(hump, 0.02), (ob, 0.0), (mud, 0.04), *((o, 0.03) for o in heaps), *((o, 0.0) for o in [*banks, *(o for o in col.objects if o.get("kutuk"))])]
    gone = dusur.settle([q[4] for q in lies], bed, weigh=2500.0, rub=0.8, stays=beside)
    stones = [q[4] for q in lies if q[4] not in gone]
    for o in gone:
        bpy.data.objects.remove(o)
    print("KIYI agiz", len(stones), "taş düşüp durdu,", len(gone), "kaldırıldı: ya yolu kapatıyordu ya durmuyordu", flush=True)
    # and between them, crumbs of the earth itself
    crumbs = []
    for r in rocks:
        c = r.copy()
        c.materials.clear()
        c.materials.append(fallen)
        for key, value in (("kesek", 1.0), ("yaprak", 0.0), ("islak", -0.3)):
            c.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", np.full(len(c.vertices), value, np.float32))
        crumbs.append(c)
        span[c.name] = span[r.name]
    for _ in range(900):
        v, u = rnd.uniform(-2.1, 2.4), 0.05 + 1.7 * rnd.random() ** 1.2
        x, y = AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1]
        top = under.ray_cast(Vector((x, y, 4.0)), Vector((0, 0, -1)))[0]
        if not top or not ay.LAKE_Z < top.z < ay.LAKE_Z + 0.6:
            continue
        rock, wide = rnd.choice(crumbs), 0.012 + 0.05 * rnd.random() ** 2.5
        size = wide / max(span[rock.name])
        if math.hypot(x - spot[0], y - spot[1]) < 0.09 + wide:
            continue
        o = bpy.data.objects.new("KIYI_agiz_kesek", rock)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, top.z - 0.1 * wide)), Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "X"), (size, size, size * 0.8))
        col.objects.link(o)
    k, twigs = 0, [o for o in col.objects if o.name.startswith("KIYI_agiz_dal")]
    while k < 110:  # tufts, twigs and bark that came down with the earth
        v, u = rnd.choice((-1, 1)) * rnd.uniform(0.55, 1.5) + 0.15, rnd.uniform(0.02, 1.1)
        x, y = AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1]
        z = grid(np.fmax(Z, np.nan_to_num(slopes, nan=-9.0)), x, y)
        k += 1
        if z < ay.LAKE_Z + 0.03 or math.hypot(x - spot[0], y - spot[1]) < 0.25:
            continue
        dead = rnd.random() < 0.6
        o = bpy.data.objects.new("KIYI_agiz_dal" if dead else "KIYI_agiz_ot", rnd.choice(litter_ if dead else grass))
        size = rnd.uniform(0.18, 0.45) if dead else rnd.uniform(0.35, 0.8)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.01)), Matrix.Rotation(turn + rnd.gauss(0, 0.6), 3, "Z") @ Matrix.Rotation(rnd.uniform(0.3, 0.9), 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        col.objects.link(o)
        if dead:
            twigs.append(o)

    def highest(o):
        q = skin_of(o)
        return q[q[:, 2].argmax()].tolist()

    def buried(o):
        x, y, z = highest(o)
        return bottom(x, y) > z

    gone = dusur.settle(twigs, [*bed, *((o, 0.0) for o in stones)], weigh=SOAKED, rub=0.7, stays=lambda o: highest(o)[2] > ay.LAKE_Z and not buried(o) and clear_of_it(o) and open_way(o))
    twigs = [o for o in twigs if o not in gone]
    gone += [o for o in stones if buried(o)]  # over the smallest stones the mud of the bed has closed; wood under water has long since floated away
    stones = [o for o in stones if o not in gone]
    for o in gone:
        bpy.data.objects.remove(o)
    print("KIYI agiz", len(twigs), "dal ve kabuk düşüp durdu,", len(gone), "parça suya ya da çamura gitti ya da durmadı", flush=True)
    # what floats is drawn into it, thicker towards the hole, and turns its end to it; soaked, it lies with four fifths of it under water, and nothing
    # goes through anything
    shape = {m.name: otur.skin(m) for m in litter_}
    around = [surface(o) for o in (ob, hump, hand, *heaps, *stones)]
    n, floats = 0, 0
    while floats < 46 and n < 2000:
        n += 1
        u = 2.6 * rnd.random() ** 1.5 - 0.15
        v = 0.12 + rnd.gauss(0, 0.16 + 0.22 * max(u, 0))
        me = rnd.choice(litter_)
        co, size = shape[me.name][0], rnd.uniform(0.10, 0.34)
        along = turn + math.atan2(v - 0.10, u + 0.35) + (math.pi / 2 if np.ptp(co[:, 1]) > np.ptp(co[:, 0]) else 0.0) + rnd.gauss(0, 0.30)
        o = bpy.data.objects.new("KIYI_agiz_yuzen", me)
        o.matrix_world = Matrix.LocRotScale(Vector((AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1], ay.LAKE_Z - size * float(np.quantile(co[:, 2], 0.8)))), Matrix.Rotation(along, 3, "Z"), (size, size, size))
        mine = surface(o)
        if any(mine.overlap(k) for k in around):
            bpy.data.objects.remove(o)
            continue
        around.append(mine)
        col.objects.link(o)
        floats += 1
    print("KIYI agiz", int(there.sum()), "tumsek yüzü,", floats, "yüzen dal ve kabuk,", n_, "ot", [(g.name, len(g.polygons)) for g in grass][:6], flush=True)


def leaves_of(n, way):
    """The scan of dead leaves with its cut-out, wet: colour, cut-out, roughness, height."""
    maps = {}
    for k in ("BaseColor", "Opacity", "Roughness", "Bump"):
        x = n.add("TexImage", Vector=way)
        x.image = ay.picture(KUTUP / f"materials/leaves/Dead_Leaves_sk4namn_4K_{k}.jpg", k != "BaseColor")
        maps[k] = x.outputs[0]
    colour = n.mix(1.0, n.add("HueSaturation", Color=maps["BaseColor"], Saturation=0.7).outputs[0], (0.30, 0.28, 0.25), "MULTIPLY")
    return colour, n.ramp(maps["Opacity"], 0.4, 0.6), n.calc("MULTIPLY", maps["Roughness"], 0.55), maps["Bump"]


def strewn(m):
    """The autumn's leaves lie wherever something is flat enough to hold them, seen from above."""
    n = ay.Nodes(m.node_tree)
    skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    colour, cut, rough, high = leaves_of(n, n.add("Mapping", Vector=n.here(), Location=(0.17, 0.53, 0.0), Rotation=(0.0, 0.0, 1.1), Scale=(0.6, 0.6, 1.0)).outputs[0])
    up = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2]
    over = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z)
    flat = n.ramp(n.calc("ADD", up, n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(2.3, 4.0), 0.5), 0.7)), 0.50, 0.66)
    lies = n.calc("MULTIPLY", n.calc("MULTIPLY", cut, flat), n.ramp(over, 0.015, 0.03))
    for name, new in (("Base Color", colour), ("Roughness", rough)):
        socket = skin.inputs[name]
        n.put(socket, n.mix(lies, socket.links[0].from_socket if socket.links else socket.default_value, new))
    relief = n.add("Bump", Height=n.calc("MULTIPLY", n.calc("ADD", 0.5, high), lies), Distance=0.006, Strength=0.8)
    for k in skin.inputs["Normal"].links:
        n.put(relief.inputs["Normal"], k.from_socket)
    n.put(skin.inputs["Normal"], relief.outputs[0])


def piece(line, box, risen, m):
    """One leaf, twig or crumb of the scan as a thing of its own, with the outline and the shape it had there: a leaf is soaked, half its curl has gone out of it,
    and where it hangs lowest it lies on the water; a twig is round, and half in it. Also gives back its points in centimetres, for the way it drifts."""
    mid = (line.min(0) + line.max(0)) / 2
    p = 2.0 * (line - mid)  # the scan is two metres wide
    across = np.linalg.eigh(np.cov(p.T))[1][:, 0]
    long, wide = np.ptp(p @ (-across[1], across[0])), np.ptp(p @ across)
    a, b = p, np.roll(p, -1, 0)

    def to_rim(q):
        t = np.clip(((q[:, None] - a) * (b - a)).sum(-1) / np.maximum(((b - a) ** 2).sum(-1), 1e-12), 0, 1)
        return np.linalg.norm(q[:, None] - a - t[..., None] * (b - a), axis=-1).min(1)

    def within(step, off):
        q = np.stack(np.meshgrid(*(np.arange(p[:, k].min() + step / 2, p[:, k].max(), step) for k in (0, 1)), indexing="ij"), -1).reshape(-1, 2)
        side = (a[:, 1] > q[:, 1:]) != (b[:, 1] > q[:, 1:])
        rise = np.where(np.abs(b[:, 1] - a[:, 1]) < 1e-9, 1e-9, b[:, 1] - a[:, 1])
        q = q[(side & (q[:, :1] < a[:, 0] + (q[:, 1:] - a[:, 1]) * (b[:, 0] - a[:, 0]) / rise)).sum(1) % 2 == 1]
        return q[to_rim(q) > off] if len(q) else q

    step = max(0.0022, long / 60)
    co, _, faces, *_ = delaunay_2d_cdt([Vector(q) for q in np.concatenate([p, within(step, 0.35 * step)])], [(k, (k + 1) % len(p)) for k in range(len(p))], [], 1, 1e-7)
    co = np.array(co)
    off = to_rim(co)
    if wide < 0.28 * long:
        r = off.max()
        high = np.sqrt(np.maximum(r * r - (r - off) ** 2, 0))
    else:
        q = (co / 2 + mid) * 2048 - 0.5 - box[:2]
        i, j = (np.clip(q[:, k].astype(int), 0, box[2 + k] - 2) for k in (0, 1))
        s, t = q[:, 0] - i, q[:, 1] - j
        high = (risen[j, i] * (1 - s) + risen[j, i + 1] * s) * (1 - t) + (risen[j + 1, i] * (1 - s) + risen[j + 1, i + 1] * s) * t
        high = 0.5 * (high - np.percentile(high, 30))
    me = bpy.data.meshes.new("KIYI_yaprak")
    me.from_pydata([(*q, h) for q, h in zip(co, np.maximum(high, 0), strict=True)], [], faces)
    uv = (co / 2 + mid)[[v for f in faces for v in f]]
    me.uv_layers.new(name="tarama").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.append(m)
    return me, 100 * np.concatenate([p, within(0.01, 0.0)])


def standing_in_it(col, free, x0, y0):
    """Takes from a map of the water, a centimetre a point, all that something stands in."""
    bpy.context.view_layer.update()
    rng, known = np.random.default_rng(8), {}
    size = np.array(free.shape) / 100
    for o in col.objects:
        if o.type != "MESH" or o.name.startswith(("KIYI_toprak", "KIYI_su_", "KIYI_turba", "KIYI_golge", "KIYI_ziyaretci", "GOL_")):
            continue
        m = np.array(o.matrix_world)
        corner = np.array(o.bound_box) @ m[:3, :3].T + m[:3, 3] - (x0, y0, ay.LAKE_Z)
        if (corner.max(0) < (0, 0, -0.02)).any() or (corner.min(0) > (*size, 0.02)).any():
            continue
        if o.data.name not in known:
            known[o.data.name] = otur.skin(o.data)
        v, t = known[o.data.name]
        t = (v @ m[:3, :3].T + m[:3, 3] - (x0, y0, ay.LAKE_Z))[t]
        t = t[(t[..., 2].min(1) < 0.02) & (t[..., 2].max(1) > -0.02)]
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        k = np.repeat(np.arange(len(t)), np.clip(area * 3e4, 3, 5000).astype(int))
        a, b = rng.random((2, len(k), 1))
        a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
        q = t[k, 0] + a * (t[k, 1] - t[k, 0]) + b * (t[k, 2] - t[k, 0])
        i, j = (100 * q[np.abs(q[:, 2]) < 0.025, :2]).astype(int).T
        there = (i >= 0) & (i < free.shape[0]) & (j >= 0) & (j < free.shape[1])
        free[i[there], j[there]] = False


def drifting(col, land):
    """What the autumn has thrown on the lake, cut one by one out of a scan of the floor of a wood (su_yap.py). The lake creeps into the stone mouth and
    takes it along; it stays where something holds it: at the trunk, along the car, in the reeds, and in a raft before the mouth itself (su.py)."""
    x0, y0, wide, high = -14.0, -14.0, 27.0, 15.0
    X, Y = np.meshgrid(np.arange(x0 + 0.025, x0 + wide, 0.05), np.arange(y0 + 0.025, y0 + high, 0.05), indexing="ij")
    B = land.base(X, Y)
    free = (ay.LAKE_Z - land.relief(X, Y, B, land.patch(X, Y)) > 0.012).repeat(5, 0).repeat(5, 1)
    standing_in_it(col, free, x0, y0)
    coarse = free.reshape(free.shape[0] // 10, 10, -1, 10).all((1, 3))
    _, out, _ = mouth_frame()
    X, Y = np.meshgrid(x0 + 0.05 + 0.1 * np.arange(coarse.shape[0]), y0 + 0.05 + 0.1 * np.arange(coarse.shape[1]), indexing="ij")
    sink = np.hypot(X - AGIZ[0] + 0.25 * out[0], Y - AGIZ[1] + 0.25 * out[1]) < 0.30
    way, reached = su.stream(coarse | sink, sink)
    m, n = ay.fresh("KIYI_yaprak")
    colour, _, rough, relief = leaves_of(n, n.add("UVMap").outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], n.add("BsdfPrincipled", Base_Color=colour, Roughness=rough, Normal=n.add("Bump", Height=relief, Distance=0.0015, Strength=0.8).outputs[0]).outputs[0])
    z, rng = np.load(KUTUP / "su/yapraklar.npz"), np.random.default_rng(12)
    risen = np.split(z["boy"], np.cumsum(z["kutu"][:-1, 2] * z["kutu"][:-1, 3]))
    kinds = [piece(line.astype(float), box, h.reshape(box[3], box[2]), m) for line, box, h in zip(np.split(z["kenar"], z["son"][:-1]), z["kutu"], risen, strict=True)]
    big = np.array([np.ptp(points, axis=0).max() > 5.0 for _, points in kinds])
    off, to = 4.0 * np.sqrt(rng.random(YAPRAK[1])), rng.uniform(0, 6.283, YAPRAK[1])
    start = np.concatenate([rng.uniform((0, 0), (wide, high), (YAPRAK[0], 2)), np.stack([AGIZ[0] - x0 + off * np.cos(to), AGIZ[1] - y0 + off * np.sin(to)], -1)])
    start = start[(start > 0).all(1) & (start < (wide, high)).all(1)]
    start = start[reached[tuple((10 * start).astype(int).T)]]
    which = [int(rng.choice(np.flatnonzero(big == (rng.random() < 0.5)))) for _ in start]
    lies = su.adrift(free, way, 100 * start, [kinds[k][1] for k in which], 220)
    for i, x, y, turn, under in lies:
        o = bpy.data.objects.new("KIYI_yaprak", kinds[which[i]][0])
        o.matrix_world = Matrix.Translation((x0 + x, y0 + y, ay.LAKE_Z + 0.0004 + 0.0012 * under)) @ Matrix.Rotation(turn, 4, "Z")
        col.objects.link(o)
    print("KIYI suda yüzen", len(lies), "parça,", sum(under > 0 for *_, under in lies), "tanesi ötekinin kenarında; ağza giden yol", round(100 * reached.mean()), "% su", flush=True)


def left_alone(col):
    """Her hair lies on the lake and reaches before the empty place; what floats there has kept away from it."""
    hair = col.objects["KIYI_sac"].data
    at = np.empty((len(hair.points), 3), np.float32)
    hair.points.foreach_get("position", at.ravel())
    at = at[::70, :2]
    near = [o for o in col.objects if o.name.startswith("KIYI_yaprak") and np.hypot(*(at - np.array(o.location.xy)).T).min() < 0.60]
    bpy.data.batch_remove(near)
    print("KIYI saçın çevresinden çekilen yaprak", len(near), flush=True)


def lantern(col):
    """The visitor has put his lantern down beside the mouth to look in, and turned its wick up: low at the water's edge, so that it rakes over the wall and throws
    the hand's shadow up the stone. It stands as its weight lets it stand on the earth he has pressed flat. Only the view into the mouth has it: in all the others
    it still hangs on the trunk, or he carries it."""
    _, out, left = mouth_frame()
    spot = np.array(AGIZ) + STAND[1] * out + STAND[0] * left
    scans = scanned("Lantern_01", shade=None, middle=False)
    near = [o for o in col.objects if o.name.startswith(("KIYI_agiz_to", "KIYI_agiz_ta", "KIYI_agiz_tu"))]  # earth, stones, hump
    # its pipes beside the flame for him who looks, and their shadows beside the hand
    place, tilt = fener.stands(scans, spot, (95, 85, 105, 75, 115), otur.Ground([o.name for o in near], spot[None], 0.2))
    v, t = otur.skin(fener.brass(scans))
    stands = BVHTree.FromPolygons([place @ Vector(p) for p in v.tolist()], t[v[t][..., 2].min(1) > 0.015].tolist(), all_triangles=True)
    clash = [o.name for o in col.objects if o.type == "MESH" and o.name.startswith("KIYI_agiz") and stands.overlap(surface(o))]
    print("DENGE fener ağzın yanında", round(tilt, 1), "derece eğik, tabanı suyun", round(1000 * (place.translation.z - ay.LAKE_Z)), "mm üstünde, dokunduğu", clash, flush=True)
    if clash:
        raise SystemExit("KIYI: fener ağzın yanında bir şeyin içinde")
    there = set(col.objects)
    fener.lit(col, "D1_agiz", place, "alevi titrer, elin gölgesi taşın üstünde onunla oynar; ziyaretçi fenerini alınca ağız kararır", scans, AGIZ_FENER, 2.0)
    for o in set(col.objects) - there:
        o.hide_render = True


# --- The car ------------------------------------------------------------------------------------------------

# Where the calculation of its rest begins (denge.py), so that it is there in a few turns: pitch and roll in radians, the four springs, the trunk's
# height, tilt, place, thickness and roll. Free to choose are only the trunk's middle across the car and its turn.
DURUS = (0.3421, -0.0543, -0.0437, 0.0059, -0.0014, -0.0334, 0.2997, 0.0396, -11.0094, 1.2352, 2.6809)
KUTUK_X, KUTUK_YON = 1.05, 3.32
KUTUK_DAL = (2.267, -10.16, 0.35)  # where on the trunk's thin arm the lantern hangs, and its turn: there a handle lies lowest, it neither slides nor swings round


def laid(n, folder, size, shift=(0.0, 0.0, 0.0)):
    """A photograph of a surface on a thing, in that thing's own frame: colour, height, roughness."""
    at = n.add("Mapping", Vector=n.add("TexCoord").outputs["Object"], Location=shift, Scale=(1 / size, 1 / size, 1 / size)).outputs[0]
    out = {}
    for k in ("diff", "disp", "rough"):
        x = n.add("TexImage", Vector=at)
        x.image, x.projection, x.projection_blend = ay.picture(next((KUTUP / "materials" / folder).glob(f"*_{k}_2k.*")), k != "diff"), "BOX", 0.25
        out[k] = x.outputs[0]
    return out


# where such a car goes first, in its own frame, both sides alike: behind the front wheel, the feet of the doors, under the lamps
ZAYIF = (((0.78, -0.80, 0.34), 0.24), ((0.79, -0.44, 0.30), 0.20), ((0.70, -1.90, 0.36), 0.20), ((0.79, 0.30, 0.50), 0.22))


def rotten(m):
    """Forty years in the lake. The paint has come off in plates down to a red sheet: where, is taken from the photograph of such a sheet
    (rusty_metal_04), what is left of it keeps the wreck's own picture. Low down hardly any is left (rusty_metal_05), and where the car is
    weakest the sheet itself is gone."""
    nt = m.node_tree
    n = ay.Nodes(nt)
    skin = next(k for k in nt.nodes if k.type == "BSDF_PRINCIPLED")
    paint = skin.inputs["Base Color"].links[0].from_socket
    x, y, z = n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Object"]).outputs
    plates, bare = laid(n, "rusty_metal_04", 2.0, (0.13, 0.41, 0.30)), laid(n, "rusty_metal_05", 0.8, (0.2, 0.0, 0.1))

    def red(colour):
        r, _g, b = n.add("SeparateColor", Color=colour).outputs
        return n.ramp(n.calc("DIVIDE", r, n.calc("ADD", b, 0.004)), 1.3, 2.4)

    deep = n.ramp(bare["disp"], 0.425, 0.395)
    aside = n.add("CombineXYZ", X=n.calc("ABSOLUTE", x), Y=y, Z=z).outputs[0]
    ring = n.calc("ABSOLUTE", n.calc("SUBTRACT", n.calc("SQRT", n.calc("ADD", n.calc("POWER", n.calc("ADD", y, 1.26), 2.0), n.calc("POWER", n.calc("SUBTRACT", z, 0.30), 2.0))), 0.36))
    weak = n.calc("MULTIPLY", n.ramp(ring, 0.09, 0.0, 0.0, 0.62), n.ramp(n.calc("ABSOLUTE", x), 0.55, 0.65))
    for at, r in ZAYIF:
        off = n.add("VectorMath", Vector=aside)
        off.operation, off.inputs[1].default_value = "DISTANCE", at
        weak = n.calc("MAXIMUM", weak, n.ramp(off.outputs["Value"], r, 0.2 * r))
    low = n.ramp(n.calc("ADD", n.calc("ADD", z, n.calc("MULTIPLY", weak, -0.35)), n.calc("MULTIPLY", n.calc("SUBTRACT", plates["disp"], 0.49), 2.2)), 0.40, 0.46, 1.0, 0.0)
    rust = n.mix(low, red(plates["diff"]), red(bare["diff"]))
    stained = n.mix(1.0, paint, n.mix(1.0, plates["diff"], (3.6, 3.7, 3.9), "MULTIPLY"), "MULTIPLY")
    eaten = n.mix(low, n.mix(1.0, plates["diff"], (0.85, 0.72, 0.66), "MULTIPLY"), n.mix(1.0, bare["diff"], (0.42, 0.36, 0.36), "MULTIPLY"))
    n.put(skin.inputs["Base Color"], n.mix(rust, stained, eaten))
    n.put(skin.inputs["Roughness"], n.mix(rust, 0.34, n.ramp(n.mix(low, plates["rough"], bare["rough"]), 0.4, 0.9, 0.42, 0.85)))
    n.put(skin.inputs["Coat Weight"], n.mix(rust, 0.45, 0.22))
    skin.inputs["Coat Roughness"].default_value = 0.16
    high = n.calc("ADD", n.mix(low, n.ramp(plates["disp"], 0.44, 0.56), n.ramp(bare["disp"], 0.39, 0.44)), n.calc("MULTIPLY", rust, -0.45))
    relief = n.add("Bump", Height=high, Distance=0.0045, Strength=1.0).outputs[0]
    n.put(skin.inputs["Normal"], relief)
    n.put(skin.inputs["Coat Normal"], relief)
    gone = n.add("MixShader", Fac=n.ramp(n.calc("ADD", n.calc("MULTIPLY", weak, 0.7), n.calc("ADD", n.calc("MULTIPLY", deep, 0.45), n.calc("MULTIPLY", n.noise(13.0, 6.0), 0.9))), 1.16, 1.19))
    n.put(gone.inputs[1], skin.outputs[0])
    n.put(gone.inputs[2], n.add("BsdfTransparent").outputs[0])
    n.put(next(k for k in nt.nodes if k.type == "OUTPUT_MATERIAL").inputs[0], gone.outputs[0])


def muddied(m):
    """What the lake has left on it: up to the waterline the mud of its floor, above it a thin film that has run down, silt on all that
    looks up."""
    nt = m.node_tree
    skin = next((k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"), None)
    if not skin:
        return
    n = ay.Nodes(nt)
    mud = ay.mud_maps(n, KUTUP, 0.9)
    high = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z)
    torn = n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(5.0, 6.0), 0.5), 0.34)
    thick = n.ramp(n.calc("ADD", high, torn), 0.03, 0.15, 1.0, 0.0)
    film = n.calc("MULTIPLY", n.ramp(n.calc("ADD", high, n.calc("MULTIPLY", torn, 2.2)), 0.10, 0.75, 0.75, 0.0), n.ramp(mud["disp"], 0.35, 0.65, 0.25, 1.0))
    silt = n.calc("MULTIPLY", n.ramp(n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2], 0.55, 0.92), n.ramp(n.calc("ADD", mud["disp"], torn), 0.38, 0.60, 0.15, 0.9))
    on = n.calc("MAXIMUM", n.calc("MAXIMUM", thick, film), silt)
    dark = n.mix(1.0, mud["diff"], (0.20, 0.21, 0.17), "MULTIPLY")
    # two hands' breadth of black slime the ripples keep wet, its upper edge run down in tongues; here and there a crust of dried scum on it
    runs = n.noise(1.0, 4.0, n.add("Mapping", Vector=n.here(), Scale=(26.0, 26.0, 2.5)).outputs[0])
    line = n.calc("ADD", high, n.calc("ADD", n.calc("MULTIPLY", torn, 0.35), n.calc("MULTIPLY", n.calc("SUBTRACT", runs, 0.5), 0.16)))
    wet = n.ramp(line, 0.085, 0.120, 1.0, 0.0)
    scum = n.calc("MULTIPLY", n.calc("MULTIPLY", n.ramp(line, 0.105, 0.125), n.ramp(line, 0.130, 0.165, 1.0, 0.0)), n.ramp(n.noise(9.0, 4.0), 0.52, 0.66))
    for name, over, soaked, left in (("Base Color", dark, (0.010, 0.011, 0.009), (0.16, 0.16, 0.12)), ("Metallic", 0.0, 0.0, 0.0), ("Roughness", 0.30, 0.10, 0.7)):
        s = skin.inputs[name]
        was = s.links[0].from_socket if s.links else tuple(s.default_value)[:3] if s.type == "RGBA" else s.default_value
        n.put(s, n.mix(n.calc("MULTIPLY", scum, 0.6), n.mix(wet, n.mix(on, was, over), soaked), left))


YAN_EL = (-0.66, -0.40, 1.02)  # in the car's own frame: where a hand has slid down the window of the seat beside the driver


def breathed_on(pane, into):
    """Someone breathes behind its windscreen: only there the glass is blind, and the little lamp in the car's roof lets it glow; towards the
    edges it clears (a photograph of stained glass), and one looks into the dark of the car. Water has run down in the breath, in the ways of a
    scanned leak. Two hands have lain on it from inside, the left one slipping; and another has slid down the window beside the lantern."""
    bm = bmesh.new()
    bm.from_mesh(pane.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    m = next(m for m in pane.data.materials if m.name.startswith("MURAT_cam"))
    n = ay.Nodes(m.node_tree)
    wiped = next(k for k in m.node_tree.nodes if k.type == "MIX_SHADER" and any(q.from_node.type == "BSDF_TRANSPARENT" for q in k.inputs[1].links))
    here, print_ = n.add("TexCoord").outputs["Object"], None
    size = n.add("VectorMath", Vector=here)
    size.operation, size.inputs["Scale"].default_value = "SCALE", 1 / 0.30
    ran = n.add("TexImage", Vector=size.outputs[0])
    ran.image, ran.projection = ay.picture(KUTUP / "materials/surfaceimperfections_011/SurfaceImperfections011_2K-JPG_Opacity.jpg", data=True), "BOX"
    drops = n.add("MixShader", Fac=0.6)  # fine drops throw most of the light on, into the eye that looks against it
    n.put(drops.inputs[1], wiped.inputs[2].links[0].from_socket)
    mist = n.add("MixShader", Fac=0.45)  # and nearly half of that hardly turned aside: round the little lamp behind it the pane is brightest
    n.put(mist.inputs[1], n.add("BsdfTranslucent", Color=(0.62, 0.64, 0.62)).outputs[0])
    n.put(mist.inputs[2], n.add("BsdfRefraction", Color=(0.62, 0.64, 0.62), Roughness=0.55, IOR=1.12).outputs[0])
    n.put(drops.inputs[2], mist.outputs[0])
    n.put(wiped.inputs[2], drops.outputs[0])
    for spot, tilt, side, name in ((into @ Vector((-0.13, -11.70, 1.00)), 0.16, 1, "avuc"), (into @ Vector((-0.46, -11.70, 0.94)), -0.30, -1, "avuc_kayan"), (Vector(YAN_EL), 0.22, 1, "avuc_kayan")):
        at, out, _face, _far = tree.find_nearest(spot)
        out = out if min(out.x, out.y, key=lambda c: -abs(c)) < 0 else -out  # the car looks along its own -y, and its other side along -x
        up = (Vector((0, 0, 1)) - out * out.z).normalized()
        turn = Matrix((up.cross(out), up, out)).transposed() @ Matrix.Rotation(tilt, 3, "Z")
        flat = n.add("Mapping", Vector=here, Location=at, Rotation=turn.to_euler(), Scale=(0.335 * side, 0.515, 1.0))  # her hand is seventeen centimetres long
        flat.vector_type = "TEXTURE"
        moved = n.add("VectorMath")
        n.put(moved.inputs[0], flat.outputs[0])
        moved.inputs[1].default_value = (0.5, 0.60, 0.0)
        im = n.add("TexImage", Vector=moved.outputs[0])
        im.image, im.extension = ay.picture(KUTUP / f"models/kol_just8/{name}.png", data=True), "CLIP"
        mine = n.calc("MULTIPLY", im.outputs[0], n.ramp(n.calc("ABSOLUTE", n.add("SeparateXYZ", Vector=flat.outputs[0]).outputs[2]), 0.12, 0.08))  # not on the pane across from it as well
        print_ = mine if print_ is None else n.calc("MAXIMUM", print_, mine)
    x, y, z = n.add("SeparateXYZ", Vector=here).outputs
    aside = n.ramp(n.calc("ABSOLUTE", n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Normal"]).outputs[0]), 0.55, 0.60)
    runs = n.add("TexImage", Vector=n.add("CombineXYZ", X=n.calc("DIVIDE", n.mix(aside, x, y), 0.80), Y=n.calc("DIVIDE", n.calc("SUBTRACT", z, 0.87), 0.42)).outputs[0])
    runs.image = ay.picture(KUTUP / "materials/leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg", data=True)
    stain = n.ramp(ran.outputs[0], 0.05, 0.60)
    face = n.add("VectorMath", Vector=here)
    face.operation, face.inputs[1].default_value = "DISTANCE", tree.find_nearest(into @ Vector((-0.28, -11.70, 1.0)))[0]
    breath = n.ramp(n.calc("ADD", face.outputs["Value"], n.calc("ADD", n.calc("MULTIPLY", stain, 0.10), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(4.0, 5.0, here), 0.5), 0.30))), 0.20, 0.62, 0.96, 0.10)
    breath = n.mix(aside, breath, n.ramp(n.noise(3.2, 5.0, here), 0.35, 0.70, 0.12, 0.55))
    dry = n.calc("SUBTRACT", 1.0, n.calc("MAXIMUM", n.calc("MULTIPLY", print_, 0.95), n.calc("MULTIPLY", n.ramp(runs.outputs[0], 0.15, 0.60), 0.80)))
    n.put(wiped.inputs[0], n.calc("MULTIPLY", breath, dry))


def roof_lamp(col, place):
    """The little lamp in the car's roof, alight on the battery that feeds the headlight: whoever looks at the misted panes sees where their glow comes from."""
    lamp = bpy.data.lights.new("D1_araba_tavan", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = TAVAN, (1.0, 0.74, 0.44), 0.05
    ob = bpy.data.objects.new(lamp.name, lamp)
    ob.location, ob.visible_glossy = place @ Vector((0.0, -0.28, 1.17)), False
    col.objects.link(ob)
    long, wide = 0.080, 0.040  # its opal cover
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.18, segments=4, affect="EDGES")
    me = bpy.data.meshes.new("D1_araba_tavan_cam")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    m, n = ay.fresh(me.name)
    n.put(n.add("OutputMaterial").inputs[0], n.add("Emission", Color=tuple(lamp.color), Strength=TAVAN / (4 * math.pi) / (long * wide)).outputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me)
    ob.matrix_world = place @ Matrix.Translation((0.0, -0.28, 1.185)) @ Matrix.Diagonal((long, wide, 0.018, 1))
    ob.visible_diffuse = ob.visible_glossy = ob.visible_shadow = ob.visible_volume_scatter = False  # its light is the lamp's
    col.objects.link(ob)


def weed(col, parts):
    """Water weed on every edge that could hold it: blades of a photograph (foliage_006), dark and slimy, laid over it and let down."""
    V, F, k = [], [], 0
    for kind in ("boya", "krom", "ayna", "fitil", "far", "cam"):
        o = parts[kind]
        v = np.empty((len(o.data.vertices), 3), np.float32)
        o.data.vertices.foreach_get("co", v.ravel())
        o.data.calc_loop_triangles()
        f = np.empty((len(o.data.loop_triangles), 3), np.int32)
        o.data.loop_triangles.foreach_get("vertices", f.ravel())
        m = np.array(o.matrix_world)
        V.append(v @ m[:3, :3].T + m[:3, 3])
        F.append(f + k)
        k += len(v)
    skin = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)
    down = Vector((0, 0, -1))

    def top(x, y, z=3.0):
        hit = skin.ray_cast(Vector((x, y, z)), down)[0]
        return hit.z if hit else -9.0

    def laid(at, away, step, long, most, sway):
        """A wet blade from `at` on. Each piece of it goes down as steeply as the metal lets it and slides over what is in its way, `most` degrees from straight
        down at the most; where it cannot go on it ends. sway: how far it lies aside after so many metres."""
        way = []
        for k in range(math.ceil(long / step)):
            for turn in range(0, most + 1, 15):
                go = (away * math.sin(math.radians(turn)) + down * math.cos(math.radians(turn))) * step + sway((k + 1) * step) - sway(k * step)
                if not skin.ray_cast(at, go.normalized(), go.length + 0.004)[0]:
                    break
            else:
                break
            at = at + go
            if at.z < ay.LAKE_Z - 0.03:
                break
            way.append(at)
        return way

    s = 0.02
    X, Y = np.arange(-1.0, 1.0, s), np.arange(-13.6, -10.0, s)
    H = np.array([[top(float(x), float(y)) for y in Y] for x in X])
    edges = []
    for i in range(3, len(X) - 3):
        for j in range(3, len(Y) - 3):
            falls = [(H[i, j] - H[i + 2 * a, j + 2 * b], a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
            fall, a, b = max(falls)
            p = Vector((float(X[i]), float(Y[j]), float(H[i, j])))
            if fall > 0.12 and p.z > ay.LAKE_Z + 0.16 and (Vector((p.x, p.z)) - Vector((FAR[0], FAR[2]))).length > 0.17:
                edges.append((p, Vector((a, b, 0)).normalized()))
    rnd = random.Random(23)
    blades = ((431, 495, 14, 885), (1085, 1131, 31, 943), (782, 843, 42, 917), (160, 227, 110, 1963), (455, 530, 995, 2033), (787, 849, 1036, 1996), (1036, 1140, 1063, 2009))
    co, quads, uv, shade = [], [], [], []
    nose = [e for e in edges if e[0].y > FAR[1] - 0.45]
    for p, out in [*rnd.sample(nose, OT // 2), *rnd.sample(edges, OT - OT // 2)]:
        side, long = out.cross(Vector((0, 0, 1))), rnd.choice((0.10, 0.16, 0.24, 0.40, 0.55)) * rnd.uniform(0.7, 1.3)
        for _ in range(rnd.randint(4, 11)):
            u0, u1, v0, v1 = rnd.choice(blades)
            foot = p + side * rnd.gauss(0, 0.022)
            back, reach, wide = rnd.uniform(0.02, 0.12), long * rnd.uniform(0.45, 1.0), rnd.uniform(0.0022, 0.0050)
            wave, bend = rnd.uniform(0, 6.28), rnd.uniform(-0.10, 0.10)
            over = Vector((foot.x, foot.y, max(top(foot.x, foot.y), p.z - 0.03) + 0.006))

            def sway(d, side=side, wave=wave, bend=bend):
                return side * (0.010 * math.sin(11 * d + wave) + bend * d)

            hangs = laid(over, out, 0.022, reach, 90, sway)
            way = [*laid(over, -out, 0.015, back, 135, sway)[::-1], over, *hangs]
            if len(hangs) < 4 or over.z - way[-1].z < 0.03:
                continue
            turn, first, tint = rnd.uniform(-0.5, 0.5), len(co), rnd.random()
            for q, at in enumerate(way):
                g = q / (len(way) - 1)
                ahead = (way[min(q + 1, len(way) - 1)] - way[max(q - 1, 0)]).normalized()
                turn += rnd.gauss(0, 0.16)
                over = (side - ahead * side.dot(ahead)).normalized()
                over = over * math.cos(turn) + ahead.cross(over) * math.sin(turn)
                half = wide * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.15 + g))) * (1.0 if g < 0.8 else 1.0 - 3.5 * (g - 0.8))
                co += [at - over * half, at + over * half]
                uv += [(u0 / 2048, 1 - (v1 + (v0 - v1) * g) / 2048), (u1 / 2048, 1 - (v1 + (v0 - v1) * g) / 2048)]
                shade += [tint, tint]
            quads += [(first + 2 * q, first + 2 * q + 1, first + 2 * q + 3, first + 2 * q + 2) for q in range(len(way) - 1)]
    me = bpy.data.meshes.new("D1_araba_ot")
    me.from_pydata([tuple(c) for c in co], [], quads)
    layer = me.uv_layers.new(name="UVMap")
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    layer.data.foreach_set("uv", np.array(uv, np.float32)[loops].ravel())
    me.attributes.new("ton", "FLOAT", "POINT").data.foreach_set("value", np.array(shade, np.float32))
    me.shade_smooth()
    m, n = ay.fresh("D1_su_otu")
    folder = KUTUP / "materials/foliage_006"
    colour, there = n.add("TexImage"), n.add("TexImage")
    colour.image, there.image = ay.picture(folder / "Foliage006_2K-JPG_Color.jpg"), ay.picture(folder / "Foliage006_2K-JPG_Opacity.jpg", data=True)
    dull = n.add("HueSaturation", Saturation=0.45, Color=colour.outputs[0]).outputs[0]
    b = n.add("BsdfPrincipled", Base_Color=n.mix(1.0, dull, n.mix(n.attribute("ton"), (0.11, 0.075, 0.035), (0.10, 0.11, 0.045)), "MULTIPLY"), Roughness=0.32, Coat_Weight=0.6, Coat_Roughness=0.12)
    alpha = n.add("MixShader", Fac=n.ramp(there.outputs[0], 0.3, 0.6))
    n.put(alpha.inputs[1], n.add("BsdfTransparent").outputs[0])
    n.put(alpha.inputs[2], b.outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], alpha.outputs[0])
    me.materials.append(m)
    col.objects.link(bpy.data.objects.new("D1_araba_ot", me))
    print("KIYI su otu", len(edges), "kenar", len(quads), "yüz", flush=True)


def surface(ob):
    """The surface of a thing where it stands."""
    v, t = otur.skin(ob.data)
    m = np.array(ob.matrix_world)
    return BVHTree.FromPolygons((v @ m[:3, :3].T + m[:3, 3]).tolist(), t.tolist(), all_triangles=True)


def of_wheels(me, hubs):
    """To which wheel each point belongs, -1 to none: whole pieces of the mesh that lie inside a wheel's own cylinder."""
    v = otur.skin(me)[0]
    e = np.empty((len(me.edges), 2), np.int32)
    me.edges.foreach_get("vertices", e.ravel())
    piece = np.arange(len(v))
    while True:
        low = np.minimum(piece[e[:, 0]], piece[e[:, 1]])
        new = piece.copy()
        np.minimum.at(new, piece[e[:, 0]], low)
        np.minimum.at(new, piece[e[:, 1]], low)
        new = new[new]
        if (new == piece).all():
            break
        piece = new
    out = np.full(len(v), -1)
    for k, hub in enumerate(hubs):
        stray = (np.hypot(v[:, 1] - hub[1], v[:, 2] - hub[2]) > 0.302) | (np.abs(v[:, 0] - hub[0]) > 0.13)
        bad = np.zeros(len(v), bool)
        bad[piece[stray]] = True
        out[~bad[piece]] = k
    return out


def come_to_rest(parts, log, land):
    """The car on the trunk and in the mud as weight, springs, water and ground will have it: its place, the trunk's; its wheels go up into
    their arches and its tyres give way to the wood."""
    x, y = np.arange(-6.0, 6.01, 0.05), np.arange(-17.0, -8.0, 0.05)
    X, Y = np.meshgrid(x, y, indexing="ij")
    B = land.base(X, Y)
    Z = land.relief(X, Y, B, land.patch(X, Y))

    def bed(a, b):
        u, v = np.clip((a - x[0]) / 0.05, 0, len(x) - 1.001), np.clip((b - y[0]) / 0.05, 0, len(y) - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return (Z[i, j] * (1 - u) + Z[i + 1, j] * u) * (1 - v) + (Z[i, j + 1] * (1 - u) + Z[i + 1, j + 1] * u) * v

    body, k = [], 0
    for kind in ("boya", "krom", "ic"):
        v, t = otur.skin(parts[kind].data)
        body.append((v, t + k))
        k += len(v)
    car = np.concatenate([v for v, _ in body]), np.concatenate([t for _, t in body])
    rest = Rest(car, otur.skin(log), bed, ay.LAKE_Z, (FAR[0], FAR[1] - 0.03, FAR[2]), (0.574, -1.912, 0.627), KUTUK_X, KUTUK_YON)
    q, left, turns = rest.settle(DURUS)
    _, wheels, more = rest.forces(q, True)
    print("DENGE", turns, "adım; artan kuvvet", left.round().astype(int).tolist(), "N; eğim", round(math.degrees(q[0]), 1), "yatıklık", round(math.degrees(q[1]), 1), more, q.round(4).tolist(), flush=True)
    for name, w in zip(("ön sol", "ön sağ", "arka sol", "arka sağ"), wheels, strict=True):
        print("DENGE tekerlek", name, w, flush=True)
    back = rest.comes_back(q)
    print("DENGE itilince geri gelir mi:", round(back, 4), "(sıfırın altı devrilir)", flush=True)
    if np.abs(left[:9]).max() > 25 or (np.abs(left[9:]) > HOLD).any() or min(w["yuk_N"] for w in wheels) < 300:
        raise SystemExit("KIYI: araba dengede değil, bir tekerleği boşta ya da kuvvetleri artıyor")
    if back <= 0 or any(more[a] > more[b] for a, b in (("yana_N", "yana_tutar_N"), ("donme_Nm", "donmeyi_tutar_Nm"), ("kutuk_yana_N", "kutugu_tutar_N"), ("kutuk_donme_Nm", "kutuk_donmesini_tutar_Nm"))):
        raise SystemExit("KIYI: araba ya da kütük durduğu yerde kalamaz: kayar, döner ya da devrilir")
    turn, at = rest.car(q)
    bent, lies, thick = rest.trunk(q)
    place = Matrix.LocRotScale(Vector(at), Matrix(turn.tolist()), (1, 1, 1))
    wood = Matrix.LocRotScale(Vector(lies), Matrix(bent.tolist()), (thick,) * 3)
    v, t = otur.skin(log)
    m = np.array(place.inverted() @ wood)
    tree = BVHTree.FromPolygons((v @ m[:3, :3].T + m[:3, 3]).tolist(), t.tolist(), all_triangles=True)
    for kind, o in parts.items():
        me = o.data
        v = otur.skin(me)[0]
        wheel = of_wheels(me, rest.hubs)
        for k in range(4):
            v[wheel == k, 2] += q[2 + k]
        front = np.nonzero((wheel == 0) | (wheel == 1))[0]
        gave = 0
        for i in front:
            on, out, _face, far = tree.find_nearest(Vector(v[i]), 0.12)
            if on is not None and (Vector(v[i]) - on).dot(out) < 0:
                v[i], gave = on, max(gave, far)
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.update()
        clash = tree.overlap(BVHTree.FromPolygons(v.tolist(), otur.skin(me)[1].tolist(), all_triangles=True)) if kind != "lastik" else []
        print("DENGE parça", kind, "tekerlekten", int((wheel >= 0).sum()), "nokta, ezilme", round(gave * 1000), "mm, kütüğe değen yüz", len(clash), flush=True)
    return place, wood


CAM_ORTA = Vector((0.574, -1.912, 0.627))  # the middle of the left headlight's glass, in the car's frame


def beam(n, aside, up, wide, high):
    """How strong a headlight of the seventies is to each side: a bright middle, more to the sides than upward, and what dirt and drops on its glass
    throw everywhere."""
    a, u = n.calc("DIVIDE", aside, wide), n.calc("DIVIDE", up, high)
    return n.calc("ADD", n.calc("POWER", 2.718, n.calc("MULTIPLY", n.calc("ADD", n.calc("MULTIPLY", a, a), n.calc("MULTIPLY", u, u)), -0.5)), 0.012)


def burning_glass(o, axis, side, wide, high, colour):
    """The glass of a lamp that burns: as bright to each eye as its beam is on the way to that eye."""
    m = o.data.materials[0].copy()
    m.name = f"{o.name}_yanan"
    o.data.materials[0] = m
    n = ay.Nodes(m.node_tree)
    skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    old = skin.inputs["Emission Strength"]
    turn = frame().to_3x3()
    axis, side = (turn @ v for v in (axis, side))
    to_eye = n.add("NewGeometry").outputs["Incoming"]
    parts = []
    for way in (axis, side, axis.cross(side)):
        k = n.add("VectorMath", Vector=to_eye)
        k.operation, k.inputs[1].default_value = "DOT_PRODUCT", way
        parts.append(k.outputs["Value"])
    ahead = n.calc("MAXIMUM", parts[0], 0.05)
    for link in list(old.links):
        m.node_tree.links.remove(link)
    n.put(skin.inputs["Emission Color"], colour)
    seen = n.calc("MULTIPLY", beam(n, n.calc("DIVIDE", parts[1], ahead), n.calc("DIVIDE", parts[2], ahead), wide, high), n.calc("GREATER_THAN", parts[0], 0.05))
    # its flutes run down the glass and gather the light in bright lines; a diffuse bounce must not count the lamp a second time
    x = n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Object"]).outputs[0]
    flute = n.calc("ADD", 0.72, n.calc("MULTIPLY", n.calc("SINE", n.calc("MULTIPLY", x, 620.0)), 0.28))
    ray, at = n.add("LightPath").outputs, n.add("NewGeometry").outputs
    back = n.add("VectorMath", Vector=at["Incoming"])
    back.operation = "MULTIPLY_ADD"
    for socket, v in zip(back.inputs[1:3], (ray["Ray Length"], at["Position"]), strict=True):
        n.put(socket, v)
    over = n.calc("ABSOLUTE", n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=back.outputs[0]).outputs[2], GOL_Z))
    whole = n.calc("MAXIMUM", ray["Is Camera Ray"], n.calc("LESS_THAN", over, 0.002))  # a look that starts on the lake comes out of its mirror
    n.put(old, n.calc("MULTIPLY", n.calc("MULTIPLY", n.calc("MULTIPLY", seen, flute), n.mix(whole, CAM, PARLAK)), n.calc("SUBTRACT", 1.0, ray["Is Diffuse Ray"])))
    m.cycles.emission_sampling = "NONE"


def bulb(name, wide, high, colour):
    light = bpy.data.lights.new(name, "SPOT")
    light.energy, light.color, light.shadow_soft_size, light.spot_size, light.spot_blend = ay.FAR, colour, 0.030, math.radians(110), 1.0
    light.use_nodes = True
    n = ay.Nodes(light.node_tree)
    way = n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Normal"]).outputs
    ahead = n.calc("MAXIMUM", n.calc("ABSOLUTE", way[2]), 0.05)
    n.put(next(k for k in light.node_tree.nodes if k.type == "EMISSION").inputs["Strength"], beam(n, n.calc("DIVIDE", way[0], ahead), n.calc("DIVIDE", way[1], ahead), wide, high))
    return light


def burning_lamp(glass, place):
    """The car's nose points some eighteen degrees up (come_to_rest), and so would its beam. But the upper screw of this lamp has rusted through: it has tipped forward between
    the two at its sides until it looks along the water. Gives back the way it shines."""
    turn = place.to_3x3()
    tip = math.atan2(-turn[2][1], turn[2][2]) + 0.006
    glass.data.transform(Matrix.Translation(CAM_ORTA) @ Matrix.Rotation(tip, 4, "X") @ Matrix.Translation(-CAM_ORTA))
    aim, side = turn @ Vector((0, -math.cos(tip), -math.sin(tip))), turn @ Vector((1, 0, 0))
    burning_glass(glass, aim, side, 0.36, 0.17, AMPUL)
    print("KIYI yanan far", round(math.degrees(tip), 1), "derece öne düşmüş, bakışı", [round(v, 3) for v in aim], flush=True)
    return aim


def torn_cable(col, parts, place, log, wood, land):
    """The other headlight has been torn out of its socket and lies dead somewhere in the black. Its cable is left: over the bumper and plumb into the lake."""
    out = place @ Vector((-CAM_ORTA.x, CAM_ORTA.y + 0.11, CAM_ORTA.z))
    thick, m, cuts, bowl = 0.0045, np.array(place), [], None
    for kind in ("krom", "boya"):  # where the plane it hangs in cuts the car
        v, t = otur.skin(parts[kind].data)
        v = v @ m[:3, :3].T + m[:3, 3]
        bowl = bowl or BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)  # the bowl the lamp sat in is chrome
        p = v[t]
        for x in (out.x - thick, out.x, out.x + thick):
            for i in range(3):
                a, b = p[:, i], p[:, (i + 1) % 3]
                k = (a[:, 0] - x) * (b[:, 0] - x) < 0
                a, b = a[k], b[k]
                cuts.append((a + (b - a) * ((x - a[:, 0]) / (b[:, 0] - a[:, 0]))[:, None])[:, 1:])
    turn = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    on = (np.concatenate(cuts)[:, None] + (thick + 0.0005) * np.stack([np.cos(turn), np.sin(turn)], -1)).reshape(-1, 2)  # its own thickness off the skin
    on = on[(on[:, 0] > out.y) & (on[:, 1] < out.z) & (on[:, 1] > ay.LAKE_Z)]
    # over the bumper: from the socket always to the point that stands out highest, until nothing stands out any more
    edge, here = [], np.array((out.y, out.z))
    while len(on := on[on[:, 0] > here[0] + 0.0002]):
        here = on[np.argmax((on[:, 1] - here[1]) / (on[:, 0] - here[0]))]
        edge.append(here)
    top = Vector((out.x, *edge[-1]))
    bed = float(land.base(np.array([top.x]), np.array([top.y]))[0])
    line = [out, *(Vector((out.x, *k)) for k in edge), *(Vector((top.x, top.y, z)) for z in np.linspace(top.z, max(bed + 0.01, ay.LAKE_Z - 0.40), 13)[1:])]
    m = np.array(wood)
    v, t = otur.skin(log)
    tree = BVHTree.FromPolygons((v @ m[:3, :3].T + m[:3, 3]).tolist(), t.tolist(), all_triangles=True)
    near = [(at, way, far, p) for p in line[1:] for at, way, _face, far in (tree.find_nearest(p),)]
    free = min(far if (p - at).dot(way) > 0 else -far for at, way, far, p in near)
    print("DENGE kopuk farın kablosu suya", round(1000 * (edge[-1][1] - ay.LAKE_Z)), "mm yukarıdan sarkıyor, kütüğe", round(1000 * free), "mm", flush=True)
    if free < 0.004:
        raise SystemExit("KIYI: kopuk farın kablosu kütüğün içinde")
    cu = bpy.data.curves.new("D1_far_kablo", "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", thick
    s = cu.splines.new("POLY")
    s.points.add(len(line) - 1)
    for p, w in zip(s.points, line, strict=True):
        p.co = (*w, 1)
    through, way, _face, _far = bowl.ray_cast(out, line[1] - out, 0.2)
    if through:  # a ring of rubber keeps the edge of the hole off it
        a = way.orthogonal().normalized()
        b, s = way.cross(a), cu.splines.new("POLY")
        s.points.add(23)
        s.use_cyclic_u = True
        for k, p in enumerate(s.points):
            p.co = (*(through + 2 * thick * (math.cos(k * math.pi / 12) * a + math.sin(k * math.pi / 12) * b)), 1)
    print("DENGE kabloyu yuvanın dibinde lastik halka", "tutuyor" if through else "TUTMUYOR", flush=True)
    cu.materials.append(parts["fitil"].data.materials[0])
    col.objects.link(bpy.data.objects.new("D1_far_kablo", cu))


def left_lantern(col, log, wood):
    """One of those who stood in the road with lanterns has hung his on the trunk's thin arm, burning, for whoever comes out of the lake: the visitor carries
    it all night. It hangs by its own handle: over the arm it slides to where it hangs lowest, and there it hangs plumb."""
    scans = scanned("Lantern_01", shade=None, middle=False)
    m = np.array(wood)
    v, t = otur.skin(log)
    arm = BVHTree.FromPolygons((v @ m[:3, :3].T + m[:3, 3]).tolist(), t.tolist(), all_triangles=True)
    v, t = otur.skin(fener.brass(scans))
    x, y, turn = KUTUK_DAL
    side = Vector((math.cos(turn), math.sin(turn), 0))
    used, handle = np.unique(t[v[t][..., 2].min(1) > 0.235], return_inverse=True)
    grip, handle = v[used] @ np.array(Matrix.Rotation(turn, 3, "Z")).T + (x, y, 0), handle.reshape(-1, 3).tolist()
    top = arm.ray_cast(Vector((x, y, ay.LAKE_Z + 0.62)), Vector((0, 0, -1)))[0].z

    def rests(s):
        """How far down the lantern comes, its middle s beside the arm's, before its handle lies on the wood."""
        for down in np.arange(top - 0.264, top - 0.31, -0.0005):
            if BVHTree.FromPolygons((grip + s * np.array(side) + (0, 0, down)).tolist(), handle, all_triangles=True).overlap(arm):
                return down + 0.0005, s
        raise SystemExit("KIYI: fenerin kulpu dala hiç değmiyor")

    down, s = min(rests(s) for s in np.arange(-0.02, 0.0201, 0.001))
    place = Matrix.Translation(Vector((x, y, down)) + side * s) @ Matrix.Rotation(turn, 4, "Z")
    at = place.translation
    hung = BVHTree.FromPolygons([place @ Vector(p) for p in v.tolist()], t.tolist(), all_triangles=True)
    clash, foot = len(hung.overlap(arm)), at.z - ay.LAKE_Z
    print("DENGE fener dalda", [round(k, 3) for k in at], "tabanı suyun", round(1000 * foot), "mm üstünde, dala giren yüz", clash, flush=True)
    if clash or foot < 0.05:
        raise SystemExit("KIYI: fener dalın içinde ya da suda")
    fener.lit(col, "D1_kutuk", place, "kulpundan ağır ağır döner, dalgacıklar ışığını suda uzatıp kırar; ziyaretçi alınca kütük karanlıkta kalır", scans, KUTUK_FENER, 3.0)


def drowned_car(col, land):
    """It slid in backwards an hour ago: the front wheels on a sunken trunk, the tail in the deep, water up to its doors. How it stands is not
    drawn but calculated (come_to_rest)."""
    with bpy.data.libraries.load(str(KUTUP / "models/murat124/murat124.blend")) as (src, dst):
        dst.objects = [o for o in src.objects if o.startswith("MURAT_")]
    parts = {o.name.split("MURAT_")[1].split(".")[0]: o for o in dst.objects}
    log = scanned("dead_tree_trunk_02", "LOD0")[0]  # what it lies on: a trunk that was there before the lake
    place, wood = come_to_rest(parts, log, land)
    names = {"boya": "D1_araba", "silecek_sol": "D1_silecek_sol", "silecek_sag": "D1_silecek_sag"}
    pivots = {"silecek_sol": Vector((0.325, -1.03, 0.90)), "silecek_sag": Vector((-0.185, -1.03, 0.91))}
    rotten(parts["boya"].data.materials[0])
    for m in {m for o in parts.values() for m in o.data.materials}:
        muddied(m)
    for kind, o in parts.items():
        if kind == "far_sag":
            continue
        o.name = names.get(kind, f"D1_araba_{kind}")
        o.data.name = o.name
        turns = pivots.get(kind, Vector())
        o.data.transform(Matrix.Translation(-turns))
        o.matrix_world = place @ Matrix.Translation(turns)
        col.objects.link(o)
    weed(col, parts)
    breathed_on(parts["cam"], place.inverted())
    next(k for k in parts["ic"].data.materials[0].node_tree.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.055, 0.048, 0.040, 1)
    roof_lamp(col, place)
    aim = burning_lamp(parts["far"], place)
    torn_cable(col, parts, place, log, wood, land)
    ob = bpy.data.objects.new("KIYI_batik_kutuk", log)
    ob.matrix_world = wood
    col.objects.link(ob)
    left_lantern(col, log, wood)
    return aim


def reeds(col, land, ground):
    """Two banks of last year's reed, thickest where the water is a hand to a knee deep; they leave the light its way to the strip, and stand
    apart where something lies in them."""
    with bpy.data.libraries.load(str(KUTUP / "models/kamis/kamis.blend")) as (src, dst):
        dst.meshes = [m for m in src.meshes if m.startswith("KAMIS_") and m[6:].isdigit()]
    kinds = sorted(dst.meshes, key=lambda m: m.name)
    rnd = random.Random(61)
    set_, k = [], 0
    for _ in range(40000):
        if len(set_) >= KAMIS:
            break
        x, y = rnd.choice((-1, 1)) * rnd.uniform(4.9, 17.0), rnd.uniform(-9.0, 3.0)
        a, b = np.array([x]), np.array([y])
        z = float(land.base(a, b)[0])
        deep = ay.LAKE_Z - z
        want = float(smooth_step(-0.22, 0.03, np.array([deep]))[0] * smooth_step(0.75, 0.30, np.array([deep]))[0])
        want *= float(smooth_step(0.36, 0.60, fbm(a * 0.33, b * 0.33, 17, 3))[0]) * float(smooth_step(4.7, 6.6, np.abs(a))[0])
        if rnd.random() > want or in_sight(x, y) or any((x - p) ** 2 + (y - q) ** 2 < 0.26 ** 2 for p, q in set_[-400:]):
            continue
        set_.append((x, y))
        o = bpy.data.objects.new("KIYI_kamis", kinds[k % len(kinds)])
        k += 1
        size = rnd.uniform(0.72, 1.05) * (0.8 + 0.2 * want)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), Matrix.Rotation(rnd.gauss(0, 0.05), 3, "X") @ Matrix.Rotation(rnd.gauss(0.03, 0.05), 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        if abs(x) < 4.9 + 0.45 * (y + 3.0):  # in the beam straw is as bright as the lit fog behind it: only its dark heads would be seen, hanging in the air
            bpy.data.objects.remove(o)
            continue
        col.objects.link(o)
    # a storm has laid some of it flat along the drowned line, all of it one way: on the ground, on the water, on the driftwood and on each other (yatik.py)
    pile, trees = yatik.Pile(-17.0, 17.0, -5.0, 10.0, lambda p: np.maximum(ground(p), ay.LAKE_Z - 0.002)), set()
    for o in [o for o in col.objects if o.name.startswith("KIYI_suruntu")]:
        m = np.array(o.matrix_world)
        v = otur.skin(o.data)[0] @ m[:3, :3].T + m[:3, 3]
        long, v = np.ptp(v, axis=0).max(), v[(v[:, 0] > -17) & (v[:, 0] < 17) & (v[:, 1] > -5) & (v[:, 1] < 10)]
        if long < 2.0:
            pile.put(v[:, :2], v[:, 2])
        elif len(v):  # they do not climb a tree
            high = v[:, 2] - pile.below(v[:, :2])
            trees |= set(map(tuple, np.floor(10 * v[(high > 0.02) & (high < 1.2), :2]).astype(int).tolist()))
    x0, x1, y0, y1 = ay.STRIP
    fallen = 0
    for _ in range(900):
        if fallen >= 26:
            break
        x, way = rnd.choice((-1, 1)) * rnd.uniform(4.9, 14.0), math.radians(58) + rnd.gauss(0, 0.24)
        y = next((v for v in np.arange(-2.5, 4.0, 0.05) if float(land.base(np.array([x]), np.array([v]))[0]) > ay.LAKE_Z + rnd.uniform(-0.06, 0.10)), 0.0)
        over = [(x + s * math.cos(way) - e * math.sin(way), y + s * math.sin(way) + e * math.cos(way)) for s in np.arange(-0.3, 2.7, 0.08) for e in np.arange(-0.4, 0.41, 0.08)]
        if any(x0 - 0.2 < p < x1 + 0.2 and y0 - 0.2 < q < y1 + 0.2 or (math.floor(10 * p), math.floor(10 * q)) in trees for p, q in over) or any(in_sight(p, q) for p, q in over[::12]):
            continue
        me = yatik.felled(rnd.choice(kinds), (x, y), way, 0.77, pile, rnd)
        me.name = "KIYI_kamis_yatik"
        col.objects.link(bpy.data.objects.new(me.name, me))
        fallen += 1
    print("KIYI kamis", sum(o.name.startswith("KIYI_kamis") for o in col.objects) - fallen, "demet ayakta,", fallen, "demet yatmış", flush=True)


def flotsam(col, land=None):
    """The lake creeps towards the stone mouth (`drifting`). The broken reed it takes along has piled up on the car's far side, from the sill to the wheel,
    and floats there: soaked as it is, two thirds of it lie under the water, or it has run aground."""
    with bpy.data.libraries.load(str(KUTUP / "models/kamis/kamis.blend")) as (src, dst):
        dst.meshes = [m for m in src.meshes if m.startswith("KAMIS_") and m[6:].isdigit()]
    kinds, rnd = sorted(dst.meshes, key=lambda m: m.name), random.Random(77)
    V, F, k = [], [], 0
    for o in col.objects:
        if o.name.startswith("D1_araba") and o.type == "MESH" and not o.name.startswith(("D1_araba_ot", "D1_araba_cam")):
            v, f = otur.skin(o.data)
            m = np.array(o.matrix_basis)
            V.append(v @ m[:3, :3].T + m[:3, 3])
            F.append(f + k)
            k += len(v)
    skin = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)
    along = np.arange(-13.9, -9.1, 0.02)
    stops = [min([hit.x for z in (0.03, 0.06, 0.10, 0.16) if (hit := skin.ray_cast(Vector((-3.0, float(y), z)), Vector((1, 0, 0)), 3.6)[0])], default=0.6) for y in along]
    stops = np.array([min(stops[max(0, i - 2): i + 3]) for i in range(len(stops))])
    pile, raft, reed = yatik.Pile(-3.2, 0.6, -14.4, -8.6, lambda p: np.full(len(p), ay.LAKE_Z - 0.004)), [], []
    for _ in range(300):
        if len(raft) == FLOTSAM:
            break
        before = pile.top.copy()
        me = yatik.felled(rnd.choice(kinds), (rnd.uniform(-1.24, -0.98), rnd.uniform(-13.3, -12.1)), math.radians(91) + rnd.gauss(0, 0.07), rnd.uniform(0.55, 0.80), pile, rnd)
        v = otur.skin(me)[0]
        if (v[:, 0] > np.interp(v[:, 1], along, stops) - 0.004).any():
            pile.top = before
            bpy.data.meshes.remove(me)
            continue
        me.name = "KIYI_kamis_yigin"
        raft.append(bpy.data.objects.new(me.name, me))
        col.objects.link(raft[-1])
        for stalk, _, _ in yatik.plants(me):
            ring = v[stalk].reshape(-1, 6, 3)
            c = ring[:, :5].mean(1)
            wide = np.linalg.norm(ring[:, 0] - c, axis=1)
            reed.append(np.concatenate([c[1:], (wide[1:] ** 2 * np.linalg.norm(np.diff(c, axis=0), axis=1))[:, None]], 1))
    reed = np.concatenate(reed)
    reed = reed[np.argsort(reed[:, 2])]
    down = reed[np.searchsorted(np.cumsum(reed[:, 3]), DROWNED * reed[:, 3].sum()), 2] - ay.LAKE_Z
    if land:
        down = min(down, float((reed[:, 2] - land.base(reed[:, 0], reed[:, 1])).min()))
    for o in raft:
        o.location.z = -down
    print("KIYI arabaya yığılan saz", len(raft), "demet,", round(1000 * down), "mm battı, en yüksek yeri suyun", round(1000 * (float(np.nanmax(pile.top)) - down - ay.LAKE_Z)), "mm üstünde", flush=True)


def far_bank(col, wood):
    """The wood closes round the lake: a black line of pines between water and sky, three deep, and the lake's mist before it."""
    kinds = sorted((m for m in bpy.data.meshes if m.name.endswith("LOD2_30000")), key=lambda m: m.name)
    stands = bpy.data.collections.new("KIYI_karsi_agaclar")
    col.children.link(stands)
    rnd, count = random.Random(17), 0
    for k in range(230):
        a = 2 * math.pi * k / 230
        out = Vector((math.cos(a), math.sin(a)))
        shore = None
        for r in np.arange(40, 120, 1.0):
            p = Vector(GOL_ORTA) + out * float(r)
            hit = wood.floor.ray_cast(Vector((p.x, p.y, 60.0)), Vector((0, 0, -1)))[0]
            if hit and hit.z > GOL_Z + 0.35:
                shore = float(r)
                break
        if shore is None:
            continue
        for row in range(3):
            p = Vector(GOL_ORTA) + out * (shore + 1.5 + 4.5 * row + rnd.uniform(-1.4, 2.4)) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            hit = wood.floor.ray_cast(Vector((p.x, p.y, 60.0)), Vector((0, 0, -1)))[0]
            if not hit or (p - Vector(KIYI_AT)).length < 48 or rnd.random() < 0.18:
                continue
            tree = bpy.data.objects.new("KIYI_karsi_agac", rnd.choice(kinds))
            size = rnd.uniform(0.62, 1.30)
            tree.matrix_world = Matrix.LocRotScale(Vector((p.x, p.y, hit.z - 0.15 - rnd.choice((0.0, 0.0, 2.0, 4.5, 7.5)) * size)), Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.uniform(-0.05, 0.05), 3, "X"), (size, size, size))
            stands.objects.link(tree)
            count += 1
    # sheets of mist one over the other: dense on the water, gone at the height of a man
    for k, (top, dense) in enumerate(((0.7, 0.010), (1.5, 0.007), (2.8, 0.004), (4.6, 0.002))):
        m, n = ay.fresh(f"KIYI_gol_sisi_{k}")
        # it is lit by the sky as it is, seen before a sky that is dimmed: half of the light stays in it, or it shone by itself
        v = n.add("AddShader")
        n.put(v.inputs[0], n.add("VolumeScatter", Color=(1.0, 1.0, 1.0), Density=0.48 * dense, Anisotropy=0.0).outputs[0])
        n.put(v.inputs[1], n.add("VolumeAbsorption", Color=(0.0, 0.0, 0.0), Density=0.52 * dense).outputs[0])
        n.put(n.add("OutputMaterial").inputs["Volume"], v.outputs[0])
        z0, (x0, x1, y0, y1) = ay.LAKE_Z + 0.004 + 0.002 * k, (-190.0, 110.0, -170.0, -13.2 - 1.6 * k)
        # its back rises and falls in long folds that run away from the shore: across them, over a hundred metres, all humps together made one
        # straight edge. It runs out flat towards the shore, and here and there the far bank stands free
        X, Y = np.meshgrid(np.linspace(x0, x1, 241), np.linspace(y0, y1, 121), indexing="ij")
        turn, away = np.arctan2(X, 6.0 - Y), np.hypot(X, 6.0 - Y)
        T = z0 + top * (0.05 + 5.5 * np.clip(fbm(turn * 5.0 + 5 * k, away / 70, 90 + k, 4) - 0.42, 0, 1)) * smooth_step(0.0, 5.0 + 4 * k, y1 - Y)
        T = np.maximum(T, z0 + 0.01)
        r, c = X.shape
        idx = np.arange(r * c).reshape(r, c)
        quad = lambda q: np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
        rim = np.concatenate([idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]])
        wall = np.stack([rim + r * c, np.roll(rim, -1) + r * c, np.roll(rim, -1), rim], -1)
        sheet = bpy.data.meshes.new(f"KIYI_gol_sisi_{k}")
        sheet.from_pydata(np.concatenate([np.stack([X, Y, T], -1).reshape(-1, 3), np.stack([X, Y, np.full(X.shape, z0)], -1).reshape(-1, 3)]).tolist(), [],
                          np.concatenate([quad(idx), quad(idx + r * c)[:, ::-1], wall]).tolist())
        sheet.materials.append(m)
        col.objects.link(bpy.data.objects.new(sheet.name, sheet))
    print("KIYI karsi kiyi", count, "agac", flush=True)


# --- Night, headlight, fog ----------------------------------------------------------------------------------

def headlight(col, aim):
    """One headlight still burns, just above the water; the lake runs down its glass and breaks the light."""
    reed = [o for o in col.objects if o.name.startswith("KIYI_kamis") and "yatik" not in o.name]
    # Seen against the lamp every wet bank of the road mirrors it and turns to tin: the road takes its light without the glare. The lake mirrors its glass.
    road = [o for o in bpy.data.objects if o.name.startswith(("YOL_eski_araba_yolu", "KIYI_yol_izi", "GOL_karasu"))]
    for name, only_on in [("D1_far_0", None), *([("D1_far_0_yol", road)] if road else [])]:
        ob = bpy.data.objects.new(name, bulb(name, 0.36, 0.17, AMPUL))
        ob.location, ob.rotation_euler = FAR, aim.to_track_quat("-Z", "Y").to_euler()
        ob.visible_glossy = not only_on
        if road:
            ob.light_linking.receiver_collection = ay.only(name + "_alan", road, "INCLUDE" if only_on else "EXCLUDE")
        # its own glass has already been reckoned in its beam; reed is thinner than its shadow would say: its banks had cut the fog off to both sides like a wall
        ob.light_linking.blocker_collection = ay.only(name + "_tutan", [*reed, bpy.data.objects["D1_araba_far"]], "EXCLUDE")
        col.objects.link(ob)


def box(name, x, y0, y1, z0, z1):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-x, y0, z0), (x, y0, z0), (x, y1, z0), (-x, y1, z0), (-x, y0, z1), (x, y0, z1), (x, y1, z1), (-x, y1, z1)], [],
                   [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return me


def moonlight(sc, mark):
    """The way to the moon in the frame of KIYI, its strength, and what the crowns leave of it and of the sky: asked once, nothing in the wood moves."""
    moon = (mark.matrix_world.to_3x3().inverted() @ bpy.data.objects["AY"].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    if "gece" not in KEPT:
        KEPT["gece"] = moon, AY, GOK_SISTE, sis.seen_from(sc, mark, moon, 1.0), sis.seen_from(sc, mark, (0.0, 0.02, 1.0), 4.0)
    return KEPT["gece"]


def behind_the_eye(sc):
    """The visitor himself, whom the lamp throws onto the fog: his eyes are where the picture is taken from; both stand in the frame of KIYI."""
    him = bpy.data.objects.get("KIYI_ziyaretci")
    if him:
        look = sc.camera.rotation_euler.to_matrix() @ Vector((0, 0, -1))
        away = Vector((look.x, look.y, 0)).normalized()
        him.location = sc.camera.location - 0.10 * away - Vector((0, 0, 1.66))
        him.rotation_euler = (0, 0, math.atan2(away.y, away.x) + math.pi / 2)
        held = him.get(sc.camera.get("kolu", "uzak"))
        if held:
            let(him, data=held)


def heads(raised):
    """Nobody sees them raise their heads, or bow them: they have done it."""
    for o in bpy.data.objects:
        if o.name.startswith("KIYI_golge"):
            let(o, hide_render=o.name.endswith("_kalkik") != raised)


def in_the_beam():
    """Who stands before the lamp, row by row: how far off, how finely his shadow is drawn, his body and its place."""
    stand = [o for o in bpy.data.objects["D1_far_0"].users_collection[0].objects if o.name.startswith("KIYI_golge") and not o.hide_render]
    groups = [(y - FAR[1], 2600, [(o.data, o.matrix_basis.copy()) for o in stand if min(ay.ROWS, key=lambda v: abs(v - o.location.y)) == y]) for y in ay.ROWS]
    him = bpy.data.objects.get("KIYI_ziyaretci")
    if him and him.location.y > FAR[1] + 0.3:
        groups.insert(0, (him.location.y - FAR[1], 1200, [(him.data, him.matrix_basis.copy())]))
    return [g for g in groups if g[2]]


def shadows(percent):
    """What the lamp sees of them, half as fine for a small picture. Whoever stands as before is not drawn again."""
    return sis.masks(FAR, [(off, width // (2 if percent <= 60 else 1), people) for off, width, people in in_the_beam()], sis.workshop())


def steam(sc, col, mark, night, t):
    """What the lake smokes before the stone mouth is drawn into it (bugu.py). Only who kneels there with the lantern sees it."""
    looks_in = sc.camera.name.endswith("_fener")
    if looks_in:
        if "agiz" not in KEPT:
            place = mouth_frame()[0]
            place.translation.z = ay.LAKE_Z
            here = bpy.data.objects.new("D1_agiz_yeri", None)
            here.parent, here.matrix_basis = mark, place
            col.objects.link(here)
            m, n = ay.fresh("KIYI_sis_agiz")
            parts = [n.add("VolumeAbsorption", Color=(0.0, 0.0, 0.0), Density=n.attribute("density")), n.add("Emission", Color=fener.RENK, Strength=n.attribute("isik")),
                     n.add("Emission", Color=AY_RENK, Strength=n.attribute("gece"))]
            n.put(n.add("OutputMaterial").inputs["Volume"], added(n, parts))
            back, corners, faces, count = place.inverted(), [], [], 0
            for o in col.objects:
                if o.type == "MESH" and o.name.startswith(("KIYI_agiz", "D1_agiz_fener_govde")) and not o.name.startswith(("KIYI_agiz_dip", "KIYI_agiz_ot", "KIYI_agiz_yuzen")):
                    v, f = otur.skin(o.data)
                    turn = np.array(back @ o.matrix_basis)
                    v = v @ turn[:3, :3].T + turn[:3, 3]
                    near = (v[:, 0] < 3.5) & (np.abs(v[:, 1]) < 2.8) & (v[:, 2] < 1.4) & (v[:, 2] > -0.10)
                    f = f[near[f].any(1)]
                    if len(f):
                        used, f = np.unique(f, return_inverse=True)
                        corners.append(v[used])
                        faces.append(f.reshape(-1, 3) + count)
                        count += len(used)
            KEPT["agiz"] = here, m, back, BVHTree.FromPolygons(np.concatenate(corners).tolist(), np.concatenate(faces).tolist(), all_triangles=True)
        here, m, back, things = KEPT["agiz"]
        flame = bpy.data.objects["D1_agiz_isik"]
        sky = night[2] * float(night[4](*(np.full((1, 1, 1), v, np.float32) for v in (*AGIZ, 1.0)))[0, 0, 0])
        bugu.lay(col, here, m, things, tuple(back @ flame.matrix_basis.translation), flame.data.energy, tuple(back @ sc.camera.location), sky, t)
    smoke = bpy.data.objects.get("KIYI_sis_agiz")
    if smoke:
        let(smoke, hide_render=not looks_in)


def added(n, shaders):
    """All of these shaders together."""
    whole = shaders[0].outputs[0]
    for s in shaders[1:]:
        both = n.add("AddShader")
        n.put(both.inputs[0], whole)
        n.put(both.inputs[1], s.outputs[0])
        whole = both.outputs[0]
    return whole


def fog(sc, percent, t=0.0, carried=None):
    """It has come out of the wood and stands among them, thicker with every step: the first row stands dark before it, the second fades in it, the last is all
    but lost. When he has gone in, it sinks to his knees (`duvar`, 1 to 0, set by each view). sis.py works out the headlight's light in it: past those who stand
    there when the picture is taken, and past him who takes it. The night's air carries it on (esinti.py): t, in seconds. carried: the flame in his hand and its watts."""
    m = bpy.data.materials.get("KIYI_sis")
    if not m:
        m, n = ay.fresh("KIYI_sis")
        thick = n.attribute("density")
        # what a drop does not let pass it sends elsewhere, and that is in `isik` already, the lamp's, and in `gece`, the moon's and the sky's
        parts = [n.add("VolumeAbsorption", Color=(0.0, 0.0, 0.0), Density=thick), n.add("Emission", Color=AMPUL, Strength=n.attribute("isik")), n.add("Emission", Color=AY_RENK, Strength=n.attribute("gece")),
                 n.add("Emission", Color=fener.RENK, Strength=n.attribute("elde"))]
        n.put(n.add("OutputMaterial").inputs["Volume"], added(n, parts))
    if "far" in KEPT:
        next(k for k in m.node_tree.nodes if k.type == "EMISSION" and k.inputs["Strength"].links[0].from_node.attribute_name == "isik").inputs["Color"].default_value = (*KEPT["far"], 1)
    lamp = bpy.data.objects["D1_far_0"]
    aim = lamp.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    night = moonlight(sc, lamp.parent)
    steam(sc, lamp.users_collection[0], lamp.parent, night, t)
    eye = tuple(round(4 * v) / 4 for v in sc.camera.location)
    if KEPT.get("pus") != eye:  # it stands still, and the moon in it is seen from here: a hand's breadth aside it looks the same
        KEPT["pus"] = eye
        sis.haze(lamp.users_collection[0], lamp.parent, m, eye, night)
    sis.lay(lamp.users_collection[0], lamp.parent, m, FAR, tuple(aim), 0.36, 0.17, math.cos(lamp.data.spot_size / 2), ay.FAR, shadows(percent), tuple(sc.camera.location),
            {"wall": sc.camera["duvar"], "slope": ay.SLOPE, "first": ay.ROWS[0], "near": SIS_SAF, "grows": SIS_ADIM, "most": SIS, "hem": SIS_ETEK}, night, HAVA, ESINTI * t, 2 if percent <= 60 else 1, bool(sc.camera.get("yandan")), carried)


# --- Time ---------------------------------------------------------------------------------------------------

def drops(t):
    """Fog gathers on car and trunk and drips: from each of the three places again and again, never two within half a second. As the fog does, it all comes
    round after 24 seconds."""
    return [(x, y, max((old + t) % every, 0.04), size) for (x, y, old, size), every in zip(DAMLALAR, (6.0, 8.0, 8.0), strict=True)]


def burns(t, out=(), left=1.0):
    """What the lamp gives at the time t, against a full battery: strength and colour. The lake is emptying it, so it breathes, and now and then a wire
    lets go for a blink; `out`: from when to when it is dark; `left`: what is left of the battery (1: a full one). A filament without current is black in a twentieth of a second, quicker than one picture
    follows the other; with too little of it, it burns weaker and redder. Never more than three flashes in a second: more can bring on a fit."""
    volts = left * (1 - 0.025 * (math.sin(7.1 * t) + math.sin(11.3 * t + 1.7) + math.sin(3.7 * t + 0.4)) / 3)
    for a, b in out:
        if a <= t < b:
            volts = 0.0
        elif b <= t < b + 0.45:  # it comes back weakly, and trembles
            volts *= 0.80 + 0.18 * (t - b) / 0.45 + 0.04 * math.sin(17 * (t - b))
        elif a - 0.62 < t < a - 0.54 or a - 0.27 < t < a - 0.16:
            volts *= 0.86
    if not volts:
        return 0.0, AMPUL
    return dying(volts)


def dying(volts):
    """The headlight on what is left of its battery (1: a full one): how strong it still is, and its colour."""
    return volts ** 3.4, tuple(c * volts ** k for c, k in zip(AMPUL, (0.0, 0.9, 2.2), strict=True))


def moment(sc, t, out=(), still=False):
    """Everything that moves by itself, as it is at the time t: the lake runs on as it was measured, drops fall into it, and the lamp burns as it can.
    The lamp has as much current as the view says. still: as the scene was built, with a lamp that does not breathe."""
    KEPT["an"] = not still
    tree = bpy.data.materials["KIYI_gol"].node_tree
    for name, maps in (("KIYI_dalga", su.measured(KUTUP / "su/asit2019_kosu188.npz", later=10 * t)), ("KIYI_halka", su.rings(drops(t), *round_the_drops(), *HALKA))):
        passing(next(k for k in tree.nodes if k.type == "TEX_IMAGE" and k.image and k.image.name.startswith(name)), name + "_an", *maps)
    left = sc.camera.get("akim", 1.0)
    strong, colour = dying(left) if still else burns(t, out, left)
    for name in ("D1_far_0", "D1_far_0_yol"):
        if name in bpy.data.objects:
            lamp = bpy.data.objects[name].data
            lamp.energy, lamp.color = ay.FAR * strong, colour
    glass = next(k for k in bpy.data.objects["D1_araba_far"].data.materials[0].node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    glass.inputs["Emission Color"].default_value = (*(c * strong for c in colour), 1)
    KEPT["far"] = tuple(c * strong for c in colour)


# --- Views --------------------------------------------------------------------------------------------------

# Eyes in this frame; with a height given over the ground there. The last number: which moment of the drifting fog a still is taken in, out of forty that were
# drawn small; the one where the beam goes far through it and has a shape.
# name, eye, to, lens, the fog behind the shoes, f-stop, focus in metres, exposure in stops, moment in seconds
VIEWS = (
    ("KAM_kiyi_su", (-1.90, -13.7, None), (1.22, 1.0, 0.80), 30.0, 1.0, 8.0, 14.6, -1.5, 11.0),  # to his chest in the water, along the car he has come out of: they stand with bowed heads
    ("KAM_kiyi_saf", (-0.28, -5.2, None), (0.0, 1.0, 1.22), 31.0, 1.0, 8.0, 6.2, -1.3, 38.5),  # in the beam: every head is raised, and his own shadow stands in the empty place
    # before the empty place: his own shadow fills it, the lantern hangs from its left hand, and the bride's arm reaches its right one: the row is whole
    ("KAM_kiyi", (-0.13, -4.10, 1.41), (0.12, 1.35, 1.08), 33.0, 1.0, 8.0, 5.45, -0.7, 48.0),
    # squatting at the water's edge while the headlight is out for a blink: his lantern, put down on the mud, is all the light there is, and black out of the bride's shoe her hair runs past it into the lake
    ("KAM_kiyi_sac", (-0.02, 0.52, 0.56), (1.06, 0.74, 0.10), 26.0, 1.0, 8.0, 1.22, 0.1, 66.0),
    ("KAM_kiyi_araba", (8.8, -1.0, 1.80), (-2.0, -4.6, 1.08), 20.0, 1.0, 5.6, 11.0, 0.0, 38.5),  # from the bank on the right: the car, its light over the black water, and what it shines on
    ("KAM_kiyi_murat", (3.3, -7.3, 0.78), (0.3, -10.9, 0.36), 27.0, 1.0, 5.6, 4.6, -0.5, 63.0),  # from the front, over the trunk with his lantern: one lamp burns, one is dead, and all of it once more in the lake
    ("KAM_kiyi_kutuk", (3.1, -8.35, 0.62), (1.67, -10.16, 0.24), 24.0, 1.0, 5.6, 2.02, -0.7, 60.0),  # the lantern on the trunk, and it and its flame once more, head down in the water
    ("KAM_kiyi_agiz_fener", (7.03, -2.38, 0.42), (9.52, -1.60, 0.33), 40.0, 1.0, 5.6, 2.67, -0.8, 20.0),  # kneeling before it: the hand on the left, his lantern on the right, between them the hole that draws the lake's steam in
    ("KAM_kiyi_geri", (0.25, 5.4, None), (0.05, 0.4, 0.61), 22.0, 0.0, 8.0, 3.8, 0.0, 63.0),  # he looks back from the edge of the wood
)
LATER = {"KAM_kiyi_geri": (0.52, 420.0)}  # views from after he has gone in: how far the battery still drives the lamp, the watts of the lantern in his hand
PUT_DOWN = {"KAM_kiyi_sac": (1.12, 0.58, 85.0)}  # where he has put the lantern from the trunk down on the mud, to see; its watts. The headlight is out for a blink then


def views(col, ground):
    for name, eye, *_ in VIEWS:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        cam.location = (eye[0], eye[1], ground(eye[0], eye[1]) + 1.62 if eye[2] is None else eye[2])
        cam.data.clip_start, cam.data.clip_end, cam.data.dof.use_dof = 0.02, 1500, True
        col.objects.link(cam)
        look(cam)


def look(cam):
    """How a view looks from where it stands. Asked again before each picture, so that its light can be changed without building the shore anew."""
    row = next((v for v in VIEWS if v[0] == cam.name), None)
    if row:
        name, eye, to, lens, wall, stop, focus, light, when = row
        if eye[2] is not None:
            let(cam, location=Vector(eye))
        let(cam, rotation_euler=(Vector(to) - cam.location).to_track_quat("-Z", "Y").to_euler())
        let(cam.data, lens=lens)
        let(cam.data.dof, focus_distance=focus, aperture_fstop=stop)
        cam["duvar"], cam["poz"], cam["an"] = wall, light, when
        cam["akim"], cam["elde"] = LATER.get(name, (float(name not in PUT_DOWN), 0.0))
        cam["yerde"] = PUT_DOWN.get(name, (0.0, 0.0, 0.0))
        cam["yandan"] = name in ("KAM_kiyi_sac", "KAM_kiyi_araba", "KAM_kiyi_murat", "KAM_kiyi_kutuk")  # the beam is seen from its side
        cam["perde"] = HALE[name in ("KAM_kiyi_murat", "KAM_kiyi_kutuk")]  # a lamp that shines past the eye would else be a white hole in the night
        cam["kalkik"] = name not in ("KAM_kiyi_su", "KAM_kiyi", "KAM_kiyi_sac")  # nobody sees them raise their heads, or bow them
        cam["kolu"] = "yakin" if name == "KAM_kiyi" else "uzak"  # how he holds the lantern (golge_yap.py, REACHES)


def clear_away():
    """What an earlier build left, and the rough car of dis.py; the road gets back the shape it had, and the scans are read anew."""
    for o in road_meshes():
        cut, raw = o.data, bpy.data.meshes.get(f"KIYI_ham_{o.name}")
        if cut.get("kiyi_ham") and raw:
            name = cut.name
            o.data, raw.use_fake_user = raw, False
            bpy.data.meshes.remove(cut)
            raw.name = name
        elif cut.get("kiyi_ham") or cut.get("kiyi_izler"):
            raise SystemExit(f"KIYI: {o.name} kesilmiş, ham hâli dosyada yok; sahne tabandan kurulmalı")
    for o in [o for o in bpy.data.objects if o.get("kiyidan_once")]:
        w = list(o["kiyidan_once"])
        o.matrix_basis = Matrix([w[k:k + 4] for k in range(0, 16, 4)])
        del o["kiyidan_once"]
    for me in [m for m in bpy.data.meshes if m.name.startswith("KIYI_ham_")]:  # of a road that has been built anew since
        bpy.data.meshes.remove(me)
    for me in [m for m in bpy.data.meshes if m.get("kiyi_tarama")]:
        worn = {m for m in me.materials if m}
        bpy.data.meshes.remove(me)
        for m in worn:
            if not m.users:
                bpy.data.materials.remove(m)
    for o in list(bpy.data.objects):
        if o.name.startswith(("KIYI", "D1_", "KAM_kiyi", "KAM_gol_kiyisi", "GOL_karasu")):
            bpy.data.objects.remove(o)
    for data in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves, bpy.data.hair_curves, bpy.data.images, bpy.data.collections):
        for d in [d for d in data if d.name.startswith(("KIYI", "D1_", "KAM_kiyi", "GOL_karasu", "golge_")) and (data is bpy.data.collections or not d.users)]:
            data.remove(d)


def the_empty_shoes(col, land):
    """The strip of mud with everybody's shoes, twice: as he comes out of the water, and as he finds it when he looks back from the edge of the wood (`hal`). Then every pair
    has turned to him, the bride's hair with it, and in the empty place stand his own boots. Nobody ever sees it happen; every view shows one of the two."""
    places = ay.congregation()
    shoes, steps = {k: ay.Shoe(k, KUTUP) for k in ay.SINK}, ay.steps_of_his()
    for hal, name, who in (("once", "KIYI", places), ("sonra", "KIYI_don", ay.turned(places))):
        there = set(col.objects)
        level, top = ay.shore(col, KUTUP, shoes, who, land, steps, name)
        standing = ay.stand(col, shoes, who, level, name, hal == "sonra")
        ay.hair(col, next(o for o in standing if o.name.endswith("gelin")).matrix_world, top, f"{name}_sac", hal == "sonra")
        for o in set(col.objects) - there:
            o["hal"], o.hide_render = hal, hal == "sonra"
    ay.those_who_stand(col, KUTUP, places, level)


def as_he_finds_it(later, taken=False):
    """Before he has gone into the wood, or after: the shoes have turned, and the lantern that hung on the trunk he carries himself. taken: he has it, but has not gone in yet."""
    for o in bpy.data.objects:
        if "hal" in o:
            let(o, hide_render=(o["hal"] == "sonra") != later)
        elif o.name.startswith("D1_kutuk_"):
            let(o, hide_render=later or taken)


def in_his_hand(sc):
    """The lantern he has taken from the trunk: where the hand of whoever stands there would hold it (bakis.py), below the picture's edge; or where he has put it down
    on the mud (`yerde`), as its own weight lets it stand. Gives back its flame and its watts."""
    cam = sc.camera
    x, y, put = cam.get("yerde", (0.0, 0.0, 0.0))
    watts, whole = put or cam.get("elde"), cam.parent.matrix_world
    if not watts:
        if KEPT.pop("elde", None):
            fener.put_out("ELDE")
        return None
    scans = scanned("Lantern_01", shade=None, middle=False)
    if put:
        spot = np.array((whole @ Vector((x, y, 0)))[:2])
        toward = whole.to_3x3() @ (Vector((x, y, 0)) - cam.location)
        across = round(math.degrees(math.atan2(toward.y, toward.x))) + 90  # it hung from his hand: its hoop stands across the way he looks
        where, tilt = fener.stands(scans, spot, (across - 15, across, across + 15), otur.Ground(["KIYI_camur"], spot[None], 0.3), 9.0)
        print("DENGE fener çamurda", round(tilt, 1), "derece eğik", flush=True)
    else:
        look_ = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
        ahead = Vector((look_.x, look_.y, 0)).normalized()
        where = whole @ Matrix.Translation(cam.location + 0.55 * ahead + 0.42 * Vector((-ahead.y, ahead.x, 0)) - Vector((0, 0, 0.718))) @ Matrix.Rotation(math.atan2(ahead.x, -ahead.y), 4, "Z")
    flame = whole.inverted() @ where @ Vector((0, 0, 0.098))
    if KEPT.get("elde") != (*flame, watts):
        KEPT["elde"] = (*flame, watts)
        there = set(cam.users_collection[0].objects)
        fener.lit(cam.users_collection[0], "ELDE", where, "çamurda durur, alevi titrer" if put else "ziyaretçinin elinde sallanır", scans, watts)
        for o in set(cam.users_collection[0].objects) - there:
            o.visible_camera = bool(put)
        him = bpy.data.objects.get("KIYI_ziyaretci")
        if him:  # that shape is there for the headlight alone
            fener.light_only(bpy.data.objects["ELDE_isik"], [him], "EXCLUDE", "blocker")
    return flame, watts


def build_shore(parts=("ayakkabi",)):
    t = time.time()
    clear_away()
    root = bpy.data.collections.get("KABA_DIS") or bpy.context.scene.collection
    col = bpy.data.collections.new("D1_kiyi")
    root.children.link(col)
    mark = bpy.data.objects.new("KIYI", None)
    col.objects.link(mark)
    mark.matrix_world = frame()
    mark["serit"], mark["far"], mark["agiz"] = json.dumps(ay.STRIP), json.dumps(FAR), json.dumps(AGIZ)
    wood, line = Wood(), road_line()
    land = ay.Land(KUTUP, lambda x, y: wood.lie(x, y) - channel(x, y))
    cut_road(line)
    wheel_tracks(col)
    thick_ears()
    ground = lay_shore(col, land, line)
    kept = of_the_wood(wood, line, ground)
    driftwood(col, land)
    aim = drowned_car(col, land)
    lay_lake(col, land)
    peat(col)
    mouth(col, land)
    lantern(col)
    reeds(col, land, ground)
    flotsam(col, land)
    drifting(col, land)
    far_bank(col, wood)
    if "ayakkabi" in parts:
        the_empty_shoes(col, land)
        left_alone(col)
    else:
        ay.shore(col, KUTUP, {}, [], land, [])
    headlight(col, aim)
    views(col, lambda a, b: float(land.base(np.array([a]), np.array([b]))[0]))
    for o in col.objects:  # the far trees hang in a collection of their own, in the world's frame
        if o is not mark:
            o.parent = mark
    otur.seat_wood(kept)
    print("KIYI kuruldu", round(time.time() - t), "s", flush=True)


def night_of_the_shore(sc):
    """The same clouded sky as over the wood, as dark as an eye takes it that has just looked into a headlight: what it gives as light stays,
    what is seen of it, and of its image in the water, is nearly black, and no cloud burns out."""
    if sc.world and sc.world.use_nodes and not sc.world.get("kiyi_gece"):
        sc.world["kiyi_gece"] = True
        n = ay.Nodes(sc.world.node_tree)
        sky = next(k for k in n.t.nodes if k.type == "BACKGROUND").inputs
        sky["Strength"].default_value = GECE
        seen = n.add("VectorMath")
        seen.operation = "MULTIPLY"
        n.put(seen.inputs[0], sky["Color"].links[0].from_socket)
        seen.inputs[1].default_value = GECE_RENK
        n.put(sky["Color"], seen.outputs[0])
        clouds = next(k for k in n.t.nodes if k.type == "MATH" and k.operation == "POWER")
        after = [k.to_socket for k in clouds.outputs[0].links]
        cloud, ray = clouds.outputs[0], n.add("LightPath").outputs
        # there is no sun in it to be found: a map of a thousand points, not of eight thousand, spares a gigabyte and eight seconds a picture (measured 2026-12-27)
        sc.world.cycles.sampling_method, sc.world.cycles.sample_map_resolution = "MANUAL", 1024
        dim = n.calc("MULTIPLY", n.calc("DIVIDE", cloud, n.calc("ADD", cloud, 1.4)), GOK)
        for socket in after:
            n.put(socket, n.mix(n.calc("MAXIMUM", ray["Is Camera Ray"], ray["Is Glossy Ray"]), n.calc("MINIMUM", cloud, 9.0), n.calc("MULTIPLY", dim, n.mix(ray["Is Glossy Ray"], 1.0, 1.7))))
    moon = bpy.data.objects.get("AY")
    if moon:
        let(moon.data, energy=AY)
        if tuple(round(v, 4) for v in moon.data.color) != AY_RENK:
            moon.data.color = AY_RENK
        let(moon, visible_glossy=False)  # behind such a sky it lights a little, but no ripple can mirror it: it scattered white crumbs over the puddles
    for name in ("ORMAN_sis", "YOL_sis", "SIS_aydinligi", "FENER_ziyaretci", "SAPEL_sis"):  # what a scene built before 2026-12-28 still brings along
        ob = bpy.data.objects.get(name)
        if ob:
            let(ob, hide_render=True)


def lens(sc):
    """What a lens makes of a lamp in the dark: a veil over everything round it, as strong as the lamp's own light at the eye and falling with the square of the
    angle, as the CIE has measured it in people's eyes: ten times the light over the angle's square. The noise is taken out here as well: guided by what the picture
    shows, but in the fog by the light alone. There the guide knows only the trees and the ground behind it, and drew their edges through it."""
    here = round(2 * sc.camera.location.y) / 2, sc.camera["duvar"], sc.render.resolution_x * sc.render.resolution_percentage, sc.camera["perde"]
    if KEPT.get("mercek") == here:
        return
    KEPT["mercek"] = here
    ng = bpy.data.node_groups.new("KIYI_mercek", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layer = sc.view_layers[0]
    layer.cycles.denoising_store_passes, layer.use_pass_z = True, True
    seen, out = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("NodeGroupOutput")
    seen.scene = sc
    clean = seen.outputs["Image"]
    if sc.camera["duvar"]:
        guided, plain_, far, mix = ng.nodes.new("CompositorNodeDenoise"), ng.nodes.new("CompositorNodeDenoise"), ng.nodes.new("ShaderNodeMath"), ng.nodes.new("ShaderNodeMix")
        for k in (guided, plain_):
            ng.links.new(seen.outputs["Noisy Image"], k.inputs["Image"])
        for k in ("Albedo", "Normal"):
            ng.links.new(seen.outputs[f"Denoising {k}"], guided.inputs[k])
        far.operation, far.inputs[1].default_value = "GREATER_THAN", 4.2 - here[0]
        ng.links.new(seen.outputs["Depth"], far.inputs[0])
        mix.data_type = "RGBA"
        a, b = (k for k in mix.inputs if k.type == "RGBA" and k.enabled)
        ng.links.new(far.outputs[0], next(k for k in mix.inputs if k.type == "VALUE" and k.enabled))
        ng.links.new(guided.outputs[0], a)
        ng.links.new(plain_.outputs[0], b)
        clean = next(k for k in mix.outputs if k.type == "RGBA" and k.enabled)

    def calc(op, a, b):
        k = ng.nodes.new("ShaderNodeVectorMath")
        k.operation = op
        ng.links.new(a, k.inputs[0])
        if isinstance(b, bpy.types.NodeSocket):
            ng.links.new(b, k.inputs[1])
        else:
            next(s for s in k.inputs[1:] if s.enabled).default_value = b
        return next(s for s in k.outputs if s.enabled)

    lamps, whole = calc("MAXIMUM", calc("SUBTRACT", clean, (3.0, 3.0, 3.0)), (0.0, 0.0, 0.0)), clean
    for k in range(8):  # blurs, each twice as wide as the last: together they fall as one over the square
        blur = ng.nodes.new("CompositorNodeBlur")
        blur.inputs["Type"].default_value = "Fast Gaussian"
        blur.inputs["Size"].default_value = [3 * 0.0016 * 2**k * sc.render.resolution_x * sc.render.resolution_percentage / 100] * 2
        ng.links.new(lamps, blur.inputs["Image"])
        whole = calc("ADD", whole, calc("SCALE", blur.outputs["Image"], sc.camera["perde"] / 754))  # eight of them, each a part of the whole
    ng.links.new(whole, out.inputs["Image"])
    old = sc.compositing_node_group
    sc.compositing_node_group, sc.render.use_compositing = ng, True
    if old and old.name.startswith("KIYI_mercek"):
        bpy.data.node_groups.remove(old)


def drawing(sc, percent, samples, part=None):
    """How every picture of the game is drawn, here and farther up the road (bakis.py)."""
    let(sc.render, engine="CYCLES", use_persistent_data=True)  # naming the engine again, even the same one, throws the whole kept scene away
    let(sc.cycles, device="CPU", samples=samples, use_adaptive_sampling=True, adaptive_threshold=0.02, use_denoising=True, denoiser="OPENIMAGEDENOISE",
        max_bounces=5, diffuse_bounces=2, glossy_bounces=3, transparent_max_bounces=48, volume_bounces=0,
        caustics_refractive=False)  # what a lamp sends into the lake is counted straight already
    # the fog's light is worked out already (sis.py): one march through it is cleaner than ten throws of dice, and as the shadows run along the rays, steps of
    # thirty-two cells show the same picture as steps of one (measured: two thousandths) in a tenth of the time
    let(sc.cycles, volume_biased=True, volume_step_rate=32.0)
    let(sc.cycles_curves, shape="THICK")
    let(sc.view_settings, view_transform="AgX", look="None")
    let(sc.render, resolution_x=1536, resolution_y=640, resolution_percentage=percent, use_simplify=True)
    let(sc.cycles, texture_limit_render="2048")  # a frame of this width shows no more of them, and with all of their eight thousand it does not fit into the memory
    let(sc.render.image_settings, file_format="PNG", color_mode="RGB")
    x0, x1, y0, y1 = part or (0, 1, 0, 1)  # only a part of the frame, from the lower left; the whole one again after it
    let(sc.render, use_border=bool(part), use_crop_to_border=bool(part), border_min_x=x0, border_max_x=x1, border_min_y=y0, border_max_y=y1)
    night_of_the_shore(sc)
    for c in bpy.data.collections:
        let(c, hide_render=c.name in ("ORMAN_kutuphane", "AGAC_ornekleri"))


def develop(sc, folder, name):
    """Draws it, and keeps it once more with its whole range of light: the grade is judged on that, without drawing it again."""
    sc.render.filepath = str(Path(folder) / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    kept = sc.render.image_settings
    kept.file_format, kept.color_depth = "OPEN_EXR", "16"
    bpy.data.images["Render Result"].save_render(str(Path(folder) / f"{name}.exr"), scene=sc)
    kept.file_format, kept.color_depth = "PNG", "8"


NEAR_BY, SEEN, SHADE = 12.0, 150.0, 60.0  # metres: what stays, seen or not; how far the night lets one see between trees, and twice as far over the open lake; how long a shadow the moon draws
AWAY = []


def out_of_sight(sc, cam, water=None):
    """All of it together does not fit into the memory of one picture. What he cannot see from here, and what throws no shadow into what he sees, stays away for
    as long as this view is drawn. water: how high the lake stands that shows him everything once more, head down."""
    things = [o for o in sc.objects if o.type in {"MESH", "CURVE", "CURVES"} and not o.hide_render]
    box, m = (np.array([k(o) for o in things], np.float32) for k in (lambda o: [tuple(c) for c in o.bound_box], lambda o: [tuple(r) for r in o.matrix_world]))
    corners = np.einsum("nij,nkj->nki", m[:, :3, :3], box) + m[:, None, :3, 3]
    mid = corners.mean(1)
    size = np.linalg.norm(corners - mid[:, None], axis=2).max(1)
    eye, turn = np.array(cam.matrix_world.translation), np.array(cam.matrix_world.to_3x3())
    wide, high = np.abs([(p.x / p.z, p.y / p.z) for p in cam.data.view_frame(scene=sc)]).max(0)
    moon = np.array(bpy.data.objects["AY"].matrix_world.to_3x3().col[2])
    stays, far = np.linalg.norm(mid - eye, axis=1) - size < NEAR_BY, SEEN if water is None else 2 * SEEN
    for k, low in [(k, False) for k in np.arange(0.0, SHADE + 1, 5.0)] + [(0.0, True)] * (water is not None):
        seen = mid * (1, 1, -1) + (0, 0, 2 * water) if low else mid - k * moon
        x, y, z = ((seen - eye) @ turn).T
        stays |= (z < size) & (-z - size < far) & (np.abs(x) < wide * np.maximum(-z, 0) + size * math.hypot(1, wide)) & (np.abs(y) < high * np.maximum(-z, 0) + size * math.hypot(1, high))
    for o in sc.objects:  # what stands round a flame, and in the way of the headlight
        if o.type == "LIGHT" and o.data.type != "SUN" and not o.hide_render:
            lamp, to = np.array(o.matrix_world.translation), eye - np.array(o.matrix_world.translation)
            if np.linalg.norm(to) < SEEN:
                on = np.clip((mid - lamp) @ to / (to @ to), 0, 1 if o.name.startswith("D1_far") else 0)[:, None]
                stays |= np.linalg.norm(mid - lamp - on * to, axis=1) - size < 10
    AWAY[:] = [o for o, s in zip(things, stays, strict=True) if not s]
    for o in AWAY:
        o.hide_render = True
    print("KIYI görüşün dışında kalan", len(AWAY), "/", len(things), flush=True)


def all_back():
    while AWAY:
        AWAY.pop().hide_render = False


def shoot(folder, wanted, percent, samples, part=None, out=()):
    """wanted: (camera, name), or for a picture out of a moving shot (camera, name, seconds, whether they have raised their heads)."""
    sc = bpy.context.scene
    drawing(sc, percent, samples, part)
    for cam, name, *when in wanted:
        t = time.time()
        all_back()
        let(sc, camera=bpy.data.objects[cam])
        if not when:  # a moving shot leads the camera itself (cekim.py)
            look(sc.camera)
        now, raised = when or (sc.camera["an"], sc.camera["kalkik"])
        if when:
            moment(sc, now, out)
        elif KEPT.get("an") or KEPT.get("akim", 1.0) != sc.camera.get("akim", 1.0):  # a picture out of a moving shot came before, or one with another lamp
            moment(sc, 0.0, still=True)
        KEPT["akim"] = sc.camera.get("akim", 1.0)
        lens(sc)
        let(sc.view_settings, exposure=sc.camera["poz"])
        for o in bpy.data.objects:
            if o.name.startswith("D1_agiz"):
                let(o, hide_render=not cam.endswith("_fener"))
        as_he_finds_it(bool(sc.camera.get("elde")), bool(sc.camera.get("yerde", (0, 0, 0))[2]))
        carried = in_his_hand(sc)
        heads(raised)
        behind_the_eye(sc)
        fog(sc, percent, now, carried)
        bpy.context.view_layer.update()
        out_of_sight(sc, sc.camera, bpy.data.objects["GOL_karasu"].matrix_world.translation.z + ay.LAKE_Z)
        develop(sc, folder, name)
        print("CEKILDI", name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "kur":
        build_shore(tuple(args[2:]) or ("ayakkabi",))
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()), copy=True)
    else:
        flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
        shoot(args[1], [a.split("=", 1) for a in args[2:] if not a.startswith("--")], int(flags.get("olcek", 100)), int(flags.get("ornek", 48)),
              [float(v) for v in flags["alan"].split(",")] if "alan" in flags else None)
