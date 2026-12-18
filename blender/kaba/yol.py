"""Bölge 1, parça 2: the old car road up from the lake (docs/VARLIK-PLANI.md; user choice 2026-12-18).

Run after orman.py in the same namespace (kur.py does it). Two muddy wheel ruts with a crown between
them, half taken back by the forest; the village still carries its dead up it. The strip is real
geometry laid on the drawn soil, so the water finds its own shore in the ruts.
"""
import bpy, math, random
from mathutils import noise as mnoise
from mathutils import Vector

GAUGE = 0.66     # half the distance between the two ruts: that of the scanned pair of tracks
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

    shade = mix(wet, (0.2, 0.18, 0.15, 1), (0.07, 0.06, 0.05, 1)).outputs[2]
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(stack("diff"), mul.inputs[1])
    nt.links.new(shade, mul.inputs[2])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(mix(wet, (0.85, 0.85, 0.85, 1), (0.36, 0.36, 0.36, 1)).outputs[2], bsdf.inputs["Roughness"])
    # the low moon turned whole wet banks into tin: only the soaked band by the water shines
    nt.links.new(mix(wet, (0.1, 0.1, 0.1, 1), (0.1, 0.1, 0.1, 1)).outputs[2], bsdf.inputs["Specular IOR Level"])
    m.surface_render_method = "DITHERED"
    nt.links.new(attr("kenar"), bsdf.inputs["Alpha"])  # the shoulder dissolves into the forest floor
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "yol"
    nm.inputs["Strength"].default_value = 0.6  # rain has washed the fine relief soft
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
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Specular IOR Level"].default_value = 0.5
    ns = nt.nodes.new("ShaderNodeTexNoise")  # it creeps downhill: a skin of small ripples
    ns.inputs["Scale"].default_value = 9.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], ns.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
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


def build_road():
    parent = bpy.data.collections["KABA_DIS"]
    col = bpy.data.collections.get("YOL_gercek") or sub(parent, "YOL_gercek")
    for o in list(col.objects):
        bpy.data.objects.remove(o)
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
            h += 0.05 * track * float(scan[int((across_scan / SCAN + SCAN_V) * 1024) % 1024, int(s / SCAN * 1024) % 1024])
            lump = (1 - track) * (1 - smooth(1.3, 2.2, abs(u)))
            h += 0.03 * lump * float(clod[int(across_scan / 1.3 * 1024) % 1024, int(s / 1.3 * 1024) % 1024])
            v.append((q.x, q.y, soil(q.x, q.y) + h))
            iz.append(track)
            uvs.append((s, across_scan))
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
    made = 0
    water = water_material()
    for side in (-1, 1):
        level = levels[side]
        pts, quads = [], []
        for (c, d, s), z in zip(curve[::4], level[::4]):
            u = rut_centre(side, s)
            for e in (-0.36, 0.36):  # the rut's own banks and treads cut its shore
                q = c + Vector((-d.y, d.x)) * (u + e)
                pts.append((q.x, q.y, float(z)))
        for i in range(len(pts) // 2 - 1):
            quads.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        w = obj(f"YOL_su_{'sol' if side > 0 else 'sag'}", col, pts, quads, water)
        w.data.polygons.foreach_set("use_smooth", [True] * len(quads))
        if w.data.polygons[0].normal.z < 0:
            w.data.flip_normals()
        made += 1
    print("YOL kuruldu:", round(curve[-1][2]), "m,", len(f), "yuz,", made, "su")
