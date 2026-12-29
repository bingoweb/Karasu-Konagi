"""D2: the dead of the forest, standing with their backs turned (docs/HIKAYE.md, docs/ODALAR.md D2).

For seventy years the house washed the dead and let the water run to the lake. The washed stand among
the trees and look the other way. Six of them, so that a crowd can be set out of them:

  bagli   the shroud is still tied over the crown, at the neck and at the waist; only the feet are bare
  dusmus  the shroud has slipped to the hips; the bare back is livid from lying on the washing slab, and the
          iron that held him upright for the family's photograph is still clamped to his nape and his waist
  sacli   a woman; the shroud is wound under her arms, her wet hair hangs down to the waist
  yasli   an old man, bent, the shroud tied at his neck, the bare skull bowed
  kuru    an old man starved to the bone, his jaw tied shut with a strip of cotton, a torn shroud round the hips
  kuru_kadin  an old woman as thin as he is, the shroud wound under her arms, her long hair over her back

What is bare of them is a corpse's: livid, wasted, muddy, never posed, never dwelt on.

The bodies are figur.py's anatomy, the bones under the bare ones a real skeleton (kemik.py), the shrouds cloth simulations, and every surface is a scan or a
photograph (mezarlik.py, sac.py), every movement a recording of a real person (hareket.py). Each one is baked to a single mesh that stands on z = 0 and looks to -y,
and hangs on a whole skeleton of 53 bones with the actions a game engine can blend (see actions()).
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.figur import SKIN, Figure, _asset
from sahne.hareket import exp, stance, standing, walking
from sahne.kemik import draw_in, lay, waste
from sahne.koyluler import _follow, _head_things
from sahne.kursu import _math, _mix, _nodes, _ramp, _scans, _tone
from sahne.mezarlik import DUST, WET, shroud_material
from sahne.ortak import fbm, smooth_step
from sahne.sac import Strips, _ease, _lock
from sahne.sac import material as hair_material
from sahne.zehra import _dense, _even, _fall, _normals, _object, _thicken

AROUND, CELL = 150, 0.016
RUST = "rust_coarse_01"

# the washer crossed the hands over the belly before the cloth was wound
FOLD = {"upperarm_l": (0.16, 0.06, -1), "lowerarm_l": (-0.55, -0.62, -0.50), "hand_l": (-0.9, -0.15, -0.25),
        "upperarm_r": (-0.16, 0.06, -1), "lowerarm_r": (0.55, -0.66, -0.42), "hand_r": (0.9, -0.15, -0.2)}

# The stance is a real person's (clip); pose says only what death and the washer added to it.
DEAD = {
    "bagli": {"body": "orman_adam", "top": None, "ties": ("over", "neck", "waist", "knee"), "hair": None, "clip": "77_02",
              "pose": {**FOLD, "neck_01": (0.03, -0.40, 0.9), "head": (0.06, -0.55, 0.8)}},
    "dusmus": {"body": "yontma_adam", "top": "hips", "ties": (), "lean": 0.5, "hair": (1100, 0.05, 0.12), "clip": "111_28", "arms": "137_15",
               "pose": {"neck_01": (0.08, -0.55, 0.8), "head": (0.16, -0.75, 0.62)}},
    "sacli": {"body": "yontma_kadin", "top": "chest", "ties": ("waist",), "hair": (2300, 0.42, 0.88), "clip": "77_02",
              "pose": {**FOLD, "neck_01": (-0.04, -0.35, 0.9), "head": (-0.14, -0.50, 0.85)}},
    "yasli": {"body": "orman_koylu", "top": "neck", "ties": ("neck", "waist"), "hair": None, "clip": "137_33",
              "pose": {**FOLD, "spine_02": (0.02, -0.16, 1), "spine_03": (0.02, -0.34, 1), "neck_01": (0.03, -0.75, 0.7),
                       "head": (0.05, -0.95, 0.45)}},
    "kuru": {"body": "yontma_kuru", "top": "hips", "ties": (), "lean": 1.0, "hair": (900, 0.03, 0.08), "clip": "137_15",
             "pose": {"spine_03": (0.05, -0.22, 1), "neck_01": (0.12, -0.55, 0.8), "head": (0.26, -0.62, 0.75)}},
    "kuru_kadin": {"body": "yontma_kadin_kuru", "top": "chest", "ties": ("waist",), "lean": 0.9, "hair": (2000, 0.22, 0.46), "clip": "137_33",
                   "arms_out": True, "narrow": 0.16, "pose": {"spine_03": (-0.04, -0.18, 1), "neck_01": (-0.08, -0.60, 0.8), "head": (-0.20, -0.75, 0.65)}},
}


def _levels(figure, body):
    """The heights the cloth is tied or held at."""
    neck, head = figure.at("neck_01"), figure.at("head")
    hip = 0.5 * (figure.at("thigh_l") + figure.at("thigh_r"))
    crown = body[:, 2].max()
    arm = 0.5 * (figure.at("upperarm_l") + figure.at("upperarm_r"))
    return {"over": crown + 0.045, "knee": figure.at("calf_l")[2] + 0.04, "neck": 0.45 * neck[2] + 0.55 * head[2], "waist": hip[2] + 0.17, "hips": hip[2] + 0.19,
            "chest": arm[2] - 0.055, "crown": crown}


def _wrap(body, at, kind, seed, armless):
    """The cloth before it falls: level rings round the body, loose and pleated, drawn in at its ties."""
    if kind["top"] in ("hips", "neck") or kind.get("arms_out"):  # the arms hang outside the cloth that slipped down, the bowed chin over its collar
        body = armless
    top = at["over"] + 0.085 if kind["top"] is None else at[kind["top"]] + (0.05 if kind["top"] == "neck" else 0.0)
    z = np.arange(0.03, top, CELL)
    fine = np.linspace(0, math.tau, 72, endpoint=False)
    ways = np.stack([np.cos(fine), np.sin(fine)])
    angle = np.linspace(0, math.tau, AROUND, endpoint=False)
    turn = np.cos(angle[:, None] - fine[None])
    middle, reach = np.zeros((len(z), 2)), np.zeros((len(z), 72))
    for k, h in enumerate(z):
        ring = body[np.abs(body[:, 2] - min(h, at["crown"] - 0.02)) < 0.03][:, :2]
        middle[k] = (ring.min(axis=0) + ring.max(axis=0)) / 2
        reach[k] = ((ring - middle[k]) @ ways).max(axis=0)
    for _ in range(3):  # no step from one ring to the next
        middle = np.vstack([middle[:1], (middle[:-2] + middle[1:-1] + middle[2:]) / 3, middle[-1:]])
        reach = np.vstack([reach[:1], np.maximum(reach[1:-1], (reach[:-2] + reach[1:-1] + reach[2:]) / 3), reach[-1:]])
    out = np.zeros((len(z), AROUND, 3))
    ties = [at[t] for t in kind["ties"]] + ([top] if kind["top"] in ("hips", "chest") else [])
    for k, h in enumerate(z):
        pull = max((math.exp(-((h - t) / 0.045) ** 2) for t in ties), default=0.0)
        r = np.where(turn > 0.15, (reach[k] + 0.020 - 0.014 * pull) / np.maximum(turn, 0.15), 9.0).min(axis=1)
        pleat = fbm(angle * 4.2, np.full(AROUND, h * 1.1), seed, 3) - 0.5
        r = r * (1.0 + (1 - 0.85 * pull) * (0.07 + 0.09 * np.sin(13 * angle + 10 * pleat + 1.2 * h) * (0.5 + abs(pleat))))
        if h > at["crown"] - 0.02:  # the bunch over the crown, its end open like a cut flower
            over = h - at["over"]
            r = np.full(AROUND, 0.022 + 0.9 * max(over, 0) * (0.5 + 0.5 * abs(np.sin(3.5 * angle))) + 0.09 * smooth_step(0, 0.09, -over))
            r = r * (1 + 0.25 * np.sin(9 * angle + seed))
        out[k] = np.stack([middle[k, 0] + r * np.cos(angle), middle[k, 1] + r * np.sin(angle), np.full(AROUND, h)], axis=1)
    held = np.zeros((len(z), AROUND), bool)
    for t in ties:
        held[int(np.argmin(np.abs(z - t)))] = True
    if kind["top"] in ("hips", "chest", "neck"):  # nobody wound it straight: the rim sags to one side and rolls over
        rim = smooth_step(top - 0.45, top, z)[:, None]
        sag = {"hips": 0.05, "chest": 0.03, "neck": 0.03}[kind["top"]]
        wave = sag * np.sin(angle + 0.9 * seed) + 1.1 * sag * (fbm(angle * 2.6, np.full(AROUND, seed * 1.7), seed, 3) - 0.5)
        wave = wave * np.minimum(np.minimum(angle, math.tau - angle) / 0.5, 1)  # the ring closes
        out[:, :, 2] += rim * (wave - 0.4 * sag)[None]
    n = len(z)
    a = (np.arange(n - 1)[:, None] * AROUND + np.arange(AROUND)).ravel()
    b = (np.arange(n - 1)[:, None] * AROUND + (np.arange(AROUND) + 1) % AROUND).ravel()
    return out.reshape(-1, 3), np.stack([a, b, b + AROUND, a + AROUND], axis=1), held.ravel(), angle, z


def _soak(co, quads, tree, hold, rounds=6):
    """Wet cotton draws to the skin, unevenly; its folds stay whole because the pull is eased along the cloth."""
    pull, near_by = np.zeros_like(co), np.ones(len(co))
    for k, q in enumerate(co):
        near, normal, _, far = tree.find_nearest(Vector(q), 0.12)
        if near is not None:
            near_by[k] = far
            pull[k] = (np.array(near + normal * 0.006) - q) * hold[k] * (1 - (far / 0.12) ** 2)
    count = np.zeros(len(co))
    np.add.at(count, quads.ravel(), 2.0)
    for _ in range(rounds):
        total = np.zeros_like(co)
        for j in range(4):
            np.add.at(total, quads[:, j], pull[quads[:, (j + 1) % 4]] + pull[quads[:, (j + 3) % 4]])
        pull = 0.5 * pull + 0.5 * total / count[:, None]
    co = co + pull
    for k, q in enumerate(co):
        near, normal, _, _ = tree.find_nearest(Vector(q), 0.05)
        if near is not None and (Vector(q) - near).dot(normal) < 0.005:
            co[k] = near + normal * 0.005
    return co, near_by


def _scalp(figure, body, crown):
    """How deep inside the hairline every point of the skin lies (below 0: no hair grows there)."""
    head = figure.part(["head"], 0.9)
    crown = np.array(crown, float) / np.linalg.norm(crown)
    back = np.array((0.0, 1.0, 0.0)) - crown * crown[1]
    back /= np.linalg.norm(back)
    up, behind = body @ crown, body @ back
    lo, hi = up[head].min(), up[head].max()
    front, rear = behind[head].min(), behind[head].max()
    up, behind = 2 * (up - lo) / (hi - lo) - 1, 2 * (behind - front) / (rear - front) - 1
    return np.where(head, 0.6 * up + 1.0 * behind + 0.30, -1.0)


def _hang_hair(collection, figure, body, trees, count, short, long, seed, name, crown, eye=None, ahead=0.25, drift=0.07, clings=0.0):
    """Wet hair: it lies close on the skull, falls where the skull falls away, over the nape, the back and the
    face, and gathers into tails of uneven length. eye: where it has parted, so that one eye looks out. ahead,
    drift: how it leaves the skull and how it hangs, to the back (above 0) or over the face; clings: how much the wet
    skin draws it back where it would stand off; a hand's breadth on, long hair lets go of the skull again."""
    rng = np.random.default_rng(seed)
    grows = np.flatnonzero(_scalp(figure, body, crown) > 0)
    quads = figure.quads[np.isin(figure.quads, grows).all(axis=1)]  # roots spread evenly over the skin, not over its points
    area = np.linalg.norm(np.cross(body[quads[:, 2]] - body[quads[:, 0]], body[quads[:, 3]] - body[quads[:, 1]]), axis=1)
    at = rng.choice(len(quads), count, p=area / area.sum())
    a, b = rng.random((2, count, 1))
    c = body[quads[at]]
    roots = (c[:, 0] * (1 - a) + c[:, 1] * a) * (1 - b) + (c[:, 3] * (1 - a) + c[:, 2] * a) * b
    tails = rng.uniform(short, long, 40)
    strips, step = Strips(), 0.015
    for k, root in enumerate(roots):
        tail = int((math.atan2(root[0], root[1] - body[grows, 1].mean()) / math.tau + 0.5) * 26) + int(rng.integers(3))
        length = tails[tail % 40] * (1.0 - 0.45 * rng.random() ** 2.5)
        here, lift = root.copy(), 0.0025 + 0.0075 * rng.random()
        way = np.array((0.12 * np.sign(root[0]) + rng.normal(0, 0.12), ahead, 0.0))
        path = [root.copy()]
        for s in range(round(length / step)):
            d = s * step
            hold = clings * min(1.0, max(0.0, (0.14 - d) / 0.06))
            aim = np.array((0.05 * math.sin(1.7 * tail + 5 * d) - 1.6 * here[0] * (d > 0.12), drift, -1.0))  # wet, it draws together
            way = 0.70 * way + 0.30 * aim
            for tree in trees:  # along the skull and the shoulders, never through them
                near, face, _, _ = tree.find_nearest(Vector(here), 0.06)
                if near is not None:
                    face = np.array(face)
                    way = way - min(0.0, way @ face) * face
                    short_of = lift * (1.0 - 0.65 * hold) - (here - np.array(near)) @ face
                    if short_of > 0 or hold:
                        here = here + face * short_of * (1.0 if short_of > 0 else hold)
            way = way / max(np.linalg.norm(way), 1e-6)
            here = here + way * step
            path.append(here.copy())
        path = np.array(path)
        if len(path) < 4:
            continue
        if eye is not None and np.linalg.norm(path - eye, axis=1).min() < 0.030 and rng.random() < 0.93:
            continue
        _lock(strips, _ease(path, 2), rng.uniform(0.0014, 0.0040), rng.uniform(0.0004, 0.0012), 3, rng, seed + k, spread=0.35)
    obj = bpy.data.objects.new(name, strips.mesh(name))
    obj.data.materials.append(hair_material())
    collection.objects.link(obj)
    return obj


