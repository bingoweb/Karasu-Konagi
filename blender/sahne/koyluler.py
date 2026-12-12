"""E29, frame 6: the two villagers on the belvedere's sedir (docs/HIKAYE.md E29, KORKU-KARELER Kare 6.2).

A man and a woman who climbed to the highest room when the water came, and sat down against each
other to wait. They are the only drowned faces in the house: swollen, waxen, scabbed with lime, the
eyes wide and milky, the mouths open. Her head lies on his shoulder, his arm is round her. He has
straightened and turned his face to the visitor.

The bodies are figur.py's anatomy with the faces varlik/insan_yap.py swelled; the clothes, her head
cloth and the blanket over their knees are cloth simulations; every surface is a scan.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.figur import Figure, _asset
from sahne.kursu import CLOTH, LINING, _mix, _nodes, _ramp, _scans, _tone
from sahne.ortak import fbm, smooth_step
from sahne.tarama import DRIP, RUN, Canvas, flesh_material, source
from sahne.zehra import LIME, _boxed, _dense, _even, _fall, _grid, _normals, _object, _second, _thicken, cloth_material, wax_skin

TAG = "K6_koyluler"
WOOL = "fabric_085"
BLANKET = "urban_shanty_town_blanket_fabric_worn_ycblbew"
# figur.py's axes: x the figure's left, -y its front, z up. They sit on the bench, feet on the floor.
MAN = {"pelvis": (0.0, 0.14, 1), "spine_01": (0.02, 0.10, 1), "spine_02": (0.04, 0.02, 1), "spine_03": (0.05, -0.08, 1),
       "neck_01": (0.02, -0.22, 1), "thigh_l": (0.16, -0.98, 0.10), "thigh_r": (-0.26, -0.96, 0.10),  # long legs, a low bench
       "calf_l": (0.02, -0.45, -1), "calf_r": (-0.06, -0.43, -1), "foot_l": (0.15, -0.95, -0.35), "foot_r": (-0.25, -0.92, -0.35),
       "clavicle_l": (0.95, -0.05, 0.25), "upperarm_l": (0.86, -0.12, -0.30), "lowerarm_l": (0.42, -0.80, -0.42),
       "hand_l": (-0.15, -0.75, -0.62),
       "upperarm_r": (-0.26, -0.30, -0.92), "lowerarm_r": (0.10, -0.93, -0.22), "hand_r": (0.15, -0.90, -0.40)}
WOMAN = {"pelvis": (-0.06, 0.10, 1), "spine_01": (-0.14, 0.04, 1), "spine_02": (-0.26, -0.06, 1), "spine_03": (-0.34, -0.16, 1),
         "neck_01": (-0.46, -0.30, 0.85), "head": (-0.42, -0.10, 0.92),
         "thigh_l": (-0.14, -0.98, -0.19), "thigh_r": (-0.20, -0.97, -0.15), "calf_l": (0.02, -0.45, -1),
         "calf_r": (-0.10, -0.45, -1), "foot_l": (0.05, -0.95, -0.46), "foot_r": (-0.12, -0.95, -0.46),
         "upperarm_l": (0.14, -0.42, -0.90), "lowerarm_l": (-0.72, -0.62, 0.10), "hand_l": (-0.80, -0.45, 0.20),
         "upperarm_r": (-0.10, -0.46, -0.88), "lowerarm_r": (-0.42, -0.70, 0.42), "hand_r": (-0.55, -0.35, 0.65)}


def _follow(figure, posed, points):
    """Where points fixed to the skull went when it was posed."""
    hard = np.flatnonzero(figure.part(["head"], 0.995))
    a, b = figure.rest[hard], posed[hard]
    ma, mb = a.mean(axis=0), b.mean(axis=0)
    u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
    flip = np.diag((1.0, 1.0, np.sign(np.linalg.det(vt.T @ u.T))))
    turn = vt.T @ flip @ u.T
    return (np.asarray(points, np.float64) - ma) @ turn.T + mb


def _reach(figure, side, target, elbow):
    """The directions of the upper and the lower arm that bring the wrist to target, the elbow towards elbow."""
    a, b, c = (figure.at(f"{n}_{side}") for n in ("upperarm", "lowerarm", "hand"))
    one, two = np.linalg.norm(b - a), np.linalg.norm(c - b)
    way = np.asarray(target, np.float64) - a
    far = min(np.linalg.norm(way), 0.985 * (one + two))
    way /= np.linalg.norm(way)
    along = (one * one - two * two + far * far) / (2 * far)
    out = np.asarray(elbow, np.float64)
    out = out - way * (out @ way)
    middle = way * along + out / np.linalg.norm(out) * math.sqrt(max(one * one - along * along, 0.0))
    return middle, way * far - middle


def _sit(kind, pose, seat, heading, look, twist=1.0, hands=None, sag=(0.0, 0.0)):
    """Someone posed in the world: seat is the point of the bench under the hips, heading the way the
    front looks (radians in plan), look the point the face is turned to (None: as posed), twist how
    much of the turn the neck makes;
    hands: {side: (the wrist, the way the hand points, the way the palm
    faces, the way the elbow goes, how closed the fist is)}, in the world;
    sag: how far the head has sunk forward and to its left.
    Returns (the figure, vertices, to_world)."""
    figure = Figure(kind)
    turns, pose = {}, dict(pose)
    posed = figure.pose(pose)
    c, s = math.cos(heading + math.pi / 2), math.sin(heading + math.pi / 2)
    hips = figure.part(["pelvis", "thigh_l", "thigh_r"], 0.6)
    near = hips & (np.abs(posed[:, 1] - posed[hips, 1].max()) < 0.28)
    middle = np.array((posed[near, 0].mean(), posed[near, 1].mean(), np.percentile(posed[near, 2], 2)))

    def back(v):
        return np.array((v[0] * c + v[1] * s, -v[0] * s + v[1] * c, v[2]))

    for side, (wrist, points, palm, elbow, _) in (hands or {}).items():
        target = back(np.asarray(wrist, np.float64) - seat) + middle
        pose[f"upperarm_{side}"], pose[f"lowerarm_{side}"] = _reach(figure, side, target, back(elbow))
        pose[f"hand_{side}"] = back(points)
        figure.pose(pose)
        # The hand rolls about its own length until the palm faces as it should.
        length = back(points) / np.linalg.norm(points)
        across = figure.at(f"index_01_{side}") - figure.at(f"pinky_01_{side}")
        now = np.cross(length, across) * (1.0 if side == "l" else -1.0)
        want = back(palm) - length * (back(palm) @ length)
        roll = math.atan2(np.cross(now, want) @ length, now @ want)
        turns[f"hand_{side}"] = (length, roll)
        turns[f"lowerarm_{side}"] = (pose[f"lowerarm_{side}"], 0.5 * roll)
        turns[f"hand_{side}"] = (length, 0.5 * roll)
    figure.pose(pose, turns)
    for side in ("l", "r"):
        knuckles = figure.at(f"index_01_{side}") - figure.at(f"pinky_01_{side}")
        sign, grip = 1.0 if side == "r" else -1.0, hands[side][4] if hands else 1.0
        for k, finger in enumerate(("index", "middle", "ring", "pinky")):
            for joint, curl in (("01", 0.35), ("02", 0.65), ("03", 0.45)):
                turns[f"{finger}_{joint}_{side}"] = (knuckles, sign * curl * (0.8, 1.0, 1.1, 1.3)[k] * grip)
    posed = figure.pose(pose, turns)

    def world(p):
        q = np.asarray(p, np.float64) - middle
        turned = (q[..., 0] * c - q[..., 1] * s, q[..., 0] * s + q[..., 1] * c, q[..., 2])
        return np.stack(turned, axis=-1) + np.asarray(seat)

    if look is not None:
        eyes = world(figure.at("head")) + (0.0, 0.0, 0.08)
        to = np.asarray(look, np.float64) - eyes
        yaw = math.remainder(math.atan2(to[1], to[0]) - heading, math.tau) * twist
        pitch = math.atan2(to[2], math.hypot(to[0], to[1])) * 0.8
        turns["neck_01"] = ((0, 0, 1), 0.4 * yaw)
        side = (math.cos(yaw), math.sin(yaw), 0.0)
        half = math.sin(0.3 * yaw)
        # First round the upright, then up or down about the ears.
        q = np.array((-pitch * side[0], -pitch * side[1], 2.0 * half)) + (sag[0] * side[0], sag[0] * side[1] + sag[1], 0.0)
        turns["head"] = (q / max(np.linalg.norm(q), 1e-6), float(np.linalg.norm(q)))
        posed = figure.pose(pose, turns)
    return figure, posed, world


def eye_material():
    """An eye the water turned to milk: the iris is only a shadow under the white. koyu: 1 at the pupil."""
    mat = bpy.data.materials.get("Sahne_Sutlu_Goz") or bpy.data.materials.new("Sahne_Sutlu_Goz")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    iris = make("Attribute", attribute_name="koyu").outputs["Fac"]
    at = make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (14.0, 14.0, 14.0)}, operation="MULTIPLY").outputs[0]
    lime = _scans(nt, make, LIME, at, ("BaseColor",))[0]
    _boxed(nt)
    white = _tone(make, lime, (0.78, 0.80, 0.74))
    colour = _mix(make, _ramp(make, iris, 0.1, 0.55, 0.0, 0.55), white, _tone(make, white, (0.55, 0.60, 0.62)))
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": 0.16, "Specular IOR Level": 0.5,
                                   "Subsurface Weight": 0.3, "Subsurface Radius": (0.9, 0.9, 0.8), "Subsurface Scale": 0.003})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.7, 0.72, 0.68, 1.0)
    return mat


def tooth_material():
    mat = bpy.data.materials.get("Sahne_Dis") or bpy.data.materials.new("Sahne_Dis")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    at = make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (11.0, 11.0, 11.0)}, operation="MULTIPLY").outputs[0]
    lime = _scans(nt, make, LIME, at, ("BaseColor",))[0]
    _boxed(nt)
    bsdf = make("BsdfPrincipled", {"Base Color": _tone(make, lime, (0.50, 0.40, 0.24)), "Roughness": 0.3})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.5, 0.42, 0.28, 1.0)
    return mat


def blanket_material():
    """The scanned blanket: its own atlas, read through UVMap (inside its one whole piece), soaked."""
    mat = bpy.data.materials.get("Sahne_Islak_Battaniye") or bpy.data.materials.new("Sahne_Islak_Battaniye")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    got = {}
    for kind in ("BaseColor", "Roughness", "Normal"):
        image = bpy.data.images.load(str(next((source() / "models" / BLANKET).glob(f"*_4K_{kind}.jpg"))), check_existing=True)
        image.colorspace_settings.name = "sRGB" if kind == "BaseColor" else "Non-Color"
        got[kind] = make("TexImage", {"Vector": uv}, image=image).outputs["Color"]
    damp = make("Attribute", attribute_name="islak").outputs["Fac"]
    colour = _mix(make, damp, _tone(make, got["BaseColor"], (0.9, 0.85, 0.75)), _tone(make, got["BaseColor"], (0.40, 0.36, 0.30)))
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": _mix(make, damp, got["Roughness"], (0.5, 0.5, 0.5, 1.0)),
                                   "Normal": make("NormalMap", {"Color": got["Normal"], "Strength": 0.45}).outputs["Normal"],
                                   "Specular IOR Level": 0.25})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.2, 0.18, 0.15, 1.0)
    return mat


def _head_things(collection, figure, posed, world, kind, name):
    """The eyes, the teeth and the tongue."""
    data, made = _asset(), []
    for k, (x, y, z, r) in enumerate(data[f"{kind}_goz"].astype(np.float64)):
        n, m = 28, 20
        a, b = np.meshgrid(np.linspace(0, math.tau, n, endpoint=False), np.linspace(0.0, math.pi, m))
        # The pole looks ahead.
        ball = np.stack([np.sin(b) * np.cos(a), -np.cos(b), np.sin(b) * np.sin(a)], axis=-1).reshape(-1, 3)
        ids = np.arange(n * m).reshape(m, n)
        quads = np.stack([ids[:-1], ids[1:], np.roll(ids, -1, 1)[1:], np.roll(ids, -1, 1)[:-1]], axis=-1).reshape(-1, 4)
        dark = 1.0 - smooth_step(0.30, 0.42, b.ravel())
        co = world(_follow(figure, posed, ball * r * 0.985 + (x, y, z)))
        made.append(_object(f"{name}_goz{k}", collection, co, quads, attributes={"koyu": dark}, material=eye_material()))
    co = world(_follow(figure, posed, data[f"{kind}_agiz"]))
    quads = data["agiz_quads"].astype(np.int64)
    patch = np.array(((0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)))
    mouth = _object(f"{name}_agiz", collection, co, quads, np.tile(patch, (len(quads), 1, 1)), material=tooth_material())
    mouth.data.materials.append(flesh_material("Sahne_Olu_Dil", dark=0.8))
    mouth.data.polygons.foreach_set("material_index", data["agiz_dil"].astype(np.int32))
    _thicken(mouth, 0.0002)
    return [*made, mouth]


def _skin(collection, figure, posed, world, kind, seed, name):
    """The body: swollen, scabbed with lime, dark round the eyes and the mouth, where the water ran."""
    ends = ("index", "middle", "ring", "pinky", "thumb", "foot", "ball")
    hands = figure.part([b for b in figure.bones if b.startswith(ends)], 0.5)
    head = figure.part(["head"], 0.5)
    eyes = _follow(figure, posed, _asset()[f"{kind}_goz"][:, :3])
    sockets = np.exp(-(np.linalg.norm(posed[:, None] - eyes[None], axis=2).min(axis=1) / 0.028) ** 2)
    lips = _follow(figure, posed, _asset()[f"{kind}_agiz"]).mean(axis=0)
    mouth = np.exp(-(np.linalg.norm((posed - lips) * (1.0, 0.6, 1.0), axis=1) / 0.036) ** 2) * head
    feet = figure.part([b for b in figure.bones if b.startswith(("foot", "ball"))], 0.5)
    co, quads, uv, (dark, face, ring, bite, trod) = _dense(posed, figure.quads, figure.uv, (hands, head, sockets, mouth, feet))
    blotch = fbm(co[:, 0] * 14, co[:, 1] * 14 + co[:, 2] * 9, seed + 2, 4)
    scab = fbm(co[:, 0] * 22 + 5, co[:, 1] * 22 - co[:, 2] * 22, seed + 3, 4)
    lime = np.clip(0.22 + 0.10 * face + 0.30 * trod + 1.3 * (blotch - 0.40) + 0.7 * (scab - 0.45) - 0.5 * ring, 0.0, 1.0)
    # The skin has come loose: it hangs in soft folds, and the lime stands on it.
    slack = 1.0 - np.abs(2.0 * fbm(co[:, 0] * 26 + 2 * blotch, co[:, 2] * 60 + co[:, 1] * 20, seed + 4, 3) - 1.0)
    out = 0.0020 * smooth_step(0.35, 0.6, lime) * (0.4 + scab) - 0.0026 * face * (1 - ring) * smooth_step(0.72, 1.0, slack)
    co = co + _normals(co, quads) * out[:, None]
    stain = smooth_step(0.42, 0.62, fbm(co[:, 0] * 30 + 3, co[:, 2] * 11, seed + 5, 4))  # water ran down it for years
    clean = np.full((len(co), 2), -0.5)
    layers = {"kirec": lime, "kararma": np.clip(0.6 * dark + 0.35 * trod + 0.8 * bite + 0.55 * face * stain + 0.35 * ring, 0, 1),
              "morluk": np.clip(0.95 * ring + 0.3 * face + 0.6 * smooth_step(0.45, 0.65, blotch), 0, 1)}
    body = _object(name, collection, world(co), quads, uv, layers, wax_skin(_no_blood()))
    _second(body, "kan", clean, quads)
    return body


def _no_blood():
    """The materials' blood maps, with nothing but the dirty water that ran from the mouths on them."""
    canvas = Canvas((0.3, 0.3), 0.001)
    canvas.stamp(DRIP, (0.15, 0.15), (0.2, 0.25), age=0.95)
    canvas.stamp(RUN, (0.12, 0.15), (0.2, 0.25), age=0.95)
    return canvas.images("Koylu_akinti")


