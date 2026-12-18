"""K1 hard element: the drowned village's gravestones are walking home (docs/KORKU-KARELER.md, Kare 1.1).

The lake took the village's graveyard in 1974. The stones have come up out of it, over the stable's
earth roofs and the yard's silt, each ploughing its own furrow behind it, and they stand where they
stopped: leaning into their walk, all turned to one door of the house. The first stands on its
threshold. One, the nearest, tall as a child under its turban, has turned round and leans to the visitor. Among
them somebody goes the same way on the elbows, still in the shroud; it has
torn open at the shoulders and both bare arms are out of it.

Why not the lower yard, where the graves were first written (measured 2026-12-12 from D5_01_avlu):
the stable's and the tandır's roofs hide all of it, and a stone on the lake's far shore is 40 px.

Every surface is real: the stones are scans of real Muslim gravestones from Sarajevo and Tuzi
(CC BY, varlik/tas_yap.py, makers in docs/FAB-KONAK.md), none with a name that can be read; the
silt is Poly Haven's mud, the shroud Megascans' cotton, the body figur.py's anatomy.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded

from sahne.beden_izi import _mesh, _normals, _scan_height
from sahne.figur import ASSETS, SKIN, Figure
from sahne.kursu import LINING, _math, _mix, _nodes, _ramp, _scans, _stand_in, _tone
from sahne.ortak import blur, drop, fbm, smooth_step, surface
from sahne.tarama import along_path

TAG = "K1_mezarlik"
PALE = {"gogus": 1.5, "hanadi": 1.6, "boyunlu": 1.5, "nisan": 1.0}  # the dark stones at the door must still read
TILE = 1.15  # metres of ground one mud scan covers (beden_izi.py)
STEP = 0.0125
WET, DUST = "brown_mud_02", "brown_mud_dry"
# Each stone: its scan, where its furrow leaves the roofs' lake side, a bend or more, where it stands (plan),
# how far it leans into its walk (degrees) and to its side, and whether it looks back.
STONES = (("nisan", (2.6, -13.5), (6.5, -7.4), (12.3, -3.6), 9, 1, False),
          ("boyunlu", (2.0, -13.5), (5.0, -6.6), (9.6, -3.4), 11, -2, False),
          ("hanadi", (1.6, -13.5), (3.4, -8.4), (7.0, -5.6), 13, 2, False),
          ("gogus", (0.4, -13.5), (1.4, -8.6), (4.4, -5.4), 12, -1, False),
          ("sarik", (-1.9, -13.5), (-1.3, -9.4), (1.2, -6.4), 14, 2, False),
          ("kollu", (-0.6, -13.5), (0.1, -11.0), (2.2, -9.6), 10, -1, False),
          ("nisan", (-2.3, -13.5), (-1.8, -12.9), (-1.1, -12.2), 12, 2, False),
          ("direk", (-5.9, -15.4), ((-4.4, -14.2), (-3.2, -13.0), (-3.35, -12.15)), (-4.65, -11.95), 9, 4, True))
LOOK = 1.25  # how far the head has turned to the visitor, radians (neck and head together)
# Someone crawling: where each limb points (figur.py's axes: z the way the crawler goes, -y down;
# the _r limbs are the ones the visitor sees, at -x).
CRAWL = {"pelvis": (0.06, 0.10, 1), "spine_01": (-0.05, 0.18, 1), "spine_02": (-0.06, 0.34, 1),
         "spine_03": (0.0, 0.40, 1), "neck_01": (0.05, 0.75, 0.75), "head": (0.2, 1.0, 0.3),
         "thigh_l": (0.14, -0.6, -1), "calf_l": (0.05, 0.16, -1), "foot_l": (0.05, -1.0, -0.3),
         "thigh_r": (-0.42, -0.52, 0.62), "calf_r": (0.02, -0.10, -1), "foot_r": (-0.1, 0.05, -1),
         "clavicle_l": (0.75, -0.1, 0.6), "upperarm_l": (0.3, -0.5, 0.8), "lowerarm_l": (-0.1, -0.5, 0.85),
         "hand_l": (-0.1, 0.0, 1.0),
         "clavicle_r": (-0.95, -0.05, 0.1), "upperarm_r": (-0.35, -0.9, -0.25), "lowerarm_r": (0.25, -0.2, 1.0),
         "hand_r": (0.2, -0.05, 1.0)}


# --- The ground ------------------------------------------------------------------------------

def _curve(points, step=0.05):
    """A smooth way through the points (Catmull-Rom), evenly stepped."""
    p = np.array([2 * np.array(points[0]) - points[1], *points, 2 * np.array(points[-1]) - points[-2]], np.float64)
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0.0, 1.0, 40, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    line = np.concatenate([*out, p[-2:-1]])
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at = np.linspace(0.0, far[-1], max(3, round(far[-1] / step)))
    return np.stack([np.interp(at, far, line[:, k]) for k in (0, 1)], axis=1)


class Yard:
    """The yard's and the roofs' silt as a height field over the plan."""

    def __init__(self, targets, lo, hi, seed):
        self.lo, self.seed = np.array(lo), seed
        nx, ny = (int(round((b - a) / STEP)) + 1 for a, b in zip(lo, hi, strict=True))
        self.X, self.Y = np.meshgrid((lo[0] + STEP * np.arange(nx)).astype(np.float32),
                                     (lo[1] + STEP * np.arange(ny)).astype(np.float32))
        tree, coarse = surface(targets), 4  # the floor and the roofs are flat: every fourth point is cast
        z = np.full((ny, nx), -9.0, np.float32)
        for j in range(0, ny, coarse):
            for i in range(0, nx, coarse):
                hit = drop(tree, Vector((float(self.X[j, i]), float(self.Y[j, i]))), 1.1)
                if hit and hit[0].z > 0.2:
                    z[j:j + coarse, i:i + coarse] = hit[0].z
        self.held = z > -1.0
        self.z = z
        self.silt = np.zeros_like(z)  # thickness; what is left bare stays 0
        self.wet, self.heap = np.zeros_like(z), np.zeros_like(z)
        self.there = np.zeros_like(z)

    def lay(self):
        """The flood's silt: a crust over the lake side, thinning towards the house."""
        X, Y, s = self.X, self.Y, self.seed
        self.relief = _scan_height(X, Y - 1.3 * np.where(self.held, self.z, 0.0))  # as the mesh's UVs run
        inland = Y + 11.0  # metres from the yard's lake edge towards the house
        edge = 2.6 + 3.0 * (fbm(X / 2.6, Y / 2.6, s, 3) - 0.5) - 0.10 * X
        cover = 1.0 - smooth_step(-0.9, 1.3, inland - edge)
        loose = 0.6 * np.clip((fbm(X * 2.4, Y * 2.4, s + 1, 4) - 0.28) / 0.44, 0.0, 1.0) + 0.4 * (1.0 - self.relief)
        self.there = np.maximum(self.there, (loose < cover).astype(np.float32))
        self.silt = 0.008 + (0.030 + 0.030 * fbm(X / 0.8, Y / 0.8, s + 2, 3)) * smooth_step(0.1, 0.9, cover) + 0.012 * self.relief
        self.loose = loose

    def plough(self, way, wide, seed, deep=1.0, end=True, scoops=False):
        """A furrow along way, half wide metres to each side: scraped to the ground and wet, a bank
        of mud pushed up on both sides, and the heap in front of what stopped at its end."""
        s, d, run = along_path(self.X, self.Y, [np.array(p) for p in way], wide + 0.55)
        near = np.abs(d) < wide + 0.5
        if not near.any():
            return
        s, d = s[near], d[near]
        x, y = self.X[near], self.Y[near]
        shaky = wide * (1.0 + 0.30 * (fbm(s / 0.35, 0 * s + seed, seed, 3) - 0.5))
        shaky = shaky + 0.02 * (fbm(x / 0.06, y / 0.06, seed + 1, 2) - 0.5)
        a = np.abs(d)
        inside = 1.0 - smooth_step(shaky - 0.025, shaky + 0.01, a)
        lumps = fbm(x / 0.05, y / 0.05, seed + 2, 4)
        big = fbm(s / 0.30, np.sign(d) * 5.0, seed + 3, 3)
        bank = np.exp(-((a - shaky - 0.055) / 0.05) ** 2) * (0.35 + 1.1 * big) * (0.6 + 0.8 * lumps)
        bank = bank * 0.024 * deep
        scratch = fbm(d / 0.012, s / 0.9, seed + 4, 2)  # what the stone's rough foot drew
        floor = 0.002 + 0.012 * smooth_step(0.45, 0.75, scratch) + 0.010 * fbm(x / 0.12, y / 0.12, seed + 5, 2)
        if scoops:  # it went by heaves: elbows, then the rest
            floor = floor + 0.022 * (0.5 + 0.5 * np.sin(s / 0.34 * math.tau + 2.0 * d / wide)) ** 3
        silt = self.silt[near]
        silt = silt * (1.0 - inside) + floor * inside + bank
        there = np.maximum(self.there[near], ((a < shaky + 0.05 + 0.13 * big * (0.5 + lumps)) & (
            (inside < 0.5) | (floor > 0.0075) | (self.there[near] > 0.5))).astype(np.float32))
        self.wet[near] = np.maximum(self.wet[near], np.maximum(inside, 0.45 * np.clip(bank / 0.02, 0.0, 1.0)))
        if end:
            tip = np.array(way[-1])
            ahead = np.array(way[-1]) - np.array(way[-4])
            ahead /= np.linalg.norm(ahead)
            rel = np.stack([x, y], axis=-1) - tip
            on, off = rel @ ahead, rel @ np.array((-ahead[1], ahead[0]))
            mound = (np.exp(-((np.hypot(on - 0.6 * wide, off * 0.8) - wide * 0.9) / 0.085) ** 2)
                     * smooth_step(-1.2 * wide, 0.6 * wide, on) * (0.10 + 0.07 * lumps) * deep)
            silt = silt + mound
            there = np.maximum(there, (mound > 0.006).astype(np.float32))
            self.heap[near] = np.maximum(self.heap[near], np.clip(mound / 0.05, 0.0, 1.0))
        self.silt[near], self.there[near] = silt, there
        # Where it came over the roofs' edge the mud ran down after it.
        self.spill = getattr(self, "spill", np.zeros_like(self.z))
        self.spill[near] = np.maximum(self.spill[near], 1.0 - smooth_step(shaky, shaky + 0.3, a))

    def mesh(self, name, collection):
        base = self.z.copy()
        # Over the roofs' edge, only where something came over it: a slope of mud, no step left.
        filled = np.where(self.held, base, 0.40)
        edge = np.zeros_like(base)
        for a, b in (((slice(1, None), slice(None)), (slice(None, -1), slice(None))),
                     ((slice(None), slice(1, None)), (slice(None), slice(None, -1)))):
            edge[a] = np.maximum(edge[a], (np.abs(filled[a] - filled[b]) > 0.1) & self.held[a] & self.held[b])
        step = smooth_step(0.0, 0.5, np.clip(blur(edge, 0.15 / STEP) * 0.5 / STEP, 0.0, 1.0))
        soft = filled + 2.0 * np.maximum(blur(filled, 0.15 / STEP) - filled, 0.0)
        soft = soft + 0.07 * (fbm(self.X / 0.13, self.Y / 0.13, self.seed + 8, 4) - 0.35)
        much = smooth_step(0.1, 0.75, self.spill) * step
        slope = (much > 0.02) & self.held
        base = np.where(slope, np.maximum(filled * (1.0 - much) + soft * much, filled - 0.01), base)
        slid = np.clip(blur((much > 0.15).astype(np.float32), 3), 0.0, 1.0)
        lump = 0.015 + 0.05 * fbm(self.X / 0.16, self.Y / 0.16, self.seed + 12, 4)
        lump = lump + 0.05 * smooth_step(0.50, 0.60, fbm(self.X / 0.09, self.Y / 0.09, self.seed + 13, 2))  # clods
        lump = lump + 0.012 * self.relief
        self.silt = self.silt * (1.0 - slid) + lump * slid
        self.wet *= 1.0 - 0.75 * slid
        self.heap = np.maximum(self.heap, slid)
        self.there = np.maximum(self.there, slope.astype(np.float32))
        used = (self.held | slope) & (self.there > 0.5)
        ring = used.copy()
        ring[1:] |= used[:-1]
        ring[:-1] |= used[1:]
        ring[:, 1:] |= ring[:, :-1].copy()
        ring[:, :-1] |= ring[:, 1:].copy()
        used = ring & (self.held | slope)
        z = base + np.maximum(self.silt, 0.0015)
        self.top = np.where(self.there > 0.5, z, self.z)
        corner = np.stack([z[:-1, :-1], z[:-1, 1:], z[1:, 1:], z[1:, :-1]])
        face = (used[:-1, :-1] & used[:-1, 1:] & used[1:, 1:] & used[1:, :-1]) & (np.ptp(corner, axis=0) < 0.16)
        index = np.full(z.shape, -1, np.int64)
        index[used] = np.arange(int(used.sum()))
        quads = np.stack([index[:-1, :-1][face], index[:-1, 1:][face], index[1:, 1:][face], index[1:, :-1][face]], axis=1)
        zero = np.zeros(int(used.sum()), np.float32)
        wet = np.maximum(self.wet, 0.55 * smooth_step(0.5, 0.75, fbm(self.X / 1.3, self.Y / 1.3, self.seed + 9, 3)))
        flat = np.stack([self.X[used], (self.Y - 1.3 * base)[used]], axis=1) / TILE  # runs down the slopes too
        made = _mesh(name, collection, np.stack([self.X[used], self.Y[used], z[used]], axis=1), quads,
                     {"islak": wet[used], "kaplama": self.there[used], "kenar": zero, "yigin": np.clip(self.heap, 0, 1)[used],
                      "golge": zero, "ince": zero, "beden": zero}, flat)
        made["claude_scene"] = TAG
        return made

    def at(self, x, y):
        i = np.clip(((np.asarray(x) - self.lo[0]) / STEP).astype(np.int64), 0, self.z.shape[1] - 1)
        j = np.clip(((np.asarray(y) - self.lo[1]) / STEP).astype(np.int64), 0, self.z.shape[0] - 1)
        return self.z[j, i], self.silt[j, i]


