"""Bölge 1, parça 2: the old car road up from the lake (docs/VARLIK-PLANI.md; user choice 2026-12-18).

Run after orman.py in the same namespace (kur.py does it). Two muddy wheel ruts with a crown between
them, half taken back by the forest; the village still carries its dead up it. The strip is real
geometry laid on the drawn soil, so the water finds its own shore in the ruts.
"""
import bpy, math, random
from mathutils import noise as mnoise
from mathutils import Matrix, Vector

GAUGE = 0.76     # half the distance between the two ruts: a car's track
SCAN_GAUGE = 0.66  # the same in the scanned pair of tracks, which is stretched to fit
SCAN, SCAN_V = 8.0, 0.715  # aerial_mud_1 is 8 m wide; the middle of its best pair of treaded tracks
BANK = 0.03      # the road lies in the forest floor, it is not built on it
HALF = 3.0       # the strip ends below the soil here
STEP, DU = 0.06, 0.04


def road_curve():
    """ROAD as a smooth line: evenly spaced (centre, direction, distance)."""
    p = [Vector(q) for q in ROAD]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    fine = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(200):
            t = i / 200
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(p[-2])
    out, s, nxt = [], 0.0, 0.0
    for a, b in zip(fine, fine[1:]):
        L = (b - a).length
        while nxt <= s + L:
            out.append((a.lerp(b, (nxt - s) / L), (b - a).normalized(), nxt))
            nxt += STEP
        s += L
    return out


def smooth(lo, hi, x):
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def rut_pools(length):
    """Where water stands: (side, start, end, how much deeper the rut is there)."""
    rnd = random.Random(f"{SEED}-yol-su")
    out = []
    for side in (-1, 1):
        s = rnd.uniform(1, 4)
        while s < length - 8:
            L = rnd.uniform(1.8, 6.5)
            out.append((side, s, s + L, rnd.uniform(0.02, 0.05)))
            s += L + rnd.uniform(1.5, 9.0)
    return out


POOLS = []


def rut_centre(side, s):
    """The ruts wander: no driver ever held the wheel still here."""
    return side * GAUGE + 0.16 * mnoise.noise(Vector((s * 0.11, 0.0, 7.0))) + 0.04 * mnoise.noise(Vector((s * 0.5, 3.0, 2.0)))


def rut_depth(side, s):
    d = 0.075 + 0.04 * mnoise.noise(Vector((s * 0.22, side * 5.0, 1.0)))
    for sd, a, b, deep in POOLS:
        if sd == side and a < s < b:
            d += deep * math.sin(math.pi * (s - a) / (b - a)) ** 0.6
    return d


def road_relief(s, u, ruts):
    """Height over the soil at s metres along, u metres across, and how much of it is rut bed."""
    h = BANK * (1 - smooth(1.5, 2.6, abs(u))) - 0.06 * smooth(2.2, HALF, abs(u))
    h += 0.045 * mnoise.noise(Vector((s * 0.5, u * 0.7, 6.0)))  # the broad, trodden crown and shoulders are never level
    bed = 0.0
    for k, (c, d) in enumerate(ruts):
        tyre = 0.17 + 0.09 * mnoise.noise(Vector((s * 0.4, k * 9.0, 8.0)))  # half a tyre, wider where wheels strayed
        # a flat bed pressed by the wheel; its low banks slump in here and there
        q = abs(u - c) + 0.07 * mnoise.noise(Vector((s * 1.9, u * 2.5, k * 5.0)))
        h -= d * (1 - smooth(tyre, tyre + 0.34, q))
        h += 0.03 * math.exp(-((q - tyre - 0.36) / 0.09) ** 2) * (0.5 + mnoise.noise(Vector((s * 0.8, u, 30.0))))  # mud squeezed up beside the wheel
        bed = max(bed, 1 - smooth(tyre - 0.02, tyre + 0.08, q))
    return h + 0.015 * mnoise.noise(Vector((s, u, 0.0)) * 2.3), bed


