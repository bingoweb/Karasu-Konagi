"""E27, frame 5: Zehra on her mattress (docs/HIKAYE.md E27, docs/KORKU-KARELER.md Kare 5.3).

She lies on her left side, her back to the room and her face to the wall, her hair over it. Half a
century of water has turned her skin to wax and lime. Under the ribs of her right side, the one that
is up, the nightgown is torn and the side is open and empty: the liver lies on the floor, at the end
of the trail that starts at this bed (cigerin_yolu.py). The birth's blood has dried in the sheet.

The body is figur.py's anatomy; the sheet, the nightgown and the quilt are cloth simulations over it;
every surface is a scan (cotton, striped cotton, blood, flesh, lime, mud: docs/FAB-KONAK.md) or a
photograph (skin, hair). Nothing sexual: the quilt covers the hips and the gown the breast.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import replaces, seeded

from sahne.cigerin_yolu import _flies
from sahne.figur import SKIN, Figure
from sahne.kursu import (
    CLOTH,
    DUST,
    LINING,
    _math,
    _mix,
    _nodes,
    _ramp,
    _scans,
    _stand_in,
    _tone,
)
from sahne.ortak import blur, fbm, smooth_step
from sahne.sac import STEP as HAIR_STEP
from sahne.sac import Strips, _ease, _lock, _resample
from sahne.sac import material as hair_material
from sahne.tarama import DRIP, DROPS, MEAT, RUN, SMEAR, SPRAY, Canvas, flesh_material

TAG = "K5_zehra"
LIME = "white_rough_plaster"
# On her left side, curled: where each limb points (figur.py's axes: x her left, -y her front, z her head).
POSE = {"pelvis": (0, 0.12, 1), "spine_01": (0.02, 0.0, 1), "spine_02": (0.06, -0.16, 1), "spine_03": (0.06, -0.34, 1),
        "neck_01": (0.10, -0.48, 1), "head": (0.06, -0.42, 1),
        "thigh_l": (0.04, -0.86, -0.50), "calf_l": (0.0, 0.42, -0.90), "foot_l": (0.10, -0.35, -0.93),
        "thigh_r": (0.16, -0.74, -0.66), "calf_r": (0.10, 0.50, -0.86), "foot_r": (0.16, -0.25, -0.95),
        "clavicle_l": (0.8, -0.5, 0.2), "upperarm_l": (0.22, -0.96, 0.10), "lowerarm_l": (-0.05, -0.45, 0.89),
        "hand_l": (-0.1, 0.1, 1),
        "clavicle_r": (-0.80, -0.58, 0.16), "upperarm_r": (0.09, -0.31, 0.95), "lowerarm_r": (0.78, 0.29, 0.55),
        "hand_r": (0.97, 0.28, 0.10)}
WOUND = (0.20, 0.50)  # where her side is open: along the body from the hip joint, and how far towards her back
LONG, WIDE = 0.116, 0.058  # half its length (along the ribs) and half its width, metres


# --- Small tools -----------------------------------------------------------------------------

def _object(name, collection, co, quads, uv=None, attributes=None, material=None):
    """A mesh object; uv: per corner, or per vertex."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(co).tolist(), [], np.asarray(quads).tolist())
    if uv is not None:
        uv = uv if uv.ndim == 3 else uv[quads]
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    for key, values in (attributes or {}).items():
        mesh.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", np.ascontiguousarray(values, np.float32))
    mesh.shade_smooth()
    if material:
        mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = TAG
    collection.objects.link(obj)
    return obj


def _dense(co, quads, uv, layers, levels=2):
    """The mesh subdivided. Returns (vertices, quads, corner uvs, the per-vertex layers)."""
    obj = _object("_sik", bpy.context.scene.collection, co, quads, uv, {f"_{k}": v for k, v in enumerate(layers)})
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = levels
    made = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = obj.data
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(old)

    def read(owner, key, shape, kind=np.float32):
        out = np.empty(int(np.prod(shape)), kind)
        owner.foreach_get(key, out)
        return out.reshape(shape)

    n, m = len(made.vertices), len(made.polygons)
    out = (read(made.vertices, "co", (n, 3)).astype(np.float64), read(made.loops, "vertex_index", (m, 4), np.int32),
           read(made.uv_layers[0].data, "uv", (m, 4, 2)),
           [read(made.attributes[f"_{k}"].data, "value", (n,)) for k in range(len(layers))])
    bpy.data.meshes.remove(made)
    return out


def _normals(co, quads):
    a = np.cross(co[quads[:, 2]] - co[quads[:, 0]], co[quads[:, 3]] - co[quads[:, 1]])
    out = np.zeros_like(co)
    for k in range(4):
        np.add.at(out, quads[:, k], a)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def _grid(lo, hi, cell):
    nx, ny = (max(2, round((b - a) / cell) + 1) for a, b in zip(lo, hi, strict=True))
    x, y = np.meshgrid(np.linspace(lo[0], hi[0], nx), np.linspace(lo[1], hi[1], ny))
    ids = np.arange(nx * ny).reshape(ny, nx)
    return x, y, np.stack([ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]], axis=-1).reshape(-1, 4)


def _fall(co, quads, colliders, frames, mass=0.3, stiff=15.0, bend=0.05, shrink=0.0, pins=None):
    """Cloth falling over the colliders, (vertices, quads) each, in a scene of its own; pins: the vertices that stay."""
    was = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    scene = bpy.data.scenes.new("_dusus")
    if bpy.context.window:
        bpy.context.window.scene = scene
    made = []
    try:
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            for k, (v, q) in enumerate(colliders):
                mesh = bpy.data.meshes.new(f"_alt{k}")
                mesh.from_pydata(np.asarray(v).tolist(), [], np.asarray(q).tolist())
                under = bpy.data.objects.new(f"_alt{k}", mesh)
                scene.collection.objects.link(under)
                under.modifiers.new("Collision", "COLLISION")
                under.collision.thickness_outer = 0.006
                under.collision.cloth_friction = 15.0
                made.append(under)
            mesh = bpy.data.meshes.new("_kumas")
            mesh.from_pydata(co.tolist(), [], quads.tolist())
            cloth = bpy.data.objects.new("_kumas", mesh)
            scene.collection.objects.link(cloth)
            made.append(cloth)
            sim = cloth.modifiers.new("Cloth", "CLOTH")
            s = sim.settings
            s.quality, s.mass = 8, mass
            s.tension_stiffness = s.compression_stiffness = stiff
            s.shear_stiffness, s.bending_stiffness, s.air_damping = stiff / 3, bend, 1.5
            s.shrink_min = shrink
            if pins is not None:
                cloth.vertex_groups.new(name="igne").add(np.flatnonzero(pins).tolist(), 1.0, "REPLACE")
                s.vertex_group_mass = "igne"
            sim.collision_settings.distance_min = 0.005
            sim.collision_settings.collision_quality = 5
            sim.point_cache.frame_start, sim.point_cache.frame_end = 1, frames
            for f in range(1, frames + 1):
                scene.frame_set(f)
            done = bpy.data.meshes.new_from_object(cloth.evaluated_get(scene.view_layers[0].depsgraph))
            out = np.empty(len(co) * 3, np.float32)
            done.vertices.foreach_get("co", out)
            bpy.data.meshes.remove(done)
    finally:
        if bpy.context.window:
            bpy.context.window.scene = was
        for o in made:
            data = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(data)
        bpy.data.scenes.remove(scene)
    return out.reshape(-1, 3).astype(np.float64)


