"""K2 hard element: somebody is still in the flood's mud on the wall at the foot of the stair
(docs/KORKU-KARELER.md, Kare 2.1).

The flood pressed this person against the taşlık's wall and plastered both with mud; the water
went, the mud dried on the body as it stood: knees giving way, one hand clawed into the crust
over the head, the other arm reaching out of the wall into the room, the head turned to the
stair's foot, where the visitor comes down, the mouth open as wide as it goes and full of dark.
No skin shows anywhere: it is a shell of cracked mud in the shape of a scream. Gouges run down
the crust to the raised hand's fingers; under the arms and the chin the mud has not dried yet.

Why the wall and not the floor (measured 2026-12-12 from D5_02_taslik): the camera's eye is
1.62 m up and the stair's foot 5 m away, so the floor is seen at about 18 degrees; a body on it
flattens to a 25-30 px sliver. The wall faces the camera; the same body stands 340 px tall.

Why a body and not its print: three prints, cut by formulas, read as a mask and a robe. This is
the real anatomy of figur.py (MakeHuman, CC0) with MakeHuman's own facial expression. Every
surface is a scan of real mud (the user's rule of 2026-12-12): the crust and its cracks, colour
and relief alike, from Poly Haven's mud_cracked_dry_riverbed_002, the wet mud from brown_mud_02,
the heap from brown_mud_dry (all CC0).
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded

from sahne.figur import Figure
from sahne.ortak import blur, fbm, smooth_step, surface
from sahne.tarama import _read, source

TAG = "K2_beden_izi"
CRUST, WET, HEAP = "mud_cracked_dry_riverbed_002", "brown_mud_02", "brown_mud_dry"
# The visitor's eye from the feet, in metres along the wall, up and out of it (D5_02_taslik). The
# scans are laid along the line of sight: a scan is stretched only on a side seen edge on.
EYE = np.array((-4.12, 1.62, 3.90))
TILE = 1.15  # metres of wall one crust scan covers: its plates come out 7-12 cm wide
SKIN_TILE = 0.42  # on the body the mud lies thin and cracks finer
UP = Vector((0.0, 0.0, 1.0))
# How the body stands (figur.py's axes: x its left, -y out of the wall, z up).
POSE = {"pelvis": (0.06, -0.02, 1), "spine_01": (0.02, -0.06, 1), "spine_02": (-0.06, -0.26, 1),
        "spine_03": (-0.16, -0.30, 1), "neck_01": (-0.16, -0.22, 1), "head": (-0.06, 0.14, 1),
        "thigh_l": (0.12, -0.42, -0.88), "calf_l": (-0.06, 0.30, -0.95),
        "thigh_r": (-0.06, -0.24, -0.97), "calf_r": (0.0, 0.20, -0.98),
        "clavicle_l": (0.9, -0.35, 0.10), "upperarm_l": (0.55, -0.80, -0.12),
        "lowerarm_l": (-0.18, -0.80, 0.58), "hand_l": (-0.35, -0.62, 0.70),
        "clavicle_r": (-0.8, 0.0, 0.55), "upperarm_r": (-0.72, 0.10, 0.69),
        "lowerarm_r": (-0.16, 0.14, 0.98), "hand_r": (-0.10, 0.10, 1.0)}
TURNS = {"head": ((0.10, 0.12, 1.0), -0.62), "neck_01": ((0, 0, 1), -0.28), "spine_03": ((0, 0, 1), -0.12),
         "lowerarm_r": ((0.16, -0.05, -0.98), 1.2), "lowerarm_l": ((-0.18, -0.80, 0.58), 1.3)}
FINGERS = ("index", "middle", "ring", "pinky")


def _figure():
    """The body in wall coordinates: u along the wall, v up from the soles, w out of the wall.
    Returns (vertices, the figure, the four fingertips of the raised hand)."""
    figure = Figure("adam_ciglik")
    turns = dict(TURNS)
    figure.pose(POSE, turns)
    # The fingers: the raised hand claws, the reaching one is spread and bent like a root.
    for side, curls in (("l", (0.10, 0.50, 0.50)), ("r", (0.15, 0.50, 0.40))):
        knuckles = figure.at(f"index_01_{side}") - figure.at(f"pinky_01_{side}")
        for k, finger in enumerate(FINGERS):
            for joint, curl in zip(("01", "02", "03"), curls, strict=True):
                bend = knuckles / np.linalg.norm(knuckles) * (-curl if side == "l" else curl) * (0.7, 1.15, 0.95, 1.3)[k]
                if joint == "01":  # spread apart, about the palm's normal
                    palm = np.cross(knuckles, POSE[f"hand_{side}"])
                    bend = bend + palm / np.linalg.norm(palm) * (0.34, 0.10, -0.14, -0.40)[k]
                turns[f"{finger}_{joint}_{side}"] = (bend, float(np.linalg.norm(bend)))
    p = figure.pose(POSE, turns)
    body = np.stack([p[:, 0], p[:, 2], -p[:, 1]], axis=1)
    trunk = figure.part(["spine_01", "spine_02", "spine_03", "pelvis"], 0.8)
    body -= (body[trunk, 0].mean(), body[:, 1].min() + 0.06, np.percentile(body[trunk, 2], 4) + 0.055)
    tips = []
    for finger in FINGERS:
        last = body[figure.part([f"{finger}_03_r"], 0.6)]
        tips.append(last[np.argsort(last[:, 1])[-6:]].mean(axis=0))
    return body, figure, tips


def _normals(points, quads):
    a, b, c, d = (points[quads[:, k]] for k in range(4))
    facing = np.cross(c - a, d - b)
    out = np.zeros_like(points)
    for k in range(4):
        np.add.at(out, quads[:, k], facing)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def _depth(body, normals, quads, rays=40):
    """How enclosed each vertex is, 0..1: the share of the rays out of it that hit the body."""
    tree = BVHTree.FromPolygons(body.tolist(), quads.tolist())
    z = 1.0 - 2.0 * (np.arange(rays) + 0.5) / rays
    spin = np.pi * (3.0 - math.sqrt(5.0)) * np.arange(rays)
    ball = np.stack([np.sqrt(1 - z * z) * np.cos(spin), np.sqrt(1 - z * z) * np.sin(spin), z], axis=1)
    shut = np.zeros(len(body))
    for i, (p, n) in enumerate(zip(body, normals, strict=True)):
        out = ball[ball @ n > 0.15]
        start = Vector(p + n * 0.002)
        shut[i] = sum(tree.ray_cast(start, Vector(r), 0.25)[0] is not None for r in out) / max(len(out), 1)
    return shut


def _sight(points):
    """Where the line from the visitor's eye through each point meets the wall, in metres."""
    share = EYE[2] / np.maximum(EYE[2] - points[:, 2], 0.3)
    return EYE[:2] + (points[:, :2] - EYE[:2]) * share[:, None]