def _garment(collection, figure, posed, world, bones, colliders, seed, name, look, loose=(0.018, 0.026), grow=-0.18,
             share=0.5, frames=45, neck=0.0, wet=0.75, open_front=False, folds=0.016):
    """Clothes: the skin of the named bones let out, its cloth larger than the body, fallen on it."""
    chosen = figure.part([b for b in figure.bones if b.startswith(bones)], share)
    if neck:
        on = figure.part(["neck_01", *(b for b in figure.bones if b.startswith(bones))], share)
        chosen |= on & ~figure.part(["neck_01", "head"], neck)
    collar = figure.weights[:, figure.bones.index("neck_01")]
    g, quads, uv, (worn, collar) = _dense(posed, figure.quads, figure.uv, (chosen, collar), 1)
    keep = worn[quads].min(axis=1) > 0.6
    used, quads = np.unique(quads[keep], return_inverse=True)
    quads, uv = quads.reshape(-1, 4), uv[keep]
    g, collar = g[used], collar[used]
    if open_front:  # it hangs open over the shirt, wider towards the belly
        rest = _dense(figure.rest, figure.quads, figure.uv, (chosen,), 1)[0][used]
        low = np.clip((rest[:, 2].max() - rest[:, 2]) / 0.5, 0, 1)
        bare = np.abs(rest[:, 0] + 0.02 * np.sin(rest[:, 2] * 14)) < 0.035 + 0.05 * low
        bare &= (rest[:, 1] < figure.start[figure.bones.index("spine_03")][1]) & (np.abs(rest[:, 0]) < 0.12)
        cut = ~bare[quads].any(axis=1)
        uv = uv[cut]
        used, quads = np.unique(quads[cut], return_inverse=True)
        quads, g, collar = quads.reshape(-1, 4), g[used], collar[used]
    if neck:
        g = _hem(g, quads)
    # The body's own map, in metres: the scan keeps its size all over.
    e, f = uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]
    area = 0.5 * np.linalg.norm(np.cross(g[quads[:, 2]] - g[quads[:, 0]], g[quads[:, 3]] - g[quads[:, 1]]), axis=1).sum()
    uv = uv * math.sqrt(area / max(0.5 * np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]).sum(), 1e-9)) + 1.0
    g = g + _normals(g, quads) * (loose[0] + loose[1] * fbm(g[:, 0] * 8, (g[:, 1] + g[:, 2]) * 8, seed, 3))[:, None]
    where = g[:, 2] + 0.6 * g[:, 1]
    if frames:
        g = _fall(world(g), quads, colliders, frames, mass=0.35, stiff=12.0, bend=0.02, shrink=grow,
                  pins=collar > 0.30 if neck else None)
        g = _outside(g, (world(posed), figure.quads), 0.015 if open_front else 0.009)
    else:  # trousers: they hang in folds on the legs and lie flat on the bench
        fold = 1.0 - np.abs(2.0 * fbm(g[:, 0] / 0.045, where / 0.16, seed + 2, 3) - 1.0)
        g = world(g + _normals(g, quads) * (folds * fold**2)[:, None])
        top = colliders[-1][0][0, 2] + 0.002
        g[:, 2] = np.where((g[:, 1] < colliders[-1][0][2, 1]) & (g[:, 2] > top - 0.12), np.maximum(g[:, 2], top), g[:, 2])
    wet = np.clip(wet + 1.2 * (fbm(g[:, 0] * 4, where * 4, seed + 1, 3) - 0.45), 0, 1)
    made = _object(name, collection, g, quads, uv, {"islak": wet}, look)
    _second(made, "kan", np.full((len(g), 2), -0.5), quads)
    return made, g, quads


