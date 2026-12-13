"""A dented copper basin and damp floorboards."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import material as scans_material, new_object, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

METAL = "metal_047b"                 # the hammered metal's own surface
RUST = "rusty_metal_04"              # the oxide's grain
STAINS = "leakage"                   # the mineral ring's scan
TILE = 0.42
SEGMENTS = 144
TILT = 21.0                          # the axis, degrees away from the vertical


# The basin's inside, from the centre of its bottom up to the rim: (r, z), metres.
INSIDE = [
    (0.000, 0.0070), (0.045, 0.0072), (0.075, 0.0076), (0.105, 0.0085),
    (0.130, 0.0105), (0.152, 0.0160), (0.172, 0.0280), (0.188, 0.0450),
    (0.199, 0.0700), (0.208, 0.0950), (0.215, 0.1200), (0.220, 0.1380),
    (0.2225, 0.1425),
]
WALL = 0.0030                        # the sheet's thickness, rolled over at the rim
RIM_ROLL = ((0.223,0.148),(0.226,0.152),(0.231,0.153),(0.235,0.150),
            (0.236,0.144),(0.233,0.139),(0.228,0.137))


def _profile():
    """The whole section: up the inside, over the rolled rim, down the outside a wall's
    thickness away, in under the flat foot ring and back to the centre."""
    outer = [(r + WALL, z) for r, z in reversed(INSIDE[6:-1])]
    foot = [(0.157,0.012), (0.135,0.005), (0.1300, 0.0035), (0.1200, 0.0035), (0.1000, 0.0032), (0.0700, 0.0030), (0.0400, 0.0029)]
    return INSIDE + list(RIM_ROLL) + outer + foot + [(0.000, 0.0028)]


def _fill(make):
    """Dark oxidised copper from the metal's own scan; a green-blue verdigris skin in patches
    along the rim and the lower side; bronze worn through on the rim's high points."""
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    place = make("Mapping", {"Vector": uv, "Scale": (1 / TILE, 1 / TILE, 1.0)}).outputs["Vector"]

    def image(folder, pattern, data=False, vector=None):
        return make("TexImage", {"Vector": vector or place}, image=scan(
            next((source() / "materials" / folder).glob(pattern)), data)).outputs["Color"]

    base = image(METAL, "*_Color.jpg")
    grain = image(RUST, "*_diff_*.jpg")
    base = make("Mix", {"Factor": 0.30, "A": base, "B": grain}, data_type="RGBA").outputs["Result"]
    base = make("HueSaturation", {"Saturation": 0.60, "Value": 0.72, "Color": base}).outputs["Color"]
    copper = make("Mix", {"Factor": 1.0, "A": base, "B": (0.60, 0.28, 0.14, 1.0)},
                  data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]
    normal = make("NormalMap", {"Color":image(METAL,"*_NormalGL.jpg",True), "Strength":1.75},
                  uv_map="UVMap").outputs[0]
    pos = make("TexCoord").outputs["Object"]
    z = make("SeparateXYZ", {"Vector":pos}).outputs["Z"]

    def span(value, lo, hi, a, b):
        return make("MapRange", {"Value":value, "From Min":lo, "From Max":hi, "To Min":a, "To Max":b},
                    interpolation_type="SMOOTHSTEP").outputs[0]

    def op(kind,a,b):
        return make("Math", {0:a,1:b}, operation=kind).outputs[0]

    def patch(scale, angle):
        where = make("Mapping", {"Vector":pos, "Scale":(scale,scale,scale),
                                 "Rotation":(0.6,angle,0.8), "Location":(0.1,0.42,0.2)}).outputs[0]
        opacity = scan(next((source() / "materials" / STAINS).glob("*_Opacity.jpg")), True)
        return make("TexImage", {"Vector":where}, image=opacity, projection="BOX",projection_blend=0.65).outputs[0]

    high = span(z, 0.096, 0.144, 0, 1)
    low = span(z, 0.025, 0.094, 1, 0)
    mottling = op("ADD", op("MULTIPLY",patch(5.1,0.5),0.71), op("MULTIPLY",patch(13.7,-1.1),0.55))
    fine = make("Mapping", {"Vector":pos,"Scale":(11,11,11)}).outputs[0]
    pores = make("TexImage", {"Vector":fine},projection="BOX",projection_blend=0.45,
                 image=scan(next((source()/"materials"/RUST).glob("*_rough_*.jpg")),True)).outputs[0]
    mottling = op("ADD",mottling,span(pores,0.33,0.87,-0.16,0.24))
    skin = op("MULTIPLY",span(mottling,0.025,1.04,0,0.96),op("MAXIMUM",high,low))
    oxide = make("HueSaturation", {"Color":grain, "Saturation":0.08, "Value":1.65}).outputs[0]
    verd = make("Mix", {"Factor":1, "A":oxide, "B":(0.23,0.87,0.69,1)},
                data_type="RGBA",blend_type="MULTIPLY").outputs["Result"]
    rubbed = span(z,0.142,0.154,0,0.58)
    copper = make("Mix", {"Factor":rubbed,"A":copper,"B":(0.46,0.23,0.094,1)},data_type="RGBA").outputs["Result"]
    colour = make("Mix", {"Factor":skin,"A":copper,"B":verd},data_type="RGBA").outputs["Result"]
    patina = span(pores,0.25,0.90,0.66,0.80)
    bronze = op("MULTIPLY",span(z,0.142,0.151,0,1),span(skin,0.02,0.36,1,0))
    dull = make("Mix", {"Factor":bronze,"A":patina,"B":0.45},data_type="FLOAT").outputs["Result"]
    metal = span(skin,0,1,0.49,0.04)
    bsdf = make("BsdfPrincipled", {"Base Color":colour,"Metallic":metal,"Roughness":dull,
                                   "Specular IOR Level":0.26,"Normal":normal})
    make("OutputMaterial", {"Surface":bsdf.outputs[0]})


