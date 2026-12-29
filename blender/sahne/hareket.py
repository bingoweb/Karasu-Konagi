"""Real people's movement for figur.py's skeleton, read from BVH in numpy: recordings from the CMU Graphics Lab Motion Capture
Database (mocap.cs.cmu.edu; free to copy, modify and redistribute) and, named "100style/...", from the 100STYLE dataset (Ian Mason,
Sebastian Starke, Taku Komura; CC BY 4.0).

A clip is a dict: bone -> (frames, 3, 3), how far that bone has turned in the world (x the body's left, -y its
front, z up), and "kok" -> (frames, 3), how far the hips have moved, as a share of their height.
"""
import math
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from sahne.figur import aim, turn

SOURCE = Path(os.environ.get("KARASU_KAYNAK", Path(__file__).resolve().parents[2] / "kaynak")) / "hareket"
WORLD = np.array(((1.0, 0, 0), (0, 0, -1.0), (0, 1.0, 0)))  # BVH: y up, the front at +z
PAIRS = {"pelvis": "Hips", "spine_01": "LowerBack", "spine_02": "Spine", "spine_03": "Spine1", "neck_01": "Neck1", "head": "Head",
         **{f"{ours}_{s}": f"{side}{theirs}" for s, side in (("l", "Left"), ("r", "Right")) for ours, theirs in (
             ("clavicle", "Shoulder"), ("upperarm", "Arm"), ("lowerarm", "ForeArm"), ("hand", "Hand"),
             ("thigh", "UpLeg"), ("calf", "Leg"), ("foot", "Foot"))}}
UPPER = [b for b in PAIRS if not b.startswith(("pelvis", "thigh", "calf", "foot"))]
STYLE = {"Hips": "Hips", "LowerBack": "Chest", "Spine": "Chest2", "Spine1": "Chest4", "Neck1": "Neck", "Head": "Head",  # CMU's names for the joints of 100STYLE
         **{f"{side}{cmu}": f"{side}{theirs}" for side in ("Left", "Right") for cmu, theirs in (
             ("Shoulder", "Collar"), ("Arm", "Shoulder"), ("ForeArm", "Elbow"), ("Hand", "Wrist"), ("UpLeg", "Hip"), ("Leg", "Knee"), ("Foot", "Ankle"))}}


@lru_cache(maxsize=8)
def read(name):
    """(joint -> world rotations, joint -> its rest direction, the hips' path); CMU's at 120 frames a second, 100STYLE's at 60."""
    words = (SOURCE / (f"{name}.bvh" if "/" in name else f"cmu/{name}.bvh")).read_text(encoding="ascii", errors="replace").split("MOTION")
    joints, stack, channels = [], [], []
    for line in words[0].splitlines():
        part = line.split()
        if not part:
            continue
        if part[0] in ("ROOT", "JOINT"):
            joints.append({"name": part[1], "parent": stack[-1] if stack else -1, "ends": []})
            new = len(joints) - 1
        elif part[0] == "End":
            new = None
        elif part[0] == "{":
            stack.append(new)
        elif part[0] == "}":
            stack.pop()
        elif part[0] == "OFFSET":
            owner = stack[-1]
            at = np.array([float(x) for x in part[1:4]])
            if owner is None:
                joints[stack[-2]]["ends"].append(at)
            else:
                joints[owner]["offset"] = at
                if joints[owner]["parent"] >= 0:
                    joints[joints[owner]["parent"]]["ends"].append(at)
        elif part[0] == "CHANNELS":
            channels += [(stack[-1], c) for c in part[2:]]
    data = np.array([[float(x) for x in line.split()] for line in words[1].splitlines()[3:] if line.strip()])
    n = len(data)
    spin, path = [np.tile(np.eye(3), (n, 1, 1)) for _ in joints], np.zeros((n, 3))
    for k, (owner, channel) in enumerate(channels):
        axis = "XYZ".index(channel[0])
        if channel.endswith("position"):
            if owner == 0:
                path[:, axis] = data[:, k]
        else:
            a = np.radians(data[:, k])
            r = np.zeros((n, 3, 3))
            i, j = (axis + 1) % 3, (axis + 2) % 3
            r[:, axis, axis], r[:, i, i], r[:, j, j], r[:, i, j], r[:, j, i] = 1, np.cos(a), np.cos(a), -np.sin(a), np.sin(a)
            spin[owner] = spin[owner] @ r
    out, rest = {}, {}
    for k, joint in enumerate(joints):
        if joint["parent"] >= 0:
            spin[k] = spin[joint["parent"]] @ spin[k]
        out[joint["name"]] = WORLD @ spin[k] @ WORLD.T
        ends = [e for e in joint["ends"] if np.linalg.norm(e) > 1e-6]
        rest[joint["name"]] = WORLD @ (ends[0] if ends else np.array((0, 1.0, 0)))
    if "Chest4" in out:
        out, rest = ({cmu: f[theirs] for cmu, theirs in STYLE.items()} for f in (out, rest))
    return out, rest, path @ WORLD.T