def _refine(body, figure, layers):
    """The body's mesh refined twice. Returns (vertices, quads, edges, the layers)."""
    mesh = bpy.data.meshes.new("_camurlu")
    mesh.from_pydata(body.tolist(), [], figure.quads.tolist())
    for k, values in enumerate(layers):
        mesh.attributes.new(f"_{k}", "FLOAT", "POINT").data.foreach_set("value", values.astype(np.float32))
    obj = bpy.data.objects.new("_camurlu", mesh)
    bpy.context.scene.collection.objects.link(obj)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 2
    dense = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)

    def read(owner, key, shape, kind):
        out = np.empty(int(np.prod(shape)), kind)
        owner.foreach_get(key, out)
        return out.reshape(shape)

    n = len(dense.vertices)
    made = (read(dense.vertices, "co", (n, 3), np.float32).astype(np.float64),
            read(dense.loops, "vertex_index", (len(dense.polygons), 4), np.int32),
            read(dense.edges, "vertices", (len(dense.edges), 2), np.int32),
            [read(dense.attributes[f"_{k}"].data, "value", (n,), np.float32) for k in range(len(layers))])
    bpy.data.meshes.remove(dense)
    return made


def _coat(body, figure, seed):
    """The body under its mud: refined, rounded where clothes hung, the crust's relief and the
    lumps that stuck on it. Returns (vertices, quads, attributes, uv)."""
    shut = _depth(body, _normals(body, figure.quads), figure.quads)
    skin = figure.part([b for b in figure.bones if b.startswith(("head", "neck", "hand", "thumb", *FINGERS))], 0.5)
    co, quads, edges, (shut, bare) = _refine(body, figure, (shut, skin))
    count = np.bincount(edges.ravel(), minlength=len(co))[:, None]

    def relax(values, rounds, back=0.0):
        """back: how far every second round swells out again, so that nothing shrinks."""
        for k in range(rounds):
            total = np.zeros_like(values)
            np.add.at(total, edges[:, 0], values[edges[:, 1]])
            np.add.at(total, edges[:, 1], values[edges[:, 0]])
            values = values + (-back if back and k % 2 else 0.5) * (total / count - values)
        return values

    thick = np.clip(1.0 - relax(bare[:, None].astype(np.float64), 25)[:, 0], 0.0, 1.0)
    co += (relax(co, 160, 0.515) - co) * thick[:, None]  # what soaked clothes leave of the body
    normal = _normals(co, quads)
    uv = _sight(co)
    x, y = uv[:, 0], uv[:, 1]
    open_ = 1.0 - smooth_step(0.45, 0.75, shut)
    relief = _scan_height(x / SKIN_TILE * TILE, y / SKIN_TILE * TILE)
    lumps = fbm(x * 16.0, y * 16.0, seed + 21, 4) - 0.45
    # The clothes hang in folds.
    folds = (fbm(x * 22.0 + 3.0 * y, y * 5.0, seed + 22, 3) - 0.5) * (1.0 - smooth_step(0.16, 0.30, co[:, 2]))
    skull = body[figure.part(["head"], 0.9)]
    middle = (skull.min(axis=0) + skull.max(axis=0)) / 2
    front = np.array((-0.72, 0.0, 0.69))  # the way the face looks
    off = co - middle
    height = off[:, 1] / (np.ptp(skull[:, 1]) / 2)
    scalp = (thick < 0.5) * smooth_step(0.30, 0.50, height - 0.55 * (off @ front) / 0.10 + 0.45) * smooth_step(-0.9, -0.5, height)
    around = np.arctan2(off @ np.array((0.69, 0.0, 0.72)), off @ front)
    strands = fbm(around * 11.0, height * 1.1 + 0.6 * np.sin(around * 2.0), seed + 26, 3)
    hair = scalp * (0.004 + 0.014 * np.clip(strands - 0.30, 0.0, 1.0))
    mouth = smooth_step(0.25, 0.5, shut) * (thick < 0.5)
    hair = hair + mouth * 0.010 * (fbm(x * 90.0, y * 90.0, seed + 27, 2) - 0.4)
    sunk = 1.0 - smooth_step(0.15, 0.75, co[:, 1])  # thicker the lower: it settled
    grow = (0.002 + 0.006 * (relief - 0.75) * (0.25 + 1.1 * thick)
            + thick * (0.022 + 0.020 * lumps + 0.030 * folds) + hair + 0.03 * sunk) * open_
    co += normal * grow[:, None]
    under = smooth_step(0.35, 0.9, -normal[:, 1]) * open_  # it ran to the underside and hangs there
    drops = np.clip(fbm(x * 30.0, co[:, 2] * 30.0, seed + 23, 2) - 0.6, 0.0, 1.0) / 0.4
    co[:, 1] -= 0.035 * under * drops * thick
    patches = smooth_step(0.55, 0.7, fbm(x * 5.0, y * 2.0, seed + 24, 3)) * thick
    damp = np.clip(0.85 * under + 0.8 * smooth_step(0.3, 0.6, shut) + 0.5 * patches, 0.0, 1.0)
    none = np.zeros(len(co))
    marks = {"islak": damp, "kaplama": none + 1.0, "kenar": none, "yigin": none, "golge": smooth_step(0.72, 0.9, shut),
             "beden": none + 1.0,
             "ince": np.clip((1.0 - thick) * (1.0 - 0.6 * scalp)
                             + 0.5 * smooth_step(0.55, 0.7, fbm(x * 7.0, y * 7.0, seed + 25, 3)), 0.0, 1.0)}
    return co, quads, marks, uv / SKIN_TILE


