"""Makes yontma.npz: the bodies of the dead with a sculptor's anatomy instead of MakeHuman's averages.

The realistic male and female of Blender Studio's Human Base Meshes 1.4.1 (CC0) were sculpted by hand: shoulder
blades, elbows and wrists are where they are in a person. Our own body, with its skeleton, weights and photographed
skin, is posed as the sculpture stands and then drawn onto it, stiffly first and ever more closely. The old face and the
hands stay ours. What is finer than our mesh is kept as a relief over the mesh divided twice (<name>_ince). Run once:

    blender -b human_base_meshes_bundle.blend --disable-autoexec -P yontma_yap.py [-- <folder for check renders>]
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from sahne.figur import Figure  # noqa: E402
from sahne.ortak import smooth_step  # noqa: E402
from sahne.zehra import _dense  # noqa: E402

MAN, WOMAN = "GEO-body_male_realistic", "GEO-body_female_realistic"
# name: the sculpture, our body nearest to it, whose face it wears (the flesh of the starved goes later, in kemik.py)
PAIRS = {"yontma_adam": (MAN, "orman_koylu", "orman_koylu"), "yontma_kadin": (WOMAN, "orman_kadin", "orman_kadin"),
         "yontma_kuru": (MAN, "orman_koylu", "orman_kuru"), "yontma_kadin_kuru": (WOMAN, "orman_kadin", "orman_kadin_kuru")}
FINGERS = ("thumb", "index", "middle", "ring", "pinky")


def sculpture(name):
    """The sculpted body: points in metres, x its left, feet on 0; and its triangles."""
    o = bpy.data.objects[name]
    if o.name not in bpy.context.view_layer.objects:
        bpy.context.scene.collection.objects.link(o)
    o.hide_viewport = False
    for m in o.modifiers:
        if m.type == "MULTIRES":
            m.levels = 2
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    v, t = np.empty(len(mesh.vertices) * 3, np.float32), np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.vertices.foreach_get("co", v)
    mesh.loop_triangles.foreach_get("vertices", t)
    v = v.reshape(-1, 3).astype(np.float64) @ np.array(o.matrix_world.to_3x3()).T
    ev.to_mesh_clear()
    v[:, 0] -= (v[:, 0].min() + v[:, 0].max()) / 2
    v[:, 2] -= v[:, 2].min()
    return v, t.reshape(-1, 3)


def normals(v, quads):
    n = np.zeros_like(v)
    face = np.cross(v[quads[:, 2]] - v[quads[:, 0]], v[quads[:, 3]] - v[quads[:, 1]])
    for k in range(4):
        np.add.at(n, quads[:, k], face)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def stand_alike(figure, goal):
    """Our body in the sculpture's stance, limbs as long as its limbs: (points, joint starts, joint ends)."""
    points = figure.rest.copy()
    low = points[:, 2].min()
    grow = np.ptp(goal[:, 2]) / np.ptp(points[:, 2])
    figure.rest = (points - (0, 0, low)) * grow
    figure.start, figure.end = ((p - (0, 0, low)) * grow for p in (figure.start, figure.end))
    at = {b: figure.start[k] for k, b in enumerate(figure.bones)}
    point = {}
    for side, s in (("l", 1), ("r", -1)):
        tip = goal[np.argmax(goal[:, 0] * s)]
        ours = figure.rest[np.argmax(figure.rest[:, 0] * s)]
        lengths = np.cumsum([np.linalg.norm(at[f"lowerarm_{side}"] - at[f"upperarm_{side}"]),
                             np.linalg.norm(at[f"hand_{side}"] - at[f"lowerarm_{side}"]), np.linalg.norm(ours - at[f"hand_{side}"])])
        shoulder = at[f"upperarm_{side}"]
        way = tip - shoulder
        far = (goal - shoulder) @ way / (way @ way)
        arm = goal[:, 0] * s > abs(shoulder[0]) * 0.9
        elbow, wrist = (goal[arm & (np.abs(far - f) < 0.02)].mean(axis=0) for f in lengths[:2] / lengths[2])
        point[f"upperarm_{side}"], point[f"lowerarm_{side}"] = elbow - shoulder, wrist - elbow
        point[f"hand_{side}"] = tip - wrist
        hip = at[f"thigh_{side}"]
        knee, ankle = (goal[(goal[:, 0] * s > 0) & (np.abs(goal[:, 2] - h) < 0.012) & (np.abs(goal[:, 0]) < 0.30)].mean(axis=0)
                       for h in (at[f"calf_{side}"][2], at[f"foot_{side}"][2] + 0.03))
        point[f"thigh_{side}"], point[f"calf_{side}"] = knee - hip, ankle - knee
        point[f"foot_{side}"] = figure.end[figure.bones.index(f"foot_{side}")] - at[f"foot_{side}"]
    posed = figure.pose(point, firm=0.7)
    ends = figure.now + np.einsum("kij,kj->ki", figure.rot, figure.end - figure.start)
    return posed, figure.now.copy(), ends


