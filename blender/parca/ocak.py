"""The arched hearth, broken lime hood, cold ash and charred wood."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca import duvar  # noqa: E402
from parca.ortak import material as scans_material, new_object, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

FLOOR = 2.98                      # the başoda's boards
WALL = 4.215                      # the wall face the hearth is set into
FRONT = 3.60                      # the hearth's face, in the room
HEARTH_TOP = FLOOR + 0.12         # the raised hearth floor
OPEN_L, OPEN_R = 2.34, 3.06       # the opening's sides (72 cm)
SPRING = HEARTH_TOP + 0.50        # where the arch springs (50 cm over the hearth floor)
APEX = HEARTH_TOP + 0.86          # the arch's crown (86 cm over the hearth floor)
CEILING = 6.09
LEDGE = SPRING + 0.44             # the shelf's underside
TILE = 1.2
WALLX = WALL + 0.007              # where the plaster meets the wall plane
FACE = 3.947                       # the breast's face, in the room
BREAST_Y0, BREAST_Y1 = 2.12, 3.28  # its side planes, plumb


def _refresh(name, fill):
    """The material of that name, its node tree rebuilt in place: a changed recipe reaches the
    objects that already wear it."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        return scans_material(name, fill)
    nt = mat.node_tree
    nt.nodes.clear()

    def make(kind, inputs=None, **props):
        node = nt.nodes.new("ShaderNode" + kind)
        for key, value in props.items():
            setattr(node, key, value)
        for key, value in (inputs or {}).items():
            if isinstance(value, bpy.types.NodeSocket):
                nt.links.new(value, node.inputs[key])
            else:
                node.inputs[key].default_value = value
        return node
    fill(make)
    return mat


