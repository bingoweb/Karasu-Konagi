"""Bölge 1, orman: the rough forest of dis.py dressed with real CC0 scans (docs/VARLIK-PLANI.md).

Run after dis.py in the same namespace (kur.py does it). The real assets live in the library
<main checkout>/kaynak (git-ignored); their meshes are kept with a fake user, so a rebuild
does not load the 1.2 GB tree files again.

Built piece by piece at full detail (user, 2026-12-18): the forest is split into sectors
(SECTORS), built one at a time; a sector not yet built keeps the rough cones of dis.py.
- Trees: Poly Haven pine_tree_01 and fir_tree_01 (three variants each) at LOD0, the scan's full
  detail; dead trees are the Megascans scans dead_tree_qletl and dead_tree_rlthg (Fab licence,
  baked into the scene only).
- Undergrowth near the paths: ferns, shrubs, nettles, grass, saplings, stumps, roots, rocks.
- Ground: forest floor, needles and mud as real PBR maps; the road gets muddy tracks.
- Sky: kloppenheim_07_puresky, overcast, the moon behind cloud (user choice 2026-12-18).
"""
import bpy, math, random
from pathlib import Path
from mathutils import noise as mnoise
from mathutils import Matrix, Vector

LIB = Path(globals().get("KAYNAK_KOK") or r"C:\Users\tayla\Repos\Karasu-Konagi\kaynak")
# sectors in the order the visitor walks them; boxes (x0, x1, y0, y1) in metres
SECTORS = {
    "1_acilik": (-45.0, 40.0, -62.0, -2.0),     # the clearing before the house: the first sight
    "2_yol": (-112.0, -30.0, -125.0, -8.0),     # the old village road up from the lake
    "3_ev_cevresi": (-60.0, 60.0, -2.0, 75.0),  # the sides and back of the house
    "4_sapel": (40.0, 90.0, 20.0, 85.0),        # the path to the chapel and the graves
    "5_gol": (-200.0, -80.0, -200.0, -80.0),    # the lake shore
}
HOUSE = Vector((2.0, 6.0))


def lib_meshes(family, lod):
    """The three variants of a Poly Haven tree at one LOD, appended once and kept."""
    names = [f"{family}_{v}_{lod}" for v in "abc"]
    if not all(n in bpy.data.meshes for n in names):
        with bpy.data.libraries.load(str(LIB / "models" / family / f"{family}_2k.blend"), link=False) as (src, dst):
            want = [n for n in src.objects if n in names]
            dst.objects = list(want)
        for n, o in zip(want, dst.objects):
            old = bpy.data.meshes.get(n)
            if old is not None and old is not o.data:
                bpy.data.meshes.remove(old)
            o.data.name = n
            o.data.use_fake_user = True
            bpy.data.objects.remove(o)
    out = []
    for n in names:
        me = bpy.data.meshes[n]
        me.use_fake_user = True
        out.append(me)
    return out


def gltf_objects(name):
    """A small Poly Haven glTF model, imported once into a hidden library collection."""
    lib = bpy.data.collections.get("ORMAN_kutuphane") or bpy.data.collections.new("ORMAN_kutuphane")
    lib.use_fake_user = True
    have = [o for o in lib.objects if o.get("ph") == name]
    if have:
        return have
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LIB / "models" / name / f"{name}_2k.gltf"))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in bpy.data.objects:
        if o not in before:
            for c in list(o.users_collection):
                c.objects.unlink(o)
    for o in new:
        o.parent = None
        o["ph"] = name
        lib.objects.link(o)
    return new


