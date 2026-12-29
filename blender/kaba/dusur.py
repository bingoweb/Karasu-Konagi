"""Loose things fall on what lies there and come to rest, every one in its own shape (user, 2026-12-27: what lies has its place from physics, never from
the eye).

The reckoning is done by a small program of its own, blender/arac/dusur: Rust, with the rigid bodies of Rapier; cargo builds it when it is first asked for.
Here the things and what they fall on are written down for it. Whoever may not stay where he came to rest is taken away, and the others have to show again
that they hold without him. What was reckoned once lies in var/kaba/dusus and is taken from there as long as nothing about it changes, neither the things nor
the program.
"""
import hashlib
import struct
import subprocess
import tempfile
import types
from pathlib import Path

import bpy
import numpy as np
from kaba import dosya
from kaba.otur import closed, skin
from mathutils import Matrix, Quaternion, Vector

TOOL = Path(__file__).resolve().parents[1] / "arac/dusur"
KEEP = Path(__file__).resolve().parents[2] / "var/kaba/dusus"
FINE, PARTS = 0.004, 256  # metres a part of a shape may stand off its skin, and into how many it is taken apart at most
LONGEST = 12.0  # seconds: who still moves then finds no rest
COARSE = 0.010  # metres: finer than this no ground is felt by what falls on it, and a scan's own three millimetres would take twice the time


def coarser(p, t):
    """A skin with all its points in one small cube made one, in their middle."""
    cell = np.floor((p - p.min(0)) / COARSE).astype(np.int64)
    many = cell.max(0) + 1
    _, one, share = np.unique((cell[:, 0] * many[1] + cell[:, 1]) * many[2] + cell[:, 2], return_inverse=True, return_counts=True)
    t = one[t]
    return np.stack([np.bincount(one, p[:, k]) / share for k in range(3)], -1), t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]


def ground_of(under, spots, wide):
    """What does not move, so far round them, as one skin. under: (object, how many metres it gives way)."""
    lo, hi = spots.min(0) - (wide, wide, 4.0), spots.max(0) + (wide, wide, 3.0)
    near = np.zeros(np.ceil(4 * (hi - lo)[:2]).astype(int) + 1, bool)  # along a whole shore only the ground they can reach
    at = np.stack(np.indices(near.shape), -1) / 4 + lo[:2]
    for q in spots[:, :2]:
        near |= ((at - q) ** 2).sum(-1) < wide ** 2
    v, f, n = [], [], 0
    for ob, soft in under:
        p, t = skin(ob.data)
        p = p @ np.array(ob.matrix_world.to_3x3()).T + np.array(ob.matrix_world.translation) - (0, 0, soft)
        if ob.matrix_world.determinant() < 0:  # mirrored, its faces would look into it, and what falls on it would be let through
            t = t[:, ::-1]
        t = t[((p[t].min(1) < hi) & (p[t].max(1) > lo)).all(1)]
        i, j = np.clip((4 * (p[t].mean(1)[:, :2] - lo[:2])).astype(int), 0, np.array(near.shape) - 1).T
        used, t = np.unique(t[near[i, j]], return_inverse=True)
        if not len(used):
            continue
        p, t = coarser(p[used], t.reshape(-1, 3))
        v.append(p)
        f.append(t + n)
        n += len(p)
    return np.concatenate(v), np.concatenate(f)


def rule(x, asks=(), seen=()):
    """All that a function decides by, on whatever line of its file it stands: what it does, every number it has at hand or takes from its file or from
    another, and the same of every function it calls. asks: which names are asked of a module."""
    if isinstance(x, types.ModuleType):
        return [(k, rule(getattr(x, k), (), seen)) for k in asks if hasattr(x, k)]
    if isinstance(x, (np.ndarray, Matrix, Vector)):
        return np.array(x).tobytes()
    if isinstance(x, (tuple, list)):
        return [rule(k, (), seen) for k in x]
    if isinstance(x, dict):
        return [(repr(k), rule(v, (), seen)) for k, v in x.items()]
    if not isinstance(x, types.FunctionType):
        return repr(x) if isinstance(x, (int, float, str, np.generic)) else sorted(map(repr, x)) if isinstance(x, (set, frozenset)) else type(x).__name__
    if x in seen:
        return x.__name__
    codes = [x.__code__]
    for c in codes:
        codes += [k for k in c.co_consts if isinstance(k, types.CodeType)]
    names = sorted({k for c in codes for k in c.co_names})
    has = dict(zip(x.__code__.co_freevars, (c.cell_contents for c in x.__closure__ or ()), strict=True)) | {k: x.__globals__[k] for k in names if k in x.__globals__}
    return [(c.co_code, c.co_names, [repr(k) for k in c.co_consts if not isinstance(k, types.CodeType)]) for c in codes], [(k, rule(v, names, (*seen, x))) for k, v in has.items()]