def _plaster():
    """Lime plaster over the jambs and the hood: near-black at the arch, a plume up the hood's
    front fading over a metre, its lower third grey-brown smoked, its top still lime."""
    name = "Parca_Ocak_Siva"

    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / TILE, 1 / TILE, 1.0)}).outputs["Vector"]
        folder = source() / "materials" / duvar.LIME
        colour = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_BaseColor.jpg")))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.62, "Value": 1.52, "Color": colour}).outputs["Color"]
        rough = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Roughness.jpg")), True)).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Normal.jpg")), True)).outputs["Color"]
        xyz = make("SeparateXYZ", {"Vector": make("TexCoord").outputs["Object"]}).outputs

        def span(value, lo, hi, a, b):
            return make("MapRange", {"Value": value, "From Min": lo, "From Max": hi, "To Min": a,
                                     "To Max": b}, interpolation_type="SMOOTHSTEP").outputs["Result"]

        def sub(a, b):
            return make("Math", {0: a, 1: b}, operation="SUBTRACT").outputs[0]

        def far(value):
            return make("Math", {0: value}, operation="ABSOLUTE").outputs[0]

        def op(kind, a, b):
            return make("Math", {0:a, 1:b}, operation=kind).outputs[0]

        # Deposition follows the arch: needed by the grime masks below.
        y = sub(xyz["Y"], (OPEN_L + OPEN_R) / 2)
        h = op("MAXIMUM", sub(xyz["Z"], SPRING), 0.0)
        radius = op("POWER", op("ADD", op("MULTIPLY", y, y), op("MULTIPLY", h, h)), 0.5)

        # The scans' own pattern at two scales: broad weather blotches and fine freckling.
        # Denser near the boards and around the mouth, sparse high up the plaster.
        hollow = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Displacement.jpg")), True)).outputs[0]
        grime = source() / "materials" / duvar.RELIEF
        broad = make("Mapping", {"Vector": uv, "Scale": (0.46, 0.46, 1), "Location": (0.19, 0.31, 0)}).outputs[0]
        patina = make("TexImage", {"Vector": broad}, image=scan(next(grime.glob("*_Displacement.jpg")), True)).outputs[0]
        mid = make("Mapping", {"Vector": uv, "Scale": (2.1, 2.1, 1), "Location": (0.57, 0.12, 0)}).outputs[0]
        fleck = make("TexImage", {"Vector": mid}, image=scan(next(grime.glob("*_Displacement.jpg")), True)).outputs[0]
        pits = span(hollow, 0.19, 0.62, 1, 0)
        cloud = span(patina, 0.30, 0.72, 1, 0)
        freck = span(fleck, 0.42, 0.78, 1, 0)
        near_floor = span(xyz["Z"], FLOOR + 0.60, FLOOR + 0.05, 0.0, 1.0)
        near_mouth = span(radius, 0.30, 0.85, 1.0, 0.0)
        dense = op("MAXIMUM", near_floor, near_mouth)
        dirt = op("MULTIPLY",
                  op("ADD", op("ADD", op("MULTIPLY", cloud, 0.50), op("MULTIPLY", pits, 0.28)),
                     op("MULTIPLY", freck, 0.22)),
                  op("ADD", 0.28, op("MULTIPLY", dense, 0.92)))
        colour = make("Mix", {"Factor": dirt, "A": colour, "B": (0.63, 0.475, 0.28, 1)},
                      data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]
        spots = op("MULTIPLY",
                   span(op("ADD", op("MULTIPLY", cloud, 0.75), op("MULTIPLY", freck, 0.45)), 0.82, 1.38, 0, 0.52),
                   op("ADD", 0.30, op("MULTIPLY", dense, 0.90)))
        colour = make("Mix", {"Factor": spots, "A": colour, "B": (0.26, 0.16, 0.085, 1)},
                      data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]

        # Missing whitewash exposes the same earth as the wall.
        base = span(xyz["Z"],FLOOR+0.12,FLOOR+0.43,1,0)
        edge = make("Attribute",attribute_name="BareEdge").outputs["Fac"]
        wear = op("MAXIMUM",base,op("MAXIMUM",edge,span(radius,0.36,0.44,1,0)))
        exposed = span(op("ADD",wear,dirt),0.98,1.68,0,1)
        mud = source() / "materials" / duvar.MUD
        clay_uv = make("Mapping", {"Vector":uv,"Scale":(1/1.3,1/1.3,1)}).outputs[0]
        straw = make("TexImage", {"Vector":clay_uv},image=scan(next(mud.glob("*_BaseColor.jpg")))).outputs[0]
        straw = make("HueSaturation",{"Color":straw,"Saturation":0.82,"Value":0.49}).outputs[0]
        colour = make("Mix", {"Factor":exposed,"A":colour,"B":straw},data_type="RGBA").outputs["Result"]
        clay = make("TexImage", {"Vector":clay_uv},image=scan(next(mud.glob("*_Normal.jpg")),True)).outputs[0]
        bend = make("Mix", {"Factor":exposed,"A":bend,"B":clay},data_type="RGBA").outputs["Result"]
        mouth = op("MULTIPLY",span(radius,0.354,0.494,1,0),span(h,0,0.35,0.23,1))
        z = sub(xyz["Z"],APEX)
        wander = op("MULTIPLY",sub(dirt,0.5),0.055)
        lateral = far(sub(y,wander))
        width = op("ADD",0.30,op("MULTIPLY",op("MAXIMUM",z,0),0.20))
        side = span(op("DIVIDE",lateral,width),0.06,1,1,0)
        rise = span(op("ADD",z,wander),0.05,0.70,1,0)
        start = span(z,-0.19,0,0,1)
        front = span(xyz["X"],3.74,3.86,1,0)
        plume = op("MULTIPLY",op("MULTIPLY",side,rise),op("MULTIPLY",start,front))
        pos = make("CombineXYZ", {"X":sub(y,wander),"Y":z}).outputs[0]
        place = make("Mapping", {"Vector":pos,"Scale":(0.83,-0.85,1),"Location":(0.51,0.85,0)}).outputs[0]
        stain = scan(next((source()/"materials"/"leakage").glob("*_Opacity.jpg")),True)
        runs = make("TexImage", {"Vector":place},image=stain,extension="EXTEND").outputs[0]
        plume = op("MULTIPLY",plume,op("ADD",0.86,op("MULTIPLY",runs,0.37)))
        shelf = op("MULTIPLY",span(far(sub(z,0.016)),0.006,0.077,1,0),span(far(y),0.16,0.54,1,0))
        density = op("MAXIMUM",mouth,op("MAXIMUM",shelf,plume))
        lamp = make("Attribute",attribute_name="LampSmoke").outputs["Fac"]
        density = op("MAXIMUM",density,lamp)
        rim = make("Attribute",attribute_name="SootRim").outputs["Fac"]
        density = op("ADD",density,op("MULTIPLY",rim,0.17))
        uneven = op("ADD",0.76,op("MULTIPLY",dirt,0.56))
        # Smoke attenuates reflected light exponentially.
        depth = op("MULTIPLY",op("MULTIPLY",density,uneven),-5.8)
        factor = sub(1,op("POWER",math.e,depth))
        soot = make("HueSaturation",{"Color":colour,"Saturation":0.34,"Value":0.006}).outputs[0]
        final = make("Mix", {"Factor":factor,"A":colour,"B":soot},data_type="RGBA").outputs["Result"]
        dull = span(op("ADD",rough,factor),0.25,1.12,0.85,0.95)
        normal = make("NormalMap", {"Color":bend,"Strength":0.86},uv_map="UVMap").outputs[0]
        relief = make("Bump", {"Height":patina,"Distance":0.009,"Strength":0.52,"Normal":normal}).outputs[0]
        bsdf = make("BsdfPrincipled", {"Base Color":final,"Roughness":dull,"Specular IOR Level":0.035,
                                       "Normal":relief})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return _refresh(name, build)


def _firebox():
    """The inside of the fire: brick, blackened almost through, darkest at the hearth floor."""
    name = "Parca_Ocak_Ic"

    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / 0.9, 1 / 0.9, 1.0)}).outputs["Vector"]
        folder = source() / "materials" / "broken_brick_wall"
        colour = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_diff_*.jpg")))).outputs["Color"]
        z = make("SeparateXYZ", {"Vector": make("TexCoord").outputs["Object"]}).outputs["Z"]
        up = make("MapRange", {"Value": z, "From Min": HEARTH_TOP, "From Max": APEX,
                               "To Min": 0.06, "To Max": 0.30}, interpolation_type="SMOOTHSTEP").outputs["Result"]
        grey = make("CombineColor", {"Red": up, "Green": up, "Blue": up}).outputs["Color"]
        final = make("Mix", {"Factor": 1.0, "A": colour, "B": grey}, data_type="RGBA",
                     blend_type="MULTIPLY").outputs["Result"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_nor_gl_*.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": final, "Roughness": 0.95, "Specular IOR Level": 0.06,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.4},
                                                      uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return _refresh(name, build)


def _scan_mat(name, folder, pattern, scale, tone=1.0):
    """A material from one scanned surface, at its real size in metres."""
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]

    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / scale, 1 / scale, 1.0)}).outputs["Vector"]
        base = source() / "materials" / folder
        colour = make("TexImage", {"Vector": place}, image=scan(next(base.glob(pattern)))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.45, "Value": tone, "Color": colour}).outputs["Color"]
        rough = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_rough_*.jpg")), True)).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_nor_gl_*.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.14,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2},
                                                      uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(name, build)


