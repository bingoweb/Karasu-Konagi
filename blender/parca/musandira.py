"""The built-in cupboard, with two panel doors and a split shelf."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca import duvar  # noqa: E402
from parca.sofa_sedir import _Group, _ground, TILE  # noqa: E402
from parca.ortak import material as scans_material, new_object, own, replaces, scan, seeded  # noqa: E402
from sahne.ortak import blur  # noqa: E402
from sahne.tarama import source  # noqa: E402

X0, X1 = 0.44, 2.17          # the cupboard's width, side to side
Y_FRONT = 4.86               # its face, in the room
Y_BACK = 5.30                # the wall behind it
NICHE = (1.22, 1.44)         # the open niche between the doors
DOOR_FACE = Y_FRONT - 0.045  # the doors stand proud of the carcass
HEIGHT = 2.01


def _timber(floor):
    """Flakes follow the grain. Water and smoke follow the room."""
    def build(make):
        def op(kind, a, b):
            return make("Math", {0:a, 1:b}, operation=kind).outputs[0]

        def span(v, lo, hi, a, b):
            return make("MapRange", {"Value":v, "From Min":lo, "From Max":hi, "To Min":a, "To Max":b},
                        interpolation_type="SMOOTHSTEP").outputs[0]

        def mix(factor, a, b, mode="MIX"):
            return make("Mix", {"Factor":factor, "A":a, "B":b}, data_type="RGBA", blend_type=mode).outputs["Result"]

        folder = source() / "materials" / "wood_peeling_paint_weathered"
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector":uv, "Scale":(2.65,2.65,1)}).outputs[0]

        def tex(kind):
            img = scan(next(folder.glob(f"*_{kind}_*.jpg")), kind != "diff")
            return make("TexImage", {"Vector":place}, image=img).outputs["Color"]

        wood = tex("diff")
        red, green, *_ = make("SeparateColor", {"Color":wood}).outputs
        flakes = span(op("SUBTRACT",red,green),0.016,0.066,0,1)
        # The scan has five vertical planks. Keep one strip per member.
        scale = 13 / (5*TILE)
        strip = make("Mapping", {"Vector":uv, "Scale":(scale,scale,1),
                                 "Rotation":(0,0,math.pi/2),"Location":(0.1,0,0)}).outputs[0]
        bare = scan(next((source() / "materials" / "grey_wood").glob("*_diff_*.jpg")))
        grain = make("TexImage", {"Vector":strip},image=bare).outputs[0]
        grey = make("HueSaturation", {"Color":grain,"Saturation":0.17,"Value":1.94}).outputs[0]
        # Restrict the paint's contrast. Only exposed wood carries long fibres.
        pigment = span(green,0.014,0.105,0,1)
        paint = mix(pigment,(0.089,0.118,0.098,1),(0.151,0.184,0.149,1))
        paint = mix(0.16,paint,grey)
        edge = make("Attribute",attribute_name="Rubbed").outputs["Fac"]
        worn = op("MAXIMUM",edge,op("MULTIPLY",flakes,0.76))
        base = mix(worn,paint,grey)
        pos = make("NewGeometry").outputs["Position"]
        z = make("SeparateXYZ", {"Vector":pos}).outputs["Z"]
        stain = scan(next((source() / "materials" / "leakage").glob("*_Opacity.jpg")), True)
        loc = make("Mapping", {"Vector":pos, "Scale":(1.2,1.2,1.9),
                               "Location":(0,0,0.07-floor*1.9)}).outputs[0]
        leak = make("TexImage", {"Vector":loc}, image=stain, projection="BOX", projection_blend=0.3).outputs[0]
        fine_loc = make("Mapping", {"Vector":pos,"Scale":(3.5,3.5,3.0),"Rotation":(0.3,0.5,0)}).outputs[0]
        fine = make("TexImage", {"Vector":fine_loc},image=stain,projection="BOX",projection_blend=0.35).outputs[0]
        patch = span(op("ADD",leak,fine),0.04,1.18,0.48,0.96)
        damp = op("MULTIPLY", span(z, floor+0.15, floor+0.40, 1, 0), patch)
        base = mix(damp, base, (0.082,0.105,0.052,1), "MULTIPLY")
        top = op("ADD",z,op("MULTIPLY",patch,0.076))
        smoke = span(top, floor+HEIGHT-0.35, floor+HEIGHT-0.055, 0, 0.98)
        base = mix(smoke, base, (0.055,0.042,0.031,1), "MULTIPLY")
        normal = make("NormalMap", {"Color":tex("nor_gl"), "Strength":0.47}, uv_map="UVMap").outputs[0]
        bsdf = make("BsdfPrincipled", {"Base Color":base, "Normal":normal,
                                       "Specular IOR Level":0.11, "Roughness":span(tex("rough"),0,1,0.66,0.92)})
        make("OutputMaterial", {"Surface":bsdf.outputs[0]})
    return scans_material("Parca_Musandira_Boya", build)


def _iron():
    """The hinges: old rusted iron, dull and dark."""
    name = "Parca_Musandira_Demir"
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]

    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / 0.4, 1 / 0.4, 1.0)}).outputs["Vector"]
        base = source() / "materials" / "rusty_metal_04"
        colour = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_diff_*.jpg")))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.4, "Value": 0.5, "Color": colour}).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(base.glob("*_nor_gl_*.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": 0.72, "Metallic": 0.5,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2},
                                                      uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(name, build)


def _along(a, b, up=Vector((1.0, 0.0, 0.0)), roll=0.0):
    """A frame at a whose +Z points to b; its local X stays as close to up as it can."""
    z = (b - a).normalized()
    x = (up - z * up.dot(z))
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    frame = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return Matrix.Translation(a) @ frame @ Matrix.Rotation(roll, 4, "Z")


def _member(group, low, high, width, depth, grain="z", shape=None, rub=0.0, **how):
    """One timber between two world corners: the grain along the longer axis it is asked for.
    width: across the grain on the face; depth: the board's thickness."""
    low, high = Vector(low), Vector(high)
    if grain == "z":
        up = Vector((1.0, 0.0, 0.0))
    elif grain == "x":
        up = Vector((0.0, 0.0, 1.0))
    else:
        up = Vector((1.0, 0.0, 0.0))
    length = (high - low).length
    how.setdefault("step", 0.05)
    how.setdefault("wear", 0.005)
    how.setdefault("bow", 0.0015)
    how.setdefault("twist_deg", 0.6)
    bm = group.bm
    wear = bm.loops.layers.float.get("Rubbed") or bm.loops.layers.float.new("Rubbed")
    first = len(bm.faces)
    group.add(_along(low, high, up=up), width, depth, length, shape=shape, **how)
    bm.faces.ensure_lookup_table()
    for face in bm.faces[first:]:
        face.normal_update()
        arris = max(abs(c) for c in face.normal) < 0.965
        for loop in face.loops:
            loop[wear] = 0.94 if arris else rub


