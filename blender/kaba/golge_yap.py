"""The drowned whose shadows stand in the empty shoes (docs/HIKAYE.md 3.10; docs/KAYNAKLAR.md, "Ölülerin ayakkabıları").

Eight of them, no two alike. Each stands as somebody really stood: trunk, arms and the way the hands hang are read from recordings of real people (hareket.py), the arms
turned out only as far as this body's own trunk asks. Of the shroud the lake has left them the innermost piece, the sleeveless shirt tied round the waist; it is wet and
hangs as wet cotton hangs (a cloth simulation, drawn to the skin where it touches). One has the whole cloth over the head still: a scan of somebody under a long veil. The
bride was never washed, so she has no shroud: she wears the velvet of her last evening, and she holds a hand out to the empty place. Only their shadow is ever drawn: a
shirt lets a part of the light through, who is in it none. Each is made twice: `egik`, the head bowed, and `kalkik`, the head raised. Nobody sees them raise it.

The bodies are figur.py's anatomy, some half-way to the skeleton. Metres, standing on z 0, facing -y, the feet left out because they are in the shoes; written as
golgeler.blend, one mesh each.

    blender -b --factory-startup -P blender/kaba/golge_yap.py -- <kaynak> [picture.png [name,name]]
"""
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
KAYNAK = Path(ARGS[0])
os.environ.setdefault("KARASU_KAYNAK", str(KAYNAK))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kaba import dosya
from sahne.figur import Figure, turn
from sahne.hareket import exp, log, stance, wrists
from sahne.orman_oluleri import _hang_hair, _soak
from sahne.ortak import fbm, smooth_step
from sahne.sac import Strips, _ease, _lock
from sahne.zehra import _dense, _even, _fall, _normals, _object

AROUND, CELL = 150, 0.016
BEND = 0.5  # how far the shirt keeps its folds
# where the visitor's left forearm points from the elbow, lifting the lantern: out, ahead and up; how far the lantern is turned then. From afar his elbow stays at
# his side, or its shadow would lie on the old man beside the empty place; near the fog arm and lantern would melt into his body: there he holds it up and out, away from himself.
# Last how many degrees the left and the right arm are turned in from where he held them for the scan: near the fog the right one hangs free, for the bride to take
REACHES = {"ziyaretci": ((0.50, -0.77, 0.40), 0.0, (2, 12)), "ziyaretci_yakin": ((0.62, -0.55, 0.50), 30.0, (-3, 0))}
FIST = (0.050, 0.046, 0.046)  # half as wide, deep and high as his closed hand is
ARMS = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
UP, SIDE, AHEAD = (0, 0, 1), (1, 0, 0), (0, 1, 0)  # the axes a body turns, nods and tilts about
# body: one of figur.py's, another, how far it is the other, and its size; clip: the recording it stands by, `like` how much of that person's trunk;
# twist: how far the trunk is turned over the feet, in degrees; limp: how far the arms hang straight down instead of as his did; out: how many degrees further from the trunk than they must; head: how far the bowed head hangs forward and to its left and how far it is turned, `up` the same
# when it is raised; hair: locks, shortest, longest; hem: where the shirt ends, as a share of the height; torn: how badly; reach: where a wrist is held: from the middle
# of the feet, the way the elbow, the fingers and the palm point, how far the fingers are bent; fan: how far each is spread in the palm's plane, in degrees, thumb: the same;
# long: how much longer they are than the fingers of the living
PEOPLE = {
    "kuru": {"body": ("orman_adam", "orman_kuru", 0.80, 1.02), "clip": "LeanLeft", "like": 0.75, "limp": 0.9, "out": 7, "head": (34, 24, 0), "up": (-2, 15, 12), "hair": (420, 0.03, 0.10), "hem": 0.29, "torn": 1.8},
    "sacli": {"body": ("orman_kadin", "orman_kadin_kuru", 0.45, 1.04), "clip": "LeanRight", "like": 0.42, "limp": 0.75, "out": 3, "head": (22, -30, 0), "hair": (700, 0.45, 0.80), "hem": 0.17, "torn": 0.9},
    "kirik": {"body": ("orman_adam", "orman_kuru", 0.25, 1.05), "clip": "Stiff", "like": 1.0, "out": 2, "head": (26, 60, 48), "up": (-6, 34, 0), "hair": (900, 0.05, 0.14), "hem": 0.23, "torn": 1.1},
    "gelin": {"body": ("orman_kadin", "orman_kadin_kuru", 0.15, 1.05), "clip": "Neutral", "like": 0.7, "out": 0, "head": (7, -5, -70), "up": (-5, 0, 0), "hair": (760, 0.55, 0.88), "gown": True, "hem": 0.055, "torn": 0.0,
              "reach": {"r": {"at": (-0.50, -0.10, 0.88), "elbow": (-0.35, 0.55, -0.75), "hand": (-0.85, -0.05, -0.50), "palm": (-0.10, -1.0, 0.05), "curl": 0.17, "fan": (8, 2, -5, -12), "thumb": 27, "long": 0.12, "swollen": 0.30}}},
    "cocuk": {"body": ("cocuk", "cocuk", 0.0, 0.86), "clip": "ArmsBySide", "like": 0.8, "out": 3, "head": (18, 9, 0), "hair": (800, 0.03, 0.06), "hem": 0.20, "torn": 0.4,
              "reach": {"l": {"at": (0.225, -0.05, 0.735), "elbow": (0.35, 0.55, -0.75), "hand": (0.75, -0.10, 0.35), "palm": (0.2, 0.9, -0.2), "curl": 1.3}}},
    "anne": {"body": ("orman_kadin", "orman_kadin_kuru", 0.25, 1.05), "clip": "Drunk", "like": 0.9, "out": 1, "head": (24, -19, 0), "hair": (620, 0.28, 0.58), "hem": 0.15, "torn": 0.6,
             "reach": {"r": {"at": (-0.285, -0.05, 0.815), "elbow": (-0.30, 0.60, -0.70), "hand": (-0.45, -0.10, -0.90), "palm": (-0.3, 0.9, 0.0), "curl": 1.7}}},
    "yasli": {"body": ("orman_koylu", "orman_kuru", 0.45, 0.97), "clip": "Old", "like": 0.74, "twist": 34, "limp": 1.0, "out": 4, "head": (52, 6, 0), "up": (6, 3, 0), "hair": (460, 0.02, 0.05), "hem": 0.20, "torn": 0.9},
}