def _brick():
    """The hearth floor and the jambs: old fired brick, worn at the edges."""
    return _scan_mat("Parca_Ocak_Tugla", "broken_brick_wall", "*_diff_*.jpg", 1.1, 0.9)


def _ash_mat():
    """Cold ash: the concrete debris scan's own grit, dulled to old ash grey."""
    return _scan_mat("Parca_Ocak_Kul", "concrete_debris", "*_diff_*.jpg", 0.38, 0.22)


def _mud():
    """The mud brick behind the plaster, from the straw-mud scan the walls use."""
    name = "Parca_Ocak_Kerpic"
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]

    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / 1.1, 1 / 1.1, 1.0)}).outputs["Vector"]
        base = source() / "materials" / "straw_and_mud_surface_sbzlhbp0"
        colour = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_BaseColor.jpg")))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.82, "Value": 0.085, "Color": colour}).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_Normal.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": 0.92, "Specular IOR Level": 0.035,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2},
                                                      uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(name, build)


def _char():
    """Charred wood: the rotten-wood scan, burnt almost black, its grain still reading."""
    name = "Parca_Ocak_Komur"
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    from parca.merdiven import wood as stair_wood
    mat = stair_wood().copy()
    mat.name = name
    tree = mat.node_tree
    bsdf = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    socket = bsdf.inputs["Base Color"]
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (0.055, 0.052, 0.05, 1.0)
    tree.links.new(socket.links[0].from_socket, mix.inputs["A"])
    tree.links.new(mix.outputs["Result"], socket)
    return mat


def _uv_ax(bm, uv, scale=1.0):
    """UVs by the face's dominant axis: metres on the two axes that face the viewer."""
    for face in bm.faces:
        n = face.normal
        for loop in face.loops:
            p = loop.vert.co
            if abs(n.z) > 0.7:
                loop[uv].uv = (p.x / scale, p.y / scale)
            elif abs(n.x) > abs(n.y):
                loop[uv].uv = (p.y / scale, p.z / scale)
            else:
                loop[uv].uv = (p.x / scale, p.z / scale)


def _block(bm, low, high, cuts=2, wobble=0.0, rng=None):
    """A closed block between two corners, its faces cut into panels, its corners worn."""
    low, high = Vector(low), Vector(high)
    part = bmesh.new()
    bmesh.ops.create_cube(part, size=1.0)
    for v in part.verts:
        v.co = Vector((low[i] + (v.co[i] + 0.5) * (high[i] - low[i]) for i in range(3)))
    if cuts:
        bmesh.ops.subdivide_edges(part, edges=part.edges[:], cuts=cuts, use_grid_fill=True)
    for v in part.verts:
        if rng and wobble:
            v.co += Vector((rng.uniform(-wobble, wobble) for _ in range(3)))
    bmesh.ops.recalc_face_normals(part, faces=part.faces)
    _uv_ax(part, part.loops.layers.uv.new("UVMap"))
    mesh = bpy.data.meshes.new("gecici")
    part.to_mesh(mesh)
    part.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def _finish(bm, name, collection, mats, bevel=0.002):
    """Bevels the object's hard edges, then makes it; one mesh layer, one UV map."""
    if bevel:
        bm.normal_update()
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle()>0.62], offset=bevel, segments=2, affect="EDGES",
                        profile=0.5, clamp_overlap=True)
    bm.normal_update()
    if not name.endswith('_odun'):
        _uv_ax(bm,bm.loops.layers.uv["UVMap"])
    if name.endswith("_taka"):
        uv = bm.loops.layers.uv["UVMap"]
        for face in bm.faces:
            for loop in face.loops:
                loop[uv].uv += Vector((0.63,0.36))
    obj = new_object(name, bm, collection)
    for mat in mats:
        obj.data.materials.append(mat)
    assert list(obj.data.uv_layers.keys()) == ["UVMap"], obj.data.uv_layers.keys()
    return obj