def _cap(collection, figure, posed, world, seed, name):
    """His knitted skull cap."""
    top = figure.part(["head"], 0.9)
    co, quads, _, (head,) = _dense(posed, figure.quads, figure.uv, (top,), 2)
    rest, _, _, _ = _dense(figure.rest, figure.quads, figure.uv, (top,), 2)
    crown = rest[head > 0.5][:, 2].max()
    high = rest[:, 2] - (crown - 0.085) + 0.25 * (rest[:, 1] - rest[head > 0.5][:, 1].mean())  # lower at the back
    keep = ((high > 0.0) & (head > 0.5))[quads].all(axis=1)
    used, q = np.unique(quads[keep], return_inverse=True)
    q = q.reshape(-1, 4)
    lift = 0.003 + 0.007 * fbm(rest[used, 0] * 24, rest[used, 1] * 24 + rest[used, 2] * 10, seed, 3)
    lift = lift + 0.005 * np.exp(-(((high[used] - 0.009) / 0.006) ** 2))  # its rolled rim
    v = co[used] + _normals(co, quads)[used] * lift[:, None]
    flat = np.stack([np.arctan2(rest[used, 1], rest[used, 0]) * 0.08, rest[used, 2]], axis=1) + 1.0
    look = cloth_material("Sahne_Koylu_Takke", WOOL, 0.085, (0.30, 0.50, 0.52), _no_blood())
    cap = _object(name, collection, world(v), q, flat, {"islak": np.full(len(v), 0.7)}, look)
    _second(cap, "kan", np.full((len(v), 2), -0.5), q)
    _thicken(cap, 0.003)
    return cap