# --- The stones ------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _stones():
    with np.load(ASSETS / "taslar.npz") as data:
        return {k: data[k] for k in data.files}


def stone_material(kind):
    """The stone's own photograph, wet and dark from the lake, under the mud (a scan) it was dragged
    through: camur says how much of it clings."""
    name = f"Sahne_Mezar_Tasi_{kind}"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    photo = make("TexImage", {"Vector": make("UVMap", uv_map="UVMap").outputs["UV"]},
                 image=bpy.data.images.load(str(ASSETS / f"tas_{kind}.jpg"), check_existing=True)).outputs["Color"]
    # The sun of the day it was photographed is taken out: the bright side pressed down to the rest.
    bright = _math(make, "ADD", _math(make, "MULTIPLY", make("RGBToBW", {"Color": photo}).outputs["Val"], 4.0), 0.9)
    stone = make("VectorMath", {0: photo, 1: make("CombineXYZ", dict.fromkeys("XYZ", bright)).outputs[0]},
                 operation="DIVIDE").outputs[0]
    stone = make("HueSaturation", {"Saturation": 0.75, "Value": PALE.get(kind, 0.80), "Color": stone}).outputs["Color"]
    grid = make("UVMap", uv_map="camur").outputs["UV"]
    mud, rough, bend = _scans(nt, make, WET, grid)
    light = make("RGBToBW", {"Color": mud}).outputs["Val"]
    much = make("Attribute", attribute_name="camur").outputs["Fac"]
    # It holds where the scan's mud stands high: the edge follows the mud, not a line.
    cling = _ramp(make, _math(make, "ADD", much, _math(make, "MULTIPLY", light, 1.6)), 0.62, 0.86)
    damp = _ramp(make, much, 0.0, 0.5)
    stone = _mix(make, damp, stone, _tone(make, stone, (0.52, 0.47, 0.41)))
    colour = _mix(make, cling, stone, _tone(make, mud, (0.62, 0.56, 0.50)))
    grain = make("Bump", {"Strength": 0.35, "Distance": 0.002, "Height": make("RGBToBW", {"Color": photo}).outputs["Val"]})
    face = make("NormalMap", {"Color": bend, "Strength": 1.0}, uv_map="camur")
    normal = make("Mix", {"Factor": cling, "A": grain.outputs["Normal"], "B": face.outputs["Normal"]}, data_type="VECTOR")
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": _mix(make, cling, (0.62, 0.62, 0.62, 1.0), rough),
                                   "Normal": normal.outputs[1], "Specular IOR Level": 0.35})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.35, 0.33, 0.30, 1.0)
    return mat


