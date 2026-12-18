"""Rough build of the 2026-12-17 reset, outside: the forest, the far lake, the road, the chapel
ruin and its graveyard, the raised terrace and the stone house group of docs/KONAK.md.

Rough on purpose (user, 2026-12-17: every story element at low detail first, fine detail at the
end). Run the whole rough build with kur.py; this file alone builds only the outside. It builds into the scene "Kaba" and clears only its own collection "KABA_DIS".

Axes: x east, y north, z up, metres. The house terrace's top is z = 1.0.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

SEED = 17
LAKE = Vector((-140.0, -140.0))
LAKE_R = 55.0
WATER_Z = -5.6
TERRACE = (-30.0, 38.0, -24.0, 28.0)  # x0, x1, y0, y1
GATE_X = 2.0
TOP = 1.0
ROAD = [(-95, -108), (-72, -84), (-56, -58), (-46, -34), (-42, -8), (-42, 22), (-47, 60), (-54, 110)]
CHAPEL = Vector((62.0, 58.0))


# --- Scene and collection -------------------------------------------------------------------

def scene():
    sc = bpy.data.scenes.get("Kaba") or bpy.data.scenes.new("Kaba")
    bpy.context.window.scene = sc
    sc.unit_settings.system = "METRIC"
    return sc


def fresh_collection(sc, name):
    old = bpy.data.collections.get(name)
    if old:
        for ob in list(old.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for ch in list(old.children_recursive):
            bpy.data.collections.remove(ch)
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new(name)
    sc.collection.children.link(col)
    return col


def sub(parent, name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


# --- Materials ------------------------------------------------------------------------------

def mat(name, rgb, rough=0.85, metal=0.0, spec=0.3):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1.0)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m


M = {}


def materials():
    M["stone"] = mat("kaba_tas", (0.30, 0.27, 0.23))
    M["stone_dark"] = mat("kaba_tas_koyu", (0.16, 0.15, 0.13))
    M["tile"] = mat("kaba_kiremit", (0.11, 0.05, 0.04), 0.9)
    M["wood"] = mat("kaba_ahsap", (0.20, 0.16, 0.12))
    M["hole"] = mat("kaba_bosluk", (0.01, 0.01, 0.012), 1.0)
    M["ground"] = mat("kaba_toprak", (0.07, 0.075, 0.05), 1.0)
    M["grass"] = mat("kaba_ot", (0.09, 0.11, 0.06), 1.0)
    M["road"] = mat("kaba_yol", (0.13, 0.11, 0.09), 1.0)
    M["water"] = mat("kaba_karasu", (0.004, 0.005, 0.006), 0.04)
    M["bark"] = mat("kaba_kabuk", (0.07, 0.06, 0.05), 1.0)
    M["pine"] = mat("kaba_cam", (0.025, 0.045, 0.03), 1.0)
    M["leaf"] = mat("kaba_yaprak", (0.05, 0.055, 0.03), 1.0)
    M["cloth"] = mat("kaba_kefen", (0.62, 0.60, 0.55), 0.9)
    M["red"] = mat("kaba_kurdele", (0.45, 0.02, 0.02), 0.7)
    M["figure"] = mat("kaba_olu", (0.12, 0.12, 0.11), 0.9)
    M["car"] = mat("kaba_araba", (0.10, 0.11, 0.12), 0.35, 0.6)
    M["iron"] = mat("kaba_demir", (0.06, 0.05, 0.045), 0.6, 0.8)
    g = mat("kaba_mum_isigi", (0.0, 0.0, 0.0), 1.0)
    e = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    e.inputs["Emission Color"].default_value = (1.0, 0.45, 0.15, 1)
    e.inputs["Emission Strength"].default_value = 6.0
    M["glow"] = g


# --- Mesh helpers ---------------------------------------------------------------------------

def obj(name, col, verts, faces, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def box(name, col, x0, x1, y0, y1, z0, z1, material=None):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return obj(name, col, v, f, material)


def cyl(name, col, x, y, z0, h, r0, r1=None, n=8, material=None, tilt=(0.0, 0.0)):
    r1 = r0 if r1 is None else r1
    v, f = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((math.cos(a) * r0, math.sin(a) * r0, 0))
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((math.cos(a) * r1 + tilt[0] * h, math.sin(a) * r1 + tilt[1] * h, h))
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    f.append(tuple(range(n - 1, -1, -1)))
    f.append(tuple(range(n, 2 * n)))
    ob = obj(name, col, v, f, material)
    ob.location = (x, y, z0)
    return ob


def hip_roof(name, col, x0, x1, y0, y1, z, pitch=24, over=0.55, thick=0.12):
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    lx, ly = x1 - x0, y1 - y0
    if lx >= ly:
        h = ly / 2 * math.tan(math.radians(pitch))
        ym = (y0 + y1) / 2
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0 + ly / 2, ym, z + h), (x1 - ly / 2, ym, z + h)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]
    else:
        h = lx / 2 * math.tan(math.radians(pitch))
        xm = (x0 + x1) / 2
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (xm, y0 + lx / 2, z + h), (xm, y1 - lx / 2, z + h)]
        f = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    ob = obj(name, col, v, f, M["tile"])
    s = ob.modifiers.new("kalinlik", "SOLIDIFY")
    s.thickness = thick
    return ob, h


def gable_roof(name, col, x0, x1, y0, y1, z, axis="x", pitch=30, over=0.5, thick=0.12, wall=None):
    """Ridge along axis; also closes the two gable triangles in stone when wall is given."""
    if axis == "x":
        half = (y1 - y0) / 2
        h = half * math.tan(math.radians(pitch))
        ym = (y0 + y1) / 2
        X0, X1, Y0, Y1 = x0 - over, x1 + over, y0 - over, y1 + over
        k = (half + over) / half
        v = [(X0, Y0, z + h - h * k), (X1, Y0, z + h - h * k), (X1, ym, z + h), (X0, ym, z + h),
             (X0, Y1, z + h - h * k), (X1, Y1, z + h - h * k)]
        f = [(0, 1, 2, 3), (3, 2, 5, 4)]
        tri = [[(x0, y0, z), (x0, y1, z), (x0, ym, z + h)], [(x1, y1, z), (x1, y0, z), (x1, ym, z + h)]]
    else:
        half = (x1 - x0) / 2
        h = half * math.tan(math.radians(pitch))
        xm = (x0 + x1) / 2
        X0, X1, Y0, Y1 = x0 - over, x1 + over, y0 - over, y1 + over
        k = (half + over) / half
        v = [(X0, Y0, z + h - h * k), (xm, Y0, z + h), (xm, Y1, z + h), (X0, Y1, z + h - h * k),
             (X1, Y0, z + h - h * k), (X1, Y1, z + h - h * k)]
        f = [(0, 1, 2, 3), (1, 4, 5, 2)]
        tri = [[(x0, y0, z), (x1, y0, z), (xm, y0, z + h)], [(x1, y1, z), (x0, y1, z), (xm, y1, z + h)]]
    ob = obj(name, col, v, f, M["tile"])
    s = ob.modifiers.new("kalinlik", "SOLIDIFY")
    s.thickness = thick
    if wall is not None:
        for i, t in enumerate(tri):
            obj(f"{name}_alin{i}", wall, t, [(0, 1, 2)], M["stone"])
    return ob, h


def opening(name, col, x, y, z0, w, h, face, depth=0.06, material=None):
    """A dark rough window or door slab on a wall face: face is one of S, N, E, W."""
    d = depth
    if face == "S":
        return box(name, col, x - w / 2, x + w / 2, y - d, y + 0.02, z0, z0 + h, material or M["hole"])
    if face == "N":
        return box(name, col, x - w / 2, x + w / 2, y - 0.02, y + d, z0, z0 + h, material or M["hole"])
    if face == "E":
        return box(name, col, x - 0.02, x + d, y - w / 2, y + w / 2, z0, z0 + h, material or M["hole"])
    return box(name, col, x - d, x + 0.02, y - w / 2, y + w / 2, z0, z0 + h, material or M["hole"])


# --- The land -------------------------------------------------------------------------------

def ground_height(x, y):
    d = (Vector((x, y)) - LAKE).length
    if d < LAKE_R:
        h = -6.4 - (LAKE_R - d) * 0.05
    else:
        h = min((d - LAKE_R) * 0.042, 9.0) - 6.0
    h += 0.7 * math.sin(x * 0.045 + 1.3) * math.cos(y * 0.038) + 0.35 * math.sin(x * 0.13 + y * 0.09)
    # the house sits on a gently levelled shelf
    tx, ty = max(TERRACE[0] - 6, min(x, TERRACE[1] + 6)), max(TERRACE[2] - 6, min(y, TERRACE[3] + 6))
    dd = math.hypot(x - tx, y - ty)
    w = max(0.0, 1.0 - dd / 18.0)
    return h * (1 - w) + 0.0 * w


def land(col):
    size, n = 640.0, 256
    x0 = y0 = -size / 2
    step = size / n
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = x0 + i * step, y0 + j * step
            v.append((x, y, ground_height(x, y)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    g = obj("ZEMIN_orman", col, v, f, M["ground"])
    for p in g.data.polygons:
        p.use_smooth = True
    # the far lake: black, still, irregular
    rnd = random.Random(SEED)
    pts = []
    for k in range(72):
        a = 2 * math.pi * k / 72
        r = LAKE_R + 9 * math.sin(3 * a + 0.4) + 5 * math.sin(7 * a + 1.9) + rnd.uniform(-2, 2)
        pts.append((LAKE.x + math.cos(a) * r, LAKE.y + math.sin(a) * r, WATER_Z))
    pts.append((LAKE.x, LAKE.y, WATER_Z))
    faces = [(72, k, (k + 1) % 72) for k in range(72)]
    obj("GOL_karasu", col, pts, faces, M["water"])


def road(col):
    pts = [Vector((x, y)) for x, y in ROAD]
    dense = []
    for a, b in zip(pts, pts[1:]):
        m = max(2, int((b - a).length / 2.5))
        for t in range(m):
            dense.append(a.lerp(b, t / m))
    dense.append(pts[-1])
    v, f = [], []
    for i, p in enumerate(dense):
        q = dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]
        nrm = Vector((-q.y, q.x)).normalized() * 1.8
        for s in (-1, 1):
            c = p + nrm * s
            v.append((c.x, c.y, ground_height(c.x, c.y) + 0.06))
    for i in range(len(dense) - 1):
        a = 2 * i
        f.append((a, a + 1, a + 3, a + 2))
    obj("YOL_eski_koy", col, v, f, M["road"])
    # side path from the road to the garden gate
    gx, gy = GATE_X, TERRACE[2] - 3.4
    v = [(-43.0, gy - 0.9, ground_height(-43.0, gy - 0.9) + 0.07), (-43.0, gy + 0.9, ground_height(-43.0, gy + 0.9) + 0.07),
         (gx + 0.9, gy + 0.9, ground_height(gx, gy) + 0.07), (gx + 0.9, gy - 0.9, ground_height(gx, gy) + 0.07)]
    obj("YOL_kapiya", col, v, [(0, 3, 2, 1)], M["road"])


def trees(col):
    rnd = random.Random(SEED)
    proto = sub(col, "AGAC_ornekleri")
    proto.hide_render = True
    proto.hide_viewport = True
    protos = []
    # pine
    me_parts = []
    t = cyl("p_cam_govde", proto, 0, 0, 0, 14.0, 0.28, 0.08, material=M["bark"])
    c1 = cyl("p_cam_tac1", proto, 0, 0, 3.5, 5.5, 2.6, 0.3, material=M["pine"])
    c2 = cyl("p_cam_tac2", proto, 0, 0, 6.5, 5.0, 2.0, 0.2, material=M["pine"])
    c3 = cyl("p_cam_tac3", proto, 0, 0, 9.5, 4.8, 1.4, 0.05, material=M["pine"])
    protos.append(join(proto, "PROTO_cam", [t, c1, c2, c3]))
    # oak: trunk and three lumps
    t = cyl("p_mese_govde", proto, 0, 0, 0, 6.0, 0.42, 0.25, material=M["bark"])
    lumps = [t]
    for k, (dx, dy, dz, r) in enumerate(((0, 0, 7.5, 3.2), (1.8, 0.6, 6.4, 2.4), (-1.5, -1.0, 6.8, 2.5))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(dx, dy, dz))
        s = bpy.context.active_object
        for c in s.users_collection:
            c.objects.unlink(s)
        proto.objects.link(s)
        s.data.materials.append(M["leaf"])
        lumps.append(s)
    protos.append(join(proto, "PROTO_mese", lumps))
    # dead poplar: bare trunk and a few broken branches
    parts = [cyl("p_olu_govde", proto, 0, 0, 0, 11.0, 0.3, 0.06, material=M["bark"])]
    for k in range(5):
        a = k * 2.3
        z = 3.5 + k * 1.4
        parts.append(cyl(f"p_olu_dal{k}", proto, 0, 0, z, 2.6 - k * 0.3, 0.08, 0.02, n=5,
                         material=M["bark"], tilt=(math.cos(a) * 0.8, math.sin(a) * 0.8)))
    protos.append(join(proto, "PROTO_olu", parts))

    forest = sub(col, "ORMAN")
    placed = []
    cell = {}
    min_d = 3.6

    def ok(p):
        cx, cy = int(p.x // min_d), int(p.y // min_d)
        for i in range(cx - 1, cx + 2):
            for j in range(cy - 1, cy + 2):
                for q in cell.get((i, j), ()):
                    if (q - p).length < min_d:
                        return False
        return True

    def near_road(p):
        pts = [Vector(r) for r in ROAD]
        best = 1e9
        for a, b in zip(pts, pts[1:]):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
            best = min(best, (a + ab * t - p).length)
        return best

    tries = 0
    while len(placed) < 2600 and tries < 60000:
        tries += 1
        p = Vector((rnd.uniform(-230, 230), rnd.uniform(-230, 230)))
        if (p - LAKE).length < LAKE_R + 6:
            continue
        if TERRACE[0] - 3 < p.x < TERRACE[1] + 3 and TERRACE[2] - 4 < p.y < TERRACE[3] + 3:
            continue
        if near_road(p) < 3.2:
            continue
        # the clearing before the house: the first sight of it from the road, a few dead trees only
        clearing = TERRACE[0] - 14 < p.x < TERRACE[1] + 6 and TERRACE[2] - 40 < p.y < TERRACE[2] - 2
        if clearing and rnd.random() < 0.9:
            continue
        if (p - CHAPEL).length < 11 or (abs(p.x - CHAPEL.x) < 16 and CHAPEL.y - 30 < p.y < CHAPEL.y):
            continue
        if not ok(p):
            continue
        placed.append(p)
        cell.setdefault((int(p.x // min_d), int(p.y // min_d)), []).append(p)
    for k, p in enumerate(placed):
        r = rnd.random()
        src = protos[0] if r < 0.55 else (protos[1] if r < 0.8 else protos[2])
        if TERRACE[0] - 14 < p.x < TERRACE[1] + 6 and TERRACE[2] - 40 < p.y < TERRACE[2] - 2:
            src = protos[2]
        ob = bpy.data.objects.new(f"agac_{k:04d}", src.data)
        ob.location = (p.x, p.y, ground_height(p.x, p.y) - 0.2)
        s = rnd.uniform(0.75, 1.35)
        ob.scale = (s, s, s * rnd.uniform(0.9, 1.15))
        ob.rotation_euler = (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(0, 6.28))
        forest.objects.link(ob)
    return len(placed)


def join(col, name, parts):
    ctx = bpy.context
    for o in list(ctx.selected_objects):
        if o is not None:
            o.select_set(False)
    # prototypes live in a hidden collection: make them selectable for the join
    col.hide_viewport = False
    for o in parts:
        o.select_set(True)
    ctx.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = ctx.active_object
    ob.name = name
    ob.data.name = name
    col.hide_viewport = True
    return ob


# --- The house group ------------------------------------------------------------------------

def terrace(col):
    x0, x1, y0, y1 = TERRACE
    # raised earth with sloping sides, as in the picture: not a wall
    b0 = 2.6
    v = [(x0 - b0, y0 - b0, -1.8), (x1 + b0, y0 - b0, -1.8), (x1 + b0, y1 + b0, -1.8), (x0 - b0, y1 + b0, -1.8),
         (x0, y0, TOP - 0.05), (x1, y0, TOP - 0.05), (x1, y1, TOP - 0.05), (x0, y1, TOP - 0.05)]
    obj("SEKI_govde", col, v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], M["ground"])
    top = box("SEKI_ust_ot", col, x0, x1, y0, y1, TOP - 0.05, TOP, M["grass"])
    rnd = random.Random(SEED + 3)
    for k in range(34):  # big round boulders on the front edge, as in the picture
        x = rnd.uniform(x0, x1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.35, 0.8),
                                              location=(x, y0 - rnd.uniform(0.6, 1.6), TOP - rnd.uniform(0.9, 1.5)))
        b = bpy.context.active_object
        for v in b.data.vertices:
            v.co *= rnd.uniform(0.82, 1.12)
        b.scale = (rnd.uniform(1.0, 1.5), rnd.uniform(0.7, 1.0), rnd.uniform(0.55, 0.8))
        b.rotation_euler.z = rnd.uniform(0, 6.28)
        for c in b.users_collection:
            c.objects.unlink(b)
        col.objects.link(b)
        b.name = f"SEKI_kaya_{k}"
        b.data.materials.append(M["stone"])
    # front steps up to the gate
    for s in range(3):
        box(f"SEKI_basamak_{s}", col, GATE_X - 1.0, GATE_X + 1.0, y0 - 2.6 + s * 0.85, y0 + 0.1, -0.6 + s * 0.55, -0.05 + s * 0.55, M["stone"])
    # low dry-stone garden wall with a plank gate
    h = 0.95
    box("DUVAR_on_bati", col, x0 + 0.2, GATE_X - 1.0, y0 + 0.1, y0 + 0.6, TOP, TOP + h, M["stone"])
    box("DUVAR_on_dogu", col, GATE_X + 1.0, x1 - 0.2, y0 + 0.1, y0 + 0.6, TOP, TOP + h, M["stone"])
    box("DUVAR_bati", col, x0 + 0.2, x0 + 0.7, y0 + 0.6, y1 - 1.0, TOP, TOP + h, M["stone"])
    box("DUVAR_dogu", col, x1 - 0.7, x1 - 0.2, y0 + 0.6, y1 - 1.0, TOP, TOP + h, M["stone"])
    gate = box("KAPI_bahce", col, 0.0, 1.9, -0.03, 0.03, 0.05, 1.15, M["wood"])
    gate.location = (GATE_X - 0.95, y0 + 0.33, TOP)
    gate.rotation_euler.z = math.radians(-35)  # left ajar
    # stone-paved walk from the gate to the porch steps
    obj("YOL_tas", col, [(GATE_X - 0.8, y0 + 0.6, TOP + 0.02), (GATE_X + 0.8, y0 + 0.6, TOP + 0.02), (GATE_X + 0.8, -5.0, TOP + 0.02), (GATE_X - 0.8, -5.0, TOP + 0.02)],
        [(0, 1, 2, 3)], M["road"])
    # red-tipped stakes and the red string of Hatun's boundary at the terrace corners
    stakes = [(x0 - 0.6, y0 - 0.9), (x1 + 0.6, y0 - 0.9), (x1 + 0.6, y1 + 0.6), (x0 - 0.6, y1 + 0.6),
              (-10.0, y0 - 2.8), (14.0, y0 - 2.8), (x1 + 2.8, 2.0), (x0 - 2.8, 2.0)]
    for k, (x, y) in enumerate(stakes):
        z = ground_height(x, y)
        cyl(f"KAZIK_{k}", col, x, y, z - 0.1, 1.2, 0.04, 0.035, n=6, material=M["wood"])
        cyl(f"KAZIK_{k}_bas", col, x, y, z + 0.95, 0.15, 0.045, 0.045, n=6, material=M["red"])


# The house group is built hollow, with its rooms, by ev.py.


def story(col):
    rnd = random.Random(SEED + 9)
    # D1: the car, nose down in the black lake at the road's end
    car = box("D1_araba", col, -2.1, 2.1, -0.9, 0.9, -0.7, 0.7, M["car"])
    car.location = (-96.0, -109.0, WATER_Z - 0.55)
    car.rotation_euler = (math.radians(-12), math.radians(4), math.radians(-128))
    cab = box("D1_araba_kabin", col, -1.0, 1.0, -0.8, 0.8, 0.7, 1.3, M["car"])
    cab.parent = car
    for k, s in enumerate((-0.6, 0.6)):  # the headlights, still on under water
        L = bpy.data.lights.new(f"D1_far_{k}", "SPOT")
        L.energy = 400
        L.color = (1.0, 0.93, 0.8)
        L.spot_size = math.radians(40)
        lo = bpy.data.objects.new(f"D1_far_{k}", L)
        lo.parent = car
        lo.location = (-2.15, s, 0.1)
        lo.rotation_euler = (0, math.radians(-90), 0)
        col.objects.link(lo)
    # D2: the dead of seven villages, standing among the trees with their backs turned
    dead = sub(col, "D2_olular")
    spots = [(-30, -66), (-12, -40), (-34, -30), (-8, -26), (-30, 6), (-6, 18), (-36, 34), (22, -20), (24, 14), (-48, -54)]
    for k, (x, y) in enumerate(spots):
        z = ground_height(x, y)
        cyl(f"D2_olu_{k}_govde", dead, x, y, z, 1.45, 0.2, 0.17, n=8, material=M["figure"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.12, location=(x, y, z + 1.6))
        hd = bpy.context.active_object
        for c in hd.users_collection:
            c.objects.unlink(hd)
        dead.objects.link(hd)
        hd.name = f"D2_olu_{k}_bas"
        hd.data.materials.append(M["figure"])
    # D2: the wishing tree by the road, hung with rags and ribbons
    x, y = -24.0, -33.0
    z = ground_height(x, y)
    cyl("D2_dilek_agaci", col, x, y, z, 7.0, 0.5, 0.15, material=M["bark"])
    for k in range(40):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.6, 2.4)
        hz = z + rnd.uniform(2.2, 5.5)
        m = M["red"] if k % 3 == 0 else M["cloth"]
        rag = obj(f"D2_caput_{k}", col, [(0, 0, 0), (0.08, 0, 0), (0.06, 0.01, -0.45), (0.0, 0.01, -0.4)], [(0, 1, 2, 3)], m)
        rag.location = (x + math.cos(a) * r, y + math.sin(a) * r, hz)
        rag.rotation_euler.z = a
        cyl(f"D2_dal_{k}", col, x, y, hz - r * 0.4, r * 0.4, 0.03, 0.01, n=4, material=M["bark"],
            tilt=(math.cos(a) * 2.5, math.sin(a) * 2.5))
    # D3: the chapel ruin and its graveyard
    cx, cy = CHAPEL
    cz = ground_height(cx, cy)
    ch = sub(col, "D3_sapel")
    wall_h = [(4.6, 3.2), (3.9, 2.2), (4.8, 4.8), (2.6, 4.1)]
    box("D3_sapel_bati", ch, cx - 3.2, cx - 2.6, cy - 4.5, cy + 4.5, cz, cz + 4.6, M["stone"])
    box("D3_sapel_dogu", ch, cx + 2.6, cx + 3.2, cy - 4.5, cy + 1.0, cz, cz + 3.1, M["stone"])
    box("D3_sapel_kuzey", ch, cx - 3.2, cx + 3.2, cy + 4.5, cy + 5.1, cz, cz + 5.8, M["stone"])
    box("D3_sapel_guney_b", ch, cx - 3.2, cx - 0.8, cy - 5.1, cy - 4.5, cz, cz + 4.2, M["stone"])
    box("D3_sapel_guney_d", ch, cx + 0.8, cx + 3.2, cy - 5.1, cy - 4.5, cz, cz + 2.4, M["stone"])
    box("D3_can_kulesi", ch, cx - 0.5, cx + 0.5, cy + 4.5, cy + 5.1, cz + 5.8, cz + 7.6, M["stone"])
    cyl("D3_can", ch, cx, cy + 4.8, cz + 6.2, 0.6, 0.32, 0.18, n=10, material=M["iron"])
    cr = box("D3_ters_hac_dik", ch, cx - 0.06, cx + 0.06, cy + 4.4, cy + 4.48, cz + 1.8, cz + 3.4, M["iron"])
    box("D3_ters_hac_yatay", ch, cx - 0.45, cx + 0.45, cy + 4.4, cy + 4.48, cz + 2.15, cz + 2.27, M["iron"])
    graves = sub(col, "D3_mezarlik")
    for k in range(26):
        gx = cx + rnd.uniform(-14, 10)
        gy = cy - rnd.uniform(7, 22)
        gz = ground_height(gx, gy)
        st = box(f"D3_tas_{k}", graves, -0.25, 0.25, -0.08, 0.08, 0, rnd.uniform(0.7, 1.3), M["stone"])
        st.location = (gx, gy, gz - 0.15)
        # they lean towards the house, as if walking to it
        to_house = math.atan2(0 - gy, 0 - gx)
        st.rotation_euler = (0, math.radians(rnd.uniform(8, 22)), to_house)
    # D4: the washing line of shrouds on the terrace
    ly = -17.0
    cyl("D4_ip_direk_b", col, 6.5, ly, TOP, 2.0, 0.05, n=6, material=M["wood"])
    cyl("D4_ip_direk_d", col, 15.5, ly, TOP, 2.0, 0.05, n=6, material=M["wood"])
    box("D4_ip", col, 6.5, 15.5, ly - 0.01, ly + 0.01, TOP + 1.95, TOP + 1.97, M["wood"])
    for k in range(5):
        x = 7.0 + k * 1.6
        sheet = obj(f"D4_kefen_{k}", col, [(x, ly, TOP + 1.95), (x + 1.2, ly, TOP + 1.95), (x + 1.25, ly + 0.15, TOP + 0.45),
                                          (x - 0.05, ly + 0.2, TOP + 0.4)], [(0, 1, 2, 3)], M["cloth"])
    # D5: the rocking chair on the porch, facing the gate
    chair = box("D5_sallanan_sandalye", col, -0.3, 0.3, -0.3, 0.3, 0, 0.45, M["wood"])
    chair.location = (-5.0, -9.0, TOP + 0.7)
    box("D5_sandalye_arkasi", col, -0.3, 0.3, 0.22, 0.3, 0.45, 1.1, M["wood"]).parent = chair


# --- Light and cameras ----------------------------------------------------------------------

def fog(w):
    """Ground mist through the forest: a thin world volume, so the trees fade into grey-blue."""
    nt = w.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    vol = next((n for n in nt.nodes if n.type == "PRINCIPLED_VOLUME"), None) or nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    vol.inputs["Density"].default_value = 0.012
    vol.inputs["Anisotropy"].default_value = 0.3
    nt.links.new(vol.outputs[0], out.inputs["Volume"])


def light_and_cameras(sc, col):
    w = sc.world or bpy.data.worlds.new("Kaba_gece")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.05, 0.065, 0.09, 1)
    bg.inputs["Strength"].default_value = 0.6
    # fog(w): a world volume turns this machine's EEVEE frame fully black (measured 2026-12-17);
    # the mist comes later as a bounded volume or in the site.
    moon = bpy.data.lights.new("AY", "SUN")
    moon.energy = 0.6
    moon.color = (0.7, 0.8, 1.0)
    mo = bpy.data.objects.new("AY", moon)
    mo.rotation_euler = (math.radians(55), 0, math.radians(200))
    col.objects.link(mo)
    candle = bpy.data.lights.new("YIKAMA_mum", "POINT")
    candle.energy = 60
    candle.color = (1.0, 0.55, 0.25)
    candle.shadow_soft_size = 0.05
    co = bpy.data.objects.new("YIKAMA_mum", candle)
    co.location = (21.0, -11.5, TOP + 1.3)
    col.objects.link(co)
    cams = {}
    for name, loc, target, lens in (
        ("KAM_yaklasma", (9.0, -36.0, ground_height(9, -36) + 1.62), (-1.0, 4.0, 10.0), 18),
        ("KAM_acilik", (-32.0, -58.0, ground_height(-32, -58) + 1.62), (4.0, -8.0, 4.0), 20),
        ("KAM_yol", (-84.0, -97.0, ground_height(-84, -97) + 1.62), (-64.0, -71.0, ground_height(-64, -71) + 1.9), 22),
        ("KAM_kapidan", (GATE_X, TERRACE[2] + 1.2, TOP + 1.62), (GATE_X - 1.0, 4.0, 7.0), 18),
        ("KAM_kus_bakisi", (60.0, -70.0, 55.0), (2.0, 2.0, 2.0), 26),
        ("KAM_gol_kiyisi", (-84.0, -113.0, ground_height(-84, -113) + 1.62), (-100.0, -111.0, WATER_Z + 0.3), 24),
        ("KAM_sapel", (CHAPEL.x - 1.0, CHAPEL.y - 23.5, ground_height(CHAPEL.x - 1, CHAPEL.y - 23.5) + 1.62),
         (CHAPEL.x, CHAPEL.y, ground_height(CHAPEL.x, CHAPEL.y) + 3.0), 24),
    ):
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        cam.clip_end = 1500  # the far ridge stands 470-830 m out
        ob = bpy.data.objects.new(name, cam)
        ob.location = loc
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(ob)
        cams[name] = ob
    sc.camera = cams["KAM_yaklasma"]
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        pass
    return cams


def build():
    sc = scene()
    random.seed(SEED)
    col = fresh_collection(sc, "KABA_DIS")
    materials()
    land(sub(col, "ARAZI"))
    road(col.children["ARAZI"])
    n = trees(sub(col, "AGACLAR"))
    terrace(sub(col, "SEKI"))
    story(sub(col, "HIKAYE_DIS"))
    light_and_cameras(sc, sub(col, "ISIK_KAMERA"))
    print("KABA_DIS kuruldu: agac", n, "nesne", len(col.all_objects))


if globals().get("KABA_TEK", True):
    build()