def basin_material():
    return scans_material("Parca_Legen_Dovme", _fill)


def _damp(floor, where):
    """Darken the wood itself, preserving its grain, gaps and nails."""
    base = floor.data.materials[0]
    name = "Parca_Legen_Nem"
    if base.name == name:
        return
    if name in bpy.data.materials:
        floor.data.materials[0] = bpy.data.materials[name]
        return
    mat = base.copy()
    mat.name = name
    tree = mat.node_tree

    def node(kind, inputs, **props):
        n = tree.nodes.new("ShaderNode"+kind)
        for key,value in props.items():
            setattr(n,key,value)
        for key,value in inputs.items():
            if isinstance(value,bpy.types.NodeSocket):
                tree.links.new(value,n.inputs[key])
            else:
                n.inputs[key].default_value=value
        return n.outputs[0]

    p = node("NewGeometry",{})
    q = node("VectorMath",{0:p,1:(where[0]+0.065,where[1]+0.04,0)},operation="SUBTRACT")
    xy = node("Mapping",{"Vector":q,"Scale":(1.85,2.45,0),"Rotation":(0,0,0.45)})
    radius = node("VectorMath",{0:xy},operation="LENGTH").node.outputs["Value"]
    img = scan(next((source()/"materials"/STAINS).glob("*_Opacity.jpg")),True)
    mark = node("TexImage",{"Vector":xy},image=img)
    d = node("Math",{0:mark,1:-0.17,2:radius},operation="MULTIPLY_ADD")
    fade = node("MapRange",{"Value":d,"From Min":0.35,"From Max":1.03,
                            "To Min":0.18,"To Max":1},interpolation_type="SMOOTHSTEP")
    colour = next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Base Color"]
    wet = node("VectorMath",{0:colour.links[0].from_socket,"Scale":fade},operation="SCALE")
    # A narrow mineral deposit follows the same edge, missing on two arcs.
    dist = node("Math",{0:d,1:0.855},operation="SUBTRACT")
    inset = node("Math",{0:dist},operation="ABSOLUTE")
    line = node("MapRange",{"Value":inset,"From Min":0.006,"From Max":0.018,
                            "To Min":0.19,"To Max":0},interpolation_type="SMOOTHSTEP")
    along = node("SeparateXYZ",{"Vector":xy})
    gap = node("Math",{0:along,1:0.28},operation="SUBTRACT")
    broken = node("MapRange",{"Value":node("Math",{0:gap},operation="ABSOLUTE"),
                              "From Min":0.12,"From Max":0.26},interpolation_type="SMOOTHSTEP")
    alpha = node("Math",{0:line,1:broken},operation="MULTIPLY")
    lime = scan(next((source()/"materials"/"cracked_wall_plaster_ti2ifacfw").glob("*_BaseColor.jpg")))
    chalk = node("TexImage",{"Vector":xy},image=lime)
    chalk = node("VectorMath",{0:chalk,"Scale":0.62},operation="SCALE")
    residue = node("Mix",{"Factor":alpha,"A":wet,"B":chalk},data_type="RGBA")
    tree.links.new(residue.node.outputs["Result"],colour)
    floor.data.materials[0] = mat