def _stone(collection, name, kind, foot, heading, lean, aside, seed, sunk=0.09):
    """One stone standing at foot (world), its front to heading (radians in plan), leaning lean degrees
    forward and aside degrees to its left."""
    data = _stones()
    co, tri, uv = data[kind + "_v"].astype(np.float64), data[kind + "_t"], data[kind + "_uv"]
    z = co[:, 2]
    x = co[:, 0] + co[:, 1]
    runs = fbm(x / 0.05, z / 0.45, seed, 3)
    mud = np.clip(1.0 - (z - 0.10 - 0.55 * (runs - 0.35)) / 0.34, 0.0, 1.0)
    mud = np.maximum(mud, 0.62 * smooth_step(0.52, 0.72, fbm(x / 0.16, z / 0.2, seed + 1, 4)))
    flat = np.stack([co[:, 0] + 0.7 * co[:, 1], z], axis=1) / 0.8
    f, s = math.radians(lean), math.radians(aside)
    # Front is -y: a lean forward turns the top towards -y, aside towards +x (its left).
    tilt = np.array(((math.cos(s), 0, math.sin(s)), (0, 1, 0), (-math.sin(s), 0, math.cos(s)))) @ np.array(
        ((1, 0, 0), (0, math.cos(f), -math.sin(f)), (0, math.sin(f), math.cos(f))))
    a = heading + math.pi / 2
    plan = np.array(((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)))
    world = co @ (plan @ tilt).T + np.array(foot) - (0.0, 0.0, sunk)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(world.tolist(), [], tri.tolist())
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    mesh.uv_layers.new(name="camur").data.foreach_set("uv", flat[tri].astype(np.float32).ravel())
    mesh.attributes.new("camur", "FLOAT", "POINT").data.foreach_set("value", mud.astype(np.float32))
    mesh.shade_smooth()
    mesh.materials.append(stone_material(kind))
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = TAG
    collection.objects.link(obj)
    return obj


# --- The one in the shroud -------------------------------------------------------------------