def build(parent_collection=None, seed=1, seat=(14.45, 2.40, 7.60), floor_z=7.20, visitor=(15.4, 5.25, 8.82), edge=2.70,
          wall=2.08, name="Koyluler"):
    """seat: the bench's top under the man's hips; the woman sits 0.40 m to his left (-x); both look to
    +y, into the room. edge: the bench's front edge (y); wall: the wall's face behind them. visitor: whom
    he has turned to. Returns [everything, first the two bodies]."""
    collection = parent_collection or bpy.context.scene.collection
    x, y, z = seat
    front = math.pi / 2
    man, man_p, man_w = _sit("koylu", MAN, (x, y, z - 0.012), front - 0.10, visitor)
    there = (x - 0.44, y + 0.03, z - 0.012)  # her calves clear the bench
    woman, woman_p, woman_w = _sit("koylu_kadin", WOMAN, there, front - 0.12, visitor, 0.6)
    chest = man_w(man.at("spine_03"))
    upper = woman_w(0.45 * woman.at("upperarm_l") + 0.55 * woman.at("lowerarm_l"))
    # His arm is round her, his other hand on his knee; she holds on to his coat.
    man, man_p, man_w = _sit("koylu", MAN, (x, y, z - 0.012), front - 0.10, visitor, sag=(0.16, 0.24), hands={
        "r": ((x + 0.10, y + 0.27, z + 0.215), (-0.45, 0.85, -0.10), (0.25, 0, 1), (0.8, -0.5, -0.1), 1.15),
        "l": (upper + (-0.045, -0.03, 0.06), (0.30, 0.80, -0.50), (0.9, -0.3, -0.1), (-0.9, -0.5, -0.1), 1.1)})
    reach = chest + (-0.07, 0.0, -0.04)
    tree = BVHTree.FromPolygons(man_w(man_p).tolist(), [tuple(q) for q in man.quads])
    breast = tree.ray_cast(Vector((reach[0], y + 1.0, reach[2])), Vector((0, -1, 0)), 1.5)[0]
    reach[1] = breast.y + 0.040
    woman, woman_p, woman_w = _sit("koylu_kadin", WOMAN, there, front - 0.12, visitor, 0.6, hands={
        "r": (reach, (0.80, 0.06, 0.55), (0.1, -1, 0.1), (-0.2, 0.3, -1), 1.15),
        "l": (np.array(there) + (0.03, 0.31, 0.225), (0.85, 0.45, -0.22), (0, 0, -1), (-0.9, -0.2, -0.2), 1.25)})
    made = [_skin(collection, man, man_p, man_w, "koylu", seed, name + "_adam"),
            _skin(collection, woman, woman_p, woman_w, "koylu_kadin", seed + 50, name + "_kadin")]
    made += _head_things(collection, man, man_p, man_w, "koylu", name + "_adam")
    made += _head_things(collection, woman, woman_p, woman_w, "koylu_kadin", name + "_kadin")
    made.append(_cap(collection, man, man_p, man_w, seed, name + "_takke"))

    bodies = [_even(man_w(man_p), man.quads), _even(woman_w(woman_p), woman.quads)]
    bench = (np.array(((x - 3, wall, z), (x + 3, wall, z), (x + 3, edge, z), (x - 3, edge, z),
                       (x - 3, edge, floor_z), (x + 3, edge, floor_z), (x + 3, edge + 2, floor_z), (x - 3, edge + 2, floor_z),
                       (x - 3, wall, z + 1.5), (x + 3, wall, z + 1.5))),
             np.array(((0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7), (8, 9, 1, 0))))
    none = _no_blood()
    coat = cloth_material("Sahne_Koylu_Ceket", WOOL, 0.085, (0.085, 0.13, 0.15), none)
    dark = cloth_material("Sahne_Koylu_Salvar", WOOL, 0.07, (0.060, 0.10, 0.12), none)
    dress = cloth_material("Sahne_Koylu_Entari", CLOTH, 0.9, (0.20, 0.17, 0.14), none)
    linen = cloth_material("Sahne_Koylu_Yazma", LINING, 0.35, (0.46, 0.43, 0.36), none)
    shirt = cloth_material("Sahne_Koylu_Gomlek", LINING, 0.4, (0.36, 0.33, 0.27), none)
    trunk = ("spine", "clavicle", "upperarm", "lowerarm", "breast")
    legs = ("pelvis", "thigh", "calf")
    dressed = []
    for figure, posed, world, bones, look, tag, k in (
            (man, man_p, man_w, legs, dark, "salvar", 0), (woman, woman_p, woman_w, (*legs, "spine_01"), dress, "etek", 1),
            (woman, woman_p, woman_w, trunk, dress, "entari", 2), (man, man_p, man_w, trunk, coat, "ceket", 3),
            (man, man_p, man_w, ("spine", "clavicle", "breast"), shirt, "gomlek", 4)):
        own = bodies[0] if figure is man else bodies[1]
        other = bodies[1] if figure is man else bodies[0]
        # Wet, they cling: the trousers and the shirt lie in folds on the skin, the coat and the dress fall on it.
        fit = {"loose": (0.014, 0.016), "grow": 0.0, "frames": 0} if k < 2 else {
            "loose": (0.009, 0.016), "grow": -0.07, "neck": 0.85, "open_front": tag == "ceket"}
        if tag == "gomlek":
            fit = {"loose": (0.003, 0.003), "grow": 0.0, "frames": 0, "neck": 0.93, "folds": 0.008}
        obj, v, q = _garment(collection, figure, posed, world, bones, (own, other, bench) if tag == "ceket" else (own, bench),
                             seed + 10 * k, f"{name}_{tag}", look, wet=0.35 if look is dress else 0.7, **fit)
        _thicken(obj, 0.0025)
        made.append(obj)
        dressed.append((v, q))
    # What has been put on is what the next cloth falls on.
    shells = [_even(np.concatenate([a[0], *(d[0] for d in mine)]), _joined(a, mine)) for a, mine in (
        ((man_w(man_p), man.quads), (dressed[0], dressed[3])), ((woman_w(woman_p), woman.quads), (dressed[1], dressed[2])))]

    # Her white head cloth: it falls over the crown and the back, the face stays bare.
    skull = woman_w(woman_p[woman.part(["head"], 0.9)])
    ahead = woman_w(_follow(woman, woman_p, _asset()["koylu_kadin_goz"][:, :3])).mean(axis=0) - skull.mean(axis=0)
    ahead[2] = 0.0
    ahead /= np.linalg.norm(ahead)
    aside = np.array((ahead[1], -ahead[0], 0.0))
    u, v, quads = _grid((-0.44, -0.62), (0.44, 0.045), 0.012)
    crown = skull[np.argmax(skull[:, 2])]
    over = skull.mean(axis=0) * (1, 1, 0) + ahead * (0.055 + 0.035)
    co = over + aside * u[..., None] + ahead * v[..., None]
    tree = BVHTree.FromPolygons(woman_w(woman_p).tolist(), woman.quads.tolist())
    for p in co.reshape(-1, 3):
        hit = tree.ray_cast(Vector((p[0], p[1], crown[2] + 0.2)), Vector((0, 0, -1)), 0.32)[0]
        p[2] = hit.z + 0.010 if hit is not None else crown[2] - 0.07
    pins = ((np.abs(u) < 0.05) & (v > -0.12)).ravel()
    flat = np.stack([u, v], axis=-1).reshape(-1, 2) + 1.0
    # A worn square tied behind: its corners are rounded, its edge lies along the cheeks.
    round_ = (u / 0.44) ** 2 + ((v + 0.20) / np.where(v > -0.20, 0.245, 0.42)) ** 2
    inside = (round_ + 0.10 * fbm(u / 0.1, v / 0.1, seed + 60, 2) < 1.0).ravel()
    used, quads = np.unique(quads[inside[quads].all(axis=1)], return_inverse=True)
    quads, flat, pins, co = quads.reshape(-1, 4), flat[used], pins[used], co.reshape(-1, 3)[used]
    co = _hem(co, quads)
    co = _fall(co, quads, (*shells, bench), 55, mass=0.15, stiff=8.0, bend=0.0008, shrink=-0.10, pins=pins)
    co = _cling(co, quads, shells[1], 0.006, 0.055)
    co = _outside(_over(_outside(co, shells[1], 0.006), quads, shells[1], (man_w(man_p), man.quads), 0.010), shells[1], 0.005)
    scarf = _object(name + "_yazma", collection, co, quads, flat, {"islak": np.full(len(co), 0.8)}, linen)
    _second(scarf, "kan", np.full((len(co), 2), -0.5), quads)
    _thicken(scarf, 0.0012)
    made.append(scarf)

    # One blanket over both their knees, tucked in at their laps; their hands lie on it.
    below = []
    for figure, v, (worn, q) in ((man, man_w(man_p), dressed[0]), (woman, woman_w(woman_p), dressed[1])):
        on = figure.part([b for b in figure.bones if b.startswith((*legs, "foot", "ball"))], 0.5)
        used, part = np.unique(figure.quads[on[figure.quads].all(axis=1)], return_inverse=True)
        below += [_even(v[used], part.reshape(-1, 4)), (worn, q)]
    u, v, quads = _grid((x - 0.80, y + 0.14), (x + 0.40, y + 0.70), 0.015)
    co = np.stack([u, v, np.full(u.shape, z + 0.22) + 0.02 * fbm(u / 0.2, v / 0.2, seed + 70, 3)], axis=-1).reshape(-1, 3)
    trees = [BVHTree.FromPolygons(a.tolist(), [tuple(f) for f in b]) for a, b in below]
    pins = np.zeros(len(co), bool)
    for k in np.flatnonzero(co[:, 1] < y + 0.25):
        hits = [t.ray_cast(Vector((co[k, 0], co[k, 1], z + 0.5)), Vector((0, 0, -1)), 0.45)[0] for t in trees]
        high = [h.z for h in hits if h is not None]
        if high:
            co[k, 2], pins[k] = max(high) + 0.010, True
    share = np.stack([(u - u[0, 0]) / np.ptp(u), (v - v[0, 0]) / np.ptp(v)], axis=-1).reshape(-1, 2)
    flat = np.array((0.25, 0.24)) + share * (0.68, 0.41)  # inside the photographed cloth
    co = _fall(co, quads, (*below, bench), 65, mass=0.6, stiff=12.0, bend=0.006, shrink=-0.16, pins=pins)
    for part in below:  # wet through, it takes the shape of the knees
        co = _cling(co, quads, part, 0.007, 0.075)
    for part in below:
        co = _outside(co, part, 0.011, above=True)
    co = _hem(co, quads, 8)
    wet = np.clip(0.6 + 1.3 * (fbm(share[:, 0] * 4, share[:, 1] * 4, seed + 71, 3) - 0.45), 0, 1)
    lap = _object(name + "_battaniye", collection, co, quads, flat, {"islak": wet}, blanket_material())
    _thicken(lap, 0.008)
    made.append(lap)
    for o in made:
        o["claude_scene"] = TAG
    return made


