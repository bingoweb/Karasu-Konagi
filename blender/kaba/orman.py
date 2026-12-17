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


def dist_to_paths(p):
    best = (p - HOUSE).length
    pts = [Vector(r) for r in ROAD]
    for a, b in zip(pts, pts[1:]):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        best = min(best, (a + ab * t - p).length)
    return min(best, (p - CHAPEL).length)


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
        ob.location.z = ground_height(p.x, p.y) - 0.15
    return counts


def card_material(name, folder, stem, tint):
    """A grass-card atlas (ambientCG, CC0) with its cut-out mask, tinted to dead straw."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    m.use_backface_culling = False
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    d = LIB / "materials" / folder

    def tex(kind, non_color):
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(str(d / f"{stem}_2K-JPG_{kind}.jpg"), check_existing=True)
        if non_color:
            tx.image.colorspace_settings.name = "Non-Color"
        return tx

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.35
    hsv.inputs["Value"].default_value = 1.3  # measured: 0.6 read as burnt black stalks
    nt.links.new(tex("Color", False).outputs[0], hsv.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = tint
    nt.links.new(hsv.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(tex("Opacity", True).outputs[0], bsdf.inputs["Alpha"])
    nt.links.new(tex("Roughness", True).outputs[0], bsdf.inputs["Roughness"])
    return m


def dry_grass_protos():
    """Knee-high clumps of dead grass: crossed cards cut from two real atlases.
    Foliage002 holds four seed-head stems side by side, Foliage006 eight blades in 4 x 2 cells."""
    lib = bpy.data.collections.get("ORMAN_kutuphane") or bpy.data.collections.new("ORMAN_kutuphane")
    have = [o for o in lib.objects if o.get("kuru_ot")]
    if have:
        return have
    stems = card_material("kuru_ot_basak", "foliage_002", "Foliage002", (0.75, 0.62, 0.45, 1))
    blades = card_material("kuru_ot_yaprak", "foliage_006", "Foliage006", (0.9, 0.75, 0.5, 1))
    out = []
    for var in range(4):
        rnd = random.Random(f"kuru_ot_{var}")
        me = bpy.data.meshes.new(f"kuru_ot_{var}")
        verts, faces, uvs, mats = [], [], [], []
        for k in range(48):
            stem = rnd.random() < 0.3
            h = rnd.uniform(0.55, 1.05) if stem else rnd.uniform(0.35, 0.75)
            w = h * (0.22 if stem else 0.2)
            r, a = abs(rnd.gauss(0, 0.16)), rnd.uniform(0, 6.283)
            cx, cy = math.cos(a) * r, math.sin(a) * r
            face = rnd.uniform(0, 6.283)
            lean = rnd.uniform(-0.35, 0.35) if rnd.random() < 0.7 else rnd.uniform(0.7, 1.4)  # lodged, flattened blades
            dx, dy = math.cos(face) * w / 2, math.sin(face) * w / 2
            tx, ty = math.cos(a) * lean * h, math.sin(a) * lean * h
            b = len(verts)
            verts += [(cx - dx, cy - dy, 0), (cx + dx, cy + dy, 0), (cx + dx + tx, cy + dy + ty, h), (cx - dx + tx, cy - dy + ty, h)]
            faces.append((b, b + 1, b + 2, b + 3))
            if stem:
                c = rnd.randrange(4)
                uvs.append([(c / 4, 0), ((c + 1) / 4, 0), ((c + 1) / 4, 1), (c / 4, 1)])
                mats.append(0)
            else:
                c, row = rnd.randrange(4), rnd.randrange(2)
                uvs.append([(c / 4, row / 2), ((c + 1) / 4, row / 2), ((c + 1) / 4, (row + 1) / 2), (c / 4, (row + 1) / 2)])
                mats.append(1)
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new()
        for poly, quad, mi in zip(me.polygons, uvs, mats):
            poly.material_index = mi
            for li, co in zip(poly.loop_indices, quad):
                uv.data[li].uv = co
        me.materials.append(stems)
        me.materials.append(blades)
        o = bpy.data.objects.new(f"kuru_ot_{var}", me)
        o["kuru_ot"] = var
        lib.objects.link(o)
        out.append(o)
    return out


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


def sector_undergrowth(name, box, col):
    """Ferns, shrubs and the rest across the sector, thickest where the visitor walks."""
    kinds = [("fern_02", 0.20), ("shrub_01", 0.07), ("shrub_02", 0.06), ("shrub_03", 0.06), ("shrub_04", 0.06),
             ("nettle_plant", 0.14), ("grass_medium_01", 0.24), ("grass_medium_02", 0.2), ("fir_sapling", 0.06), ("tree_stump_02", 0.03),
             ("pine_roots", 0.03), ("boulder_01", 0.015), ("rock_07", 0.02), ("rock_09", 0.02)]
    scale = {"rock_07": (1.0, 3.0), "rock_09": (1.0, 3.0), "boulder_01": (0.6, 1.4), "fern_02": (1.0, 1.8),
             "nettle_plant": (1.2, 2.2), "grass_medium_01": (1.0, 2.0), "grass_medium_02": (1.0, 2.0)}
    protos = {k: gltf_objects(k) for k, _ in kinds}
    wither([o for k in ("fern_02", "nettle_plant", "shrub_01", "shrub_02", "shrub_03", "shrub_04", "grass_medium_01", "grass_medium_02") for o in protos[k]])
    dead = fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd")
    straw = dry_grass_protos()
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
        if dist_to_paths(p) < 1.6 or (p - LAKE).length < LAKE_R + 2:
            continue
        if TERRACE[0] - 1 < p.x < TERRACE[1] + 1 and TERRACE[2] - 1 < p.y < TERRACE[3] + 1:
            continue
        if dist_to_paths(p) > 30 and rnd.random() < 0.5:
            continue
        roll = rnd.random()
        if roll < 0.04:
            src, s = rnd.choice(dead), rnd.uniform(0.8, 1.2)
        elif roll < 0.44:  # knee-high dead grass, the clearing's main cover
            src, s = rnd.choice(straw), rnd.choice((rnd.uniform(0.45, 0.8), rnd.uniform(0.8, 1.2), rnd.uniform(1.2, 1.7)))  # trampled, knee and waist high
        else:
            k = rnd.choices(range(len(kinds)), weights)[0]
            src = rnd.choice(protos[kinds[k][0]])
            s0, s1 = scale.get(kinds[k][0], (0.8, 1.3))
            s = rnd.uniform(s0, s1)
        ob = bpy.data.objects.new(f"alt_{name}_{n:05d}", src.data)
        ob.location = (p.x, p.y, ground_height(p.x, p.y) - 0.03)
        ob.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, rnd.uniform(0, 6.28))
        ob.scale = (s, s, s)
        col.objects.link(ob)
        n += 1
        if src.get("ph") in ("boulder_01", "rock_07", "rock_09", "tree_stump_02", "pine_roots"):
            for j in range(rnd.randint(3, 6)):  # fallen twigs and litter heaped at the foot
                a = rnd.uniform(0, 6.283)
                q = p + Vector((math.cos(a), math.sin(a))) * rnd.uniform(0.3, 1.1) * max(s, 1.0)
                lit = bpy.data.objects.new(f"alt_{name}_{n:05d}_c{j}", rnd.choice(dead + straw).data)
                lit.location = (q.x, q.y, ground_height(q.x, q.y) - 0.02)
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
    ob.location = (0.0, 0.0, -2.0)
    ob.scale = (600.0, 600.0, 9.0)
    m = bpy.data.materials.get("orman_sis") or bpy.data.materials.new("orman_sis")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    # thick in the hollows, thin on the rises, torn into wisps by a noise
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    low = nt.nodes.new("ShaderNodeMapRange")  # object z runs -0.5..0.5 over 9 m: densest near the ground
    low.inputs["From Min"].default_value = -0.3
    low.inputs["From Max"].default_value = 0.15
    low.inputs["To Min"].default_value = 1.0
    low.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    wisp = nt.nodes.new("ShaderNodeTexNoise")
    wisp.inputs["Scale"].default_value = 0.045
    wisp.inputs["Detail"].default_value = 4.0
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], wisp.inputs["Vector"])
    shape = nt.nodes.new("ShaderNodeMapRange")
    shape.inputs["From Min"].default_value = 0.3
    shape.inputs["From Max"].default_value = 0.6
    nt.links.new(wisp.outputs["Fac"], shape.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(low.outputs[0], m1.inputs[0])
    nt.links.new(shape.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY_ADD"  # an even thin veil everywhere, thicker wisps in the hollows
    m2.inputs[1].default_value = 0.09
    m2.inputs[2].default_value = 0.02
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], vol.inputs["Density"])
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
    w = sc.world
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None) or nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(LIB / "materials" / "kloppenheim_07_puresky" / "kloppenheim_07_puresky_4k.hdr"), check_existing=True)
    # overcast: stars are bright points, clouds are soft; clamp the points away
    clamp = next((n for n in nt.nodes if n.label == "yildiz_sondur"), None) or nt.nodes.new("ShaderNodeVectorMath")
    clamp.label = "yildiz_sondur"
    clamp.operation = "MINIMUM"
    clamp.inputs[1].default_value = (0.3, 0.3, 0.33)  # 0.2 erased the cloud shapes too  # measured: 0.09 flattened the clouds, 0.6 left the stars
    nt.links.new(env.outputs["Color"], clamp.inputs[0])
    # the moon behind the cloud: a faint wide glow, high in the south-west
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    dot = next((n for n in nt.nodes if n.label == "ay_yonu"), None) or nt.nodes.new("ShaderNodeVectorMath")
    dot.label = "ay_yonu"
    dot.operation = "DOT_PRODUCT"
    moon_dir = Vector((-0.45, -0.55, 0.7)).normalized()
    dot.inputs[1].default_value = moon_dir
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    pw = next((n for n in nt.nodes if n.label == "ay_hale"), None) or nt.nodes.new("ShaderNodeMath")
    pw.label = "ay_hale"
    pw.operation = "POWER"
    pw.use_clamp = True
    pw.inputs[1].default_value = 18.0
    nt.links.new(dot.outputs["Value"], pw.inputs[0])
    glow = next((n for n in nt.nodes if n.label == "ay_isik"), None) or nt.nodes.new("ShaderNodeMix")
    glow.label = "ay_isik"
    glow.data_type = "RGBA"
    glow.blend_type = "ADD"
    glow.inputs[7].default_value = (0.25, 0.27, 0.3, 1)
    nt.links.new(pw.outputs[0], glow.inputs["Factor"])
    nt.links.new(clamp.outputs[0], glow.inputs[6])
    nt.links.new(glow.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.1


def puddles(name, box, col):
    """Black standing water in the hollows of the clearing: it shows the sky, never the bottom."""
    m = bpy.data.materials.get("orman_birikinti") or bpy.data.materials.new("orman_birikinti")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.01, 0.012, 0.012, 1)
    bsdf.inputs["Roughness"].default_value = 0.02
    rnd = random.Random(f"{SEED}-{name}-su")
    made = 0
    for k in range(90):
        c = Vector((rnd.uniform(box[0], box[1]), rnd.uniform(box[2], box[3])))
        if dist_to_paths(c) < 2.5 or (TERRACE[0] - 2 < c.x < TERRACE[1] + 2 and TERRACE[2] - 2 < c.y < TERRACE[3] + 2):
            continue
        r = rnd.uniform(0.5, 1.6)
        pts = []
        for i in range(14):
            a = 6.283 * i / 14
            rr = r * rnd.uniform(0.55, 1.0)
            x, y = c.x + math.cos(a) * rr * 1.4, c.y + math.sin(a) * rr
            pts.append((x, y, ground_height(x, y) + 0.01))  # hugs the ground: no slab
        obj(f"su_{name}_{k:02d}", col, pts, [tuple(range(14))], m)
        made += 1
    return made


def build_sector(name):
    box = SECTORS[name]
    parent = bpy.data.collections.get("ORMAN_BOLGELER") or sub(bpy.data.collections["KABA_DIS"], "ORMAN_BOLGELER")
    col = bpy.data.collections.get(f"ORMAN_{name}") or sub(parent, f"ORMAN_{name}")
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    counts = sector_trees(name, box)
    n = sector_undergrowth(name, box, col)
    n += puddles(name, box, col)
    print(f"ORMAN {name}:", counts, "alt bitki", n)


def far_hill(col):
    """The dark wooded ridge beyond the forest (user, 2026-12-18: "arkadaki tepe çok güzel ve gizemli"):
    a real ridge in the scene now that the overcast sky has no land in it."""
    ob = bpy.data.objects.get("UZAK_tepe")
    if ob is not None:
        bpy.data.objects.remove(ob)
    rnd = random.Random(SEED + 21)
    v, f = [], []
    n, rows = 120, 6
    for j in range(rows + 1):
        for i in range(n + 1):
            a = math.radians(-35 + 125 * i / n)  # an arc from the east round to the north
            r = 470 + 60 * j
            h = (95 + 60 * math.sin(i * 0.11 + 0.6) + 30 * math.sin(i * 0.37) + rnd.uniform(-5, 5)) * (j / rows) ** 0.6
            v.append((math.cos(a) * r, math.sin(a) * r, h - 6))
    for j in range(rows):
        for i in range(n):
            k = j * (n + 1) + i
            f.append((k, k + 1, k + n + 2, k + n + 1))
    ob = obj("UZAK_tepe", col, v, f, pbr("uzak_tepe_kaya", "mossy_rock", 12.0, 0.5))
    for pl in ob.data.polygons:
        pl.use_smooth = True
    return ob


def build_forest():
    ground_and_sky(bpy.context.scene)
    ground_fog(bpy.data.collections["KABA_DIS"])
    far_hill(bpy.data.collections["KABA_DIS"])
    for name in globals().get("ORMAN_BITEN", ("1_acilik",)):
        build_sector(name)