def wet_skin():
    """An old man's photographed skin, washed and left standing in the rain: drained, livid where the blood sank
    (morluk), the veins come up in it like roots, pores and creases in relief, water lying on it, mud at the feet."""
    name = "Sahne_Orman_Derisi"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]

    def laid(k):
        return make("VectorMath", {0: uv, 1: (k, k, k)}, operation="MULTIPLY").outputs[0]

    photo = make("TexImage", {"Vector": uv}, image=bpy.data.images.load(str(SKIN), check_existing=True)).outputs["Color"]
    skin = make("HueSaturation", {"Saturation": 0.38, "Value": 0.76, "Color": photo}).outputs["Color"]
    skin = _tone(make, skin, (0.82, 0.94, 0.96))
    cloud = make("TexNoise", {"Vector": laid(9.0), "Detail": 8.0, "Roughness": 0.65}).outputs["Fac"]
    skin = _mix(make, _ramp(make, cloud, 0.42, 0.72, 0.0, 0.55), skin, _tone(make, skin, (0.62, 0.70, 0.50)))  # going off
    livid = make("Attribute", attribute_name="morluk").outputs["Fac"]
    fine = make("TexNoise", {"Vector": laid(60.0), "Detail": 6.0, "Roughness": 0.7}).outputs["Fac"]
    sunk = _ramp(make, _math(make, "ADD", livid, _math(make, "MULTIPLY", _math(make, "SUBTRACT", fine, 0.5), 0.9)), 0.15, 0.95, 0.0, 0.92)
    skin = _mix(make, sunk, skin, _tone(make, skin, (0.33, 0.235, 0.34)))
    # The veins: where two folds of a bent noise meet, thin, broken, most of all at the edge of the livid skin.
    bent = make("TexNoise", {"Vector": laid(7.0), "Detail": 3.0, "Roughness": 0.5, "Distortion": 1.6}).outputs["Fac"]
    ridge = _math(make, "ABSOLUTE", _math(make, "SUBTRACT", bent, 0.5))
    vein = _math(make, "MULTIPLY", _ramp(make, ridge, 0.0, 0.016, 1.0, 0.0), _ramp(make, cloud, 0.40, 0.60, 0.0, 0.6))
    skin = _mix(make, vein, skin, _tone(make, skin, (0.42, 0.40, 0.50)))
    mud, mud_rough, _ = _scans(nt, make, WET, laid(4.0))
    film = _scans(nt, make, DUST, laid(7.0))[0]
    skin = _mix(make, _ramp(make, make("RGBToBW", {"Color": film}).outputs["Val"], 0.10, 0.26, 0.0, 0.35), skin, _tone(make, film, (0.6, 0.6, 0.55)))
    # Between the wet locks the scalp is dark with hair of its own.
    skin = _mix(make, _ramp(make, make("Attribute", attribute_name="sac_dibi").outputs["Fac"], 0.0, 0.30, 0.0, 0.94), skin, (0.011, 0.009, 0.008, 1.0))
    cling = _ramp(make, _math(make, "ADD", make("Attribute", attribute_name="camur").outputs["Fac"],
                              _math(make, "MULTIPLY", make("RGBToBW", {"Color": mud}).outputs["Val"], 1.4)), 0.60, 0.95)
    colour = _mix(make, cling, skin, _tone(make, mud, (0.62, 0.56, 0.50)))
    pores = make("TexVoronoi", {"Vector": laid(900.0)}).outputs["Distance"]
    height = _math(make, "ADD", _math(make, "MULTIPLY", make("RGBToBW", {"Color": photo}).outputs["Val"], 0.9),
                   _math(make, "ADD", _math(make, "MULTIPLY", pores, 0.22), _math(make, "MULTIPLY", vein, 0.35)))
    grain = make("Bump", {"Strength": 0.75, "Distance": 0.0011, "Height": height})
    # Water stands on it in patches and beads: there it mirrors, between them it is dull.
    film_of = make("TexNoise", {"Vector": make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (95.0, 95.0, 60.0)},
                                               operation="MULTIPLY").outputs[0], "Detail": 5.0}).outputs["Fac"]
    wet = _ramp(make, film_of, 0.56, 0.70)
    rough = _mix(make, cling, _mix(make, wet, (0.66, 0.66, 0.66, 1.0), (0.34, 0.34, 0.34, 1.0)), mud_rough)
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Normal": grain.outputs["Normal"],
                                   "Subsurface Weight": 0.07, "Subsurface Radius": (0.9, 0.45, 0.35), "Subsurface Scale": 0.005,
                                   "Specular IOR Level": 0.5, "Coat Weight": _math(make, "MULTIPLY", wet, 0.30), "Coat Roughness": 0.22})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    mat.diffuse_color = (0.5, 0.5, 0.45, 1.0)
    return mat