def scan_relief(folder, stem):
    """The scan's own height map, read as a grid: real tread marks and squeezed mud, not noise."""
    import numpy as np
    img = bpy.data.images.load(str(LIB / "materials" / folder / stem), check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    img.scale(1024, 1024)
    px = np.empty(1024 * 1024 * img.channels, dtype=np.float32)
    img.pixels.foreach_get(px)
    g = px.reshape(1024, 1024, img.channels)[:, :, 0].copy()
    bpy.data.images.remove(img)
    lo, hi = np.percentile(g, (2, 98))
    return np.clip((g - lo) / (hi - lo), 0, 1) - 0.5


def rut_water(side, curve, v, n):
    """The height of the water along one rut. The road climbs from the lake, so black water trickles down
    over the treads; where the rut dips it stands level, never deeper than a hand."""
    import numpy as np
    floor = np.array([min(v[j * n + i][2] for i in range(k - 2, k + 3)) for j, (_, _, s) in enumerate(curve)
                      for k in (round((rut_centre(side, s) + HALF) / DU),)])
    w = round(1.2 / STEP)
    mean = np.convolve(np.pad(floor, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), mode="valid")
    film = mean + np.array([0.014 + 0.03 * mnoise.noise(Vector((s * 0.35, side * 4.0, 11.0))) for _, _, s in curve])
    pond = np.minimum(np.maximum.accumulate(floor), np.maximum.accumulate(floor[::-1])[::-1])
    return np.maximum(film, np.minimum(pond, film + 0.07))


def road_material():
    """Leaf litter at the edges and on the crown, churned mud between, black and shining where it is wet."""
    m = bpy.data.materials.get("yol_camur") or bpy.data.materials.new("yol_camur")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    uv = nt.nodes.new("ShaderNodeUVMap")  # metres along and across the road, so the tracks follow its bends
    uv.uv_map = "yol"

    def layer(folder, size, shift=0.0):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1)
        mp.inputs["Location"].default_value = (0, shift, 0)
        nt.links.new(uv.outputs[0], mp.inputs[0])
        maps = {}
        for k in ("diff", "rough", "nor_gl"):
            tx = nt.nodes.new("ShaderNodeTexImage")
            f = max((LIB / "materials" / folder).glob(f"*_{k}_*k.*"), key=lambda q: int(q.stem.split("_")[-1][:-1]))
            tx.image = bpy.data.images.load(str(f), check_existing=True)
            if k != "diff":
                tx.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs[0], tx.inputs[0])
            maps[k] = tx.outputs[0]
        return maps

    def attr(name):
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = name
        return a.outputs["Fac"]

    def mix(fac, x, y):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(fac, mx.inputs["Factor"])
        for i, v in ((6, x), (7, y)):
            if isinstance(v, tuple):
                mx.inputs[i].default_value = v
            else:
                nt.links.new(v, mx.inputs[i])
        return mx

    litter, mud, track = layer("forest_leaves_04", 4.0), layer("brown_mud_03", 1.3), layer("aerial_mud_1", SCAN, SCAN_V)
    bare, wet, iz = attr("camur"), attr("islak"), attr("iz")

    def stack(k):
        return mix(iz, mix(bare, litter[k], mud[k]).outputs[2], track[k]).outputs[2]

    shade = mix(wet, (0.36, 0.32, 0.27, 1), (0.15, 0.132, 0.112, 1)).outputs[2]
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    pale = nt.nodes.new("ShaderNodeHueSaturation")  # moonlight carries no orange: wet winter litter, not autumn
    pale.inputs["Saturation"].default_value = 0.5
    nt.links.new(stack("diff"), pale.inputs["Color"])
    nt.links.new(pale.outputs[0], mul.inputs[1])
    nt.links.new(shade, mul.inputs[2])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(mix(wet, (0.85, 0.85, 0.85, 1), (0.56, 0.56, 0.56, 1)).outputs[2], bsdf.inputs["Roughness"])
    # the low moon turned whole wet banks into tin: only the soaked band by the water shines
    nt.links.new(mix(wet, (0.1, 0.1, 0.1, 1), (0.07, 0.07, 0.07, 1)).outputs[2], bsdf.inputs["Specular IOR Level"])
    m.surface_render_method = "DITHERED"
    nt.links.new(attr("kenar"), bsdf.inputs["Alpha"])  # the shoulder dissolves into the forest floor
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "yol"
    nm.inputs["Strength"].default_value = 0.3  # at eye level the scan's fine relief combs into streaks
    nt.links.new(stack("nor_gl"), nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def water_material():
    m = bpy.data.materials.get("yol_su") or bpy.data.materials.new("yol_su")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.005, 0.006, 0.005, 1)
    b.inputs["Roughness"].default_value = 0.10
    b.inputs["Specular IOR Level"].default_value = 0.09  # peat water: the pale fog must not turn it into paint
    deep = nt.nodes.new("ShaderNodeAttribute")
    deep.attribute_name = "derinlik"
    shore = nt.nodes.new("ShaderNodeMapRange")  # it thins out over the mud instead of ending in a cut edge
    shore.interpolation_type = "SMOOTHSTEP"
    shore.inputs["From Min"].default_value, shore.inputs["From Max"].default_value = -0.002, 0.02
    nt.links.new(deep.outputs["Fac"], shore.inputs["Value"])
    nt.links.new(shore.outputs[0], b.inputs["Alpha"])
    m.surface_render_method = "DITHERED"
    ns = nt.nodes.new("ShaderNodeTexNoise")  # it creeps downhill: a skin of small ripples
    ns.inputs["Scale"].default_value = 9.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], ns.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def sink_soil(curve):
    """The forest floor drops away under the road, so the ruts and their water can lie lower than it."""
    import bmesh
    ob = bpy.data.objects["ZEMIN_orman"]
    if not ob.data.get("yol_oyuk"):
        ham = bpy.data.meshes.get("ZEMIN_ham")
        if ham:
            bpy.data.meshes.remove(ham)
        ham = ob.data.copy()
        ham.name = "ZEMIN_ham"
        ham.use_fake_user = True
    me = bpy.data.meshes["ZEMIN_ham"].copy()
    line = [tuple(c) for c, _, _ in curve[::40]] + [tuple(curve[-1][0])]
    bm = bmesh.new()
    bm.from_mesh(me)
    lo, hi = (min(q[0] for q in line) - 6, min(q[1] for q in line) - 6), (max(q[0] for q in line) + 6, max(q[1] for q in line) + 6)

    def near(v, reach):
        return lo[0] < v.co.x < hi[0] and lo[1] < v.co.y < hi[1] and dist_line(Vector(v.co[:2]), line) < reach

    for reach in (5.0, 4.0, 3.2):
        vs = {v for v in bm.verts if near(v, reach)}
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if near(v, 1.7):
            v.co.z -= 0.6
    bm.to_mesh(me)
    bm.free()
    me["yol_oyuk"] = True
    old = ob.data
    ob.data = me
    if old.name != "ZEMIN_ham":
        bpy.data.meshes.remove(old)