def shroud_material(name="Sahne_Kefen", grey=(0.31, 0.305, 0.29), wet_rough=0.74):
    """Plain white cotton that lay fifty years under the lake: gone grey, soaked, the yard's mud (a
    scan) on all that touched the ground and drawn up into the weave above it (emme); where it lies
    wet on the skin (ten) the skin shows through, as it does through any soaked cotton."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]

    def laid(tile):
        return make("VectorMath", {0: uv, 1: (1 / tile, 1 / tile, 1.0)}, operation="MULTIPLY").outputs[0]

    def mask(name, lo=0.0, hi=1.0, to=1.0):
        return _ramp(make, make("Attribute", attribute_name=name).outputs["Fac"], lo, hi, 0.0, to)

    cotton, mud, dust = _scans(nt, make, LINING, laid(0.35)), _scans(nt, make, WET, laid(0.9)), _scans(nt, make, DUST, laid(0.8))
    old = _tone(make, cotton[0], grey)
    old = _mix(make, _ramp(make, make("RGBToBW", {"Color": dust[0]}).outputs["Val"], 0.05, 0.30, 0.0, 0.55), old,
               _tone(make, old, (0.62, 0.58, 0.52)))
    # The mud's water climbed the weave: the cloth takes the scan's own brown, with the scan's own blotches.
    soaked = make("Mix", {"Factor": 1.0, "A": old, "B": _tone(make, mud[0], (3.6, 3.3, 3.0))}, data_type="RGBA",
                  blend_type="MULTIPLY").outputs["Result"]
    cloth = _mix(make, mask("emme"), old, soaked)
    damp = _mix(make, mask("islak", to=0.95), cloth, _tone(make, cloth, (0.56, 0.55, 0.54)))
    light = make("RGBToBW", {"Color": mud[0]}).outputs["Val"]
    much = make("Attribute", attribute_name="camur").outputs["Fac"]
    cling = _ramp(make, _math(make, "ADD", much, _math(make, "MULTIPLY", light, 1.4)), 0.60, 0.95)
    colour = _mix(make, cling, damp, _tone(make, mud[0], (0.62, 0.56, 0.50)))
    rough = _mix(make, cling, _mix(make, mask("islak"), cotton[1], (wet_rough, wet_rough, wet_rough, 1.0)), mud[1])
    bend = make("NormalMap", {"Color": _mix(make, cling, cotton[2], mud[2]), "Strength": 1.6}, uv_map="UVMap")
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Normal": bend.outputs["Normal"],
                                   "Specular IOR Level": 0.25})
    through = _math(make, "MULTIPLY", mask("ten", to=0.65), _math(make, "SUBTRACT", 1.0, cling))
    shader = make("MixShader", {0: through, 1: bsdf.outputs["BSDF"], 2: make("BsdfTransparent").outputs["BSDF"]})
    nt.links.new(shader.outputs[0], out.inputs["Surface"])
    mat.use_transparent_shadow = True  # so the skin under it is lit as much as it is seen
    mat.diffuse_color = (0.3, 0.29, 0.27, 1.0)
    return mat


def drowned_skin(name="Sahne_Bogulmus_Deri", livid_tone=(0.52, 0.45, 0.62)):
    """The body's photographed skin after fifty years in the lake: bloodless and grey-blue, livid
    where it lies on the ground (morluk), the yard's mud (a scan) on what clawed through it (camur)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    photo = make("TexImage", {"Vector": make("UVMap", uv_map="UVMap").outputs["UV"]},
                 image=bpy.data.images.load(str(SKIN), check_existing=True)).outputs["Color"]
    pale = make("HueSaturation", {"Saturation": 0.40, "Value": 1.0, "Color": photo}).outputs["Color"]
    skin = _tone(make, pale, (0.80, 0.90, 1.0))
    livid = _ramp(make, make("Attribute", attribute_name="morluk").outputs["Fac"], 0.0, 1.0, 0.0, 0.8)
    skin = _mix(make, livid, skin, _tone(make, skin, livid_tone))
    place = make("UVMap", uv_map="UVMap").outputs["UV"]  # the body's own unwrapping: nothing smears down its sides
    film = _scans(nt, make, DUST, make("VectorMath", {0: place, 1: (7.0, 7.0, 7.0)}, operation="MULTIPLY").outputs[0])[0]
    settled = _ramp(make, make("RGBToBW", {"Color": film}).outputs["Val"], 0.08, 0.24, 0.0, 0.3)  # the lake's silt, dried on
    skin = _mix(make, settled, skin, _tone(make, film, (0.75, 0.75, 0.75)))
    mud, rough, _ = _scans(nt, make, WET, make("VectorMath", {0: place, 1: (4.0, 4.0, 4.0)}, operation="MULTIPLY").outputs[0])
    light = make("RGBToBW", {"Color": mud}).outputs["Val"]
    much = make("Attribute", attribute_name="camur").outputs["Fac"]
    cling = _ramp(make, _math(make, "ADD", much, _math(make, "MULTIPLY", light, 1.4)), 0.60, 0.95)
    colour = _mix(make, cling, skin, _tone(make, mud, (0.62, 0.56, 0.50)))
    grain = make("Bump", {"Strength": 0.5, "Distance": 0.0012, "Height": make("RGBToBW", {"Color": photo}).outputs["Val"]})
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": _mix(make, cling, (0.42, 0.42, 0.42, 1.0), rough),
                                   "Normal": grain.outputs["Normal"], "Subsurface Weight": 0.10,
                                   "Subsurface Radius": (0.6, 0.6, 0.7), "Subsurface Scale": 0.004,
                                   "Specular IOR Level": 0.45})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.5, 0.55, 0.6, 1.0)
    return mat