def _pipe(path, radius, around=10, closed=False):
    """A round bar along path: (points, quads, uv per corner in metres)."""
    path = np.asarray(path, float)
    n = len(path)
    along = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0) if closed else np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    ref = np.where(np.abs(along[:, 2:3]) > 0.9, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)))
    side = np.cross(along, ref)
    side /= np.linalg.norm(side, axis=1)[:, None]
    top = np.cross(side, along)
    a = np.linspace(0, math.tau, around, endpoint=False)
    radius = np.broadcast_to(radius, (n,))
    co = path[:, None] + radius[:, None, None] * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * top[:, None])
    i, j = np.meshgrid(np.arange(n if closed else n - 1), np.arange(around), indexing="ij")
    i, j, k, m = i.ravel(), j.ravel(), ((i + 1) % n).ravel(), ((j + 1) % around).ravel()
    quads = np.stack([i * around + j, i * around + m, k * around + m, k * around + j], axis=1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    step = far[-1] / max(n - 1, 1)
    u = np.stack([j, j + 1, j + 1, j], axis=1) / around * math.tau * float(radius.mean())
    v = np.stack([far[i], far[i], far[i] + step, far[i] + step], axis=1)
    return co.reshape(-1, 3), quads, np.stack([u, v], axis=-1)


def _strip(collection, ring, name, seed):
    """A twisted strip of cotton wound twice round the cloth where it is drawn in, its ends hanging."""
    ring = ring[::3]
    middle = ring.mean(axis=0)
    n = len(ring)
    path = []
    for k in range(2 * n + 1):
        p = ring[k % n]
        out = (p - middle) * (1, 1, 0)
        path.append(p + out / max(np.linalg.norm(out), 1e-6) * 0.003 + np.array((0, 0, 0.011 * math.sin(k / n * math.pi + seed))))
    end = path[-1]
    for k in range(1, 16):  # the loose end
        path.append(end + np.array((0.006 * math.sin(k * 0.6), 0.010, -0.013 * k)))
    path = _ease(np.array(path), 2)
    co, quads, uv = _pipe(path, 0.0045 + 0.0022 * (fbm(np.arange(len(path)) * 0.9, np.zeros(len(path)), seed, 3) - 0.3), 9)
    return _object(name, collection, co, quads, uv, {"islak": np.full(len(co), 0.9), "emme": np.full(len(co), 0.35)},
                   shroud_material("Sahne_Orman_Kefeni", (0.50, 0.54, 0.56), 0.40))


def iron_material():
    """Old wrought iron, rusted through in the wet: the rust is a scan."""
    mat = bpy.data.materials.get("Sahne_Orman_Demiri")
    if mat:
        return mat
    mat = bpy.data.materials.new("Sahne_Orman_Demiri")
    nt, make = _nodes(mat)
    at = make("VectorMath", {0: make("UVMap", uv_map="UVMap").outputs["UV"], 1: (7.0, 7.0, 7.0)}, operation="MULTIPLY").outputs[0]
    colour, rough, bend = _scans(nt, make, RUST, at)
    bsdf = make("BsdfPrincipled", {"Base Color": _tone(make, colour, (0.42, 0.46, 0.50)), "Roughness": rough, "Metallic": 0.35,
                                   "Normal": make("NormalMap", {"Color": bend, "Strength": 1.5}).outputs["Normal"]})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    mat.diffuse_color = (0.12, 0.06, 0.04, 1.0)
    return mat


def _iron(collection, figure, body, tree, name):
    """The photographer's iron: a bar up the spine, a fork that grips the nape, a hoop round the waist."""
    spine = []
    hip, nape = figure.at("spine_01")[2] - 0.02, figure.at("neck_01")[2] + 0.055
    for h in np.linspace(hip, nape, 40):
        hit = tree.ray_cast(Vector((0.0, 1.0, h)), Vector((0, -1, 0)), 2.0)[0]
        spine.append((0.0, hit.y if hit else spine[-1][1], h))
    spine = np.array(spine)
    bar = spine.copy()
    lines = [(float(np.mean(gap)), tilt, top) for tilt in np.linspace(-0.7, 0.7, 141)
             for top in [np.max(spine[:, 1] - tilt * spine[:, 2])] for gap in [top + tilt * spine[:, 2] - spine[:, 1]]]
    _, tilt, top = min(lines)  # iron is straight, the back is not: it leans where it touches him at two places
    bar[:, 1] = top + tilt * bar[:, 2] + 0.003
    bar = np.stack([np.interp(np.linspace(0, 1, 160), np.linspace(0, 1, 40), bar[:, k]) for k in range(3)], axis=1)
    worn = fbm(bar[:, 2] * 45, bar[:, 2] * 0, 7, 4)
    limbs = figure.part([b for b in figure.bones if b.startswith(("upperarm", "lowerarm", "hand"))], 0.4)
    trunk = BVHTree.FromPolygons(body.tolist(), figure.quads[~limbs[figure.quads].any(axis=1)].tolist())
    parts = [_pipe(bar, 0.0095 + 0.0045 * worn, 14)]
    for h, reach, thick in ((hip + 0.03, math.tau, 0.0085), (nape - 0.012, 4.0, 0.0085)):  # the hoop, and the open fork
        centre = np.array((0.0, body[np.abs(body[:, 2] - h) < 0.015][:, 1].mean(), h))
        ring = []
        for a in np.linspace(math.pi / 2 - reach / 2, math.pi / 2 + reach / 2, 60):
            way = np.array((math.cos(a), math.sin(a), 0.0))
            hit = None
            for far in (0.17, 0.25):  # from just outside the trunk, so that the arm is not what it meets
                hit = hit or trunk.ray_cast(Vector(centre + way * far), Vector(-way), far)[0]
            ring.append((np.array(hit) if hit else centre + way * 0.1) + way * 0.005)
        ring = _ease(np.array(ring), 3)
        parts += [_pipe(ring, thick), _pipe(np.linspace(ring[30], (0.0, np.interp(h, bar[:, 2], bar[:, 1]), h), 5), 0.010)]
    co, quads, uv, count = [], [], [], 0
    for c, q, u in parts:
        co.append(c)
        quads.append(q + count)
        uv.append(u)
        count += len(c)
    return _object(name, collection, np.concatenate(co), np.concatenate(quads), np.concatenate(uv), None, iron_material())


def _tied_jaw(collection, figure, body, crown, name, seed):
    """The strip of cotton that the washer ties under the chin and over the crown, so that the mouth stays shut."""
    head = body[figure.part(["head"], 0.9)]
    crown = np.array(crown, float) / np.linalg.norm(crown)
    ahead = np.array((0.0, -1.0, 0.0)) + crown * crown[1]
    ahead /= np.linalg.norm(ahead)
    side, middle = np.cross(ahead, crown), (head.min(axis=0) + head.max(axis=0)) / 2
    slab = head[np.abs((head - middle) @ ahead - 0.012) < 0.016] - middle
    flat = np.stack([slab @ side, slab @ crown], axis=1)
    angle = np.linspace(0, math.tau, 150, endpoint=False)
    ways = np.linspace(0, math.tau, 72, endpoint=False)
    reach = (flat @ np.stack([np.cos(ways), np.sin(ways)])).max(axis=0)
    turn = np.cos(angle[:, None] - ways[None])
    r = np.where(turn > 0.15, (reach + 0.004) / np.maximum(turn, 0.15), 9.0).min(axis=1)
    ring = middle + 0.012 * ahead + (r * np.cos(angle))[:, None] * side + (r * np.sin(angle))[:, None] * crown
    return _strip(collection, np.roll(ring, -38, axis=0), name, seed)


def _tied_foot(collection, figure, body, name, seed):
    """What is left round one ankle of the strip that held the feet together."""
    foot = body[figure.part(["calf_r", "foot_r"], 0.5) & (np.abs(body[:, 2] - 0.095) < 0.012)]
    middle = foot.mean(axis=0)
    angle = np.linspace(0, math.tau, 150, endpoint=False)
    r = ((foot - middle)[:, :2] @ np.stack([np.cos(angle), np.sin(angle)])).max(axis=0)
    return _strip(collection, np.stack([middle[0] + r * np.cos(angle), middle[1] + r * np.sin(angle), np.full(150, 0.095)], axis=1), name, seed)


def _rig(collection, obj, figure, body, which, skin_from, hands_off):
    """figur.py's whole skeleton, down to the fingers, in the pose the body was baked in. The skin keeps its own
    weights (skin_from: its first vertex in the joined mesh); cloth and hair follow the nearest skin, iron the chest."""
    mesh = obj.data
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    use = np.ones(len(body), bool)
    if hands_off:  # the arms hang beside the cloth, not in it
        use = ~figure.part([b for b in figure.bones if b.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))], 0.3)
    points, share = body[use], figure.weights[use]
    tree = KDTree(len(points))
    for k, p in enumerate(points):
        tree.insert(p, k)
    tree.balance()
    cells, back = np.unique(np.round(co / 0.012).astype(int), axis=0, return_inverse=True)
    near = np.zeros((len(cells), share.shape[1]))
    for k, c in enumerate(cells * 0.012):
        got = tree.find_n(c, 24)
        w = np.array([1 / (g[2] + 0.02) for g in got])
        near[k] = (share[[g[1] for g in got]] * w[:, None]).sum(axis=0) / w.sum()
    near = near[back.ravel()]
    near[skin_from:skin_from + len(figure.deep)] = figure.deep
    kind, loops = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.loops), np.int32)
    mesh.polygons.foreach_get("material_index", kind)
    mesh.loops.foreach_get("vertex_index", loops)
    each = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_total", each)

    def made_of(material):
        k = mesh.materials.find(material)
        return np.unique(loops[np.repeat(kind == k, each)]) if k >= 0 else np.zeros(0, int)

    eye = np.eye(len(figure.bones))
    for inside in ("Sahne_Sutlu_Goz", "Sahne_Dis", "Sahne_Olu_Dil"):
        near[made_of(inside)] = eye[figure.bones.index("head")]
    own = made_of("Sahne_Gercek_Sac")  # a turn runs out along the hair's length instead of tearing it at the chin
    down = smooth_step(0.0, 0.24, figure.at("head")[2] - co[own, 2])[:, None]
    near[own] = (1 - down) * eye[figure.bones.index("head")] + down * eye[figure.bones.index("spine_03")]
    near[made_of("Sahne_Orman_Demiri")] = eye[figure.bones.index("spine_03")]  # iron does not bend, the neck turns in its fork
    small = np.partition(near, -4, axis=1)[:, -4][:, None]
    near = np.where(near >= np.maximum(small, 1e-3), near, 0)  # a game engine takes four bones a point
    near = np.round(near / near.sum(axis=1, keepdims=True) * 60) / 60
    for j, bone in enumerate(figure.bones):
        group = obj.vertex_groups.new(name=bone)
        for value in np.unique(near[:, j]):
            if value > 0:
                group.add(np.flatnonzero(near[:, j] == value).tolist(), float(value), "REPLACE")
    arm = bpy.data.armatures.new(f"ISKELET_{which}")
    rig = bpy.data.objects.new(f"ISKELET_{which}", arm)
    collection.objects.link(rig)
    with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[rig], selected_editable_objects=[rig]):
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for k, name in enumerate(figure.bones):
            bone = arm.edit_bones.new(name)
            way = figure.rot[k] @ (figure.end[k] - figure.start[k])
            bone.head = figure.now[k]
            bone.tail = figure.now[k] + (way if np.linalg.norm(way) > 0.005 else np.array((0, 0, 0.05)))
            if figure.parents[k] >= 0:
                bone.parent = arm.edit_bones[figure.bones[figure.parents[k]]]
            if name.startswith(("clavicle", "neck")):
                bone.inherit_scale = "NONE"  # the breath stays in the chest
        bpy.ops.object.mode_set(mode="OBJECT")
    obj.parent = rig
    bend = obj.modifiers.new("Iskelet", "ARMATURE")
    bend.object, bend.use_deform_preserve_volume = rig, True
    return rig