def press_feet(ob, curve, levels, v, n):
    """The bearers' bare feet, a scanned human print pressed into the mud: two files, one beside each rut, all
    going up to the house. None comes back. They sink deep because of what they carry."""
    import bmesh
    import numpy as np
    foot = np.load(str(LIB / "models" / "human_track_hatala" / "iz.npy"))
    rows, cols = foot.shape
    rnd = random.Random(f"{SEED}-yol-ayak")
    end = next((s_ for c, _, s_ in curve if c.y > SECTORS["2_yol"][3]), curve[-1][2])
    prints = []
    for file_, (side, off) in enumerate(((-1, -0.43), (1, 0.43), (-1, 0.3), (1, -0.3))):
        s, left, size = rnd.uniform(0.5, 1.5), True, rnd.uniform(0.92, 1.04)
        while s < end:
            s += rnd.gauss(0.52, 0.04)  # short steps under a load
            left = not left
            if mnoise.noise(Vector((s * 0.12, file_ * 7.0, 51.0))) < -0.12:
                continue  # trodden out, or they walked in the grass
            u = rut_centre(side, s) + off + (0.07 if left else -0.07) + rnd.gauss(0, 0.025)
            j, i = min(len(curve) - 1, round(s / STEP)), round((u + HALF) / DU)
            if v[j * n + i][2] < levels[side][j] + 0.004:
                continue  # under water
            c, d, _ = curve[j]
            q = c + Vector((-d.y, d.x)) * u
            yaw = math.atan2(d.y, d.x) + (0.12 if left else -0.12) + rnd.gauss(0, 0.07)
            prints.append((q.x, q.y, yaw, left, size, rnd.uniform(1.6, 2.6), file_ > 1))
    from mathutils.kdtree import KDTree
    tree = KDTree(max(1, len(prints)))
    for k, q in enumerate(prints):
        tree.insert((q[0], q[1], 0), k)
    tree.balance()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    soft = [w for w in bm.verts if tree.find((w.co.x, w.co.y, 0))[2] < 0.17]
    for _ in range(5):  # a sole presses the clods flat before it sinks
        bmesh.ops.smooth_vert(bm, verts=soft, factor=0.5, use_axis_x=False, use_axis_y=False, use_axis_z=True)
    for reach, cuts in ((0.24, 2), (0.19, 2)):  # down to about 6 mm, only under the feet
        near = {w for w in bm.verts if tree.find((w.co.x, w.co.y, 0))[2] < reach}
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.verts[0] in near and e.verts[1] in near], cuts=cuts, use_grid_fill=True)
    wet = bm.verts.layers.float["islak"]
    for w in bm.verts:
        for _, k, _ in tree.find_range((w.co.x, w.co.y, 0), 0.2):
            x, y, yaw, left, size, deep, _ = prints[k]
            dx, dy = w.co.x - x, w.co.y - y
            a = (dx * math.cos(yaw) + dy * math.sin(yaw)) / size * 1000 + cols / 2
            b = (-dx * math.sin(yaw) + dy * math.cos(yaw)) / size * 1000 * (1 if left else -1) + rows / 2
            if 0 <= a < cols - 1 and 0 <= b < rows - 1:
                i, j = int(a), int(b)
                fa, fb = a - i, b - j
                z = float((foot[j, i] * (1 - fa) + foot[j, i + 1] * fa) * (1 - fb) + (foot[j + 1, i] * (1 - fa) + foot[j + 1, i + 1] * fa) * fb)
                w.co.z += z * deep
                w[wet] = max(w[wet], min(1.0, -z / 0.009))  # water has seeped into the sole
    bm.to_mesh(ob.data)
    bm.free()
    return prints