def _even(co, quads):
    """The closed, even skin of a body, for cloth to fall on."""
    scene = bpy.context.scene.collection
    body = _object("_dolgu", scene, co, quads)
    rough = _stand_in(scene, body, 0.016)
    v = np.array([p.co[:] for p in rough.data.vertices])
    q = [tuple(p.vertices) for p in rough.data.polygons]
    for o in (rough, body):
        data = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(data)
    return v, q


# --- Materials -------------------------------------------------------------------------------

def _blooded(make, colour, rough, images, vector, dull=0.38):
    """A Canvas's dried blood over a surface: (colour, roughness)."""
    paint = [make("TexImage", {"Vector": vector}, image=image, extension="CLIP").outputs["Color"] for image in images]
    split = make("SeparateColor", {"Color": paint[1]}).outputs
    soaked = _mix(make, _math(make, "MULTIPLY", split["Blue"], 0.8), colour, _tone(make, colour, (0.34, 0.13, 0.085)))
    wet = _math(make, "MULTIPLY", _ramp(make, split["Red"], 0.10, 0.75), 0.94)
    weave = make("RGBToBW", {"Color": colour}).outputs["Val"]  # the weave shows through it
    through = make("CombineColor", {k: _ramp(make, weave, 0.02, 0.35, 0.6, 1.8) for k in ("Red", "Green", "Blue")})
    thick = make("Mix", {"Factor": 1.0, "A": paint[0], "B": through.outputs["Color"]}, data_type="RGBA",
                 blend_type="MULTIPLY").outputs["Result"]
    return _mix(make, wet, soaked, thick), _mix(make, wet, rough, _math(make, "MULTIPLY_ADD", split["Green"], 0.35, dull))


def _boxed(nt):
    """The scans read through object space are laid from three sides: on a steep side they do not smear."""
    for node in nt.nodes:
        if node.type == "TEX_IMAGE" and any(link.from_node.type == "VECT_MATH" for link in node.inputs["Vector"].links):
            node.projection, node.projection_blend = "BOX", 0.35