def mixed(one, other, share, size):
    """A body between two of figur.py's and of another height: they have their points and bones in common."""
    figure, second = Figure(one), Figure(other)
    for k in ("rest", "start", "end"):
        setattr(figure, k, size * ((1 - share) * getattr(figure, k) + share * getattr(second, k)))
    return figure


def bend(a, b, c, target, toward):
    """The ways of two links a-b and b-c that bring c to target, the joint between them towards `toward`."""
    one, two = np.linalg.norm(b - a), np.linalg.norm(c - b)
    way = np.asarray(target, float) - a
    far = min(np.linalg.norm(way), 0.995 * (one + two))
    way /= np.linalg.norm(way)
    along = (one * one - two * two + far * far) / (2 * far)
    out = np.asarray(toward, float)
    out = out - way * (out @ way)
    joint = way * along + out / np.linalg.norm(out) * math.sqrt(max(one * one - along * along, 0.0))
    return joint, way * far - joint


def rolled(length, across, palm, side):
    """How far a hand has to roll about its own length until its palm faces `palm`."""
    length = np.asarray(length, float) / np.linalg.norm(length)
    now = np.cross(length, across) * (1.0 if side == "l" else -1.0)
    want = np.asarray(palm, float) - length * (np.asarray(palm, float) @ length)
    return math.atan2(np.cross(now, want) @ length, now @ want)


def recorded(who, figure):
    """How somebody really stood: the turns of the trunk, as far as this one is like them; the ways of the arms and hands; where each palm looked."""
    clip = f"100style/{who['clip']}_ID"
    spins, arms = stance(clip, figure)
    spins = {b: exp(who["like"] * log(r)) for b, r in spins.items() if not b.startswith(("thigh", "calf", "foot"))}
    palms = {}
    for s, (way, palm) in wrists(clip).items():
        arms[f"hand_{s}"], palms[s] = way, palm
    for bone, way in arms.items():
        arms[bone] = way / np.linalg.norm(way) + who.get("limp", 0.0) * 2 * np.array((0, 0, -1.0))
    return spins, arms, palms


def freed(figure, points, spins, s, out):
    """The hanging arm turned outwards until it only touches the trunk, and `out` degrees further. The recorded people were of another build."""
    side, upper, lower = (1 if s == "l" else -1), f"upperarm_{s}", f"lowerarm_{s}"
    trunk = figure.quads[~figure.part([b for b in figure.bones if b.startswith(ARMS)], 0.35)[figure.quads].any(axis=1)]
    low = figure.part([b for b in figure.bones if b.startswith(ARMS[1:]) and b.endswith(s)], 0.6)
    was, last = {b: np.array(points[b], float) for b in (upper, lower)}, None
    for angle in range(0, 46, 2):
        for b, share in ((upper, 1.0), (lower, 0.45)):
            points[b] = turn(AHEAD, -side * math.radians(angle * share)) @ was[b]
        if last is not None and angle >= last + out:
            break
        body = figure.pose(points, None, spins)
        tree, near = BVHTree.FromPolygons(body.tolist(), trunk.tolist()), 9.0
        for p in body[low]:
            at, normal, _, far = tree.find_nearest(Vector(p))
            near = min(near, far if (Vector(p) - at).dot(normal) > 0 else -far)
        if last is None and near > 0.012:  # room for the shirt between them
            last = angle
            if out <= 0:
                break
    return last


