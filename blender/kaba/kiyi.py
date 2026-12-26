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
from mathutils.kdtree import KDTree

KOK = Path(globals().get("KABA_KOK") or Path(__file__).resolve().parent)
sys.path.insert(0, str(KOK.parent))
from sahne.ortak import blur, fbm, smooth_step

from sahne import ayakkabilar as ay

KUTUP = Path(globals().get("LIB") or r"C:\Users\tayla\Repos\Karasu-Konagi\kaynak")
KIYI_AT, KIYI_YON = (-87.3, -100.0), (0.692, 0.722)  # where the road goes under, and its way into the wood
GOL_Z = -5.6  # WATER_Z of dis.py
GOL_ORTA, GOL_R = (-140.0, -140.0), 88.0  # farther out no point of the land lies under the water
YAKIN = (-22.0, 22.0, -14.0, 26.0)  # x0, x1, y0, y1: laid anew, fine enough to walk on
INCE = 0.025
FAR = (-0.55, -10.5, 0.78)
AGIZ = (9.5, -1.5)
KAMIS = 330  # bunches of reed on both banks
GERI = 240.0  # watts of the headlight that the mist gives back to the car
GECE = 0.065  # the sky; over the wood gece.py gives it 0.11
GOK = 1.5  # the brightest cloud as the eye sees it, in the same measure
IZLER, SPUR = (6.4, 21.0), 0.76  # from where to where the scan of a flooded rut lies in the road, and half the car's track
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
    pts = [Vector(p) for p in ((-95, -108), (-72, -84), (-56, -58), (-46, -34))]
    old = bpy.data.objects.get("YOL_eski_araba_yolu")
    if old:
        across = 151  # points from one shoulder to the other, yol.py: 2 * HALF / DU + 1
        co = np.empty((len(old.data.vertices), 3), np.float32)
        old.data.vertices.foreach_get("co", co.ravel())
        mid = co[across // 2::across]
        mid = mid[:rows(mid)]
        return np.stack(local(mid[:, 0], mid[:, 1]), -1)
    return np.array([[float(v) for v in local(*p)] for p in pts])


def off_road(x, y, line):
    near = line[(line[:, 1] > -20) & (line[:, 1] < 32)][::6]
    out = np.full(x.shape, 99.0)
    for p in near:
        out = np.minimum(out, np.hypot(x - p[0], y - p[1]))
    return out


def lay_shore(col, land, line):
    """Lake mud between the reeds, the wood's rotten leaves above it; under the road's ruts it is let down."""
    x0, x1, y0, y1 = YAKIN
    x, y = np.arange(x0, x1 + 1e-6, INCE), np.arange(y0, y1 + 1e-6, INCE)
    X, Y = np.meshgrid(x, y, indexing="ij")
    B, patch = land.base(X, Y), land.patch(X, Y)
    leaves = smooth_step(0.36, 0.62, B + 0.30 * (fbm(X * 0.55, Y * 0.55, 61, 4) - 0.5))
    litter = ay.scan_height(KUTUP / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", ay.LEAF)
    Z = land.relief(X, Y, B, patch * (1 - leaves)) + leaves * (0.010 + 0.030 * litter(X, Y))
    way = off_road(X[::8, ::8], Y[::8, ::8], line).repeat(8, 0).repeat(8, 1)[:len(x), :len(y)]
    Z -= 0.42 * smooth_step(2.0, 1.5, blur(way, 4)) * smooth_step(YOL_BAS, YOL_BAS + 1.5, Y)
    rim = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y))
    Z -= 0.12 * smooth_step(0.6, 0.0, rim)
    sheet = land.sheet(X, Y, B) - 0.02 * leaves
    into = ay.seam(X, Y)
    inside = into[:-1, :-1] > 0.5
    ay.grid_mesh(col, "KIYI_toprak", X, Y, Z - 0.020 * smooth_step(0.20, 0.38, into), ay.mud_material(KUTUP),
                 {"kesek": patch * (1 - leaves), "islak": land.wet(Z, B, sheet) * (1 - leaves), "yaprak": leaves}, ~inside)
    s = 2
    low = ((sheet - Z) * smooth_step(0.26, 0.10, into))[::s, ::s]
    here = (low[:-1, :-1] > -0.02) & ~inside[::s, ::s][:low.shape[0] - 1, :low.shape[1] - 1] & (Y[::s, ::s][:-1, :-1] > -1.5)
    ay.grid_mesh(col, "KIYI_su_tabakasi_dis", X[::s, ::s], Y[::s, ::s], sheet[::s, ::s], ay.clear_water(), {"derin": low}, here)
    print("KIYI toprak", Z.size, "nokta", flush=True)


def lake_water():
    """Black from the peat of the wood: after a hand's depth nothing comes back out of it. Almost still."""
    m, n = ay.fresh("KIYI_gol")
    deep = n.attribute("derin")
    swell = n.add("Bump", Height=n.noise(0.9, 2.0), Distance=0.010, Strength=0.30).outputs[0]
    wave = n.add("Bump", Height=n.noise(6.0, 3.0), Distance=0.0025, Strength=0.35, Normal=swell).outputs[0]
    edge = n.ramp(deep, 0.0, 0.004)
    clear = n.calc("POWER", 2.718, n.calc("MULTIPLY", deep, -30.0))
    through = n.mix(edge, (1.0, 1.0, 1.0), n.mix(clear, (0.0, 0.0, 0.0), (0.72, 0.70, 0.58)))
    mix = n.add("MixShader", Fac=n.calc("MULTIPLY", edge, n.add("Fresnel", IOR=1.33, Normal=wave).outputs[0]))
    n.put(mix.inputs[1], n.add("BsdfTransparent", Color=through).outputs[0])
    n.put(mix.inputs[2], n.add("BsdfAnisotropic", Color=(1.0, 1.0, 1.0), Roughness=0.02, Normal=wave).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], mix.outputs[0])
    return m