def _floor_z():
    boards = [o for o in bpy.context.scene.objects if o.type == "MESH"
              and o.name.startswith("D5_K4_8_Board") and o.visible_get()]
    height = _ground(boards)
    samples = [height(x,5.06) for x in (X0+0.04, X1-0.04, (X0+X1)/2)]
    return min((z for z in samples if z is not None), default=2.98)


def _hide_old():
    hidden = 0
    for o in bpy.context.scene.objects:
        if o.name.startswith("D5_K4_2") and o.type == "MESH":
            o.hide_render = o.hide_viewport = True
            hidden += 1
    return hidden


def _door(rng, width, height, split=0.0):
    """Mortised frame with two sunken fields."""
    group = _Group(rng)
    stile, rail = 0.098, 0.102
    for x in (stile/2, width-stile/2):
        _member(group, (x,0.021,0), (x,0.021,height), stile, 0.042)
    mid = height * 0.46
    for z in (rail/2, mid, height-rail/2):
        _member(group, (stile,0.021,z), (width-stile,0.021,z), rail, 0.042, "x",
                rub=0.72 if z == rail/2 else 0.0)
    grip = stile/2 if split else width-stile/2
    for z in (mid+0.04,mid+0.15):
        _member(group,(grip,0.004,z),(grip,-0.036,z),0.025,0.022,"y",rub=1)
    _member(group,(grip,-0.039,mid+0.025),(grip,-0.039,mid+0.165),0.024,0.019,rub=1)
    for i, (lo, hi) in enumerate(((rail,mid-rail/2), (mid+rail/2,height-rail))):
        cut = stile + (width-2*stile) * (split if split and i else 0.5)
        gap = 0.004 if split and i else 0.0006
        for a,b in ((stile-0.005,cut-gap),(cut+gap,width-stile+0.005)):
            x = (a+b)/2
            start = len(group.bm.faces)
            _member(group, (x,0.033,lo-0.004), (x,0.033,hi+0.004), b-a, 0.019,
                    wear=0.002, bow=0.002)
            group.bm.faces.ensure_lookup_table()
            for f in group.bm.faces[start:]:
                f.material_index = 1
        for x in (stile+0.006,width-stile-0.006):
            _member(group,(x,0.015,lo),(x,0.015,hi),0.014,0.020,wear=0.003,bow=0)
        for z in (lo+0.006,hi-0.006):
            _member(group,(stile,0.015,z),(width-stile,0.015,z),0.014,0.020,"x",wear=0.003,bow=0)
    return group


