"""K4 hard element: the kürsü with three shrouded sitters and a leg (docs/KORKU-KARELER.md, Kare 4.1).

Nobody is at the table (HIKAYE E16), yet three adults still sit cross-legged round it under the
heavy quilt, which has been drawn over their heads like a shroud: the bowed skulls, the faces the
cloth has stuck to, the shoulders, the backs, the knees. Over each face the blood has soaked
through and run down. Thirty centimetres up runs the flood's line, and below it dried mud clings
to the cloth. From under the hem on the side where nobody sits an adult's bare leg lies on the
floor, shin up, and below the ankle the foot is turned right round.

The quilt is a cloth simulation over hidden stand-ins (the table and three posed bodies from
figur.py), then sculpted and quilted. Every surface is a photograph: the striped cotton, its white
lining turned over the edge, the mud, the blood (Megascans, Poly Haven; tarama.py) and the skin
(MakeHuman). Everything is placed from the kürsü's top centre and size.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import seeded

from sahne.figur import SKIN, Figure
from sahne.ortak import fbm, hash2, smooth_step, surface
from sahne.tarama import DRIP, RUN, SPRAY, Canvas, source

TAG = "K4_kursu"
CLOTH, LINING = "patterned_fabric_uculeewfw", "fabric_clothes_cotton_plain_weave_white_xfeced0qx"
MUD, DUST = "mud_cracked_dry_riverbed_002", "brown_mud_dry"
UP = Vector((0.0, 0.0, 1.0))
FLOOD = 0.30  # the flood's line above the floor, metres
# Someone sitting cross-legged, bowed over the table: where each limb points (figur.py's axes).
SEATED = {"spine_01": (0, 0.02, 1), "spine_02": (0, -0.04, 1), "spine_03": (0, -0.12, 1), "neck_01": (0, -0.25, 1),
          "thigh_l": (0.72, -0.72, -0.02), "thigh_r": (-0.72, -0.72, -0.02),
          "calf_l": (-0.93, -0.12, -0.12), "calf_r": (0.93, -0.30, -0.12),
          "foot_l": (-0.7, -0.6, -0.3), "foot_r": (0.7, -0.6, -0.3),
          "upperarm_l": (0.28, -0.42, -0.85), "upperarm_r": (-0.28, -0.42, -0.85),
          "lowerarm_l": (-0.45, -0.80, 0.02), "lowerarm_r": (0.45, -0.80, 0.02)}


def _box(name, centre, size, collection):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(centre)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def _smooth(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def _nodes(mat):
    """A cleared node tree and a maker: make(kind, {input: value or socket}, **properties)."""
    mat.use_nodes = True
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

    return nt, make


def _mix(make, factor, a, b):
    return make("Mix", {"Factor": factor, "A": a, "B": b}, data_type="RGBA").outputs["Result"]


def _ramp(make, value, lo, hi, to_lo=0.0, to_hi=1.0):
    return make("MapRange", {"Value": value, "From Min": lo, "From Max": hi, "To Min": to_lo,
                             "To Max": to_hi}, interpolation_type="SMOOTHSTEP").outputs["Result"]


def _math(make, operation, a, b=0.0, c=0.0):
    return make("Math", {0: a, 1: b, 2: c}, operation=operation).outputs[0]


def _rgb(colour):
    return (*colour, 1.0)


# --- The leg ---------------------------------------------------------------------------------

def leg(collection, location, out, twist=1.75, flex=1.1, side=1.0, name="Kursu_ayak"):
    """The leg lying on its back on the floor, shin and kneecap up, running back under the hem
    (against out) into a thigh whose cut end the quilt must cover (0.75 m behind the ankle).
    location: the ankle joint in world space, 7.5 cm above the floor. Below the ankle the foot
    is bent down (flex radians) and turned by twist radians about the leg, the skin wrung
    round the break: at the default the toes point aside and down, as no whole ankle lets them."""
    figure = Figure("adam")
    points = figure.pose({"thigh_l": (0, 0, -1), "calf_l": (0, 0, -1)})
    ankle = figure.at("foot_l")
    points = points - ankle
    keep = figure.part(["thigh_l", "calf_l", "foot_l", "ball_l"], 0.6) & (points[:, 2] < 0.75)
    mesh = figure.mesh(name, points, keep)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 2
    dense = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    obj.data = dense
    bpy.data.meshes.remove(mesh)
    axis = Vector((0.0, 0.0, 0.0))

    bm = bmesh.new()
    bm.from_mesh(dense)
    front = min(v.co.y for v in bm.verts)
    bruise = bm.verts.layers.float.new("morluk")
    black = bm.verts.layers.float.new("kararma")
    wrung = bm.verts.layers.float.new("burkulma")
    crease = bm.verts.layers.float.new("oyuk")
    for v in bm.verts:
        v[black] = _smooth(front + 0.055, front + 0.015, v.co.y)
    # Bend the foot down at the ankle, wring the skin, turn the foot round the leg's axis.
    for v in bm.verts:
        x, y, z = v.co.x - axis.x, v.co.y - axis.y, v.co.z
        bend = flex * _smooth(0.045, -0.015, z)
        turn = _smooth(0.16, -0.01, z)
        zone = 4.0 * turn * (1.0 - turn)
        angle = math.atan2(y, x)
        ridge = math.sin(8.0 * angle + 2.0 * noise.noise(Vector((x * 30, y * 30, z * 30))))
        grow = 1.0 - 0.03 * zone + 0.035 * zone * ridge
        x, y = x * grow, y * grow
        y, z = y * math.cos(bend) - z * math.sin(bend), y * math.sin(bend) + z * math.cos(bend)
        spin = twist * turn * side
        x, y = x * math.cos(spin) - y * math.sin(spin), x * math.sin(spin) + y * math.cos(spin)
        x += 0.012 * turn * (1.0 - turn) * 4.0  # the foot sits off the shin's line at the break
        v.co = Vector((x, y, z))
        v[wrung] = zone
    out = Vector((out.x, out.y, 0.0)).normalized()
    across = UP.cross(out).normalized()
    # local Z (towards the knee) -> -out, local -Y (the shin's front) -> up.
    rot = Matrix((across, -UP, -out)).transposed()
    for v in bm.verts:
        v.co = rot @ v.co + location
    floor = location.z - 0.075
    # Lay it down: the calf on the floor, then tipped until the foot rests too.
    behind = [v for v in bm.verts if (v.co - location).dot(out) < -0.12]
    ahead = [v for v in bm.verts if (v.co - location).dot(out) > 0.03]
    calf = min(behind, key=lambda v: v.co.z).co.copy()
    toe = min(ahead, key=lambda v: v.co.z).co.copy()
    tip = math.atan2(toe.z - calf.z, (toe - calf).dot(out))
    pivot = Matrix.Rotation(tip, 3, across)
    for v in bm.verts:
        v.co = pivot @ (v.co - calf) + Vector((calf.x, calf.y, floor + 0.001))
    for v in bm.verts:  # dead flesh flattens where it rests
        if v.co.z < floor + 0.012:
            v.co.z = floor + 0.001 + max(0.0, v.co.z - floor - 0.001) * 0.35
    bm.normal_update()
    for v in bm.verts:
        h = v.co.z - floor + 0.012 * noise.noise(v.co * 22.0)
        v[bruise] = _smooth(0.068, 0.03, h)  # the blood settled to the floor side
        if v.link_edges:  # how deep the vertex lies in a fold: silt gathers there
            mean = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            size = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
            v[crease] = max(0.0, min(1.0, (mean - v.co).dot(v.normal) / max(size, 1e-6) * 4.0))
    bm.to_mesh(dense)
    bm.free()
    dense.shade_smooth()
    dense.materials.append(dead_skin())
    obj["claude_scene"] = TAG
    return obj


def _scans(nt, make, name, vector, kinds=("BaseColor", "Roughness", "Normal")):
    """A scan's maps (Megascans, Poly Haven or ambientCG names) read at vector."""
    other = {"BaseColor": "diff", "Roughness": "rough", "Normal": "nor_gl"}
    third = {"BaseColor": "Color", "Roughness": "Roughness", "Normal": "NormalGL"}
    folder = source() / "materials" / name
    out = []
    for kind in kinds:
        path = next(f for f in [*sorted(folder.glob(f"*_{kind}.jpg")), *sorted(folder.glob(f"*_{other[kind]}_*")),
                                  *sorted(folder.glob(f"*_{third[kind]}.jpg"))])
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = "sRGB" if kind == "BaseColor" else "Non-Color"
        out.append(make("TexImage", {"Vector": vector}, image=image).outputs["Color"])
    return out