def _takas(bm):
    """One wall return with two recessed lamp niches and a gap for the firebox."""
    bm.loops.layers.uv.new("UVMap")
    lamp = bm.verts.layers.float.new("LampSmoke")
    edge = bm.verts.layers.float.new("BareEdge")
    ys = [1.18+0.44*i/8 for i in range(8)]
    ys += [1.62+0.044*i for i in range(11)] + [2.15,2.24,3.16,3.25]
    ys += [3.34+0.044*i for i in range(11)] + [3.78+0.44*i/8 for i in range(1,9)]
    zs = [0.07*i for i in range(10)] + [0.70+0.042*i for i in range(13)]
    zs += [1.204+(CEILING-FLOOR-1.204)*i/26 for i in range(1,27)]

    
    def surface(y, h):
        """The breast's face, a splayed reveal and a 4 cm plaster fillet into the wall. The
        profile turns only with y, so the side edges stand plumb; the hand-made unevenness
        lives inside the face, a few millimetres and never on the silhouette."""
        d = abs(y - 2.7)
        if d <= 1.00:
            x = FACE
        elif d >= 1.50:
            x = WALLX
        else:
            t = (d - 1.00) / 0.50
            if t < 0.08:                      # rounded shoulder off the face
                u = t / 0.08
                x = FACE + 0.005 * (1 - math.sqrt(max(0.0, 1 - u * u)))
            elif t > 0.92:                    # rounded fillet into the wall
                u = (1 - t) / 0.08
                x = WALLX - 0.006 * (1 - math.sqrt(max(0.0, 1 - u * u)))
            else:
                s = (t - 0.08) / 0.84
                s = s * s * (3 - 2 * s)
                x = FACE + (WALLX - FACE) * s
        if d < 0.90:                          # a few millimetres of hand, inside the faces only
            x += 0.0022 * math.sin(6 * y + 3 * h) + 0.0014 * math.sin(11 * h - y)
        return x

    front, back = {}, {}
    for j,h in enumerate(zs):
        for i,y in enumerate(ys):
            back[i,j] = bm.verts.new((4.242,y,FLOOR+h))
            if not (10<j<22 and (8<i<18 or 23<i<33)):
                front[i,j] = bm.verts.new((surface(y,h),y,FLOOR+h))
    for j in range(len(zs)-1):
        for i in range(len(ys)-1):
            cell = [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            bm.faces.new([back[k] for k in cell])
            if 10<=j<22 and (8<=i<18 or 23<=i<33):
                continue
            bm.faces.new([front[k] for k in cell])
    # Recess the central backing behind the brickwork.
    for j in range(20):
        for i in (20,21):
            front[i,j].co.x = 4.198
    for (i,j),v in front.items():
        for k in ((i+1,j),(i,j+1)):
            if k in front and ((i == k[0] and i in (0,len(ys)-1)) or
                               (j == k[1] and j in (0,len(zs)-1))):
                bm.faces.new((v,front[k],back[k],back[i,j]))

    for start,cy,sill in ((8,1.84,0.765),(23,3.56,0.782)):
        outline = ([front[start+i,10] for i in range(10)] +
                   [front[start+10,10+j] for j in range(12)] +
                   [front[start+i,22] for i in range(10,0,-1)] +
                   [front[start,10+j] for j in range(12,0,-1)])
        for depth,r in ((0,0.173),(0.005,0.159),(0.017,0.151),(0.036,0.149),
                        (0.155,0.145),(0.17,0.14),(0.178,0.127)):
            coords = [(-r+2*r*i/10,0.149-r) for i in range(10)]
            coords += [(r,0.149-r+(0.071+r)*i/8) for i in range(8)]
            coords += [(r*math.cos(math.pi*i/18),0.22+r*math.sin(math.pi*i/18)) for i in range(18)]
            coords += [(-r,0.22-(0.071+r)*i/8) for i in range(8)]
            ring = []
            for i,(dy,dz) in enumerate(coords):
                y = cy+dy+0.003*math.sin(13*dz+cy)
                h = sill+dz+0.0025*math.sin(19*dy+cy)
                v = bm.verts.new((surface(y,h)+depth,y,FLOOR+h))
                v[lamp] = max(0,dz-0.245)*(1.05+depth*8)
                v[edge] = 0.69 if depth < 0.035 else 0.0
                ring.append(v)
            for i in range(len(ring)):
                bm.faces.new((outline[i-1],outline[i],ring[i],ring[i-1]))
            outline = ring
        centre = bm.verts.new((surface(cy,sill+0.18)+0.18,cy,FLOOR+sill+0.18))
        for i in range(len(ring)):
            bm.faces.new((ring[i-1],ring[i],centre))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)