def _plastered(collection, name, floor, seed, head=False):
    """Fold the room's plaster relief round a solid return and over the cornice."""
    key = name + ("_alin" if head else "_donus")
    x0 = 0.39 if head else X1-0.006
    x1 = X1 + 0.122
    y0, y1 = DOOR_FACE+0.008, 5.53
    z0 = floor+HEIGHT+0.006 if head else floor-0.008
    z1 = 6.09 if head else floor+HEIGHT+0.006
    w, d, h = x1-x0, y1-y0, z1-z0
    shift = (seed*0.737 + (0.37 if head else 0)) % 2
    losses = () if head else ((w+0.12,0.095,0.105,0.128),(0.065,0.035,0.053,0.067))
    cracks = (((1.78,0.0),(1.48,0.72)),) if head else (
        ((w+0.31,h),(w+0.12,h-0.71)), ((w+0.12,0.12),(w+0.35,0.68)))
    level, _, lime, mud, damp = duvar._relief(w+d,h,(),losses,cracks,(),shift)
    if head:
        damp *= 0.45
    field = blur(level,0.008/duvar.TEXEL)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows = []
    radius = 0.004
    # Arc between the front and side. The other two faces meet the case and wall.
    path = [(t,x0+t,y0,0,-1) for t in np.linspace(0,w-radius,round(w/0.014)+1)]
    for a in (math.pi/4,math.pi/2):
        sn, cs = math.sin(a), math.cos(a)
        path.append((w+radius*(sn-cs),x1-radius*(1-sn),y0+radius*(1-cs),sn,-cs))
    path.extend((w+t,x1,y0+t,1,0) for t in np.linspace(radius,d,round(d/0.014)+1)[1:])
    for z in np.linspace(0,h,round(h/0.014)+1):
        row = []
        for s,x,y,nx,ny in path:
            offset = field[min(round(z/duvar.TEXEL),field.shape[0]-1),
                           min(round(s/duvar.TEXEL),field.shape[1]-1)]
            offset *= min(1,abs(s-w)/0.055,s/0.028,(w+d-s)/0.035)
            row.append(bm.verts.new((x+nx*offset,y+ny*offset,z0+z)))
        row.append(bm.verts.new((x0,y1,z0+z)))
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for i in range(len(a)):
            face = bm.faces.new((a[i-1],a[i],b[i],b[i-1]))
            for loop, idx in zip(face.loops,(i-1,i,i,i-1)):
                p = loop.vert.co
                u = path[idx][0] if 0 < i < len(path) else (p.y-y0 if i == 0 else p.x-x0)
                loop[uv].uv = (u,p.z-z0)
    for row in (rows[0],rows[-1]):
        cap = bm.faces.new(row)
        for loop in cap.loops:
            p = loop.vert.co
            loop[uv].uv = (p.x-x0,p.y-y0)
        bmesh.ops.triangulate(bm,faces=[cap])
    obj = new_object(key,bm,collection,sharp_angle=52)
    mat = scans_material("Parca_"+key,lambda make: duvar._fill(
        make,key,w+d,h,lime,mud,damp,level,duvar.LIME,shift))
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image.get("claude_name") == key:
            own(node.image,name)
    obj.data.materials.append(own(mat,name))
    return obj