def posture(figure, who, head):
    """(points, turns, spins) for Figure.pose: trunk and arms as somebody really stood, the legs over the shoes, the head as it is told."""
    spins, points, palms = recorded(who, figure)
    for s, side in (("l", 1), ("r", -1)):  # nothing holds the shoulders up any more
        spins[f"clavicle_{s}"] = turn(AHEAD, side * math.radians(6)) @ spins[f"clavicle_{s}"]
    nod, tilt, yaw = (math.radians(a) for a in head)
    twist = math.radians(who.get("twist", 0.0))
    for bone in spins:
        spins[bone] = turn(UP, twist * {"pelvis": 0.6, "spine_01": 0.75, "spine_02": 0.9}.get(bone, 1.0)) @ spins[bone]
    points, palms = ({b: turn(UP, twist) @ v for b, v in f.items()} for f in (points, palms))
    way, chest = turn(UP, yaw + twist) @ turn(AHEAD, tilt) @ turn(SIDE, nod), spins["spine_03"]
    spins["neck_01"], spins["head"] = chest @ exp(0.5 * log(chest.T @ way)), way
    figure.pose(None, None, spins)
    k, turns = (figure.rest[:, 2].max() - figure.rest[:, 2].min()) / 1.72, {}

    hip = {s: figure.at(f"thigh_{s}").copy() for s in "lr"}
    middle, foot, legs = (hip["l"] + hip["r"]) / 2, {}, {}
    for s, side in (("l", 1), ("r", -1)):
        i, j = figure.bones.index(f"thigh_{s}"), figure.bones.index(f"foot_{s}")
        whole = np.linalg.norm(figure.at(f"calf_{s}") - hip[s]) + np.linalg.norm(figure.at(f"foot_{s}") - figure.at(f"calf_{s}"))
        foot[s] = np.array((middle[0] + side * 0.085 * k, hip[s][1] + figure.start[j][1] - figure.start[i][1], 0.0))
        flat = np.linalg.norm(foot[s][:2] - hip[s][:2])
        foot[s][2] = hip[s][2] - math.sqrt((0.993 * whole) ** 2 - flat**2)
    floor = max(foot["l"][2], foot["r"][2])  # who stands on one hip bends the other knee
    for s, side in (("l", 1), ("r", -1)):
        foot[s][2] = floor
        legs[f"thigh_{s}"], legs[f"calf_{s}"] = bend(hip[s], figure.at(f"calf_{s}"), figure.at(f"foot_{s}"), foot[s], (0.10 * side, -1, 0))
        spins[f"foot_{s}"] = turn(UP, side * 0.12)
    points |= legs
    ground = np.array((middle[0], (foot["l"][1] + foot["r"][1]) / 2 - 0.05, floor - figure.start[figure.bones.index("foot_l")][2] + figure.rest[:, 2].min()))

    held, spare = who.get("reach", {}), []
    for s in "lr":
        if s in held:
            figure.pose(points, None, spins)
            points[f"upperarm_{s}"], points[f"lowerarm_{s}"] = bend(figure.at(f"upperarm_{s}"), figure.at(f"lowerarm_{s}"), figure.at(f"hand_{s}"), ground + held[s]["at"], held[s]["elbow"])
            points[f"hand_{s}"], palms[s] = held[s]["hand"], held[s]["palm"]
        else:  # a hand nobody holds up hangs
            points[f"hand_{s}"] = points[f"hand_{s}"] / np.linalg.norm(points[f"hand_{s}"]) + np.array((0, 0, -1.0))
            spare.append(freed(figure, points, spins, s, who["out"]))
    figure.pose(points, None, spins)
    for s in "lr":
        roll = rolled(points[f"hand_{s}"], figure.at(f"index_01_{s}") - figure.at(f"pinky_01_{s}"), palms[s], s)
        turns[f"lowerarm_{s}"], turns[f"hand_{s}"] = (points[f"lowerarm_{s}"], 0.5 * roll), (np.array(points[f"hand_{s}"], float), 0.5 * roll)
    figure.pose(points, turns, spins)
    for s in "lr":
        knuckles, sign, hand = figure.at(f"index_01_{s}") - figure.at(f"pinky_01_{s}"), 1.0 if s == "r" else -1.0, held.get(s, {})
        flat = np.cross(figure.at(f"middle_01_{s}") - figure.at(f"hand_{s}"), knuckles)
        for n, finger in enumerate(("index", "middle", "ring", "pinky")):
            for joint, curl in (("01", 0.24), ("02", 0.42), ("03", 0.24)):
                bent = sign * curl * hand.get("curl", 1.0) * (0.7, 1.0, 1.15, 1.35)[n]
                spread = math.radians(hand["fan"][n]) if joint == "01" and "fan" in hand else 0.0
                both = log(turn(flat, spread) @ turn(knuckles, bent))
                turns[f"{finger}_{joint}_{s}"] = (both, float(np.linalg.norm(both)))
        if "thumb" in hand:
            turns[f"thumb_01_{s}"] = (flat, math.radians(hand["thumb"]))
    return points, turns, spins, spare