def _tone(make, colour, by):
    """The scan darkened or stained: multiplied by a colour."""
    return make("Mix", {"Factor": 1.0, "A": colour, "B": _rgb(by)}, data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]


def dead_skin():
    """An old man's photographed skin, dead: drained of its blood, dark where it settled, wrung
    black-purple at the ankle, the toes gone black, the flood's mud (a scan) in its creases and
    on what faces up."""
    mat = bpy.data.materials.get("Sahne_Olu_Deri") or bpy.data.materials.new("Sahne_Olu_Deri")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    photo = make("TexImage", {"Vector": uv}, image=bpy.data.images.load(str(SKIN), check_existing=True)).outputs["Color"]
    drained = make("HueSaturation", {"Saturation": 0.62, "Value": 0.62, "Color": photo}).outputs["Color"]
    skin = _tone(make, drained, (0.90, 0.92, 0.74))
    for name, lo, hi, most, stain in (("morluk", 0.0, 1.0, 0.85, (0.40, 0.25, 0.36)),
                                      ("burkulma", 0.1, 0.8, 0.95, (0.16, 0.06, 0.10)),
                                      ("kararma", 0.1, 0.8, 0.95, (0.10, 0.07, 0.07))):
        amount = _ramp(make, make("Attribute", attribute_name=name).outputs["Fac"], lo, hi, 0.0, most)
        skin = _mix(make, amount, skin, _tone(make, skin, stain))
    mud, _, _ = _scans(nt, make, DUST, make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (2.2, 2.2, 2.2)},
                                                    operation="MULTIPLY").outputs[0])
    up = make("SeparateXYZ", {"Vector": make("NewGeometry").outputs["Normal"]}).outputs["Z"]
    light = make("RGBToBW", {"Color": mud}).outputs["Val"]
    settled = _math(make, "MULTIPLY", _ramp(make, up, 0.2, 0.95, 0.15, 0.95), _ramp(make, light, 0.10, 0.22))
    silt = _math(make, "MAXIMUM", settled, _ramp(make, make("Attribute", attribute_name="oyuk").outputs["Fac"], 0.25, 0.7, 0.0, 0.85))
    skin = _mix(make, silt, skin, _tone(make, mud, (0.6, 0.6, 0.6)))
    grain = make("Bump", {"Strength": 0.5, "Distance": 0.0012, "Height": make("RGBToBW", {"Color": photo}).outputs["Val"]})
    bsdf = make("BsdfPrincipled", {"Base Color": skin, "Roughness": _ramp(make, silt, 0.0, 0.6, 0.45, 0.95),
                                   "Normal": grain.outputs["Normal"], "Subsurface Weight": 0.12,
                                   "Subsurface Radius": (0.9, 0.5, 0.3), "Subsurface Scale": 0.005,
                                   "Specular IOR Level": 0.4})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.5, 0.44, 0.3, 1.0)
    return mat