def actions(rig, figure, kind, seed):
    """What one of the dead does, 24 frames a second. OLU_soluk: a real person's waiting, two and a half times too
    slow, and a breath once in seven seconds. OLU_donus: the head in three pulls, as if somebody else turned it,
    then the shoulders. OLU_yuru (kuru only: the others' arms or legs are wound in): a real actor's walk of the dead, on the spot;
    its speed is in the action's "hiz"."""
    rng = np.random.default_rng(seed)
    which = rig.name.removeprefix("ISKELET_")
    rest = {b.name: np.array(b.matrix_local.to_3x3()) for b in rig.data.bones}

    def write(name, frames, turns, scales=None, move=None):
        """turns: bone -> a rotation vector (the world's axes, inside its parent) for each of frames."""
        act = bpy.data.actions.new(f"{name}_{which}")
        rig.animation_data_create().action = act
        for bone, v in turns.items():
            b, r, last = rig.pose.bones[bone], rest[bone], None
            for f, m in zip(frames, r.T @ exp(v) @ r, strict=True):
                q = Matrix(m.tolist()).to_quaternion()
                if last is not None:
                    q.make_compatible(last)
                b.rotation_quaternion = last = q
                b.keyframe_insert("rotation_quaternion", frame=f)
        for f, s in zip(frames, scales if scales is not None else [], strict=False):
            rig.pose.bones["spine_03"].scale = (1 + 0.016 * s, 1, 1 + 0.035 * s)
            rig.pose.bones["spine_03"].keyframe_insert("scale", frame=f)
        for f, m in zip(frames, move if move is not None else [], strict=False):
            rig.pose.bones["pelvis"].location = rest["pelvis"].T @ m
            rig.pose.bones["pelvis"].keyframe_insert("location", frame=f)
        act.use_fake_user = True
        for b in rig.pose.bones:
            b.rotation_quaternion, b.scale, b.location = (1, 0, 0, 0), (1, 1, 1), (0, 0, 0)
        return act

    loop, phase = 336, rng.uniform(0, math.tau)
    frames = np.arange(0, loop + 1, 4)
    clip = {b: v[frames] for b, v in standing(kind["clip"], loop).items()}
    t = frames / loop * math.tau
    breath = np.maximum(0.0, np.sin(2 * t + phase)) ** 3  # drawn, let go, then nothing for a long while
    none = np.zeros_like(t)
    clip["Root"] = np.stack([0.011 * np.sin(t + phase), 0.014 * np.sin(2 * t), none], axis=1)
    clip["spine_03"] = clip["spine_03"] + np.stack([-0.02 * breath, none, none], axis=1)
    clip["head"] = clip["head"] + np.stack([0.05 * breath, none, none], axis=1)
    out = write("OLU_soluk", frames, clip, breath)

    frames = np.arange(0, 125, 2)
    s = frames / 24.0
    pulls = sum(a * smooth_step(b, b + c, s) for a, b, c in ((0.28, 0.4, 0.35), (0.27, 1.5, 0.20), (0.45, 2.3, 1.1)))
    shake = 0.02 * np.sin(31 * s) * (np.exp(-6 * abs(s - 0.8)) + np.exp(-6 * abs(s - 1.75)) + np.exp(-3 * abs(s - 3.4)))
    late, none = smooth_step(2.2, 4.6, s), np.zeros_like(s)
    write("OLU_donus", frames, {
        "head": np.stack([-0.18 * late, 0.16 * pulls, 0.80 * pulls + shake], axis=1), "neck_01": np.stack([none, none, 0.55 * pulls], axis=1),
        "spine_03": np.stack([none, none, 0.42 * late], axis=1), "spine_01": np.stack([none, none, 0.22 * late], axis=1),
        "upperarm_l": np.stack([0.10 * late, none, none], axis=1), "upperarm_r": np.stack([-0.14 * late, none, none], axis=1)})
    if which == "kuru":
        turns, move, speed = walking("104_41", figure)
        frames = np.arange(0, len(move), 2)
        write("OLU_yuru", frames, {b: v[frames] for b, v in turns.items()}, move=move[frames])["hiz"] = speed
    rig.animation_data.action = out