def lay_lake(col, land):
    """A disc that runs under the land: the ground itself draws the shoreline."""
    old = bpy.data.objects.get("GOL_karasu")
    if old:
        bpy.data.objects.remove(old)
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
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("YOL_eski_araba_yolu", "YOL_su_"))]:
        me = ob.data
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
    water, pieces = ay.black_water(), 0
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
        level = bed(A) + 0.014 + 0.006 * (fbm(A * 0.8, T * 0.8 + 3 * k, 33, 2) - 0.5)
        X, Y = (np.interp(A, s, mid[:, q]) + np.interp(A, s, side[:, q]) * (k * SPUR + T) for q in (0, 1))
        low = level - high
        ay.grid_mesh(col, f"KIYI_yol_su_{k}", X, Y, level, water, {"derin": low}, np.maximum.reduce([low[:-1, :-1], low[1:, :-1], low[:-1, 1:], low[1:, 1:]]) > 0)
    # what the scan covers sinks: the old ruts and the water that stood in them
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("YOL_eski_araba_yolu", "YOL_su_"))]:
        if ob.data.get("kiyi_izler"):
            continue
        ob.data["kiyi_izler"] = True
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
            down = 0.30 * smooth_step(0.60, 0.46, np.abs(np.abs(t) - SPUR)) * smooth_step(end + 0.1, end - 0.4, s[at])
            co[over, 2] -= down if ob.name.startswith("YOL_eski") else 0.4 * smooth_step(end + 0.1, end - 0.4, s[at])
            ob.data.vertices.foreach_set("co", co.ravel())
            ob.data.update()
    print("KIYI yol izi", pieces, "parca", flush=True)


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
    """The scans of one library file as meshes at their real size, middle over the origin; wet through, as everything is here."""
    have = [m for m in bpy.data.meshes if m.get("kiyi_tarama") == name]
    if have:
        return sorted(have, key=lambda m: m.name)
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
    soak([m for me in out for m in me.materials], shade)
    return sorted(out, key=lambda m: m.name)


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

    # the lake has risen since these trees stood on land; one of them holds its last branch out over the shoes
    tall, forked = drowned("Aset_tree_L_rlthg_LOD0"), drowned("Aset_tree_stump_L_qlEtl_LOD0")
    for me, x, y, turn, size in ((tall, -6.0, 1.4, -0.15, 0.80), (forked, 8.2, -7.6, 1.1, 0.95), (tall, -14.5, -9.0, 2.2, 1.0), (forked, 15.5, -3.5, 4.0, 1.1), (forked, -10.5, -13.0, 5.2, 0.8)):
        lay(me, x, y, ground(x, y) - 0.10, turn, 0.05, -0.04, size)
    # three things a real shore has given (kiyi_yap.py): a trunk the waves have rounded, a tree that fell in, and the crumbling edge of a swamp
    log = scanned("kiyi_kutuk_envirest", shade=(0.13, 0.13, 0.13))[0]
    fallen = scanned("kiyi_agac_cihiris", shade=(0.22, 0.21, 0.20))[0]
    edge = scanned("bataklik_kenari_emcderm", shade=(0.24, 0.22, 0.20))[0]
    lay(log, 7.0, -3.4, ay.LAKE_Z - 0.20, 2.5, 0.04, 0.3, 0.95)
    lay(fallen, -8.6, -3.2, ay.LAKE_Z - 0.16, 0.95, -0.07, 0.15, 1.0)
    for x, y, turn, size in ((-5.7, -0.5, 0.3, 1.15), (-8.0, 0.3, 2.6, 1.4), (-11.6, 0.2, 0.5, 1.5)):
        lay(edge, x, y, ground(x, y) - 0.11 * size, turn, rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), size)
    twigs = scanned("dry_branches_medium_01")
    bark = scanned("bark_debris_01", "LOD2")
    roots = scanned("single_root", "LOD2")
    x0, x1, y0, y1 = ay.STRIP
    done = 0
    for _ in range(60000):
        if done >= 230:
            break
        x, y = rnd.uniform(-17, 17), rnd.uniform(-9, 7)
        if x0 - 0.5 < x < x1 + 0.5 and y0 - 0.6 < y < y1 + 0.4 or math.hypot(x - AGIZ[0], y - AGIZ[1]) < 1.3:
            continue
        h = ground(x, y) - ay.LAKE_Z
        if rnd.random() > math.exp(-((h - 0.15) / 0.05) ** 2) * float(smooth_step(0.42, 0.62, fbm(np.array([x * 0.45]), np.array([y * 0.45]), 81, 2))[0]):
            continue
        slope = math.atan2(ground(x, y + 0.3) - ground(x, y - 0.3), ground(x + 0.3, y) - ground(x - 0.3, y))  # uphill: what floats comes to lie across it
        kind = rnd.random()
        me = rnd.choice(twigs if kind < 0.62 else bark if kind < 0.92 else roots)
        lay(me, x, y, h + ay.LAKE_Z + rnd.uniform(-0.03, 0.0), slope + rnd.gauss(0, 0.45), rnd.uniform(-0.06, 0.06), rnd.uniform(-0.3, 0.3), rnd.uniform(0.55, 1.15))
        done += 1
    print("KIYI suruntu", done, flush=True)


# --- The mouth of the water channel -------------------------------------------------------------------------

ESIK = -0.12  # its sill under the lake: the black water goes on inside
BAKIS = 193.0  # where it looks, degrees from the frame's +x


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
    n.put(rough, n.mix(wet, n.mix(grown, dry, 0.85), 0.20))


