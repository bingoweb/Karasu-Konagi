"""D7: the path from the back of the house to the chapel (user choice 2026-12-19), run after duvar.py in the same namespace.

For three generations the washed dead were carried down here on men's shoulders. Each of the seven villages had its own
resting stone beside the path, as long as a man, where the bearers set the coffin down, lit a candle and left the rope,
because a rope that comes home draws another dead one after it. Since the fortieth night of the unfinished funeral no
coffin has reached the graveyard: seven are still on the way, and when nobody looks they go on to the next stone.

SAPEL_YOLU carries what the game needs: the path's points and the place of every stone. Which coffins are there is said
by each view (tabutlar, 8 = the one in the air); the game shows a coffin, its lid and its footprints together.
"""
import bmesh
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

CHAPEL_PATH = [(20.0, 20.0), (24.0, 27.0), (29.0, 33.0), (36.0, 36.0), (41.0, 41.0), (45.0, 48.0), (52.0, 51.5), (58.0, 50.5), (62.0, 52.6)]
RESTS = (12.0, 18.0, 24.0, 30.0, 36.0, 42.0, 48.0)  # metres along the path
STRIP, GRAIN = 2.3, 0.020  # half the width that is laid anew, and how fine


# --- The line and the ground ----------------------------------------------------------------------------