def pbr(name, folder, size_m, tint=1.0):
    """Real maps on world XY (ground) at the scan's real size."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    d = LIB / "materials" / folder
    files = {k: next(iter(sorted(d.glob(f"*_{k}_2k.*"))), None) for k in ("diff", "nor_gl", "rough")}
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs["Scale"].default_value = 1.0 / size_m
    nt.links.new(geo.outputs["Position"], sc.inputs[0])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])

    def tex(path, non_color):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(path), check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(sc.outputs[0], t.inputs[0])
        return t

    c = tex(files["diff"], False)
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = (tint, tint, tint, 1)
    nt.links.new(c.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(tex(files["rough"], True).outputs[0], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(files["nor_gl"], True).outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    return m


GATE_PATH = [(-43.0, TERRACE[2] - 3.4), (GATE_X, TERRACE[2] - 3.4), (GATE_X, TERRACE[2])]
# a trodden line through the long grass: someone still cuts the corner from the road to the gate
TRAIL = [(-56.0, -58.0), (-44.0, -59.5), (-32.0, -57.0), (-22.0, -48.5), (-15.0, -42.0), (-5.0, -34.5), (GATE_X, TERRACE[2] - 3.4)]


def dist_line(p, line):
    best = 1e9
    pts = [Vector(r) for r in line]
    for a, b in zip(pts, pts[1:]):
        ab = b - a
        s = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        best = min(best, (a + ab * s - p).length)
    return best


def dist_to_paths(p):
    """How far the visitor ever stands from p: decides what keeps its full scan."""
    return min((p - HOUSE).length, (p - CHAPEL).length, *(dist_line(p, w) for w in (ROAD, GATE_PATH, TRAIL)))


def on_path(p, slack=0.0):
    return dist_line(p, ROAD) < 1.9 + slack or dist_line(p, GATE_PATH) < 1.1 + slack or dist_line(p, TRAIL) < 0.45 + slack


def fab_model(folder, stem):
    """A Megascans FBX scan with its 4K maps, imported once into the hidden library."""
    lib = bpy.data.collections.get("ORMAN_kutuphane") or bpy.data.collections.new("ORMAN_kutuphane")
    lib.use_fake_user = True
    have = [o for o in lib.objects if o.get("fab") == folder]
    if have:
        return have
    d = LIB / "models" / folder
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(d / f"{stem}_High.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    m = bpy.data.materials.new(f"fab_{folder}")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(kind, non_color):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(d / f"{stem}_High_4K_{kind}.jpg"), check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = "Non-Color"
        return t

    dim = nt.nodes.new("ShaderNodeMixRGB")  # bleached scans read as birch under the moon: darken
    dim.blend_type = "MULTIPLY"
    dim.inputs[0].default_value = 1.0
    dim.inputs[2].default_value = (0.4, 0.38, 0.36, 1)
    nt.links.new(tex("BaseColor", False).outputs[0], dim.inputs[1])
    nt.links.new(dim.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(tex("Roughness", True).outputs[0], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("Normal", True).outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    out = []
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        if o.type != "MESH":
            bpy.data.objects.remove(o)
            continue
        o.parent = None
        # FBX scans come in centimetres and Y-up: bake that into the mesh, so shared data is in metres, Z-up
        mw = o.matrix_world.copy()
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
        o.data.materials.clear()
        o.data.materials.append(m)
        o["fab"] = folder
        lib.objects.link(o)
        out.append(o)
    return out


def in_box(p, box):
    return box[0] <= p.x <= box[1] and box[2] <= p.y <= box[3]


SOIL = {}


def soil(x, y):
    """The height of the ground that is really drawn. ground_height() is the smooth formula; the mesh
    between its points cuts corners by a hand's breadth, enough to leave a puddle hanging in the air."""
    if "bvh" not in SOIL:
        from mathutils.bvhtree import BVHTree
        ob = bpy.data.objects["ZEMIN_orman"]
        mw = ob.matrix_world
        me = bpy.data.meshes["ZEMIN_ham"] if ob.data.get("yol_oyuk") else ob.data  # yol.py sinks the soil under the road
        SOIL["bvh"] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons])
    hit = SOIL["bvh"].ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else ground_height(x, y)


def sector_trees(name, box):
    """Every tree of dis.py inside the sector becomes a real scan at full detail."""
    pine = lib_meshes("pine_tree_01", "LOD0")
    fir = lib_meshes("fir_tree_01", "LOD0")
    dead = [o.data for o in fab_model("dead_tree_qletl", "Dead_Tree_qlEtl") + fab_model("dead_tree_rlthg", "Dead_Tree_rlthg")]
    rnd = random.Random(f"{SEED}-{name}")
    counts = {"cam": 0, "kokner": 0, "kuru": 0}
    for ob in bpy.data.collections["ORMAN"].objects:
        p = Vector(ob.location[:2])
        if not in_box(p, box) or ob.get("bolge"):
            continue
        ob["bolge"] = name
        if ob.data.name.startswith("PROTO_olu"):
            ob.data = rnd.choice(dead)
            s = rnd.uniform(1.4, 2.0)  # the scans stand 6 to 9 m
            counts["kuru"] += 1
        else:
            fam, key = (pine, "cam") if rnd.random() < 0.5 else (fir, "kokner")
            ob.data = rnd.choice(fam)
            s = rnd.uniform(0.85, 1.25)
            counts[key] += 1
        ob.scale = (s, s, s)
        ob.location.z = soil(p.x, p.y) - 0.15
    return counts