# --- The quilt -------------------------------------------------------------------------------

def quilt_material(size, blood):
    """The quilt, all scans: striped flowered cotton gone dull, its white lining turned over the
    edge, dust in its hollows (silt), the flood's cracked mud still clinging (camur), the cloth
    under it stained (islak), the stitches' grime (dikis), and blood: the images of a Canvas as
    large as the quilt."""
    mat = bpy.data.materials.get("Sahne_Kursu_Yorgani") or bpy.data.materials.new("Sahne_Kursu_Yorgani")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    flat = make("UVMap", uv_map="UVMap").outputs["UV"]

    def laid(tile):
        return make("VectorMath", {0: flat, 1: (size[0] / tile, size[1] / tile, 1.0)}, operation="MULTIPLY").outputs[0]

    def mask(name, lo=0.0, hi=1.0, to=1.0):
        return _ramp(make, make("Attribute", attribute_name=name).outputs["Fac"], lo, hi, 0.0, to)

    top, lining = _scans(nt, make, CLOTH, laid(1.25)), _scans(nt, make, LINING, laid(0.8))
    dust, mud = _scans(nt, make, DUST, laid(0.7)), _scans(nt, make, MUD, laid(0.75))
    old = _tone(make, make("HueSaturation", {"Saturation": 0.72, "Value": 0.42, "Color": top[0]}).outputs["Color"], (1.0, 0.90, 0.74))
    white = _tone(make, lining[0], (0.27, 0.225, 0.16))
    edge = mask("astar", 0.45, 0.55)
    cloth = _mix(make, edge, old, white)
    cloth = _mix(make, mask("dikis", to=0.7), cloth, _tone(make, cloth, (0.30, 0.26, 0.22)))
    cloth = _mix(make, mask("islak", to=0.95), cloth, _tone(make, cloth, (0.36, 0.28, 0.20)))
    powder = _math(make, "MULTIPLY", mask("silt"), _ramp(make, make("RGBToBW", {"Color": dust[0]}).outputs["Val"], 0.06, 0.36, 0.25, 0.7))
    cloth = _mix(make, powder, cloth, _tone(make, dust[0], (0.62, 0.60, 0.56)))
    # Mud holds on the plates' middles; their cracks show the cloth under them.
    plate = _ramp(make, make("RGBToBW", {"Color": mud[0]}).outputs["Val"], 0.10, 0.22)
    shell = _math(make, "MULTIPLY", mask("camur", 0.4, 0.6), plate)
    colour = _mix(make, shell, cloth, _tone(make, mud[0], (0.60, 0.57, 0.52)))
    rough = _mix(make, shell, _mix(make, edge, top[1], lining[1]), mud[1])
    bend = _mix(make, shell, _mix(make, edge, top[2], lining[2]), mud[2])
    images = [make("TexImage", {"Vector": flat}, image=image).outputs["Color"] for image in blood]
    split = make("SeparateColor", {"Color": images[1]}).outputs
    soaked = _tone(make, colour, (0.30, 0.10, 0.075))  # what seeped out round it into the weave
    colour = _mix(make, _math(make, "MULTIPLY", split["Blue"], 0.9), colour, soaked)
    wet = _math(make, "MULTIPLY", _ramp(make, split["Red"], 0.12, 0.8), 0.93)
    weave = make("RGBToBW", {"Color": cloth}).outputs["Val"]  # the stripes and the weave show through it
    through = make("CombineColor", {k: _ramp(make, weave, 0.01, 0.16, 0.55, 2.6) for k in ("Red", "Green", "Blue")})
    colour = _mix(make, wet, colour, make("Mix", {"Factor": 1.0, "A": images[0], "B": through.outputs["Color"]},
                                          data_type="RGBA", blend_type="MULTIPLY").outputs["Result"])
    rough = _mix(make, wet, rough, _math(make, "MULTIPLY_ADD", split["Green"], 0.35, 0.40))
    bend = _mix(make, _math(make, "MULTIPLY", wet, 0.15), bend, images[2])
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.2,
                                   "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2}, uv_map="UVMap").outputs["Normal"]})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.25, 0.06, 0.05, 1.0)
    return mat