def _hem(co, quads, rounds=14):
    """A cut edge run smooth: the border's steps are drawn out along it."""
    sides = np.sort(np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)]), axis=1)
    edge, count = np.unique(sides, axis=0, return_counts=True)
    edge = edge[count == 1]
    number = np.zeros(len(co))
    np.add.at(number, edge.ravel(), 1)
    rim = number == 2
    for _ in range(rounds):
        total = np.zeros_like(co)
        np.add.at(total, edge[:, 0], co[edge[:, 1]])
        np.add.at(total, edge[:, 1], co[edge[:, 0]])
        co = np.where(rim[:, None], 0.5 * co + 0.5 * total / np.maximum(number, 1)[:, None], co)
    return co


def _outside(co, body, gap, above=False):
    """Nothing of the body stands through its clothes. above: the cloth lies over it, so it is only
    pushed up and to the front, never out under a thigh (that tore it open between the knees)."""
    tree = BVHTree.FromPolygons(np.asarray(body[0]).tolist(), [tuple(q) for q in body[1]])
    out = co.copy()
    for k, p in enumerate(co):
        hit, normal, _, _ = tree.find_nearest(Vector(p), 0.05)
        if hit is not None and (Vector(p) - hit).dot(normal) < gap and (not above or normal.z + normal.y > 0.2):
            out[k] = hit + normal * gap
    return out