def card_material(name, folder, stem, tint):
    """A grass atlas (ambientCG, CC0) with its cut-out mask, dead straw, letting moonlight through."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    d = LIB / "materials" / folder

    def tex(kind, non_color):
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(str(d / f"{stem}_2K-JPG_{kind}.jpg"), check_existing=True)
        if non_color:
            tx.image.colorspace_settings.name = "Non-Color"
        return tx.outputs[0]

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.1  # the scan is summer green; the straw colour comes from the ramp
    hsv.inputs["Value"].default_value = 1.6
    nt.links.new(tex("Color", False), hsv.inputs["Color"])
    # no two clumps the same straw: grey, yellow or rotten brown by object
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (0.42, 0.33, 0.22, 1), (0.85, 0.8, 0.68, 1)
    mid = e.new(0.5)
    mid.color = tint
    nt.links.new(info.outputs["Random"], ramp.inputs[0])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(hsv.outputs[0], mul.inputs[1])
    nt.links.new(ramp.outputs[0], mul.inputs[2])
    body = nt.nodes.new("ShaderNodeBsdfDiffuse")
    thin = nt.nodes.new("ShaderNodeBsdfTranslucent")
    for s in (body, thin):
        nt.links.new(mul.outputs[0], s.inputs["Color"])
    leaf = nt.nodes.new("ShaderNodeMixShader")
    leaf.inputs[0].default_value = 0.4
    nt.links.new(body.outputs[0], leaf.inputs[1])
    nt.links.new(thin.outputs[0], leaf.inputs[2])
    cut = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex("Opacity", True), cut.inputs[0])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], cut.inputs[1])
    nt.links.new(leaf.outputs[0], cut.inputs[2])
    nt.links.new(cut.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# where each scanned blade and stem lies in its atlas: u0, v0, u1, v1 (measured from the masks)
BLADES = ((0.074, 0.042, 0.115, 0.946), (0.206, 0.568, 0.246, 0.993), (0.218, 0.007, 0.263, 0.514),
          (0.378, 0.552, 0.416, 0.979), (0.380, 0.025, 0.419, 0.494), (0.526, 0.540, 0.556, 0.985))
SPRIGS = ((0.605, 0.044, 0.962, 0.501), (0.626, 0.545, 0.892, 0.960))
STEMS = ((0.083, 0.030, 0.212, 0.852), (0.365, 0.037, 0.452, 0.899), (0.583, 0.056, 0.722, 0.875),
         (0.824, 0.049, 0.896, 0.920))


def bent_grass(name, seed, plan, spread):
    """One clump of scanned blades, each a strip that rises and arches over like a real one.
    plan: (count, atlas cells, material index, height range, first tilt range, curl range)."""
    rnd = random.Random(seed)
    verts, faces, uvs, mats = [], [], [], []
    comb = rnd.uniform(0, 6.283)  # wind and snow have laid the clump over one way
    for count, cells, mi, hs, tilts, curls in plan:
        for _ in range(count):
            u0, v0, u1, v1 = rnd.choice(cells)
            if rnd.random() < 0.5:
                u0, u1 = u1, u0
            h = rnd.uniform(*hs)
            w = h * abs(u1 - u0) / (v1 - v0) * rnd.uniform(0.9, 1.3)
            r, a = abs(rnd.gauss(0, spread)), rnd.uniform(0, 6.283)
            x, y, z = math.cos(a) * r, math.sin(a) * r, -0.02
            way = a + rnd.gauss(0, 0.6) if rnd.random() < 0.55 else comb + rnd.gauss(0, 0.5)
            sx, sy = -math.sin(way), math.cos(way)
            twist = rnd.uniform(-0.9, 0.9)
            ang, curl = rnd.uniform(*tilts), rnd.uniform(*curls)
            segs = 6
            b = len(verts)
            for s in range(segs + 1):
                q = way + math.pi / 2 + twist * s / segs
                cx, cy = math.cos(q) * w / 2, math.sin(q) * w / 2
                verts += [(x - cx, y - cy, z), (x + cx, y + cy, z)]
                step = h / segs
                x += math.cos(way) * math.sin(ang) * step
                y += math.sin(way) * math.sin(ang) * step
                z = max(z + math.cos(ang) * step, 0.015 + 0.02 * rnd.random())  # a fallen tip lies on the soil
                ang += curl / segs * (0.5 + s / segs)  # the tip bends more than the root
            for s in range(segs):
                i = b + 2 * s
                faces.append((i, i + 1, i + 3, i + 2))
                va, vb = v0 + (v1 - v0) * s / segs, v0 + (v1 - v0) * (s + 1) / segs
                uvs.append(((u0, va), (u1, va), (u1, vb), (u0, vb)))
                mats.append(mi)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    for poly, quad, mi in zip(me.polygons, uvs, mats):
        poly.material_index = mi
        poly.use_smooth = True
        for li, co in zip(poly.loop_indices, quad):
            uv.data[li].uv = co
    return me


def dry_grass_protos():
    """Dead grass from two scanned atlases: five arching tussocks, and four flat mats of fallen thatch."""
    lib = bpy.data.collections.get("ORMAN_kutuphane") or bpy.data.collections.new("ORMAN_kutuphane")
    for o in [o for o in lib.objects if "kuru_ot" in o]:
        me = o.data
        bpy.data.objects.remove(o)
        if not me.users:
            bpy.data.meshes.remove(me)
    mats = (card_material("kuru_ot_basak", "foliage_002", "Foliage002", (0.75, 0.62, 0.45, 1)),
            card_material("kuru_ot_yaprak", "foliage_006", "Foliage006", (0.9, 0.75, 0.5, 1)))
    out = {"obek": [], "hasir": []}
    for kind, k in [("obek", i) for i in range(5)] + [("hasir", i) for i in range(4)]:
        if kind == "obek":
            plan = [(120, BLADES, 1, (0.25, 0.7), (0.0, 0.5), (0.6, 2.4)),
                    (14, SPRIGS, 1, (0.25, 0.45), (0.1, 0.5), (0.3, 1.0)),
                    (2 + 2 * k, STEMS, 0, (0.6, 0.95), (0.0, 0.35), (0.2, 0.9))]
            me = bent_grass(f"kuru_ot_{kind}_{k}", f"{kind}{k}", plan, 0.13)
        else:
            plan = [(150, BLADES, 1, (0.15, 0.45), (0.7, 1.4), (0.2, 0.9)),
                    (45, BLADES, 1, (0.08, 0.22), (0.0, 0.7), (0.4, 1.8)),
                    (10, SPRIGS, 1, (0.15, 0.3), (0.8, 1.3), (0.1, 0.5))]
            me = bent_grass(f"kuru_ot_{kind}_{k}", f"{kind}{k}", plan, 0.42)
        for m in mats:
            me.materials.append(m)
        o = bpy.data.objects.new(me.name, me)
        o["kuru_ot"] = kind
        lib.objects.link(o)
        out[kind].append(o)
    return out


def thatch(name, box, col):
    """The soil between the plants: last year's grass, matted down, with bare mud only where water stands."""
    mats = [o for o in bpy.data.collections["ORMAN_kutuphane"].objects if o.get("kuru_ot") == "hasir"]
    rnd = random.Random(f"{SEED}-{name}-hasir")
    n, step = 0, 0.75
    for i in range(int((box[1] - box[0]) / step)):
        for j in range(int((box[3] - box[2]) / step)):
            p = Vector((box[0] + (i + rnd.random()) * step, box[2] + (j + rnd.random()) * step))
            gap = math.sin(p.x * 0.31 + 1.3) * math.sin(p.y * 0.27 + 0.4) + 0.5 * math.sin(p.x * 0.83 + p.y * 0.71)
            if gap < -1.15 or on_path(p, -0.25) or in_puddle(p, name, box):
                continue
            if TERRACE[0] - 0.3 < p.x < TERRACE[1] + 0.3 and TERRACE[2] - 0.3 < p.y < TERRACE[3] + 0.3:
                continue
            ob = bpy.data.objects.new(f"hasir_{name}_{n:05d}", rnd.choice(mats).data)
            ob.location = (p.x, p.y, soil(p.x, p.y))
            s = rnd.uniform(0.8, 1.5)
            ob.scale = (s, s, s * rnd.uniform(0.7, 1.3))
            ob.rotation_euler = (0, 0, rnd.uniform(0, 6.283))
            ob.visible_shadow = False  # it lies on the soil: its shadow cannot be seen, only paid for
            col.objects.link(ob)
            n += 1
    return n