def crumbled(pile, where, clod, earth):
    """A scanned pile of earth where it lies, twice its real size: the clods that this has blurred come back from the scan of the mud."""
    bm = bmesh.new()
    bm.from_mesh(pile)
    bm.transform(where)
    for _ in range(3):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.015], cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new("KIYI_agiz_toprak")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    co, no = np.empty((len(me.vertices), 3), np.float32), np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", co.ravel())
    me.vertices.foreach_get("normal", no.ravel())
    side = np.abs(no) ** 4 + 1e-6
    side /= side.sum(1, keepdims=True)
    out = 0.0
    for size, high in ((1.0, 0.060), (2.6, 0.026)):
        x, y, z = (co * size).T
        out = out + high * (side[:, 0] * clod(y, z) + side[:, 1] * clod(x, z) + side[:, 2] * clod(x, y))
    co += no * out[:, None]
    me.vertices.foreach_set("co", co.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    for key, value in (("kesek", np.ones(len(co))), ("yaprak", np.zeros(len(co))), ("islak", 1.0 * smooth_step(ay.LAKE_Z + 0.05, ay.LAKE_Z, co[:, 2]) - 0.45)):
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", value.astype(np.float32))
    me.materials.clear()
    me.materials.append(earth)
    me.update()
    return me


EL = (0.075, -0.315, 0.585)  # where the wrist lies on the edge of the opening, in the mouth's frame


def mouth(col, land):
    """A culvert of big dressed stones in a hump of the bank, as wide as a man who crawls. Beside it the bank has broken off and shows its
    roots: a scan too. The hump is a sheet that begins at the edges of both."""
    place, out, left = mouth_frame()
    turn = math.radians(BAKIS)
    stone = scanned("su_agzi_landofiron", shade=(0.40, 0.40, 0.38), middle=False)[0]
    for m in stone.materials:
        weathered(m)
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
        # where it broke away its own photograph is drawn long: there the scan of the clods lies on it
        gone, clods = n.attribute("koptu"), ay.mud_maps(n, KUTUP, ay.CLOD)
        fresh_ = n.mix(1.0, n.add("HueSaturation", Color=clods["diff"], Saturation=0.6).outputs[0], (0.36, 0.28, 0.22), "MULTIPLY")
        n.put(skin.inputs["Base Color"], n.mix(gone, n.add("HueSaturation", Color=skin.inputs["Base Color"].links[0].from_socket, Saturation=0.55).outputs[0], fresh_))
        rough_ = n.add("Bump", Height=clods["disp"], Distance=0.025, Strength=gone)
        for k in skin.inputs["Normal"].links:
            n.put(rough_.inputs["Normal"], k.from_socket)
        n.put(skin.inputs["Normal"], rough_.outputs[0])
        n.put(skin.inputs["Roughness"], n.calc("MINIMUM", n.calc("MULTIPLY", skin.inputs["Roughness"].links[0].from_socket, 1.7), 0.95))  # damp earth, not foil
        for k in m.node_tree.nodes:
            if k.type == "NORMAL_MAP":
                k.inputs["Strength"].default_value = 0.5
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
    litter = ay.scan_height(KUTUP / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", ay.LEAF)
    steep = blur(np.hypot(*np.gradient(np.where(have, B + rise, B), s)), 3)
    leaves = smooth_step(0.12, 0.40, rise) * smooth_step(0.75, 0.40, steep + 0.5 * (fbm(X * 2.2, Y * 2.2, 94, 4) - 0.5))  # on a steep place none stay lying
    Z = B - 0.05 * smooth_step(0.10, 0.0, rise) + rise + lump + leaves * 0.030 * litter(X, Y)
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
    heap += -0.60 + 0.16 * (fbm(X * 3.0, Y * 3.0, 95, 4) - 0.5) + 0.07 * (fbm(X * 9.0, Y * 9.0, 96, 3) - 0.5) + 0.07 * land.clod(X * 1.6, Y * 1.6)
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
    ay.grid_mesh(col, "KIYI_agiz_tumsek", X, Y, Z, earth, {"kesek": 1 - leaves, "islak": np.where(front, 1.5 * smooth_step(ay.LAKE_Z + 0.10, ay.LAKE_Z + 0.01, Z) - 0.6, 0.35 + 0.65 * smooth_step(0.25, 0.05, rise)), "yaprak": leaves}, there)
    # on a slope no water stands: what crumbled is damp and dull, only the lake's own edge on it shines
    fallen = earth.copy()
    fallen.name = "KIYI_agiz_kesek"
    n = ay.Nodes(fallen.node_tree)
    skin = next(k for k in fallen.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    high = n.calc("SUBTRACT", n.add("SeparateXYZ", Vector=n.here()).outputs[2], ay.LAKE_Z)
    n.put(skin.inputs["Roughness"], n.calc("MAXIMUM", skin.inputs["Roughness"].links[0].from_socket, n.ramp(n.calc("ADD", high, n.calc("MULTIPLY", n.noise(14.0), 0.03)), 0.015, 0.05, 0.22, 0.58)))
    skin.inputs["Specular IOR Level"].default_value = 0.35
    clods, grain = ay.mud_maps(n, KUTUP, ay.CLOD)["disp"], ay.mud_maps(n, KUTUP, 0.55, "damp_sand")
    dark = n.mix(1.0, skin.inputs["Base Color"].links[0].from_socket, n.mix(n.ramp(clods, 0.30, 0.62), (0.34, 0.33, 0.31), (0.78, 0.76, 0.72)), "MULTIPLY")
    n.put(skin.inputs["Base Color"], n.mix(0.35, dark, n.mix(1.0, dark, n.mix(1.0, grain["diff"], (2.6, 2.6, 2.6), "MULTIPLY"), "MULTIPLY")))
    n.put(skin.inputs["Normal"], n.add("Bump", Height=grain["disp"], Distance=0.005, Strength=0.8, Normal=skin.inputs["Normal"].links[0].from_socket).outputs[0])
    pile = scanned("dirt_pile_coozy")[0]
    clod = ay.scan_height(KUTUP / "materials/brown_mud_03/brown_mud_03_disp_4k.png", ay.CLOD, 128)
    heaps = []
    for v, u, z, size, turned, lean in ((-1.12, 0.55, 0.22, 1.5, 0.06, 0.42), (-1.34, 1.00, 0.06, 1.5, 0.25, 0.22), (-1.02, 0.34, 0.12, 2.3, 1.75, 0.0), (-0.92, 0.95, -0.06, 1.9, 1.25, 0.0), (-1.60, 1.30, -0.02, 1.7, 0.2, 0.0),
                                        (1.62, 0.36, 0.10, 2.4, 1.35, 0.0), (1.42, 0.98, -0.08, 2.0, 1.95, 0.0), (2.25, 1.15, -0.04, 1.8, 0.1, 0.0), (-2.45, 1.45, 0.02, 1.8, 0.3, 0.0), (-3.30, 1.60, 0.05, 2.0, -0.2, 0.0),
                                        (-2.90, 2.05, 0.02, 1.5, 0.5, 0.0), (3.2, 1.35, 0.0, 1.9, -0.3, 0.0)):
        way = place @ Matrix.LocRotScale(Vector((u, v, z - 0.09)), Matrix.Rotation(lean, 3, "Y") @ Matrix.Rotation(turned, 3, "Z"), (size, size * 0.9, size * 1.05))
        heaps.append(bpy.data.objects.new("KIYI_agiz_toprak", crumbled(pile, way, clod, fallen)))
        col.objects.link(heaps[-1])
    # from inside, somebody holds on to the stone: a scanned arm, bled white by the lake, wet to the nails
    arm = scanned("kol_just8", shade=(1.0, 1.0, 1.0), middle=False)[0]
    hand = bpy.data.objects.new("KIYI_agiz_el", arm)
    hand.matrix_world = place @ Matrix.LocRotScale(Vector(EL), Matrix.Rotation(math.radians(-14), 3, "X"), (1.0, 1.0, 1.0))
    col.objects.link(hand)
    for m in arm.materials:
        skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        n = ay.Nodes(m.node_tree)
        pale = n.mix(1.0, n.add("HueSaturation", Color=skin.inputs["Base Color"].links[0].from_socket, Saturation=0.45).outputs[0], (0.34, 0.39, 0.38), "MULTIPLY")
        soil = n.ramp(n.noise(38.0, 6.0), 0.50, 0.66)
        tips = n.ramp(n.add("SeparateXYZ", Vector=n.add("TexCoord").outputs["Object"]).outputs[1], -0.06, -0.17)
        n.put(skin.inputs["Base Color"], n.mix(n.calc("MULTIPLY", soil, n.calc("ADD", 0.35, n.calc("MULTIPLY", tips, 0.6))), pale, (0.020, 0.016, 0.011)))
        n.put(skin.inputs["Roughness"], n.ramp(n.noise(60.0, 4.0), 0.35, 0.65, 0.26, 0.52))
        skin.inputs["Subsurface Weight"].default_value, skin.inputs["Subsurface Scale"].default_value = 0.12, 0.006
    for m in stone.materials:  # the water that ran from it down the stone
        skin = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        n = ay.Nodes(m.node_tree)
        at = n.add("TexCoord")
        at.object = hand
        x, y, z = n.add("SeparateXYZ", Vector=at.outputs["Object"]).outputs
        run = n.noise(1.0, 4.0, n.add("Mapping", Vector=at.outputs["Object"], Scale=(3.0, 24.0, 3.2)).outputs[0])
        beside = n.calc("ABSOLUTE", n.calc("ADD", y, 0.085))
        under = n.calc("MULTIPLY", n.ramp(z, 0.075, 0.01), n.ramp(n.calc("ADD", beside, n.calc("MULTIPLY", n.calc("SUBTRACT", run, 0.5), 0.16)), 0.115, 0.080))
        wet = n.calc("MULTIPLY", n.calc("MULTIPLY", under, n.ramp(x, -0.12, -0.07)), n.ramp(n.calc("ADD", run, n.calc("MULTIPLY", z, 0.45)), 0.26, 0.52))
        n.put(skin.inputs["Base Color"], n.mix(wet, skin.inputs["Base Color"].links[0].from_socket, n.mix(1.0, skin.inputs["Base Color"].links[0].from_socket, (0.42, 0.42, 0.40), "MULTIPLY")))
        n.put(skin.inputs["Roughness"], n.mix(wet, skin.inputs["Roughness"].links[0].from_socket, 0.14))
    # after two metres and a half of stone comes nothing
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
        o = bpy.data.objects.new("KIYI_agiz_ot", rnd.choice(litter_ if wood_ else grass))
        lean = 0.0 if wood_ else (0.75 if -0.1 < u < 0.7 else 0.20) + rnd.gauss(0, 0.15)
        size = rnd.uniform(0.35, 0.6) if wood_ else rnd.uniform(0.6, 1.25)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.02)), Matrix.Rotation(turn + rnd.gauss(0, 0.5), 3, "Z") @ Matrix.Rotation(lean, 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        col.objects.link(o)
        n_ += 1
    # stones that have fallen out of it lie half sunk in what came down before them
    rocks = [r for k in ("rock_moss_set_01", "rock_moss_set_02") for r in scanned(k, shade=(0.23, 0.22, 0.20))]
    for m in {m for r in rocks for m in r.materials}:
        weathered(m)
    bm = bmesh.new()
    for o in heaps:
        bm.from_mesh(o.data)
    under = BVHTree.FromBMesh(bm)
    bm.free()
    span = {r.name: np.ptp(np.array([c.co for c in r.vertices]), axis=0) for r in rocks}
    lies = []

    def lay_stone(v, u, wide, limit):
        """Drops one on whatever lies there already; over the limit nothing stays lying."""
        x, y = AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1]
        top = under.ray_cast(Vector((x, y, 4.0)), Vector((0, 0, -1)))[0]
        z = max(top.z if top else -9.0, grid(np.fmax(Z, np.nan_to_num(slopes, nan=-9.0)), x, y),
                *(q[3] + 0.42 * math.sqrt(max(q[2] ** 2 - (2 * math.hypot(v - q[0], u - q[1])) ** 2, 0.0)) if math.hypot(v - q[0], u - q[1]) < q[2] / 2 else -9.0 for q in lies))
        if z > ay.LAKE_Z + limit:
            return
        rock = rnd.choice(rocks)
        size = wide / max(span[rock.name])
        o = bpy.data.objects.new("KIYI_agiz_tas", rock)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.14 * wide)), Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.45), 3, "X") @ Matrix.Rotation(rnd.gauss(0, 0.45), 3, "Y"), (size, size, size))
        col.objects.link(o)
        lies.append((v, u, wide, z))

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
        lay_stone(v, u, rnd.triangular(0.16, 0.44, 0.26) if k < 45 else rnd.triangular(0.07, 0.20, 0.12), 0.86 - 0.9 * abs(v + 1.16) - 0.7 * u)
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
        o = bpy.data.objects.new("KIYI_agiz_kesek", rock)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, top.z - 0.1 * wide)), Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "X"), (size, size, size * 0.8))
        col.objects.link(o)
    print("KIYI agiz", len(lies), "taş", flush=True)
    k = 0
    while k < 110:  # tufts, twigs and bark that came down with the earth
        v, u = rnd.choice((-1, 1)) * rnd.uniform(0.55, 1.5) + 0.15, rnd.uniform(0.02, 1.1)
        x, y = AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1]
        z = grid(np.fmax(Z, np.nan_to_num(slopes, nan=-9.0)), x, y)
        k += 1
        if z < ay.LAKE_Z + 0.03:
            continue
        dead = rnd.random() < 0.6
        o = bpy.data.objects.new("KIYI_agiz_ot", rnd.choice(litter_ if dead else grass))
        size = rnd.uniform(0.18, 0.45) if dead else rnd.uniform(0.35, 0.8)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z - 0.01)), Matrix.Rotation(turn + rnd.gauss(0, 0.6), 3, "Z") @ Matrix.Rotation(rnd.uniform(0.3, 0.9), 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        col.objects.link(o)
    for _ in range(70):  # what floats is drawn into it, thicker towards the hole
        u = 2.6 * rnd.random() ** 1.5 - 0.15
        v = 0.12 + rnd.gauss(0, 0.16 + 0.22 * max(u, 0))
        o = bpy.data.objects.new("KIYI_agiz_yuzen", rnd.choice(litter_))
        size = rnd.uniform(0.10, 0.34)
        o.matrix_world = Matrix.LocRotScale(Vector((AGIZ[0] + u * out[0] + v * left[0], AGIZ[1] + u * out[1] + v * left[1], ay.LAKE_Z - 0.002)), Matrix.Rotation(turn + rnd.gauss(0, 0.5), 3, "Z"), (size, size, size * 0.7))
        col.objects.link(o)
    print("KIYI agiz", int(there.sum()), "tumsek yüzü,", n_, "ot", [(g.name, len(g.polygons)) for g in grass][:6], flush=True)


def lantern(col):
    """What he holds up when he bends down to the mouth; only that view has it."""
    light = bpy.data.lights.new("D1_fener", "POINT")
    light.energy, light.color, light.shadow_soft_size = 420.0, (1.0, 0.74, 0.50), 0.03
    ob = bpy.data.objects.new("D1_fener", light)
    ob.location = (6.3, -0.05, 1.25)
    ob.hide_render = True
    col.objects.link(ob)


# --- The car ------------------------------------------------------------------------------------------------

EGIM, YATIK = 15.0, -5.0  # how far its nose stands up, how far it leans to its left, in degrees


def muddied(m):
    """What the lake has left on it: up to the waterline the mud of its floor, above it a thin film that has run down."""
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
    on = n.calc("MAXIMUM", thick, film)
    dark = n.mix(1.0, mud["diff"], (0.20, 0.21, 0.17), "MULTIPLY")
    # the hand's breadth the ripples keep wet: black and shining, a thread of pale scum on its upper edge
    line = n.calc("ADD", high, n.calc("MULTIPLY", torn, 0.22))
    wet, scum = n.ramp(line, 0.035, 0.065, 1.0, 0.0), n.calc("MULTIPLY", n.ramp(line, 0.045, 0.062), n.ramp(line, 0.066, 0.090, 1.0, 0.0))
    for name, over, soaked, left in (("Base Color", dark, (0.010, 0.011, 0.009), (0.16, 0.16, 0.12)), ("Metallic", 0.0, 0.0, 0.0), ("Roughness", 0.30, 0.10, 0.7)):
        s = skin.inputs[name]
        was = s.links[0].from_socket if s.links else tuple(s.default_value)[:3] if s.type == "RGBA" else s.default_value
        n.put(s, n.mix(n.calc("MULTIPLY", scum, 0.6), n.mix(wet, n.mix(on, was, over), soaked), left))


def pressed_from_inside(pane, into):
    """Its windows are pale with breath, and water has run down in it (a photograph of stained glass). Two hands have lain on the windscreen,
    from inside, the left one slipping: there the fog is wiped off and the dark looks out."""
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
    breath = wiped.inputs[2].links[0].from_node.inputs["Base Color"]
    n.put(breath, n.mix(1.0, breath.links[0].from_socket, (2.1, 2.2, 2.2), "MULTIPLY"))
    for x, z, tilt, side in ((-0.13, 1.00, 0.16, 1), (-0.46, 0.94, -0.30, -1)):
        at, out, _face, _far = tree.find_nearest(into @ Vector((x, -11.70, z)))
        out = out if out.y < 0 else -out  # the car looks along its own -y
        up = (Vector((0, 0, 1)) - out * out.z).normalized()
        turn = Matrix((up.cross(out), up, out)).transposed() @ Matrix.Rotation(tilt, 3, "Z")
        flat = n.add("Mapping", Vector=here, Location=at, Rotation=turn.to_euler(), Scale=(0.26 * side, 0.40, 1.0))
        flat.vector_type = "TEXTURE"
        moved = n.add("VectorMath")
        n.put(moved.inputs[0], flat.outputs[0])
        moved.inputs[1].default_value = (0.5, 0.60, 0.0)
        im = n.add("TexImage", Vector=moved.outputs[0])
        im.image, im.extension = ay.picture(KUTUP / "models/kol_just8/avuc.png", data=True), "CLIP"
        print_ = im.outputs[0] if print_ is None else n.calc("MAXIMUM", print_, im.outputs[0])
    n.put(wiped.inputs[0], n.calc("MULTIPLY", n.ramp(ran.outputs[0], 0.10, 0.80, 0.90, 0.45), n.calc("SUBTRACT", 1.0, n.calc("MULTIPLY", print_, 0.97))))


def drowned_car(col, land):
    """It slid in backwards an hour ago: the front wheels on a sunken trunk, the tail in the deep, water up to its doors."""
    with bpy.data.libraries.load(str(KUTUP / "models/murat124/murat124.blend")) as (src, dst):
        dst.objects = [o for o in src.objects if o.startswith("MURAT_")]
    parts = {o.name.split("MURAT_")[1].split(".")[0]: o for o in dst.objects}
    turn = Matrix.Rotation(math.radians(EGIM), 3, "X") @ Matrix.Rotation(math.radians(YATIK), 3, "Y") @ Matrix.Rotation(math.pi, 3, "Z")
    glass = Vector((0.574, -1.912, 0.627))
    at = Vector((FAR[0], FAR[1] - 0.03, FAR[2])) - turn @ glass
    place = Matrix.LocRotScale(at, turn, (1, 1, 1))
    names = {"boya": "D1_araba", "silecek_sol": "D1_silecek_sol", "silecek_sag": "D1_silecek_sag"}
    pivots = {"silecek_sol": Vector((0.325, -1.03, 0.90)), "silecek_sag": Vector((-0.185, -1.03, 0.91))}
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
    pressed_from_inside(parts["cam"], place.inverted())
    # the other headlight has been torn out of its socket: a cable runs from it over the bumper into the water
    out = place @ Vector((-0.574, -1.80, 0.62))
    down = [out, place @ Vector((-0.60, -1.95, 0.56)), place @ Vector((-0.63, -2.04, 0.47)), Vector((0.80, FAR[1] + 0.10, 0.12)), Vector((0.83, FAR[1] + 0.16, ay.LAKE_Z - 0.35))]
    cu = bpy.data.curves.new("D1_far_kablo", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.resolution_u = "3D", 0.0045, 12
    s = cu.splines.new("NURBS")
    s.points.add(len(down) - 1)
    for p, v in zip(s.points, down, strict=True):
        p.co = (*v, 1)
    s.use_endpoint_u, s.order_u = True, 4
    cu.materials.append(parts["fitil"].data.materials[0])
    col.objects.link(bpy.data.objects.new("D1_far_kablo", cu))
    # what it lies on: a trunk that was there before the lake
    log = scanned("dead_tree_trunk_02", "LOD0")[0]
    ob = bpy.data.objects.new("KIYI_batik_kutuk", log)
    ob.matrix_world = Matrix.LocRotScale(Vector((0.55, FAR[1] - 0.72, -0.47)), Matrix.Rotation(0.18, 3, "Z") @ Matrix.Rotation(-0.215, 3, "Y"), (1.25, 1.25, 1.25))
    col.objects.link(ob)
    wheels = [(place @ Vector((x, y, 0.0))).z for x in (-0.65, 0.65) for y in (-1.26, 1.15)]
    print("KIYI araba: tekerlek altları", [round(z, 2) for z in wheels], "kapı kolu", round((place @ Vector((0.77, 0.02, 0.74))).z, 2), flush=True)


def reeds(col, land):
    """Two banks of last year's reed, thickest where the water is a hand to a knee deep; they leave the light its way to the strip, and stand
    apart where something lies in them."""
    with bpy.data.libraries.load(str(KUTUP / "models/kamis/kamis.blend")) as (src, dst):
        dst.meshes = [m for m in src.meshes if m.startswith("KAMIS_") and m[6:].isdigit()]
    kinds = sorted(dst.meshes, key=lambda m: m.name)
    rnd = random.Random(61)
    # what must stay in sight: the trunk, the fallen tree, the mouth and the way his eye takes to it
    open_ = [((5.6, -2.4), (8.4, -4.4), 0.7), ((-10.3, -5.9), (-6.9, -0.7), 0.6), ((4.6, -0.6), AGIZ, 1.25), ((AGIZ[0] + 1.0, AGIZ[1] + 0.3), (AGIZ[0] + 3.0, AGIZ[1] + 0.7), 2.1)]

    def free(x, y):
        for (ax, ay_), (bx, by), r in open_:
            t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay_) * (by - ay_)) / ((bx - ax) ** 2 + (by - ay_) ** 2)))
            if math.hypot(x - ax - t * (bx - ax), y - ay_ - t * (by - ay_)) < r:
                return False
        return True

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
        if rnd.random() > want or not free(x, y) or any((x - p) ** 2 + (y - q) ** 2 < 0.26 ** 2 for p, q in set_[-400:]):
            continue
        set_.append((x, y))
        o = bpy.data.objects.new("KIYI_kamis", kinds[k % len(kinds)])
        k += 1
        size = rnd.uniform(0.72, 1.05) * (0.8 + 0.2 * want)
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), Matrix.Rotation(rnd.gauss(0, 0.05), 3, "X") @ Matrix.Rotation(rnd.gauss(0.03, 0.05), 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (size, size, size))
        col.objects.link(o)
    # storms have laid some of it flat along the drowned line
    for _ in range(34):
        x = rnd.choice((-1, 1)) * rnd.uniform(4.9, 14.0)
        y = next((v for v in np.arange(-2.5, 4.0, 0.05) if float(land.base(np.array([x]), np.array([v]))[0]) > ay.LAKE_Z + rnd.uniform(-0.02, 0.12)), 0.0)
        if not free(x, y):
            continue
        o = bpy.data.objects.new("KIYI_kamis_yatik", rnd.choice(kinds))
        z = float(land.base(np.array([x]), np.array([y]))[0])
        o.matrix_world = Matrix.LocRotScale(Vector((x, y, z + 0.03)), Matrix.Rotation(rnd.choice((0, math.pi)) + rnd.gauss(0, 0.5), 3, "Z") @ Matrix.Rotation(math.pi / 2 - 0.02, 3, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z"), (0.22, 0.8, 0.75))
        col.objects.link(o)
    print("KIYI kamis", len(set_), "demet", flush=True)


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
        n.put(n.add("OutputMaterial").inputs["Volume"], n.add("VolumeScatter", Color=(1.0, 1.0, 1.0), Density=dense, Anisotropy=0.0).outputs[0])
        z0, (x0, x1, y0, y1) = ay.LAKE_Z + 0.004 + 0.002 * k, (-190.0, 110.0, -170.0, -13.2 - 1.6 * k)
        # its back rises and falls in long slow humps, and it runs out flat towards the shore
        X, Y = np.meshgrid(np.linspace(x0, x1, 121), np.linspace(y0, y1, 71), indexing="ij")
        T = z0 + top * (0.10 + 3.4 * np.clip(fbm(X / 17 + 5 * k, Y / 30, 90 + k, 4) - 0.34, 0, 1)) * smooth_step(0.0, 5.0 + 4 * k, y1 - Y)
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

def headlight(col):
    """One headlight still burns, just above the water; the lake runs down its glass and breaks the light."""
    shoes = [o for o in col.objects if o.name.startswith("KIYI_ayakkabi")]
    dead = [o for o in col.objects if o.name.startswith("KIYI_golge")]
    reed = [o for o in col.objects if o.name.startswith("KIYI_kamis")]
    # The dead only take a part of the light away: fog goes on through them. The shoes get a little more of it, they are the ones to be seen.
    # Seen against the lamp every wet bank of the road mirrors it and turns to tin: the road takes its light without the glare.
    road = [o for o in bpy.data.objects if o.name.startswith(("YOL_eski_araba_yolu", "KIYI_yol_izi"))]
    parts = [("D1_far_0", FAR[0], 0.70, None, False), ("D1_far_0_sizan", FAR[0], 0.30, None, True), ("D1_far_0_ayak", FAR[0], 0.45, shoes, True), ("D1_far_0_sonuk", 0.75, 0.05, None, False)]
    for name, x, share, only_on, thin in [*(parts if shoes else [("D1_far_0", FAR[0], 1.0, None, False)]), *([("D1_far_0_yol", FAR[0], 1.0, road, False)] if road else [])]:
        light = bpy.data.lights.new(name, "SPOT")
        light.energy, light.color, light.shadow_soft_size, light.spot_size, light.spot_blend = share * ay.FAR, (0.80, 1.0, 0.80), 0.045, math.radians(110), 1.0
        light.use_nodes = True
        n = ay.Nodes(light.node_tree)
        glow = next(k for k in light.node_tree.nodes if k.type == "EMISSION")
        at = n.add("TexCoord").outputs["Normal"]
        # a lamp of the seventies: a bright middle that runs out sideways, little of it upward, no round edge anywhere
        way = n.add("SeparateXYZ", Vector=at).outputs
        aside, up = n.calc("DIVIDE", way[0], 0.36), n.calc("DIVIDE", way[1], 0.17)
        beam = n.calc("POWER", 2.718, n.calc("MULTIPLY", n.calc("ADD", n.calc("MULTIPLY", aside, aside), n.calc("MULTIPLY", up, up)), -0.5))
        # drops and the grooves of its glass: streaks that run down, soft enough to be light and not a picture
        run = n.add("Mapping", Vector=at, Scale=(1.0, 0.55, 1.0)).outputs[0]
        glass = n.ramp(n.noise(22.0, 2.0, run), 0.30, 0.70, 0.97, 1.03)  # stronger, one streak stood in the fog as a straight edge
        n.put(glow.inputs["Strength"], n.calc("MULTIPLY", n.calc("ADD", beam, 0.012), glass))
        ob = bpy.data.objects.new(name, light)
        ob.location = (x, FAR[1], FAR[2])
        ob.rotation_euler = Vector((0.04, 1, -0.006)).to_track_quat("-Z", "Y").to_euler()
        if name.endswith("_sonuk"):  # it only softens the shadows; the lake must not show a second lamp
            ob.visible_glossy = False
        if only_on:
            ob.light_linking.receiver_collection = ay.only(name + "_alan", only_on, "INCLUDE")
            ob.visible_glossy = only_on is not road
        elif road:
            ob.light_linking.receiver_collection = ay.only(name + "_alan", road, "EXCLUDE")
        # reed is thinner than its shadow would say: its banks had cut the fog off to both sides like a wall
        ob.light_linking.blocker_collection = ay.only(name + "_tutan", (dead if thin else []) + reed, "EXCLUDE")
        col.objects.link(ob)


def given_back(col):
    """The headlight stands in mist: a little of its light comes back from there and lies on the car and the trunk under it."""
    lit = [o for o in col.objects if o.name.startswith(("D1_araba", "D1_silecek", "D1_far_kablo", "KIYI_batik_kutuk"))]
    light = bpy.data.lights.new("D1_far_geri", "AREA")
    light.shape, light.size, light.size_y, light.energy, light.color = "ELLIPSE", 5.0, 2.2, GERI, (0.80, 1.0, 0.84)
    ob = bpy.data.objects.new("D1_far_geri", light)
    ob.location = (-4.4, FAR[1] + 4.0, 1.7)
    ob.rotation_euler = (Vector((0, FAR[1] - 1.0, 0.5)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    ob.light_linking.receiver_collection = ay.only("D1_far_geri_alan", lit, "INCLUDE")
    col.objects.link(ob)


def box(name, x, y0, y1, z0, z1):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-x, y0, z0), (x, y0, z0), (x, y1, z0), (-x, y1, z0), (-x, y0, z1), (x, y0, z1), (x, y1, z1), (-x, y1, z1)], [],
                   [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return me


def lake_breath(col):
    """Torn mist that walks on the water between the car and the shore: in it the headlight can be seen, not only what it falls on (`yogun`, set
    by each view: from the shore it is a glow, close to the car it must not hide it)."""
    me = box("KIYI_su_sisi", 9, -16.0, -1.6, 0.03, 1.5)
    m, n = ay.fresh("KIYI_su_sisi")
    here = n.here()
    at = n.add("SeparateXYZ", Vector=here).outputs
    torn = n.ramp(n.noise(1.1, 5.0, n.add("Mapping", Vector=here, Scale=(0.5, 0.5, 1.6)).outputs[0]), 0.36, 0.72, 0.15, 1.6)
    off = n.add("VectorMath", Vector=here)
    off.operation, off.inputs[1].default_value = "DISTANCE", FAR
    near = n.calc("POWER", 2.718, n.calc("MULTIPLY", n.calc("POWER", n.calc("DIVIDE", off.outputs["Value"], 0.75), 2.0), -1.0))
    low = n.calc("ADD", n.calc("MULTIPLY", n.calc("POWER", 2.718, n.calc("MULTIPLY", at[2], -1.3)), 0.55), n.calc("MULTIPLY", near, 4.0))  # its brightest place is the lens itself
    rim = n.calc("MULTIPLY", n.ramp(n.calc("ABSOLUTE", at[0]), 4.5, 9.0, 1.0, 0.0), n.calc("MULTIPLY", n.ramp(at[1], -5.0, -1.8, 1.0, 0.0), n.ramp(at[2], 0.8, 1.5, 1.0, 0.0)))
    much = n.add("Value")
    much.name = much.label = "yogun"
    thick = n.calc("MULTIPLY", n.calc("MULTIPLY", torn, low), n.calc("MULTIPLY", rim, much.outputs[0]))
    n.put(n.add("OutputMaterial").inputs["Volume"], n.add("VolumeScatter", Color=(1.0, 1.0, 1.0), Density=thick, Anisotropy=0.35).outputs[0])
    me.materials.append(m)
    col.objects.link(bpy.data.objects.new("KIYI_su_sisi", me))


def fog(col):
    """It stands behind the strip like a wall with a ragged face, thick enough to take shadows; when he has gone in, it sinks to his knees
    (`duvar`, 1 to 0, set by each view)."""
    me = box("KIYI_sis", 18, 1.6, 17, -0.3, 7)
    m, n = ay.fresh("KIYI_sis")
    here = n.here()
    at = n.add("SeparateXYZ", Vector=here).outputs
    above = n.calc("SUBTRACT", at[2], n.calc("MULTIPLY", at[1], ay.SLOPE))
    drift = n.add("Mapping", Vector=here, Scale=(0.55, 0.55, 1.3)).outputs[0]
    torn = n.ramp(n.noise(1.0, 4.0, drift), 0.32, 0.68, 0.35, 1.5)
    # deep fog would smear the shadows: behind the shoes it stands close, to both sides it draws back between the trunks
    beside = n.ramp(n.calc("ADD", n.calc("ABSOLUTE", at[0]), n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(0.7, 3.0, drift), 0.5), 5.0)), 2.6, 12.0)
    fold = n.calc("SUBTRACT", n.noise(0.42, 3.0, drift), 0.5)
    edge = n.calc("ADD", at[1], n.calc("ADD", n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(0.9, 3.0, drift), 0.5), 1.0), n.calc("MULTIPLY", beside, n.calc("ADD", -1.6, n.calc("MULTIPLY", fold, 6.0)))))
    wall = n.add("Value")
    wall.name = wall.label = "duvar"
    wall.outputs[0].default_value = 1.0
    bank = n.calc("MULTIPLY", n.calc("MULTIPLY", n.ramp(edge, 4.2, 5.0), n.mix(beside, ay.FOG, 0.9)), wall.outputs[0])
    creep = n.calc("MULTIPLY", n.ramp(at[1], 2.9, 4.4, 0.0, 0.55), n.ramp(above, 0.02, 0.42, 1.0, 0.0))  # low, over the edge where mud and fog meet
    top = n.calc("ADD", above, n.calc("MULTIPLY", n.calc("SUBTRACT", n.noise(0.34, 3.0, drift), 0.5), 7.0))  # over it stand the trees, black
    thick = n.calc("MULTIPLY", n.calc("ADD", n.calc("MULTIPLY", bank, n.calc("POWER", n.ramp(top, 0.7, 4.6, 1.0, 0.0), 3.5)), creep), torn)
    # the same thickness for every colour, or the shadows get a brown seam; under half of the light comes back out of it
    v = n.add("AddShader")
    n.put(v.inputs[0], n.add("VolumeScatter", Color=(1.0, 1.0, 1.0), Density=n.calc("MULTIPLY", thick, 0.42), Anisotropy=0.0).outputs[0])
    n.put(v.inputs[1], n.add("VolumeAbsorption", Color=(0.0, 0.0, 0.0), Density=n.calc("MULTIPLY", thick, 0.58)).outputs[0])
    n.put(n.add("OutputMaterial").inputs["Volume"], v.outputs[0])
    me.materials.append(m)
    col.objects.link(bpy.data.objects.new("KIYI_sis", me))