def shirt(figure, body, who, seed):
    """The sleeveless shirt of a shroud: two widths of cotton sewn at the shoulders, tied round the waist, wet, torn at its hem; or the bride's gown, cut to her and wider
    below. Returns (points, quads)."""
    gown = who.get("gown", False)
    arms = figure.part([b for b in figure.bones if b.startswith(ARMS)], 0.35)
    core = ~arms & ~figure.part(["head"], 0.5)
    under, big = body[core], body[:, 2].max()
    k = big / 1.72
    hem, top = who["hem"] * big, figure.at("neck_01")[2] + 0.030 * k
    pit, waist, hips = figure.at("upperarm_l")[2] - 0.09 * k, figure.at("spine_01")[2] + 0.055 * k, figure.at("thigh_l")[2]
    fine, angle = np.linspace(0, math.tau, 72, endpoint=False), np.linspace(0, math.tau, AROUND, endpoint=False)
    ways, facing = np.stack([np.cos(fine), np.sin(fine)]), np.cos(angle[:, None] - fine[None])
    z = np.arange(top, hem - 0.06, -0.008)  # from the neck down
    middle, reach = np.zeros((len(z), 2)), np.zeros((len(z), 72))
    for i, h in enumerate(z):
        ring = under[np.abs(under[:, 2] - h) < 0.022][:, :2]
        middle[i] = (ring.min(axis=0) + ring.max(axis=0)) / 2
    middle[z < hips] = middle[z >= hips][-1]
    middle = np.stack([np.convolve(np.pad(m, 9, "edge"), np.ones(19) / 19, "valid") for m in middle.T], axis=1)
    for i, h in enumerate(z):
        reach[i] = ((under[np.abs(under[:, 2] - h) < 0.022][:, :2] - middle[i]) @ ways).max(axis=0)
    own, tie = reach.copy(), int(np.argmin(np.abs(z - waist)))
    chest = (z < pit) & (z > waist)
    reach[chest] = np.maximum.accumulate(reach[chest], axis=0)  # cut straight, it hangs from the widest place above ...
    drawn = smooth_step(pit, waist, z)[:, None] ** 2  # ... until the tie draws it in
    reach[chest] = (reach * (1 - drawn) + own * drawn)[chest]
    reach[tie:] = np.maximum.accumulate(own[tie:], axis=0)  # and from the hips it falls straight again
    round_ = np.zeros((len(z), AROUND, 3))
    for i, h in enumerate(z):
        down, loose = smooth_step(hips, hem, h), 0.010 * smooth_step(0.0, 0.07, abs(h - waist))
        r = np.where(facing > 0.15, (reach[i] + 0.006 + loose + (0.075 if gown else 0.014) * down) / np.maximum(facing, 0.15), 9.0).min(axis=1)
        pleat = fbm(angle * 3.1, np.full(AROUND, h * 0.8), seed, 3) - 0.5
        r = r * (1.0 + down * (0.01 + (0.10 if gown else 0.055) * np.sin(9 * angle + 8 * pleat + h) * (0.45 + 1.3 * abs(pleat))))
        round_[i] = np.stack([middle[i, 0] + r * np.cos(angle), middle[i, 1] + r * np.sin(angle), np.full(AROUND, h)], axis=1)
    far = np.concatenate([np.zeros((1, AROUND)), np.cumsum(np.linalg.norm(np.diff(round_, axis=0), axis=2), axis=0)])
    n = round(far[-1].mean() / CELL)
    co = np.stack([[np.interp(np.linspace(0, far[-1, j], n), far[:, j], round_[:, j, a]) for a in range(3)] for j in range(AROUND)]).transpose(2, 0, 1)
    a = (np.arange(n - 1)[:, None] * AROUND + np.arange(AROUND)).ravel()
    b = (np.arange(n - 1)[:, None] * AROUND + (np.arange(AROUND) + 1) % AROUND).ravel()
    quads = np.stack([a, a + AROUND, b + AROUND, b], axis=1)
    bare = figure.quads[core[figure.quads].all(axis=1)]
    even, faces = _even(body, figure.quads)  # made even while it is whole, then without the arms, which would stand in the way of the cloth
    skin, faces = BVHTree.FromPolygons(body.tolist(), figure.quads.tolist()), np.asarray(faces)
    of = core[figure.quads].all(axis=1)[[skin.find_nearest(Vector(p))[2] for p in even]]
    ring, high, row = np.tile(angle, n), co[:, :, 2].ravel(), np.repeat(np.arange(n), AROUND)
    tied = row == int(np.argmin(np.abs(co[:, :, 2].mean(axis=1) - waist)))
    cloth = _fall(co.reshape(-1, 3), quads, ((even, faces[of[faces].all(axis=1)]),), 40, mass=0.9 if gown else 0.5, stiff=14.0, bend=BEND, pins=(row < 2) | tied)
    # the arms are outside it: between the trunk and an arm there is room for the cloth up to the arm
    arm = BVHTree.FromPolygons(body.tolist(), figure.quads[arms[figure.quads].all(axis=1)].tolist())
    for i in np.flatnonzero((cloth[:, 2] < pit) & (cloth[:, 2] > min(figure.at(f"hand_{s}")[2] for s in "lr") - 0.20 * k)):
        j = np.argmin(np.abs(z - cloth[i, 2]))
        axis = np.array((*middle[j], cloth[i, 2]))
        way = cloth[i] - axis
        wide = np.linalg.norm(way)
        hit = arm.ray_cast(Vector(axis), Vector(way / wide), wide + 0.006)[3]
        if hit is not None:
            cloth[i] = axis + way / wide * (hit - 0.006)
    # wet: it lies close on the shoulders and the chest, below that it clings only in places
    above = smooth_step(pit - 0.10, pit + 0.04, high)
    close = 0.92 * above + (0.15 if gown else 0.45) * smooth_step(hem, waist, high) * (1 - above)
    stick = np.clip(close + 1.5 * np.clip(fbm(ring * 1.5, high * 2.6, seed + 5, 3) - 0.52, 0, 1) * (0.3 if gown else 1.0), 0.02, 0.95)
    cloth, _ = _soak(cloth, quads, BVHTree.FromPolygons(body.tolist(), bare.tolist()), stick)
    # the water and the years have eaten its edge, and here and there a hole into it
    rng = np.random.default_rng(seed)
    edge = hem + (0.010 if gown else 0.035) * (fbm(angle * 2.3, np.zeros(AROUND), seed + 7, 4) - 0.5) * 2
    for _ in range(round(4 * who["torn"]) + 2 * (who["torn"] > 0)):
        off = np.abs((angle - rng.uniform(0, math.tau) + math.pi) % math.tau - math.pi)
        edge = np.maximum(edge, hem + rng.uniform(0.05, 0.22) * who["torn"] * (1 - off / rng.uniform(0.04, 0.20)))
    left = high - edge[np.tile(np.arange(AROUND), n)]
    for _ in range(round(4 * who["torn"])):
        at, up, size = rng.uniform(0, math.tau), rng.uniform(hem, waist + 0.15), rng.uniform(0.012, 0.035)
        off = np.hypot(((ring - at + math.pi) % math.tau - math.pi) * 0.19, 0.6 * (high - up))
        left = np.minimum(left, off - size * (0.6 + 0.8 * fbm(ring * 6, high * 22, seed + 9, 3)))
    cloth, quads, _, (left,) = _dense(cloth, quads, np.zeros((len(cloth), 2)), [left], 1)
    return cut(cloth, quads, left)