def _crawler():
    """The posed body in (along the way, to its left, up) metres, lying on 0, and the figure, whose
    joints (figure.at) are then in the same axes; mirrored, so that the limbs named _r are on the
    side the visitor sees."""
    figure = Figure("adam_ciglik")
    figure.pose(CRAWL)
    # The face comes round to the visitor: about the neck's and the head's own length, towards -x.
    turns = {"neck_01": (CRAWL["neck_01"], -0.4 * LOOK), "head": (CRAWL["head"], -0.6 * LOOK)}
    for side in "rl":  # both hands claw the ground
        knuckles = figure.at(f"index_01_{side}") - figure.at(f"pinky_01_{side}")
        for k, finger in enumerate(("index", "middle", "ring", "pinky")):
            for joint, curl in (("01", -0.15), ("02", 0.65), ("03", 0.55)):
                turns[f"{finger}_{joint}_{side}"] = (knuckles, curl * (0.8, 1.1, 1.0, 1.25)[k])
    p = figure.pose(CRAWL, turns)
    figure.quads, figure.uv = figure.quads[:, ::-1], figure.uv[:, ::-1]
    body, joints = (np.stack([q[:, 2], -q[:, 0], q[:, 1]], axis=1) for q in (p, figure.now))
    low = np.percentile(body[:, 2], 0.4)
    body[:, 2] = np.maximum(body[:, 2] - low, 0.003)
    joints[:, 2] -= low
    figure.now = joints
    return body, figure


def _way(inner, figure, start, cell, fine):
    """The line the shroud is wound round: level under the legs from start (x), then up the back and
    the neck, through the skull and out of its crown. Returns (points, how far along each lies, how
    far along the neck begins); the points lie cell apart, fine apart from the neck on."""
    hips, head = figure.at("spine_01"), figure.at("head")
    skull = inner[figure.part(["head"], 0.9)].mean(axis=0)
    up = _face(inner, figure)[2]
    knots = np.array([(start, hips[1], hips[2]), (hips[0] - 0.35, hips[1], hips[2]), hips, figure.at("spine_03"),
                      figure.at("neck_01"), head, skull, skull + 0.3 * up])
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(knots, axis=0), axis=1))])
    at = np.arange(0.0, far[-1], 0.002)
    line = np.stack([np.interp(at, far, knots[:, k]) for k in range(3)], axis=1)
    for _ in range(2):  # the bends rounded, over 4 cm to each side
        pad = np.pad(line, ((20, 20), (0, 0)), mode="edge")
        c = np.cumsum(np.vstack([np.zeros((1, 3)), pad]), axis=0)
        line = (c[41:] - c[:-41]) / 41
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    neck = float(far[np.argmin(np.linalg.norm(line - figure.at("neck_01"), axis=1))])
    at, s = [], 0.0
    while s < far[-1]:
        at.append(s)
        s += fine + (cell - fine) * (1.0 - float(smooth_step(neck - 0.10, neck - 0.02, s)))
    at = np.array(at)
    return np.stack([np.interp(at, far, line[:, k]) for k in range(3)], axis=1), at, neck