def log(r):
    """Rotation matrices to rotation vectors."""
    c = np.clip((np.trace(r, axis1=-2, axis2=-1) - 1) / 2, -1, 1)
    angle = np.arccos(c)
    v = np.stack([r[..., 2, 1] - r[..., 1, 2], r[..., 0, 2] - r[..., 2, 0], r[..., 1, 0] - r[..., 0, 1]], axis=-1)
    return v * np.where(angle < 1e-4, 0.5, angle / np.maximum(2 * np.sin(angle), 1e-6))[..., None]


def exp(v):
    v = np.asarray(v, float)
    angle = np.linalg.norm(v, axis=-1)
    k = v / np.maximum(angle, 1e-9)[..., None]
    x = np.zeros((*v.shape[:-1], 3, 3))
    x[..., 0, 1], x[..., 0, 2], x[..., 1, 0] = -k[..., 2], k[..., 1], k[..., 2]
    x[..., 1, 2], x[..., 2, 0], x[..., 2, 1] = -k[..., 0], -k[..., 1], k[..., 0]
    s, c = np.sin(angle)[..., None, None], np.cos(angle)[..., None, None]
    return np.eye(3) + s * x + (1 - c) * x @ x


def _locals(world):
    """Every bone's turn inside the one it hangs on (as rotation vectors), from the turns in the world."""
    up = {"pelvis": None, "spine_01": "pelvis", "spine_02": "spine_01", "spine_03": "spine_02", "neck_01": "spine_03", "head": "neck_01"}
    for s in "lr":
        up |= {f"clavicle_{s}": "spine_03", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}",
               f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}"}
    return {b: log(world[b] if up[b] is None else np.swapaxes(world[up[b]], -1, -2) @ world[b]) for b in world}


def _quiet(name, frames, slow, lead=48):
    """The frames of the recording's quietest stretch, 24 a second and slowed down."""
    spin, _, _ = read(name)
    step = 5 / slow  # 120 a second to 24, slowed
    span = int((frames + lead) * step) + 1
    busy = sum(np.linalg.norm(log(np.swapaxes(spin[PAIRS[b]][:-1], 1, 2) @ spin[PAIRS[b]][1:]), axis=1) for b in UPPER)
    total = np.concatenate([[0], np.cumsum(busy)])
    if len(busy) <= span:
        raise ValueError(f"{name}: too short")
    start = int(np.argmin(total[span:] - total[:-span]))
    return (start + np.arange(frames + lead + 1) * step).round().astype(int)


def _mean(r):
    u, _, vt = np.linalg.svd(r.mean(axis=0))
    return u @ np.diag((1, 1, np.sign(np.linalg.det(u @ vt)))) @ vt


def stance(name, figure, frames=336, slow=2.5):
    """How that person really stood in the stretch that standing() uses: bone -> its turn in the world, for
    Figure.pose(spins=...), and arm bone -> the way it points, for its points: the two rest poses hold their
    palms differently, so an arm takes only its direction. Facing -y."""
    spin, rest, _ = read(name)
    at = _quiet(name, frames, slow)
    hips = _mean(spin["Hips"][at])
    home = turn((0, 0, 1), -math.atan2(hips[1, 0], hips[0, 0]))
    out, arms = {}, {}
    for k, bone in enumerate(figure.bones):
        if bone in PAIRS and not bone.startswith("hand"):
            j = PAIRS[bone]
            if bone.startswith(("upperarm", "lowerarm")):
                arms[bone] = home @ _mean(spin[j][at]) @ rest[j]
                continue
            limb = bone.startswith(("thigh", "calf"))
            out[bone] = home @ _mean(spin[j][at]) @ (aim(figure.end[k] - figure.start[k], rest[j]) if limb else np.eye(3))
    return out, arms


