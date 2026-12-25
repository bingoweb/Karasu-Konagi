"""What the fall left on the chapel path (docs/ODALAR.md, D7): the bearers let go of the seventh coffin, and it came down
across the hollow way. The mud stands up round it where it struck, clods lie where they were thrown, the lake's black water
has run out of it into the low places, and three of the ropes it hung by lie where they went slack. Used by lal_yolda.py
(`yol`); all of it is laid on the path only for this view."""
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import convex_hull_2d

KABA = Path(__file__).resolve().parent.parent / "kaba"
BUILT = ("dis", "gece", "orman", "yol", "oluler", "dilek", "taban", "ev", "arka", "duvar", "sapel_yolu")  # as cek.py reads them
RIDGE, AWAY, BROAD = 0.034, 0.050, 0.034  # the mud it pushed up: how high, how far from its boards, how broad
RUN = 0.40  # how far the water ran from it, about
STANDS = 0.036  # how deep it stands round its boards in the hollow of the way
HEMP = 0.0115  # half as thick as the ropes it hung by
# Where each rope comes out from under it and the places it lies through, from the coffin's middle: her feet are at -y, the
# visitor at -x
SLACK = (((-0.22, 0.22), (-0.44, 0.17), (-0.63, 0.22), (-0.72, 0.06), (-0.69, -0.13), (-0.84, -0.25), (-1.03, -0.17), (-1.15, -0.33)),
         ((-0.24, 0.52), (-0.46, 0.60), (-0.62, 0.78), (-0.50, 0.98), (-0.66, 1.16)),
         ((0.18, -0.70), (0.34, -0.96), (0.22, -1.20), (0.40, -1.42)))


def tools():
    """What the path itself was built with: its ropes, its noise, its meshes."""
    g = {"HERE": KABA, "KABA_KOK": str(KABA), "KABA_TEK": False, "__name__": "kaba"}
    for name in BUILT:
        exec(compile((KABA / f"{name}.py").read_text(encoding="utf-8"), name, "exec"), g)
    return g


def outline(box, back):
    """The coffin's edge on the ground, seen from above."""
    m = np.array(back @ box.matrix_world)
    co = np.empty(len(box.data.vertices) * 3, np.float32)
    box.data.vertices.foreach_get("co", co)
    p = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[:, :2]
    return p[convex_hull_2d([Vector(q) for q in p.tolist()])]


def off(p, ring):
    """How far each place lies outside the ring; inside it, less than nothing."""
    a, b = ring, np.roll(ring, -1, axis=0)
    best, within = np.full(len(p), np.inf), np.ones(len(p), bool)
    turn = np.sign(np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]))
    for q, r in zip(a, b):
        e = r - q
        t = np.clip((p - q) @ e / max(e @ e, 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - q - t[:, None] * e, axis=1))
        within &= turn * (e[0] * (p[:, 1] - q[1]) - e[1] * (p[:, 0] - q[0])) >= 0
    return np.where(within, -best, best)


def press(ground, ring, flat, drift):
    """The mud driven up round it, more on the side it came down on, broken as clay breaks."""
    m, back = np.array(ground.matrix_world), np.array(flat.inverted())
    co = np.empty(len(ground.data.vertices) * 3, np.float32)
    ground.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    p = (co @ m[:3, :3].T + m[:3, 3]) @ back[:3, :3].T + back[:3, 3]
    near = np.flatnonzero((np.abs(p[:, 0]) < 0.9) & (np.abs(p[:, 1]) < 1.6))
    q = p[near, :2]
    d = off(q, ring)
    rough = 1 + 2.2 * drift(q[:, 0] * 7, q[:, 1] * 7, 811, 4) + 1.5 * drift(q[:, 0] * 31, q[:, 1] * 31, 812, 3)
    side = np.interp(q[:, 0], (-0.2, 0.3), (1.0, 0.55))
    up = RIDGE * side * np.maximum(rough, 0) * np.exp(-(((d - AWAY) / np.where(d < AWAY, 0.7 * BROAD, 1.3 * BROAD)) ** 2)) * (d > -0.02)
    pool = np.empty(len(ground.data.vertices), np.float32)  # where the path's own puddles stand the ground is a mirror: no ridge
    ground.data.attributes["islak"].data.foreach_get("value", pool)
    dry = np.clip((0.66 - pool[near]) / 0.15, 0, 1)
    drowned = int(((up > 0.005) & (dry < 1)).sum())
    up = up * dry
    co[near, 2] += (up / m[2, 2]).astype(np.float32)
    ground.data.vertices.foreach_set("co", co.ravel())
    ground.data.update()
    print("YOLDA kabaran camur", int((up > 0.01).sum()), "nokta, en cok mm", round(float(up.max()) * 1000), "su birikintisinde kalan", drowned, flush=True)


def water():
    """The lake's own water, black, standing."""
    m = bpy.data.materials.new("LAL_yol_su")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.004, 0.0045, 0.004, 1)
    b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = 0.035, 1.33
    return m