# --- Views --------------------------------------------------------------------------------------------------

def views(col, ground):
    """Eyes in this frame; with a height given over the ground there."""
    for name, eye, to, lens, wall, breath, stop, focus in (
        ("KAM_kiyi", (0.10, -0.95, 0.82), (0.02, 3.0, 0.43), 19.4, 1.0, 0.0, 8.0, 2.4),
        ("KAM_kiyi_su", (0.6, -6.5, 0.28 + ay.LAKE_Z), (0.0, 8.0, 0.9), 20.0, 1.0, 0.0010, 8.0, 7.0),
        ("KAM_kiyi_araba", (1.6, 6.5, None), (-0.2, -11.0, -0.75), 27.0, 0.0, 0.0060, 5.6, 14.0),
        ("KAM_kiyi_murat", (-2.9, -4.6, 1.05), (0.15, -11.4, 0.50), 40.0, 0.0, 0.0006, 5.6, 6.3),
        ("KAM_kiyi_agiz_fener", (5.1, -0.7, None), (9.5, -1.30, 0.64), 34.0, 1.0, 0.0, 5.6, 4.0),
        ("KAM_kiyi_geri", (0.8, 22.0, None), (0.0, -10.5, 0.6), 24.0, 0.0, 0.0060, 11.0, 14.0)):
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        cam.location = (eye[0], eye[1], ground(eye[0], eye[1]) + 1.62 if eye[2] is None else eye[2])
        cam.rotation_euler = (Vector(to) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens, cam.data.clip_start, cam.data.clip_end = lens, 0.02, 1500
        cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, focus, stop
        cam["duvar"], cam["yogun"] = wall, breath
        col.objects.link(cam)


def clear_away():
    """What an earlier build left, and the rough car of dis.py."""
    for o in list(bpy.data.objects):
        if o.name.startswith(("KIYI", "D1_", "KAM_kiyi", "KAM_gol_kiyisi", "GOL_karasu")):
            bpy.data.objects.remove(o)
    for data in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.hair_curves, bpy.data.collections):
        for d in [d for d in data if d.name.startswith(("KIYI", "D1_", "KAM_kiyi", "GOL_karasu")) and (data is bpy.data.collections or not d.users)]:
            data.remove(d)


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
    lay_shore(col, land, line)
    lay_lake(col, land)
    driftwood(col, land)
    drowned_car(col, land)
    mouth(col, land)
    lantern(col)
    reeds(col, land)
    far_bank(col, wood)
    places = ay.congregation() if "ayakkabi" in parts else []
    shoes = {k: ay.Shoe(k, KUTUP) for k in ay.SINK} if places else {}
    if not places:
        ay.steps_of_his = list
    level, top = ay.shore(col, KUTUP, shoes, places, land)
    if places:
        standing = ay.stand(col, shoes, places, level)
        ay.hair(col, next(o for o in standing if o.name.endswith("gelin")).matrix_world, top)
        ay.those_who_stand(col, KUTUP, places, level)
    headlight(col)
    given_back(col)
    lake_breath(col)
    fog(col)
    views(col, lambda a, b: float(land.base(np.array([a]), np.array([b]))[0]))
    for o in col.objects:  # the far trees hang in a collection of their own, in the world's frame
        if o is not mark:
            o.parent = mark
    print("KIYI kuruldu", round(time.time() - t), "s", flush=True)