def wither(objs):
    """Late season: the green of the scanned weeds is drained towards dead brown."""
    for o in objs:
        for m in o.data.materials:
            if not m or m.get("solduruldu"):
                continue
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            link = next((l for l in nt.links if bsdf and l.to_socket == bsdf.inputs["Base Color"]), None)
            if not link:
                continue
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Hue"].default_value = 0.44
            hsv.inputs["Saturation"].default_value = 0.45
            hsv.inputs["Value"].default_value = 0.7
            src = link.from_socket
            nt.links.remove(link)
            nt.links.new(src, hsv.inputs["Color"])
            nt.links.new(hsv.outputs[0], bsdf.inputs["Base Color"])
            m["solduruldu"] = True


def dull(objs):
    """Glossy needles and leaves threw white sparks in the low moonlight."""
    for m in {m for o in objs for m in o.data.materials if m}:
        nt = m.node_tree
        for bsdf in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            for l in [l for l in nt.links if l.to_socket == bsdf.inputs["Roughness"]]:
                nt.links.remove(l)
            bsdf.inputs["Roughness"].default_value = 0.85
            bsdf.inputs["Specular IOR Level"].default_value = 0.12


def sector_undergrowth(name, box, col):
    """Ferns, shrubs and the rest across the sector, thickest where the visitor walks."""
    kinds = [("fern_02", 0.20), ("shrub_01", 0.07), ("shrub_02", 0.06), ("shrub_03", 0.06), ("shrub_04", 0.06),
             ("nettle_plant", 0.14), ("grass_medium_01", 0.24), ("grass_medium_02", 0.2), ("fir_sapling", 0.06), ("tree_stump_02", 0.03),
             ("pine_roots", 0.03), ("boulder_01", 0.015), ("rock_07", 0.035), ("rock_09", 0.035)]
    scale = {"rock_07": (1.0, 3.0), "rock_09": (1.0, 3.0), "boulder_01": (0.6, 1.4), "fern_02": (0.7, 1.3),
             "nettle_plant": (1.2, 2.2), "grass_medium_01": (1.0, 2.0), "grass_medium_02": (1.0, 2.0)}
    protos = {k: gltf_objects(k) for k, _ in kinds}
    wither([o for k in ("fern_02", "nettle_plant", "shrub_01", "shrub_02", "shrub_03", "shrub_04", "grass_medium_01", "grass_medium_02") for o in protos[k]])
    dull([o for v in protos.values() for o in v])
    dead = fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd")
    straw = dry_grass_protos()["obek"]
    weights = [w for _, w in kinds]
    rnd = random.Random(f"{SEED}-{name}-alt")
    area = (box[1] - box[0]) * (box[3] - box[2])
    want = int(area / 1.4)  # about one plant every 1.4 m2: an overgrown, untended clearing
    n = tries = 0
    centre = Vector((box[0], box[2]))
    while n < want and tries < want * 20:
        tries += 1
        if n % 9 == 0:  # plants grow in clumps: a new clump centre every nine plants
            if rnd.random() < 0.4:  # piled against the foot of the terrace, where nothing is cut
                centre = Vector((rnd.uniform(TERRACE[0], TERRACE[1]), TERRACE[2] - rnd.uniform(1.2, 3.5)))
            else:
                centre = Vector((rnd.uniform(box[0], box[1]), rnd.uniform(box[2], box[3])))
        p = centre + Vector((rnd.gauss(0, 1.6), rnd.gauss(0, 1.6)))
        if on_path(p) or in_puddle(p, name, box) or (p - LAKE).length < LAKE_R + 2:
            continue
        if TERRACE[0] - 1 < p.x < TERRACE[1] + 1 and TERRACE[2] - 1 < p.y < TERRACE[3] + 1:
            continue
        if dist_to_paths(p) > 30 and rnd.random() < 0.5:
            continue
        roll = rnd.random()
        if roll < 0.04:
            src, s = rnd.choice(dead), rnd.uniform(0.8, 1.2)
        elif roll < 0.44:  # knee-high dead grass, the clearing's main cover
            # height comes in drifts, not plant by plant: low here, to the waist over there, beaten down by the trail
            drift = 0.5 + 0.5 * mnoise.noise(Vector((p.x * 0.16, p.y * 0.16, 3.1))) / 0.6
            src, s = rnd.choice(straw), (0.45 + 1.25 * max(0.0, min(1.0, drift))) * rnd.uniform(0.75, 1.25)
            s *= 0.55 if dist_line(p, TRAIL) < 1.3 else 1.0
        else:
            k = rnd.choices(range(len(kinds)), weights)[0]
            src = rnd.choice(protos[kinds[k][0]])
            s0, s1 = scale.get(kinds[k][0], (0.8, 1.3))
            s = rnd.uniform(s0, s1)
        ob = bpy.data.objects.new(f"alt_{name}_{n:05d}", src.data)
        ob.location = (p.x, p.y, soil(p.x, p.y) - 0.03)
        ob.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, rnd.uniform(0, 6.28))
        ob.scale = (s, s, s)
        col.objects.link(ob)
        n += 1
        if src.get("ph") in ("boulder_01", "rock_07", "rock_09", "tree_stump_02", "pine_roots"):
            for j in range(rnd.randint(3, 6)):  # fallen twigs and litter heaped at the foot
                a = rnd.uniform(0, 6.283)
                q = p + Vector((math.cos(a), math.sin(a))) * rnd.uniform(0.3, 1.1) * max(s, 1.0)
                lit = bpy.data.objects.new(f"alt_{name}_{n:05d}_c{j}", rnd.choice(dead + straw).data)
                lit.location = (q.x, q.y, soil(q.x, q.y) - 0.02)
                lit.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
                k = rnd.uniform(0.7, 1.2)
                lit.scale = (k, k, k)
                col.objects.link(lit)
    return n