def one(collection, which, seed=1):
    """One of the dead, baked to a mesh named OLU_<which>; returns the object."""
    kind = DEAD[which]
    figure = Figure(kind["body"])
    spins, arms = stance(kind["clip"], figure)
    if "arms" in kind:
        arms = stance(kind["arms"], figure)[1]
    if "lean" in kind:  # the recorded man is clothed and broad: on a wasted body dead arms fall closer
        arms = {b: np.array(a) * (0.45, 0.8, 1.0) for b, a in arms.items()}
    curl = {f"{finger}_0{k}_{s}": ((0.0, side, 0.0), a) for s, side in (("l", 1), ("r", -1)) for k, a in ((1, 0.22), (2, 0.30), (3, 0.2))
            for finger in ("index", "middle", "ring", "pinky")}  # dead fingers close a little
    body = figure.pose({**arms, **kind["pose"]}, curl, spins, firm=0.7)
    lift = np.array((0, 0, -body[:, 2].min()))
    centre = 0.5 * (figure.at("foot_l") + figure.at("foot_r")) * (1, 1, 0)
    body, figure.now = body + lift - centre, figure.now + lift - centre
    at = _levels(figure, body)
    if "lean" in kind:  # before the cloth, so that it falls over what is left of the hips
        bones = lay(figure)
        if "narrow" in kind:  # the sculptor's woman is young: her seat and her hips are not
            hip = np.clip(1.4 * figure.weights[:, [figure.bones.index(b) for b in ("pelvis", "spine_01", "thigh_l", "thigh_r")]] @ (1, 0.4, 0.8, 0.8), 0, 1)
            body[:, 0] -= kind["narrow"] * hip * (body[:, 0] - figure.at("pelvis")[0]) * smooth_step(0.35, 0.65, body[:, 2])
        body = body + _normals(body, figure.quads) * waste(body, _normals(body, figure.quads), figure.quads, figure, *bones, kind["lean"])[:, None]
    tree = BVHTree.FromPolygons(body.tolist(), figure.quads.tolist())
    parts, trees = [], [tree]
    if kind["top"] != "yok":
        cloth, quads, held, angle, z = _wrap(body, at, kind, seed, body[~figure.part(
            ["head"] if kind["top"] == "neck" else
            [b for b in figure.bones if b.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))], 0.3)])
        under = _even(body, figure.quads)
        floor = (np.array(((-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)), float), np.array(((0, 1, 2, 3),)))
        cloth = _fall(cloth, quads, (under, floor), 50, mass=0.5, stiff=14.0, bend=0.006, shrink=-0.05, pins=held)
        ring, high = np.tile(angle, len(z)), np.repeat(z, AROUND)
        stick = np.clip(0.42 + 1.6 * (fbm(ring * 1.6, high * 3.0, seed + 5, 3) - 0.35), 0, 0.96)
        if "lean" in kind:  # below the hips it hangs straight down and does not draw the body under it
            stick = stick * (1 - 0.95 * smooth_step(at["waist"] + 0.02, at["waist"] - 0.05, high))
        stick = np.maximum(stick, 0.92 * np.max([np.exp(-((high - at[t]) / 0.05) ** 2) for t in (*kind["ties"], *([kind["top"]] if kind["top"] else ()))], axis=0))
        cloth, far = _soak(cloth, quads, tree, stick * (high < at["crown"]))
        wet = fbm(ring * 2, high * 5, seed + 6, 3)
        masks = {"islak": np.clip(0.30 + 1.2 * (wet - 0.4) + 0.6 * smooth_step(0.6, 0.0, high), 0, 1),
                 "emme": smooth_step(0.60, 0.05, high + 0.5 * (wet - 0.5)), "camur": 0.75 * smooth_step(0.32, 0.0, high + 0.35 * (wet - 0.5)),
                 "ten": smooth_step(0.5, 0.9, stick) * (far < 0.05)}
        girth = 2.0
        uv = np.stack([ring / math.tau * girth, high], axis=1)[quads]
        seam = np.ptp(uv[..., 0], axis=1) > girth / 2
        uv[seam, :, 0] = np.where(uv[seam, :, 0] < girth / 2, uv[seam, :, 0] + girth, uv[seam, :, 0])
        shroud = _object(f"_{which}_kefen", collection, cloth, quads, uv, masks, shroud_material("Sahne_Orman_Kefeni", (0.50, 0.54, 0.56), 0.40))
        _thicken(shroud, 0.0022)
        parts.append(shroud)
        trees.append(BVHTree.FromPolygons(cloth.tolist(), quads.tolist()))

    # The skin: livid on the back, where the blood sank while it lay on the slab, pale where the bones pressed.
    v, q, skin_uv, (hairy, *deep) = _dense(body, figure.quads, figure.uv, (_scalp(figure, body, kind["pose"]["head"]), *figure.weights.T), 2 if f"{kind['body']}_ince" in _asset() else 1)
    n, figure.deep = _normals(v, q), np.stack(deep, axis=1)
    if f"{kind['body']}_ince" in _asset():  # what the sculptor saw that our mesh is too coarse for
        v = v + n * _asset()[f"{kind['body']}_ince"].astype(np.float64)[:, None]
        n = _normals(v, q)
    if "lean" in kind:
        hands = [k for k, b in enumerate(figure.bones) if b.startswith(("upperarm", "lowerarm", "hand"))]
        drawn = draw_in(v, n, q, figure, *bones, kind["lean"])
        drawn = np.where((v[:, 2] < at[kind["top"]] + 0.04) & (figure.deep[:, hands].sum(axis=1) < 0.3), np.minimum(drawn, -0.003), drawn)
        v = v + n * drawn[:, None]  # under the shroud it only sinks: bone never comes through cloth
        n = _normals(v, q)
    blotch = fbm(v[:, 0] * 9, v[:, 2] * 9, seed + 9, 4)
    blades = np.minimum(np.linalg.norm(v[:, None, ::2] - figure.now[[figure.bones.index(f"clavicle_{s}") for s in "lr"]][None, :, ::2]
                                       * (1.9, 1.0) + (0, 0.14), axis=2).min(axis=1) / 0.075, 1.0)
    livid = np.clip(smooth_step(-0.1, 0.7, n[:, 1]) * (0.15 + 3.2 * (blotch - 0.34)) * (0.25 + 0.75 * blades), 0, 1)
    livid = np.maximum(livid, 0.8 * smooth_step(0.45, 0.0, v[:, 2]))  # and where it sank since they stood up
    hung = sum(figure.deep[:, figure.bones.index(b)] for b in figure.bones if b.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")))
    fore = figure.deep[:, figure.bones.index("lowerarm_l")] + figure.deep[:, figure.bones.index("lowerarm_r")]
    livid = np.maximum(livid, np.clip(0.95 * hung + 0.55 * fore * smooth_step(0.30, 0.65, blotch), 0, 1) * (0.55 + 0.45 * blotch))  # the hands hang lowest
    mud = 0.8 * smooth_step(0.22, 0.0, v[:, 2] + 0.2 * (blotch - 0.5))
    skin = _object(f"_{which}_deri", collection, v, q, skin_uv, {"morluk": livid, "camur": mud,
                   "sac_dibi": hairy if kind["hair"] else np.zeros(len(v))}, wet_skin())
    parts.append(skin)
    eye = None
    if f"{kind['body']}_goz" in _asset() and f"{kind['body']}_agiz" in _asset():  # the drowned faces: milky eyes, the mouth open
        eye = _follow(figure, body, _asset()[f"{kind['body']}_goz"][:1, :3])[0]
        parts += _head_things(collection, figure, body, lambda p: p, kind["body"], f"_{which}")
    for t in kind["ties"]:  # the strip torn off the shroud's own edge that ties it
        k = int(np.argmin(np.abs(z - at[t])))
        ring_at = cloth[k * AROUND:(k + 1) * AROUND]
        parts.append(_strip(collection, ring_at, f"_{which}_bag_{t}", seed))
    if which == "dusmus":
        iron = _iron(collection, figure, body, tree, f"_{which}_demir")
        parts.append(iron)
        bar = BVHTree.FromPolygons([p.co for p in iron.data.vertices], [p.vertices for p in iron.data.polygons])
        for k in np.flatnonzero(v[:, 2] > 0.8):  # it has bitten into him
            near, _, _, far = bar.find_nearest(Vector(v[k]), 0.022)
            if near is not None:
                livid[k] = max(livid[k], 1.25 - far / 0.022 * 0.6)
                if far < 0.012:
                    skin.data.vertices[k].co = Vector(v[k]) - Vector(n[k]) * 0.004 * (1 - far / 0.012)
        skin.data.attributes["morluk"].data.foreach_set("value", livid.astype(np.float32))
    if which.startswith("kuru"):
        parts.append(_tied_foot(collection, figure, body, f"_{which}_ayak_bagi", seed))
        if which == "kuru":
            parts.append(_tied_jaw(collection, figure, body, kind["pose"]["head"], f"_{which}_cene_bagi", seed))
    if kind["hair"]:
        parts.append(_hang_hair(collection, figure, body, trees, *kind["hair"], seed + 20, f"_{which}_sac", kind["pose"]["head"], eye))

    dg = bpy.context.evaluated_depsgraph_get()
    baked, skin_from = [], 0
    for p in parts:
        ob = bpy.data.objects.new(p.name + "_d", bpy.data.meshes.new_from_object(p.evaluated_get(dg)))
        collection.objects.link(ob)
        if p is skin:
            skin_from = sum(len(b.data.vertices) for b in baked)
        baked.append(ob)
        old = p.data
        bpy.data.objects.remove(p)
        bpy.data.meshes.remove(old)
    with bpy.context.temp_override(active_object=baked[0], selected_editable_objects=baked, selected_objects=baked):
        bpy.ops.object.join()
    done = baked[0]
    done.name = done.data.name = f"OLU_{which}"
    thin = done.modifiers.new("seyrelt", "DECIMATE")  # a still copy for those who stand far in the trees
    thin.ratio = min(1.0, 45000 / len(done.data.polygons))
    far = bpy.data.meshes.new_from_object(done.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    far.name, far.use_fake_user = f"OLU_{which}_uzak", True
    done.modifiers.remove(thin)
    rig = _rig(collection, done, figure, body, which, skin_from, kind["top"] == "hips" or kind.get("arms_out", False))
    actions(rig, figure, kind, seed)
    print("OLU", which, len(done.data.polygons), "yuz, boy", round(at["crown"], 2), flush=True)
    return done


def build(path, kinds=None):
    """Those of kinds (all of them by default) into a library file the rough scene appends from."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    col = bpy.context.scene.collection
    made = [one(col, which, seed) for seed, which in enumerate(DEAD, 3) if which in (kinds or DEAD)]
    bpy.data.libraries.write(str(path), {*made, *(o.parent for o in made), *bpy.data.actions,
                                          *(bpy.data.meshes[f"{o.name}_uzak"] for o in made)}, fake_user=True, path_remap="ABSOLUTE")
    return made


if __name__ == "__main__":
    given = sys.argv[sys.argv.index("--") + 1:]
    build(given[0], given[1:])
