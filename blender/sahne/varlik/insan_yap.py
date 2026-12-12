"""Makes insan.npz and insan_deri.jpg, the human every figure in the critical scenes is built from.

Source: the MakeHuman base mesh, its age targets, its game rig and its old man's photographed
skin, all CC0, from the MPFB extension's data folders. Run once:
    uv run --no-project --with numpy --with pillow python -I insan_yap.py <mpfb/data> <user mpfb/data>
insan.npz: per variant the vertices (metres; x the body's left, -y its front, z up) and joints;
quads and their UVs, the bones' names, parents and weights.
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


def upright(points):
    return np.stack([points[:, 0], -points[:, 2], points[:, 1]], axis=1) * 0.1


def main(data, user):
    vertices, texture, faces, uvs, joints, group = [], [], [], [], {}, ""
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
            elif group.startswith("joint-"):
                joints.setdefault(group, set()).update(c[0] for c in corner)
    base = np.array(vertices, np.float64)
    rig = json.loads((data / "rigs/standard/rig.game_engine.json").read_text(encoding="utf-8"))
    weight = json.loads((data / "rigs/standard/weights.game_engine.json").read_text(encoding="utf-8"))["weights"]
    names = []
    while len(names) < len(rig):  # parents before children
        names += [n for n in rig if n not in names and (not rig[n]["parent"] or rig[n]["parent"] in names)]
    out = {"quads": np.array(faces, np.uint16), "uv": np.array(uvs, np.float32), "bones": np.array(names),
           "parents": np.array([names.index(rig[n]["parent"]) if rig[n]["parent"] else -1 for n in names], np.int16)}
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
        out[f"{name}_v"] = points[:BODY].astype(np.float32)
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