@replaces("musandira")
def basoda(collection, seed=1, name="Basoda_Musandira", open_deg=20.0):
    """The cupboard where the konak has it; returns its parts. An earlier call's are replaced.
    The bay's floor boards must be visible: the cupboard and its doors measure them."""
    bpy.context.view_layer.update()
    rng = seeded(seed)
    old = _hide_old()
    floor = _floor_z()
    mat, iron = _timber(floor), _iron()
    panel = bpy.data.materials.get("Parca_Musandira_Tabla")
    if panel is None:
        panel = mat.copy()
        panel.name = "Parca_Musandira_Tabla"
        tree = panel.node_tree
        socket = next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Base Color"]
        tint = tree.nodes.new("ShaderNodeHueSaturation")
        tint.inputs["Value"].default_value = 0.84
        tree.links.new(socket.links[0].from_socket,tint.inputs["Color"])
        tree.links.new(tint.outputs[0],socket)
    out = []

    # Carcass and cornice.
    group = _Group(rng)
    top_z = floor + HEIGHT
    for x in (X0+0.023, X1-0.023, NICHE[0]-0.025, NICHE[1]+0.025):
        for k in range(3):
            y = Y_FRONT + 0.033 + 0.13*(k+0.5)
            _member(group, (x,y,floor), (x,y,top_z-0.05), 0.045, 0.129, bow=0.0006, twist_deg=0.08)
    pitch = (HEIGHT-0.045)/11
    for k in range(11):
        zz = floor + (k+0.5)*pitch
        _member(group, (X0+0.02,Y_BACK-0.012,zz), (X1-0.02,Y_BACK-0.012,zz), pitch-0.001,0.027,"x")
    for y in (4.883,5.025,5.167):
        _member(group, (X0-0.01,y,top_z-0.023), (X1+0.01,y,top_z-0.023), 0.046,0.143,"x")
    _member(group, (X0 + 0.02, Y_FRONT + 0.26, floor + 0.05), (X1 - 0.02, Y_FRONT + 0.26, floor + 0.05),
            0.10, 0.05, "x")                       # plinth
    for x in (X0 + 0.025, X1 - 0.065):             # the face stiles, floor to the cornice
        _member(group, (x + 0.02, Y_FRONT + 0.018, floor), (x + 0.02, Y_FRONT + 0.018, top_z - 0.12),
                0.04, 0.036, "z")
    for x in (NICHE[0] - 0.05, NICHE[1]):          # the niche's two posts
        _member(group, (x + 0.025, Y_FRONT + 0.018, floor), (x + 0.025, Y_FRONT + 0.018, top_z - 0.12),
                0.05, 0.036, "z")
    _member(group, (X0 + 0.02, Y_FRONT + 0.018, top_z - 0.12),
            (X1 - 0.02, Y_FRONT + 0.018, top_z - 0.12), 0.12, 0.036, "x")   # top rail
    # The cornice: a plain board standing proud, the top of its face under the smoke.
    _member(group, (X0 - 0.01, Y_FRONT - 0.02, top_z - 0.06),
            (X1 + 0.01, Y_FRONT - 0.02, top_z - 0.06), 0.14, 0.055, "x")
    _member(group, (X0 + 0.005, Y_FRONT + 0.008, floor + 0.06),
            (X1 - 0.005, Y_FRONT + 0.008, floor + 0.06), 0.12, 0.030, "x",rub=0.8)
    out.append(group.done(f"{name}_govde", collection, mat))

    # --- The right door, sound but for the crack through its panel.
    d_w = (X1 - 0.07) - (NICHE[1] + 0.05)
    d_h = top_z - 0.16 - (floor + 0.02)      # the door's own height
    door = _door(rng, d_w, d_h, split=0.44)
    right = door.done(f"{name}_sag", collection, mat)
    right.data.materials.append(panel)
    right.matrix_world = Matrix.Translation((NICHE[1] + 0.05, DOOR_FACE, floor + 0.02))
    out.append(right)

    # --- The left door: warped, dropped on its lower hinge, swung open into the room.
    l_w = (NICHE[0] - 0.05) - (X0 + 0.07)
    door = _door(rng, l_w, d_h, split=0.0)
    left = door.done(f"{name}_sol", collection, mat)
    left.data.materials.append(panel)
    # Its far bottom corner hangs 1.5 cm below the hinge side: a shear, then the swing.
    tilt = 0.015
    for v in left.data.vertices:
        v.co.z -= tilt * v.co.x / max(l_w, 1e-6)
        # the warp: the door's face bends a little across its width
        v.co.y += 0.010 * math.sin(math.pi * v.co.x / max(l_w, 1e-6))
    left.data.update()
    swing = Matrix.Rotation(math.radians(-open_deg), 4, "Z")
    left.matrix_world = Matrix.Translation((X0 + 0.07, DOOR_FACE, floor + 0.02)) @ swing
    bpy.context.view_layer.update()
    out.append(left)

    # --- The niche: a fixed bottom, two open shelves, the upper one sagged and split.
    shelves = _Group(rng)
    x0,x1 = NICHE
    for k in range(3):
        y = Y_FRONT + 0.025 + (k+0.5)*0.13
        z = floor + 0.645
        _member(shelves,(x0,y,z),(x1,y,z),0.030,0.129,"x")
        z = floor + 1.565
        cut = x0 + 0.22*(x1-x0)
        for a,b in ((x0,cut-0.002),(cut+0.002,x1)):
            def sag(p, start=a):
                u = (start+p.z-x0)/(x1-x0)
                p.x -= 0.038 * 4*u*(1-u)
                return p
            _member(shelves,(a,y,z),(b,y,z),0.028,0.129,"x",shape=sag,step=0.025)
    out.append(shelves.done(f"{name}_raf",collection,mat))

    hinges = _Group(rng)
    for x, direction, angle in ((X0+0.07,1,-open_deg), (X1-0.07,-1,0)):
        for h in (0.3,0.87,1.64):
            pin = Vector((x, DOOR_FACE-0.005, floor+h))
            end = pin + Matrix.Rotation(math.radians(angle),3,"Z") @ Vector((direction*0.083,0,0))
            _member(hinges,pin,end,0.034,0.007,"x",bow=0,wear=0.001)
            _member(hinges,pin-Vector((0,0,0.035)),pin+Vector((0,0,0.035)),0.017,0.018,bow=0)
    out.append(hinges.done(f"{name}_menteşe",collection,iron))

    # --- The left door's foot: it hangs on its lower hinge, its far corner on the boards.
    pts = [left.matrix_world @ v.co for v in left.data.vertices]
    low = min(pts, key=lambda p: p.z)
    left.matrix_world = Matrix.Translation((0.0, 0.0, floor - low.z)) @ left.matrix_world
    bpy.context.view_layer.update()

    out.extend(_plastered(collection,name,floor,seed,head) for head in (False,True))
    _report(out, left, name, floor, top_z, d_h, open_deg, old)
    return out