def cut(co, quads, left):
    """The cloth where `left` is above 0, its edge drawn smoothly along the line where it is 0."""
    a, b = np.concatenate([quads[:, i] for i in range(4)]), np.concatenate([quads[:, (i + 1) % 4] for i in range(4)])
    a, b = np.concatenate([a, b]), np.concatenate([b, a])
    over = (left[a] <= 0) & (left[b] > 0)
    a, b = a[over], b[over]
    share = (-left[a] / (left[b] - left[a]))[:, None]
    to, count = np.zeros_like(co), np.zeros(len(co))
    np.add.at(to, a, co[a] + (co[b] - co[a]) * share)
    np.add.at(count, a, 1.0)
    edge = count > 0
    co = np.where(edge[:, None], to / np.maximum(count, 1.0)[:, None], co)
    return co, quads[((left > 0) | edge)[quads].all(axis=1) & (left > 0)[quads].any(axis=1)]


def sleeved(figure, body):
    """The arms in the long velvet sleeves of the bride: close at the shoulder, wide at the wrist, where the wet cloth hangs down from the arm."""
    body, normal = body.copy(), _normals(body, figure.quads)
    for s in "lr":
        elbow, wrist = figure.at(f"lowerarm_{s}"), figure.at(f"hand_{s}")
        along = np.clip((body - elbow) @ (wrist - elbow) / np.sum((wrist - elbow) ** 2), 0, 1)
        on = figure.weights[:, [figure.bones.index(f"{b}_{s}") for b in ("upperarm", "lowerarm")]].sum(axis=1)
        body += normal * ((0.008 + 0.012 * along) * on)[:, None]
        body[:, 2] -= 0.075 * along**2 * on * np.clip(0.4 - normal[:, 2], 0, 1)
    return body


def weed(body, figure, seed, count, bare=()):
    """What the lake has left hanging on them: ribbons of water weed over the shoulders and the forearms, but not on those that are to stay bare."""
    rng, strips = np.random.default_rng(seed), Strips()
    tree = BVHTree.FromPolygons(body.tolist(), figure.quads.tolist())
    on = np.flatnonzero(figure.part([b for b in ("clavicle_l", "clavicle_r", "lowerarm_l", "lowerarm_r") if b not in bare], 0.8) & (body[:, 1] < np.median(body[:, 1]) + 0.05))
    for k in range(count):
        here = body[rng.choice(on)].copy()
        way, path = np.array((rng.normal(0, 0.3), -0.3, 0.0)), []
        for _ in range(int(rng.uniform(0.16, 0.55) / 0.015)):
            path.append(here.copy())
            way = 0.75 * way + 0.25 * np.array((rng.normal(0, 0.10), rng.normal(0, 0.10), -1.0))
            near, face, _, _ = tree.find_nearest(Vector(here), 0.03)
            if near is not None:
                face = np.array(face)
                way = way - min(0.0, way @ face) * face
                here = here + face * max(0.0, 0.004 - (here - np.array(near)) @ face)
            here = here + way / np.linalg.norm(way) * 0.015
        if len(path) > 5:
            _lock(strips, _ease(np.array(path), 2), rng.uniform(0.0025, 0.0065), 0.001, 1, rng, seed + k, spread=0.6)
    return strips.mesh("ot")


