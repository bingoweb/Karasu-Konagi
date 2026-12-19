"""The human body for Claude's critical scenes: a real anatomy (MakeHuman, CC0) that is posed by
saying where each limb points, skinned here in numpy so that no armature is left in the scene.

    body = Figure("adam_yasli")
    points = body.pose({"thigh_l": (0.6, -0.8, -0.1), "head": (0, -0.5, 0.9)})

Axes: x the body's left, -y its front, z up; metres. varlik/insan_yap.py made the asset.
"""
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np

ASSETS = Path(__file__).resolve().parent / "varlik"
SKIN = ASSETS / "insan_deri.jpg"


@lru_cache(maxsize=1)
def _asset():
    with np.load(ASSETS / "insan.npz") as data:
        own = {k: data[k] for k in data.files}
    with np.load(ASSETS / "yontma.npz") as data:  # the same body drawn onto a sculptor's anatomy (yontma_yap.py)
        return own | {k: data[k] for k in data.files}


def turn(axis, angle):
    """The rotation matrix about an axis by angle radians."""
    x, y, z = np.asarray(axis, np.float64) / np.linalg.norm(axis)
    k = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def aim(a, b):
    """The shortest rotation that brings direction a to direction b."""
    a, b = (np.asarray(v, np.float64) / np.linalg.norm(v) for v in (a, b))
    axis, c = np.cross(a, b), float(a @ b)
    if np.linalg.norm(axis) < 1e-6:
        return np.eye(3) if c > 0 else turn((1, 0, 0) if abs(a[0]) < 0.9 else (0, 1, 0), np.pi)
    return turn(axis, np.arctan2(np.linalg.norm(axis), c))


class Figure:
    def __init__(self, variant="adam_yasli"):
        data = _asset()
        self.rest = data[f"{variant}_v"].astype(np.float64)
        self.start, self.end = (data[f"{variant}_{k}"].astype(np.float64) for k in ("bas", "uc"))
        self.quads, self.uv = data["quads"].astype(np.int32), data["uv"]
        self.bones = [str(b) for b in data["bones"]]
        self.parents, self.weights = data["parents"], data["weights"].astype(np.float64)

    def pose(self, points=None, turns=None, spins=None, firm=0.0):
        """points: {bone: the direction it points in}; turns: {bone: (axis, radians)}, on top of
        that; spins: {bone: how it is turned in the world}, before both. A bone not named follows its
        parent. firm: 0 to 1, how far the joints keep their volume (dual quaternions). Returns the vertices; self.at(bone) then
        gives where that bone starts."""
        points, turns, spins = points or {}, turns or {}, spins or {}
        unknown = (set(points) | set(turns)) - set(self.bones)
        if unknown:
            raise KeyError(f"no such bone: {sorted(unknown)}")
        rot, place = [], []
        for k, name in enumerate(self.bones):
            p = self.parents[k]
            r = rot[p] if p >= 0 else np.eye(3)
            here = rot[p] @ self.start[k] + place[p] if p >= 0 else self.start[k]
            if name in spins:
                r = spins[name]
            if name in points:
                r = aim(r @ (self.end[k] - self.start[k]), points[name]) @ r
            if name in turns:
                r = turn(*turns[name]) @ r
            rot.append(r)
            place.append(here - r @ self.start[k])
        rot, place = np.array(rot), np.array(place)
        self.rot = rot
        self.now = np.einsum("kij,kj->ki", rot, self.start) + place
        blend = np.einsum("vk,kij->vij", self.weights, rot)
        plain = np.einsum("vij,vj->vi", blend, self.rest) + self.weights @ place
        return plain if firm <= 0 else (1 - firm) * plain + firm * self._whole(rot, place)

    def _whole(self, rot, place):
        """Dual quaternion skinning: a lowered arm does not crush the shoulder, a bent elbow does not go flat."""
        from mathutils import Matrix
        q = np.array([Matrix(r.tolist()).to_quaternion()[:] for r in rot])

        def times(a, b):
            return np.concatenate([a[..., :1] * b[..., :1] - (a[..., 1:] * b[..., 1:]).sum(axis=-1, keepdims=True),
                                   a[..., :1] * b[..., 1:] + b[..., :1] * a[..., 1:] + np.cross(a[..., 1:], b[..., 1:])], axis=-1)

        dual = 0.5 * times(np.hstack([np.zeros((len(q), 1)), place]), q)
        lead = q[self.weights.argmax(axis=1)]
        w = self.weights * np.where(lead @ q.T < 0, -1.0, 1.0)
        a, b = w @ q, w @ dual
        size = np.linalg.norm(a, axis=1, keepdims=True)
        a, b = a / size, b / size
        shift = 2 * times(b, a * (1, -1, -1, -1))[:, 1:]
        c = np.cross(a[:, 1:], self.rest) + a[:, :1] * self.rest
        return self.rest + 2 * np.cross(a[:, 1:], c) + shift

    def at(self, bone):
        return self.now[self.bones.index(bone)]

    def part(self, bones, share=0.5):
        """Which vertices belong to the named bones by at least share of their weight."""
        return self.weights[:, [self.bones.index(b) for b in bones]].sum(axis=1) >= share

    def mesh(self, name, points, keep=None):
        """The posed body as a mesh with its UVs; keep: only these vertices' faces."""
        quads, uv = self.quads, self.uv
        if keep is not None:
            chosen = keep[quads].all(axis=1)
            quads, uv = quads[chosen], uv[chosen]
        used, index = np.unique(quads, return_inverse=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points[used].tolist(), [], index.reshape(-1, 4).tolist())
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1).astype(np.float32))
        mesh.shade_smooth()
        mesh.update()
        return mesh