def chapel_line():
    """The path every GRAIN metres: points, directions, distances."""
    line = [Vector(p) for p in CHAPEL_PATH]
    for _ in range(3):
        line = [line[0]] + [q for a, b in zip(line, line[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [line[-1]]
    pts = np.array([p[:] for p in line])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    s = np.arange(0, run[-1], GRAIN)
    P = np.stack([np.interp(s, run, pts[:, k]) for k in (0, 1)], -1)
    D = np.gradient(P, axis=0)
    for _ in range(3):  # no kink where two chords meet
        D = np.stack([np.convolve(np.pad(D[:, k], 20, mode="edge"), np.ones(41) / 41, "valid") for k in (0, 1)], -1)
    return s, P, D / np.hypot(*D.T)[:, None]


def wood_floor():
    """The height of the forest floor and the terrace's bank, quick to ask for many points."""
    x0, y0, cell = 12.0, 14.0, 0.25
    nx, ny = 232, 188
    grid = np.array([[soil(x0 + i * cell, y0 + j * cell) for i in range(nx)] for j in range(ny)])

    def low(x, y):
        u, v = np.clip((np.asarray(x) - x0) / cell, 0, nx - 1.001), np.clip((np.asarray(y) - y0) / cell, 0, ny - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        z = (grid[j, i] * (1 - u) + grid[j, i + 1] * u) * (1 - v) + (grid[j + 1, i] * (1 - u) + grid[j + 1, i + 1] * u) * v
        out = np.asarray(y) - TERRACE[3]
        return np.where(out <= 0, yard_at(np.asarray(x), np.asarray(y)), np.maximum(z, TOP - 0.05 - out * (TOP + 1.8) / 2.6))
    return low


class Rest:
    """One resting stone: its place, its own axes (x to the chapel, y to the left), how high and how crooked it stands."""
    def __init__(self, k, s, P, D, low):
        rnd = random.Random(f"{SEED}-tas-{k}")
        i = int(RESTS[k] / GRAIN)
        self.k, self.s, self.side = k + 1, RESTS[k], 1 if k % 2 == 0 else -1  # left and right by turns
        self.d, self.way = Vector(D[i]), Vector(P[i])
        self.n = Vector((-self.d.y, self.d.x))
        self.at = self.way + self.n * self.side * 0.92
        self.tall = {3: 0.47, 5: 0.40}.get(k + 1, rnd.uniform(0.60, 0.70))  # two have sunk
        self.z = float(low(*self.at))
        yaw = math.atan2(self.d.y, self.d.x) + rnd.gauss(0, 0.05)
        lean = (rnd.gauss(0, 0.030) - 0.02 * self.side, rnd.gauss(0, 0.022) + (0.07 if k == 4 else 0))
        self.frame = Matrix.Translation((*self.at, self.z + self.tall)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(lean[0], 4, "X") @ Matrix.Rotation(lean[1], 4, "Y")
        self.toward = -self.side  # the path lies on this side of its own y axis


def lay_path(col, line, rests, low):
    """Trodden by three generations of men under a load: sunk, wet, roots across it, leaf litter where nobody steps."""
    s, P, D = line
    u = np.arange(-STRIP, STRIP + 1e-6, GRAIN)
    S, U = np.meshgrid(s, u, indexing="ij")
    N = np.stack([-D[:, 1], D[:, 0]], -1)
    X, Y = P[:, None, 0] + N[:, None, 0] * u[None], P[:, None, 1] + N[:, None, 1] * u[None]
    drawn = 0.12 * 2 * drift(S * 0.35, S * 0, 201, 2)  # men do not walk along a ruler
    worn = np.exp(-np.abs((U - drawn) / (0.40 + 0.10 * drift(S * 0.6, S * 0 + 5, 202, 2))) ** 3)
    for r in rests:  # where they set it down and stood
        worn = np.maximum(worn, 0.85 * np.exp(-((S - r.s) / 1.15) ** 4 - ((U - r.side * 0.35) / 0.42) ** 4))
    leaves = scan(LIB / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", 2.0)
    clods = scan(LIB / f"materials/{LOOSE}_disp_2k.png", 1.0)  # the smooth mud scan rose in waves, like modelled clay
    edge = np.clip((STRIP - np.abs(U) + 0.35 * drift(X * 1.3, Y * 1.3, 203, 3)) / 0.55, 0, 1)
    edge = edge * edge * (3 - 2 * edge)
    way = np.abs(U - drawn) + 0.09 * drift(X * 2.1, Y * 2.1, 207, 3)  # a hollow way: cut down between two ragged banks of earth
    for r in rests:  # the stones stand on the bank, not in the cut
        way += 0.34 * np.exp(-((S - r.s) / 1.35) ** 6) * np.clip((U * r.side - 0.05) / 0.25, 0, 1)
    cut = np.clip((0.78 - way) / 0.24, 0, 1) * np.clip((Y - TERRACE[3] - 2.4) / 1.6, 0, 1)  # not into the body of the terrace
    cut = cut * cut * (3 - 2 * cut)
    bank = np.exp(-((way - 0.86) / 0.13) ** 2) * (TERRACE[3] + 2.4 < Y)
    torn = np.clip((1.22 - way + 0.10 * drift(X * 4, Y * 4, 209, 3)) / 0.30, 0, 1) * (TERRACE[3] + 2.4 < Y)  # the cut and its crest: bare
    # earth, where rain washes the litter off (under chopped husks the banks looked like combed fur)
    torn = torn * torn * (3 - 2 * torn)
    z = low(X, Y) - 0.06 + 0.135 * edge - 0.055 * worn - 0.23 * cut + 0.085 * bank * edge
    # the clods stand square to the ground they lie on and are measured along it: raised straight up, on a bank they were drawn out into folds
    rise = np.gradient(z, u, axis=1)
    down = np.cumsum(np.hypot(1, rise), axis=1) * GRAIN
    down -= down[:, [len(u) // 2]]
    clod = edge * ((1 - worn) * torn * 0.050 + worn * 0.030) * clods(S, down)
    across, along = soften(rise, 2), soften(np.gradient(z, s, axis=0), 2)
    z = z + clod + edge * ((1 - worn) * (1 - torn) * 0.040 * leaves(X, Y) + 0.05 * drift(X * 1.1, Y * 1.1, 204, 3) + 0.016 * drift(X * 6, Y * 6, 205, 3))
    z = z + worn * old_steps(S, U, drawn, rests)
    mean = z.copy()
    for _ in range(3):
        for ax in (0, 1):
            mean = box_mean(mean, 13, ax)
    hollow = worn * np.clip((mean - z - 0.004) / 0.022 - 0.9 * drift(X * 0.5, Y * 0.5, 206, 2), 0, 0.50)  # the deepest steps are soaked; water in them shone like scraps of paper
    rnd = random.Random(f"{SEED}-su")
    POOLS.clear()
    for at in (1.9, 13.6, 15.2, 22.5, 28.0, 33.5, 40.0, 46.5):  # and stands for days where the way dips: between the stones, never under the bearers' feet
        half, wide, aside = rnd.uniform(0.45, 0.95), rnd.uniform(0.15, 0.24), rnd.uniform(-0.12, 0.12)
        far = np.hypot((S - at) / half, (U - drawn - aside) / wide) + 0.45 * drift(X * 2.7, Y * 2.7, 208, 3)
        there, rim = far < 1, (far >= 1) & (far < 1.25)
        if there.any() and rim.any():
            z -= np.where(there, 0.10 * (1 - np.clip(far, 0, 1) ** 2), 0)  # a trodden-out basin, full to its own lowest edge
            level = np.quantile(z[rim], 0.12)
            under = there & (z < level)
            z[under], hollow[under] = level, 1.2
            wet = np.clip((level + 0.035 - z) / 0.035, 0, 1) * (far < 1.5)  # and the mud round it is soaked
            hollow = np.maximum(hollow, 0.62 * wet)
            edge_of = np.argwhere(under & (far > 0.45))
            POOLS.append([(int(a), float(U[a, b])) for a, b in edge_of[rnd.sample(range(len(edge_of)), min(16, len(edge_of)))]] if len(edge_of) else [])
    size = np.sqrt(1 + across ** 2 + along ** 2)
    clod = np.where(hollow > 1, 0, clod)
    X = X - clod * (across * N[:, None, 0] + along * D[:, None, 0]) / size
    Y = Y - clod * (across * N[:, None, 1] + along * D[:, None, 1]) / size
    z = z + clod * (1 / size - 1)
    ob = np_mesh("SAPEL_toprak", col, np.stack([X, Y, z], -1).reshape(-1, 3), grid_quads(*X.shape)[:, ::-1], [path_material()],
                 point={"camur": worn, "islak": hollow, "kesit": torn})
    tree = BVHTree.FromPolygons(np.stack([X, Y, z], -1).reshape(-1, 3).tolist(), grid_quads(*X.shape).tolist())

    def top(x, y):
        hit = tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        return hit[0].z if hit[0] else float(low(x, y))
    wood = bpy.data.objects["ZEMIN_orman"].data  # the coarse floor of the wood must not come up through it
    co = np.empty((len(wood.vertices), 3), np.float32)
    wood.vertices.foreach_get("co", co.ravel())
    sunk = wood.attributes.get("yol_indi") or wood.attributes.new("yol_indi", "FLOAT", "POINT")  # so that a rebuild does not sink it twice
    by = np.empty(len(co), np.float32)
    sunk.data.foreach_get("value", by)
    co[:, 2] += by
    by[:] = 0
    near = np.flatnonzero((co[:, 0] > 12) & (co[:, 0] < 70) & (co[:, 1] > TERRACE[3] - 1) & (co[:, 1] < 60))
    for k in range(0, len(near), 4000):
        part = near[k:k + 4000]
        d = np.sqrt(((co[part, None, :2] - P[None, ::10]) ** 2).sum(-1)).min(1)
        by[part] = 0.45 * np.clip((STRIP - 0.25 - d) / 0.35, 0, 1)
    co[:, 2] -= by
    sunk.data.foreach_set("value", by)
    wood.vertices.foreach_set("co", co.ravel())
    wood.update()
    print("SAPEL toprak", len(ob.data.vertices), "nokta", flush=True)
    return top


def box_mean(a, n, axis):
    """The mean over n cells along one axis."""
    pad = [(0, 0), (0, 0)]
    pad[axis] = (n // 2 + 1, n // 2)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis)
    hi, lo = (slice(n, None), slice(None, -n))
    return ((c[hi] - c[lo]) if axis == 0 else (c[:, hi] - c[:, lo])) / n


def old_steps(S, U, drawn, rests):
    """Three generations of bearers, two by two, always the same way: their steps have run into each other."""
    foot = np.load(str(LIB / "models" / "human_track_hatala" / "iz.npy"))
    for ax in (0, 1):  # forty winters have rounded them
        foot = box_mean(box_mean(foot, 15, ax), 15, ax)
    rows, cols = foot.shape
    rnd = random.Random(f"{SEED}-eski-iz")
    out = np.zeros(S.shape)
    half = int(0.19 / GRAIN)
    for _ in range(620):
        s0 = rnd.uniform(0.5, S[-1, 0] - 0.5)
        i, side = int(s0 / GRAIN), rnd.choice((-1, 1))
        u0 = float(drawn[i, 0]) + rnd.choice((-0.2, 0.2)) + side * 0.07 + rnd.gauss(0, 0.07)
        j = int((u0 + STRIP) / GRAIN)
        win = (slice(max(0, i - half), i + half + 1), slice(max(0, j - half), j + half + 1))
        a, b, yaw, size = S[win] - s0, U[win] - u0, rnd.gauss(0.10 * side, 0.12), rnd.uniform(0.95, 1.12)
        fa = (a * math.cos(yaw) + b * math.sin(yaw)) / size * 1000 + cols / 2
        fb = (-a * math.sin(yaw) + b * math.cos(yaw)) / size * 1000 * side + rows / 2
        ok = (fa >= 0) & (fa < cols - 1) & (fb >= 0) & (fb < rows - 1)
        out[win] = np.minimum(out[win] * 0.75, 0) + np.where(ok, foot[np.clip(fb.astype(int), 0, rows - 1), np.clip(fa.astype(int), 0, cols - 1)], 0) * rnd.uniform(1.0, 2.0)
    return np.maximum(out, -0.06)


def drab(nt, colour, sat, rgb):
    """The scan's mud is red; here it is grey with ash and rain."""
    n = nt.nodes.new("ShaderNodeHueSaturation")
    n.inputs["Saturation"].default_value = sat
    nt.links.new(colour, n.inputs["Color"])
    return tinted(nt, n.outputs[0], rgb)


def mirrored(nt, water):
    """What standing water gives back of the wood and its fog: the picture cek.py takes from the puddle (as for the graves'
    water(), arka.py), by the true angle, a little unsteady. water: 0 to 1, where it stands."""
    geo, noise, bump, eye, back, shift, at, env, light, dot = (nt.nodes.new("ShaderNode" + k) for k in (
        "NewGeometry", "TexNoise", "Bump", "VectorMath", "VectorMath", "VectorMath", "VectorMath", "TexEnvironment", "Emission", "VectorMath"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 9.0, 4.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.30, 0.005
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    eye.operation, eye.inputs["Scale"].default_value = "SCALE", -1.0
    back.operation, shift.operation, shift.name, at.operation, dot.operation = "REFLECT", "SUBTRACT", "ayna_yeri", "MULTIPLY_ADD", "DOT_PRODUCT"
    at.inputs[1].default_value = (1 / 7, 1 / 7, 1 / 7)  # how far off the trees stand
    env.image = bpy.data.images.get("MEZAR_ayna") or bpy.data.images.new("MEZAR_ayna", 16, 8, float_buffer=True)
    for a, b in ((geo.outputs["Incoming"], eye.inputs[0]), (eye.outputs[0], back.inputs[0]), (bump.outputs[0], back.inputs[1]), (geo.outputs["Position"], shift.inputs[0]),
                 (shift.outputs[0], at.inputs[0]), (back.outputs[0], at.inputs[2]), (at.outputs[0], env.inputs[0]), (env.outputs[0], light.inputs["Color"]),
                 (geo.outputs["Incoming"], dot.inputs[0]), (bump.outputs[0], dot.inputs[1])):
        nt.links.new(a, b)
    graze = calc(nt, "SUBTRACT", 1.0, calc(nt, "ABSOLUTE", dot.outputs["Value"]))
    # its rim is no line: silt stands through it there
    water = calc(nt, "MINIMUM", 1.0, calc(nt, "MAXIMUM", 0.0, calc(nt, "MULTIPLY", water, calc(nt, "MULTIPLY_ADD", noise.outputs[0], 3.0, calc(nt, "MULTIPLY_ADD", water, 2.2, -1.9)))))
    nt.links.new(calc(nt, "MULTIPLY", water, calc(nt, "ADD", 0.015, calc(nt, "MULTIPLY", 0.6, calc(nt, "POWER", graze, 3.0)))), light.inputs["Strength"])
    return light.outputs[0]


def path_material():
    m = new_material("SAPEL_toprak")
    nt = m.node_tree
    leaf, mud = scan_nodes(m, "forest_leaves_04/forest_leaves_04", "2k", size=1.4, box=True), damp_earth(m, size=1.0, box=True)  # from all sides: laid from above only, the banks were drawn out in streaks
    fine = 0.011  # metres: the ground's own shape carries the clods already. At three times this every fold was drawn out
    # into a strand, and the banks looked like wet fur whatever photograph lay on them (measured 2026-12-25)
    old = surface(nt, leaf, drab(nt, leaf["diff"], 0.50, (0.20, 0.20, 0.20)), 1.0, 0.2, bump=fine)
    earth = surface(nt, mud, drab(nt, mud["diff"], 0.80, (0.38, 0.35, 0.32)), 1.0, 0.03, bump=fine)
    old = leaves_on(m, blend(nt, "kesit", old, earth, 0.40, 0.60, 9.0))
    trod = surface(nt, mud, drab(nt, mud["diff"], 0.62, (0.22, 0.22, 0.22)), 1.0, 0.03, bump=fine)  # it has rained on it for days: dark, but only standing water shines
    wet = surface(nt, mud, drab(nt, mud["diff"], 0.50, (0.10, 0.10, 0.10)), 0.06, 0.22, bump=fine)
    # water lies flat over the clods; soaked mud keeps every grain of them, or it shines like plastic at any roughness
    nt.links.new(calc(nt, "MAXIMUM", 0.05, calc(nt, "SUBTRACT", 1.0, calc(nt, "MAXIMUM", 0.0, calc(nt, "MULTIPLY", 6.0, calc(nt, "SUBTRACT", attribute(nt, "islak"), 0.66))))),
                 wet.node.inputs["Normal"].links[0].from_node.inputs["Strength"])
    nt.links.new(calc(nt, "MULTIPLY_ADD", calc(nt, "MAXIMUM", 0.0, calc(nt, "SUBTRACT", attribute(nt, "islak"), 0.68)), 1.0, 0.0), wet.node.inputs["Specular IOR Level"])
    # only standing water is a mirror; the soaked mud round it is dark, not varnished
    nt.links.new(calc(nt, "MAXIMUM", 0.06, calc(nt, "SUBTRACT", 0.88, calc(nt, "MAXIMUM", 0.0, calc(nt, "MULTIPLY", 1.42, calc(nt, "SUBTRACT", attribute(nt, "islak"), 0.62))))), wet.node.inputs["Roughness"])
    both = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(blend(nt, "islak", blend(nt, "camur", old, trod), wet, 0.45, 0.60, 11.0), both.inputs[0])
    nt.links.new(mirrored(nt, calc(nt, "MINIMUM", 1.0, calc(nt, "MAXIMUM", 0.0, calc(nt, "MULTIPLY", 2.8, calc(nt, "SUBTRACT", attribute(nt, "islak"), 0.74))))), both.inputs[1])
    nt.links.new(both.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# --- Shapes -----------------------------------------------------------------------------------------------

class Soup:
    """Parts gathered into one mesh, each with its own material and its own place on the scan."""
    def __init__(self):
        self.co, self.q, self.uv, self.mat, self.own, self.n = [], [], [], [], [], 0

    def add(self, co, q, uv=None, mat=0, own=0.0):
        co, q = np.asarray(co, float), np.asarray(q)
        self.co.append(co)
        self.q.append(q + self.n)
        self.uv.append(np.zeros((len(co), 2)) if uv is None else np.asarray(uv, float))
        self.mat.append(np.full(len(q), mat))
        self.own.append(np.broadcast_to(np.asarray(own, float), len(co)))
        self.n += len(co)

    def mesh(self, name, col, mats, place=None):
        ob = np_mesh(name, col, np.concatenate(self.co), np.concatenate(self.q), mats, uvs={"yer": np.concatenate(self.uv)},
                     point={"kendi": np.concatenate(self.own)}, index=np.concatenate(self.mat))
        if place is not None:
            ob.matrix_world = place
        return ob


def around(f, p, n):
    """A flat noise laid on all six sides of a thing."""
    w = np.abs(n) ** 3 + 1e-6
    w = w / w.sum(1, keepdims=True)
    return w[:, 0] * f(p[:, 1] + 7, p[:, 2]) + w[:, 1] * f(p[:, 0] + 3, p[:, 2] + 5) + w[:, 2] * f(p[:, 0], p[:, 1])


def block(size, cell, r):
    """A box of even quads with rounded edges: points, normals, quads, how much each point is an edge."""
    h = np.array(size) / 2
    count = [max(2, round(size[k] / (cell if np.isscalar(cell) else cell[k])) + 1) for k in range(3)]
    parts, quads, n = [], [], 0
    for axis in range(3):
        a, b = [(1, 2), (2, 0), (0, 1)][axis]
        A, B = np.meshgrid(np.linspace(-h[a], h[a], count[a]), np.linspace(-h[b], h[b], count[b]), indexing="ij")
        for sign in (-1, 1):
            p = np.zeros((*A.shape, 3))
            p[..., a], p[..., b], p[..., axis] = A, B, sign * h[axis]
            q = grid_quads(*A.shape) + n
            parts.append(p.reshape(-1, 3))
            quads.append(q[:, ::-1] if sign > 0 else q)
            n += A.size
    co, back = np.unique(np.round(np.concatenate(parts), 6), axis=0, return_inverse=True)
    inner = np.clip(co, -(h - r), h - r)
    out = co - inner
    out = out / np.linalg.norm(out, axis=1, keepdims=True)
    return inner + out * r, out, back.reshape(-1)[np.concatenate(quads)], np.clip((1 - np.abs(out).max(1)) / 0.42, 0, 1)


def rest_material(n):
    """The scanned altar in its own colours, gone grey, with the lichen of an old granite grown over its top; moss where it stands."""
    m = new_material(f"SAPEL_tas_{n}")
    nt = m.node_tree
    def photo(uv, path):
        co, x = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeTexImage")
        co.uv_map, x.image = uv, bpy.data.images.load(str(LIB / "materials" / path), check_existing=True)
        nt.links.new(co.outputs[0], x.inputs[0])
        return x.outputs[0]
    def mixed(fac, one, two):
        x = nt.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        for k, v in ((0, fac), (6, one), (7, two)):
            nt.links.new(v, x.inputs[k])
        return x.outputs[2]
    rock = scan_nodes(m, "mossy_rock/mossy_rock", "2k", size=0.9, box=True)
    green = scan_nodes(m, "moss_001/Moss001", "2k", size=0.55, box=True,
                       files={"diff": "2K-JPG_Color.jpg", "rough": "2K-JPG_Roughness.jpg", "nor_gl": "2K-JPG_NormalGL.jpg", "disp": "2K-JPG_Displacement.jpg"})
    grey, spots = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeHueSaturation")
    grey.inputs["Saturation"].default_value, spots.inputs["Saturation"].default_value = 0.42, 0.75
    nt.links.new(photo("UVMap", "stone_altar_apoage/stone_altar_diff.jpg"), grey.inputs["Color"])
    nt.links.new(photo("ust", f"mossy_granite_matousekfoto/mossy_granite_ust_{n}.jpg"), spots.inputs["Color"])
    where = nt.nodes.new("ShaderNodeAttribute")
    where.attribute_name = "liken"
    skin, crust, high = (nt.nodes.new(k) for k in ("ShaderNodeGamma", "ShaderNodeBump", "ShaderNodeRGBToBW"))
    skin.inputs["Gamma"].default_value = 1.75  # wet through: the stone goes dark and the lichen stays
    nt.links.new(mixed(where.outputs["Fac"], grey.outputs[0], spots.outputs[0]), skin.inputs[0])
    pale = nt.nodes.new("ShaderNodeMix")  # a white crust on a broken edge read as a chip of bone
    pale.data_type, pale.blend_type, pale.inputs["Factor"].default_value = "RGBA", "DARKEN", 1.0
    nt.links.new(skin.outputs[0], pale.inputs[6])
    pale.inputs[7].default_value = (0.42, 0.42, 0.42, 1)
    bare = surface(nt, rock, tinted(nt, pale.outputs[2], (0.24, 0.25, 0.255)), 0.74, 0.22, bump=0.008)
    crust.inputs["Distance"].default_value = 0.0035  # lichen is a crust: what is paler in the photograph stands higher
    nt.links.new(spots.outputs[0], high.inputs[0])
    nt.links.new(high.outputs[0], crust.inputs["Height"])
    nt.links.new(bare.node.inputs["Normal"].links[0].from_socket, crust.inputs["Normal"])
    nt.links.new(crust.outputs[0], bare.node.inputs["Normal"])
    moss = surface(nt, green, tinted(nt, green["diff"], (0.13, 0.145, 0.105)), 1.0, 0.2, bump=0.03)
    nt.links.new(blend(nt, "kendi", bare, moss, 0.42, 0.62, 9.0), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def altar_part(lib, kind, name, put, seed, trodden, flip=1):
    """One piece of the scanned altar, turned into place, with moss wherever nothing slid or stepped and lichen on top."""
    me = lib[kind].copy()
    me.name = name
    me.transform(put)
    if put.determinant() < 0:
        me.flip_normals()
    me.update()
    co, nor = np.empty((2, len(me.vertices), 3))
    me.vertices.foreach_get("co", co.ravel())
    me.vertex_normals.foreach_get("vector", nor.ravel())
    me.calc_loop_triangles()
    tri = np.empty((len(me.loop_triangles), 3), int)
    me.loop_triangles.foreach_get("vertices", tri.ravel())
    f = lambda k, sd, o=3: around(lambda a, b: drift(a * k + seed * 3.7, b * k, sd, o), co, nor)
    flat = np.clip((nor[:, 2] - 0.55) / 0.3, 0, 1)
    worn = flat * trodden(co) * (co[:, 2] > -0.06)
    own = np.clip(0.33 + 0.60 * nor[:, 2] + 1.7 * f(3.0, 306) - 1.25 * worn + 0.35 * np.clip(-co[:, 2] - 0.35, 0, 0.4), 0, 1)
    for key, v in (("kendi", own), ("liken", flat * np.clip(0.62 + 1.5 * f(2.2, 307), 0, 1))):
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    of = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", of)
    me.uv_layers.new(name="ust").data.foreach_set("uv", (np.clip(co[of, :2] * flip / (2.12, 0.90) + 0.5, 0.01, 0.99)).astype(np.float32).ravel())
    me.materials.clear()
    return me, co, tri, own


def altar():
    return {o.name.split(".")[0]: o.data for o in blend_objects("stone_altar_apoage")}


def set_rest(col, r, top):
    """The scanned altar (blender/kaba/tas_yap.py): one thick slab on two piles of rough stones, turned about or mirrored
    so that no two neighbours show the same side; the fourth is cracked through and sags."""
    lib = altar()
    way = Matrix.Diagonal(((1, 1, 1, 1), (-1, -1, 1, 1), (-1, 1, 1, 1), (1, -1, 1, 1))[(r.k * 3 + 1) % 4])
    parts = [("tas_dikme", way)]
    if r.k == 4:
        parts = [(f"tas_kirik_{n}", way @ Matrix.Translation((s * 0.016, 0, -0.012)) @ Matrix.Translation((s * 0.72, 0, -0.30)) @ Matrix.Rotation(s * 0.055, 4, "Y") @ Matrix.Translation((-s * 0.72, 0, 0.30))) for n, s in (("a", 1), ("b", -1))]
    cos, qs, owns, count = [], [], [], 0
    for n, (name, put) in enumerate(parts):
        me, co, tri, own = altar_part(lib, name, f"SAPEL_tas_{r.k}" + "b" * n, put, r.k, lambda c: np.exp(-np.abs(c[:, 1] / 0.30) ** 4), -1 if r.k > 4 else 1)  # where the coffins slid nothing grows
        kind = (r.k - 1) % 4 + 1
        for _ in range(2):
            me.materials.append(bpy.data.materials.get(f"SAPEL_tas_{kind}") if r.k > 4 or _ or n else rest_material(kind))
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
        ob.matrix_world = r.frame
        tag(ob, None, "ziyaretçi arkasını döndüğünde az önce boş geçtiği taşın üstünde bir tabut durur")
        cos.append(co)
        qs.append(tri + count)
        owns.append(own)
        count += len(co)
    co, tri = np.concatenate(cos), np.concatenate(qs)
    r.skin = co, np.column_stack([tri, tri[:, 0]]), np.concatenate(owns)
    r.tree = BVHTree.FromPolygons(co.tolist(), tri.tolist())
    xs, r.rim = np.linspace(-0.95, 0.95, 77), {}  # a broken outline: how far the top reaches to either side, all along
    for side in (1, -1):
        far = np.zeros(len(xs))
        for i, x in enumerate(xs):
            for y in np.arange(0.0, 0.70, 0.006):
                hit = r.tree.ray_cast(Vector((x, side * y, 1.0)), Vector((0, 0, -1)))[0]
                if hit and hit.z > -0.055:
                    far[i] = y
        r.rim[side] = np.convolve(np.pad(far, 3, "edge"), np.ones(7) / 7, "valid")
    r.edge = lambda x, side: float(np.interp(x, xs, r.rim[1 if side > 0 else -1]))
    r.half = float(np.median(r.rim[r.toward]))


def drape(r, x, y, lift):
    """A point on the stone, in its own axes: on top, and past the edge down its side."""
    lim = r.edge(x, y) - 0.035
    if abs(y) <= lim:
        hit = r.tree.ray_cast(Vector((x, y, 1.0)), Vector((0, 0, -1)))
        return hit[0] + (hit[1] + Vector((0, 0, 1))).normalized() * lift if hit[0] else Vector((x, y, lift))
    way = math.copysign(1, y)
    rim = r.tree.ray_cast(Vector((x, way * lim, 1.0)), Vector((0, 0, -1)))[0]
    down = abs(y) - lim
    z = (rim.z if rim else 0.0) - max(0.004, down - 0.02)
    hit = r.tree.ray_cast(Vector((x, way * 1.2, z)), Vector((0, -way, 0)), 1.2)
    if hit[0] is None:
        return Vector((x, way * (lim + 0.035 + lift), z))
    return hit[0] + (hit[1] * 0.4 + Vector((0, way, 0.2 if down < 0.05 else 0))).normalized() * lift


def shed(r, x, start, along):
    """The way wax takes from the place start: level, round the edge of the stone and down, measured in its own length."""
    way, step, at = r.toward, 0.003, min(max(x, -0.95), 0.95)
    pts, y, lim = [], start, r.edge(at, way)
    while y < lim + 0.05:  # over the top, as far as it still lies flatter than it falls
        hit = r.tree.ray_cast(Vector((at, way * y, 1.0)), Vector((0, 0, -1)))[0]
        if hit is None or (pts and y > lim - 0.03 and pts[-1][1] - hit.z > step) or (pts and pts[0][1] - hit.z > 0.07):
            break
        pts.append((y, hit.z))
        y += step
    y, z = pts[-1]
    out = y
    while len(pts) < 400 and z > pts[0][1] - 0.30:  # then down the side; under an overhang it hangs free
        z -= step
        hit = r.tree.ray_cast(Vector((at, way * 1.2, z)), Vector((0, -way, 0)), 1.2)[0]
        y = max(abs(hit.y) if hit else 0.0, out - 0.012)
        out = max(out, y)
        pts.append((y, z))
    P = np.array(pts)
    for _ in range(4):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    S = start + np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return np.column_stack([np.full(len(along), x), way * np.interp(along, S, P[:, 0]), np.interp(along, S, P[:, 1])])


# --- Candles ----------------------------------------------------------------------------------------------

def wax_material(name, maps, rough, colour, uv=None, last=(0.86, 0.76, 0.58), soft=0.9):
    """Real wax, its colour and its specks photographed (blender/kaba/mum_yap.py); light goes in and comes out warm where it is thin."""
    m = new_material(name)
    nt = m.node_tree
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    maps = maps(m)
    paint = tinted(nt, maps["diff"], colour)
    if uv:  # clean and warm where it ran last, greyer with the years further off
        near, mix = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMix")
        near.attribute_name, mix.data_type = "kendi", "RGBA"
        nt.links.new(near.outputs["Fac"], mix.inputs[0])
        nt.links.new(paint, mix.inputs[6])
        nt.links.new(tinted(nt, maps["diff"], last), mix.inputs[7])
        paint = mix.outputs[2]
    if soft < 0.5:  # soot and rain have settled on it: the scan of a leaking wall, small
        here, lay, leak = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexImage")
        leak.image = bpy.data.images.load(str(LIB / "materials/leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg"), check_existing=True)
        leak.image.colorspace_settings.name = "Non-Color"
        leak.projection, leak.projection_blend = "BOX", 0.3
        lay.inputs["Scale"].default_value = (5.0, 5.0, 5.0)
        nt.links.new(here.outputs["Object"], lay.inputs[0])
        nt.links.new(lay.outputs[0], leak.inputs[0])
        dirt = nt.nodes.new("ShaderNodeMix")
        dirt.data_type = "RGBA"
        nt.links.new(calc(nt, "MINIMUM", calc(nt, "MULTIPLY", leak.outputs[0], 1.1), 0.55), dirt.inputs[0])
        nt.links.new(paint, dirt.inputs[6])
        nt.links.new(tinted(nt, paint, (0.30, 0.27, 0.22)), dirt.inputs[7])
        paint = dirt.outputs[2]
    nt.links.new(paint, b.inputs["Base Color"])
    if uv:
        nt.links.new(calc(nt, "MULTIPLY", maps["rough"], rough), b.inputs["Roughness"])
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.uv_map = uv
        nt.links.new(maps["nor_gl"], n.inputs["Color"])
        nt.links.new(n.outputs[0], b.inputs["Normal"])
    else:
        b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = soft, 0.014
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.28) if soft > 0.5 else (1.0, 0.8, 0.5)  # old wax has gone dull: it no longer glows like skin
    b.inputs["Specular IOR Level"].default_value = 0.4
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def wax_materials():
    """What ran, the stubs themselves, and the wick: burnt string, from the scan of the ropes."""
    def atlas(m):
        x = m.node_tree.nodes.new("ShaderNodeTexImage")
        x.image = bpy.data.images.load(str(LIB / "materials/candle_scan/candle_scan_atlas_4k.jpg"), check_existing=True)
        return {"diff": x.outputs[0]}
    ran = wax_material("SAPEL_mum", lambda m: scan_nodes(m, "candle_scan/candle_scan", "2k", uv="yer"), 0.75, (0.47, 0.43, 0.36), uv="yer")
    old = wax_material("SAPEL_mum_eski", lambda m: scan_nodes(m, "candle_scan/candle_scan", "2k", uv="yer"), 1.0, (0.42, 0.39, 0.33), uv="yer", last=(0.53, 0.485, 0.40), soft=0.12)
    stub = wax_material("SAPEL_mum_kutuk", atlas, 0.42, (0.66, 0.62, 0.54))
    stump = wax_material("SAPEL_mum_kutuk_eski", atlas, 0.85, (0.53, 0.50, 0.425), soft=0.12)
    wick = new_material("SAPEL_fitil")
    nt = wick.node_tree
    maps = scan_nodes(wick, "rope_003/Rope003", "2k", uv="yer", files={"diff": "2K-JPG_Color.jpg", "rough": "2K-JPG_Roughness.jpg", "nor_gl": "2K-JPG_NormalGL.jpg", "disp": "2K-JPG_Displacement.jpg"})
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.07, 0.065, 0.06)), 1.0, 0.1, uv="yer"), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return ran, stub, wick, old, stump


def wax_relief(rnd, spots, half, k):
    """The frozen wax seen flat: x along the stone, v across it and on down its side. Every candle ran over many times,
    each time as one thin vein that went its own way and stopped in a drop; veins on veins make the thick of it."""
    cell, xs, vs = 0.0016, [x for x, _ in spots], [v for _, v in spots]
    X, V = np.meshgrid(np.arange(min(xs) - 0.17, max(xs) + 0.17, cell), np.arange(min(vs) - 0.11, half + 0.17, cell), indexing="ij")
    x1, v1 = X[:, 0], V[0]
    piled = np.zeros(X.shape)
    for x, v in spots:
        a, ph = np.arctan2(V - v, X - x), rnd.uniform(0, 6.28)
        R = rnd.uniform(0.024, 0.034) * (1.0 if k == 1 else 1.30) * (1 + 0.12 * np.sin(2 * a + ph) + 0.07 * np.sin(5 * a + ph) + 0.25 * drift(X * 26 + ph, V * 26, 361, 3))
        side = rnd.gauss(0, 0.012)  # the stone leans a little one way there
        on = np.clip((V - v) / (half - 0.012 - v), 0, 1)  # on the flat it stood as one pool, as far as the edge
        lobe = 1 + 0.16 * np.sin(V * 95 + ph) + 0.30 * drift(X * 30 + ph, V * 30, 365, 3)
        far = np.maximum(V - (half - 0.012), 0) / 0.016
        sheet = 1 - ((X - x - side * on) / ((0.034 if k == 1 else 0.021) * lobe)) ** 2 - far ** 2 - (np.minimum(V - v, 0) / R) ** 2
        away = np.hypot(X - x, V - v)
        if k == 1:
            piled += 0.0046 ** 2 * np.clip(np.maximum(1 - (away / R) ** 2, sheet) * 2.2, 0, 1)
        else:  # burnt down on many nights: thin cakes on one another, none with the outline of the one before
            piled += 0.0036 ** 2 * np.clip(sheet * 5, 0, 1)
            for n, (share, high) in enumerate(((1.35, 0.0030), (1.05, 0.0034), (0.78, 0.0040), (0.58, 0.0046))):
                qx, qv, turn = X - x - rnd.gauss(0, 0.007), V - v - rnd.uniform(-0.004, 0.012), rnd.uniform(0, 6.28)
                a = np.arctan2(qv, qx)
                rim = R * share * (1 + 0.13 * np.sin(2 * a + turn) + 0.09 * np.sin(3 * a - turn) + 0.42 * drift(X * 34 + turn, V * 34, 370 + n, 3))
                piled += high ** 2 * np.clip((1 - (qx ** 2 + qv ** 2) / np.maximum(rim, 0.004) ** 2) * 7, 0, 1)
        piled += (0.0075 * (0.75 + 0.5 * drift(X * 60 + ph, V * 60, 366, 3)) * np.exp(-np.maximum(away - 0.012, 0) / 0.0055)) ** 2 * (away < 0.032)  # what melted last still leans on the stub
        for n in range(rnd.randint(15, 22) if k == 1 else rnd.randint(11, 17)):
            w, out = rnd.uniform(0.0026, 0.0052) if k == 1 else 0.0014 + rnd.lognormvariate(math.log(0.0017), 0.55), rnd.gauss(0, 0.017 if k == 1 else 0.026)
            ran = 0.35 if k == 1 else 1.0  # the fresh ones have not run far yet
            end = rnd.uniform(v + 0.030, half) if n % 4 == 0 else half + ran * (rnd.uniform(-0.012, 0.050) if n % 4 < 3 else rnd.uniform(0.045, 0.125))
            born = v + rnd.uniform(0.0, 0.8) * max(half - v - 0.03, 0)
            end = max(end, born + 0.03)
            go = np.clip((v1 - v) / max(end - v, 0.02), 0, 1)
            mid = x + 0.5 * out + (out + side) * go ** 0.8 + 0.0035 * np.sin(v1 * rnd.uniform(28, 60) + rnd.uniform(0, 6.28)) * go
            swell = w * (1.15 - 0.35 * go + 0.55 * np.exp(-((v1 - end + w) / (1.7 * w)) ** 2)) * (1 + 0.12 * np.sin(v1 * 210 + rnd.uniform(0, 6.28)))
            past = np.maximum(v1 - end, 0) + 0.35 * np.maximum(born - v1, 0)
            gap = (X - mid[None, :]) ** 2 + past[None, :] ** 2
            piled += 0.62 * 0.62 * np.clip(swell[None, :] ** 2 - gap, 0, None)
    H = soften(np.sqrt(piled), 1)
    round_ = soften(H, 12)
    H = np.where((H < 0.0008) & (round_ > 0.0011) & (half - 0.004 > V), round_, H)  # no slits between veins that touch
    H = np.where(H > 0.0004, np.minimum(H, 0.006 + 0.45 * np.maximum(H - 0.006, 0)), 0.0)  # thick places level out
    assert not (H[0].any() or H[-1].any() or H[:, 0].any() or H[:, -1].any()), "balmumu ızgaranın kenarında kesildi"
    return X, V, H


def guttered(rnd, data, name, way):
    """A thin candle burnt down in a draught: one side of its cup has given way and the wax has run out there."""
    me = data.copy()
    me.name = name
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    a = np.arctan2(v[:, 1], v[:, 0]) - way
    a = np.arctan2(np.sin(a), np.cos(a))
    lost = np.exp(-(a / rnd.uniform(0.5, 0.9)) ** 2)
    rim = 0.52 - 0.50 * lost + 0.12 * np.sin(2 * a + rnd.uniform(0, 6.28)) + 0.08 * np.sin(5 * a + rnd.uniform(0, 6.28))
    v[:, 2] = np.minimum(v[:, 2], data["dip"]) + np.maximum(v[:, 2] - data["dip"], 0) * np.clip(rim, 0.05, 0.8)
    foot = np.clip(1 - v[:, 2] / 0.016, 0, 1) ** 2  # what ran down thickened the foot
    v[:, :2] *= (rnd.uniform(0.56, 0.70) * (1 + 0.40 * foot + 0.07 * np.sin(2 * a + 90 * v[:, 2])))[:, None]
    me.vertices.foreach_set("co", v.ravel())
    me.update()
    return me


def candles(col, r, mats):
    """Three to six burnt down to the stone; their wax has run together, over the edge and down into the moss."""
    rnd = random.Random(f"{SEED}-mum-{r.k}")
    spots, cluster = [], (-0.72 if r.k % 2 else 0.68) + rnd.gauss(0, 0.06)
    for _ in range(6 if r.k == 1 else rnd.randint(3, 6)):  # clear of where the ropes of a coffin come down
        for _ in range(40):
            x, v = cluster + rnd.gauss(0, 0.13 if r.k % 2 else 0.17), r.half - (rnd.uniform(0.05, 0.145) if r.k % 2 else rnd.uniform(0.035, 0.085))  # v: across the stone to the path, and on down its side
            if abs(x) < 0.86 and (r.k == 1 or min(abs(x - 0.68), abs(x + 0.22)) > 0.085) and all(math.hypot(x - a, v - b) > 0.048 for a, b in spots):
                spots.append((x, v))
                break
    X, V, H = wax_relief(rnd, spots, r.half, r.k)
    near = soften((H > 0).astype(float), 2) > 0
    F, lift = np.where(H > 0, 1.0, np.where(near, -0.2, -1.0)), np.where(H > 0, H, -0.0025)
    aside = lambda x: r.edge(x, r.toward) - r.half  # the wax is drawn against a straight edge and laid to the broken one
    G, w = np.stack([shed(r, float(x), float(V[0, 0]) + aside(x), V[0] + aside(x)) for x in X[:, 0]]), (F > -0.5).astype(float)[..., None]
    for _ in range(12):  # wax goes round the edge of the stone in one bow
        for ax in (0, 1):
            num, den = 2 * G * w, 2 * w
            for way in (1, -1):
                num, den = num + np.roll(G * w, way, ax), den + np.roll(w, way, ax)
            G = np.where(w > 0, num / np.maximum(den, 1e-9), G)
    up = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)) * r.toward
    up /= np.maximum(np.linalg.norm(up, axis=-1, keepdims=True), 1e-12)
    co = (G + up * lift[..., None]).reshape(-1, 3)
    q = grid_quads(*F.shape)
    if r.toward < 0:
        q = q[:, ::-1]
    q = q[(F.ravel()[q] > -0.5).all(1) & (F.ravel()[q] > 0).any(1)]
    keep, back = np.unique(q, return_inverse=True)
    wax = Soup()
    place = np.stack([X + 0.004 * drift(X * 20, V * 20, 367, 3) + 0.037 * r.k, V + 0.003 * drift(X * 25, V * 25, 368, 3)], -1).reshape(-1, 2)
    wax.add(co[keep], back.reshape(-1, 4)[:, ::-1], uv=place[keep] / (0.132, 0.055),  # at the size it was photographed, drawn out a little the way it ran
            own=np.exp(-np.maximum(np.min([np.hypot(X - x, V - v) for x, v in spots], 0) - 0.014, 0) / 0.035).ravel()[keep])
    r.wax = co[keep]
    stubs = sorted(blend_objects("candle_scan"), key=lambda o: o.data["boy"])
    for k, (x, v) in enumerate(spots):  # what is left of each candle: the burnt top of the real one
        size, data = rnd.uniform(0.60, 0.86), stubs[rnd.choice((0, 1, 1, 2, 2, 3, 4))].data
        if r.k != 1:
            size, data = rnd.uniform(0.90, 1.20), stubs[rnd.choice((1, 1, 2, 3, 4))].data
        if r.k == 1 and k % 2 == 0:  # on the first stone they lit new ones not long ago
            size, data = rnd.uniform(1.05, 1.30), stubs[-1 - k // 2 % 2].data
        foot = drape(r, x, r.toward * (v + aside(x)), 0.002 if r.k == 1 else -rnd.uniform(0.0, 0.016))  # the old ones have sunk into what ran from them, each as far as it had burnt
        stand = Matrix.Translation(foot) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.05 if r.k == 1 else 0.13), 4, "X") @ Matrix.Scale(size, 4)
        ob = bpy.data.objects.new(f"SAPEL_mum_{r.k}_{k}", data)
        col.objects.link(ob)
        ob.matrix_world = r.frame @ stand
        if not data.materials:
            data.materials.append(mats[1])
        low, bend = stand @ Vector((0, 0, data["dip"] - 0.003)), Vector((rnd.gauss(0, 0.003), rnd.gauss(0, 0.003), 0))
        if r.k != 1:  # the same scans, older
            to = stand.to_3x3().inverted() @ Vector((rnd.gauss(0, 0.4), r.toward, 0))
            ob.data = guttered(rnd, data, ob.name, math.atan2(to.y, to.x))
            ob.data.materials.clear()
            ob.data.materials.append(mats[4])
            low.z, bend = low.z + 0.004, bend * 1.6
        co_, q_, uv_ = pipe([low, low + Vector((0, 0, 0.007)) + bend * 0.2, low + Vector((0, 0, 0.012)) + bend * 0.7, low + Vector((0, 0, 0.015)) + bend * 1.6], (0.0013, 0.0013, 0.0011, 0.0006), 8, 0.11)
        wax.add(co_, q_, uv=uv_, mat=1)
    stuck, lying = Soup(), np.flatnonzero((up.reshape(-1, 3)[keep, 2] > 0.45) & (F.ravel()[keep] > 0))
    for at in (co[keep][q_] for q_ in (rnd.choice(lying) for _ in range(5 if r.k == 1 else 16))) if len(lying) else ():  # needles that fell while it was soft
        a, long = rnd.uniform(0, 6.28), rnd.uniform(0.030, 0.065)
        go = Vector((math.cos(a), math.sin(a), 0)) * long / 3
        line = [Vector(at) + go * (t - 1.5) + Vector((0, 0, 0.0022 + 0.0012 * abs(t - 1.5))) for t in range(4)]
        stuck.add(*pipe(line, (0.0007, 0.0008, 0.0007, 0.0003), 4), own=rnd.uniform(0, 0.6))
    if stuck.n:
        stuck.mesh(f"SAPEL_mum_igne_{r.k}", col, [bpy.data.materials.get("SAPEL_igne") or bpy.data.materials.new("SAPEL_igne")], r.frame)
    return tag(wax.mesh(f"SAPEL_mumlar_{r.k}", col, [mats[0 if r.k == 1 else 3], mats[2]], r.frame), "fitillerinden, az önce üflenmiş gibi ince bir duman çıkar")


# --- Moss ---------------------------------------------------------------------------------------------------

def moss_strands():
    """The scanned strands as loose triangles with their own picture coordinates."""
    out = []
    for ob in blend_objects("moss_01"):
        if not ob.name.split(".")[0].endswith("_LOD0") or "strand" not in ob.name:
            continue
        me = ob.data
        me.calc_loop_triangles()
        co, uv = np.empty((len(me.vertices), 3)), np.empty((len(me.loops), 2))
        me.vertices.foreach_get("co", co.ravel())
        me.uv_layers[0].data.foreach_get("uv", uv.ravel())
        tri = np.array([t.loops[:] for t in me.loop_triangles]).ravel()
        own = np.array([t.vertices[:] for t in me.loop_triangles]).ravel()
        co = co[own]
        co[:, :2] -= co[co[:, 2] < co[:, 2].min() + 0.004, :2].mean(0)
        co[:, 2] -= co[:, 2].min()
        out.append((co, uv[tri], night_moss(me.materials[0])))
    return out


def night_moss(scan_):
    """The photographed green was taken by day: under the lamp it outshone the coffin."""
    m = bpy.data.materials.get("SAPEL_yosun_teli") or scan_.copy()
    if m.name != "SAPEL_yosun_teli":
        m.name = "SAPEL_yosun_teli"
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type in ("BSDF_PRINCIPLED", "GROUP") and "Base Color" in n.inputs and n.inputs["Base Color"].is_linked]:
            hue = nt.nodes.new("ShaderNodeHueSaturation")
            hue.inputs["Saturation"].default_value = 0.70
            nt.links.new(calc(nt, "MULTIPLY_ADD", attribute(nt, "ton"), 0.46, 0.10), hue.inputs["Value"])
            nt.links.new(calc(nt, "MULTIPLY_ADD", attribute(nt, "ton"), 0.07, 0.44), hue.inputs["Hue"])  # the old ones brown
            nt.links.new(b.inputs["Base Color"].links[0].from_socket, hue.inputs["Color"])
            nt.links.new(hue.outputs[0], b.inputs["Base Color"])
    return m


def moss_on(col, r, strands):
    """Real moss stands on the stone where the picture says moss: thick on the side nobody rubs, none where coffins slid."""
    co, q, own = r.skin
    rng = np.random.default_rng(SEED + r.k)
    a, b, c, d = (co[q[:, k]] for k in range(4))
    n = np.cross(c - a, d - b)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(area[:, None] * 2, 1e-12)
    mid = co[q].mean(1)
    thick = np.clip((own[q].mean(1) + 0.9 * drift(mid[:, 0] * 11, mid[:, 1] * 11 + mid[:, 2] * 11, 366, 3) - 0.46) / 0.70, 0, 1)
    want = thick ** 1.2 * np.clip(n[:, 2] + 0.55, 0, 1) * area * (mid[:, 2] > -r.tall - 0.03)
    count = int(want.sum() * (34000 if r.k in (1, 2, 3, 7) else 10000))
    at = rng.choice(len(q), count, p=want / want.sum())
    s, t = rng.random((2, count, 1))
    P = (a[at] * (1 - s) + b[at] * s) * (1 - t) + (d[at] * (1 - s) + c[at] * s) * t
    tree = KDTree(len(r.wax))  # where the wax ran the moss lies under it
    for k_, w_ in enumerate(r.wax):
        tree.insert(w_, k_)
    tree.balance()
    free = np.array([tree.find(q_)[2] > 0.0090 for q_ in P])
    at, P = at[free], P[free]
    count = len(P)
    # it grows in cushions of a hand's breadth and less, each of its own height and age, with a dark gap between them
    f1, _, who = cells(P[:, 0] / 0.062 + 0.8 * drift(P[:, 0] * 9, P[:, 2] * 9, 372), (P[:, 1] * r.toward - P[:, 2]) / 0.052 + 0.8 * drift(P[:, 1] * 9, P[:, 2] * 9, 373), 374)
    dome = np.sqrt(np.clip(1 - (f1 / 0.72) ** 2, 0, 1)) * (0.35 + 0.65 * ((who * 7.31) % 1)) * thick[at]
    P = P + n[at] * (0.024 * dome)[:, None]
    up = n[at] * 0.75 + np.array([0, 0, 0.55]) + rng.normal(0, 0.25, (count, 3))
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    side = np.cross(up, rng.normal(0, 1, (count, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    fwd = np.cross(up, side)
    size = rng.uniform(0.13, 0.34, count) * (0.22 + 0.78 * thick[at]) * (0.45 + 0.85 * dome)  # nothing at the edge
    tone = np.clip(0.30 + 0.75 * ((who * 3.77) % 1) + rng.normal(0, 0.10, count), 0.12, 1.2) * (0.45 + 0.55 * np.clip(dome * 2.2, 0, 1))  # old and brown beside new, dark in the gaps
    kind, cos, uvs, tones = rng.integers(0, len(strands), count), [], [], []
    for k, (shape, uv, _) in enumerate(strands):
        i = np.flatnonzero(kind == k)
        local = shape[None] * size[i, None, None]
        cos.append((P[i, None] - up[i, None] * 0.003 + local[..., :1] * side[i, None] + local[..., 1:2] * fwd[i, None] + local[..., 2:] * up[i, None]).reshape(-1, 3))
        uvs.append(np.tile(uv, (len(i), 1)))
        tones.append(np.repeat(tone[i], len(shape)))
    cos = np.concatenate(cos)
    ob = np_mesh(f"SAPEL_yosun_{r.k}", col, cos, np.arange(len(cos)).reshape(-1, 3), [strands[0][2]], uvs={"UVMap": np.concatenate(uvs)}, point={"ton": np.concatenate(tones)})
    ob.matrix_world = r.frame
    ob.visible_shadow = r.k in (2, 3)  # the stones the visitor's own lantern comes close to


# --- Rope -------------------------------------------------------------------------------------------------

def frames(pts):
    """Directions along a curve, carried along without a twist."""
    p = np.asarray([tuple(q) for q in pts], float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    a = np.cross(t[0], (0.31, 0.2, 0.93))
    out = []
    for d in t:
        a = a - d * (a @ d)
        a = a / max(np.linalg.norm(a), 1e-9)
        out.append(a)
    a = np.array(out)
    return p, t, a, np.cross(t, a)


def pipe(pts, radius, sides=8, grain=0.1):
    p, _, a, b = frames(pts)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rad = np.broadcast_to(radius, len(p))[:, None, None]
    co = p[:, None] + rad * (np.cos(ang)[None, :, None] * a[:, None] + np.sin(ang)[None, :, None] * b[:, None])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    uv = np.stack(np.broadcast_arrays(run[:, None] / grain, np.abs(ang / np.pi - 1)[None] * 0.35), -1)
    return co.reshape(-1, 3), grid_quads(len(p), sides, wrap=True), uv.reshape(-1, 2)


def rope_material():
    m = new_material("SAPEL_ip")
    nt = m.node_tree
    maps = scan_nodes(m, "rope_003/Rope003", "2k", uv="yer", files={"diff": "2K-JPG_Color.jpg", "rough": "2K-JPG_Roughness.jpg", "nor_gl": "2K-JPG_NormalGL.jpg", "disp": "2K-JPG_Displacement.jpg"})
    fresh = surface(nt, maps, tinted(nt, maps["diff"], (0.27, 0.262, 0.25)), 1.0, 0.06, uv="yer")
    rot = surface(nt, maps, tinted(nt, maps["diff"], (0.20, 0.20, 0.185)), 0.80, 0.16, uv="yer")
    nt.links.new(blend(nt, "kendi", fresh, rot, 0.35, 0.6, 24.0), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def rope(soup, pts, r=0.0105, frayed=True, wet=None, seed=0, hair=30, undone=0.07):
    """Laid from three strands, each a real turn round the other two; the end has come undone."""
    rng = np.random.default_rng(seed)
    p = [Vector(tuple(q)) for q in through(pts, 0.008)]
    if not p:
        return
    c, t, a, b = frames(p)
    run = np.arange(len(c)) * 0.008
    loose = np.clip(1 - (run[-1] - run) / max(undone, 0.001), 0, 1) ** 1.5 if frayed else np.zeros(len(c))
    worn = 1 + 0.22 * 2 * drift(run * 9 + seed, run * 0, 320, 3)
    for k in range(3):
        turn = run / (7.5 * r) * 2 * np.pi + k * 2.0944
        out = r * 0.54 * (1 + 2.6 * loose)
        mid = c + out[:, None] * (np.cos(turn)[:, None] * a + np.sin(turn)[:, None] * b)
        co, q, uv = pipe(mid, r * 0.58 * worn * (1 - 0.35 * loose), 7, 0.11)
        own = 0.5 if wet is None else np.repeat(np.interp(np.arange(len(c)), np.linspace(0, len(c) - 1, len(wet)), wet), 7)
        soup.add(co, q, uv, own=own)
        if frayed:
            for _ in range(hair):  # hemp: fine, and too soft to stand, it bends over and sticks together in the wet
                at, d = mid[-1] + rng.normal(0, 0.003, 3), t[-1] + rng.normal(0, 0.28, 3)
                long = rng.uniform(0.015, 0.060)
                line = [at + d * long * j / 6 + np.array([0, 0, -0.95 * long]) * (j / 6) ** 2 + rng.normal(0, 0.0007, 3) for j in range(7)]
                soup.add(*pipe(line, 0.00035, 3), own=0.3)
    for _ in range(int(run[-1] * 55)):  # broken fibres standing off all along
        i = rng.integers(2, len(c) - 2)
        ang = rng.uniform(0, 6.28)
        d = math.cos(ang) * a[i] + math.sin(ang) * b[i]
        soup.add(*pipe([c[i] + d * r * 0.8, c[i] + d * (r + 0.004) + t[i] * 0.006, c[i] + d * (r + rng.uniform(0.004, 0.011)) + t[i] * rng.uniform(0.01, 0.022)], 0.0004, 3), own=0.3)


def knot(soup, at, r, axis, seed=0):
    """The knot bearers tie: the rope once round itself and through."""
    d = Vector(axis).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    ring = []
    for k in range(43):
        a = 6.2832 * k / 42
        R = r * 1.55
        ring.append(Vector(at) + x * R * (math.sin(a) + 2 * math.sin(2 * a)) * 0.62 + y * R * (math.cos(a) - 2 * math.cos(2 * a)) * 0.62 - d * R * math.sin(3 * a) * 1.2)
    rope(soup, ring, r, frayed=False, seed=seed, wet=[0.6, 0.6])


def ropes(col, r, top, mat_):
    """What carried the coffin stays at the stone: knotted ropes over its edge and in the mud. Each loose end is a thing
    of its own that turns about its knot: the game lifts them towards the chapel."""
    rnd = random.Random(f"{SEED}-ip-{r.k}")
    fixed, out = Soup(), []
    world = lambda x, y, up: r.frame @ drape(r, x, y, up)
    for n in range(rnd.randint(2, 4)):
        R = rnd.uniform(0.0135, 0.0165)
        side = r.toward if n < 2 else -r.toward if rnd.random() < 0.5 else r.toward
        x0 = rnd.uniform(-0.55, 0.60)
        rim, back = r.edge(x0, side), r.edge(x0, -side)
        over = n != 1 and r.k != 2  # the second lies in the mud from knot to end
        if over:
            lean = rnd.uniform(-0.12, 0.12)
            far = -side * (back - 0.035 + rnd.uniform(0.10, 0.24))
            lay = [world(x0 + lean * 1.4 * (1 - t) + 0.012 * math.sin(7 * t), far + (side * (rim - 0.035) - far) * t, R * 0.9) for t in (k / 26 for k in range(27))]
            start, tail0 = lay[-1], []
            rope(fixed, lay, R, frayed=False, seed=r.k * 10 + n, wet=[0.7, 0.3, 0.2, 0.5])
            for t in np.linspace(0.06, r.tall * 0.86, 9):
                q = world(x0 + 0.015 * math.sin(7 * t), side * (rim - 0.035 + t), R + 0.002 + 0.03 * max(0, t - 0.15))
                tail0.append(q)
        else:
            foot = r.frame @ Vector((x0, side * (r.half + rnd.uniform(0.16, 0.26)), 0))
            start, tail0 = Vector((foot.x, foot.y, top(foot.x, foot.y) + R)), []
        last = tail0[-1] if tail0 else start
        head = math.atan2(r.n.y * side, r.n.x * side) + rnd.gauss(0, 0.5)
        ground, spin = [], rnd.choice((-1, 1)) * rnd.uniform(1.6, 3.4)
        for k in range(1, rnd.randint(13, 22)):  # it lies where it fell, turned on itself
            head += spin * 0.075 * (1 + 0.8 * math.sin(0.9 * k + n)) + rnd.gauss(0, 0.12)
            last = Vector((last.x + 0.072 * math.cos(head), last.y + 0.072 * math.sin(head), 0))
            off = r.frame.inverted() @ Vector((last.x, last.y, r.frame.translation.z))
            if abs(off.x) < 1.0 and abs(off.y) < r.half + 0.08:  # not into the stone
                head += 1.2
            z = top(last.x, last.y) + R * 0.75
            if any((Vector(q[:2]) - last.xy).length < 0.03 for q in ground[:-3]):
                z += 1.9 * R
            last.z = z
            ground.append(last.copy())
        end = Soup()
        path = [start, *tail0, *ground]
        wet = [0.9 if q.z < top(q.x, q.y) + 0.06 else 0.45 for q in path]
        rel = [q - start for q in path]
        knot(end, (0, 0, 0), R, (rel[1] - rel[0]), seed=n)
        rope(end, rel, R, seed=r.k * 100 + n, wet=wet)
        ob = end.mesh(f"SAPEL_ip_{r.k}_{n + 1}", col, [mat_], Matrix.Translation(start))
        out.append(tag(ob, "boş ucu rüzgârsız havada şapele doğru kalkar"))
    if fixed.n:
        fixed.mesh(f"SAPEL_ipler_{r.k}", col, [mat_])
    return out


# --- The coffins ------------------------------------------------------------------------------------------

LONG, HEAD, HIGH = 1.95, 0.69, 0.314  # the downloaded coffin: x from the head (-) to the feet (+), the dead go feet first


def foot_in(x):
    """The download is nearly as broad at the feet as at the head and passed for a crate: a village coffin runs in to the feet."""
    return np.interp(np.asarray(x, float), (-0.36, LONG / 2), (1.0, 0.72))


def half_at(x):
    """Half the coffin's width: widest at the shoulders."""
    return np.interp(np.asarray(x, float), (-LONG / 2, -0.36, LONG / 2), (0.176, HEAD / 2 - 0.015, 0.168)) * foot_in(x)


KNEE = 0.112  # half of the lid's middle board


def ridge_at(x):
    """How high the lid's middle board stands over the edge of the box, and half its width: both less towards the feet."""
    return np.interp(np.asarray(x, float), (-LONG / 2, LONG / 2), (0.120, 0.075)), 0.30 * half_at(x)


def raise_lid(lid, box):
    """The download's lid is flat, and with it the coffin passed for a crate. A village coffin has a roof: the middle board
    of the three stands higher and the two beside it slope to the edges. Same boards, only set as they are here."""
    bm = bmesh.new()
    bm.from_mesh(lid)
    for side in (-1, 1):  # the battens and the boards break where the slope begins
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, side * KNEE, 0), plane_no=(0, side, 0))
    was = lambda x: float(np.interp(x, (-LONG / 2, -0.36, LONG / 2), (0.176, 0.345, 0.168)))
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        (rise, knee), wide = (float(k) for k in ridge_at(x)), float(half_at(x)) + 0.012
        t = max(0.0, (abs(y) - KNEE) / (was(x) - KNEE))
        v.co.y = math.copysign(knee + t * (wide - knee) if t else abs(y) * knee / KNEE, y)
        v.co.z += rise * (1 - min(t, 1.0))
    # the two ends of the roof: boards sawn to it, their wood taken from the end walls of the box
    tree, uv, own = BVHTree.FromPolygons([v.co for v in box.vertices], [q.vertices for q in box.polygons]), bm.loops.layers.uv.active, box.uv_layers.active.data
    for end in (-1, 1):
        x = end * (LONG / 2 - 0.022)
        (rise, knee), wide = (float(k) for k in ridge_at(x)), float(half_at(x)) - 0.004
        ys = np.concatenate([np.linspace(-wide, -knee, 7), np.linspace(-knee, knee, 5)[1:-1], np.linspace(knee, wide, 7)])
        rows = [[bm.verts.new((x, y, h * (rise * min(1.0, (wide - abs(y)) / (wide - knee)) - 0.004) - 0.012)) for y in ys] for h in (0.0, 0.5, 1.0)]
        for a, b in zip(rows, rows[1:]):
            for k in range(len(ys) - 1):
                f = bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]) if end > 0 else (a[k + 1], a[k], b[k], b[k + 1]))
                f.material_index = 0
                for c in f.loops:
                    hit = tree.ray_cast(Vector((end * 1.4, c.vert.co.y * 0.93, 0.075 + c.vert.co.z)), Vector((-end, 0, 0)))
                    if hit[0] is not None:
                        q = box.polygons[hit[2]]
                        part = poly_3d_calc([box.vertices[i].co for i in q.vertices], hit[0])
                        c[uv].uv = sum((own[i].uv * w for i, w in zip(q.loop_indices, part)), Vector((0, 0)))
    bm.normal_update()
    bm.to_mesh(lid)
    bm.free()


def lake_wood():
    """The wood and the iron of the downloaded coffin, out of the lake a moment ago: dark, black from below, running."""
    m = new_material("SAPEL_tabut")
    nt = m.node_tree
    co = nt.nodes.new("ShaderNodeUVMap")
    co.uv_map = "UVMap"
    maps = {}
    for k, name in (("diff", "renk"), ("rough", "puruz_metal"), ("nor_gl", "normal")):
        x = nt.nodes.new("ShaderNodeTexImage")
        x.image = bpy.data.images.load(str(LIB / f"materials/western_coffin_alexjj/western_coffin_{name}_4k.jpg"), check_existing=True)
        if k != "diff":
            x.image.colorspace_settings.name = "Non-Color"
        nt.links.new(co.outputs[0], x.inputs[0])
        maps[k] = x.outputs[0]
    part = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(maps["rough"], part.inputs[0])
    maps["rough"] = part.outputs[1]
    age, hue = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeHueSaturation")  # no two of one age, but the seventh is the same one on its stone and in the air
    age.attribute_type, age.attribute_name = "OBJECT", "yas"
    nt.links.new(calc(nt, "MULTIPLY_ADD", age.outputs["Fac"], 0.25, 0.62), hue.inputs["Saturation"])
    nt.links.new(calc(nt, "MULTIPLY_ADD", age.outputs["Fac"], 0.35, 0.80), hue.inputs["Value"])
    nt.links.new(maps["diff"], hue.inputs["Color"])
    cap = nt.nodes.new("ShaderNodeMix")  # the pale worn edges of the download went dark in the lake
    cap.data_type, cap.blend_type, cap.inputs["Factor"].default_value = "RGBA", "DARKEN", 0.85
    nt.links.new(hue.outputs[0], cap.inputs[6])
    cap.inputs[7].default_value = (0.105, 0.086, 0.067, 1)
    # the edges of its battens look straight into every lamp and shone like a door ajar: there the dirt of the lake has stayed
    lies, turned = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    where, dull = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeVectorMath")
    nt.links.new(lies.outputs["Normal"], turned.inputs[0])
    nt.links.new(lies.outputs["Object"], where.inputs[0])
    edge = calc(nt, "MULTIPLY", calc(nt, "GREATER_THAN", calc(nt, "ABSOLUTE", turned.outputs["X"]), 0.55), calc(nt, "LESS_THAN", calc(nt, "ABSOLUTE", where.outputs["X"]), LONG / 2 - 0.06))
    dull.operation = "SCALE"
    nt.links.new(cap.outputs[2], dull.inputs[0])
    nt.links.new(calc(nt, "MULTIPLY_ADD", edge, -0.76, 1.0), dull.inputs["Scale"])
    damp = surface(nt, maps, tinted(nt, dull.outputs[0], (0.40, 0.41, 0.40)), 0.90, 0.03, uv="UVMap")  # the grain itself is dull: seen flat it shone like combed metal
    soaked = surface(nt, maps, tinted(nt, dull.outputs[0], (0.070, 0.076, 0.080)), 0.60, 0.0, uv="UVMap")
    # the water that runs down it from under the lid: the scan of a leaking wall, a metre long, its top at the lid
    here, axes, shift, lay, leak, face, noise, mix = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeMapping", "ShaderNodeTexImage", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMixShader"))
    leak.image = bpy.data.images.load(str(LIB / "materials/leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg"), check_existing=True)
    leak.image.colorspace_settings.name = "Non-Color"
    leak.projection, leak.projection_blend = "BOX", 0.1
    lay.inputs["Location"].default_value, lay.inputs["Scale"].default_value = (0, 0, 0.98 - HIGH * 2.2), (1.35, 1.35, 2.2)
    nt.links.new(here.outputs["Object"], axes.inputs[0])
    nt.links.new(here.outputs["Object"], lay.inputs[0])
    nt.links.new(calc(nt, "MULTIPLY", age.outputs["Fac"], 9.0), shift.inputs[0])
    nt.links.new(calc(nt, "MULTIPLY", age.outputs["Fac"], 5.0), shift.inputs[1])
    add = nt.nodes.new("ShaderNodeVectorMath")
    nt.links.new(lay.outputs[0], add.inputs[0])
    nt.links.new(shift.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], leak.inputs[0])
    nt.links.new(here.outputs["Normal"], face.inputs[0])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 5.0, 7.0
    nt.links.new(here.outputs["Object"], noise.inputs["Vector"])
    rise = calc(nt, "MULTIPLY_ADD", axes.outputs["Z"], -8.5, 1.65)  # it stood in the water: black from below
    tide = calc(nt, "ADD", rise, calc(nt, "MULTIPLY_ADD", noise.outputs[0], 2.4, -1.2))
    walls = calc(nt, "MAXIMUM", calc(nt, "MULTIPLY", leak.outputs[0], 1.7), tide)
    pools = calc(nt, "MULTIPLY_ADD", noise.outputs[0], 5.0, -1.55)  # on the lid it stands in pools
    up = calc(nt, "GREATER_THAN", face.outputs["Z"], 0.6)
    wet = calc(nt, "ADD", calc(nt, "MULTIPLY", walls, calc(nt, "SUBTRACT", 1.0, up)), calc(nt, "MULTIPLY", pools, up))
    film = nt.nodes.new("ShaderNodeBump")  # the water itself lies over the grain and is thicker where it runs
    film.inputs["Distance"].default_value = 0.0060
    beads, stretch = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapping")  # and breaks up in beads: every lamp is in it many times
    stretch.inputs["Scale"].default_value = (56.0, 56.0, 7.0)
    beads.inputs["Scale"].default_value, beads.inputs["Detail"].default_value = 1.0, 0.6
    nt.links.new(here.outputs["Object"], stretch.inputs[0])
    nt.links.new(stretch.outputs[0], beads.inputs["Vector"])
    nt.links.new(calc(nt, "MULTIPLY_ADD", beads.outputs[0], 0.70, calc(nt, "MULTIPLY", leak.outputs[0], 0.30)), film.inputs["Height"])  # more of the scan and it sparkled like grit
    few, apart = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapping")  # here three runs together, there none: evenly spaced they were laths
    apart.inputs["Scale"].default_value = (5.5, 5.5, 0.9)
    few.inputs["Scale"].default_value, few.inputs["Detail"].default_value = 1.0, 1.0
    nt.links.new(here.outputs["Object"], apart.inputs[0])
    nt.links.new(apart.outputs[0], few.inputs["Vector"])
    below = calc(nt, "MINIMUM", calc(nt, "MAXIMUM", calc(nt, "MULTIPLY_ADD", axes.outputs["Z"], -60.0, 60.0 * (HIGH - 0.020)), 0.0), 1.0)  # it starts under the rim of the lid
    below = calc(nt, "MULTIPLY", below, calc(nt, "MINIMUM", calc(nt, "MAXIMUM", calc(nt, "MULTIPLY_ADD", axes.outputs["Z"], 14.0, -0.7), 0.0), 1.0))  # and dies away in the sodden boards at the bottom
    strewn = calc(nt, "MULTIPLY_ADD", few.outputs[0], 10.0, calc(nt, "MULTIPLY_ADD", beads.outputs[0], 9.0, -10.4))
    dabs = calc(nt, "MULTIPLY", calc(nt, "MINIMUM", calc(nt, "MAXIMUM", strewn, 0.0), 1.0), below)  # upright, short and broken: all over, it was polish
    dabs = calc(nt, "MAXIMUM", dabs, calc(nt, "MULTIPLY", up, 0.8))
    for bsdf, thick in ((damp.node, 0.0), (soaked.node, 1.0)):
        bsdf.inputs["Coat Roughness"].default_value, bsdf.inputs["Coat IOR"].default_value = 0.23, 1.33
        nt.links.new(calc(nt, "MULTIPLY", calc(nt, "MULTIPLY_ADD", edge, -thick, thick), dabs), bsdf.inputs["Coat Weight"])
        nt.links.new(film.outputs[0], bsdf.inputs["Coat Normal"])
    nt.links.new(calc(nt, "MINIMUM", calc(nt, "MAXIMUM", wet, 0.0), 1.0), mix.inputs[0])
    nt.links.new(damp, mix.inputs[1])
    nt.links.new(soaked, mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def lake_iron():
    """Its rings: the scan of coarse rust, dark and dull."""
    m = new_material("SAPEL_demir")
    nt = m.node_tree
    maps = scan_nodes(m, "rust_coarse_01/rust_coarse_01", "2k", size=0.22, box=True)
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.050, 0.056, 0.062)), 1.0, 0.12, bump=0.0025), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def clear_water():
    """Lake water that is still running off: the wood is seen through it, darker, and only the lamp shines in it. As true
    glass it mirrored the sky and lay on the boards like blue pencil lines."""
    m = new_material("SAPEL_su")
    nt = m.node_tree
    through, shine, edge, mix = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel", "ShaderNodeMixShader"))
    through.inputs[0].default_value = (0.42, 0.38, 0.33, 1)
    shine.inputs[0].default_value, shine.inputs["Roughness"].default_value = (0.60, 0.48, 0.36, 1), 0.30
    edge.inputs[0].default_value = 1.25
    nt.links.new(edge.outputs[0], mix.inputs[0])
    nt.links.new(through.outputs[0], mix.inputs[1])
    nt.links.new(shine.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def soaked_stone():
    m = new_material("SAPEL_tas_islak")
    nt = m.node_tree
    clear, b, mix = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader"))
    b.inputs["Base Color"].default_value = (0.010, 0.010, 0.009, 1)
    here, pool, way = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ"))  # it shines only where it stands; all over, it was a slab of slate
    pool.inputs["Scale"].default_value, pool.inputs["Detail"].default_value = 6.0, 3.0
    nt.links.new(here.outputs["Object"], pool.inputs["Vector"])
    nt.links.new(here.outputs["Normal"], way.inputs[0])
    flat = calc(nt, "MINIMUM", calc(nt, "MAXIMUM", calc(nt, "MULTIPLY_ADD", way.outputs["Z"], 6.0, -4.6), 0.0), 1.0)
    stands = calc(nt, "MULTIPLY", calc(nt, "MINIMUM", calc(nt, "MAXIMUM", calc(nt, "MULTIPLY_ADD", pool.outputs[0], 14.0, -7.7), 0.0), 1.0), flat)
    nt.links.new(calc(nt, "MULTIPLY_ADD", stands, -0.72, 0.85), b.inputs["Roughness"])
    nt.links.new(calc(nt, "MULTIPLY_ADD", stands, 0.45, 0.05), b.inputs["Specular IOR Level"])
    nt.links.new(calc(nt, "MULTIPLY", attribute(nt, "kendi"), 0.82), mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def soak(col, r):
    """What has run out of the coffin into the stone: black under it, over the edges in tongues. It comes and goes with it."""
    x = np.linspace(-0.93, 0.93, 117)
    reach = r.half + 0.20
    y = np.linspace(-reach, reach, 61)
    co = np.array([[drape(r, float(a), float(b), 0.0022) for b in y] for a in x])
    X, Y = np.meshgrid(x, y, indexing="ij")
    tongue = drift(X * 9 + 3 * r.k, Y * 1.1, 391, 4)
    own = np.clip((0.62 - np.abs(Y) / reach * 0.62 + 1.1 * tongue) / 0.30, 0, 1) * np.clip((0.93 - np.abs(X)) / 0.10, 0, 1) * np.clip((reach - np.abs(Y)) / 0.05, 0, 1)
    soup, q = Soup(), grid_quads(len(x), len(y))
    long = np.max([np.linalg.norm(co.reshape(-1, 3)[q[:, k]] - co.reshape(-1, 3)[q[:, k - 1]], axis=1) for k in range(4)], 0)
    soup.add(co.reshape(-1, 3), q[(own.ravel()[q].max(1) > 0.01) & (long < 0.09)], own=own.ravel())
    ob = soup.mesh(f"SAPEL_tabut_{r.k}_leke", col, [bpy.data.materials["SAPEL_tas_islak"]], r.frame)
    ob.visible_shadow = False


def running(me, rnd, count):
    """What runs down its walls from under the lid: broken threads of water that follow the boards and end in a drop."""
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    out = Soup()
    for k in range(count):
        side, end = rnd.choice((-1, 1)), rnd.random() < 0.16
        a = rnd.uniform(-0.15, 0.15) if end else rnd.uniform(-0.93, 0.93)
        z, stop = (HIGH - 0.012 if rnd.random() < 0.6 else rnd.uniform(0.10, 0.26)), 0.0
        stop = max(0.012, z - rnd.lognormvariate(math.log(0.11), 0.6))
        size, line, rad = rnd.uniform(0.0011, 0.0024), [], []
        while z > stop:
            hit = tree.ray_cast(Vector((side * 1.3, a, z)), Vector((-side, 0, 0))) if end else tree.ray_cast(Vector((a, side * 0.8, z)), Vector((0, -side, 0)))
            if hit[0] is None:
                break
            line.append(hit[0] + hit[1] * 0.0003)
            rad.append(size * (0.75 + 0.5 * rnd.random()))
            a += rnd.gauss(0, 0.0011)
            z -= 0.006
        if len(line) < 5 or max((p - q).length for p, q in zip(line, line[1:])) > 0.02:
            continue
        for j in range(rnd.randrange(4), len(line) - 3, 7):  # it gathers in drops on the way
            if rnd.random() < 0.6:
                rad[j], rad[j + 1] = rad[j] * 1.5, rad[j + 1] * 2.0
        rad[0] = 0.0002
        rad[-3:] = [size * 1.3, size * 1.9, size * 0.5]
        out.add(*pipe(line, rad, 8))
    return out


def sheen(col, name, place, eye, power, objects, up=1.85):
    """The pale fog behind a wet coffin, seen in the water on its lid by whoever looks back at it; on nothing else."""
    light = bpy.data.lights.new(name, "AREA")
    light.shape, light.size, light.size_y, light.energy, light.color = "ELLIPSE", 5.6, 3.2, power, (0.66, 0.78, 1.0)
    light.volume_factor, light.specular_factor = 0.0, 1.0 if up > 0 else 0.15  # from the side it drew every edge blue
    ob = bpy.data.objects.new(name, light)
    at = place.translation + Vector((0, 0, HIGH))
    away = (at.xy - Vector(eye[:2])).normalized()
    ob.location = at + Vector((*(away * 3.2), up))
    ob.rotation_euler = (at - ob.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(ob)
    only = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in objects:
        if not o.name.endswith("_siriklar"):  # peeled poles would shine like pipes
            only.objects.link(o)
    ob.light_linking.receiver_collection = ob.light_linking.blocker_collection = only


def spruce():
    """A plain spruce board forty winters under way: the scan of rotten wood, dark with lake water."""
    m = new_material("SAPEL_tahta")
    nt = m.node_tree
    stem = "old_rotten_wood_vlzhfekn/Old_Rotten_Wood_vlzhfekn"
    maps = scan_nodes(m, stem, "4k", uv="yer", files={"diff": "4K_BaseColor.jpg", "rough": "4K_Roughness.jpg", "nor_gl": "4K_Normal.jpg", "disp": "4K_Displacement.jpg"})
    tone = nt.nodes.new("ShaderNodeMapRange")  # each board a little different
    nt.links.new(attribute(nt, "kendi"), tone.inputs["Value"])
    tone.inputs["To Min"].default_value, tone.inputs["To Max"].default_value = 0.26, 0.62
    hue = nt.nodes.new("ShaderNodeHueSaturation")
    hue.inputs["Saturation"].default_value = 0.75
    nt.links.new(tinted(nt, maps["diff"], (0.86, 0.80, 0.74)), hue.inputs["Color"])
    nt.links.new(tone.outputs[0], hue.inputs["Value"])
    damp = surface(nt, maps, hue.outputs[0], 0.95, 0.25, bump=0.006)
    soaked = surface(nt, maps, tinted(nt, hue.outputs[0], (0.34, 0.35, 0.34)), 0.75, 0.30, bump=0.006)
    # out of the lake a moment ago: black from below, and where it still runs down
    here, part, run, noise, mix = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMixShader"))
    run.inputs["Scale"].default_value = (13.0, 13.0, 1.3)
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.0, 6.0
    nt.links.new(here.outputs["Object"], part.inputs[0])
    nt.links.new(here.outputs["Object"], run.inputs[0])
    nt.links.new(run.outputs[0], noise.inputs["Vector"])
    low = calc(nt, "MULTIPLY_ADD", part.outputs["Z"], -5.0, 1.45)
    wet = calc(nt, "ADD", low, calc(nt, "MULTIPLY_ADD", noise.outputs[0], 4.4, -2.2))
    nt.links.new(calc(nt, "MINIMUM", calc(nt, "MAXIMUM", wet, 0.0), 1.0), mix.inputs[0])
    nt.links.new(damp, mix.inputs[1])
    nt.links.new(soaked, mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def dark_wet(name, rgb, rough, spec=0.5):
    m = new_material(name)
    nt = m.node_tree
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = (*rgb, 1), rough, spec
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def hull(points):
    """The shortest way round a set of points: how a taut rope lies."""
    pts = sorted({(round(a, 5), round(b, 5)) for a, b in points})
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    out = []
    for run in (pts, pts[::-1]):
        part = []
        for p in run:
            while len(part) > 1 and cross(part[-2], part[-1], p) <= 0:
                part.pop()
            part.append(p)
        out += part[:-1]
    return out


POLE_Y, POLE_Z, POLE_R, BEARER = 0.132, -0.032, 0.032, 0.32  # under the coffin, and how far out the bearers' feet stand


def coffin(col, number, place, names, mats, seen=1):
    """A village coffin out of the lake: the downloaded one, body and lid, on two poles, tied with the bearers' rope.
    Every one of another age. No name on it. The knots are on the side that is seen (1 or -1)."""
    rnd = random.Random(f"{SEED}-tabut-{7 if number == 8 else number}")
    real = {o.data.name.split(".")[0]: o.data for o in blend_objects("western_coffin_alexjj")}
    for me in real.values():
        me.materials[0], me.materials[1] = mats[2], mats[3]
        if "dar" not in me:
            me["dar"] = 1
            if me == real["tabut_kapak"]:
                continue
            co = np.empty((len(me.vertices), 3), np.float32)
            me.vertices.foreach_get("co", co.ravel())
            co[:, 1] *= foot_in(co[:, 0])
            me.vertices.foreach_set("co", co.ravel())
            me.update()
    if "catik" not in real["tabut_kapak"]:
        real["tabut_kapak"]["catik"] = 1
        raise_lid(real["tabut_kapak"], real["tabut_govde"])
    ob = bpy.data.objects.new(names[0], real["tabut_govde"])
    lid = bpy.data.objects.new(names[1], real["tabut_kapak"])
    for o in (ob, lid):
        col.objects.link(o)
        o["yas"] = random.Random(f"{SEED}-yas-{7 if number == 8 else number}").random()
    ob.matrix_world = place
    lid.parent, lid.location = ob, (0, 0, HIGH)
    tag(lid, None, "tabut yere çarpınca açılır; kara su boşalır ve içinden Lâl doğrulur")
    body = Soup()
    co, _, q, _ = block((LONG - 0.10, 1.0, HIGH - 0.05), (0.1, 0.5, 0.16), 0.004)  # behind the gaps it is black: full of the lake
    co = np.stack([co[:, 0], co[:, 1] * 2 * (half_at(co[:, 0]) - 0.055), co[:, 2] + HIGH / 2], -1)
    body.add(co, q, mat=1)
    # poles: two young trunks, peeled, longer than the coffin
    ends = []
    for side in (-1, 1):
        a, b = -LONG / 2 - rnd.uniform(0.42, 0.52), LONG / 2 + rnd.uniform(0.42, 0.52)
        bow, ph = rnd.uniform(-0.02, 0.02), rnd.uniform(0, 6)
        line = [Vector((x, side * (POLE_Y + 0.012 * (x - a) / (b - a)) + bow * math.sin(3.14 * (x - a) / (b - a)), POLE_Z + 0.008 * math.sin(2.1 * x + ph))) for x in np.linspace(a, b, 60)]
        run = np.linspace(0, 1, 60)
        rad = POLE_R * (1.08 - 0.2 * run) * (1 + 0.10 * drift(run * 14 + ph, run * 0, 340, 3))
        rad[[0, -1]] *= 0.82
        co, q, uv = pipe(line, rad, 14, 1.1)
        body.add(co, q, uv * (1, 0.5), own=rnd.uniform(0.8, 1.0))
        for k, sgn in ((0, -1), (59, 1)):  # sawn ends
            base = len(co) - 14 if k else 0
            c = co[base:base + 14]
            fan = np.concatenate([c, (c.mean(0) + (c - c.mean(0)) * 0.02 + (0.004 * sgn, 0, 0))])
            f = grid_quads(2, 14, wrap=True)
            body.add(fan, f if sgn > 0 else f[:, ::-1], np.concatenate([c[:, 1:], c[:, 1:] * 0.5]), own=0.9)
            ends.append((line[k], sgn, side))
    lash = Soup()
    for x in (-0.66, 0.24):  # the rope goes round coffin and poles as tight as it can
        x += rnd.gauss(0, 0.02)
        R, w, ease = 0.0088, float(half_at(x)) + 0.004, 0.016
        for turn in range(2):
            xx, ph = x + (turn - 0.5) * 0.021, rnd.uniform(0, 6.28)

            askew = rnd.uniform(0.010, 0.022) * (2.1 if turn else -1)

            def lean(y, z, ph=ph, skew=askew):  # thrown over in the dark, not ruled
                return skew * math.sin(math.atan2(z - HIGH / 2, y) + ph) + 0.004 * math.sin(17 * y + 23 * z + ph)

            pts = [(-w + 0.004, 0.0), (w - 0.004, 0.0)] + [(s_ * (w + 0.005 - ease + ease * math.cos(a)), HIGH + 0.008 - ease + ease * math.sin(a)) for s_ in (-1, 1) for a in np.linspace(0, 1.5708, 6)]
            rise, knee = (float(k) for k in ridge_at(x))
            pts += [(s_ * (knee + 0.004), HIGH + rise + 0.012) for s_ in (-1, 1)]
            for side in (-1, 1):
                pts += [(side * (POLE_Y + 0.006) + (POLE_R + 0.002) * math.cos(a), POLE_Z + (POLE_R + 0.002) * math.sin(a)) for a in np.linspace(0, 6.2832, 16)]
            off = R * (0.65 + 1.15 * turn)  # pulled into the wet wood; the second turn lies loose across the first
            ring = hull([(a * (1 + off / max(abs(a), 0.1)), b + (off if b > 0.2 else -off if b <= 0.0 else 0)) for a, b in pts])
            loop, out = ring + ring[:1], []
            for (a0, b0), (a1, b1) in zip(loop, loop[1:]):
                m = max(1, round(math.hypot(a1 - a0, b1 - b0) / 0.03))
                out += [Vector((xx + lean(a0 + (a1 - a0) * k / m, b0 + (b1 - b0) * k / m), a0 + (a1 - a0) * k / m, b0 + (b1 - b0) * k / m)) for k in range(m)]
            rope(lash, out + out[:1], R, frayed=False, seed=number * 7 + turn, wet=[0.6, 0.8])
        rnd.choice((-1, 1))  # not used; without this draw every rope after it would lie otherwise than in the judged frames
        tied = Vector((x, seen * (w + 2.2 * R), HIGH * rnd.uniform(0.50, 0.66)))
        knot(lash, tied, 0.0125, (1, 0.2, 0.3), seed=3)
        for hand in (-1, 1):  # and what was left over hangs from it, its ends gone to threads
            long, ph = rnd.uniform(0.11, 0.21), rnd.uniform(0, 6.28)
            rope(lash, [tied + Vector((hand * (0.012 + 0.035 * t ** 0.6) + 0.010 * math.sin(5 * t + ph) * t, seen * (0.012 * math.sin(3.1 * min(1, t * 1.4))), 0.016 * math.sin(min(1.0, t * 5) * 3.14) - long * t)) for t in np.linspace(0, 1, 14)],
                 0.0080, seed=number * 11 + hand, wet=[0.6, 0.9], hair=5)
    body.mesh(names[0] + "_siriklar", col, mats).parent = ob
    tie = lash.mesh(names[0] + "_bag", col, [bpy.data.materials["SAPEL_ip"]])
    tie.parent = ob
    # the black water that drips from it
    drops = Soup()
    for _ in range(30):
        x, side = rnd.uniform(-0.9, 0.9), rnd.choice((-1, 1, 0.3, -0.4))
        y = side * float(half_at(x)) * 0.99
        long = rnd.uniform(0.008, 0.035)
        line = [Vector((x, y, 0.002 - long * t)) for t in np.linspace(0, 1, 6)]
        drops.add(*pipe(line, [0.0030, 0.0019, 0.0015, 0.0024, 0.0046, 0.0010], 8))
        if rnd.random() < 0.4:
            z = -rnd.uniform(0.08, 0.5)
            drops.add(*pipe([Vector((x, y, z + 0.012 * t)) for t in np.linspace(0, 1, 6)], [0.0005, 0.0030, 0.0036, 0.0028, 0.0013, 0.0003], 8))
    wet = drops.mesh(names[0] + "_su", col, [bpy.data.materials["SAPEL_kara_su"]])
    wet.parent = ob
    running(ob.data, rnd, 26 if number == 8 else 80).mesh(names[0] + "_akan", col, [bpy.data.materials["SAPEL_su"]]).parent = ob
    tag(ob, "dibinden kara su damlar; içeriden ziyaretçinin kendi soluğu duyulur, hep bir an geç", "ziyaretçi kapağa eğilince içeriden bir kez vurulur")
    return ob, ends



def bare_feet(col, name, at, d, out, top, mat_):
    """Four men stood here a moment ago with the weight on them: eight bare soles, fresh, all to the chapel."""
    foot = np.load(str(LIB / "models" / "human_track_hatala" / "iz.npy"))
    rows, cols = foot.shape
    rnd = random.Random(f"{SEED}-tasiyan-{name}")
    side_way = Vector((-d.y, d.x))
    soup = Soup()
    ahead = math.atan2(d.y, d.x)
    for x in out[0]:
        for side in (-1, 1):
            spot = at + d * (x + rnd.gauss(0, 0.05)) + side_way * side * (out[1] + rnd.uniform(0, 0.05))
            prints = [(spot + side_way * (0.085 * s_ + rnd.gauss(0, 0.01)) + d * rnd.gauss(0, 0.05), ahead + 0.14 * s_ + rnd.gauss(0, 0.05), s_ > 0, rnd.uniform(0.94, 1.05), rnd.uniform(2.4, 3.2)) for s_ in (-1, 1)]
            a = np.arange(-0.27, 0.2701, 0.005)
            A, B = np.meshgrid(a, np.arange(-0.24, 0.2401, 0.005), indexing="ij")
            X, Y = spot.x + A * d.x + B * side_way.x, spot.y + A * d.y + B * side_way.y
            Z = np.array([[top(x_, y_) for x_, y_ in zip(p, q)] for p, q in zip(X[::4, ::4], Y[::4, ::4])])
            i, j = np.arange(len(a)) / 4, np.arange(X.shape[1]) / 4
            i0, j0 = np.clip(i.astype(int), 0, Z.shape[0] - 2), np.clip(j.astype(int), 0, Z.shape[1] - 2)
            fi, fj = np.clip(i - i0, 0, 1)[:, None], np.clip(j - j0, 0, 1)[None]
            Z = (Z[i0][:, j0] * (1 - fj) + Z[i0][:, j0 + 1] * fj) * (1 - fi) + (Z[i0 + 1][:, j0] * (1 - fj) + Z[i0 + 1][:, j0 + 1] * fj) * fi
            for ax in (0, 1, 0, 1):  # weight presses the clods flat before the sole sinks in
                Z = box_mean(Z, 31, ax)
            rim = np.clip(1 - np.hypot(A / 0.26, B / 0.23) + 0.5 * drift(X * 7, Y * 7, 350, 3), 0, 1)
            Z = Z - 0.030 + 0.052 * np.clip(rim * 3.2, 0, 1) + 0.006 * drift(X * 9, Y * 9, 351, 2)
            wet = np.full(X.shape, 0.45)
            for p, yaw, left, size, deep in prints:
                dx, dy = X - p.x, Y - p.y
                fa = (dx * math.cos(yaw) + dy * math.sin(yaw)) / size * 1000 + cols / 2
                fb = (-dx * math.sin(yaw) + dy * math.cos(yaw)) / size * 1000 * (1 if left else -1) + rows / 2
                ok = (fa >= 0) & (fa < cols - 1) & (fb >= 0) & (fb < rows - 1)
                sole = np.where(ok, foot[np.clip(fb.astype(int), 0, rows - 1), np.clip(fa.astype(int), 0, cols - 1)], 0.0)
                Z = Z + sole * deep
                wet = np.maximum(wet, np.clip((-sole - 0.0065) / 0.003, 0, 1.1))  # water gathers under heel, ball and toes
            soup.add(np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(*X.shape)[:, ::-1], own=wet.ravel())
    return tag(soup.mesh(name, col, [mat_]), "taze çıplak ayak izleri: tabutu taşıyanlar, taşıyan yoktur")


def churned():
    """Mud just trodden: darker and wetter than the path."""
    m = new_material("SAPEL_taze_camur")
    nt = m.node_tree
    mud = damp_earth(m, size=1.0, box=True)
    damp = surface(nt, mud, drab(nt, mud["diff"], 0.60, (0.42, 0.42, 0.42)), 0.62, 0.2, bump=0.035)
    pool = surface(nt, mud, drab(nt, mud["diff"], 0.50, (0.12, 0.12, 0.12)), 0.50, 0.03, bump=0.035)
    nt.links.new(blend(nt, "kendi", damp, pool, 0.62, 0.90, 16.0), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# --- What grows there ------------------------------------------------------------------------------------

def clear_way(line, rests):
    """No trunk, grave or fern stands in the way."""
    s, P, _ = line
    away = lambda o: float(np.min(np.hypot(P[::8, 0] - o.location.x, P[::8, 1] - o.location.y)))
    near = lambda o, m: any((o.location.xy - r.at).length < m for r in rests)
    gone = 0
    for name, keep in (("ORMAN", 1.2), ("D3_mezarlik", 1.2), ("D6_otlar", 1.3)):
        for o in list(bpy.data.collections[name].objects):
            if 14 < o.location.x < 70 and o.location.y > 17 and not (name == "ORMAN" and not o.name.startswith("agac")) and (away(o) < keep or near(o, 1.7)):
                bpy.data.objects.remove(o)
                gone += 1
    trees = [o for o in bpy.data.collections["ORMAN"].objects if o.name.startswith("agac") and o.location.y > 17]
    dead = [o for o in trees if o.data.name.startswith("Aset_tree")]
    for o in [o for o in trees if o not in dead and any((o.location.xy - d.location.xy).length < 0.9 for d in dead)]:
        bpy.data.objects.remove(o)  # a pine that grew up inside a dead trunk
        gone += 1
    for o in dead:
        if (o.location.xy - Vector((41.2, 36.05))).length < 0.5 and "dondu" not in o:
            o.rotation_euler.z, o["dondu"] = o.rotation_euler.z + 0.75, True  # two knot-holes lay in one line with the first view down the path
    for me in {o.data for o in dead}:  # the scan of the dead trunks has holes one sees the fog through
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.to_mesh(me)
        bm.free()
    return gone


def roots_across(col, line, rests, top, rnd):
    """The trees' roots cross under the path and come up in it, barked where nobody steps, worn bare in the middle."""
    s, P, D = line
    m = new_material("SAPEL_kok")
    nt = m.node_tree
    bark = scan_nodes(m, "bark/pine_bark", "4k", uv="yer")
    rough_ = surface(nt, bark, drab(nt, bark["diff"], 0.7, (0.42, 0.40, 0.38)), 0.9, 0.9, uv="yer")
    bare = surface(nt, bark, drab(nt, bark["diff"], 0.5, (0.50, 0.46, 0.42)), 0.45, 0.25, uv="yer")
    nt.links.new(blend(nt, "kendi", rough_, bare, 0.45, 0.75, 14.0), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    soup, made = Soup(), 0

    def root(x, y, head, r, long, deep):
        nonlocal made
        line_, lift, turn = [], rnd.uniform(0.15, 0.75), rnd.gauss(0, 0.25)
        steps = max(8, int(long / 0.03))
        ph = rnd.uniform(0, 6.28)
        for k in range(steps):
            t = k / (steps - 1)
            head += (turn * 0.03 + 0.11 * math.sin(7 * t * long + ph) * 0.35 + rnd.gauss(0, 0.05))
            x, y = x + 0.03 * math.cos(head), y + 0.03 * math.sin(head)
            up = math.sin(math.pi * t) ** 0.5 * (0.55 + 0.45 * math.sin(5 * t * long + ph))  # it dives and comes up again
            line_.append(Vector((x, y, top(x, y) + r * (lift * 1.5 * up - 1.15 * (1 - up)))))
        run = np.linspace(0, 1, steps)
        rad = r * (1 - 0.55 * run) * (1 + 0.30 * drift(run * long * 5 + ph, run * 0, 370, 3))
        co, q, uv = pipe(line_, rad, 16, 0.42)
        mid = np.repeat(np.array([p[:] for p in line_]), 16, 0)
        n = (co - mid) / np.maximum(np.repeat(rad, 16)[:, None], 1e-6)
        knobs = around(lambda a, b: drift(a * 22 + ph, b * 22, 371, 3), co, n)
        off = np.array([float(np.min(np.hypot(P[::8, 0] - a, P[::8, 1] - b))) for a, b in co[::16, :2]]).repeat(16)
        worn = np.clip(n[:, 2] * 1.4 - 0.2, 0, 1) * np.clip((0.75 - off) / 0.35, 0, 1)
        soup.add(co + n * (np.repeat(rad, 16) * 0.55 * knobs * (1 - 0.7 * worn))[:, None], q, uv, own=worn)
        made += 1
        if deep and long > 0.8:
            k = rnd.randint(int(steps * 0.25), int(steps * 0.6))
            root(line_[k].x, line_[k].y, math.atan2(*(line_[k + 1] - line_[k]).yx) + rnd.choice((-1, 1)) * rnd.uniform(0.35, 0.8), float(rad[k]) * 0.62, long * rnd.uniform(0.35, 0.6), deep - 1)
    for _ in range(44):
        at = rnd.uniform(9.8, s[-1] - 2)
        if any(abs(at - r.s) < 1.15 for r in rests):
            continue
        i, side = int(at / GRAIN), rnd.choice((-1, 1))
        u = side * rnd.uniform(0.7, 1.4)
        x, y = P[i] + np.array([-D[i, 1], D[i, 0]]) * u
        root(x, y, math.atan2(D[i, 1], D[i, 0]) - side * rnd.uniform(0.9, 2.0), rnd.uniform(0.016, 0.046), rnd.uniform(1.3, 2.9), 2)
    soup.mesh("SAPEL_kokler", col, [m])
    return made


POOLS = []  # of every puddle, where leaves float: (row, aside)


def litter(col, line, top):
    """What the pines let fall: needles two by two, and the leaves of the few oaks, curled; trodden away in the middle."""
    s, P, D = line
    rng = np.random.default_rng(1986)
    n = 64000
    i = rng.integers(int(3.0 / GRAIN), len(s), n)
    u = rng.uniform(-STRIP + 0.1, STRIP - 0.1, n)
    keep = rng.random(n) < np.clip((np.abs(u) - 0.28) / 0.5, 0.06, 1) * np.clip(0.55 + 1.6 * drift(P[i, 0] * 1.5 + u, P[i, 1] * 1.5 - u, 381, 3), 0.1, 1)
    afloat = np.array([q for pool in POOLS for q in pool]).reshape(-1, 2)  # leaves on the standing water, drifted to its rim
    i, u = np.concatenate([afloat[:, 0].astype(int), i[keep]]), np.concatenate([afloat[:, 1], u[keep]])
    xy = P[i] + np.stack([-D[i, 1], D[i, 0]], -1) * u[:, None]
    n = len(xy)
    z = np.array([top(float(x), float(y)) for x, y in xy])
    dark = rng.uniform(0, 1, n)
    soup = Soup()
    few = n // 12
    a, long = rng.uniform(0, 6.283, n), rng.uniform(0.045, 0.095, n)  # needles
    t = np.linspace(-0.5, 0.5, 4)
    for fork in (-1, 1):
        head = a[few:] + fork * rng.uniform(0.03, 0.16, n - few)
        bow = rng.normal(0, 0.10, n - few)
        along = (t[None] + 0.5) * long[few:, None]
        mid = np.stack([xy[few:, 0, None] + along * np.cos(head)[:, None] - bow[:, None] * along * np.sin(head)[:, None] * t[None],
                        xy[few:, 1, None] + along * np.sin(head)[:, None] + bow[:, None] * along * np.cos(head)[:, None] * t[None],
                        z[few:, None] + 0.004 + rng.uniform(0, 0.010, n - few)[:, None] * (1 + t[None])], -1)
        side = np.stack([-np.sin(head), np.cos(head), np.zeros(n - few)], -1)[:, None] * 0.0009 * np.array([0.8, 1, 0.9, 0.3])[None, :, None]
        co = np.stack([mid - side, mid + side], 2).reshape(-1, 3)
        q = np.array([(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(3)])
        soup.add(co, (q[None] + 8 * np.arange(n - few)[:, None, None]).reshape(-1, 4), own=np.repeat(dark[few:], 8))
    g = np.linspace(-1, 1, 5)
    G, H = np.meshgrid(g, np.linspace(-1, 1, 3), indexing="ij")
    wide = np.array([0.04, 0.75, 1.0, 0.8, 0.05])[:, None]
    size, curl, roll = rng.uniform(0.018, 0.036, (3, few)) * np.array([[1], [0.5], [1]])
    ca, sa = np.cos(a[:few])[:, None, None], np.sin(a[:few])[:, None, None]
    lx, ly = G[None] * size[:, None, None], (H * wide)[None] * size[:, None, None] * 0.52
    lz = 0.006 + curl[:, None, None] * (0.9 * G[None] ** 2 + 0.8 * (H * wide)[None] ** 2) + roll[:, None, None] * 0.25 * G[None] * rng.choice((-1, 1), few)[:, None, None]
    co = np.stack([xy[:few, 0, None, None] + lx * ca - ly * sa, xy[:few, 1, None, None] + lx * sa + ly * ca, z[:few, None, None] + lz], -1).reshape(-1, 3)
    uv = np.stack(np.broadcast_arrays(rng.random(few)[:, None, None] + lx / 2, rng.random(few)[:, None, None] + ly / 2), -1).reshape(-1, 2)
    soup.add(co, (grid_quads(5, 3)[None] + 15 * np.arange(few)[:, None, None]).reshape(-1, 4), uv, 1, np.repeat(dark[:few], 15))
    mats = []
    for name, tint in (("SAPEL_igne", None), ("SAPEL_yaprak", (0.40, 0.38, 0.35))):
        m = new_material(name)
        nt = m.node_tree
        if tint:
            maps = scan_nodes(m, "decay_leaves/dry_decay_leaves", "4k", uv="yer")
            out = surface(nt, maps, drab(nt, maps["diff"], 0.55, tint), 0.9, 0.35, uv="yer")
        else:
            b, mix = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs[6].default_value, mix.inputs[7].default_value = (0.030, 0.020, 0.013, 1), (0.16, 0.105, 0.060, 1)
            nt.links.new(attribute(nt, "kendi"), mix.inputs[0])
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = 0.55
            out = b.outputs[0]
        nt.links.new(out, nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        mats.append(m)
    ob = soup.mesh("SAPEL_dokuntu", col, mats)
    ob.visible_shadow = False
    return n


def undergrowth(col, line, rests, top, low):
    """Dead bracken, thatch and tussocks on both sides, roots across the way, moss along the stones."""
    s, P, D = line
    rnd = random.Random(f"{SEED}-sapel-ot")
    lib = bpy.data.collections["ORMAN_kutuphane"]
    ferns = [[bracken(f"egrelti_{lod}_{k}", 40 + k, lod) for k in range(8)] for lod in range(3)]
    mats, straw = ([wetter(o.data) for o in lib.objects if o.get("kuru_ot") == k] for k in ("hasir", "obek"))
    made = {"egrelti": 0, "ot": 0, "kok": 0}
    for o in bpy.data.collections["D6_otlar"].objects:  # what the terrace planted for a look from afar
        if o.name.startswith("arka_egrelti") and 16 < o.location.x < 70 and o.location.y > TERRACE[3]:
            d = float(np.min(np.hypot(P[::8, 0] - o.location.x, P[::8, 1] - o.location.y)))
            if d < 12:
                o.data = ferns[2 if d < 4.5 else 1][int(o.data.name.split("_")[2])]

    def plant(kind, me, x, y, z, size, tilt=0.12, shadow=True):
        ob = bpy.data.objects.new(f"sapel_{kind}_{made[kind]:04d}", me)
        ob.location, ob.scale = (x, y, z), (size, size, size)
        ob.rotation_euler = (rnd.gauss(0, tilt), rnd.gauss(0, tilt), rnd.uniform(0, 6.283))
        ob.display_type, ob.visible_shadow = "BOUNDS", shadow
        col.objects.link(ob)
        made[kind] += 1
        return ob

    def off(x, y):
        return float(np.min(np.hypot(P[::8, 0] - x, P[::8, 1] - y)))

    for _ in range(5200):
        i, side = rnd.randrange(int(8.6 / GRAIN), len(s)), rnd.choice((-1, 1))
        u = 0.75 + 17 * rnd.random() ** 1.9
        x, y = P[i] + np.array([-D[i, 1], D[i, 0]]) * side * u
        d = off(x, y)
        if d < 0.72 or y < TERRACE[3] + 0.6 or 58.0 < x < 66 and y > 52 or any((Vector((x, y)) - r.at).length < 1.2 for r in rests):
            continue
        z = (top(x, y) if d < STRIP else float(low(x, y))) - 0.03
        clump = float(drift(np.float64(x * 0.35), np.float64(y * 0.35), 360, 3))
        if rnd.random() < 0.42 + 1.4 * clump and d > 1.35:
            size = rnd.uniform(0.6, 1.2) * min(1.0, 0.25 + 0.25 * d)
            plant("egrelti", rnd.choice(ferns[2 if d < 2.6 else 1 if d < 6 else 0]), x, y, z, size, 0.16)
        elif d < 7 and rnd.random() < 0.75:
            if rnd.random() < 0.55:
                plant("ot", rnd.choice(mats), x, y, z + 0.015, rnd.uniform(0.45, 0.95) * min(1.0, 0.4 + 0.4 * d), 0.07, False)
            else:
                plant("ot", rnd.choice(straw), x, y, z, rnd.uniform(0.35, 0.8) * min(1.0, 0.35 + 0.4 * d), 0.1)
    made["kok"] = roots_across(col, line, rests, top, rnd)
    made["dokuntu"] = litter(col, line, top)
    return made


def path_mist(col):
    """The wood's fog lies in the hollow way to a man's chest and goes on past the chapel; it climbs with the ground."""
    ob = box("SAPEL_sis", col, 6.0, 86.0, 27.0, 84.0, -1.5, 9.0, None)
    m = new_material("SAPEL_sis")
    nt = m.node_tree
    pos, sep, noise, fall, tear, vol = (nt.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeVolumePrincipled"))
    nt.links.new(pos.outputs["Position"], sep.inputs[0])
    nt.links.new(pos.outputs["Position"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.28, 4.0
    rise = calc(nt, "MULTIPLY_ADD", sep.outputs["X"], 0.080, calc(nt, "MULTIPLY_ADD", sep.outputs["Y"], 0.060, -4.52))  # the slope up to the chapel
    over = calc(nt, "SUBTRACT", sep.outputs["Z"], calc(nt, "MINIMUM", calc(nt, "MAXIMUM", rise, 0.0), 3.3))
    fall.interpolation_type = tear.interpolation_type = "SMOOTHSTEP"
    for n, v in ((fall, (0.1, 2.9, 1.0, 0.06)), (tear, (0.34, 0.68, 0.15, 1.0))):
        for k, x in zip(("From Min", "From Max", "To Min", "To Max"), v):
            n.inputs[k].default_value = x
    nt.links.new(over, fall.inputs["Value"])
    nt.links.new(noise.outputs["Fac"], tear.inputs["Value"])
    nt.links.new(calc(nt, "MULTIPLY", calc(nt, "MULTIPLY", fall.outputs[0], tear.outputs[0]), 0.085), vol.inputs["Density"])
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    nt.links.new(vol.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    ob.data.materials.clear()
    ob.data.materials.append(m)
    ob.display_type = "WIRE"


def openings(col, rests):
    """The people who carried cut the crowns above each stone: there the night is a little paler, and between two of them it is dark."""
    for r in rests:
        rnd = random.Random(f"{SEED}-ay-{r.k}")
        if r.k == 7:  # on what hangs beside the stone, from almost overhead, so that its shadow lies under it
            moon_break(col, "SAPEL_ay_7", (*r.way, r.z + 1.55), 2000.0, 28, el=78)
            continue
        moon_break(col, f"SAPEL_ay_{r.k}", (*r.at.lerp(r.way, 0.45), r.z + 0.5), 1300.0 * rnd.uniform(0.8, 1.15), rnd.uniform(27, 33))


# --- All of it -------------------------------------------------------------------------------------------

TURNED = -0.98


def hang(col, line, rest, mats, top, mud):
    """The seventh again, where nobody carries it: across the middle of the path, level, on the shoulders of four men who
    are not there, its head to whoever looks back; the four ropes slack, their ends lifted towards the chapel. Under each end of the poles two bare feet stand in the mud."""
    s, P, D = line
    i = int(rest.s / GRAIN)
    at, d = Vector(P[i]), Vector(D[i])
    at += Vector((0.0, 0.25))  # seen from the chapel it stands over the middle of the way, and no stone behind its poles
    d.rotate(Matrix.Rotation(TURNED, 2))  # they were turning it to the chapel door when they let go
    ground = top(at.x, at.y)
    place = Matrix.Translation((at.x, at.y, ground + 1.50)) @ Matrix.Rotation(math.atan2(d.y, d.x) + 0.05, 4, "Z") @ Matrix.Rotation(0.015, 4, "Y") @ Matrix.Rotation(-0.12, 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")  # head first; no more than four men of unequal height would let it lean
    ob, ends = coffin(col, 8, place, ("SAPEL_havada_tabut", "SAPEL_havada_kapak"), mats, -1)
    mine = [o for o in col.objects if o.name.startswith(("SAPEL_havada_tabut", "SAPEL_havada_kapak"))]
    sheen(col, "SAPEL_havada_isik", place, at + Vector(D[i]) * 6.0, 13.0, mine)
    side_ = (place.to_3x3() @ Vector((0.35, 1.0, 0))).xy.normalized()  # and the pale ground mist on the side that leans over the path
    sheen(col, "SAPEL_havada_sis", place, at - side_, 19.0, mine, up=-0.5)
    rnd = random.Random(f"{SEED}-havada")
    n, chapel = Vector((-d.y, d.x)), (Vector(P[-1]) - at).normalized()
    for k, (end, sgn, side) in enumerate(ends):
        tie = place @ Vector((end.x - sgn * 0.12, end.y, end.z - POLE_R))
        long, ph = (0.92, 0.86, 0.90, 0.98)[k] * rnd.uniform(0.95, 1.1), rnd.uniform(0, 6.28)
        aside = (place.to_3x3() @ Vector((sgn * 0.4, side, 0))).xy.normalized()  # clear of the lid, into the open fog
        free, rise = [tie.copy()], rnd.uniform(1.20, 1.42)
        for t in np.linspace(0.0, 1.0, 22)[1:]:  # slack for a hand's breadth, then they float up as if it still lay under water, all towards the chapel
            a = -1.35 + (1.35 + rise) * min(1.0, t * 2.6) ** 0.8 + 0.95 * math.sin((4.6, 6.0, 5.2, 5.6)[k] * t + ph) * t ** 0.7
            free.append(free[-1] + (Vector((*(chapel * 0.55 * math.cos(a) + aside * (0.75, 0.75, 1.0, 1.7)[k] * math.cos(a) + n * 0.80 * math.sin(4.3 * t + 1.7 * ph)), math.sin(a)))).normalized() * long / 21)
        soup = Soup()
        R = 0.0115
        wrap = [Vector((0, (POLE_R + R) * math.cos(a) * side, (POLE_R + R) * math.sin(a))) for a in np.linspace(1.6, 7.6, 18)]
        turn = place.to_3x3()
        mid = place @ Vector((end.x - sgn * 0.12, end.y, end.z))
        lap = [mid + turn @ (q + Vector((0.008 * j / 3, 0, 0))) for j, q in enumerate(wrap)]
        path = lap + free
        rel = [q - tie for q in path]
        rope(soup, rel, R, seed=900 + k, wet=[0.8, 0.5, 0.4, 0.6], undone=(0.035, 0.20, 0.0, 0.11)[k])  # one cut short, one far undone, one still knotted
        if k == 2:
            knot(soup, rel[-3], R * 0.60, rel[-1] - rel[-5], seed=7)
        knot(soup, Vector((0, 0, -0.004)), R * 0.62, free[0] - tie, seed=k)
        rp = soup.mesh(f"SAPEL_havada_ip_{k + 1}", col, [bpy.data.materials["SAPEL_ip"]], Matrix.Translation(tie))
        tag(rp, "boş ucu rüzgârsız havada şapele doğru kalkar, ağır ağır sallanır")
    bare_feet(col, "SAPEL_havada_iz", at, d, ((-LONG / 2 - 0.30, LONG / 2 + 0.28), BEARER), top, mud)
    # mud that has just let go of the poles
    stones = [m for m in bpy.data.meshes if m.name.startswith("MEZAR_kesek_HARPUSTA") and m.name.endswith("_0")]
    for k in range(11):
        end, sgn, side = rnd.choice(ends)
        q = place @ Vector((end.x - sgn * rnd.uniform(0, 0.25), end.y + rnd.gauss(0, 0.02), 0))
        size = min(0.03, rnd.lognormvariate(math.log(0.009), 0.5))
        c = bpy.data.objects.new(f"SAPEL_havada_camur_{k:02d}", rnd.choice(stones))
        fall = rnd.random() ** 0.7
        g = top(q.x, q.y)
        c.location = (q.x, q.y, max(g + size * 0.2, q.z - fall * (q.z - g) * 1.15))
        c.rotation_euler, c.scale = [rnd.uniform(0, 6.283) for _ in range(3)], (size, size, size)
        col.objects.link(c)


def left_burning(col, r):
    """Whoever carried last has left a lantern on the first stone, on its edge, as if to be back at once."""
    x = 0.12
    foot = drape(r, x, r.toward * (r.edge(x, r.toward) - 0.10), 0.0)
    stand = r.frame @ Matrix.Translation(foot) @ Matrix.Rotation(0.7, 4, "Z") @ Matrix.Scale(1.2, 4)  # a big stable lantern
    wet = [o for o in bpy.data.objects if o.name.startswith(("SAPEL_tabut_2", "SAPEL_kapak_2")) and o.type == "MESH" and not o.name.endswith(("_siriklar", "_leke", "_bag"))]
    L = bpy.data.lights.new("SAPEL_fener_aksi", "POINT")  # its flame in the wet boards of the coffin on the second stone
    L.energy, L.color, L.shadow_soft_size, L.volume_factor, L.diffuse_factor = 6000.0, (1.0, 0.62, 0.30), 0.06, 0.0, 0.035
    ob = bpy.data.objects.new(L.name, L)
    ob.location = stand @ Vector((0, 0, 0.42))
    col.objects.link(ob)
    light_only(ob, wet, "INCLUDE")
    itself = lantern(col, "SAPEL", stand, "alevi rüzgârsız havada şapele doğru eğilir; ziyaretçi ikinci taşa varınca arkasında söner")
    for o in col.objects:
        if o.name.startswith("SAPEL_fener_govde"):
            o.visible_shadow = True  # its tank keeps the stone under it dark
    near = [o for o in col.objects if o.name.startswith(("SAPEL_fener", "SAPEL_alev", "SAPEL_tas_1", "SAPEL_mum_1_", "SAPEL_mumlar_1", "SAPEL_ip_1", "SAPEL_ipler_1")) and o.name != "SAPEL_ip_1_2"]
    # The eye takes in the stone by the flame and the ferns two metres off at once, the picture does not: one flame, three
    # lamps. One is for the stone, a stronger one for all that stands round it, and a wide one only for the fog, where a
    # small lamp would be drawn as glowing beads. None of them burns out the lantern itself: there the flame is the brightest.
    for name, up, watts, soft, fog, without in (("SAPEL_fener_isik", 0.30, 68.0, 0.015, 0.0, itself), ("SAPEL_fener_yayilim", 1.30, 330.0, 0.12, 0.0, near), ("SAPEL_fener_hale", 0.30, 70.0, 0.45, 1.0, [])):
        L = bpy.data.lights.new(name, "POINT")
        L.energy, L.color, L.shadow_soft_size, L.volume_factor, L.specular_factor = watts, (1.0, 0.62, 0.30), soft, fog, 0.35
        if fog:
            L.diffuse_factor = L.specular_factor = 0.0
        ob = bpy.data.objects.new(name, L)
        ob.location = stand @ Vector((0, 0, up))
        col.objects.link(ob)
        if without:
            light_only(ob, without, "EXCLUDE")


def steps_down(col, line):
    """Down the bank of the terrace: four broken halves of the same old stone, sunk one behind the other, trodden hollow, none
    of them level any more."""
    lib = altar()
    for k in range(4):
        rnd = random.Random(f"{SEED}-basamak-{k}")
        i = int(np.argmin(np.abs(line[1][:, 1] - TERRACE[3] + 0.10 - 0.25 * k)))  # the front edge shows, the rest lies under the one above
        half, turn = (("a", 1), ("b", -1), ("a", -1), ("b", 1))[k]
        put = Matrix.Diagonal((1, turn, 1, 1)) @ Matrix.Translation((-0.53 if half == "a" else 0.53, 0, 0))
        me = altar_part(lib, f"tas_kirik_{half}", f"SAPEL_basamak_{k + 1}", put, 70 + k, lambda c: np.exp(-np.abs(c[:, 0] / 0.34) ** 4))[0]
        for _ in range(2):
            me.materials.append(bpy.data.materials[f"SAPEL_tas_{k % 4 + 1}"])
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
        across = math.atan2(*line[2][i][::-1]) + math.pi / 2 + rnd.gauss(0, 0.08)
        ob.matrix_world = Matrix.Translation((*line[1][i], TOP - 0.10 - 0.245 * k)) @ Matrix.Rotation(across, 4, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.04), 4, "X") @ Matrix.Rotation(rnd.gauss(0, 0.03), 4, "Y")


def build_chapel_path():
    root = bpy.data.collections["KABA_DIS"]
    for name in ("D7_sapel_yolu", "SAPEL_otlar"):
        old = bpy.data.collections.get(name)
        if old:
            for o in list(old.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(old)
    sweep(("SAPEL_",))
    col, grass = sub(root, "D7_sapel_yolu"), sub(root, "SAPEL_otlar")
    line, low = chapel_line(), wood_floor()
    rests = [Rest(k, *line, low) for k in range(len(RESTS))]
    print("SAPEL agac", wood_along(CHAPEL_PATH[3:], "3_ev_cevresi", 26.0), wood_along(CHAPEL_PATH[3:], "3_ev_cevresi", 110.0, rough=True), "acilan", clear_way(line, rests), flush=True)
    top = lay_path(col, line, rests, low)
    wax, hemp = wax_materials(), rope_material()
    boards = [spruce(), dark_wet("SAPEL_tabut_ici", (0.003, 0.003, 0.003), 0.5, 0.1), lake_wood(), lake_iron()]
    dark_wet("SAPEL_kara_su", (0.004, 0.004, 0.004), 0.04, 0.6)
    clear_water()
    soaked_stone()
    fresh, strands = churned(), moss_strands()
    for r in rests:
        set_rest(col, r, top)
        candles(col, r, wax)
        moss_on(col, r, strands)
        ropes(col, r, top, hemp)
        coffin(col, r.k, r.frame @ Matrix.Translation((0.02, 0, 0.010 + 2 * POLE_R)) @ Matrix.Rotation(math.pi + 0.02 * (r.k % 3 - 1), 4, "Z"), (f"SAPEL_tabut_{r.k}", f"SAPEL_kapak_{r.k}"), boards, -r.toward)  # head first: the wrong way round
        soak(col, r)
        sheen(col, f"SAPEL_tabut_{r.k}_isik", r.frame, r.way + r.d * 3.0, 30.0, [o for o in col.objects if o.name.startswith((f"SAPEL_tabut_{r.k}", f"SAPEL_kapak_{r.k}"))])
        bare_feet(col, f"SAPEL_iz_{r.k}", r.at, r.d, ((-0.78, 0.74), r.half + 0.27), top, fresh)
    steps_down(col, line)
    left_burning(col, rests[0])
    hang(col, line, rests[-1], boards, top, fresh)
    print("SAPEL bitki", undergrowth(grass, line, rests, top, low), flush=True)
    path_mist(col)
    openings(col, rests)
    under = box("SAPEL_alt", col, TERRACE[0] + 0.3, TERRACE[1] - 0.3, TERRACE[2] + 0.3, TERRACE[3] - 0.3, TOP - 0.40, TOP - 0.32, None)  # with the graves hidden their holes would show the sky
    under.data.materials.clear()
    under.data.materials.append(dark_wet("SAPEL_alt", (0.004, 0.0035, 0.003), 1.0, 0.0))
    mark = bpy.data.objects.new("SAPEL_YOLU", None)
    mark.location = (*line[1][0], TOP)
    mark["yol"] = json.dumps([[round(float(x), 2), round(float(y), 2), round(top(x, y), 2)] for x, y in line[1][::40]])
    mark["taslar"] = json.dumps([[r.k, round(r.at.x, 2), round(r.at.y, 2), round(r.frame.translation.z, 2), r.side] for r in rests])
    col.objects.link(tag(mark, "ziyaretçi arkasını her döndüğünde, az önce boş geçtiği taşın üstünde bir tabut durur",
                         "şapelin kapısından geriye baktığında yedinci tabut yolun ortasında, omuz hizasında havada durur"))

    def see(name, eye, to, lens, mist, coffins=(), focus=None, stop=2.8, lantern=None, lamp_watts=1800.0):
        view(name, eye, to, lens, lantern, focus, stop)
        cam = bpy.data.objects[name]
        cam["sis"], cam["gizle"] = mist, ["D6_kirk_mezar", "YERALTI"]  # the bone house under the chapel still stands out of the slope
        if lantern is None:
            cam["fener"] = hand_lamp(eye, to, lamp_watts)
        if coffins:
            cam["tabutlar"] = list(coffins)
        elif "tabutlar" in cam:
            del cam["tabutlar"]

    def on(s_, u_, up):
        i = min(len(line[0]) - 1, int(s_ / GRAIN))
        p = line[1][i] + np.array([-line[2][i][1], line[2][i][0]]) * u_
        return (float(p[0]), float(p[1]), top(*p) + up)
    see("KAM_sapel_bas", on(6.4, 0.0, 1.62), on(17.5, 0.0, 0.55), 26, [45.0, 47.0, 4.5, 0.42], lantern=hand_lamp(on(6.4, 0.0, 1.62), on(17.5, 0.0, 0.55), 500.0, 0.85, -0.55, 0.45))  # held out over the stone
    third = rests[2]
    eye = third.way - third.n * third.side * 0.42 - third.d * 0.95
    aim = third.frame @ Vector((0.18, third.toward * 0.16, -0.10))
    lamp = third.way - third.n * third.side * 0.10 + third.d * 1.05
    z = top(*eye)
    see("KAM_sapel_tas_fener", (*eye, z + 1.50), tuple(aim), 30, [45.0, 47.0, 4.5, 0.25], focus=1.7, stop=5.6,
        lantern=[lamp.x, lamp.y, top(*lamp) + 1.15, 7.0, 1.0, 0.72, 0.46, 0.05])
    see("KAM_sapel_geri", on(20.5, 1.50, 1.64), on(17.8, -0.70, 0.60), 25, [12.0, 22.0, 4.0, 0.35], coffins=(2,),
        lantern=hand_lamp(on(20.5, 1.50, 1.64), on(17.8, -0.70, 0.60), 900.0, 0.40, -0.45, 0.20))  # in the hand on the side of the near end
    # the near end stands across the light: what its wet runs mirror for whoever looks from there is the lamp in the puddles beside it
    box_ = bpy.data.objects["SAPEL_tabut_2"]
    M, side = box_.matrix_world, -rests[1].toward
    a, b = (M @ Vector((x, side * float(half_at(x)), HIGH * 0.55)) for x in (-0.92, -0.40))
    out = (b - a).cross(M.to_3x3() @ Vector((0, 0, 1))).normalized()
    out = out if out.dot(M.to_3x3() @ Vector((0, side, 0))) > 0 else -out
    look = ((a + b) / 2 - Vector(on(20.5, 1.50, 1.64))).normalized()
    L = bpy.data.lights.new("SAPEL_su_aksi", "POINT")
    L.energy, L.color, L.shadow_soft_size, L.volume_factor, L.diffuse_factor = 80.0, (1.0, 0.62, 0.30), 0.10, 0.0, 0.0
    L.use_shadow = False  # it lies in the puddle, under the edge of the ground
    ob = bpy.data.objects.new(L.name, L)
    ob.location = (a + b) / 2 + look.reflect(out) * 3.2
    col.objects.link(ob)
    light_only(ob, [o for o in bpy.data.objects if o.name in ("SAPEL_tabut_2", "SAPEL_tabut_2_su", "SAPEL_tabut_2_akan")], "INCLUDE")
    see("KAM_sapel_son", on(52.5, -0.25, 1.62), on(48.0, 0.0, 0.98), 27, [36.0, 46.0, 5.0, 0.42], coffins=(8,),
        lantern=hand_lamp(on(52.5, -0.25, 1.62), on(48.0, 0.0, 0.98), 880.0, 1.35, -0.25, -0.25))  # raised towards it, over the grass
    for name, at in (("KAM_sapel_bas", 13.6), ("KAM_sapel_geri", 15.2)):  # the puddle whose mirror picture serves the view
        bpy.data.objects[name]["ayna"] = on(at, 0.0, 0.03)
    bpy.data.objects["KAM_sapel_son"]["gizle"] = ["D6_kirk_mezar", "YERALTI", "D3_mezarlik"]  # the headstones are still boxes of the rough build