def layered_ground(name):
    """Needles and dry grass, broken by dark mud patches on a large noise, with soft bumps:
    no single texture repeats across the clearing."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])

    def layer(folder, size):
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        sc.inputs["Scale"].default_value = 1.0 / size
        nt.links.new(geo.outputs["Position"], sc.inputs[0])
        d = LIB / "materials" / folder
        maps = {}
        for k, nc in (("diff", False), ("rough", True), ("nor_gl", True)):
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = bpy.data.images.load(str(next(iter(sorted(d.glob(f"*_{k}*_2k.*"))))), check_existing=True)
            if nc:
                tx.image.colorspace_settings.name = "Non-Color"
            nt.links.new(sc.outputs[0], tx.inputs[0])
            maps[k] = tx.outputs[0]
        return maps

    a = layer("forest_leaves_04", 4.0)
    b = layer("mud_forest", 3.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.11
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[1].position = 0.52
    nt.links.new(noise.outputs["Fac"], ramp.inputs[0])

    def mix(x, y, kind):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(ramp.outputs[0], mx.inputs["Factor"])
        nt.links.new(x, mx.inputs[6])
        nt.links.new(y, mx.inputs[7])
        return mx.outputs[2]

    dark = nt.nodes.new("ShaderNodeMixRGB")
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 1.0
    dark.inputs[2].default_value = (0.2, 0.18, 0.15, 1)  # wetter, no grey speckle
    nt.links.new(mix(a["diff"], b["diff"], "c"), dark.inputs[1])
    nt.links.new(dark.outputs[0], bsdf.inputs["Base Color"])
    floor = nt.nodes.new("ShaderNodeMath")  # wet mud is dull: the leaf scan's glints read as frost at grazing angles
    floor.operation = "MAXIMUM"
    floor.inputs[1].default_value = 0.82
    nt.links.new(mix(a["rough"], b["rough"], "r"), floor.inputs[0])
    nt.links.new(floor.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(mix(a["nor_gl"], b["nor_gl"], "n"), nm.inputs["Color"])
    # soft hummocks and hollows on top of the scanned relief
    hump = nt.nodes.new("ShaderNodeTexNoise")
    hump.inputs["Scale"].default_value = 0.6
    nt.links.new(geo.outputs["Position"], hump.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    nt.links.new(hump.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(nm.outputs[0], bump.inputs["Normal"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return m


def ground_fog(col):
    """Low mist as a bounded volume (a world volume blacks out this machine's EEVEE frame)."""
    ob = bpy.data.objects.get("ORMAN_sis")
    if ob is None:
        me = bpy.data.meshes.new("ORMAN_sis")
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bm.to_mesh(me)
        ob = bpy.data.objects.new("ORMAN_sis", me)
        col.objects.link(ob)
    ob.location = (0.0, 0.0, 0.0)
    ob.scale = (600.0, 600.0, 13.0)  # above the highest bank: from the terrace its lid cut the fog off like a table
    m = bpy.data.materials.get("orman_sis") or bpy.data.materials.new("orman_sis")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    # separate banks with clear air between them, each with a ragged top, torn inside by stretched wisps
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])

    def noise(scale, detail, squash=1.0):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 1.0, squash)
        nt.links.new(geo.outputs["Position"], mp.inputs[0])
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        nt.links.new(mp.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def span(src, lo, hi, a=0.0, b=1.0):
        r = nt.nodes.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        for k, v in (("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            r.inputs[k].default_value = v
        nt.links.new(src, r.inputs["Value"])
        return r.outputs[0]

    def calc(op, x, y, z=None):
        m_ = nt.nodes.new("ShaderNodeMath")
        m_.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m_.inputs[i].default_value = v
            else:
                nt.links.new(v, m_.inputs[i])
        return m_.outputs[0]

    bank = span(noise(0.05, 2.0), 0.46, 0.64, 0.22, 1.0)  # thin even between the banks, so it runs through the grass
    wisp = span(noise(0.32, 4.0, 2.5), 0.36, 0.66, 0.15, 1.0)
    top = calc("MULTIPLY_ADD", noise(0.11, 3.0), -5.0, sep.outputs["Z"])  # the top of a bank rises and falls by metres
    low = span(top, -2.6, 0.4, 1.0, 0.0)
    thick = calc("MULTIPLY", calc("MULTIPLY", bank, wisp), low)
    nt.links.new(calc("MULTIPLY_ADD", thick, 0.15, 0.006), vol.inputs["Density"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def ground_and_sky(sc):
    floor = layered_ground("gercek_orman_zemini")
    for name in ("ZEMIN_orman", "SEKI_govde"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.data.materials.clear()
            ob.data.materials.append(floor)
    road = pbr("gercek_camurlu_yol", "muddy_tracks", 4.0, 0.6)
    for name in ("YOL_eski_koy", "YOL_kapiya"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.data.materials.clear()
            ob.data.materials.append(road)
    night_sky(sc)
    sc.eevee.use_raytracing = True  # the standing water mirrors the trees and the tower


MOON_AZ, MOON_EL = 85.0, 23.5  # degrees: just right of the house as the visitor comes up, low in a break of the cloud


def night_sky(sc):
    """A real overcast sky (Poly Haven kloofendal_overcast, 8K) taken down to night. A day photograph has
    no stars to hide; its brightest break in the cloud becomes the moon behind it."""
    nt = sc.world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    turn = nt.nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(-29.5 - MOON_AZ))  # the break sits at u 0.582
    nt.links.new(tc.outputs["Generated"], turn.inputs[0])
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(
        str(LIB / "materials" / "kloofendal_overcast_puresky" / "kloofendal_overcast_puresky_8k.hdr"), check_existing=True)
    nt.links.new(turn.outputs[0], env.inputs[0])
    grey = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(env.outputs[0], grey.inputs[0])
    deep = nt.nodes.new("ShaderNodeMath")  # day cloud is flat (0.8 to 3): the power digs black between the lit edges
    deep.operation = "POWER"
    deep.inputs[1].default_value = 2.6
    cap = nt.nodes.new("ShaderNodeMath")  # the sun's own pixels, raised to a power, whited out the whole frame
    cap.operation = "MINIMUM"
    cap.inputs[1].default_value = 6.5
    nt.links.new(grey.outputs[0], cap.inputs[0])
    nt.links.new(cap.outputs[0], deep.inputs[0])
    tint = nt.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    tint.inputs[2].default_value = (0.62, 0.78, 1.0, 1)
    nt.links.new(deep.outputs[0], tint.inputs[1])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.012
    nt.links.new(tint.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    moon = bpy.data.objects.get("AY")
    if moon:  # the light comes from where the sky is bright
        el, az = math.radians(MOON_EL + 5), math.radians(MOON_AZ)
        d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        moon.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        moon.data.energy = 1.6
        moon.data.specular_factor = 0.15  # a clouded moon has no hard glint: it drew white lines along every wet edge
        moon.data.angle = math.radians(4)  # seen through cloud: soft edges


def wall_foot(name, box, col):
    """Where the terrace wall meets the soil: nettles, tall grass nobody reaches, and stones fallen from it."""
    lib = bpy.data.collections["ORMAN_kutuphane"].objects
    weeds = [o for k in ("nettle_plant", "shrub_03", "shrub_04") for o in gltf_objects(k)]
    stones = [o for k in ("rock_07", "rock_09") for o in gltf_objects(k)]
    straw = [o for o in lib if o.get("kuru_ot") == "obek"]
    mats = [o for o in lib if o.get("kuru_ot") == "hasir"]
    rnd = random.Random(f"{SEED}-{name}-duvar")
    n, x = 0, TERRACE[0]
    while x < TERRACE[1]:
        x += rnd.uniform(0.12, 0.34)
        if abs(x - GATE_X) < 1.5:
            continue
        roll, off = rnd.random(), abs(rnd.gauss(0, 0.45)) + 0.12
        if roll < 0.45:
            src, s = rnd.choice(straw), rnd.uniform(0.8, 1.7)
        elif roll < 0.65:
            src, s = rnd.choice(weeds), rnd.uniform(0.8, 1.6)
        elif roll < 0.85:
            src, s = rnd.choice(stones), rnd.uniform(0.25, 0.8)
        else:
            src, s = rnd.choice(mats), rnd.uniform(0.7, 1.1)
        y = TERRACE[2] - off
        if not in_box(Vector((x, y)), box):
            continue
        ob = bpy.data.objects.new(f"duvar_{name}_{n:04d}", src.data)
        ob.location = (x, y, soil(x, y) - 0.03)
        ob.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, rnd.uniform(0, 6.283))
        ob.scale = (s, s, s)
        col.objects.link(ob)
        n += 1
    return n


def puddle_spots(name, box):
    """Centre, radius, turn and length of every puddle: known before anything is planted."""
    key = (name, box)
    if key in PUDDLES:
        return PUDDLES[key]
    rnd = random.Random(f"{SEED}-{name}-su")
    out = []
    for _ in range(60):
        c = Vector((rnd.uniform(box[0], box[1]), rnd.uniform(box[2], box[3])))
        if on_path(c, 1.2) or (TERRACE[0] - 3 < c.x < TERRACE[1] + 3 and TERRACE[2] - 3 < c.y < TERRACE[3] + 3):
            continue
        out.append((c, rnd.uniform(0.7, 2.0), rnd.uniform(0, 6.283), rnd.uniform(1.1, 1.9)))
    PUDDLES[key] = out
    return out


PUDDLES = {}


def in_puddle(p, name, box):
    for c, r, turn, long in puddle_spots(name, box):
        d = p - c
        u, v = d.x * math.cos(turn) + d.y * math.sin(turn), -d.x * math.sin(turn) + d.y * math.cos(turn)
        if (u / (r * long)) ** 2 + (v / r) ** 2 < 0.75:
            return True
    return False


def puddles(name, box, col):
    """Black standing water in the hollows of the clearing: it shows the sky, never the bottom.
    The edge is not the polygon's: the water thins out over the mud along a noise."""
    m = bpy.data.materials.get("orman_birikinti") or bpy.data.materials.new("orman_birikinti")
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.006, 1)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "kiyi"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.9
    ns.inputs["Detail"].default_value = 2.0
    nt.links.new(geo.outputs["Position"], ns.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(att.outputs["Fac"], add.inputs[0])
    nt.links.new(ns.outputs["Fac"], add.inputs[1])

    def band(lo, hi, a=0.0, b=1.0):
        r_ = nt.nodes.new("ShaderNodeMapRange")
        r_.interpolation_type = "SMOOTHSTEP"
        for k_, v_ in (("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            r_.inputs[k_].default_value = v_
        nt.links.new(add.outputs[0], r_.inputs["Value"])
        return r_.outputs[0]

    # outside in: dry soil, a dark rim of soaked mud, then the water
    nt.links.new(band(0.58, 0.8), bsdf.inputs["Alpha"])
    nt.links.new(band(0.86, 0.96, 1.0, 0.03), bsdf.inputs["Roughness"])
    nt.links.new(band(0.86, 0.96, 0.0, 0.35), bsdf.inputs["Specular IOR Level"])
    nt.links.new(bsdf.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    made = 0
    for k, (c, r, turn, long) in enumerate(puddle_spots(name, box)):
        pts, shore, faces, spokes, rings = [(c.x, c.y, soil(c.x, c.y) + 0.012)], [1.0], [], 28, 6
        for j in range(1, rings + 1):
            for i in range(spokes):
                a = 6.283 * i / spokes
                u, v = math.cos(a) * r * long * j / rings, math.sin(a) * r * j / rings
                x = c.x + u * math.cos(turn) - v * math.sin(turn)
                y = c.y + u * math.sin(turn) + v * math.cos(turn)
                pts.append((x, y, soil(x, y) + 0.012))
                shore.append(1.0 - j / rings)
        for i in range(spokes):
            faces.append((0, 1 + i, 1 + (i + 1) % spokes))
            for j in range(rings - 1):
                q, w = 1 + j * spokes, 1 + (j + 1) * spokes
                faces.append((q + i, w + i, w + (i + 1) % spokes, q + (i + 1) % spokes))
        ob = obj(f"su_{name}_{k:02d}", col, pts, faces, m)
        ob.data.attributes.new("kiyi", "FLOAT", "POINT").data.foreach_set("value", shore)
        for pl in ob.data.polygons:
            pl.use_smooth = True
        made += 1
    return made


FAR = 14.0  # metres from the visitor's paths


def lighten_far(ob):
    """Full scans within reach of the paths; beyond FAR a plant of 150 000 polygons covers a few dozen
    pixels, so it gets a copy thinned to what can still be seen."""
    me = ob.data
    if len(me.polygons) < 15000 or dist_to_paths(Vector(ob.location[:2])) < FAR:
        return 0
    for family in ("pine_tree_01", "fir_tree_01"):  # these scans bring their own lighter version
        if me.name.startswith(family):
            ob.data = lib_meshes(family, "LOD1")["abc".index(me.name[len(family) + 1])]
            return 1
    far = bpy.data.meshes.get(me.name + "_uzak")
    if far is None:
        tmp = bpy.data.objects.new("gecici_uzak", me)
        bpy.context.scene.collection.objects.link(tmp)
        mod = tmp.modifiers.new("seyrelt", "DECIMATE")
        mod.ratio = max(12000 / len(me.polygons), 0.1)
        far = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        far.name = me.name + "_uzak"
        bpy.data.objects.remove(tmp)
    ob.data = far
    return 1


def build_sector(name):
    box = SECTORS[name]
    parent = bpy.data.collections.get("ORMAN_BOLGELER") or sub(bpy.data.collections["KABA_DIS"], "ORMAN_BOLGELER")
    parent.hide_viewport = True  # the live view froze Blender twice on 2026-12-18; renders draw it all
    col = bpy.data.collections.get(f"ORMAN_{name}") or sub(parent, f"ORMAN_{name}")
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    counts = sector_trees(name, box)
    spared = 0
    n = sector_undergrowth(name, box, col)
    n += thatch(name, box, col)  # after the undergrowth: that call makes fresh grass prototypes
    n += puddles(name, box, col)
    if name == "1_acilik":
        n += wall_foot(name, box, col)
    for o in list(col.objects) + [o for o in bpy.data.collections["ORMAN"].objects if o.get("bolge") == name]:
        spared += lighten_far(o)
        if len(o.data.polygons) > 1000:
            o.display_type = "BOUNDS"  # 65 M polygons froze the live viewport (2026-12-18); renders still draw them
    print(f"ORMAN {name}:", counts, "alt bitki", n, "uzakta hafifleyen", spared)


DEEP = 95.0  # how far from the road trunks still show through the fog


def fog_glow(col, energy=25000.0):
    """Where the road goes into the trees the cloud is thin and the moon soaks into the fog: it touches only the
    mist, so the trunks, and whoever stands between them, turn into silhouettes."""
    ob = bpy.data.objects.get("SIS_aydinligi")
    if ob is None:
        ob = bpy.data.objects.new("SIS_aydinligi", bpy.data.lights.new("SIS_aydinligi", "POINT"))
        col.objects.link(ob)
    L = ob.data
    L.energy, L.color, L.shadow_soft_size, L.use_shadow = energy, (0.62, 0.74, 0.9), 6.0, False
    L.diffuse_factor = L.specular_factor = L.transmission_factor = 0.0
    L.volume_factor = 1.0
    ob.location = (-51.0, -46.0, ground_height(-51, -46) + 4.0)


def wood_along(line, tag, reach):
    """Sparse, deep wood on both sides of a line: tall trunks bare to above a man's head, air between them, rank
    behind rank into the fog, so that someone standing far off can be made out."""
    # the crowns hang seven metres up in the dark: the trunk keeps its full scan at every LOD, only needles thin out
    pine1, pine2 = (lib_meshes("pine_tree_01", k) for k in ("LOD1", "LOD2"))
    fir0, fir1, fir2 = (lib_meshes("fir_tree_01", k) for k in ("LOD0", "LOD1", "LOD2"))
    dead = [o.data for o in fab_model("dead_tree_qletl", "Dead_Tree_qlEtl") + fab_model("dead_tree_rlthg", "Dead_Tree_rlthg")]

    def thin(me, want):
        far = bpy.data.meshes.get(f"{me.name}_{want}")
        if far is None:
            tmp = bpy.data.objects.new("gecici_sis", me)
            bpy.context.scene.collection.objects.link(tmp)
            tmp.modifiers.new("seyrelt", "DECIMATE").ratio = min(1.0, want / len(me.polygons))
            far = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            far.name, far.use_fake_user = f"{me.name}_{want}", True
            bpy.data.objects.remove(tmp)
        return far

    # the fir whose skirt is dead to six metres; the other two firs would wall the view off
    near, mid = pine1 + [fir0[0]], [thin(me, 120000) for me in pine2] + [fir1[0]]
    deep = [thin(me, 30000) for me in pine2] + [fir2[0]]
    count = {"yakin": 0, "orta": 0, "derin": 0, "kuru": 0}
    for ob in bpy.data.collections["ORMAN"].objects:
        if ob.get("bolge") not in (None, tag):
            continue
        p = Vector(ob.location[:2])
        d = dist_line(p, line)
        if d > reach:
            continue
        rnd = random.Random(f"{SEED}-{ob.name}")
        ob["bolge"] = tag
        if rnd.random() < 0.16:
            ob.data, s = rnd.choice(dead), rnd.uniform(1.4, 2.0)
            count["kuru"] += 1
        else:
            key, kinds = ("yakin", near) if d < 9 else ("orta", mid) if d < 32 else ("derin", deep)
            ob.data, s = rnd.choice(kinds), rnd.uniform(0.95, 1.35)
            count[key] += 1
        ob.scale = (s, s, s)
        ob.location.z = soil(p.x, p.y) - 0.15
        ob.display_type = "BOUNDS"
    return count


def road_forest():
    """The wood along the old road (user choice 2026-12-18)."""
    count = wood_along([q for q in ROAD if q[1] < SECTORS["2_yol"][3] + 30], "2_yol", DEEP)
    fog_glow(bpy.data.collections["ISIK_KAMERA"])
    print("ORMAN yol agaclari:", count)


def far_hill(col):
    """The dark wooded ridge beyond the forest (user, 2026-12-18: "arkadaki tepe çok güzel ve gizemli"):
    a real ridge in the scene now that the overcast sky has no land in it."""
    ob = bpy.data.objects.get("UZAK_tepe")
    if ob is not None:
        bpy.data.objects.remove(ob)
    rnd = random.Random(SEED + 21)
    v, f = [], []
    n, rows, k = 1400, 24, 120 / 1400  # fine enough for the crowns of the wood on it to break the skyline
    for j in range(rows + 1):
        for i in range(n + 1):
            a = math.radians(-35 + 125 * i / n)  # an arc from the east round to the north
            r = 470 + 360 * j / rows
            h = (95 + 60 * math.sin(i * k * 0.11 + 0.6) + 30 * math.sin(i * k * 0.37) + 7 * math.sin(i * k * 1.9)) * (j / rows) ** 0.6
            h += rnd.uniform(0, 11) if i % 2 else rnd.uniform(0, 3)  # treetops
            v.append((math.cos(a) * r, math.sin(a) * r, h - 6))
    for j in range(rows):
        for i in range(n):
            q = j * (n + 1) + i
            f.append((q, q + 1, q + n + 2, q + n + 1))
    m = pbr("uzak_tepe_kaya", "mossy_rock", 12.0, 0.1)
    bsdf = next(nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Specular IOR Level"].default_value = 0.0  # the low moon glazed the slopes like snow
    return obj("UZAK_tepe", col, v, f, m)


def build_forest():
    ground_and_sky(bpy.context.scene)
    ground_fog(bpy.data.collections["KABA_DIS"])
    far_hill(bpy.data.collections["KABA_DIS"])
    for name in globals().get("ORMAN_BITEN", ("1_acilik",)):
        build_sector(name)
    road_forest()