def _gouge(U, V, tip, lane, length, strength, drift, seed):
    """One finger's gouge from its tip down the wall. It swings from the splayed fingertip
    into its lane, runs length metres, uneven, and ends ragged. Returns its depth (0..1), the
    mud it raised (metres: lips along it, a lump ploughed up at its end) and its end."""
    t = tip[1] - V
    f = t / length
    wobble = 0.007 * (fbm(t / 0.11, 0.0 * t + 3.0, seed, 2) - 0.5) * 2.0
    centre = tip[0] + (lane - tip[0]) * smooth_step(0.0, 0.14, t) + drift * t + wobble
    lateral = np.abs(U - centre)
    width = 0.0095 * strength * (1.0 - 0.4 * np.clip(f, 0.0, 1.0))
    ragged = f + 0.12 * (fbm(U / 0.006, V / 0.03, seed + 1, 2) - 0.5)
    live = smooth_step(-0.012, 0.004, t) * (1.0 - smooth_step(0.86, 1.0, ragged))
    uneven = 0.55 + 0.45 * fbm(t / 0.045, 0.0 * t, seed + 2, 2)  # the fingers bit and skipped
    depth = live * uneven * strength * (1.0 - 0.35 * np.clip(f, 0.0, 1.0)) * (
        1.0 - smooth_step(0.55, 1.0, lateral / width))
    lips = 0.004 * live * np.exp(-((lateral - 1.7 * width) / (0.7 * width)) ** 2)
    end = np.array((tip[0] + (lane - tip[0]) + drift * length, tip[1] - length))
    lump = 0.013 * strength * np.exp(-((U - end[0]) / 0.017) ** 2 - ((V - end[1] + 0.014) / 0.013) ** 2)
    return np.clip(depth, 0.0, 1.0), lips + lump, end