def lantern_view(curve, steps, col):
    """D2: the visitor lights the lantern and only then sees whose feet went up before. The camera stands over
    the thickest huddle of prints; the lantern is held low beyond them, so its light rakes back across them."""
    def crowd(q):
        return sum((q[0] - r[0]) ** 2 + (q[1] - r[1]) ** 2 < 0.8 for r in steps)

    x, y = max((q for q in steps if q[-1] and q[1] < curve[round(45 / STEP)][0].y), key=crowd)[:2]
    d = min(curve, key=lambda c: (c[0].x - x) ** 2 + (c[0].y - y) ** 2)[1]
    side = Vector((-d.y, d.x))
    z = soil(x, y)
    at = Vector((x, y)) - d * 1.0
    cam = bpy.data.objects.get("KAM_yol_fener")
    if cam is None:
        cam = bpy.data.objects.new("KAM_yol_fener", bpy.data.cameras.new("KAM_yol_fener"))
        col.objects.link(cam)
    cam.data.lens = 26
    cam.location = (at.x, at.y, soil(at.x, at.y) + 1.35)
    cam.rotation_euler = (Vector((x + d.x * 0.2, y + d.y * 0.2, z)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    lamp = bpy.data.objects.get("FENER_ziyaretci")
    if lamp is None:
        lamp = bpy.data.objects.new("FENER_ziyaretci", bpy.data.lights.new("FENER_ziyaretci", "POINT"))
        col.objects.link(lamp)
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 30.0, (1.0, 0.56, 0.24), 0.03
    q = at - side * 0.58 + d * 1.85  # held out low, beyond the prints: their wet rims and toes shine back
    lamp.location = (q.x, q.y, z + 0.38)
    lamp.hide_render = True  # lit only in this view


def road_mist(curve, col):
    """A hand-high breath of fog lying in the ruts: the wide banks of ground_fog never come down this low."""
    pts, quads = [], []
    for c, d, _ in curve[::16]:
        z = soil(c.x, c.y)
        for u, h in ((-1.5, -0.15), (1.5, -0.15), (1.2, 0.3), (-1.2, 0.3)):
            q = c + Vector((-d.y, d.x)) * u
            pts.append((q.x, q.y, z + h))
    m_ = len(pts) // 4
    for j in range(m_ - 1):
        for i in range(4):
            a, b = j * 4 + i, j * 4 + (i + 1) % 4
            quads.append((a, b, b + 4, a + 4))
    quads += [(3, 2, 1, 0), tuple(range(m_ * 4 - 4, m_ * 4))]
    m = bpy.data.materials.get("yol_sis") or bpy.data.materials.new("yol_sis")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.8
    ns.inputs["Detail"].default_value = 4.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], ns.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange")
    r.interpolation_type = "SMOOTHSTEP"
    for k, x in (("From Min", 0.45), ("From Max", 0.7), ("To Min", 0.0), ("To Max", 0.07)):
        r.inputs[k].default_value = x
    nt.links.new(ns.outputs["Fac"], r.inputs["Value"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    nt.links.new(r.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    ob = obj("YOL_sis", col, pts, quads, m)
    ob.display_type = "WIRE"


def build_road():
    parent = bpy.data.collections["KABA_DIS"]
    col = bpy.data.collections.get("YOL_gercek") or sub(parent, "YOL_gercek")
    for o in list(col.objects):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o)
        if me and not me.users:
            bpy.data.meshes.remove(me)  # two million faces each: left behind they slowed every later build
    old = bpy.data.objects.get("YOL_eski_koy")
    if old:
        bpy.data.objects.remove(old)
    curve = road_curve()
    POOLS[:] = rut_pools(curve[-1][2])
    sink_soil(curve)
    across = [(-HALF + DU * i) for i in range(round(2 * HALF / DU) + 1)]
    scan = scan_relief("aerial_mud_1", "aerial_mud_1_disp_8k.png")
    clod = scan_relief("brown_mud_03", "brown_mud_03_disp_4k.png")
    v, f, bare, iz, uvs, fade = [], [], [], [], [], []
    for c, d, s in curve:
        side = Vector((-d.y, d.x))
        ruts = [(rut_centre(k, s), rut_depth(k, s)) for k in (-1, 1)]
        for u in across:
            q = c + side * u
            h, bed = road_relief(s, u, ruts)
            across_scan = u - (ruts[0][0] + ruts[1][0]) / 2  # the scanned pair wanders with the ruts
            # the treads survive only in the bed, and there only in stretches the water has not washed out
            track = bed * smooth(-0.25, 0.15, mnoise.noise(Vector((s * 0.4, u, 15.0))))
            h += 0.05 * track * float(scan[int((across_scan * SCAN_GAUGE / GAUGE / SCAN + SCAN_V) * 1024) % 1024, int(s / SCAN * 1024) % 1024])
            lump = (1 - track) * (1 - smooth(1.3, 2.2, abs(u)))
            h += 0.03 * lump * float(clod[int(across_scan / 1.3 * 1024) % 1024, int(s / 1.3 * 1024) % 1024])
            v.append((q.x, q.y, soil(q.x, q.y) + h))
            iz.append(track)
            uvs.append((s, across_scan * SCAN_GAUGE / GAUGE))
            fade.append(1 - smooth(1.9, 2.8, abs(u) + 0.5 * mnoise.noise(Vector((s * 0.8, u * 0.8, 21.0)))))
            # smooth mud a hand or two either side of each wheel, torn along a noise; litter on the crown and shoulders
            torn = 0.4 * mnoise.noise(Vector((s * 0.9, u * 1.2, 9.0))) + 0.15 * mnoise.noise(Vector((s * 4.0, u * 4.0, 9.0)))
            bare.append(1 - smooth(0.62, 0.95, min(abs(u - c_) for c_, _ in ruts) + torn))
    n = len(across)
    for j in range(len(curve) - 1):
        for i in range(n - 1):
            a = j * n + i
            f.append((a, a + 1, a + n + 1, a + n))
    levels = {side: rut_water(side, curve, v, n) for side in (-1, 1)}
    wet = []
    for j, (_, _, s) in enumerate(curve):
        for i, u in enumerate(across):
            side = 1 if u > 0 else -1
            over = v[j * n + i][2] - float(levels[side][j])
            near = 1 - smooth(0.35, 0.6, abs(u - rut_centre(side, s)))
            wet.append(near * (1 - smooth(0.01, 0.13, over)))  # soaked a few centimetres above the water
    ob = obj("YOL_eski_araba_yolu", col, v, f, road_material())
    ob.data.attributes.new("camur", "FLOAT", "POINT").data.foreach_set("value", bare)
    ob.data.attributes.new("islak", "FLOAT", "POINT").data.foreach_set("value", wet)
    ob.data.attributes.new("kenar", "FLOAT", "POINT").data.foreach_set("value", fade)
    ob.data.attributes.new("iz", "FLOAT", "POINT").data.foreach_set("value", iz)
    layer = ob.data.uv_layers.new(name="yol")
    layer.data.foreach_set("uv", [c for lp in ob.data.loops for c in uvs[lp.vertex_index]])
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if ob.data.polygons[0].normal.z < 0:
        ob.data.flip_normals()
    steps = press_feet(ob, curve, levels, v, n)
    made = 0
    water = water_material()
    for side in (-1, 1):
        level = levels[side]
        pts, quads, deep = [], [], []
        w_ = 18  # cells across, as fine as the road under it, so the depth can fade the shore
        for j in range(0, len(curve), 2):
            c, d, s = curve[j]
            k0 = round((rut_centre(side, s) + HALF) / DU) - w_ // 2
            for i in range(k0, k0 + w_ + 1):
                q = c + Vector((-d.y, d.x)) * across[i]
                pts.append((q.x, q.y, float(level[j])))
                deep.append(float(level[j]) - v[j * n + i][2])
        for j in range(len(pts) // (w_ + 1) - 1):
            for i in range(w_):
                a = j * (w_ + 1) + i
                quads.append((a, a + 1, a + w_ + 2, a + w_ + 1))
        w = obj(f"YOL_su_{'sol' if side > 0 else 'sag'}", col, pts, quads, water)
        w.data.polygons.foreach_set("use_smooth", [True] * len(quads))
        w.data.attributes.new("derinlik", "FLOAT", "POINT").data.foreach_set("value", deep)
        if w.data.polygons[0].normal.z < 0:
            w.data.flip_normals()
        made += 1
    road_mist(curve, col)
    lantern_view(curve, steps, col)
    plants = road_plants(curve, v, n, steps)
    plants += trunk_feet(curve)
    print("YOL kuruldu:", round(curve[-1][2]), "m,", len(f), "yuz,", made, "su,", plants, "bitki,", len(steps), "ayak izi")


def blend_objects(name):
    """A small Poly Haven model that comes as a .blend, appended once into the hidden library."""
    lib = bpy.data.collections.get("ORMAN_kutuphane") or bpy.data.collections.new("ORMAN_kutuphane")
    lib.use_fake_user = True
    have = [o for o in lib.objects if o.get("ph") == name]
    if have:
        return have
    with bpy.data.libraries.load(str(next((LIB / "models" / name).glob("*.blend"))), link=False) as (src, dst):
        dst.objects = list(src.objects)
    out = []
    for o in [o for o in dst.objects if o]:
        if o.type != "MESH" or "LOD1" in o.name or "LOD2" in o.name or "LOD3" in o.name:
            bpy.data.objects.remove(o)
            continue
        o.parent = None
        o["ph"] = name
        lib.objects.link(o)
        out.append(o)
    return out


def sod(name, pieces, count, radius, size, seed):
    """The scans are single sprouts; a turf is a few hundred of them, dense in the middle and ragged outside."""
    import bmesh
    lib = bpy.data.collections["ORMAN_kutuphane"]
    old = lib.objects.get(name)
    if old:
        me = old.data
        bpy.data.objects.remove(old)
        if not me.users:
            bpy.data.meshes.remove(me)
    rnd = random.Random(seed)
    stretch, turn = rnd.uniform(0.6, 0.95), rnd.uniform(0, 3.14)
    bm = bmesh.new()
    for _ in range(count):
        src = rnd.choice(pieces)
        a, r = rnd.uniform(0, 6.283), radius * min(1.4, abs(rnd.gauss(0, 0.5)))
        x, y = math.cos(a) * r, math.sin(a) * r * stretch
        k = rnd.uniform(*size) * (1.15 - 0.5 * min(1.0, r / radius))
        tmp = src.data.copy()
        tmp.transform(Matrix.Translation((x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), 0))
                      @ Matrix.Rotation(rnd.uniform(0, 6.283), 4, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.25), 4, "X") @ Matrix.Scale(k, 4))
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in pieces[0].data.materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    lib.objects.link(ob)
    return ob


def trunk_feet(curve):
    """Where a trunk meets the ground: its roots breaking out of the soil, moss and bark in the crook, dead grass,
    fern and bramble round it. Without them the trunks stood in the floor like posts (inspection 2026-12-18)."""
    col = bpy.data.collections["YOL_otlar"]
    roots = gltf_objects("pine_roots")
    brush = [o for k in ("shrub_01", "shrub_02", "shrub_03", "shrub_04", "fern_02") for o in gltf_objects(k)]
    wither(brush)
    dull(brush)
    lib = bpy.data.collections["ORMAN_kutuphane"].objects
    straw = [o for o in lib if o.get("kuru_ot") == "obek"]
    moss = [o for o in lib if o.name.startswith("yosun_")] or blend_objects("moss_01")
    bark = blend_objects("bark_debris_01")
    made = 0

    def put(src, x, y, size, sink, turn):
        nonlocal made
        ob = bpy.data.objects.new(f"dip_{made:04d}", src.data)
        ob.location = (x, y, soil(x, y) - sink)
        ob.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, turn)
        ob.scale = (size, size, size)
        ob.display_type = "BOUNDS"
        col.objects.link(ob)
        made += 1

    for t in bpy.data.collections["ORMAN"].objects:
        if t.get("bolge") != "2_yol":
            continue
        p = Vector(t.location[:2])
        off = min((c - p).length for c, _, _ in curve[::6])
        if off > 24:
            continue
        rnd = random.Random(f"{SEED}-dip-{t.name}")
        for k in range(2):
            a = rnd.uniform(0, 6.283)
            put(rnd.choice(roots), p.x + 0.12 * math.cos(a), p.y + 0.12 * math.sin(a), rnd.uniform(0.7, 1.15), 0.06, a)
        for src, n, near, far, lo, hi in ((moss, 4, 0.2, 0.6, 0.8, 1.5), (bark, 3, 0.3, 1.1, 0.8, 1.4), (straw, 9, 0.35, 1.7, 0.3, 0.75),
                                          (brush, 3 if off < 12 else 2, 0.7, 2.2, 0.6, 1.1)):
            for _ in range(n):
                a, r = rnd.uniform(0, 6.283), rnd.uniform(near, far)
                x, y = p.x + r * math.cos(a), p.y + r * math.sin(a)
                if min((c - Vector((x, y))).length for c, _, _ in curve[::6]) > 1.5:
                    put(rnd.choice(src), x, y, rnd.uniform(lo, hi), 0.03, rnd.uniform(0, 6.283))
    return made


def road_plants(curve, v, n, steps):
    """The forest taking the road back: short matted grass and moss on the crown, long dead grass, nettles
    and fallen twigs leaning in from the sides. Nothing grows where the wheels and the water run."""
    col = bpy.data.collections.get("YOL_otlar") or sub(bpy.data.collections["KABA_DIS"], "YOL_otlar")
    col.hide_viewport = True  # the live view froze on them; renders draw them
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    lib = bpy.data.collections["ORMAN_kutuphane"].objects
    straw = [o for o in lib if o.get("kuru_ot") == "obek"]
    mats = [o for o in lib if o.get("kuru_ot") == "hasir"]
    if not straw:
        pr = dry_grass_protos()
        straw, mats = pr["obek"], pr["hasir"]
    kind = {k: gltf_objects(k) for k in ("grass_bermuda_01", "dandelion_01", "nettle_plant", "fern_02", "grass_medium_02")}
    kind.update({k: blend_objects(k) for k in ("moss_01", "dry_branches_medium_01", "bark_debris_01")})
    wither([o for k in ("grass_bermuda_01", "moss_01", "dandelion_01", "nettle_plant", "fern_02", "grass_medium_02") for o in kind[k]])
    dull([o for k, v_ in kind.items() for o in v_])
    for m in {m for k in ("grass_bermuda_01", "moss_01") for o in kind[k] for m in o.data.materials if m}:
        for hsv in [nd for nd in m.node_tree.nodes if nd.type == "HUE_SAT"]:  # frost-bitten turf: in shadow the green went black
            hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.4, 1.9
    twigs = fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd") + kind["dry_branches_medium_01"]
    grass = [o for o in kind["grass_bermuda_01"] if "single" not in o.name]
    moss = [o for o in kind["moss_01"] if len(o.data.polygons) < 100]
    kind["grass_bermuda_01"] = [sod(f"cim_{k}", grass, 170, 0.24, (0.7, 1.3), f"cim{k}") for k in range(6)]
    kind["moss_01"] = [sod(f"yosun_{k}", moss, 900, 0.17, (0.9, 1.6), f"yosun{k}") for k in range(4)]
    rnd = random.Random(f"{SEED}-yol-ot")
    made = 0
    from mathutils.kdtree import KDTree
    trodden = KDTree(max(1, len(steps)))
    for k, q in enumerate(steps):
        trodden.insert((q[0], q[1], 0), k)
    trodden.balance()

    def put(src, s, u, size, sink=0.02, lean=0.0):
        nonlocal made
        j, i = min(len(curve) - 1, round(s / STEP)), round((u + HALF) / DU)
        c, d, _ = curve[j]
        q = c + Vector((-d.y, d.x)) * u
        if steps and trodden.find((q.x, q.y, 0))[2] < 0.2 + 0.3 * min(size, 1.5):
            return  # bare feet keep this strip open
        z = v[j * n + i][2] if 0 <= i < n and abs(u) < 2.4 else soil(q.x, q.y)
        ob = bpy.data.objects.new(f"yolot_{made:05d}", src.data)
        ob.location = (q.x, q.y, z - sink)
        # lean: the long grass bows in over the road
        ax = Vector((d.x, d.y, 0)) * (1 if u > 0 else -1)
        ob.rotation_euler = (Matrix.Rotation(-lean, 3, ax) @ Matrix.Rotation(rnd.uniform(0, 6.283), 3, "Z") @ src.rotation_euler.to_matrix()).to_euler()
        ob.scale = (size, size, size * rnd.uniform(0.8, 1.2))
        ob.display_type = "BOUNDS"  # thousands of clumps stall the live viewport (2026-12-18); renders still draw them
        col.objects.link(ob)
        made += 1

    # only this sector; the stretch behind the house is dressed with its own piece
    length = next((s_ for c, _, s_ in curve if c.y > SECTORS["2_yol"][3]), curve[-1][2])
    s = 0.5
    while s < length - 0.5:
        ruts = [rut_centre(k, s) for k in (-1, 1)]
        thick = 0.75 + 0.9 * mnoise.noise(Vector((s * 0.16, 0.0, 41.0)))  # bare here, choked there
        for _ in range(5):
            u = rnd.gauss(sum(ruts) / 2, 0.22)
            if min(abs(u - r) for r in ruts) < 0.42 or rnd.random() > thick:
                continue
            roll = rnd.random()
            if roll < 0.3:
                put(rnd.choice(kind["grass_bermuda_01"]), s, u, rnd.uniform(0.6, 1.1))
            elif roll < 0.56:
                put(rnd.choice(mats), s, u, rnd.uniform(0.3, 0.5), sink=0.0)
            elif roll < 0.66:
                put(rnd.choice(kind["moss_01"]), s, u, rnd.uniform(0.6, 1.2))
            elif roll < 0.90:
                put(rnd.choice(straw), s, u, rnd.uniform(0.25, 0.5))
            else:
                put(rnd.choice(kind["dandelion_01"]), s, u, rnd.uniform(0.7, 1.2))
        for side in (-1, 1):
            edge = abs(ruts[0 if side < 0 else 1]) + 0.62
            for _ in range(5):
                off = abs(rnd.gauss(0, 0.75))
                u = side * (edge + off)
                roll = rnd.random()
                if roll < 0.34:
                    put(rnd.choice(straw), s, u, rnd.uniform(0.4, 0.7) + 0.7 * min(off, 1.2), lean=rnd.uniform(0.0, 0.4))
                elif roll < 0.58:
                    put(rnd.choice(mats), s, u, rnd.uniform(0.7, 1.2), sink=0.0)
                elif roll < 0.74:
                    put(rnd.choice(kind["grass_bermuda_01"]), s, u, rnd.uniform(0.8, 1.6))
                elif roll < 0.86:
                    put(rnd.choice(kind["grass_medium_02"]), s, u, rnd.uniform(0.9, 1.6))
                elif roll < 0.92 and off > 0.5:
                    put(rnd.choice(kind["nettle_plant"] + kind["fern_02"]), s, u, rnd.uniform(0.8, 1.6), lean=rnd.uniform(0, 0.3))
                elif roll > 0.96:
                    put(rnd.choice(twigs + kind["bark_debris_01"]), s, u, rnd.uniform(0.6, 1.0), sink=0.01)
        s += rnd.uniform(0.16, 0.3)
    return made