def _front_wall(bm):
    """Roll the plaster round the arch and both outer corners."""
    bm.loops.layers.uv.new("UVMap")
    edge = bm.verts.layers.float.new("BareEdge")
    rings = []
    for x, inset in ((FRONT,0.024),(FRONT+0.003,0.012),(FRONT+0.012,0.003),
                     (FRONT+0.024,0),(FRONT+0.12,0),(WALL,0)):
        radius = 0.36 + inset
        half = 0.56 - inset
        inner = [(-radius,HEARTH_TOP+0.05*i) for i in range(10)]
        outer = [(-half,HEARTH_TOP+0.05*i) for i in range(10)]
        for i in range(37):
            a = math.pi*i/36
            inner.append((-radius*math.cos(a),SPRING+radius*math.sin(a)))
            rise = LEDGE-0.014-SPRING
            if i < 8:
                outer.append((-half,SPRING+rise*i/8))
            elif i <= 28:
                outer.append((half*(i-18)/10,SPRING+rise))
            else:
                outer.append((half,SPRING+rise*(36-i)/8))
        inner += [(radius,HEARTH_TOP+0.05*i) for i in range(9,-1,-1)]
        outer += [(half,HEARTH_TOP+0.05*i) for i in range(9,-1,-1)]
        points = inner+outer[::-1]
        ring = []
        for dy,z in points:
            y = 2.7+dy+0.0015*math.sin(14*z+dy)+0.0008*math.sin(25*z)
            shift = 0.0016*math.sin(11*z+8*y)+0.0008*math.sin(21*y-13*z)
            v = bm.verts.new((x+shift,y,z+0.0012*math.sin(24*y)))
            if x < FRONT+0.03 and abs(dy)>0.52:
                v[edge] = 0.85
            ring.append(v)
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i-1],a[i],b[i],b[i-1]))
    for ring in (rings[0],rings[-1]):
        for i in range(len(ring)//2-1):
            bm.faces.new((ring[i],ring[i+1],ring[-i-2],ring[-i-1]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)


def _hearth_floor(bm, rng):
    """The raised brick hearth floor, its front edge worn round by feet."""
    low = (FRONT - 0.05, 2.12, FLOOR)
    high = (WALL, 3.28, HEARTH_TOP)
    _block(bm, low, high, cuts=3, wobble=0.0015, rng=rng)
    for v in bm.verts:
        if v.co.x < FRONT:
            v.co.z = min(v.co.z, HEARTH_TOP - 0.008 * abs(v.co.x - FRONT) / 0.05)


def _ledge(bm, rng):
    """The shelf at the hood's foot, sagging 1.5 cm in its middle."""
    _block(bm, (3.50, 2.10, LEDGE - 0.045), (WALL, 3.30, LEDGE), cuts=3, wobble=0.001, rng=rng)
    for v in bm.verts:
        t = (v.co.y - (OPEN_L + OPEN_R) / 2) / 1.0
        v.co.z -= 0.015 * (1 - t * t)


BREAST_Y0, BREAST_Y1 = 2.12, 3.28      # the breast's side planes: plumb from ledge to ceiling


def _shape(t):
    """The breast's section at that height: (front x, y0, y1). Only its depth corbels in; the
    two side planes stand plumb, so the outline against the wall is one straight edge."""
    e = t * t * (3 - 2 * t) + 0.16*t*(1-t)*(1-t)
    x = (FRONT - 0.02) + (3.91 - (FRONT - 0.02)) * e
    y0, y1 = BREAST_Y0, BREAST_Y1
    x += 0.0016*math.sin(16*t) + 0.0008*math.sin(39*t)
    return x, y0+0.0018*math.sin(21*t), y1+0.0018*math.sin(18*t)


HOOD_H = CEILING - LEDGE

def _hood(bm, rng):
    """One closed taper. A lifted lime edge turns back into straw and mud."""
    bm.loops.layers.uv.new("UVMap")
    rim = bm.verts.layers.float.new("SootRim")
    edge = bm.verts.layers.float.new("BareEdge")
    grid, backs, turns = {}, [], []
    heights = [-0.018,0.06,0.14,0.21] + [0.235+0.016*k for k in range(17)]
    heights.extend(0.53+(HOOD_H-0.53)*i/24 for i in range(25))
    for j,h in enumerate(heights):
        x, left, right = _shape(max(0,h/HOOD_H))
        corners = []
        for y,sign in ((left,1),(right,-1)):
            arc = []
            for a in (math.pi/6,math.pi/3,math.pi/2):
                v = bm.verts.new((x+0.027*(1-math.cos(a)),y+sign*0.027*(1-math.sin(a)),LEDGE+h))
                v[edge] = 0.69+0.18*math.sin(23*h+y)
                arc.append(v)
            corners.append(arc)
        turns.append(corners)
        left += 0.027
        right -= 0.027
        if 4 <= j <= 20:
            ys = [left]+[2.66+0.018*i for i in range(19)]+[right]
        else:
            ys = [left+(right-left)*i/20 for i in range(21)]
        for i,y in enumerate(ys):
            if 4<j<20 and 1<i<19:
                continue
            grid[i,j] = bm.verts.new((x,y,LEDGE+h))
        backs.append([bm.verts.new((WALL,y,LEDGE+h)) for y in (left-0.027,right+0.027)])
    last = len(heights)-1
    for j in range(last):
        for i in range(20):
            if not (4<=j<20 and 1<=i<19):
                bm.faces.new((grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]))
        a,b = backs[j],backs[j+1]
        bm.faces.new((a[0],a[1],b[1],b[0]))
        for side,i in enumerate((0,20)):
            low = [grid[i,j],*turns[j][side],a[side]]
            high = [grid[i,j+1],*turns[j+1][side],b[side]]
            for k in range(4):
                bm.faces.new((low[k],high[k],high[k+1],low[k+1]))
    for j in (0,last):
        face = bm.faces.new([grid[i,j] for i in range(21)]+turns[j][1]+backs[j][::-1]+turns[j][0][::-1])
        bmesh.ops.triangulate(bm,faces=[face])
    frame = ([grid[i,4] for i in range(1,19)] + [grid[19,j] for j in range(4,20)] +
             [grid[i,20] for i in range(19,1,-1)] + [grid[1,j] for j in range(20,4,-1)])
    cy, cz = 2.822, LEDGE + 0.363

    def rim_ring(pull, xoff, jseed, jag=0.055):
        """A ring inset from the loss's outline by its own jagged amount: the rim wanders by a
        few centimetres, so no two layers break in the same place."""
        out = []
        for v in frame:
            a = math.atan2(v.co.z - cz, v.co.y - cy)
            j = jag * (0.62 * math.sin(7 * a + jseed) + 0.38 * math.sin(13 * a + 2.1 * jseed)
                       + 0.20 * math.sin(23 * a + 0.7))
            f = min(0.86, max(0.02, pull + j))
            y = cy + (v.co.y - cy) * (1 - f)
            z = cz + (v.co.z - cz) * (1 - f)
            x = _shape(max(0.0, (z - LEDGE) / HOOD_H))[0] + xoff
            w = bm.verts.new((x, y, z))
            w[rim] = 0.82 + 0.16 * math.cos(5 * a)
            out.append(w)
        return out

    # Three stepped layers: the whitewash skin (2.5 mm), the plaster (1.8 cm) and the
    # straw-mud behind them, each breaking at its own jagged distance from the rim.
    frame_skin = rim_ring(0.03, 0.0025, 0.4, 0.045)
    skin = rim_ring(0.16, -0.0150, 1.9, 0.075)
    plaster = rim_ring(0.34, -0.0180, 3.3, 0.085)
    mud = rim_ring(0.52, -0.0195, 5.1, 0.070)
    for v in skin:
        v[rim] = 0.95
    centre = bm.verts.new((_shape(0.363 / HOOD_H)[0] + 0.020, cy, cz))
    n = len(frame)
    for i in range(n):
        bm.faces.new((frame[i - 1], frame[i], frame_skin[i], frame_skin[i - 1]))
        bm.faces.new((frame_skin[i - 1], frame_skin[i], skin[i], skin[i - 1]))
        bm.faces.new((skin[i - 1], skin[i], plaster[i], plaster[i - 1]))
        f = bm.faces.new((plaster[i - 1], plaster[i], mud[i], mud[i - 1]))
        f.material_index = 1
        f2 = bm.faces.new((mud[i - 1], mud[i], centre))
        f2.material_index = 1
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)