def wrists(name, frames=336, slow=2.5):
    """For the same stretch and each hand: the way it points and the way its palm looks. At rest the arms are held out and the palms look down."""
    spin, rest, _ = read(name)
    at = _quiet(name, frames, slow)
    hips = _mean(spin["Hips"][at])
    home = turn((0, 0, 1), -math.atan2(hips[1, 0], hips[0, 0]))
    own = {s: home @ _mean(spin[PAIRS[f"hand_{s}"]][at]) for s in "lr"}
    return {s: (r @ rest[PAIRS[f"hand_{s}"]], r @ np.array((0, 0, -1.0))) for s, r in own.items()}


def standing(name, frames=336, slow=2.5, share=0.8):
    """Somebody who only stands and waits, slowed down: the quietest stretch of the recording, closed to a loop.
    bone -> (frames + 1, 3) rotation vectors about the stance itself; nothing below the hips moves."""
    spin, _, _ = read(name)
    lead = 48
    at = _quiet(name, frames, slow, lead)
    hips = _mean(spin["Hips"][at])
    home = turn((0, 0, 1), -math.atan2(hips[1, 0], hips[0, 0]))
    out = {}
    for b in UPPER:
        r = home @ spin[PAIRS[b]][at]
        m = _mean(r)
        v = log(m.T @ r) @ m.T  # about the world's axes
        fade = np.linspace(0, 1, lead + 1)[:, None]
        v[:lead + 1] = v[:lead + 1] * fade + v[frames:] * (1 - fade)
        out[b] = share * v[:frames + 1]
        out[b][-1] = out[b][0]
    chain = {b: exp(v) for b, v in out.items()}
    return _locals({"pelvis": np.tile(np.eye(3), (frames + 1, 1, 1)), **chain,
                    **{b: np.tile(np.eye(3), (frames + 1, 1, 1)) for b in PAIRS if b.startswith(("thigh", "calf", "foot"))}})


def walking(name, figure, slow=1.35):
    """One or more whole strides that join up, for a posed figure: (bone -> local turns from its pose, the hips'
    shift in metres, metres a second)."""
    spin, rest, path = read(name)
    n = len(path)
    across = path[-1] - path[0]
    legs = np.concatenate([log(np.swapaxes(spin["Hips"], 1, 2) @ spin[j]) for j in ("LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg")], axis=1)
    legs = np.hstack([legs, 6 * np.gradient(legs, axis=0)])
    best = (9e9, 0, 0)
    for a in range(int(0.2 * n), int(0.7 * n), 6):
        for b in range(a + 130, min(a + 480, int(0.9 * n)), 4):
            best = min(best, (float(np.linalg.norm(legs[a] - legs[b])), a, b))
    _, a, b = best
    frames = round((b - a) / 5 * slow)
    at = np.linspace(a, b, frames + 1).round().astype(int)
    across = path[b] - path[a]
    home = turn((0, 0, 1), -math.pi / 2 - math.atan2(across[1], across[0]))  # it walks to its own front
    now = {}
    for k, bone in enumerate(figure.bones):
        if bone in PAIRS:
            j = PAIRS[bone]
            ours = figure.end[k] - figure.start[k]
            fit = aim(ours, rest[j]) if bone.startswith(("upperarm", "lowerarm", "hand", "thigh", "calf")) else np.eye(3)
            now[bone] = home @ spin[j][at] @ fit @ figure.rot[k].T
    local = _locals(now)
    ramp = np.linspace(0, 1, frames + 1)[:, None]
    for v in local.values():  # the ends meet
        v -= (v[-1] - v[0]) * (ramp - 0.5)
    move = (path[at] - path[a]) @ home.T
    speed = float(np.linalg.norm(across[:2]))
    move -= ramp * move[-1]
    move[:, 2] -= move[:, 2].mean()
    ratio = figure.at("pelvis")[2] / float(path[at, 2].mean())
    return local, move * ratio, speed * ratio / (frames / 24)