def full(body, skull, crown):
    """Hair makes a crown higher than its few locks show. The fog eats the thin upper edge of a shadow: a bare skull's comes out flat."""
    up = body[skull] @ crown
    body = body.copy()
    body[skull] += (0.24 * np.clip(up - up.max() + 0.10, 0, None))[:, None] * crown
    return body


def joined(name, parts, kinds):
    """The parts as one mesh, each with the material of its kind: what lets the light through and what does not."""
    for p in parts:
        kind = kinds.get(p.name.split(".")[0], "golge_beden")
        p.data.materials.clear()
        p.data.materials.append(bpy.data.materials.get(kind) or bpy.data.materials.new(kind))
    with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts):
        bpy.ops.object.join()
    parts[0].name = parts[0].data.name = f"golge_{name}"
    return parts[0]


def lengthened(figure, body, held):
    """The fingers of a hand that reaches for somebody are longer than they were, and swollen by the water."""
    body = body.copy()
    for s, hand in held.items():
        for finger in ("index", "middle", "ring", "pinky"):
            root, way = figure.at(f"{finger}_01_{s}"), figure.at(f"{finger}_03_{s}") - figure.at(f"{finger}_01_{s}")
            way = way / np.linalg.norm(way)
            share = figure.weights[:, [figure.bones.index(f"{finger}_{joint}_{s}") for joint in ("01", "02", "03")]].sum(axis=1)
            off = body - root
            along = off @ way
            body += (share * np.maximum(along, 0))[:, None] * way * hand.get("long", 0.0)
            body += share[:, None] * (off - along[:, None] * way) * hand.get("swollen", 0.0)
    return body


def stand(name, who, seed):
    """One of them, with the head bowed and with the head raised."""
    figure, col, cloth, out = mixed(*who["body"]), bpy.context.scene.collection, None, []
    for state, head in (("egik", who["head"]), ("kalkik", who.get("up", (-4, 0.25 * who["head"][1], 0)))):
        *pose, spare = posture(figure, who, head)
        body = figure.pose(*pose, firm=0.7)
        feet = (figure.at("foot_l") + figure.at("foot_r")) / 2
        shift = np.array((-feet[0], 0.05 - feet[1], -body[:, 2].min()))
        body, figure.now = body + shift, figure.now + shift
        body = lengthened(figure, body, who.get("reach", {}))
        crown = pose[2]["head"] @ np.array((0, 0, 1.0))
        body = full(body, figure.part(["head"], 0.7), crown)
        if cloth is None:
            cloth = shirt(figure, body, who, seed)
        dressed = sleeved(figure, body) if who.get("gown") else body
        shod = figure.part([f"{b}_{s}" for b in ("foot", "ball") for s in ("l" if who.get("gown") else "lr")], 0.5)  # these feet are in the shoes; the bride has one
        parts = [_object("kefen", col, *cloth), _object("beden", col, dressed, figure.quads[~shod[figure.quads].any(axis=1)])]
        trees = [BVHTree.FromPolygons(body.tolist(), figure.quads.tolist())]
        parts.append(_hang_hair(col, figure, body, trees, *who["hair"], seed + 20, "sac", crown, ahead=0.0, drift=-0.02 if state == "egik" else 0.03, clings=0.7))
        parts.append(bpy.data.objects.new("ot", weed(body, figure, seed + 30, 3 + seed % 4, ("clavicle_r", "lowerarm_r") if who.get("gown") else ())))
        col.objects.link(parts[-1])
        thin = "golge_beden" if who.get("gown") else "golge_kefen_cift" if name in ("cocuk", "sacli", "anne") else "golge_kefen"  # a woman's shroud has more pieces than a man's, a child's is laid double
        out.append(joined(f"{name}_{state}", parts, {"kefen": thin}))
    print("GOLGE", name, len(out[0].data.polygons), "yüz, boy", round(float(body[:, 2].max()), 2), "kollar", spare, "derece açıldı, bilekler",
          [[round(float(c), 2) for c in figure.at(f"hand_{s}")] for s in "lr"], flush=True)
    return out