def _lathe(rng):
    """The basin's body: one closed shell turned from its section, hammered, and folded where it
    struck the floor. UVs: u round the rim in metres, v up the wall."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings = []
    for r, z in _profile():
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
            continue
        ring = []
        for k in range(SEGMENTS):
            a = math.tau * k / SEGMENTS
            ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    faces = []
    for low, high in zip(rings, rings[1:]):
        if len(low) == 1:
            for k in range(SEGMENTS):
                faces.append(bm.faces.new((low[0], high[k], high[(k + 1) % SEGMENTS])))
        elif len(high) == 1:
            for k in range(SEGMENTS):
                faces.append(bm.faces.new((low[k], low[(k + 1) % SEGMENTS], high[0])))
        else:
            for k in range(SEGMENTS):
                m = (k + 1) % SEGMENTS
                faces.append(bm.faces.new((low[k], low[m], high[m], high[k])))

    # Both sides of the sheet follow the same hammer blows and crushed lip.
    strikes = [rng.uniform(-0.0015,0.0015) for _ in range(SEGMENTS)]
    for ring in rings:
        for k,v in enumerate(ring):
            p = v.co
            a = math.atan2(p.y,p.x)
            r = math.hypot(p.x,p.y)
            h = min(1.0,max(0.0,(p.z-0.060)/0.080))
            delta = math.remainder(a-0.39+0.08*(1-h),math.tau)
            fold = 0.57*math.exp(-(delta/0.255)**2) + 0.43*math.exp(-(delta/0.079)**2)
            dent = fold * h*h*(3-2*h)
            relief = strikes[k]*min(1,r/0.15) * (0.65+0.35*math.sin(p.z*145+3*a))
            radius = r+relief-0.041*dent
            p.x, p.y = radius*math.cos(a), radius*math.sin(a)
            p.z -= 0.027*dent
    bm.normal_update()
    for f in bm.faces:
        center = f.calc_center_median()
        angle = math.atan2(center.y,center.x)
        for l in f.loops:
            p = l.vert.co
            a = angle + math.remainder(math.atan2(p.y,p.x)-angle,math.tau)
            l[uv].uv = (p.x,p.y) if abs(f.normal.z)>0.77 else (a*0.216,p.z)
    return bm


def _hide_old():
    hidden = 0
    for o in bpy.context.scene.objects:
        if o.name.startswith("D5_K5_6") and o.type == "MESH":
            o.hide_render = o.hide_viewport = True
            hidden += 1
    return hidden


@replaces("legen")
def lohusa(collection, seed=1, name="Lohusa_Legen"):
    """Seat the basin on the boards and stain them in place."""
    bpy.context.view_layer.update()
    rng = seeded(seed)
    from parca import tahta
    floor = bpy.data.objects.get("Doseme_lohusa")
    if floor is None:
        floor = tahta.lohusa_floor(collection, seed, "Doseme_lohusa")[0]
    bpy.context.view_layer.update()
    where = (14.50, -9.90)

    fallback = [None]

    def ground(x, y):
        """The boards under that point by a ray from above: (height, whose surface it is)."""
        inside = floor.matrix_world.inverted()
        start = inside @ Vector((x, y, 4.5))
        ok, at, _, _ = floor.ray_cast(start, (inside.to_3x3() @ Vector((0, 0, -1))).normalized(),
                                      distance=3.0)
        if ok:
            fallback[0] = (floor.matrix_world @ at).z
            return fallback[0], floor.name
        return (fallback[0] if fallback[0] is not None else 3.0), floor.name

    def floor_z(x, y):
        return ground(x, y)[0]

    bm = _lathe(rng)
    body = new_object(name, bm, collection)
    foot_ids = [v.index for v in body.data.vertices if v.co.z < 0.012]
    body.data.materials.append(basin_material())
    assert list(body.data.uv_layers.keys()) == ["UVMap"], body.data.uv_layers.keys()

    turn = Matrix.Rotation(math.radians(38), 4, "Z")
    tilt = Matrix.Rotation(math.radians(TILT), 4, "X")
    body.matrix_world = Matrix.Translation((where[0], where[1], 0.0)) @ turn @ tilt
    bpy.context.view_layer.update()
    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    low = min(pts, key=lambda p: p.z - floor_z(p.x, p.y))
    drop = low.z - floor_z(low.x, low.y)
    body.matrix_world = Matrix.Translation((0.0, 0.0, -drop)) @ body.matrix_world
    bpy.context.view_layer.update()

    _damp(floor, where)

    axis = (body.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    axis_deg = math.degrees(math.acos(max(-1.0, min(1.0, axis.z))))
    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    on_floor = sum(1 for p in pts if abs(p.z - floor_z(p.x, p.y)) <= 0.003)
    lowest = min(range(len(pts)), key=lambda k: pts[k].z - floor_z(pts[k].x, pts[k].y))
    under = ground(pts[lowest].x, pts[lowest].y)
    foot_id = min(foot_ids, key=lambda k: pts[k].z)
    foot_lift = pts[foot_id].z - floor_z(pts[foot_id].x, pts[foot_id].y)
    low_rim = min((p for p in pts if math.hypot(p.x - where[0], p.y - where[1]) > 0.20),
                  key=lambda p: p.z, default=None)
    rim_clear = (low_rim.z - floor_z(low_rim.x, low_rim.y)) if low_rim else 0.0
    lip = [v.co for v in body.data.vertices if v.index in range(1+14*SEGMENTS,1+15*SEGMENTS)]
    dent = max(math.hypot(p.x,p.y) for p in lip)-min(math.hypot(p.x,p.y) for p in lip)
    buckets = {}
    for v in body.data.vertices:
        if not 0.088 < v.co.z < 0.112:
            continue
        key = round(math.atan2(v.co.y, v.co.x) / (math.tau / SEGMENTS)) % SEGMENTS
        buckets.setdefault(key, []).append(math.hypot(v.co.x, v.co.y))
    walls = sorted(max(r) - min(r) for r in buckets.values() if len(r) > 1)
    wall = walls[len(walls) // 2] if walls else 0.0
    print(f"{name}: {len(body.data.polygons)} faces, wall {wall * 1000:.1f} mm at mid height, {SEGMENTS} sides; axis {axis_deg:.1f} degrees from the vertical, {on_floor} vertices on the boards within 3 mm, "
          f"foot ring {foot_lift * 100:.1f} cm off the boards, low rim edge {rim_clear * 100:.1f} cm, "
          f"floor {under[1]} at z {under[0]:.3f}")
    print(f"{name}: rim folded in {dent * 100:.1f} cm, {_hide_old()} old parts hidden")
    return [body]


if __name__ == "__main__":
    demo = bpy.data.collections.new("Legen_ornek")
    bpy.context.scene.collection.children.link(demo)
    lohusa(demo)