def night_of_the_shore(sc):
    """The same clouded sky as over the wood, as dark as an eye takes it that has just looked into a headlight: what it gives as light stays,
    what is seen of it, and of its image in the water, is nearly black, and no cloud burns out."""
    if sc.world and sc.world.use_nodes and not sc.world.get("kiyi_gece"):
        sc.world["kiyi_gece"] = True
        n = ay.Nodes(sc.world.node_tree)
        next(k for k in n.t.nodes if k.type == "BACKGROUND").inputs["Strength"].default_value = GECE
        clouds = next(k for k in n.t.nodes if k.type == "MATH" and k.operation == "POWER")
        after = [k.to_socket for k in clouds.outputs[0].links]
        cloud, ray = clouds.outputs[0], n.add("LightPath").outputs
        dim = n.calc("MULTIPLY", n.calc("DIVIDE", cloud, n.calc("ADD", cloud, 1.4)), GOK)
        for socket in after:
            n.put(socket, n.mix(n.calc("MAXIMUM", ray["Is Camera Ray"], ray["Is Glossy Ray"]), n.calc("MINIMUM", cloud, 9.0), n.calc("MULTIPLY", dim, n.mix(ray["Is Glossy Ray"], 1.0, 1.7))))
    moon = bpy.data.objects.get("AY")
    if moon:
        moon.data.energy = 0.25
        moon.visible_glossy = False  # behind such a sky it lights a little, but no ripple can mirror it: it scattered white crumbs over the puddles
    for name in ("ORMAN_sis", "YOL_sis", "SIS_aydinligi", "FENER_ziyaretci", "SAPEL_sis"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.hide_render = True


def shoot(folder, wanted, percent, samples, part=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device, cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = "CPU", samples, True, 0.02
    cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transparent_max_bounces, cy.volume_bounces = 5, 2, 3, 24, 0
    sc.cycles_curves.shape = "THICK"
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "None", 0.35
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 640, percent
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.render.use_persistent_data = True
    if part:  # only a part of the frame, 0 to 1 from the lower left
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = part
    night_of_the_shore(sc)
    for c in bpy.data.collections:
        c.hide_render = c.name in ("ORMAN_kutuphane", "AGAC_ornekleri")
    for cam, name in wanted:
        t = time.time()
        sc.camera = bpy.data.objects[cam]
        for material, node in (("KIYI_sis", "duvar"), ("KIYI_su_sisi", "yogun")):
            bpy.data.materials[material].node_tree.nodes[node].outputs[0].default_value = sc.camera[node]
        bpy.data.objects["KIYI_su_sisi"].hide_render = not sc.camera["yogun"]
        bpy.data.objects["D1_fener"].hide_render = not cam.endswith("_fener")
        sc.render.filepath = str(Path(folder) / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("CEKILDI", name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "kur":
        build_shore(tuple(args[2:]))
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()), copy=True)
    else:
        flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
        shoot(args[1], [a.split("=", 1) for a in args[2:] if not a.startswith("--")], int(flags.get("olcek", 100)), int(flags.get("ornek", 48)),
              [float(v) for v in flags["alan"].split(",")] if "alan" in flags else None)