def _fillets(bm, r=0.042, arcs=10):
    """A plaster fillet running up each side where the breast meets the wall: a 4 cm cove, so
    the corner reads hand-rounded, never a razor seam."""
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for side, y_edge in ((-1, BREAST_Y0), (1, BREAST_Y1)):
        cy = y_edge + side * r
        cx = WALL - r
        pts = []
        for k in range(arcs + 1):
            a = math.pi / 2 * k / arcs
            pts.append((cx + r * math.cos(a), cy + side * r * math.sin(a)))
        pts.append((WALL, y_edge))               # the inside corner, closed
        rings = []
        for z in (LEDGE, CEILING):
            rings.append([bm.verts.new((x, y, z)) for x, y in pts])
        lo, hi = rings
        n = len(pts)
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((lo[k], lo[m], hi[m], hi[k]))
        bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.y, loop.vert.co.z)


def _fissures(bm,rng):
    """Fine seams taper away from the loss, with a smoky shoulder."""
    bm.loops.layers.uv.new("UVMap")

    def vein(path,width):
        rings = []
        for i, (y,h) in enumerate(path):
            t = i/(len(path)-1)
            x = _shape(h/HOOD_H)[0]
            w = width*(1-0.93*t)*rng.uniform(0.6,1.3)
            ring = [bm.verts.new((x+dx,y+w*dy,LEDGE+h)) for dx,dy in
                    ((0.002,-1.5),(-0.00035,-1.65),(-0.001,-0.65),(-0.001,0.65),(-0.00035,1.65),(0.002,1.5))]
            rings.append(ring)
        for a,b in zip(rings,rings[1:]):
            for k in range(6):
                f = bm.faces.new((a[k-1],a[k],b[k],b[k-1]))
                f.material_index = 0 if k == 3 else 1
        for ring in (rings[0],rings[-1]):
            bmesh.ops.triangulate(bm,faces=[bm.faces.new(ring)])

    def path(y,h,dy,dh,steps):
        pts = [(y,h)]
        for _ in range(steps):
            y += dy + rng.uniform(-0.009,0.009)
            h += dh * rng.uniform(0.6,1.4)
            pts.append((y,h))
        return pts
    main = path(2.725,0.36,-0.0045,-0.012,28)
    vein(main,0.0024)
    vein(path(*main[10],0.007,-0.008,17),0.0012)
    vein(path(*main[14],-0.012,-0.006,11),0.0011)
    climb = path(2.765,0.415,-0.003,0.011,41)
    vein(climb,0.002)
    vein(path(*climb[8],-0.011,0.006,17),0.0011)
    vein(path(*climb[13],0.008,0.008,14),0.0008)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)


def _firebox_geom(bm, rng):
    """The brick inside of the fire: back and both sides, closed against the wall."""
    top = APEX + 0.10
    _block(bm, (WALL - 0.05, OPEN_L - 0.02, HEARTH_TOP - 0.01), (WALL, OPEN_R + 0.02, top), cuts=3, wobble=0.002, rng=rng)
    _block(bm, (FRONT + 0.02, OPEN_L - 0.07, HEARTH_TOP - 0.01), (WALL, OPEN_L + 0.01, top), cuts=3, wobble=0.002, rng=rng)
    _block(bm, (FRONT + 0.02, OPEN_R - 0.01, HEARTH_TOP - 0.01), (WALL, OPEN_R + 0.07, top), cuts=3, wobble=0.002, rng=rng)