def _sitter(collection, spot, facing, rng, k, watched=None):
    """Someone sitting cross-legged at the kürsü, bowed over it: a hidden body that only the
    quilt shows. spot: the middle of the seat on the floor; watched: the point this one has
    raised and turned the head to. Returns (the body, the face's
    middle, the way the face looks)."""
    figure = Figure(("adam_yasli", "kadin_yasli", "adam")[k % 3])
    bow = rng.uniform(-0.05, 0.12)
    heading = math.atan2(facing.x, -facing.y)  # the body's front, -y, turned to the table
    nod, aside = 0.10 + bow, rng.uniform(-0.12, 0.12)
    if watched is not None:
        to = Vector(watched) - spot
        aside = (math.atan2(to.x, -to.y) - heading + math.pi) % (2 * math.pi) - math.pi
        nod = -0.22
    points = figure.pose(SEATED, {"head": ((math.cos(aside), math.sin(aside), 0.0), nod), "neck_01": ((0, 0, 1), aside)})
    low = points[:, 2].min()
    c, s = math.cos(heading), math.sin(heading)
    world = np.stack([points[:, 0] * c - points[:, 1] * s + spot.x, points[:, 0] * s + points[:, 1] * c + spot.y,
                      points[:, 2] - low + spot.z], axis=1)
    head = world[figure.part(["head"], 0.9)]
    out = np.array((facing.x, facing.y, 0.0))
    if watched is not None:
        out = np.array((math.sin(heading + aside), -math.cos(heading + aside), 0.0))
    nose = head[np.argmax(head @ (out - 0.2 * np.array(UP)))]
    body = bpy.data.objects.new(f"_sit{k}", figure.mesh(f"_sit{k}", world))
    collection.objects.link(body)
    return body, Vector(nose), Vector(head.mean(axis=0))


def _stand_in(collection, body, cell=0.028):
    """The body as one closed, even skin for the cloth to fall on: the real one's fingers, mouth
    and folded knees pinch the cloth and stall its solver."""
    copy = bpy.data.objects.new(body.name + "_kaba", body.data.copy())
    collection.objects.link(copy)
    skin = copy.modifiers.new("Remesh", "REMESH")
    skin.mode, skin.voxel_size = "VOXEL", cell
    plain = bpy.data.meshes.new_from_object(copy.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old, copy.data = copy.data, plain
    copy.modifiers.clear()
    bpy.data.meshes.remove(old)
    return copy


def sheet(collection, lo, hi, height, turn, name, walls=(), cell=0.025, corner=0.35):
    """The quilt before it falls: a flat sheet with rounded corners, from lo to hi in plan at
    height, turned a little; in world space. walls: (axis, side, table's edge, limit) where
    furniture too tall to lie on stands in the way: beyond that edge of the table the sheet
    slopes up instead of lying flat, so that it ends at the limit and keeps its length."""
    span = Vector((hi[0] - lo[0], hi[1] - lo[1]))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=round(span.x / cell),
                                    y_subdivisions=round(span.y / cell), size=1.0)
    quilt = bpy.context.object
    quilt.name = name
    quilt.data.uv_layers[0].name = "UVMap"  # Blender names it in the interface's language
    for coll in quilt.users_collection:
        coll.objects.unlink(quilt)
    collection.objects.link(quilt)
    bm = bmesh.new()
    bm.from_mesh(quilt.data)
    for v in bm.verts:
        v.co.x *= span.x
        v.co.y *= span.y
    gone = [v for v in bm.verts
            if math.hypot(max(0.0, abs(v.co.x) - span.x / 2 + corner),
                          max(0.0, abs(v.co.y) - span.y / 2 + corner)) > corner]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(quilt.data)
    bm.free()
    quilt.data.transform(Matrix.Translation(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, height))
                         @ Matrix.Rotation(turn, 4, "Z"))
    quilt.location = (0.0, 0.0, 0.0)
    for a, side, edge, limit in walls:
        far = hi[a] if side > 0 else lo[a]
        run = (limit - edge) / (far - edge)
        for v in quilt.data.vertices:
            beyond = (v.co[a] - edge) * side
            if beyond > 0.0:
                v.co[a] = edge + side * beyond * run
                v.co.z += beyond * math.sqrt(max(0.0, 1.0 - run * run))
    return quilt