def scanned(slug, way, tall, keep):
    """A scan of a whole person as (points, faces), turned by `way` degrees, `tall` metres high, standing on z 0; a share `keep` of its faces."""
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(KAYNAK / "models" / slug / "scene.gltf"))
    new = set(bpy.data.objects) - was
    bpy.context.view_layer.update()
    parts = [o for o in new if o.type == "MESH"]
    points = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in parts])
    first = np.cumsum([0] + [len(o.data.vertices) for o in parts])
    faces = [tuple(first[k] + i for i in f.vertices) for k, o in enumerate(parts) for f in o.data.polygons]
    for o in new:
        bpy.data.objects.remove(o)
    _, first, same = np.unique(np.round(points / np.ptp(points[:, 2]) * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)  # a scan's seams are open
    points, faces = points[first] @ turn(UP, math.radians(way)).T, [f for f in (tuple(dict.fromkeys(same.ravel()[list(f)].tolist())) for f in faces) if len(f) > 2]
    lo, hi = points.min(axis=0), points.max(axis=0)
    points = (points - (*((lo + hi) / 2)[:2], lo[2])) * (tall / (hi[2] - lo[2]))
    whole = bpy.data.meshes.new("tarama")
    whole.from_pydata(points.tolist(), [], faces)
    ob = bpy.data.objects.new("tarama", whole)
    bpy.context.scene.collection.objects.link(ob)
    thin = ob.modifiers.new("Decimate", "DECIMATE")
    thin.ratio = keep
    made = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = np.array([v.co[:] for v in made.vertices]), [tuple(f.vertices) for f in made.polygons]
    bpy.data.objects.remove(ob)
    for me in (whole, made):
        bpy.data.meshes.remove(me)
    return out


def shrouded():
    """The one whom the cloth still covers from the crown to the shins: a scan of a woman's long veil on somebody. To raise the head the cloth lifts with it."""
    points, faces = scanned("insan_banjara_malopolska", -112, 1.66, 0.05)
    faces, out = [f for f in faces if points[list(f), 2].min() > 0.10], []
    middle = points[points[:, 2] > 1.45][:, 1].mean()
    for state, nod in (("egik", 15), ("kalkik", -4)):
        share = smooth_step(1.30, 1.52, points[:, 2])
        at = np.array((0, middle, 1.42))
        way = np.array([turn(SIDE, math.radians(nod) * s) for s in np.linspace(0, 1, 41)])[np.round(share * 40).astype(int)]
        co = np.einsum("vij,vj->vi", way, points - at) + at
        mesh = bpy.data.meshes.new("beden")
        mesh.from_pydata(co.tolist(), [], faces)
        ob = bpy.data.objects.new("beden", mesh)
        bpy.context.scene.collection.objects.link(ob)
        out.append(joined(f"ortulu_{state}", [ob], {}))
    print("GOLGE ortulu", len(faces), "yüz", flush=True)
    return out


def rounded(mesh, soft):
    """A scan's flat faces show as corners in a shadow that is thrown over ten metres: each point goes `soft(point)` times half the way to the middle of its
    neighbours, then the skin is made twice as fine, bent as its points stand."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    times = {v: soft(v) for v in bm.verts}
    for k in range(max(times.values())):
        bmesh.ops.smooth_vert(bm, verts=[v for v, n in times.items() if n > k], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=1.0, use_smooth_even=True)
    bm.to_mesh(mesh)
    bm.free()


def visitor(name):
    """The one who has come out of the lake: a scan of a real man of today in a hooded jacket, his right arm turned in from where he held it for the camera. With his
    left he holds before him the lantern that hung on the trunk for him (REACHES). He is never seen, but where he stands before the headlight his shadow falls. He
    looks along -y."""
    reach, turned, folded = REACHES[name]
    points, faces = scanned("insan_sapkali_overseerthuror", -90, 1.80, 1.0)
    points[:, 0] -= points[points[:, 2] > 1.50][:, 0].mean()
    for side, far in zip((1, -1), folded, strict=True):
        x = side * points[:, 0]
        # the light between his arm and his trunk tells which points are the arm's
        line = {}
        for h in np.arange(0.66, 1.16, 0.02):
            row = np.sort(x[np.abs(points[:, 2] - h) < 0.012])
            row = row[row > 0.10]
            gap = np.diff(row)
            if len(gap) and gap.max() > 0.015:
                line[h] = row[gap.argmax()] + gap.max() / 2
        high, at = np.array(list(line)), np.array(list(line.values()))
        slope, base = np.polyfit(high, at, 1)
        edge = slope * points[:, 2] + base
        arm = smooth_step(-0.035, 0.035, x - edge) * smooth_step(1.50, 1.30, points[:, 2]) * (points[:, 2] > 0.60)
        pivot = np.array((side * 0.185, 0.0, 1.47))
        way = np.array([turn(AHEAD, side * math.radians(far) * s) for s in np.linspace(0, 1, 41)])[np.round(arm * 40).astype(int)]
        flat = pivot * (1, 0, 1)
        hand, below = points[arm > 0.95], arm * smooth_step(1.19, 1.05, points[:, 2])
        grip = np.array((*hand[hand[:, 2] < hand[:, 2].min() + 0.10][:, :2].mean(axis=0), hand[:, 2].min() + 0.070))  # in the bent fingers
        elbow = hand[np.abs(hand[:, 2] - 1.13) < 0.015].mean(axis=0)
        points = np.einsum("vij,vj->vi", way, points - flat) + flat
        if side == 1:
            held, elbow = (way[arm.argmax()] @ (p - flat) + flat for p in (grip, elbow))
            now, then = ((v / np.linalg.norm(v)) for v in (held - elbow, np.array(reach)))
            axis, angle = np.cross(now, then), math.acos(float(now @ then))
            fold = np.array([turn(axis / np.linalg.norm(axis), angle * s) for s in np.linspace(0, 1, 41)])
            points = np.einsum("vij,vj->vi", fold[np.round(40 * below).astype(int)], points - elbow) + elbow
            held = fold[-1] @ (held - elbow) + elbow
            shut = np.array([turn(np.cross(then, (0, 0, -1)), math.radians(125) * s) for s in np.linspace(0, 1, 41)])  # the fingers close round the handle
            past = np.round(40 * below * smooth_step(-0.012, 0.030, (points - held) @ then)).astype(int)
            points = np.einsum("vij,vj->vi", shut[past], points - held) + held
            off = (points - held) / FIST  # a hand that carries is a fist: what still stuck out of it is drawn into it
            out = np.linalg.norm(off, axis=1)
            points = np.where(((past > 4) & (out > 1))[:, None], held + (points - held) / np.maximum(out, 1.0)[:, None], points)
        print("ZIYARETCI kol", side, "aralık", len(line), "dilimde,", int((arm > 0.5).sum()), "nokta", flush=True)
    mesh = bpy.data.meshes.new("beden")
    mesh.from_pydata(points.tolist(), [], faces)
    rounded(mesh, lambda v: 12 if v.co.z > 1.67 else 1)
    parts = [bpy.data.objects.new("beden", mesh)]
    bpy.context.scene.collection.objects.link(parts[0])

    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(KAYNAK / "models/Lantern_01/Lantern_01_2k.gltf"))
    new = set(bpy.data.objects) - was
    bpy.context.view_layer.update()
    for o in [o for o in new if o.type == "MESH"]:
        co = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        parts.append(_object("fener", bpy.context.scene.collection, co, [tuple(f.vertices) for f in o.data.polygons]))
    lamp = parts[1:]
    every = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in lamp])
    top, square = every[:, 2].max(), Matrix.Rotation(math.radians(turned), 3, "Z")
    for o in lamp:
        for v in o.data.vertices:
            v.co = square @ (v.co - Vector((every[:, 0].mean(), every[:, 1].mean(), top - 0.040))) + Vector(held)  # the wire lies in the fist, not on it
    for o in new:
        bpy.data.objects.remove(o)
    print("ZIYARETCI fener", np.round(np.ptp(every, axis=0), 3), "tutuş", np.round(held, 3), flush=True)
    ob = joined(name, parts, {})
    print("GOLGE", name, len(ob.data.polygons), "yüz", flush=True)
    return ob


def picture(people, out):
    """Everybody from the front, light through their shirts, to see how they stand."""
    sc = bpy.context.scene
    bowed, raised = ([o for o in people if o.name.endswith(k)] for k in ("egik", "kalkik"))
    others = [o for o in people if o not in bowed + raised]
    wide = 0.95 * max(len(bowed) + len(others), 4)
    for row, line in ((0, bowed + others), (1, raised)):
        for k, ob in enumerate(line):
            ob.location = (k * 0.95, 0, -2.0 * row)
    cam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", wide
    cam.location, cam.rotation_euler = (wide / 2 - 0.475, -10, -0.06), (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera, sc.world = cam, bpy.data.worlds.new("w")
    sc.render.engine = "BLENDER_WORKBENCH"
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, {"golge_beden": 1.0, "golge_kefen": 0.74}.get(m.name, 0.93))
    look = sc.display.shading
    look.light, look.color_type, look.background_type, look.background_color = "FLAT", "MATERIAL", "VIEWPORT", (0.7, 0.7, 0.68)
    sc.render.resolution_x, sc.render.resolution_y = 1990, round(1990 * 4.0 / wide)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    wanted = ARGS[2].split(",") if len(ARGS) > 2 else [*PEOPLE, "ortulu", *REACHES]
    people = [ob for seed, (name, who) in enumerate(PEOPLE.items(), 3) if name in wanted for ob in stand(name, who, seed)]
    if "ortulu" in wanted:
        people += shrouded()
    people += [visitor(name) for name in REACHES if name in wanted]
    if len(ARGS) < 3 or ARGS[1] == "-":
        out, made = KAYNAK / "models/golgeler/golgeler.blend", {o.data.name: o.data for o in people}
        if len(ARGS) > 2:  # the others stay as the library has them
            with bpy.data.libraries.load(str(out), link=False) as (src, dst):
                dst.meshes = [m for m in src.meshes if m.startswith("golge_") and m not in made]
            for mesh in dst.meshes:
                for k, m in enumerate(mesh.materials):
                    mesh.materials[k] = bpy.data.materials.get(m.name.split(".")[0], m)
                made[mesh.name] = mesh
        dosya.whole(out, lambda to: bpy.data.libraries.write(str(to), set(made.values()), compress=True))
        print("GOLGE kütüphane", sorted(made), flush=True)
    if len(ARGS) > 1 and ARGS[1] != "-":
        picture(people, ARGS[1])


if __name__ == "__main__":
    main()
