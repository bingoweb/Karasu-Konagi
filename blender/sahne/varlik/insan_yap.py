"""Makes insan.npz and insan_deri.jpg, the human every figure in the critical scenes is built from.

Source: the MakeHuman base mesh, its age targets, its game rig and its old man's photographed
skin, all CC0, from the MPFB extension's data folders. Run once:
    uv run --no-project --with numpy --with pillow python -I insan_yap.py <mpfb/data> <user mpfb/data>
insan.npz: per variant the vertices (metres; x the body's left, -y its front, z up) and joints;
the eyes (left and right: middle, radius); quads and their UVs; the teeth and the
tongue (agiz: vertices, quads, 1 where it is tongue); the bones' names, parents and weights.
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BODY = 13380  # the body's own vertices; the helpers follow them
VARIANTS = {name: ((f"caucasian-{kind}", 1.0), (f"universal-{kind}-{build}", share)) for name, kind, build, share in (
    ("adam_yasli", "male-old", "minmuscle-averageweight", 0.5),
    ("kadin_yasli", "female-old", "minmuscle-averageweight", 0.5),
    ("adam", "male-young", "maxmuscle-averageweight", 0.15),
    ("kadin", "female-young", "averagemuscle-minweight", 0.5))}
FACE = "../expression/units/caucasian/"
VARIANTS["adam_ciglik"] = (*VARIANTS["adam_yasli"], *((FACE + name, share) for name, share in (
    ("mouth-open", 1.0), ("eye-left-closure", 0.9), ("eye-right-closure", 1.0), ("eyebrows-left-inner-up", 0.8),
    ("eyebrows-right-inner-up", 0.8), ("eyebrows-left-down", 0.5), ("eyebrows-right-down", 0.3),
    ("nose-left-elevation", 0.8), ("nose-right-elevation", 0.5), ("neck-platysma", 1.0), ("mouth-depression", 0.5))))
# The drowned villagers: swollen faces gone slack, no two sides alike; nothing in them is surprised any more.
SWOLLEN = (("../head/head-fat-incr", 0.6), ("../cheek/l-cheek-volume-incr", 0.5), ("../cheek/r-cheek-volume-incr", 1.0),
           ("../cheek/l-cheek-trans-down", 0.8), ("../cheek/r-cheek-trans-down", 1.0), ("../cheek/l-cheek-inner-decr", 0.8),
           ("../eyes/l-eye-bag-incr", 1.0), ("../eyes/r-eye-bag-incr", 1.0), ("../eyes/l-eye-corner1-down", 0.8),
           ("../eyes/r-eye-corner1-down", 1.0), ("../eyes/l-eye-push2-in", 0.6), ("../eyes/r-eye-push2-in", 0.6),
           ("../asym/asym-eye-1-l", 0.8), ("../asym/asym-cheek-1-r", 1.0), (FACE + "eyebrows-left-extern-up", -0.5),
           (FACE + "eyebrows-right-down", 0.5))
# The woman of the three photographs, behind the wet cloth: a mouth opened further than it goes.
VARIANTS["kadin_ciglik"] = (*VARIANTS["kadin"], (FACE + "mouth-open", 1.5), (FACE + "mouth-depression", 1.0),
                            (FACE + "mouth-elevation", 0.6), (FACE + "neck-platysma", 1.0),
                            ("../cheek/l-cheek-volume-decr", 1.0), ("../cheek/r-cheek-volume-decr", 1.0),
                            ("../cheek/l-cheek-bones-incr", 0.6), ("../cheek/r-cheek-bones-incr", 0.6))
VARIANTS["koylu"] = (*VARIANTS["adam_yasli"], *SWOLLEN, (FACE + "mouth-open", 1.15), (FACE + "mouth-depression", 1.0),
                     (FACE + "mouth-corner-puller", -0.3), ("../chin/chin-jaw-drop-incr", 1.0), ("../asym/asym-jaw-1-l", 1.0),
                     ("../asym/asym-mouth-1-l", 1.0), ("../mouth/mouth-scale-horiz-incr", 0.6),
                     ("../mouth/mouth-upperlip-volume-decr", 1.0), ("../mouth/mouth-lowerlip-middle-down", 0.6),
                     (FACE + "eye-right-closure", 0.55), (FACE + "eye-left-opened-up", 0.35))
VARIANTS["koylu_kadin"] = (*VARIANTS["kadin_yasli"], *SWOLLEN, (FACE + "mouth-open", 0.45), (FACE + "mouth-depression", 0.8),
                           (FACE + "eye-left-opened-up", 0.7), (FACE + "eye-right-opened-up", 0.4))

# The unburied of the last years, in the forest: old, starved to the bone, hollow in the cheeks.
WASTED = tuple((f"../arms/{s}-{part}-decr", 0.7) for s in "lr" for part in ("upperarm-fat", "lowerarm-fat", "upperarm-muscle", "upperarm-shoulder-muscle")) + (
    ("../cheek/l-cheek-volume-decr", 1.0), ("../cheek/r-cheek-volume-decr", 1.0), ("../cheek/l-cheek-bones-incr", 0.7),
    ("../cheek/r-cheek-bones-incr", 0.7), ("../torso/torso-muscle-pectoral-decr", 0.8), ("../torso/torso-muscle-dorsi-decr", 0.8),
    ("../eyes/l-eye-push2-in", 0.8), ("../eyes/r-eye-push2-in", 0.8), (FACE + "mouth-open", 0.8), (FACE + "mouth-depression", 0.8),
    (FACE + "eye-left-opened-up", 0.5), (FACE + "eye-right-opened-up", 0.2))


def in_proportion(upper, fore, thigh, shin, head, trunk, shoulder, hip):
    """Shares that bring the raw body to measured human proportions of its height (Drillis and Contini): head 0.13,
    upper arm 0.17, forearm 0.146, thigh and shin 0.24, shoulder joints 0.215, hips 0.11. The aged bodies come with
    a large head, short arms and a thigh shorter than the shin. Solved by least squares over the joints."""
    return (("../arms/measure-upperarm-length-incr", upper), ("../arms/measure-lowerarm-length-incr", fore),
            ("../legs/upperlegs-height-incr", thigh), ("../legs/lowerlegs-height-decr", shin), ("../head/head-scale-vert-decr", head),
            ("../head/head-scale-horiz-decr", head), ("../head/head-scale-depth-decr", head), ("../torso/torso-scale-vert-incr", trunk),
            ("../torso/torso-scale-horiz-incr", shoulder), ("../hip/hip-scale-horiz-decr", hip))


VARIANTS["orman_adam"] = (*VARIANTS["adam"], *in_proportion(0.67, 0.0, 0.0, 0.11, 0.0, 0.28, 0.0, 0.5))
VARIANTS["orman_koylu"] = (*VARIANTS["koylu"], *in_proportion(0.87, 0.41, 0.27, 0.29, 0.64, 0.43, 0.20, 0.7))
VARIANTS["orman_kadin"] = (*VARIANTS["koylu_kadin"], *in_proportion(0.71, 0.18, 0.11, 0.0, 0.34, 0.0, 0.45, 0.5))
VARIANTS["orman_kuru"] = (*in_proportion(0.84, 0.39, 0.24, 0.31, 0.29, 0.30, 0.17, 0.7), ("caucasian-male-old", 1.0), ("universal-male-old-minmuscle-minweight", 1.0), *WASTED)
VARIANTS["orman_kadin_kuru"] = (*in_proportion(0.69, 0.15, 0.07, 0.01, 0.45, 0.0, 0.39, 0.9), ("caucasian-female-old", 1.0), ("universal-female-old-minmuscle-minweight", 1.0), *WASTED)

# The child on the shore: about eight, slight.
VARIANTS["cocuk"] = (("caucasian-male-child", 1.0), ("universal-male-child-averagemuscle-minweight", 0.5))


def upright(points):
    return np.stack([points[:, 0], -points[:, 2], points[:, 1]], axis=1) * 0.1


def main(data, user):
    vertices, texture, faces, uvs, joints, group = [], [], [], [], {}, ""
    eyes = {"helper-l-eye": set(), "helper-r-eye": set()}
    mouth = {"helper-upper-teeth": [], "helper-lower-teeth": [], "helper-tongue": []}
    for line in (data / "3dobjs" / "base.obj").read_text(encoding="utf-8").splitlines():
        part = line.split()
        if not part or part[0] not in ("v", "vt", "g", "f"):
            continue
        if part[0] == "v":
            vertices.append([float(x) for x in part[1:4]])
        elif part[0] == "vt":
            texture.append([float(x) for x in part[1:3]])
        elif part[0] == "g":
            group = part[1]
        else:
            corner = [[int(y) - 1 for y in x.split("/")[:2]] for x in part[1:]]
            if group == "body":
                assert len(corner) == 4
                faces.append([c[0] for c in corner])
                uvs.append([texture[c[1]] for c in corner])
            elif group in eyes:
                eyes[group].update(c[0] for c in corner)
            elif group in mouth:
                mouth[group].append([c[0] for c in corner])
            elif group.startswith("joint-"):
                joints.setdefault(group, set()).update(c[0] for c in corner)
    base = np.array(vertices, np.float64)
    rig = json.loads((data / "rigs/standard/rig.game_engine.json").read_text(encoding="utf-8"))
    bite = np.array([f for part in mouth.values() for f in part], np.int64)
    inner, bite = np.unique(bite, return_inverse=True)
    weight = json.loads((data / "rigs/standard/weights.game_engine.json").read_text(encoding="utf-8"))["weights"]
    names = []
    while len(names) < len(rig):  # parents before children
        names += [n for n in rig if n not in names and (not rig[n]["parent"] or rig[n]["parent"] in names)]
    out = {"quads": np.array(faces, np.uint16), "uv": np.array(uvs, np.float32), "bones": np.array(names),
           "parents": np.array([names.index(rig[n]["parent"]) if rig[n]["parent"] else -1 for n in names], np.int16)}
    out["agiz_quads"] = bite.reshape(-1, 4).astype(np.uint16)
    out["agiz_dil"] = np.repeat([0, 0, 1], [len(part) for part in mouth.values()]).astype(np.uint8)
    w = np.zeros((BODY, len(names)), np.float32)
    for k, name in enumerate(names):
        for i, value in weight[name]:
            if i < BODY:
                w[i, k] = value
    out["weights"] = (w / np.maximum(w.sum(axis=1, keepdims=True), 1e-6)).astype(np.float16)

    def end(points, where):
        if where["strategy"] == "CUBE":
            return points[sorted(joints[where["cube_name"]])].mean(axis=0)
        if where["strategy"] == "VERTEX":
            return points[where["vertex_index"]]
        return points[where["vertex_indices"]].mean(axis=0)

    for name, targets in VARIANTS.items():
        points = base.copy()
        for target, share in targets:
            packed = (data / "targets" / "macrodetails" / f"{target}.target.gz").read_bytes()
            lines = [line.split() for line in gzip.decompress(packed).decode().splitlines()]
            moves = [line for line in lines if len(line) == 4 and line[0].isdigit()]
            if not moves:
                raise ValueError(f"{target}: an empty target")
            for part in moves:
                points[int(part[0])] += [share * float(x) for x in part[1:]]
        points = upright(points)
        balls = [points[sorted(v)] for v in eyes.values()]  # left, right: middle and radius
        balls = [(*(b.min(axis=0) + b.max(axis=0)) / 2, np.ptp(b, axis=0).max() / 2) for b in balls]
        out[f"{name}_goz"] = np.array(balls, np.float32)
        out[f"{name}_v"] = points[:BODY].astype(np.float32)
        if name.startswith(("koylu", "orman")):  # the only ones whose mouths are seen into
            out[f"{name}_agiz"] = points[inner].astype(np.float32)
        out[f"{name}_bas"] = np.array([end(points, rig[n]["head"]) for n in names], np.float32)
        out[f"{name}_uc"] = np.array([end(points, rig[n]["tail"]) for n in names], np.float32)
    here = Path(__file__).resolve().parent
    np.savez_compressed(here / "insan.npz", **out)
    skin = user / "skins/old_caucasian_male/old_lightskinned_male_diffuse.png"
    Image.open(skin).convert("RGB").save(here / "insan_deri.jpg", quality=90)
    for name in VARIANTS:
        print(name, out[f"{name}_v"].min(axis=0), out[f"{name}_v"].max(axis=0))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