def material():
    """Flood mud dried on a wall, all scans: the cracked crust; by islak the mud that is still
    wet, by yigin the crumbled heap, by kenar the tide mark under the water line, by golge the
    depth of a hole no light reaches (the open mouth), by ince the gritty film on bare
    skin, by beden the paler mud that dried on a body."""
    mat = bpy.data.materials.get("Sahne_Camur_Kabuk") or bpy.data.materials.new("Sahne_Camur_Kabuk")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()

    def node(kind, **props):
        made = nt.nodes.new("ShaderNode" + kind)
        for key, value in props.items():
            setattr(made, key, value)
        return made

    def mix(factor, a, b, blend="MIX"):
        made = node("Mix", data_type="RGBA", blend_type=blend)
        for socket, value in (("Factor", factor), ("A", a), ("B", b)):
            if isinstance(value, bpy.types.NodeSocket):
                nt.links.new(value, made.inputs[socket])
            else:
                made.inputs[socket].default_value = value
        return made.outputs["Result"]

    def attribute(name):
        return node("Attribute", attribute_name=name).outputs["Fac"]

    uv = node("UVMap", uv_map="UVMap").outputs["UV"]

    def maps(name, scale):
        """The scan's colour, roughness and normal, laid at scale times the crust's tiling."""
        place = node("Mapping")
        place.inputs["Scale"].default_value = (*scale, 1.0)
        nt.links.new(uv, place.inputs["Vector"])
        folder = source() / "materials" / name
        out = []
        for kind in ("diff", "rough", "nor_gl"):
            t = node("TexImage", image=bpy.data.images.load(str(next(folder.glob(f"*_{kind}_*"))), check_existing=True))
            t.image.colorspace_settings.name = "sRGB" if kind == "diff" else "Non-Color"
            nt.links.new(place.outputs["Vector"], t.inputs["Vector"])
            out.append(t.outputs["Color"])
        return out

    wet, heap, line, pit, thin, body = (attribute(a) for a in ("islak", "yigin", "kenar", "golge", "ince", "beden"))
    crust, damp = maps(CRUST, (1.0, 1.0)), maps(WET, (1.1, 1.1))
    crumbs = maps(HEAP, (1.6, 1.6))
    layers = []
    film = maps(HEAP, (1.0, 1.0))
    for k in range(3):
        inside = damp[k]
        if k == 0:
            inside = mix(1.0, inside, (0.42, 0.37, 0.33, 1.0), "MULTIPLY")
            dry = mix(1.0, crust[k], (0.62, 0.60, 0.56, 1.0), "MULTIPLY")
            dry = mix(line, dry, mix(1.0, dry, (0.35, 0.31, 0.27, 1.0), "MULTIPLY"))
            dry = mix(body, dry, mix(1.0, dry, (1.55, 1.60, 1.70, 1.0), "MULTIPLY"))
            loose = mix(1.0, crumbs[k], (0.42, 0.42, 0.42, 1.0), "MULTIPLY")
        else:
            dry, loose = crust[k], crumbs[k]
        dry = mix(thin, dry, mix(1.0, film[k], (0.95, 1.07, 1.36, 1.0), "MULTIPLY") if k == 0 else film[k])
        layers.append(mix(wet, mix(heap, dry, loose), inside))
    out, bsdf = node("OutputMaterial"), node("BsdfPrincipled")
    nt.links.new(mix(pit, layers[0], (0.004, 0.003, 0.002, 1.0)), bsdf.inputs["Base Color"])
    shine = node("MapRange")  # wet mud is smoother, never a mirror
    shine.inputs["To Min"].default_value = 1.0
    shine.inputs["To Max"].default_value = 0.62
    nt.links.new(wet, shine.inputs["Value"])
    rough = node("Math", operation="MULTIPLY")
    nt.links.new(layers[1], rough.inputs[0])
    nt.links.new(shine.outputs["Result"], rough.inputs[1])
    nt.links.new(rough.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    bend = node("NormalMap")
    nt.links.new(layers[2], bend.inputs["Color"])
    nt.links.new(bend.outputs["Normal"], bsdf.inputs["Normal"])
    edge = node("MapRange", interpolation_type="SMOOTHSTEP")
    edge.inputs["From Min"].default_value = 0.35
    edge.inputs["From Max"].default_value = 0.65
    nt.links.new(attribute("kaplama"), edge.inputs["Value"])
    clear, both = node("BsdfTransparent"), node("MixShader")
    nt.links.new(edge.outputs["Result"], both.inputs["Fac"])
    nt.links.new(clear.outputs["BSDF"], both.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], both.inputs[2])
    nt.links.new(both.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.2, 0.16, 0.11, 1.0)
    return mat