def drape(quilt, frames, crowns=()):
    """Lets the sheet fall over the stand-ins and settle; its mesh becomes the settled one, in
    world space. crowns: the tops of the heads; the quilt was pulled up over them and stays there:
    the patch above each is lowered onto it and held."""
    scene = bpy.context.scene
    held = quilt.vertex_groups.new(name="tut")
    quilt.shape_key_add(name="Basis")
    down = quilt.shape_key_add(name="in")
    for v in quilt.data.vertices:
        for top in crowns:
            away = math.hypot(v.co.x - top[0], v.co.y - top[1])
            if away < 0.075:
                held.add([v.index], 1.0, "REPLACE")
                down.data[v.index].co.z = top[2] + 0.014 - 4.0 * away * away
    for frame, value in ((1, 0.0), (12, 1.0)):
        down.value = value
        down.keyframe_insert("value", frame=frame)
    cloth = quilt.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    s.quality = 10
    s.mass = 1.6
    s.vertex_group_mass = "tut"
    s.tension_stiffness = s.compression_stiffness = 30.0
    s.shear_stiffness = 12.0
    s.bending_stiffness = 0.5
    s.air_damping = 2.0
    cloth.collision_settings.distance_min = 0.008
    cloth.collision_settings.collision_quality = 6
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = frames
    old_frame = scene.frame_current
    for f in range(1, frames + 1):
        scene.frame_set(f)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    settled = bpy.data.meshes.new_from_object(quilt.evaluated_get(depsgraph))
    scene.frame_set(old_frame)
    quilt.modifiers.clear()
    quilt.vertex_groups.clear()
    old = quilt.data
    quilt.data = settled
    bpy.data.meshes.remove(old)
    # new_from_object keeps object-space coordinates: bring them to world space.
    settled.transform(quilt.matrix_world)
    quilt.rotation_euler = (0, 0, 0)
    quilt.location = (0, 0, 0)
    return quilt


def _clear(co, table):
    """Keeps the quilt out of the table and flat under the tray in its middle."""
    lo, hi = (np.array(v) for v in table)
    middle, half = (lo + hi) / 2, (hi - lo) / 2 + 0.022
    off = co - middle
    deep = half - np.abs(off)
    inside = (deep[:, :2] > 0.0).all(axis=1) & (co[:, 2] < hi[2] + 0.008)
    side = np.argmin(deep[:, :2], axis=1)
    low = inside & (hi[2] - co[:, 2] > deep[:, :2].min(axis=1))
    rows = np.flatnonzero(low)
    co[rows, side[rows]] = middle[side[rows]] + np.where(off[rows, side[rows]] < 0, -1, 1) * half[side[rows]]
    co[inside & ~low, 2] = hi[2] + 0.008
    r = np.hypot(off[:, 0], off[:, 1])
    co[:, 2] = np.where(co[:, 2] > hi[2], np.minimum(co[:, 2], hi[2] + 0.010 + 3.0 * np.maximum(r - 0.44, 0.0)), co[:, 2])
    return co