def spill(g, col, ring, flat, soil, floor):
    """The water that ran out of it: the mud black and wet all round, and in the low places it stands. Gives back how high it
    stands at a place, or nothing."""
    x, y = np.arange(-1.25, 0.95, 0.012), np.arange(-1.65, 1.35, 0.012)
    X, Y = np.meshgrid(x, y, indexing="ij")
    p = np.stack([X.ravel(), Y.ravel()], -1)
    world = np.array([flat @ Vector((*q, 0)) for q in p.tolist()])
    world[:, 2] = [soil(a, b) for a, b, _ in world]
    d, Z = off(p, ring), world[:, 2]
    beside = (d > 0.02) & (d < 0.32) & np.isfinite(Z)
    low = float(np.percentile(Z[beside], 12))
    tongue = g["drift"](p[:, 0] * 2.6, p[:, 1] * 2.6, 821, 4)
    # it goes further where the ground falls away, and leaves what stands high dry
    own = np.clip((RUN + 1.3 * tongue - 2.4 * np.maximum(Z - low, 0) - d) / 0.16, 0, 1) * np.isfinite(Z)
    q = g["grid_quads"](len(x), len(y))
    film = world.copy()
    film[:, 2] += 0.0025
    soup = g["Soup"]()
    soup.add(np.nan_to_num(film), q[(own[q].max(1) > 0.01) & (d[q].max(1) > -0.03)], own=own)
    ob = soup.mesh("LAL_yol_islak", col, [bpy.data.materials["SAPEL_tas_islak"]])
    ob.visible_shadow = False
    level = floor + STANDS
    pool = world.copy()
    pool[:, 2] = level
    stands = q[(Z[q].min(1) < level) & (own[q].max(1) > 0.25) & (d[q].max(1) > -0.03)]
    if len(stands):
        soup = g["Soup"]()
        soup.add(pool, stands)
        soup.mesh("LAL_yol_golcuk", col, [water()]).visible_shadow = False
    print("YOLDA su", int((own > 0.5).sum()), "islak nokta,", len(stands), "gölcük yüzü", flush=True)
    wet = np.zeros(len(p), bool)
    wet[stands.ravel()] = True
    back = flat.inverted()

    def height(a, b):
        u = back @ Vector((a, b, 0))
        i, j = round((u.x - x[0]) / 0.012), round((u.y - y[0]) / 0.012)
        return level if 0 <= i < len(x) and 0 <= j < len(y) and wet[i * len(y) + j] else float("-inf")
    return height


def slack(g, col, flat, soil):
    """The ropes as they fell: over the mud in lazy bends, wet, each with its end undone."""
    for k, way in enumerate(SLACK):
        way = np.array(way)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
        t = np.linspace(0, run[-1], int(run[-1] / 0.02))
        line = np.stack([np.interp(t, run, way[:, c]) for c in (0, 1)], 1)
        for _ in range(60):  # no corners
            line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[2:] + line[:-2])
        pts = [flat @ Vector((*q, 0)) for q in line.tolist()]
        high = np.array([soil(p.x, p.y) for p in pts])
        for _ in range(3):  # it bridges the small hollows
            high[1:-1] = np.maximum(high[1:-1], 0.5 * (high[2:] + high[:-2]) - 0.002)
        start = pts[0].copy()
        start.z = high[0]
        rel = [Vector((p.x, p.y, z + 0.6 * HEMP)) - start for p, z in zip(pts, high)]
        soup = g["Soup"]()
        g["rope"](soup, rel, HEMP, seed=930 + k, wet=[0.9, 0.7, 0.8, 0.6], undone=(0.11, 0.05, 0.16)[k])
        soup.mesh(f"LAL_yol_ip_{k + 1}", col, [bpy.data.materials["SAPEL_ip"]], Matrix.Translation(start))


def thrown(col, ring, flat, soil):
    """Clods struck out of the path, small ones further than big ones."""
    rnd = random.Random("lal-dusus")
    clods = [m for m in bpy.data.meshes if m.name.startswith("MEZAR_kesek_HARPUSTA") and m.name.endswith("_0")]
    done = 0
    while done < 110:
        q = np.array([[rnd.uniform(-1.3, 0.8), rnd.uniform(-1.6, 1.4)]])
        d = float(off(q, ring)[0])
        if d < 0.03 or rnd.random() > np.exp(-d / 0.20):
            continue
        size = min(0.030, rnd.lognormvariate(np.log(0.010 if d < 0.25 else 0.006), 0.5))
        p = flat @ Vector((*q[0], 0))
        c = bpy.data.objects.new(f"LAL_yol_kesek_{done:03d}", rnd.choice(clods))
        c.location, c.rotation_euler, c.scale = (p.x, p.y, soil(p.x, p.y) + size * 0.15), [rnd.uniform(0, 6.283) for _ in range(3)], (size,) * 3
        col.objects.link(c)
        done += 1