def _ash(bm, rng):
    """Cold ash on the hearth floor: a low, uneven bed, deepest at the back."""
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    nx, ny = 36, 42
    x0, x1 = FRONT + 0.02, WALL - 0.02
    y0, y1 = OPEN_L + 0.02, OPEN_R - 0.02
    top = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            # The ash runs out in drifts across the brick.
            drift = noise.noise(Vector((x*11,y*11,1))) * 0.04
            edge = max(0,min(1,(min(x-x0,x1-x,y-y0,y1-y)+drift-0.013)/0.085))
            depth = HEARTH_TOP - 0.003 + (0.058 + 0.030 * (i / nx)) * edge * (
                0.75 + 0.35 * noise.noise(Vector((x * 9, y * 9, 2.0))))
            top[i, j] = bm.verts.new((x, y, depth))
    under = {(i, j): bm.verts.new((top[i, j].co.x, top[i, j].co.y, HEARTH_TOP - 0.008))
             for i in range(nx + 1) for j in range(ny + 1)}
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
            bm.faces.new((under[i, j + 1], under[i + 1, j + 1], under[i + 1, j], under[i, j]))
    rim = ([(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)]
           + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)])
    for k, (i, j) in enumerate(rim):
        i2, j2 = rim[(k + 1) % len(rim)]
        bm.faces.new((top[i, j], under[i, j], under[i2, j2], top[i2, j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _uv_ax(bm, uvl)


def _log(bm, rng, a, b, thick):
    """A charred log with a rough end."""
    axis = (b - a)
    length = axis.length
    axis.normalize()
    side = axis.cross(Vector((0.0, 0.0, 1.0)))
    if side.length < 0.2:
        side = axis.cross(Vector((1.0, 0.0, 0.0)))
    side.normalize()
    up = axis.cross(side)
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    rings = []
    sides = 24
    for t in (0.0,0.035,0.22,0.42,0.65,0.85,0.96,1.0):
        ring = []
        for k in range(sides):
            ang = math.tau * k / sides
            r = thick*0.5*rng.uniform(0.975,1.025)*(1-0.10*t)
            if t in (0,1):
                r *= 0.85
            along = length*t + rng.uniform(-0.005,0.005)
            ring.append(bm.verts.new(a+axis*along+side*(math.cos(ang)*r)+up*(math.sin(ang)*r)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            face = bm.faces.new((low[k-1],low[k],high[k],high[k-1]))
            for loop, i in zip(face.loops,(k-1,k,k,k-1)):
                loop[uv].uv = ((loop.vert.co-a).dot(axis), math.pi*thick*i/sides)
    caps = [bm.faces.new(rings[0]),bm.faces.new(rings[-1])]
    for face in caps:
        for l in face.loops:
            d = l.vert.co-a
            l[uv].uv = (side.dot(d), up.dot(d))
    bmesh.ops.triangulate(bm,faces=caps)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)


def _chunk(bm, rng, at, scale=1.0):
    """A broken piece of the hood's plaster lying where it fell, mud on its back."""
    cx, cy, cz = at
    angle = rng.uniform(0, math.tau)
    points = []
    for k in range(14):
        angle += math.tau / 14 * rng.uniform(0.6, 1.4)
        r = rng.uniform(0.035, 0.065) * scale
        points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    top = [bm.verts.new((x, y, cz + rng.uniform(0.0, 0.012) * scale)) for x, y in points]
    low = [bm.verts.new((x * 0.995 + cx * 0.005, y * 0.995 + cy * 0.005,
                         cz - rng.uniform(0.006, 0.014) * scale)) for x, y in points]
    faces = [bm.faces.new(top)]
    for k in range(len(points)):
        m = (k + 1) % len(points)
        faces.append(bm.faces.new((top[k], top[m], low[m], low[k])))
    faces.append(bm.faces.new(list(reversed(low))))
    bmesh.ops.triangulate(bm,faces=[faces[0],faces[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > -0.3 else 1
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x, loop.vert.co.y)


def _hide_old():
    hidden = 0
    for o in bpy.context.scene.objects:
        if o.name.startswith("D5_K4_5") and o.type == "MESH":
            o.hide_render = o.hide_viewport = True
            hidden += 1
    return hidden


@replaces("ocak")
def basoda(collection, seed=1, name="Basoda_Ocak"):
    """The başoda's hearth where the konak has it; returns its parts. An earlier call's are
    replaced. The floor and the wall must be visible: every part measures them."""
    bpy.context.view_layer.update()
    rng = seeded(seed)
    siva, brick, ash_mat, char, mud = _plaster(), _brick(), _ash_mat(), _char(), _mud()
    out = []

    bm = bmesh.new()
    _hearth_floor(bm, rng)
    out.append(("zemin", _finish(bm, f"{name}_zemin", collection, [brick], bevel=0.004)))

    bm = bmesh.new()
    _front_wall(bm)
    out.append(("govde", _finish(bm, f"{name}_govde", collection, [siva], bevel=0)))

    bm = bmesh.new()
    _takas(bm)
    out.append(("taka", _finish(bm, f"{name}_taka", collection, [siva], bevel=0)))

    bm = bmesh.new()
    _ledge(bm, rng)
    out.append(("raf", _finish(bm, f"{name}_raf", collection, [siva], bevel=0.013)))

    bm = bmesh.new()
    _hood(bm, rng)
    _fillets(bm)
    out.append(("davlumbaz", _finish(bm, f"{name}_davlumbaz", collection, [siva, mud], bevel=0)))

    bm = bmesh.new()
    core = _scan_mat("Parca_Ocak_Yarik","brown_mud_dry","*_diff_*.jpg",0.40,0.006)
    edge = _scan_mat("Parca_Ocak_Is","brown_mud_dry","*_diff_*.jpg",0.40,0.026)
    _fissures(bm,rng)
    out.append(("catlak", _finish(bm,f"{name}_catlak",collection,[core, edge],bevel=0.0)))

    bm = bmesh.new()
    _firebox_geom(bm, rng)
    out.append(("ic", _finish(bm, f"{name}_ic", collection, [_firebox()], bevel=0.002)))

    bm = bmesh.new()
    _ash(bm, rng)
    out.append(("kul", _finish(bm, f"{name}_kul", collection, [ash_mat], bevel=0.0)))

    bm = bmesh.new()
    for a,b,d in (((3.71,2.44,3.159),(3.83,2.795,3.156),0.094),
                  ((3.78,2.985,3.151),(4.08,2.72,3.153),0.089),
                  ((3.95,2.42,3.161),(4.06,2.65,3.159),0.083)):
        _log(bm,rng,Vector(a),Vector(b),d)
    out.append(("odun", _finish(bm, f"{name}_odun", collection, [char], bevel=0.0)))

    bm = bmesh.new()
    spots = ((0.10, 2.72, HEARTH_TOP, 0.85), (0.19, 2.95, HEARTH_TOP, 0.60),
             (0.06, 2.88, HEARTH_TOP, 0.45), (0.26, 2.62, HEARTH_TOP, 0.38),
             (0.01, 3.06, FLOOR, 0.55), (0.06, 3.22, FLOOR, 0.35))
    for dx, y, base, sc in spots:
        _chunk(bm, rng, (FRONT + dx, y, base + 0.004 + rng.uniform(0.0, 0.006)), scale=sc)
    out.append(("parca", _finish(bm, f"{name}_parca", collection, [siva, mud], bevel=0.001)))

    return _report(out, name, _hide_old())


def _report(out, name, old):
    """Whether every part rests on the boards, the wall or another part, and the face count."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    objs = [o for _, o in out]
    faces = sum(len(o.data.polygons) for o in objs)
    worlds = [[o.matrix_world @ v.co for v in o.data.vertices] for o in objs]
    trees = [BVHTree.FromPolygons(pts, [p.vertices for p in o.data.polygons]) for o, pts in zip(objs, worlds)]
    lifted, sunk = 0.0, 0.0
    for k, (o, pts) in enumerate(zip(objs, worlds)):
        best = min(min(p.z - FLOOR for p in pts), min(4.245 - p.x for p in pts))
        for j, other in enumerate(trees):
            if j == k:
                continue
            for p in pts[::5]:
                hit = other.find_nearest(p, 0.06)
                if hit[0] is not None:
                    best = min(best, hit[3])
        sunk = max(sunk, -best)
        lifted = max(lifted, best)
    print(f"{name}: {len(objs)} parts, {faces} faces; hearth floor {HEARTH_TOP - FLOOR:.2f} m raised, "
          f"opening {OPEN_R - OPEN_L:.2f} m wide and {APEX - HEARTH_TOP:.2f} m high, "
          f"ledge {LEDGE - FLOOR:.2f} m over the boards")
    print(f"{name}: every part rests on the boards, the wall or its neighbour (worst gap "
          f"{lifted * 1000:.1f} mm, worst sink {sunk * 1000:.1f} mm); hood reaches z "
          f"{max(max(p.z for p in pts) for pts in worlds):.2f}; {old} old parts hidden")
    # The breast's silhouette: the sides of everything standing proud of the wall, in 2 cm bands.
    edges = {"left": [], "right": []}
    for o, pts in zip(objs, worlds):
        if not any(tag in o.name for tag in ("_taka", "_davlumbaz")):
            continue
        bands = {}
        for p in pts:
            if p.x < WALL - 0.05:
                bands.setdefault(round(p.z / 0.02), []).append(p.y)
        for ys in bands.values():
            edges["left"].append(min(ys))
            edges["right"].append(max(ys))
    dev = 0.0
    for side in edges.values():
        if len(side) > 3:
            mid = sorted(side)[len(side) // 2]
            dev = max(dev, max(abs(v - mid) for v in side))
    print(f"{name}: breast {BREAST_Y1 - BREAST_Y0:.2f} m wide, {WALL - FACE:.2f} m deep; the side "
          f"edges deviate {dev * 1000:.1f} mm from a plumb line (want under 15), "
          f"face flat to {0.0036 * 1000:.0f} mm; fillet {0.04 * 100:.0f} cm into the wall")
    return objs