def dress(quilt, floor_z, faces, size, seed, bodies=(), table=None):
    """From the settled sheet to the quilt: it clings to the bodies as wet cloth does (the flood
    soaked it and it dried on them), closest at the faces; the mesh is refined, the stitching
    pulls puffs into it, and it gets its thickness, its masks and its material. faces: (nose,
    middle of the head) per sitter; size: the sheet's (x, y) size; bodies: the sitters'
    stand-ins; table: (lowest corner, highest corner), whose top the quilt stays on."""
    mesh = quilt.data
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    close = np.zeros(len(co), np.float32)  # how near the cloth lies to a face
    for nose, middle in faces:
        away = np.linalg.norm(co - np.array(nose * 0.6 + middle * 0.4), axis=1)
        before = (co - np.array(middle)) @ np.array((nose - middle).normalized()) > 0.03
        close = np.maximum(close, (1.0 - smooth_step(0.13, 0.24, away)) * before)
    edges = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    links = np.maximum(np.bincount(edges.ravel(), minlength=len(co)), 1).astype(np.float32)[:, None]

    def ease(field, share, rounds):
        for _ in range(rounds):
            total = np.zeros_like(field)
            np.add.at(total, edges[:, 0], field[edges[:, 1]])
            np.add.at(total, edges[:, 1], field[edges[:, 0]])
            field = field + share * (total / links - field)
        return field

    if bodies:
        tree = surface(bodies)
        pulled = np.zeros_like(co)
        for i, p in enumerate(co):
            if p[2] < floor_z + 0.04:
                continue
            reach, gap = 0.28, 0.022
            loc, _, _, dist = tree.find_nearest(Vector(p), reach)
            if loc is not None and dist > gap:
                pull = (1.0 - _smooth(0.6 * reach, reach, dist)) * (0.85 - 0.6 * close[i]) * (dist - gap) / dist
                pulled[i] = (np.array(loc) - p) * pull
        # Neighbours move together: pulled one by one, the two sides of a fold shrink to a string.
        co = co + ease(pulled, 0.5, 40)
    # Ease the kinks out: a heavy quilt has no sharp creases.
    co = ease(co, 0.5 - 0.38 * close[:, None], 8)
    co[:, 2] = np.maximum(co[:, 2], floor_z + 0.002)
    if table:
        co = _clear(co, table)
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()
    fine = quilt.modifiers.new("Incelt", "SUBSURF")
    fine.levels = fine.render_levels = 2
    dense = bpy.data.meshes.new_from_object(quilt.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    quilt.modifiers.clear()
    quilt.data = dense
    bpy.data.meshes.remove(mesh)
    mesh = dense

    count = len(mesh.vertices)
    co = np.empty(count * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    edges = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)

    def spread(field, chosen, share, rounds):
        """Evens a field out over the mesh, each vertex by its share, over the chosen edges."""
        e = edges[chosen[edges].all(axis=1)]
        links = np.maximum(np.bincount(e.ravel(), minlength=count), 1)[:, None]
        for _ in range(rounds):
            total = np.zeros_like(field)
            np.add.at(total, e[:, 0], field[e[:, 1]])
            np.add.at(total, e[:, 1], field[e[:, 0]])
            field = field + share[:, None] * np.where(chosen[:, None], total / links - field, 0.0)
        return field

    for nose, middle in faces:  # wet through with blood, it was sucked onto the face itself
        ahead = (nose - middle) * Vector((1.0, 1.0, 0.0))
        ahead.normalize()
        off = co - np.array(middle)
        front, side = off @ np.array(ahead), np.abs(off @ np.array(UP.cross(ahead)))
        region = (np.linalg.norm(off, axis=1) < 0.50) & (front > -0.12)
        hold = (1.0 - smooth_step(0.060, 0.11, side)) * smooth_step(-0.15, -0.11, off[:, 2]) * (
            1.0 - smooth_step(0.07, 0.15, off[:, 2]))
        back, stuck = np.zeros((count, 1), np.float32), np.zeros(count, np.float32)
        for i in np.flatnonzero((hold > 0.5) & region & (front > 0.0)):
            loc, _, _, dist = tree.ray_cast(Vector(co[i]) + ahead * 0.03, -ahead, 0.43)
            if loc is not None:
                back[i], stuck[i] = dist - 0.036, 1.0
        # Round the face the pull dies away into soft folds; on it the cloth bridges the finest hollows.
        back = spread(back, region, 0.9 * (1.0 - stuck), 160)
        co = co - back * np.array(ahead)
        co = spread(co, region, 0.5 * stuck, 2)
        co = spread(co, region, 0.5 * (1.0 - stuck), 14)
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()
    normal = np.empty(count * 3, np.float32)
    mesh.vertex_normals.foreach_get("vector", normal)
    normal = normal.reshape(-1, 3)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers.active.uv.foreach_get("vector", uv)
    rest = np.zeros((count, 2), np.float32)
    rest[loops] = uv.reshape(-1, 2)
    a, b = (rest[:, 0] - 0.5) * size[0], (rest[:, 1] - 0.5) * size[1]  # metres on the flat quilt

    # Quilting: a diamond grid of hand stitching, none of it quite straight; a rolled border.
    wa = a + 0.016 * (fbm(a * 3.0, b * 3.0, seed + 1, 3) - 0.5) * 2.0
    wb = b + 0.016 * (fbm(a * 3.0, b * 3.0, seed + 2, 3) - 0.5) * 2.0
    pitch = 0.092
    p, q = (wa + wb) / (1.4142 * pitch), (wa - wb) / (1.4142 * pitch)
    lines = np.minimum(np.abs(np.sin(np.pi * p)), np.abs(np.sin(np.pi * q)))
    full = 0.45 + 0.55 * hash2(np.floor(p).astype(np.int64), np.floor(q).astype(np.int64), seed + 3)
    puff = lines ** 0.55 * full
    rim = np.minimum(size[0] / 2 - np.abs(a), size[1] / 2 - np.abs(b))  # distance to the quilt's edge
    border = np.maximum(np.sin(np.pi * np.clip(rim / 0.09, 0.0, 1.0)), 0.0) ** 0.5
    puff = np.where(rim < 0.09, border * 0.9, puff * smooth_step(0.09, 0.12, rim))
    stitched = np.where(rim < 0.09, 1.0 - border, 1.0 - smooth_step(0.0, 0.22, lines))
    stitched = np.maximum(stitched, 1.0 - smooth_step(0.0, 0.012, np.abs(rim - 0.09)))
    # The flood's crust filled the channels up to its line.
    high = co[:, 2] - floor_z
    line = FLOOD + 0.22 * (fbm(a * 4.0, b * 4.0, seed + 4, 5) - 0.5)  # the mud slid and fell off unevenly
    drowned = 1.0 - smooth_step(-0.02, 0.02, high - line)
    lump = fbm(co[:, 0] * 9.0 + co[:, 2] * 5.0, co[:, 1] * 9.0 - co[:, 2] * 5.0, seed + 5, 3)
    near = np.zeros(count, np.float32)
    for nose, middle in faces:
        away = np.linalg.norm(co - np.array(nose * 0.6 + middle * 0.4), axis=1)
        near = np.maximum(near, 1.0 - smooth_step(0.12, 0.22, away))
    holds = fbm(a * 3.1, b * 3.1, seed + 7, 4)  # where the mud still holds, where it has fallen off
    mud = drowned * smooth_step(0.40, 0.52, holds + 0.25 * np.clip((line - high) / FLOOD, 0.0, 1.0) - 0.30 * (1.0 - smooth_step(0.0, 0.22, rim)))
    lift = 0.008 * puff * (1.0 - 0.6 * drowned) * (1.0 - 0.85 * near) + mud * (0.0015 + 0.003 * lump)
    co = co + normal * lift[:, None]
    co[:, 2] = np.maximum(co[:, 2], floor_z + 0.002)
    if table:
        co = _clear(co, table)
    mesh.vertices.foreach_set("co", co.ravel())

    # Silt above the line: caught in the folds' hollows and settled on what lies level.
    hollow = fbm(co[:, 0] * 6.0 + co[:, 2] * 3.0, co[:, 1] * 6.0, seed + 6, 4)
    level = np.clip((normal[:, 2] - 0.8) / 0.2, 0.0, 1.0)
    silt = np.clip(0.8 * smooth_step(0.48, 0.72, hollow) + 0.2 * level * smooth_step(0.35, 0.6, hollow),
                   0.0, 1.0) * (1.0 - drowned)
    # The blood that came through over each face, and its runs down to the table.
    canvas = Canvas(size, 0.0015)
    for k, (nose, middle) in enumerate(faces):
        away = np.linalg.norm(co - np.array(nose), axis=1)
        here = int(np.argmin(away))
        spot = np.array((a[here] + size[0] / 2, b[here] + size[1] / 2))
        ring = np.flatnonzero((away > 0.06) & (away < 0.16))
        if not len(ring):
            continue
        drop = co[ring, 2] - co[here, 2]  # which way on the flat quilt leads down from here
        flatly = np.stack([a[ring] - a[here], b[ring] - b[here]], axis=1)
        down = -(flatly * drop[:, None]).sum(axis=0)
        down = down / max(float(np.hypot(*down)), 1e-6)
        angle = math.atan2(down[0], -down[1])  # a scan's runs go down its own -y
        canvas.stamp(SPRAY, spot, (0.62, 0.62), angle + 0.7 * k, age=0.45, strength=0.95)
        for aside, length, name in ((0.0, 0.42, DRIP), (-0.07, 0.34, RUN), (0.08, 0.30, RUN)):
            canvas.stamp(name, spot + down * 0.42 * length + aside * np.array((down[1], -down[0])), (length, length), angle,
                         flip=aside > 0, age=0.55, strength=1.4)
    lining = 1.0 - smooth_step(0.15, 0.156, rim)
    stained = drowned * (0.55 + 0.45 * lump) + 0.6 * smooth_step(0.06, 0.0, high - line) * (1.0 - drowned)
    for name, values in (("silt", silt), ("dikis", stitched), ("camur", mud), ("islak", np.clip(stained, 0.0, 1.0)),
                         ("astar", lining)):
        mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set(
            "value", np.ascontiguousarray(values, np.float32))
    mesh.shade_smooth()
    mesh.update()
    thick = quilt.modifiers.new("Kalinlik", "SOLIDIFY")
    thick.thickness = 0.02
    thick.offset = -1.0
    mesh.materials.append(quilt_material(size, canvas.images("Kursu_kan")))
    quilt["claude_scene"] = TAG
    return quilt


def build(parent_collection=None, seed=1, top_centre=(2.6, 2.805, 3.49),
          top_size=(1.04, 1.05), floor_z=2.955, sitters=((0, -1, -0.15), (1, 0, 0.1),
                                                          (0, 1, -0.2)),
          foot_at=(-1, 0, -0.5), foot_out=0.70, twist=1.75, quilt_size=4.5, frames=110, watcher=0, watched=None,
          name="Kursu", obstacles=(), keep_helpers=False, leg_turn=0.98):
    """top_centre/top_size: the kürsü's table top (ChatGPT's KursuTop). sitters: (nx, ny,
    offset) per sitter: the side of the table it sits at (a unit axis) and its offset along
    that side in metres. foot_at: (nx, ny, offset) of the hem the leg comes out of, and
    foot_out: how far from the table's edge its ankle lies; the leg runs back under the quilt,
    swung leg_turn radians from straight out towards the side of its offset, so that it lies
    along the hem and the shin shows. twist: how far the foot is turned round at the ankle.
    watcher, watched: the sitter (its index) whose head is raised and turned to the point watched,
    the visitor's eyes. quilt_size: how wide the quilt is across a side where somebody sits; where nobody sits
    it lies only 40 cm out on the floor; at furniture too tall to lie on it ends, 35 cm long
    enough to stand against it.
    obstacles: the room's furniture near the kürsü (one object per sedir or hearth; its
    bounding box is used), which the quilt must not pass through and a sitter must fit in
    front of. Returns [quilt, leg]; remove ChatGPT's HeavyQuilt and foot first."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    c = Vector(top_centre)
    half = Vector((top_size[0] / 2, top_size[1] / 2, 0.0))
    helpers = []

    table = _box("_table", (c.x, c.y, (c.z + floor_z) / 2), (top_size[0], top_size[1],
                                                                c.z - floor_z), collection)
    helpers.append(table)
    helpers.append(_box("_floor", (c.x, c.y, floor_z - 0.05), (5.0, 5.0, 0.1), collection))
    boxes = []
    for i, o in enumerate(obstacles):  # the room's furniture as plain boxes: stable and fast
        box = [o.matrix_world @ Vector(corner) for corner in o.bound_box]
        lo = Vector([min(p[a] for p in box) for a in range(3)])
        hi = Vector([max(p[a] for p in box) for a in range(3)])
        boxes.append((lo, hi))
        helpers.append(_box(f"_obstacle{i}", (lo + hi) / 2, hi - lo, collection))
    faces, bodies = [], []
    # The quilt lies drawn towards those who pulled it up: its reach beyond each side.
    reach = {(a, sign): min(quilt_size / 2 - half[a], c.z - floor_z + 0.30)
             for a in range(2) for sign in (-1, 1)}
    for k, (nx, ny, off) in enumerate(sitters):
        n = Vector((nx, ny, 0.0))
        along = UP.cross(n)
        edge = c + Vector((nx * half.x, ny * half.y, 0.0)) + along * off
        room = 0.46  # the hips' distance from the table's edge, less where furniture is close
        a, b = (0, 1) if abs(nx) > 0.5 else (1, 0)
        for lo, hi in boxes:
            gap = min((lo[a] - edge[a]) * n[a], (hi[a] - edge[a]) * n[a])
            if lo[b] - 0.2 < edge[b] < hi[b] + 0.2 and gap > 0.0:
                room = max(0.22, min(room, gap - 0.17))
        body, nose, middle = _sitter(collection, Vector((edge.x, edge.y, floor_z)) + n * room, -n, rng, k,
                                     watched if k == watcher else None)
        helpers += [body, _stand_in(collection, body)]
        bodies.append(body)
        faces.append((nose, middle))
        reach[a, round(n[a])] = quilt_size / 2 - half[a]

    nx, ny, off = foot_at
    n = Vector((nx, ny, 0.0))
    along = UP.cross(n)
    edge = c + Vector((nx * half.x, ny * half.y, 0.0))
    ankle = Vector((edge.x, edge.y, floor_z + 0.075)) + n * foot_out + along * off
    aside = along * (1.0 if off >= 0 else -1.0)
    out = n * math.cos(leg_turn) + aside * math.sin(leg_turn)
    the_leg = leg(collection, ankle, out, twist=twist, side=1.0 if off >= 0 else -1.0,
                  name=name + "_ayak")
    for h in [*(h for h in helpers if h not in bodies), the_leg]:
        h.modifiers.new("Collision", "COLLISION")
        h.collision.thickness_outer = 0.008
        h.collision.cloth_friction = 12.0  # enough to stay on them, not so much that it spans the gaps
    for h in helpers:
        h.hide_render = True

    lo = [c[a] - half[a] - reach[a, -1] for a in range(2)]
    hi = [c[a] + half[a] + reach[a, 1] for a in range(2)]
    start = max(b.bound_box[1][2] for b in bodies) + 0.06 if bodies else c.z + 0.45
    turn = rng.uniform(-0.12, 0.12)
    walls = []
    for b_lo, b_hi in boxes:  # the quilt ends at furniture too tall to lie on
        for a in range(2):
            if b_hi.z < start or b_hi[1 - a] < lo[1 - a] or b_lo[1 - a] > hi[1 - a]:
                continue
            seated = any(abs(n[a]) > 0.5 and (n[a] > 0) == (b_lo[a] > c[a]) for n in sitters)
            over = 0.95 if seated else 0.27  # it has to go over a head before it comes down
            if c[a] < b_lo[a] < hi[a] + 0.08:
                hi[a], turn = min(hi[a], b_lo[a] + over), turn * 0.2
                walls.append((a, 1, c[a] + half[a], b_lo[a] - 0.08))
            elif lo[a] - 0.08 < b_hi[a] < c[a]:
                lo[a], turn = max(lo[a], b_hi[a] - over), turn * 0.2
                walls.append((a, -1, c[a] - half[a], b_hi[a] + 0.08))
    size = (hi[0] - lo[0], hi[1] - lo[1])
    quilt = sheet(collection, lo, hi, start, turn, name + "_yorgan", walls)
    crowns = [max((v.co for v in b.data.vertices), key=lambda q: q.z)[:] for b in bodies]
    drape(quilt, frames, crowns)
    dress(quilt, floor_z, faces, size, seed, bodies, (c - half - UP * (c.z - floor_z), c + half))

    for h in ([] if keep_helpers else helpers):
        bpy.data.objects.remove(h)
    the_leg.modifiers.remove(the_leg.modifiers["Collision"])
    return [quilt, the_leg]