def told(v, t):
    return struct.pack("<II", len(v), len(t)) + v.astype("<f4").tobytes() + t.astype("<u4").tobytes()


def reckon(head, body):
    """What the program answers: for each thing its turn, its place and whether it came to rest."""
    with tempfile.TemporaryDirectory(prefix="karasu_dusur_") as folder:
        asked, answer = Path(folder) / "in.bin", Path(folder) / "out.bin"
        asked.write_bytes(head + body)
        if subprocess.run(["cargo", "run", "--release", "--locked", "--quiet", "--", str(asked), str(answer)], cwd=TOOL, check=False).returncode:
            raise SystemExit("DUSUR: olmadı, nedeni yukarıda")
        return np.frombuffer(answer.read_bytes(), "<f4").reshape(-1, 8)


def settle(things, under, weigh, rub, stays=None):
    """things: objects over the places where they come down, in the order they come; under: (object, how soft it is); weigh: kilos a cubic metre. stays(thing)
    says whether it may lie where it came to rest. Moves every object there; returns those that may not stay, or found no rest."""
    bpy.context.view_layer.update()  # until then an object that was just put somewhere still says it is where it was
    kinds = list(dict.fromkeys(o.data.name for o in things))
    skins = [closed(*skin(bpy.data.meshes[k]))[:2] for k in kinds]
    far = {k: float(np.linalg.norm(v, axis=1).max()) for k, (v, _) in zip(kinds, skins, strict=True)}
    reach = max(far[o.data.name] * max(o.matrix_world.to_scale()) for o in things)
    earth = ground_of(under, np.array([o.matrix_world.translation[:] for o in things]), 1.5 + reach)
    head = struct.pack("<fffIf", weigh, rub, FINE, PARTS, LONGEST) + told(*earth) + struct.pack("<I", len(kinds)) + b"".join(told(*s) for s in skins)

    def now(all_, lies):
        body = struct.pack("<I", len(all_))
        for o in all_:
            at, turn, size = o.matrix_world.decompose()
            body += struct.pack("<I3f4f3fI", kinds.index(o.data.name), *size, turn.x, turn.y, turn.z, turn.w, *at, lies)
        return body

    left, lies = list(things), False
    body = now(left, lies)
    reckoned_by = Path(__file__), *(TOOL / k for k in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml")), *(p for p in sorted(TOOL.glob("src/*.rs")) if p.name != "tests.rs")
    key = hashlib.sha1(repr(stays and rule(stays)).encode() + head + body + b"".join(p.read_bytes() for p in reckoned_by))
    kept = KEEP / f"{key.hexdigest()[:20]}.npz"
    if kept.exists():
        for o, m in zip(things, np.load(kept)["yer"], strict=True):
            if np.isnan(m[0, 0]):
                left.remove(o)
            else:
                o.matrix_world = Matrix(m.tolist())
        return [o for o in things if o not in left]
    while True:
        away = []
        for o, (*turn, x, y, z, rests) in zip(left, reckon(head, body).tolist(), strict=True):
            o.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), Quaternion((turn[3], *turn[:3])), o.matrix_world.to_scale())
            if not rests or stays and not stays(o):
                away.append(o)
        if not away:
            break
        left, lies = [o for o in left if o not in away], True
        body = now(left, lies)
    dosya.whole(kept, lambda to: np.savez(to, yer=np.array([np.array(o.matrix_world) if o in left else np.full((4, 4), np.nan) for o in things])))
    return [o for o in things if o not in left]