def draw_onto(v, quads, goal, tris, free):
    """v drawn onto the sculpture. free: 0 where a point only goes along with those round about it."""
    tree = BVHTree.FromPolygons(goal.tolist(), tris.tolist())
    edges = np.concatenate([quads[:, (a, b)] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
    edges = np.unique(np.concatenate([edges, edges[:, ::-1]]), axis=0)
    count = np.maximum(np.bincount(edges[:, 0], minlength=len(v)), 1)

    def spread(x):
        return np.stack([np.bincount(edges[:, 0], x[edges[:, 1], k], len(v)) for k in range(x.shape[1])], axis=1) / count[:, None]

    for rounds, reach, steps in ((400, 0.12, 10), (150, 0.08, 10), (50, 0.06, 10), (16, 0.05, 10), (5, 0.04, 8), (2, 0.03, 6)):
        for _ in range(steps):
            n = normals(v, quads)
            move, sure = np.zeros_like(v), np.zeros((len(v), 1))
            for k in np.flatnonzero(free > 0.02):
                near, face, _, far = tree.find_nearest(Vector(v[k]), reach)
                if near is not None and face.dot(Vector(n[k])) > 0.35:
                    move[k], sure[k] = np.array(near) - v[k], free[k]
            move *= sure
            mass = sure.copy()
            for _ in range(rounds):
                move, mass = 0.5 * move + 0.5 * spread(move), 0.5 * mass + 0.5 * spread(mass)
            v = v + 0.8 * move / np.maximum(mass, 1e-9) * (mass > 1e-9)
    return v


def check(parts, path):
    """The backs side by side, from the waist up, in clay."""
    sc = bpy.data.scenes.new("bak")
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", 1.15 * len(parts)
    cam.location, cam.rotation_euler = (0.575 * (len(parts) - 1), 4, 1.25), (1.5708, 0, 3.14159)
    for k, (v, faces) in enumerate(parts):
        keep = (v[faces][:, :, 2] > 1.0).all(axis=1) | (np.abs(v[faces][:, :, 0]) > 0.27).all(axis=1)
        me = bpy.data.meshes.new("m")
        me.from_pydata((v + (1.15 * k, 0, 0)).tolist(), [], faces[keep].tolist())
        me.shade_smooth()
        sc.collection.objects.link(bpy.data.objects.new("m", me))
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.show_cavity = "STUDIO", True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = 640 * len(parts), 640, path
    bpy.ops.render.render(write_still=True, scene="bak")
    bpy.data.scenes.remove(sc)


def main(look=None):
    out = {}
    with np.load(HERE / "insan.npz") as data:
        own = {k: data[k] for k in data.files}
    for name, (theirs, ours, face) in PAIRS.items():
        goal, tris = sculpture(theirs)
        figure = Figure(ours)
        body, start, end = stand_alike(figure, goal)
        w = {b: figure.weights[:, k] for k, b in enumerate(figure.bones)}
        hand = sum(w[b] for b in figure.bones if b.startswith(("hand", *FINGERS)))
        free = np.clip(1 - 1.6 * hand - 2.5 * np.clip(w["head"] - 0.25, 0, 1), 0, 1)
        done = draw_onto(body.copy(), figure.quads, goal, tris, free)
        move = done - body
        skull = move[w["head"] > 0.9].mean(axis=0)
        bone = figure.bones.index("head")
        big = np.ptp(body[w["head"] > 0.9][:, 2]) / np.ptp(own[f"{face}_v"][w["head"] > 0.9][:, 2])

        def worn(p):  # a point of that face, on this neck
            return (p - own[f"{face}_bas"][bone]) * big + start[bone] + skull

        edges = np.concatenate([figure.quads[:, (a, b)] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
        edges = np.concatenate([edges, edges[:, ::-1]])
        count = np.maximum(np.bincount(edges[:, 0], minlength=len(move)), 1)[:, None]

        def eased(x, rounds, where=1.0):
            for _ in range(rounds):
                near = np.stack([np.bincount(edges[:, 0], x[edges[:, 1], k], len(x)) for k in range(x.shape[1])], axis=1) / count
                x = x + 0.7 * where * (near - x)
            return x

        # The face and the hands go whole, and the skin between them and the sculpture is eased over some centimetres.
        keep = {"head": (eased((w["head"] > 0.75).astype(float)[:, None], 10), worn(own[f"{face}_v"].astype(np.float64)))}
        for side in "lr":
            mine = sum(w[b] for b in figure.bones if b.endswith(side) and b.startswith(("hand", *FINGERS)))
            keep[side] = (eased((mine > 0.6).astype(float)[:, None], 8), body + move[(mine > 0.05) & (mine < 0.35)].mean(axis=0))
        seam = np.zeros((len(move), 1))
        for share, where in keep.values():
            share = smooth_step(0.25, 1.0, share)
            move = (1 - share) * move + share * (where - body)
            seam = np.maximum(seam, smooth_step(0.0, 0.3, share) * smooth_step(1.0, 0.7, share))
        move = eased(move, 60, eased(seam, 4))
        free = free * (1 - np.clip(eased(seam, 6)[:, 0] * 1.5, 0, 1))
        done = body + move
        # A joint goes where the ring of skin round it went.
        shift = np.zeros_like(start)
        for k, b in enumerate(figure.bones):
            p = figure.parents[k]
            ring = figure.weights[:, k] * figure.weights[:, p] if p >= 0 else figure.weights[:, k]
            ring = ring if ring.sum() > 0.05 else figure.weights[:, k]
            shift[k] = (move * ring[:, None]).sum(axis=0) / max(ring.sum(), 1e-9)
        tail = np.array([shift[next((j for j, p in enumerate(figure.parents) if p == k), k)] for k in range(len(shift))])
        tree = BVHTree.FromPolygons(goal.tolist(), tris.tolist())
        fine, quads, _, (may,) = _dense(done, figure.quads, figure.uv, (free,), 2)
        n, relief = normals(fine, quads), np.zeros(len(fine))
        for k in np.flatnonzero(may > 0.05):
            for s in (1, -1):
                hit = tree.ray_cast(Vector(fine[k] - s * n[k] * 0.0005), Vector(s * n[k]), 0.012)
                if hit[0] is not None and hit[1].dot(Vector(n[k])) > 0.5 and (relief[k] == 0 or hit[3] < abs(relief[k]) + 0.0005):
                    relief[k] = s * (hit[3] - 0.0005) * min(1.0, may[k] * 1.2)
        out[f"{name}_ince"] = relief.astype(np.float16)
        off = np.array([tree.find_nearest(Vector(p))[3] for p in done[free > 0.9]])
        print("YONT", name, "boy", round(np.ptp(done[:, 2]), 3), "sapma mm ort", round(off.mean() * 1000, 2), "p99", round(np.percentile(off, 99) * 1000, 1), flush=True)
        out[f"{name}_v"] = done.astype(np.float32)
        out[f"{name}_bas"], out[f"{name}_uc"] = (start + shift).astype(np.float32), (end + tail).astype(np.float32)
        eyes = own[f"{face}_goz"].astype(np.float64)
        out[f"{name}_goz"] = np.hstack([worn(eyes[:, :3]), eyes[:, 3:] * big]).astype(np.float32)
        out[f"{name}_agiz"] = worn(own[f"{face}_agiz"].astype(np.float64)).astype(np.float32)
        if look:
            check([(body, figure.quads), (goal, tris), (fine + n * relief[:, None], quads)], str(Path(look) / f"{name}.png"))
    np.savez_compressed(HERE / "yontma.npz", **out)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None)