def _report(out, left, name, floor, top_z, d_h, open_deg, old):
    """Contacts against the boards and the wall, the door's angle, the shelf's sag, the faces."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    faces = sum(len(o.data.polygons) for o in out)
    worlds = [[o.matrix_world @ v.co for v in o.data.vertices] for o in out]
    trees = [BVHTree.FromPolygons(pts, [p.vertices for p in o.data.polygons]) for o, pts in zip(out, worlds)]
    lifted, sunk = 0.0, 0.0
    for k, pts in enumerate(worlds):
        best = max(-9.0, min(min(p.z - floor for p in pts), min(5.52 - p.y for p in pts)))
        for j, tree in enumerate(trees):
            if j == k:
                continue
            for p in pts[::4]:
                hit = tree.find_nearest(p, 0.07)
                if hit[0] is not None:
                    best = min(best, hit[3])
        sunk = max(sunk, -best)
        lifted = max(lifted, best)
    shelf = bpy.data.objects.get(f"{name}_raf")
    upper = [v.co for v in shelf.data.vertices if v.co.z > floor + 1.50]
    sides = [v.z for v in upper if v.x < NICHE[0] + 0.03 or v.x > NICHE[1] - 0.03]
    middle = [v.z for v in upper if abs(v.x - (NICHE[0] + NICHE[1]) / 2) < 0.03]
    sag = (max(sides) if sides else 0.0) - (max(middle) if middle else 0.0)
    axis = (left.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    door_deg = math.degrees(math.atan2(-axis.y, axis.x))
    print(f"{name}: {len(out)} parts, {faces} faces; cupboard {X1 - X0:.2f} m wide, "
          f"{top_z - floor:.2f} m tall, cornice z {top_z:.2f}")
    print(f"{name}: contacts — worst gap {lifted * 1000:.1f} mm, worst sink {sunk * 1000:.1f} mm; "
          f"left door open {door_deg:.1f} degrees, its far corner on the boards; shelf sag "
          f"{sag * 1000:.0f} mm, split 0.22 of its length; {old} old parts hidden")
    return out