def _over(co, quads, body, thing, gap):
    """Cloth lifted off its body over a thing that lies between them (his hand on her shoulder)."""
    trees = [BVHTree.FromPolygons(np.asarray(a).tolist(), [tuple(q) for q in b]) for a, b in (body, thing)]
    lift = np.zeros(len(co))
    way = np.zeros_like(co)
    for k, p in enumerate(co):
        hit, normal, _, _ = trees[0].find_nearest(Vector(p), 0.08)
        if hit is None:
            continue
        way[k] = normal
        top = trees[1].ray_cast(Vector(p) + normal * 0.05, -normal, 0.05 + gap)[0]
        if top is not None:
            lift[k] = max(0.0, (top - Vector(p)).dot(normal) + gap)
    need, count = lift.copy(), np.zeros(len(co))
    np.add.at(count, quads.ravel(), 1)
    for _ in range(6):  # it falls off round the thing, no step
        total = np.zeros(len(co))
        for k in range(4):
            np.add.at(total, quads[:, k], (lift[quads].sum(axis=1) - lift[quads[:, k]]) / 3)
        lift = np.maximum(need, total / np.maximum(count, 1))
    return co + way * lift[:, None]


def _cling(co, quads, body, gap, reach):
    """Wet cloth drawn to the body it lies near: the nearer, the closer, smoothly."""
    tree = BVHTree.FromPolygons(np.asarray(body[0]).tolist(), [tuple(q) for q in body[1]])
    move = np.zeros_like(co)
    for k, p in enumerate(co):
        hit, normal, _, far = tree.find_nearest(Vector(p), reach)
        if hit is not None and (Vector(p) - hit).dot(normal) > 0:
            move[k] = (np.array(hit + normal * gap) - p) * smooth_step(reach, 0.35 * reach, far)
    count = np.zeros(len(co))
    np.add.at(count, quads.ravel(), 1)
    for _ in range(5):
        total = np.zeros_like(co)
        for k in range(4):
            np.add.at(total, quads[:, k], (move[quads].sum(axis=1) - move[quads[:, k]]) / 3)
        move = 0.4 * move + 0.6 * total / np.maximum(count, 1)[:, None]
    return co + move


def _joined(first, rest):
    """The quads of several meshes after one another, the first one's and then the rest's."""
    out, count = [np.asarray(first[1])], len(first[0])
    for v, q in rest:
        out.append(np.asarray(q) + count)
        count += len(v)
    return np.concatenate(out)