def _tube(inner, figure, tail, around=150, cell=0.018, fine=0.008, slack=0.12, seed=1):
    """The shroud before it falls: rings round the body along its back and up its neck, loose and
    pleated on the trunk, close on the head, drawn together over the crown and behind the feet, and
    its long end trailing. Returns (points (n, around, 3), the same with the ties drawn tight, which
    rings are ties, how far along the cloth each ring lies, where the neck begins)."""
    way, far, neck = _way(inner, figure, inner[:, 0].min() - 0.10 - tail, cell, fine)
    lies = far[np.argmin((inner ** 2).sum(axis=1)[:, None] - 2 * inner @ way.T + (way ** 2).sum(axis=1)[None], axis=1)]
    crown, feet = float(lies.max()), tail
    ties = (crown + 0.03, feet)
    way, far = way[far < ties[0] + 0.05], far[far < ties[0] + 0.05]
    n = len(far)
    ahead = np.gradient(way, far, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    side = np.array((0.0, 1.0, 0.0)) - ahead * ahead[:, 1:2]
    side /= np.linalg.norm(side, axis=1)[:, None]
    top = np.cross(ahead, side)
    fine_ways = np.linspace(0.0, math.tau, 72, endpoint=False)
    ways = np.stack([np.cos(fine_ways), np.sin(fine_ways)])
    middle, reach, known = np.zeros((n, 2)), np.zeros((n, 72)), np.zeros(n, bool)
    wide = np.maximum(2.0 * np.gradient(far), 0.012)
    for k in range(n):
        ring = inner[np.abs(lies - far[k]) < wide[k]] - way[k]
        if len(ring) and feet + 0.13 < far[k] < crown - 0.01:  # not the toes' or the crown's last tip alone
            ring = np.stack([ring @ side[k], ring @ top[k]], axis=1)
            middle[k] = (ring.min(axis=0) + ring.max(axis=0)) / 2
            reach[k] = ((ring - middle[k]) @ ways).max(axis=0)
            known[k] = True
    filled = np.flatnonzero(known)[np.argmin(np.abs(np.arange(n)[:, None] - np.flatnonzero(known)[None]), axis=1)]
    middle, reach = middle[filled], reach[filled]

    def even(a, by):
        pad = np.pad(a, ((by, by), (0, 0)), mode="edge")
        c = np.cumsum(np.vstack([np.zeros((1, a.shape[1])), pad]), axis=0)
        return (c[2 * by + 1:] - c[:-2 * by - 1]) / (2 * by + 1)

    widest = np.stack([np.roll(np.pad(reach, ((4, 4), (0, 0)), mode="edge"), r, axis=0)[4:-4] for r in range(-4, 5)]).max(axis=0)
    middle, reach = even(middle, 4), even(widest, 3)
    angle = np.linspace(0.0, math.tau, around, endpoint=False)
    turn = np.cos(angle[:, None] - fine_ways[None, :])
    close = smooth_step(neck - 0.10, neck + 0.02, far)  # 0 on the trunk, 1 from the neck on
    out, tight = np.zeros((n, around, 3)), np.zeros((n, around, 3))
    for k, s in enumerate(far):
        # The hull's outline from its support lines, clear of the body, pleated.
        loose = slack * (1.0 - 0.75 * close[k])
        r = np.where(turn > 0.15, (reach[k] + 0.035 - 0.021 * close[k]) / np.maximum(turn, 0.15), 9.0).min(axis=1)
        pleat = fbm(angle * 4.2, np.full(around, s * 1.3), seed, 3) - 0.5
        r = r * (1.0 + loose * np.sin(11 * angle + 9.0 * pleat + 1.5 * s) * (0.6 + 1.2 * abs(pleat[0])) + loose * 0.6)
        pull = 1.0 - 0.80 * math.exp(-(min(abs(s - t) for t in ties) / 0.055) ** 2)
        if s > crown:
            r = np.minimum(r, 0.07 + 0.01 * np.sin(9 * angle))
        c = way[k] + middle[k, 0] * side[k] + middle[k, 1] * top[k]
        flat = 1.0
        if s < feet:  # the trailing end: flat on the ground, as wide as the cloth
            gone = (feet - s) / tail
            wave = 0.10 * math.sin(3.2 * gone) + 0.05 * math.sin(8.0 * gone)
            r = 0.12 + (0.13 + 0.05 * math.sin(7 * gone)) * smooth_step(0.0, 0.25, gone) + 0.02 * np.sin(13 * angle + 5 * gone)
            flat = 1.0 - 0.72 * smooth_step(0.0, 0.25, gone)
            c = np.array((c[0], c[1] + wave, c[2] * (1 - smooth_step(0, 0.2, gone)) + 0.05 * smooth_step(0, 0.2, gone)))
        for kept, where in ((1.0, out), (pull, tight)):
            where[k] = c + (r * kept * np.cos(angle))[:, None] * side[k] + (r * kept * flat * np.sin(angle))[:, None] * top[k]
            where[k, :, 2] = np.maximum(where[k, :, 2], 0.012 + 0.004 * np.cos(3 * angle))
    held = [int(np.argmin(np.abs(far - t))) for t in ties]
    return out, tight, held, far, neck


def _settle(body, tube, tight, held, frames):
    """The cloth simulation, in a scene of its own: the tube falls on the body and the ground while
    its ties are drawn tight. Returns the settled points."""
    n, around, _ = tube.shape
    quads = []
    for k in range(n - 1):
        a = k * around + np.arange(around)
        b = k * around + (np.arange(around) + 1) % around
        quads.append(np.stack([a, b, b + around, a + around], axis=1))
    quads = np.concatenate(quads)
    was = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    scene = bpy.data.scenes.new("_kefen")
    if bpy.context.window:
        bpy.context.window.scene = scene
    made = []
    try:
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            rough = _stand_in(scene.collection, body, 0.022)
            mesh = bpy.data.meshes.new("_zemin")
            mesh.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
            floor = bpy.data.objects.new("_zemin", mesh)
            scene.collection.objects.link(floor)
            for o, thick in ((rough, 0.010), (floor, 0.012)):
                o.modifiers.new("Collision", "COLLISION")
                o.collision.thickness_outer = thick
                o.collision.cloth_friction = 12.0
            mesh = bpy.data.meshes.new("_kefen")
            mesh.from_pydata(tube.reshape(-1, 3).tolist(), [], quads.tolist())
            cloth = bpy.data.objects.new("_kefen", mesh)
            scene.collection.objects.link(cloth)
            made += [rough, floor, cloth]
            pin = cloth.vertex_groups.new(name="tut")
            for k in held:
                pin.add(list(range(k * around, (k + 1) * around)), 1.0, "REPLACE")
            cloth.shape_key_add(name="Basis")
            key = cloth.shape_key_add(name="bag")
            key.data.foreach_set("co", tight.astype(np.float32).ravel())
            for frame, value in ((1, 0.0), (14, 1.0)):
                key.value = value
                key.keyframe_insert("value", frame=frame)
            sim = cloth.modifiers.new("Cloth", "CLOTH")
            s = sim.settings
            s.quality, s.mass, s.vertex_group_mass = 8, 0.35, "tut"
            s.tension_stiffness = s.compression_stiffness = 18.0
            s.shear_stiffness, s.bending_stiffness, s.air_damping = 6.0, 0.06, 1.5
            sim.collision_settings.distance_min = 0.006
            sim.collision_settings.collision_quality = 5
            sim.point_cache.frame_start, sim.point_cache.frame_end = 1, frames
            for f in range(1, frames + 1):
                scene.frame_set(f)
            done = bpy.data.meshes.new_from_object(cloth.evaluated_get(scene.view_layers[0].depsgraph))
            co = np.empty(n * around * 3, np.float32)
            done.vertices.foreach_get("co", co)
            bpy.data.meshes.remove(done)
    finally:
        if bpy.context.window:
            bpy.context.window.scene = was
        for o in made:
            data = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(data)
        bpy.data.scenes.remove(scene)
    return co.reshape(n, around, 3).astype(np.float64), quads


def _cling(co, tree, hold, reach=0.22, rounds=5, gap=0.007):
    """Soaked cotton sticks to what is under it: every point drawn towards the body, the less the
    further it hangs, the pull eased along the cloth so that its folds stay whole. hold: how much
    of the way, per ring or per point. Then nothing is left inside the body."""
    n, around, _ = co.shape
    hold = np.broadcast_to(hold if hold.ndim == 2 else hold[:, None], (n, around)).ravel()
    pull = np.zeros_like(co)
    for k, q in enumerate(co.reshape(-1, 3)):
        if hold[k] <= 0.0:
            continue
        near, normal, _, far = tree.find_nearest(Vector(q), reach)
        if near is None:
            continue
        skin = np.array(near) + np.array(normal) * gap
        pull[k // around, k % around] = (skin - q) * hold[k] * (1.0 - (far / reach) ** 3)
    for _ in range(rounds):
        wide = np.concatenate([pull[:, -1:], pull, pull[:, :1]], axis=1)
        pull = 0.5 * pull + 0.25 * (wide[:, 2:] + wide[:, :-2])
        long = np.concatenate([pull[:1], pull, pull[-1:]])
        pull = 0.5 * pull + 0.25 * (long[2:] + long[:-2])
    out = _outside(co + pull, tree, 0.6 * gap)
    out[..., 2] = np.maximum(out[..., 2], np.minimum(co[..., 2], 0.010))
    return out


def _outside(co, tree, gap):
    """Nothing of the cloth is left in the body, or nearer to it than gap."""
    points = co.reshape(-1, 3)
    for k, q in enumerate(points):
        near, normal, _, far = tree.find_nearest(Vector(q), 0.06)
        if near is not None and (q - np.array(near)) @ np.array(normal) < gap:
            points[k] = np.array(near) + np.array(normal) * gap
    return co


def _tuck(skin, normals, co, quads, gap=0.003):
    """The skin under the cloth stays under it: a point of it that stands out between the cloth's
    facets (the nose's tip, a lip, a toe) is drawn back; the cloth keeps the shape."""
    tree = BVHTree.FromPolygons(co.reshape(-1, 3).tolist(), quads.tolist())
    out = skin.copy()
    for k, (v, n) in enumerate(zip(skin, normals, strict=True)):
        at, facing, _, _ = tree.find_nearest(Vector(v), 0.02)
        short = gap - (np.array(at) - v) @ n if at is not None else 0.0
        if short > 0.0 and n @ np.array(facing) > 0.3:  # not the mouth's inside, which faces the other way
            out[k] = v - short * n
    return out


def _face(body, figure):
    """Where the face is, in the body's axes: (the nose's tip, the way to its side, the way the
    crown points, the way it looks)."""
    crown = np.array(CRAWL["head"], np.float64)[[2, 0, 1]] * (1.0, -1.0, 1.0)
    crown /= np.linalg.norm(crown)
    skull = body[figure.part(["head"], 0.9)]
    ahead = skull.mean(axis=0) - figure.at("head")  # the joint lies at the back of the skull's base
    ahead -= (ahead @ crown) * crown
    ahead /= np.linalg.norm(ahead)
    return skull[np.argmax(skull @ ahead)], np.cross(crown, ahead), crown, ahead


def _beside(points, line, radii):
    """How far each point lies outside a limb: line, its joints in order; radii, its thickness there."""
    out = np.full(len(points), 9.0)
    for a, b, ra, rb in zip(line, line[1:], radii, radii[1:], strict=False):
        t = np.clip((points - a) @ (b - a) / ((b - a) @ (b - a)), 0.0, 1.0)
        out = np.minimum(out, np.linalg.norm(points - a - t[:, None] * (b - a), axis=1) - ra - t * (rb - ra))
    return out


def _shrouded(collection, yard, spot, heading, seed, name, tail=0.55, frames=70):
    """The crawler: the shroud, and the body in it, bare where the arms have torn their way out."""
    body, figure = _crawler()
    limbs = {side: [b for b in figure.bones if b.endswith("_" + side) and b[:5] in (
        "upper", "lower", "hand_", "index", "middl", "ring_", "pinky", "thumb")] for side in "rl"}
    # What the shroud is wound round and falls on: the body, its arms drawn back into the shoulders.
    inner = body.copy()
    for side, bones in limbs.items():
        share = figure.weights[:, [figure.bones.index(b) for b in bones]].sum(axis=1)[:, None]
        root = figure.at("upperarm_" + side)
        inner += share * (root + 0.25 * (figure.at("neck_01") - root) - inner)
    hidden = bpy.data.objects.new("_beden", figure.mesh("_beden", inner))
    collection.objects.link(hidden)
    tube, tight, held, far, neck = _tube(inner, figure, tail, seed=seed)
    try:
        co, quads = _settle(hidden, tube, tight, held, frames)
    finally:
        data = hidden.data
        bpy.data.objects.remove(hidden)
        bpy.data.meshes.remove(data)
    tree = BVHTree.FromPolygons(inner.tolist(), figure.quads.tolist())
    co = _cling(co, tree, np.interp(far, (0.0, tail, tail + 0.25, tail + 1.1, neck), (0.30, 0.7, 0.88, 0.90, 0.86)))
    # The face is what it sticks to closest; round the back of the head and the neck its folds stay.
    nose, aside, crown, ahead = _face(body, figure)
    co = _cling(co, tree, 0.92 * smooth_step(-0.08, -0.02, (co - nose) @ ahead) * (far > neck)[:, None], 0.06, 1, 0.006)
    n, around, _ = co.shape
    flat = np.stack(np.meshgrid(np.arange(around) / around * 1.9, far), axis=-1).reshape(-1, 2)
    along = flat[:, 1]
    points = co.reshape(-1, 3)
    # The face: the cloth is sucked into the open mouth and the eyes' hollows, and what the mouth
    # still holds of the lake has soaked through it and run down the chin.
    a, b, before = ((points - nose) @ v for v in (aside, crown, ahead))
    front = smooth_step(-0.09, -0.05, before) * (along > neck)
    mouth = front * np.exp(-((a / 0.022) ** 2 + ((b + 0.045) / 0.016) ** 2))
    eyes = front * np.exp(-(((np.abs(a) - 0.031) / 0.015) ** 2 + ((b - 0.036) / 0.010) ** 2))
    points -= (0.016 * mouth + 0.003 * eyes)[:, None] * ahead
    _outside(co, tree, 0.004)
    under = figure.part(["head", "neck_01", *(f"{b}_{side}" for b in ("calf", "foot", "ball") for side in "rl")], 0.5)
    lying = body.copy()
    lying[under] = _tuck(body[under], _normals(body, figure.quads)[under], co, quads)
    run = np.exp(-((a + 0.03 * (fbm(b * 40, 0 * b, seed + 10, 3) - 0.5)) / 0.013) ** 2) * (b < -0.045)
    run = front * np.maximum(run * smooth_step(-0.17, -0.09, b), np.exp(-((a / 0.036) ** 2 + ((b + 0.05) / 0.03) ** 2)))
    # The arms' way through: the cloth over each shoulder and along each arm is torn open.
    ragged = fbm(flat[:, 0] * 22, flat[:, 1] * 22, seed + 3, 3) - 0.5
    torn = np.zeros(len(points), bool)
    for side in "rl":
        line = [figure.at(f"{b}_{side}") for b in ("upperarm", "lowerarm", "hand", "middle_03")]
        torn |= _beside(points, line, (0.085, 0.055, 0.045, 0.06)) < 0.05 * ragged
    # Its trailing end is frayed, and holes have rotted through.
    ragged = fbm(flat[:, 0] * 9, flat[:, 1] * 9, seed + 4, 4)
    torn |= along < 0.22 * ragged
    torn |= (ragged > 0.74) & (along < tail + 0.4)
    quads = quads[~torn[quads].any(axis=1)]
    c, s = math.cos(heading), math.sin(heading)
    ground = float(yard.at(*spot)[0])

    def world(p):
        """Onto the yard: what lies low follows the silt's own top, what is held high does not."""
        x, y = p[:, 0] * c - p[:, 1] * s + spot[0], p[:, 0] * s + p[:, 1] * c + spot[1]
        i = np.clip(((x - yard.lo[0]) / STEP).astype(np.int64), 0, yard.top.shape[1] - 1)
        j = np.clip(((y - yard.lo[1]) / STEP).astype(np.int64), 0, yard.top.shape[0] - 1)
        rise = np.clip(yard.top[j, i] - ground - 0.012, 0.0, 0.25) * (1.0 - smooth_step(0.05, 0.30, p[:, 2]))
        return np.stack([x, y, p[:, 2] + ground + 0.006 + rise], axis=1)

    # The skin that is seen, bare or through the wet cloth: the head, the shoulders, the chest, the arms, the shins and feet.
    bare = figure.part(["head", "neck_01", "spine_03", "clavicle_r", "clavicle_l", *limbs["r"], *limbs["l"],
                        *(f"{b}_{side}" for b in ("calf", "foot", "ball") for side in "rl")], 0.5)
    shown = figure.quads[bare[figure.quads].all(axis=1)]
    seen = BVHTree.FromPolygons(body.tolist(), shown.tolist())
    lies = np.array([seen.find_nearest(Vector(q), 0.05)[3] or 9.0 for q in points])
    up = points[:, 2]
    mud = np.clip(1.0 - (up - 0.10 * fbm(flat[:, 0] * 5, flat[:, 1] * 5, seed + 5, 3)) / 0.075, 0.0, 1.0)
    mud = np.maximum(mud, 0.55 * smooth_step(0.5, 0.7, fbm(flat[:, 0] * 3.2, flat[:, 1] * 3.2, seed + 6, 4)))
    drawn = np.clip(1.0 - (up - 0.02) / (0.10 + 0.40 * fbm(flat[:, 0] * 2.6, flat[:, 1] * 2.6, seed + 8, 4)), 0.0, 1.0)
    mud, drawn = np.maximum(mud, np.maximum(0.95 * mouth, 0.4 * eyes)), np.maximum(drawn, np.maximum(0.9 * run, 0.6 * eyes))
    wet = np.clip(0.45 + 1.4 * (fbm(flat[:, 0] * 2.1, flat[:, 1] * 2.1, seed + 7, 3) - 0.4) + 0.6 * mud + 0.4 * drawn, 0.0, 1.0)
    on = 0.77 * np.maximum(1.0 - smooth_step(0.006, 0.022, lies), smooth_step(neck - 0.03, neck + 0.03, along))
    on = np.maximum(on, front)  # over the face it is thinnest: drawn tight
    used, index = np.unique(quads, return_inverse=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(world(points[used]).tolist(), [], index.reshape(-1, 4).tolist())
    seam = flat[quads].copy()  # the last column runs on past 1.9 m instead of back to 0
    wrap = np.ptp(seam[:, :, 0], axis=1) > 1.0
    seam[wrap, :, 0] = np.where(seam[wrap, :, 0] < 0.9, seam[wrap, :, 0] + 1.9, seam[wrap, :, 0])
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", seam.astype(np.float32).ravel())
    for key, values in (("camur", mud), ("islak", wet), ("emme", drawn), ("ten", on)):
        mesh.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", values[used].astype(np.float32))
    mesh.shade_smooth()
    mesh.materials.append(shroud_material())
    shroud = bpy.data.objects.new(name, mesh)
    shroud["claude_scene"] = TAG
    collection.objects.link(shroud)
    finer = shroud.modifiers.new("Subdivision", "SUBSURF")
    finer.levels, finer.render_levels = 1, 2
    thick = shroud.modifiers.new("Kalinlik", "SOLIDIFY")
    thick.thickness, thick.offset = 0.0016, 0.0
    skin = figure.mesh(name + "_kol", world(lying), bare)
    kept = np.unique(shown)  # as figure.mesh numbers them
    low = body[kept, 2] - 0.03 * fbm(body[kept, 0] * 9, body[kept, 1] * 9, seed + 9, 3)
    for key, values in (("camur", 1.0 - smooth_step(0.02, 0.14, low)), ("morluk", 0.6 * (1.0 - smooth_step(0.02, 0.15, low)))):
        skin.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", values.astype(np.float32))
    skin.materials.append(drowned_skin())
    limb = bpy.data.objects.new(name + "_kol", skin)
    limb["claude_scene"] = TAG
    collection.objects.link(limb)
    smooth = limb.modifiers.new("Subdivision", "SUBSURF")
    smooth.levels, smooth.render_levels = 1, 2
    return [shroud, limb]


def build(parent_collection=None, seed=1, targets=(), door=(13.0, -3.1), visitor=(-8.4, -9.0),
          crawler=((-2.6, -13.5), (-3.2, -10.9), (-3.3, -9.15)), crawl_to=(-3.45, -7.5), stones=STONES,
          area=((-8.6, -15.4), (10.9, -0.75)), name="Mezarlik"):
    """targets: the yard's floor and the roofs of the stable, the straw store and the tandır.
    door: where every stone is going (plan); visitor: where the one that has turned looks.
    crawler: the way the shrouded one came, ending under the belly; crawl_to: where it is heading;
    stones: as STONES. Returns [silt, shroud, arm, stones...]."""
    if not targets:
        raise ValueError("targets: the yard's floor and the stable roofs are needed")
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    yard = Yard(targets, *area, seed)
    yard.lay()
    data = _stones()
    ways = [_curve((s[1], *(s[2] if isinstance(s[2][0], tuple) else (s[2],)), s[3])) for s in stones]
    crawl = _curve(crawler)
    yard.plough(crawl, 0.24, seed + 900, deep=0.8, end=False, scoops=True)
    for k, (way, stone) in enumerate(zip(ways, stones, strict=True)):
        foot = data[stone[0] + "_v"]
        wide = 0.5 * float(np.ptp(foot[foot[:, 2] < 0.2][:, 0])) + 0.04
        yard.plough(way, wide, seed + 100 * k)
    silt = yard.mesh(name + "_balcik", collection)
    made = []
    for k, (way, (kind, _, _, spot, lean, aside, back)) in enumerate(zip(ways, stones, strict=True)):
        to = visitor if back else door
        heading = math.atan2(to[1] - spot[1], to[0] - spot[0]) + rng.uniform(-0.08, 0.08)
        base, _ = yard.at(*spot)
        made.append(_stone(collection, f"{name}_{k}_{kind}", kind, (*spot, float(base)), heading, lean, aside, seed + 10 * k))
    spot = crawl[-1]
    heading = math.atan2(crawl_to[1] - spot[1], crawl_to[0] - spot[0])
    return [silt, *_shrouded(collection, yard, spot, heading, seed, name + "_kefen"), *made]