def cloth_material(name, scan, tile, tint, images, soaked=False):
    """Old soaked cloth: the scan (UVMap in metres), stained by water (islak) and dust, with the
    Canvas's blood read through the map kan (0..1 over the canvas). soaked: the blood went into the
    cloth and dried there: its pattern and weave show through, nothing of it shines."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]

    def laid(size):
        return make("VectorMath", {0: uv, 1: (1 / size, 1 / size, 1.0)}, operation="MULTIPLY").outputs[0]

    weave, dust = _scans(nt, make, scan, laid(tile)), _scans(nt, make, DUST, laid(0.9))
    old = _tone(make, make("HueSaturation", {"Saturation": 0.8, "Color": weave[0]}).outputs["Color"], tint)
    spots = _ramp(make, make("RGBToBW", {"Color": dust[0]}).outputs["Val"], 0.05, 0.30, 0.0, 0.5)
    old = _mix(make, spots, old, _tone(make, old, (0.62, 0.50, 0.34)))
    damp = _ramp(make, make("Attribute", attribute_name="islak").outputs["Fac"], 0.0, 1.0, 0.0, 0.95)
    old = _mix(make, damp, old, _tone(make, old, (0.50, 0.42, 0.32)))
    rough = _mix(make, damp, weave[1], (0.5, 0.5, 0.5, 1.0))
    over = make("UVMap", uv_map="kan").outputs["UV"]
    if soaked:
        blood = make("TexImage", {"Vector": over}, image=images[1], extension="CLIP").outputs["Color"]
        split = make("SeparateColor", {"Color": blood}).outputs
        worn = _ramp(make, make("RGBToBW", {"Color": dust[0]}).outputs["Val"], 0.04, 0.28, 1.0, 0.91)
        core = _math(make, "MULTIPLY", _ramp(make, split["Red"], 0.045, 0.76), worn)
        rim = _ramp(make, _math(make, "MULTIPLY", split["Red"], _math(make, "SUBTRACT", 1.0, split["Red"])), 0.05, 0.22)
        pigment = make("TexImage", {"Vector": over}, image=images[0], extension="CLIP").outputs["Color"]
        # In layers: a crimson-maroon soak that deepens to near black where it is thickest,
        # a darker tide line at its drying front, a thin pink serum beyond it.
        deep = _ramp(make, split["Red"], 0.30, 0.90)
        maroon = _mix(make, 0.16, _tone(make, old, (0.20, 0.028, 0.036)), _tone(make, pigment, (0.31, 0.15, 0.32)))
        dark = _mix(make, deep, maroon, _tone(make, old, (0.040, 0.006, 0.014)))
        dried = _mix(make, rim, dark, _tone(make, old, (0.11, 0.022, 0.026)))
        halo = _mix(make, split["Blue"], old, _tone(make, old, (0.50, 0.20, 0.20)))
        colour = _mix(make, core, halo, dried)
        rough = _mix(make, core, rough, (0.93, 0.93, 0.93, 1.0))
        # Still damp where it is deepest: only a little less matte, never a gloss.
        rough = _mix(make, _ramp(make, split["Red"], 0.85, 1.0, 0.0, 0.5), rough, (0.70, 0.70, 0.70, 1.0))
    else:
        colour, rough = _blooded(make, old, rough, images, over, 0.58)
    bend = make("NormalMap", {"Color": weave[2], "Strength": 1.0}, uv_map="UVMap")
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Normal": bend.outputs["Normal"],
                                   "Specular IOR Level": 0.22})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.35, 0.30, 0.24, 1.0)
    return mat


def wax_skin(images):
    """Skin the water turned to wax and lime: the photographed skin drained of its blood, purple where
    it settled (morluk), under a crust of lime (a scan) where kirec says it stayed."""
    mat = bpy.data.materials.get("Sahne_Mum_Deri") or bpy.data.materials.new("Sahne_Mum_Deri")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    photo = make("TexImage", {"Vector": uv}, image=bpy.data.images.load(str(SKIN), check_existing=True)).outputs["Color"]
    skin = make("HueSaturation", {"Saturation": 0.13, "Value": 0.76, "Color": photo}).outputs["Color"]
    skin = _tone(make, skin, (0.57, 0.63, 0.55))
    for name, most, stain in (("morluk", 0.91, (0.45, 0.18, 0.38)), ("kararma", 0.88, (0.27, 0.16, 0.18))):
        amount = _ramp(make, make("Attribute", attribute_name=name).outputs["Fac"], 0.0, 1.0, 0.0, most)
        skin = _mix(make, amount, skin, _tone(make, skin, stain))
    at = make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (3.2, 3.2, 3.2)}, operation="MULTIPLY").outputs[0]
    lime = _scans(nt, make, LIME, at)
    crust = _scans(nt, make, DUST, at, ("BaseColor",))[0]
    _boxed(nt)
    light = make("RGBToBW", {"Color": lime[0]}).outputs["Val"]
    much = make("Attribute", attribute_name="kirec").outputs["Fac"]
    shell = _ramp(make, _math(make, "ADD", much, _math(make, "MULTIPLY", light, 0.5)), 0.52, 0.76, 0.0, 0.92)
    colour = _mix(make, shell, skin, _tone(make, lime[0], (0.23, 0.26, 0.24)))
    colour = _mix(make, _ramp(make, make("Attribute", attribute_name="morluk").outputs["Fac"], 0.24, 0.87),
                  colour, _tone(make, colour, (0.65, 0.37, 0.54)))
    rough = _ramp(make, shell, 0.0, 1.0, 0.79, 0.96)
    over = make("UVMap", uv_map="kan").outputs["UV"]
    colour, rough = _blooded(make, colour, rough, images, over, 0.56)
    # Flakes in the old runs catch light differently from the wax beside them.
    mask = make("TexImage", {"Vector": over}, image=images[1], extension="CLIP").outputs["Color"]
    stain = make("SeparateColor", {"Color": mask}).outputs["Red"]
    fleck = _ramp(make, make("RGBToBW", {"Color": crust}).outputs["Val"], 0.05, 0.26)
    crusted = _math(make, "MULTIPLY", stain, fleck)
    colour = _mix(make, crusted, colour, _tone(make, colour, (0.65, 0.26, 0.17)))
    high = _math(make, "ADD", _math(make, "MULTIPLY", make("RGBToBW", {"Color": photo}).outputs["Val"], 0.5),
                 _math(make, "MULTIPLY", shell, _math(make, "ADD", light, 0.4)))
    high = _math(make, "MULTIPLY_ADD", crusted, 0.65, high)
    tips = make("Attribute", attribute_name="burusuk").outputs["Fac"]
    grain = make("Bump", {"Strength": 0.54, "Distance": 0.0014, "Height": high})
    grain = make("Bump", {"Strength": 0.78, "Distance": 0.0011, "Height": tips, "Normal": grain.outputs["Normal"]})
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Normal": grain.outputs["Normal"],
                                   "Subsurface Weight": 0.05, "Subsurface Radius": (0.9, 0.6, 0.4),
                                   "Subsurface Scale": 0.003, "Specular IOR Level": 0.085})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.55, 0.52, 0.42, 1.0)
    return mat


def bone_material():
    """Wet membrane clinging to the ribs where they enter the wound."""
    mat = bpy.data.materials.get("Sahne_Kaburga") or bpy.data.materials.new("Sahne_Kaburga")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    at = make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (9.0, 9.0, 9.0)}, operation="MULTIPLY").outputs[0]
    lime = _scans(nt, make, LIME, at)
    stain = _ramp(make, make("RGBToBW", {"Color": _scans(nt, make, DUST, at, ("BaseColor",))[0]}).outputs["Val"], 0.02, 0.45)
    _boxed(nt)
    bare = make("Attribute", attribute_name="uc").outputs["Fac"]
    exposed = _math(make, "MULTIPLY", bare, _ramp(make, stain, 0.08, 0.65, 0.62, 1.0))
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    scaled = make("VectorMath", {0: uv, 1: (2.0, 4.0, 1.0)}, operation="MULTIPLY").outputs[0]
    patch = make("VectorMath", {0: scaled, 1: (0.48, 0.41, 0.0)}, operation="ADD").outputs[0]
    sinew, _, normal = _scans(nt, make, MEAT, patch)
    colour = _mix(make, exposed, _tone(make, sinew, (0.25, 0.038, 0.11)), _tone(make, lime[0], (0.39, 0.29, 0.22)))
    bend = make("NormalMap", {"Color": normal, "Strength": 0.62}, uv_map="UVMap")
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": _ramp(make, stain, 0.1, 0.85, 0.42, 0.63), "Specular IOR Level": 0.21,
                                   "Normal": bend.outputs["Normal"]})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.5, 0.4, 0.25, 1.0)
    return mat


# --- The body --------------------------------------------------------------------------------

def _lying():
    """The posed body on its left side: x towards the head (0 at the hip joint), y to her back, z up."""
    figure = Figure("kadin")
    turns = {}
    figure.pose(POSE)
    for side, curls in (("l", (0.35, 0.6, 0.4)), ("r", (0.19, 0.42, 0.24))):  # the hands half closed
        knuckles = figure.at(f"index_01_{side}") - figure.at(f"pinky_01_{side}")
        for k, finger in enumerate(("index", "middle", "ring", "pinky")):
            for joint, curl in zip(("01", "02", "03"), curls, strict=True):
                turns[f"{finger}_{joint}_{side}"] = (knuckles, (curl if side == "r" else -curl) * (0.8, 1.0, 1.1, 1.25)[k])
    p = figure.pose(POSE, turns)
    body = np.stack([p[:, 2], p[:, 1], -p[:, 0]], axis=1)
    supported = figure.part(["pelvis", "spine_01", "thigh_l", "thigh_r"])
    body[:, 2] -= np.percentile(body[supported, 2], 0.3)
    return body, figure


def _open(co, quads, seed):
    """Opens her right side under the ribs. Returns (vertices, share of the way into the wound,
    frame: its middle, the ways along and across it, outwards)."""
    normal = _normals(co, quads)
    out = np.array((0.0, math.sin(WOUND[1]), math.cos(WOUND[1])))
    near = np.flatnonzero(np.abs(co[:, 0] - WOUND[0]) < 0.012)
    middle = co[near[np.argmax(co[near] @ out)]].copy()
    along = np.array((-0.35, 0.80, -0.35))  # a rib runs from the back down and forward
    along -= out * (along @ out)
    along /= np.linalg.norm(along)
    across = np.cross(out, along)
    off = co - middle
    a, b, deep = off @ along, off @ across, off @ out
    rag = fbm(a / 0.022, b / 0.022, seed, 4) - 0.5
    r = np.hypot(a / LONG, (b + 0.014 * np.sin(43 * a)) / np.clip(WIDE - 0.14 * a, 0.04, 0.08)) + 0.92 * rag
    facing = smooth_step(0.1, 0.5, normal @ out) * (np.abs(deep) < 0.10)
    inside = (1.0 - smooth_step(0.57, 1.12, r)) * facing
    lumps = fbm(a / 0.018, b / 0.018, seed + 1, 4)
    lip = np.exp(-((r - 1.12) / 0.16) ** 2) * facing  # the edge swollen and turned out
    floor = 0.064 + 0.045 * (lumps - 0.5)
    # A shallow pocket of liquid lies level across the low side of the hollow.
    basin = smooth_step(0.81, 0.46, r) * facing
    floor += basin * (0.031 * (0.5 - lumps) + deep + b * across[2] / out[2] + a * along[2] / out[2] + 0.061 - floor)
    co = co - out * (inside * floor)[:, None] + normal * (lip * (0.002 + 0.017 * lumps))[:, None]
    co = co + (np.sign(b) * lip * (0.003 + 0.012 * rag))[:, None] * across
    return co, inside, (middle, along, across, out)


def _ribs(collection, frame, name):
    """Unequal arcs, some broken before they cross the hollow."""
    middle, along, across, out = frame
    made = []
    up = across if across[0] > 0 else -across  # towards the head
    membrane = bone_material()
    for k, (off, sink, first, last) in enumerate((
            (-0.039, 0.027, -0.95, -0.11), (-0.021, 0.020, -0.94, 0.86),
            (0.010, 0.015, 0.97, -0.26), (0.037, 0.028, -0.91, 0.03))):
        t = np.linspace(first, last, 40)
        bow = 0.05 * (t - 0.05 * (k - 1)) ** 2 + 0.002 * np.sin(8 * t + 3 * k)
        bow += 0.059 * smooth_step(0.62, 0.94, np.abs(t))
        way = middle + along * (t * 0.095)[:, None] - out * (sink + bow)[:, None]
        way = way + up * (off + 0.015 * t * t + (0.018, 0.003, -0.017, 0.009)[k] * t)[:, None]
        angle = np.linspace(0.0, math.tau, 14, endpoint=False)
        rough = 1.0 + 0.5 * (fbm(t[:, None] / 0.12, np.cos(angle)[None, :] * 1.5 + k, 5 + k, 3) - 0.5)
        end = smooth_step(0.0, 0.019, 0.019 - np.abs(last - t) * 0.095)[:, None]
        rough *= (0.72, 0.84, 0.97, 0.78)[k] - 0.38 * end
        bare = smooth_step(0.69, 0.18, np.abs(t[:, None] + 0.14 * np.cos(angle + k))) * (0.68 + 0.38 * rough)
        ring = way[:, None] + up * (np.cos(angle)[None, :] * 0.0058 * rough)[..., None] + out * (
            np.sin(angle)[None, :] * 0.0018 * rough)[..., None]
        ring += along * (end * 0.008 * np.sin(5 * angle + k))[..., None]
        ids = np.arange(40 * 14).reshape(40, 14)
        quads = np.stack([ids[:-1], np.roll(ids, -1, 1)[:-1], np.roll(ids, -1, 1)[1:], ids[1:]], axis=-1).reshape(-1, 4)
        caps = np.array([[r[0], r[j], r[j+1], r[j+2]] for r in (ids[0, ::-1], ids[-1]) for j in range(1, 12, 2)])
        if first < last:
            quads, caps = quads[:, ::-1], caps[:, ::-1]
        uv = np.stack(np.broadcast_arrays(t[:, None] * 0.095, angle * 0.005), axis=-1)
        made.append(_object(f"{name}_kaburga{k}", collection, ring.reshape(-1, 3), np.vstack((quads, caps)),
                            uv.reshape(-1, 2), {"uc": np.clip(bare + end * 0.4, 0, 1).ravel()}, membrane))
    return made


# --- What she lies on ------------------------------------------------------------------------

def _pressed(top, x, y, body, cell, soft):
    """A soft top pressed down by the body: no higher than its underside, dented round it."""
    ny, nx = top.shape
    i = np.round((body[:, 0] - x[0, 0]) / cell).astype(int)
    j = np.round((body[:, 1] - y[0, 0]) / cell).astype(int)
    ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
    low = np.full(top.shape, 9.0)
    np.minimum.at(low, (j[ok], i[ok]), body[ok, 2])
    for _ in range(2):  # the vertices stand further apart than the cells
        pad = np.pad(low, 1, constant_values=9.0)
        low = np.minimum.reduce([pad[1 + a:ny + 1 + a, 1 + b:nx + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    dent = np.maximum(top - low, 0.0)
    wide = blur(dent.astype(np.float32), soft / cell)
    return np.minimum(top - 0.9 * wide, low)


def _mattress(lo, hi, high, body, seed, cell=0.0125):
    """The wool mattress as a height field: lumpy, rounded, dented by the body."""
    x, y, quads = _grid(lo, hi, cell)
    edge = np.minimum.reduce([x - lo[0], hi[0] - x, y - lo[1], hi[1] - y])
    corner = np.clip(edge / 0.14, 0.0, 1.0)
    top = high * np.sqrt(np.maximum(1.0 - (1.0 - corner) ** 2, 0.0)) + corner * 0.035 * (fbm(x / 0.3, y / 0.3, seed, 3) - 0.5)
    top = np.maximum(_pressed(top, x, y, body, cell, 0.10), 0.002)
    return np.stack([x, y, top], axis=-1).reshape(-1, 3), quads


def _pillow(middle, size, turn, head, seed):
    """A wool pillow, dented by the head."""
    n, m = 60, 44
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    edge = np.clip(1.0 - np.maximum(np.abs(u), np.abs(v)) ** 2.6, 0.0, 1.0) ** 0.5
    edge = edge * (1.0 - 0.25 * (np.abs(u * v)) ** 2)
    c, s = math.cos(turn), math.sin(turn)
    a, b = u * size[0] / 2 * (1 - 0.07 * v * v), v * size[1] / 2 * (1 - 0.07 * u * u)
    x, y = middle[0] + a * c - b * s, middle[1] + a * s + b * c
    wave = fbm(x / 0.07, y / 0.07, seed, 3) - 0.5
    top = middle[2] + size[2] * edge * (1.0 + 0.10 * wave)
    tree = BVHTree.FromPolygons(head[0].tolist(), head[1].tolist())
    low = np.full(top.shape, 9.0)
    for j in range(m):
        for i in range(n):
            hit = tree.ray_cast(Vector((x[j, i], y[j, i], middle[2] - 0.4)), Vector((0, 0, 1)), 1.2)[0]
            if hit is not None:
                low[j, i] = hit.z - 0.003
    dent = np.maximum(top - low, 0.0)
    top = np.minimum(top - 0.8 * blur(dent.astype(np.float32), 4), low)
    top = np.maximum(top, middle[2] + 0.004)
    bottom = np.full(top.shape, middle[2] - 0.01)
    ids = np.arange(n * m).reshape(m, n)
    q = np.stack([ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]], axis=-1).reshape(-1, 4)
    ring = np.concatenate([ids[0, :], ids[1:, -1], ids[-1, -2::-1], ids[-2:0:-1, 0]])
    after = np.roll(ring, -1)
    co = np.concatenate([np.stack([x, y, top], -1).reshape(-1, 3), np.stack([x, y, bottom], -1).reshape(-1, 3)])
    quads = np.concatenate([q, q[:, ::-1] + n * m, np.stack([ring + n * m, after + n * m, after, ring], axis=1)])
    flat = np.stack([a, b], axis=-1).reshape(-1, 2)
    return co, quads, np.concatenate([flat, flat + 0.4])


# --- Hair ------------------------------------------------------------------------------------

def _hair(collection, co, quads, head, beds, seed, name, edge, locks=640):
    """Her long hair: from the scalp round the skull, over the face and the pillow, and down over the
    mattress's edge to the room. head: which vertices are the head; beds: (vertices, quads) it lies on."""
    rng = np.random.default_rng(seed)
    normal = _normals(co, quads)
    skull = BVHTree.FromPolygons(co.tolist(), quads[head[quads].all(axis=1)].tolist())
    lies = [BVHTree.FromPolygons(np.asarray(v).tolist(), [tuple(f) for f in q]) for v, q in beds]
    points, middle = co[head], co[head].mean(axis=0)
    size = np.ptp(points, axis=0).max() / 2
    # The scalp: not the face (her front is -y, the crown towards +x) and not the neck.
    off = (co - middle) / size
    scalp = np.flatnonzero(head & (off[:, 1] * 0.75 + off[:, 0] * 0.85 > 0.10) & (normal[:, 2] > -0.75))
    roots = co[rng.choice(scalp, locks)]

    def under(p):
        best = -9.0
        for tree in lies:
            hit = tree.ray_cast(Vector((p[0], p[1], p[2] + 0.02)), Vector((0, 0, -1)), 3.0)[0]
            if hit is not None and hit.z > best:
                best = hit.z
        return best

    strips = Strips()
    guides = {}
    for k, root in enumerate(roots):
        rel = (root - middle) / size
        over = rel[2] > 0.05 and rng.random() < 0.56  # from the side that is up some fall over the face
        # Wet hair gathers into a few shared trails instead of spreading in a fan.
        drift = (-0.47, -0.36, -0.31, 0.06, 0.12, 0.26)[k % 6]
        goal = np.array((0.12 if over else drift, -1.0 if over else 1.0))
        goal[0] += rng.normal(0, 0.026) - 0.65 * rel[0]
        goal = goal / np.linalg.norm(goal)
        length = rng.uniform(0.32, 0.49) if over else rng.uniform(0.36, 0.68)
        if not over and k % 5 < 4:
            goal = np.array((1.0, (0.21, 0.46, 0.63, 0.69)[k % 5] + rng.normal(0, 0.053)))
            goal /= np.linalg.norm(goal)
            length = rng.uniform(0.58, 0.87)
        here, way = root.copy(), np.array((*goal * 0.8, -0.2))
        path, gone = [root.copy()], 0.0
        sway = (k % 6) * 4 + rng.normal(0, 0.055)
        while gone < length:
            turn = (float(fbm(np.array([gone * 6 + sway]), np.array([(k % 6) * 0.21]), seed, 2)[0]) - 0.5) * 2.2
            c, s = math.cos(turn), math.sin(turn)
            aim = np.array((goal[0] * c - goal[1] * s, goal[0] * s + goal[1] * c))
            way = 0.72 * way + 0.28 * np.array((*aim * 0.55, -1.15))
            way /= np.linalg.norm(way)
            new = here + way * 0.012
            if here[0] > edge + 0.026:
                new = here + (0.0007 * math.sin(19 * gone + sway), 0.0011 * math.sin(14 * gone + sway), -0.012)
            near, face, _, far = skull.find_nearest(Vector(new), 0.10)
            if near is not None:  # it lies on the skull, not in it
                height = (Vector(new) - near).dot(face)
                if height < 0.002:
                    new = np.array(near + face * (0.002 + 0.0015 * rng.random()))
            low = under(new) + 0.0014
            new[2] = max(new[2], low)
            step = new - here
            far = np.linalg.norm(step)
            way = step / max(far, 1e-6)
            gone += max(far, 0.004)
            here = new
            path.append(here.copy())
        path = _ease(_resample(path, HAIR_STEP), 2)
        # Bundles converge after leaving the scalp and keep the first lock's contact path.
        group = (over, k % 5, k % 3 if k % 5 == 4 else 0)
        guide = guides.setdefault(group, path.copy())
        if not over:
            t = np.linspace(0, 1, len(path))
            shared = np.column_stack([np.interp(t, np.linspace(0, 1, len(guide)), axis) for axis in guide.T])
            strength = rng.uniform(0.91, 0.99) if k % 5 < 4 else (0.42 if k % 13 == 0 else 0.82)
            path += smooth_step(0.04, 0.40, t)[:, None] * (shared - path) * strength
            # Interpolation cuts across the convex pillow. Settle the bundle back onto it.
            for point in path[1:]:
                probe = point.copy()
                probe[2] += 0.048
                point[2] = max(point[2], under(probe) + 0.0018)
        _lock(strips, path, rng.uniform(0.0015, 0.0048), rng.uniform(0.00032, 0.0011), 6, rng, seed + k, spread=0.13)
    mesh = strips.mesh(name)
    mat = bpy.data.materials.get("Sahne_Zehra_Islak_Sac")
    if mat is None:
        mat = hair_material().copy()
        mat.name = "Sahne_Zehra_Islak_Sac"
        nt = mat.node_tree
        shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Specular IOR Level"].default_value = 0.105
        dull = shader.inputs["Roughness"].links[0].from_node
        dull.inputs["To Min"].default_value = 0.77
        dull.inputs["To Max"].default_value = 0.48
        tint = shader.inputs["Base Color"].links[0].from_node
        tint.inputs[7].default_value = (0.054, 0.037, 0.033, 1)
    mesh.materials.append(mat)
    hair = bpy.data.objects.new(name, mesh)
    hair["claude_scene"] = TAG
    collection.objects.link(hair)
    return hair