def _scan_height(U, V):
    """The crust scan's own relief (0..1) where the material lays it."""
    folder = source() / "materials" / CRUST
    disp = _read(next(folder.glob("*_disp_*")), 2048)[..., 0]
    n = disp.shape[0]
    high = disp[(V / TILE * n).astype(np.int64) % n, (U / TILE * n).astype(np.int64) % n]
    low, top = np.percentile(high, (1, 99))
    return np.clip((high - low) / max(top - low, 1e-6), 0.0, 1.0)


def _mesh(name, collection, co, quads, attributes, uv):
    """A mud surface as an object: co (n, 3), quads (m, 4), attributes {name: (n,)}, uv (n, 2)."""
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    mesh.loops.add(quads.size)
    mesh.loops.foreach_set("vertex_index", np.ascontiguousarray(quads, np.int32).ravel())
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set("loop_start", np.arange(len(quads), dtype=np.int32) * 4)
    mesh.update(calc_edges=True)
    mesh.validate()
    for key, values in attributes.items():
        mesh.attributes.new(key, "FLOAT", "POINT").data.foreach_set(
            "value", np.ascontiguousarray(values, np.float32))
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.ascontiguousarray(uv[loops], np.float32).ravel())
    mesh.shade_smooth()
    mesh.materials.append(material())
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = TAG
    collection.objects.link(obj)
    return obj