# --- All of it -------------------------------------------------------------------------------

def _thicken(obj, thick):
    fine = obj.modifiers.new("Subdivision", "SUBSURF")
    fine.levels = fine.render_levels = 1
    solid = obj.modifiers.new("Kalinlik", "SOLIDIFY")
    solid.thickness, solid.offset = thick, 0.0


def _second(obj, name, uv, quads):
    obj.data.uv_layers.new(name=name).data.foreach_set("uv", uv[quads].astype(np.float32).ravel())


@replaces(TAG)
def build(parent_collection=None, seed=1, bed=((16.0, -9.0), (17.6, -7.2)), floor_z=3.0, high=0.35, hip=(16.76, -8.13),
          name="Zehra"):
    """bed: the mattress's corners in plan; high: its height over floor_z; hip: where her hip lies.
    Returns [body, ribs..., gown, quilt, sheet, pillow, mattresses, hair]."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    origin = np.array((*hip, floor_z))
    lo, hi = np.array(bed[0]) - origin[:2], np.array(bed[1]) - origin[:2]
    # Simulate head first towards +x, then turn the entire bed to face the window.
    lo[0], hi[0] = -hi[0], -lo[0]
    rest, figure = _lying()
    rest[:, 2] += high - 0.055  # she has sunk into the wool
    head = figure.part(["head", "neck_01"], 0.6)
    skull = figure.part(["head"], 0.75)

    # The body, refined and opened.

    def bones(*starts):
        return [b for b in figure.bones if b.startswith(starts)]

    trunk = figure.part(bones("spine", "pelvis", "thigh", "clavicle", "upperarm", "breast"), 0.55)
    ends = figure.part(bones("index", "middle", "ring", "pinky", "thumb", "foot", "ball"), 0.5)
    co, quads, uv, (dark, is_skull) = _dense(rest, figure.quads, figure.uv, (ends, skull))
    folds = fbm(co[:, 0] / 0.005, (co[:, 1] + co[:, 2]) / 0.012, seed + 47, 3)
    wrinkles = dark * (1 - np.abs(2 * folds - 1)) ** 4
    co += _normals(co, quads) * (dark * 0.0009 - wrinkles * 0.0013)[:, None]
    co, inside, frame = _open(co, quads, seed + 1)
    low = 1.0 - smooth_step(0.058, 0.204, co[:, 2] - (high - 0.055))
    blotch = fbm(co[:, 0] * 7, co[:, 1] * 7 + co[:, 2] * 5, seed + 2, 4)
    bruise = smooth_step(0.45, 0.62, blotch)
    lime = np.clip(0.26 + 1.4 * (fbm(co[:, 0] * 9 + 9, co[:, 1] * 10 - co[:, 2] * 8, seed + 3, 4) - 0.35), 0.0, 1.0)
    lime = lime * (1.0 - 0.9 * np.exp(-((np.linalg.norm(co - frame[0], axis=1) / 0.17) ** 4)))  # waxy round the wound
    flat = co - np.array((lo[0], 0.0, 0.0))

    # Blood that ran from the wound down her back; on a canvas that stands upright behind her.
    canvas = Canvas((1.6, 1.0), 0.001)
    spot = frame[0]
    for k, (aside, size, part) in enumerate(((0.0, 0.34, DRIP), (-0.06, 0.28, RUN), (0.07, 0.30, RUN), (0.02, 0.24, DRIP))):
        canvas.stamp(part, (spot[0] - lo[0] + aside, spot[2] - 0.40 * size), (size * 0.8, size),
                     rng.uniform(-0.1, 0.1), flip=k % 2 == 1, age=0.85, strength=1.4)
    canvas.stamp(SPRAY, (spot[0] - lo[0], spot[2]), (0.31, 0.24), 0.4, crop=(0.2, 0.2, 0.8, 0.8), age=0.85, strength=1.2)
    canvas.stamp(SPRAY, (spot[0] - lo[0] + 0.027, spot[2] - 0.074), (0.29, 0.25), 1.18,
                 crop=(0.17, 0.15, 0.83, 0.85), age=0.94, strength=1.5, pool=True)
    # Keep the upper edge from tracing a straight belt across the high side.
    canvas.stamp(SPRAY, (spot[0] - lo[0] + 0.077, spot[2] - 0.037), (0.22, 0.19), -0.64,
                 crop=(0.24, 0.26, 0.75, 0.78), age=0.91, strength=0.52, pool=True)
    back_blood = canvas.images("Zehra_sirt_kan")
    upright = np.stack([flat[:, 0] / 1.6, co[:, 2]], axis=1)

    made = [_object(name, collection, co + origin, quads, uv, {"kirec": lime * (1.0 - inside), "kararma": dark * 0.62,
                                                               "burusuk": wrinkles, "derinlik": inside,
                                                               "morluk": np.clip(0.8 * low + 0.5 * bruise, 0, 1)},
                    wax_skin(back_blood))]
    _second(made[0], "kan", upright, quads)
    flesh = flesh_material("Sahne_Zehra_Et", dark=0.68)
    nt = flesh.node_tree
    shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    depth = nt.nodes.new("ShaderNodeAttribute")
    depth.attribute_name = "derinlik"
    pooled = nt.nodes.new("ShaderNodeMapRange")
    pooled.interpolation_type = "SMOOTHSTEP"
    pooled.inputs["From Min"].default_value = 0.22
    pooled.inputs["To Min"].default_value = 0.84
    pooled.inputs["To Max"].default_value = 0.24
    nt.links.new(depth.outputs["Fac"], pooled.inputs["Value"])
    shade = nt.nodes.new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = (0.55, 0.13, 0.23)
    nt.links.new(shader.inputs["Base Color"].links[0].from_socket, tint.inputs[0])
    nt.links.new(tint.outputs[0], shade.inputs[0])
    nt.links.new(pooled.outputs["Result"], shade.inputs["Scale"])
    nt.links.new(shade.outputs[0], shader.inputs["Base Color"])
    shader.inputs["Coat Weight"].default_value = 0.19
    shader.inputs["Coat Roughness"].default_value = 0.145
    wetness = nt.nodes.new("ShaderNodeMapRange")
    wetness.inputs["To Min"].default_value = 0.42
    wetness.inputs["To Max"].default_value = 0.27
    nt.links.new(depth.outputs["Fac"], wetness.inputs["Value"])
    nt.links.new(wetness.outputs["Result"], shader.inputs["Roughness"])
    made[0].data.materials.append(flesh)
    within = inside[quads].mean(axis=1) > 0.025
    made[0].data.polygons.foreach_set("material_index", within.astype(np.int32))
    off = co - frame[0]
    laid = np.stack([off @ frame[1], off @ frame[2] + 0.35 * (off @ frame[3])], axis=1) / 0.36 + 0.46
    uv = np.where(within[:, None, None], laid[quads], uv)
    made[0].data.uv_layers["UVMap"].data.foreach_set("uv", uv.astype(np.float32).ravel())
    made += _ribs(collection, (frame[0] + origin, *frame[1:]), name)
    rim = np.flatnonzero((inside > 0.055) & (inside < 0.29))
    if len(rim):
        normals = _normals(co, quads)
        spots = [(Vector(co[i] + origin), Vector(normals[i]), False) for i in rng.sample(rim.tolist(), min(5, len(rim)))]
        flies = _flies(name + "_sinekler", collection, spots, rng)
        flies["claude_scene"] = TAG
        flies.parent = made[0]

    # The bed: mattress, pillow, and the sheet that fell over the mattress.
    wool, wool_quads = _mattress(lo, hi, high, rest, seed + 5)
    skull_at = rest[skull]
    under, under_quads = _mattress(lo - 0.01, hi + 0.01, 0.5 * high, np.array(((9.0, 9.0, 9.0),)), seed + 15)
    cushion = (skull_at[:, 0].mean() + 0.02, skull_at[:, 1].mean() - 0.01, high - 0.02)
    pillow, pillow_quads, pillow_flat = _pillow(cushion, (0.36, 0.56, 0.17), 0.12, (rest, figure.quads), seed + 6)
    x, y, sheet_quads = _grid(lo - 0.12, hi + (0.12, 0.31), 0.018)
    wave = 0.010 * (fbm(x / 0.25, y / 0.25, seed + 7, 3) - 0.5)
    linen = np.stack([x, y, np.full(x.shape, high + 0.05) + wave], axis=-1).reshape(-1, 3)
    ground = (np.array(((-4, -4, 0.0), (4, -4, 0.0), (4, 4, 0.0), (-4, 4, 0.0))), np.array(((0, 1, 2, 3),)))
    span = np.array((np.ptp(x), np.ptp(y)))
    sheet_flat = np.stack([x - x[0, 0], y - y[0, 0]], axis=-1).reshape(-1, 2)
    fallen = _fall(linen, sheet_quads, ((wool, wool_quads), (under, under_quads), ground), 50, bend=0.008, shrink=-0.12)
    fallen[:, 2] = _pressed(fallen[:, 2].reshape(x.shape), x, y, rest, 0.018, 0.03).ravel() if np.allclose(
        fallen[:, :2], linen[:, :2], atol=0.011) else fallen[:, 2]
    # It has been slept in and writhed on: creases run out from under her.
    flat = fallen.reshape(*x.shape, 3)
    far = np.hypot(x - 0.1, (y + 0.05) * 1.3)
    ray = np.arctan2(y + 0.05, x - 0.1)
    warp = fbm(x / 0.35, y / 0.35, seed + 30, 3)
    crease = 1.0 - np.abs(2.0 * fbm(np.cos(ray) * 5 + 4 * warp, np.sin(ray) * 5 + far * 1.2, seed + 31, 3) - 1.0)
    crease = np.clip((crease - 0.60) / 0.40, 0, 1) ** 1.5 * np.exp(-((far - 0.40) / 0.50) ** 2) * (flat[..., 2] > high - 0.06)
    fallen[:, 2] += 0.014 * crease.ravel()
    tree = BVHTree.FromPolygons(rest.tolist(), figure.quads.tolist())
    for k, p in enumerate(fallen):  # what still stands into her goes under her
        hit = tree.ray_cast(Vector((p[0], p[1], -0.1)), Vector((0, 0, 1)), 1.0)[0]
        if hit is not None and p[2] > hit.z - 0.002:
            fallen[k, 2] = hit.z - 0.002
    canvas = Canvas(tuple(span), 0.0015)
    hips = np.array((0.0, -0.05)) - (x[0, 0], y[0, 0])
    canvas.stamp(SPRAY, hips + (0.05, 0.05), (1.25, 1.05), 0.5, age=0.92, strength=0.9)
    canvas.stamp(SPRAY, hips + (0.02, 0.06), (0.95, 0.80), 2.1, crop=(0.2, 0.2, 0.8, 0.8), age=0.9, strength=1.7,
                 pool=True)
    canvas.stamp(SPRAY, hips + (WOUND[0], 0.20), (0.62, 0.50), 1.1, crop=(0.22, 0.25, 0.78, 0.75), age=0.82,
                 strength=1.6, pool=True)
    canvas.stamp(SPRAY, hips + (-0.55, 0.0), (0.70, 0.46), 0.1, crop=(0.2, 0.25, 0.8, 0.75), age=0.92, strength=1.5, pool=True)
    # The stain reaches the boards beside the hanging hand.
    way = [tuple(np.array(p) - (x[0, 0], y[0, 0])) for p in (
        (0.12, 0.16), (0.25, 0.02), (0.55, -0.08), (0.71, -0.12), (1.25, -0.16))]
    for across, wide_, much in ((0.0, 0.34, 1.6), (0.05, 0.22, 1.8), (-0.07, 0.16, 1.5)):
        canvas.drag(SMEAR, way, 0.0, 1.40, wide_, across, flip=across > 0, age=0.92, strength=much)
    # The soaked sheet wicks out from under the quilt and over the near fold.
    canvas.stamp(SPRAY, hips + (0.13, 0.32), (0.64, 0.78), 1.4, crop=(0.2, 0.2, 0.8, 0.8),
                 age=0.91, strength=1.1, pool=True)
    # Wicking closes the holes between deposits. Two drying fronts retain the weave.
    absorbed = blur(canvas.opacity, 0.021 / canvas.texel)
    thread = blur(canvas.opacity, 0.003 / canvas.texel)
    # The weave transports the thin brown serum beyond a dark, dried front.
    load = 0.71 * absorbed + 0.21 * thread + 0.08 * canvas.opacity
    crust = smooth_step(0.12, 0.15, load)
    wick = smooth_step(0.004, 0.076, load)
    # Thickest where it lay longest, far from the drying front: the soak deepens inward, so the
    # core reads near black and a drying band runs just inside its edge, not one flat fill.
    depth = np.clip(blur(crust, 0.07 / canvas.texel) * 1.6 - 0.45, 0.0, 1.0) ** 1.4
    lumps = blur((np.random.default_rng(seed + 61).random(crust.shape) > 0.9985).astype(np.float32), 0.012 / canvas.texel)
    lumps = np.clip(lumps / max(float(lumps.max()), 1e-6) * 1.6, 0.0, 1.0) * depth  # clots where it pooled
    canvas.opacity = np.maximum(canvas.opacity * 0.62,
                                0.32 * wick + 0.30 * crust + 0.30 * crust * depth + 0.08 * lumps)
    for k in range(7):  # it ran over the bed's edge to the room and to the window
        run = rng.uniform(0.28, 0.46)
        side = (hips[0] + rng.uniform(-0.35, 0.35), hi[1] - y[0, 0] - 0.02)
        canvas.stamp((DRIP, RUN)[k % 2], side, (run * 0.7, run), math.pi + rng.uniform(-0.08, 0.08),
                     flip=k % 3 == 0, age=0.9, strength=1.3)
    for _ in range(5):
        canvas.stamp(DROPS, rng.uniform((0.2, 0.2), span - 0.2), (0.3, 0.3), rng.uniform(0, math.tau), age=0.88)
    bed_blood = canvas.images("Zehra_dosek_kan")
    linen_look = cloth_material("Sahne_Zehra_Keten", LINING, 0.8, (0.46, 0.41, 0.33), bed_blood, soaked=True)
    sheet = _object(name + "_carsaf", collection, fallen + origin, sheet_quads, sheet_flat,
                    {"islak": np.clip(0.3 + 1.5 * (fbm(sheet_flat[:, 0] * 2, sheet_flat[:, 1] * 2, seed + 8, 3) - 0.4), 0, 1)},
                    linen_look)
    _second(sheet, "kan", sheet_flat / span, sheet_quads)
    _thicken(sheet, 0.002)
    bare = np.array((0.5, 0.5)) * (9.0, 9.0)  # outside the canvas: no blood
    ticking = cloth_material("Sahne_Zehra_Dosek", CLOTH, 1.1, (0.20, 0.17, 0.14), bed_blood, soaked=True)
    slabs = []
    for key, v, q in (("alt", under, under_quads), ("ust", wool - (0.0, 0.0, 0.004), wool_quads)):
        run = np.stack([v[:, 0] + 0.9 * v[:, 2] * np.sign(v[:, 0]), v[:, 1] - 1.1 * v[:, 2]], axis=1) + 2.0
        slabs.append(_object(f"{name}_dosek_{key}", collection, v + origin, q, run, {"islak": np.full(len(v), 0.7)}, ticking))
        _second(slabs[-1], "kan", np.tile(bare, (len(v), 1)), q)
    cushion = _object(name + "_yastik", collection, pillow + origin, pillow_quads, pillow_flat,
                      {"islak": 0.6 * np.ones(len(pillow))}, linen_look)
    _second(cushion, "kan", np.full((len(pillow), 2), -0.5), pillow_quads)

    # The nightgown: the trunk's own skin, let out, falls back on her; torn over the wound.
    solid = _even(rest, figure.quads)
    chosen = trunk & ~head
    g, g_quads, _, (worn,) = _dense(rest, figure.quads, figure.uv, (chosen,), 2)
    keep = worn[g_quads].min(axis=1) > 0.6
    used, g_quads = np.unique(g_quads[keep], return_inverse=True)
    g_quads = g_quads.reshape(-1, 4)
    g = g[used]
    loose = 0.006 + 0.015 * fbm(g[:, 0] * 8, (g[:, 1] + g[:, 2]) * 8, seed + 9, 3)
    g = g + _normals(g, g_quads) * loose[:, None]
    g[:, 2] = np.maximum(g[:, 2], high - 0.03)
    off = g - frame[0]
    a, b = off @ frame[1], off @ frame[2]
    # Tear the raised side only. Leave the lower panel continuous round the waist.
    tear = np.hypot(a / (LONG + 0.005), (b + 0.014 * np.sin(43 * a)) / (WIDE + 0.005))
    tear += 0.96 * (fbm(a / 0.022, b / 0.022, seed + 1, 4) - 0.5)
    gone = (tear < 1.04) & (off @ frame[3] > -0.053) & (g[:, 2] > high)
    g_quads = g_quads[~gone[g_quads].any(axis=1)]
    used, g_quads = np.unique(g_quads, return_inverse=True)
    g, g_quads = g[used], g_quads.reshape(-1, 4)
    around = np.arctan2(g[:, 2] - high - 0.12, g[:, 1]) * 0.16
    g_flat = np.stack([g[:, 0] + 1.0, around + 1.0], axis=1)
    g = _fall(g, g_quads, (solid, (wool - (0, 0, 0.02), wool_quads)), 55, mass=0.3, stiff=12.0, bend=0.012, shrink=-0.12)
    # Pull only the torn edge onto the exposed lip, following the actual dented skin.
    skin_tree = BVHTree.FromPolygons(co.tolist(), quads.tolist())
    off = g - frame[0]
    radius = np.hypot(off @ frame[1] / LONG, off @ frame[2] / WIDE)
    for i in np.flatnonzero((radius < 1.76) & (off @ frame[3] > -0.07)):
        hold = 1.0 - smooth_step(1.12, 1.76, radius[i])
        target = g[i] - 0.07 * hold * off[i]
        hit, normal, _, _ = skin_tree.ray_cast(Vector(target + frame[3] * 0.13), -Vector(frame[3]), 0.27)
        if hit is not None:
            g[i] += hold * (np.array(hit + normal * 0.0016) - g[i])
    drift = fbm(g[:, 0] * 61, g[:, 1] * 57, seed + 11, 3) - 0.5
    gown_up = np.stack([(g[:, 0] - lo[0] + 0.028 * drift) / 1.6, g[:, 2] + 0.019 * drift], axis=1)
    look = cloth_material("Sahne_Zehra_Entari", LINING, 0.45, (0.41, 0.44, 0.43), back_blood, soaked=True)
    gown = _object(name + "_entari", collection, g + origin, g_quads, g_flat,
                   {"islak": np.clip(0.45 + 1.4 * (fbm(g[:, 0] * 4, g[:, 1] * 4 + g[:, 2] * 3, seed + 11, 3) - 0.4), 0, 1)}, look)
    _second(gown, "kan", gown_up, g_quads)
    _thicken(gown, 0.0012)

    # The quilt over her legs and hips.
    x, y, q_quads = _grid((-0.66, lo[1] + 0.07), (0.085, hi[1] + 0.45), 0.019)
    gather = fbm(x / 0.15, y / 0.44, seed + 12, 3) - 0.5
    cover = np.stack([x + 0.039 * gather, y + 0.05 * gather, high + 0.46 + 0.11 * gather], axis=-1).reshape(-1, 3)
    q_flat = np.stack([x - x[0, 0], y - y[0, 0]], axis=-1).reshape(-1, 2)
    clothed = _even(np.concatenate([rest, g]), np.concatenate([figure.quads, g_quads + len(rest)]))
    # It is stiff and thick: over her hips and knees it falls as over one mound, it does not trace her.
    lap = rest[figure.part(bones("pelvis", "thigh", "calf"), 0.5)]
    mound = bmesh.new()
    mound.loops.layers.uv.new("UVMap")
    for p in lap[:: 3]:
        mound.verts.new(p + (0.0, 0.0, 0.012))
    bmesh.ops.convex_hull(mound, input=mound.verts)
    mound.verts.index_update()
    bmesh.ops.triangulate(mound, faces=mound.faces)
    hull = (np.array([v.co[:] for v in mound.verts]), np.array([[v.index for v in f.verts] for f in mound.faces]))
    mound.free()
    below = (hull, clothed, (fallen + (0, 0, 0.006), sheet_quads), ground)
    cover = _fall(cover, q_quads, below, 76, mass=0.86, stiff=19.0, bend=0.105, shrink=-0.085)
    ridge = 1.0 - np.abs(2.0 * fbm((q_flat[:, 0] + 0.5 * q_flat[:, 1]) / 0.16, q_flat[:, 1] / 0.5, seed + 14, 3) - 1.0)
    rumple = 0.016 * np.clip((ridge - 0.5) / 0.5, 0, 1) ** 1.5
    cover = cover + _normals(cover, q_quads) * rumple[:, None]
    cover[:, 2] = np.maximum(cover[:, 2], 0.013)
    shell = BVHTree.FromPolygons(g.tolist(), g_quads.tolist())
    for k, p in enumerate(cover):
        hit = shell.ray_cast(Vector((p[0], p[1], p[2] + 0.12)), Vector((0, 0, -1)), 0.14)[0]
        if hit is not None:
            cover[k, 2] = max(p[2], min(hit.z + 0.012, p[2] + 0.022))
    laid = BVHTree.FromPolygons(fallen.tolist(), sheet_quads.tolist())
    for k, p in enumerate(cover):  # it lies on the sheet's creases, none of them stands through it
        hit = laid.ray_cast(Vector((p[0], p[1], p[2] + 0.10)), Vector((0, 0, -1)), 0.115)[0]
        if hit is not None:
            cover[k, 2] = max(cover[k, 2], hit.z + 0.016)
    wide = np.array((np.ptp(x), np.ptp(y)))
    canvas = Canvas(tuple(wide), 0.0015)
    canvas.stamp(SPRAY, (wide[0] - 0.12, wide[1] * 0.55), (0.75, 0.70), 0.9, age=0.9, strength=1.2)
    canvas.stamp(SMEAR, (wide[0] * 0.62, wide[1] * 0.76), (0.64, 0.31), -0.72,
                 age=0.86, strength=1.3)
    canvas.stamp(SPRAY, (wide[0] - 0.05, wide[1] * 0.60), (0.50, 0.50), 2.0, crop=(0.2, 0.2, 0.8, 0.8), age=0.88,
                 strength=1.6, pool=True)
    look = cloth_material("Sahne_Zehra_Yorgan", CLOTH, 1.1, (0.27, 0.22, 0.17), canvas.images("Zehra_yorgan_kan"), soaked=True)
    quilt = _object(name + "_yorgan", collection, cover + origin, q_quads, q_flat,
                    {"islak": np.clip(0.4 + 1.6 * (fbm(q_flat[:, 0] * 2, q_flat[:, 1] * 2, seed + 13, 3) - 0.4), 0, 1)}, look)
    _second(quilt, "kan", q_flat / wide, q_quads)
    _thicken(quilt, 0.022)

    beds = ((pillow, pillow_quads), (fallen, sheet_quads), (g, g_quads), ground)
    hair = _hair(collection, co, quads, is_skull > 0.5, beds, seed + 20, name + "_sac", hi[0])
    hair.data.transform(Matrix.Translation(origin))
    pieces = [*made, gown, quilt, sheet, cushion, *slabs, hair]
    reflect = Matrix.Translation((2 * origin[0], 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    for obj in [*pieces, *made[0].children]:
        obj.data.transform(reflect)
        obj.data.flip_normals()
        obj.data.update()
    return pieces