def build(parent_collection=None, seed=1, feet=(13.62, 7.75, 0.0), normal=(0.0, -1.0, 0.0),
          targets=None, crust=0.085, water_line=2.2, drag=0.42, margin=0.45, spacing=0.005,
          name="Beden_izi", reach=(3.6, 1.7)):
    """feet: where the body stands against the wall, at floor level (world). normal: the wall's
    outward normal (towards the room). targets: the wall object(s); the crust is raycast onto
    their face and ends where it finds none. crust: the mud's thickness round the body.
    water_line: the crust's top. drag: how far the fingers' gouges run. reach: how far the crust
    runs along the wall to either side of the feet (-u, +u); margin: the band at each end over
    which its plates flake away. Returns [crust, body]."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    n = Vector(normal).normalized()
    along = UP.cross(n).normalized()
    base = Vector(feet)
    tree = surface(targets) if targets else None
    bare, figure, tips = _figure()
    body, skin, marks, body_uv = _coat(bare, figure, seed)

    h = spacing
    u0 = -reach[0]
    nu = int((reach[0] + reach[1]) / h) + 1
    nv = int((water_line + 0.12) / h) + 1
    U, V = np.meshgrid((u0 + h * np.arange(nu)).astype(np.float32),
                       (h * np.arange(nv)).astype(np.float32))
    u1 = float(U[0, -1])

    # Where the body lies in the mud: the crust rises to it and closes round it.
    held = np.zeros(U.shape, np.float32)
    low = body[body[:, 2] < 0.15]
    i = np.round((low[:, 0] - u0) / h).astype(np.int64)
    j = np.round(low[:, 1] / h).astype(np.int64)
    fits = (i >= 0) & (i < nu) & (j >= 0) & (j < nv)
    held[j[fits], i[fits]] = 1.0
    held = np.clip(3.0 * blur(held, 0.008 / h), 0.0, 1.0)
    held *= 1.0 - smooth_step(tips[1][1] - 0.30, tips[1][1] - 0.22, V)  # the hand lies on the mud
    close = np.clip(2.0 * blur(held, 0.035 / h), 0.0, 1.0)
    near = np.clip(2.0 * blur(held, 0.14 / h), 0.0, 1.0)

    gouges, raised = np.zeros(U.shape, np.float32), np.zeros(U.shape, np.float32)
    for k, finger in enumerate(tips):  # the hand came down the mud and stopped here
        length = drag * rng.uniform(0.75, 1.05)
        start = np.array((finger[0] + rng.uniform(-0.03, 0.0), finger[1] + length))
        g, mud, _ = _gouge(U, V, start, finger[0], length + 0.02, rng.uniform(1.0, 1.25), 0.0, seed + 10 * k + 20)
        gouges, raised = np.maximum(gouges, g), np.maximum(raised, 0.5 * mud)
    gouges = blur(gouges, 1.1)  # mud has no edge sharper than this

    # The crust: thick round the body, thinner to its ends and to the water line, thicker to
    # the floor where the mud settled; its plates gone from the wall at the ends and the top.
    wander = (water_line + 0.08 * (fbm(U / 0.9, 0.0 * U, seed + 5, 3) - 0.5)
              + 0.025 * (fbm(U / 0.1, 0.0 * U, seed + 6, 2) - 0.5))
    below = wander - V
    relief = _scan_height(U, V)
    thick = (crust * (0.18 + 0.82 * np.maximum(near, 1.0 - smooth_step(0.5, 1.15, np.abs(U))))
             * (0.8 + 0.3 * (1.0 - V / water_line)) * smooth_step(0.0, 0.16, below) ** 0.7)
    ends = smooth_step(0.0, margin, np.minimum(U - u0, u1 - U))
    stays = (0.03 + 0.95 * ends ** 0.8) * (0.5 + 0.5 * smooth_step(0.0, 0.25, below))
    kept = (near > 0.05) | (gouges > 0.02)  # nothing has flaked round the body
    loose = 0.65 * np.clip((fbm(U * 3.2, V * 3.2, seed + 10, 3) - 0.28) / 0.44, 0.0, 1.0) + 0.35 * (1.0 - relief)
    there = ((loose < stays) | kept | (thick > 0.6 * crust)) & (below > 0.0)  # thin plates flake
    lumps = fbm(U * 14.0, V * 14.0, seed + 11, 4)
    web = np.clip(1.6 * blur(held, 0.07 / h), 0.0, 1.0) * smooth_step(0.42, 0.62, fbm(U * 6.0, V * 6.0, seed + 14, 3))
    swell = close * (0.045 + 0.05 * lumps) + 0.07 * web * (1.0 - 0.75 * smooth_step(1.45, 1.6, V))
    swell += 0.02 * close * (1.0 - smooth_step(0.55, 0.95, V))  # the hips and the legs are buried deepest
    heap = (0.20 * np.exp(-V / 0.13) * (1.0 - smooth_step(0.25, 0.75, np.abs(U)))
            * (0.55 + 0.9 * fbm(U * 9.0, V * 6.0, seed + 12, 3)))
    # It has not dried where it is thickest: round the body, and where it ran from it.
    runs = smooth_step(0.5, 0.62, fbm(U / 0.035, V / 0.5, seed + 13, 3)) * np.clip(2.5 * blur(held, 0.06 / h), 0.0, 1.0)
    wet = np.maximum.reduce([0.5 * close * smooth_step(0.4, 0.65, lumps), 0.8 * runs, 0.9 * smooth_step(0.2, 0.6, gouges)])
    height = np.maximum(0.0015, (thick + 0.012 * (relief - 0.6) * (thick > 0.01)) * (1.0 - 0.95 * gouges)
                        + swell + heap + raised)
    line = (1.0 - smooth_step(0.0, 0.045, below)) + 0.5 * (1.0 - smooth_step(0.0, 0.2, below))

    # Onto the wall: only the plates that are there, and only where there is a wall.
    used = there.copy()
    used[1:] |= there[:-1]
    used[:-1] |= there[1:]
    used[:, 1:] |= used[:, :-1].copy()
    used[:, :-1] |= used[:, 1:].copy()
    co = np.zeros((nv, nu, 3), np.float32)
    for j, i in zip(*np.nonzero(used), strict=True):
        p = base + along * float(U[j, i]) + UP * float(V[j, i])
        if tree:
            hit = tree.ray_cast(p + n * 0.5, -n, 1.5)
            if hit[0] is None:
                used[j, i] = False
                continue
            p = hit[0]
        co[j, i] = p + n * float(height[j, i])
    face = used[:-1, :-1] & used[:-1, 1:] & used[1:, 1:] & used[1:, :-1]
    index = np.full((nv, nu), -1, np.int64)
    index[used] = np.arange(int(used.sum()))
    quads = np.stack([index[:-1, :-1][face], index[:-1, 1:][face], index[1:, 1:][face],
                      index[1:, :-1][face]], axis=1)
    on_wall = np.stack([U[used], V[used], height[used]], axis=1)
    made = _mesh(name, collection, co[used], quads,
                 {"islak": wet[used], "kaplama": there[used].astype(np.float32), "kenar": np.clip(line, 0.0, 1.0)[used],
                  "yigin": np.clip(heap / 0.05, 0.0, 1.0)[used], "golge": np.zeros(int(used.sum())),
                  "beden": np.zeros(int(used.sum())),
                  "ince": np.zeros(int(used.sum()))},
                 _sight(on_wall) / TILE)
    world = np.array(base) + body @ np.array((along, UP, n))
    return [made, _mesh(name + "_govde", collection, world, skin, marks, body_uv)]
