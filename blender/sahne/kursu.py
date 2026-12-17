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

from sahne import tarama
from sahne.figur import SKIN, Figure
from sahne.ortak import fbm, hash2, smooth_step, surface
from sahne.tarama import DRIP, RUN, SPRAY, Canvas, source

TAG = "K4_kursu"
CLOTH, LINING = "patterned_fabric_uculeewfw", "fabric_clothes_cotton_plain_weave_white_xfeced0qx"
MUD, DUST = "mud_cracked_dry_riverbed_002", "brown_mud_dry"
UP = Vector((0.0, 0.0, 1.0))
FLOOD = 0.36  # the flood's line above the floor, metres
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
    # Mark the nail beds on the unbent foot. Subdivision carries the mask round the twist.
    used = np.unique(figure.quads[keep[figure.quads].all(axis=1)])
    x, y, z = (figure.rest[used] - figure.start[figure.bones.index("foot_l")]).T * 1000
    nails = np.zeros(len(used))
    for cx, cy, w, h in ((-24, -191, 9, 8), (-4, -191, 5, 7), (13, -183, 5, 6),
                         (28, -169, 4, 5), (42, -158, 4, 5)):
        plate = np.hypot((x - cx) / w, (y - cy) / h)
        nails = np.maximum(nails, smooth_step(1.34, 0.85, plate) * smooth_step(-57, -53, z))
    mesh.attributes.new("tirnak", "FLOAT", "POINT").data.foreach_set("value", nails.astype(np.float32))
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
    bile = bm.verts.layers.float.new("safra")
    crease = bm.verts.layers.float.new("oyuk")
    marbling = bm.verts.layers.float.new("benek")
    for v in bm.verts:
        v[black] = _smooth(front + 0.055, front + 0.015, v.co.y)
    # Bend the foot down at the ankle, wring the skin, turn the foot round the leg's axis.
    for v in bm.verts:
        x, y, z = v.co.x - axis.x, v.co.y - axis.y, v.co.z
        # Keep the heel, arch and toes together. Let the torsion die out up the tibia.
        bend = flex * _smooth(0.061, -0.017, z - max(0, -y - 0.02))
        turn = _smooth(0.162, 0.014, z)
        zone = 4.0 * turn * (1.0 - turn)
        angle = math.atan2(y, x)
        ridge = math.sin(8.0 * angle + 2.0 * noise.noise(Vector((x * 30, y * 30, z * 30))))
        grow = 1.0 - 0.085 * zone + 0.042 * zone * ridge
        x, y = x * grow, y * grow
        y, z = y * math.cos(bend) - z * math.sin(bend), y * math.sin(bend) + z * math.cos(bend)
        spin = twist * turn * side
        x, y = x * math.cos(spin) - y * math.sin(spin), x * math.sin(spin) + y * math.cos(spin)
        x += side * (0.028 * turn + 0.015 * zone)
        v.co = Vector((x, y, z))
        blotch = noise.noise(Vector((x * 47, y * 55, z * 36)))
        mottled = 0.77 + 0.45 * noise.noise(Vector((x * 99, y * 88, z * 72)))
        v[wrung] = mottled * _smooth(0.125, 0.025, abs(z - 0.066) + 0.065 * blotch)
        v[bile] = _smooth(0.175, 0.07, abs(z - 0.092) - 0.075 * blotch) * (1.0 - v[wrung])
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
        patch = noise.noise(v.co * 33) + 0.44 * noise.noise(v.co * 87)
        h = v.co.z - floor + 0.028 * patch
        v[bruise] = _smooth(0.093, 0.036, h)
        v[marbling] = _smooth(-0.10, 0.49, patch)
        if v.link_edges:  # how deep the vertex lies in a fold: silt gathers there
            mean = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            size = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
            v[crease] = max(0.0, min(1.0, (mean - v.co).dot(v.normal) / max(size, 1e-6) * 4.0))
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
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
    livid at the ankle, the toes mottled, the flood's mud (a scan) in its creases and
    on what faces up."""
    mat = bpy.data.materials.get("Sahne_Olu_Deri") or bpy.data.materials.new("Sahne_Olu_Deri")
    nt, make = _nodes(mat)
    out = make("OutputMaterial")
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    photo = make("TexImage", {"Vector": uv}, image=bpy.data.images.load(str(SKIN), check_existing=True)).outputs["Color"]
    drained = make("HueSaturation", {"Saturation": 0.42, "Value": 0.56, "Color": photo}).outputs["Color"]
    # Waxy yellow-grey, not the blue of a shop dummy.
    skin = _tone(make, drained, (1.04, 0.98, 0.82))
    for name, lo, hi, most, stain in (("benek", 0.05, 0.97, 0.71, (0.59, 0.32, 0.52)),
                                      ("morluk", 0.0, 1.0, 0.96, (0.48, 0.105, 0.54)),
                                      ("safra", 0.15, 0.94, 0.58, (0.58, 0.68, 0.31)),
                                      ("burkulma", 0.08, 0.81, 0.42, (0.46, 0.26, 0.30)),
                                      ("kararma", 0.1, 0.8, 0.58, (0.56, 0.38, 0.39))):
        amount = _ramp(make, make("Attribute", attribute_name=name).outputs["Fac"], lo, hi, 0.0, most)
        skin = _mix(make, amount, skin, _tone(make, skin, stain))
    # Livor: the blood settled into what lies lowest, a dull purple-red under the leg and the sole.
    down = make("SeparateXYZ", {"Vector": make("NewGeometry").outputs["Normal"]}).outputs["Z"]
    skin = _mix(make, _ramp(make, down, -0.9, 0.45, 0.88, 0.0), skin, _tone(make, skin, (0.50, 0.17, 0.22)))
    mud, _, _ = _scans(nt, make, DUST, make("VectorMath", {0: make("TexCoord").outputs["Object"], 1: (4.5, 4.5, 4.5)},
                                                    operation="MULTIPLY").outputs[0])
    up = make("SeparateXYZ", {"Vector": make("NewGeometry").outputs["Normal"]}).outputs["Z"]
    light = make("RGBToBW", {"Color": mud}).outputs["Val"]
    settled = _math(make, "MULTIPLY", _ramp(make, up, 0.2, 0.95, 0.08, 0.44), _ramp(make, light, 0.10, 0.22))
    silt = _math(make, "MAXIMUM", settled, _ramp(make, make("Attribute", attribute_name="oyuk").outputs["Fac"], 0.25, 0.7, 0.0, 0.85))
    skin = _mix(make, silt, skin, _tone(make, mud, (0.22, 0.19, 0.16)))
    plate = make("Attribute", attribute_name="tirnak").outputs["Fac"]
    dirt = _mix(make, _ramp(make, plate, 0.34, 0.79), _tone(make, mud, (0.13, 0.08, 0.05)),
                _tone(make, drained, (0.72, 0.58, 0.34)))
    skin = _mix(make, _ramp(make, plate, 0.08, 0.29), skin, dirt)
    grain = make("Bump", {"Strength": 0.5, "Distance": 0.0012, "Height": make("RGBToBW", {"Color": photo}).outputs["Val"]})
    bsdf = make("BsdfPrincipled", {"Base Color": skin, "Roughness": _ramp(make, silt, 0.0, 0.6, 0.80, 0.96),
                                   "Normal": grain.outputs["Normal"], "Subsurface Weight": 0.028,
                                   "Subsurface Radius": (0.8, 0.5, 0.35), "Subsurface Scale": 0.0035,
                                   "Specular IOR Level": 0.10})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.5, 0.44, 0.3, 1.0)
    return mat


def _drag(collection, ankle, out, boards, name):
    """Use a dragged print for the broken edges, river mud for the deposit."""
    def paint(canvas):
        path = [(0.27, 0.01), (0.21, 0.42), (0.25, 0.67), (0.37, 0.94), (0.32, 1.12)]
        for offset, width in ((-0.075, 0.27), (0.064, 0.18)):
            canvas.drag(tarama.HAND, path, 0.02, 1.06, width, offset=offset, crop=(0.12, 0.08, 0.90, 0.69),
                        flip=offset > 0, strength=1.6, dry=0.38)
        folder = source() / "materials" / "dry_cracked_mud_vdynded"
        for field, kind in (("colour", "BaseColor"), ("normal", "Normal"), ("rough", "Roughness")):
            pixels = tarama._read(next(folder.glob(f"*_{kind}.jpg")), canvas.h)[:, :canvas.w]
            if field == "colour":
                canvas.colour = tarama.linear(pixels) * 0.23
            elif field == "normal":
                canvas.normal = pixels * 2 - 1
            else:
                canvas.rough = pixels[..., 0] * 0.56

    across = out.cross(UP)
    origin = ankle - 0.76 * out - 0.25 * across
    tarama.sheet(name, collection, origin, across, out, UP, (0.55, 1.13), surface(boards), paint,
                 tag=TAG, tint=(0.10, 0.074, 0.048), soaked=0.45, dull=0.1)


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
    old = _tone(make, make("HueSaturation", {"Saturation": 0.67, "Value": 0.21, "Color": top[0]}).outputs["Color"], (0.55, 0.48, 0.40))
    white = _tone(make, lining[0], (0.27, 0.225, 0.16))
    edge = mask("astar", 0.45, 0.55)
    cloth = _mix(make, edge, old, white)
    cloth = _mix(make, mask("dikis", to=0.7), cloth, _tone(make, cloth, (0.30, 0.26, 0.22)))
    cloth = _mix(make, mask("islak", to=0.99), cloth, _tone(make, cloth, (0.13, 0.095, 0.07)))
    powder = _math(make, "MULTIPLY", mask("silt"), _ramp(make, make("RGBToBW", {"Color": dust[0]}).outputs["Val"], 0.06, 0.36, 0.15, 0.45))
    cloth = _mix(make, powder, cloth, _tone(make, dust[0], (0.62, 0.60, 0.56)))
    # Mud holds on the plates' middles; their cracks show the cloth under them.
    plate = _ramp(make, make("RGBToBW", {"Color": mud[0]}).outputs["Val"], 0.09, 0.20)
    shell = _math(make, "MULTIPLY", mask("camur", 0.4, 0.6), plate)
    colour = _mix(make, shell, cloth, _tone(make, mud[0], (0.115, 0.094, 0.069)))
    colour = _mix(make, mask("tortu"), colour, _tone(make, colour, (0.082, 0.06, 0.04)))
    # The same uninterrupted print, saturated through the batting.
    cling = mask("yuz")
    colour = _mix(make, cling, colour, _tone(make, colour, (1.45, 1.40, 1.32)))
    rough = _mix(make, shell, _mix(make, edge, top[1], lining[1]), mud[1])
    bend = _mix(make, shell, _mix(make, edge, top[2], lining[2]), mud[2])
    images = [make("TexImage", {"Vector": flat}, image=image).outputs["Color"] for image in blood]
    split = make("SeparateColor", {"Color": images[1]}).outputs
    soaked = _tone(make, colour, (0.34, 0.048, 0.021))
    wick = mask("emilme")
    colour = _mix(make, wick, colour, soaked)
    bleed = mask("sizma")
    halo = _math(make, "MULTIPLY", split["Blue"], bleed)
    colour = _mix(make, halo, colour, soaked)
    wet = _math(make, "MULTIPLY", _ramp(make, split["Red"], 0.12, 0.8), bleed)
    weave = make("RGBToBW", {"Color": cloth}).outputs["Val"]  # the stripes and the weave show through it
    through = make("CombineColor", {k: _ramp(make, weave, 0.01, 0.16, 0.65, 1.4) for k in ("Red", "Green", "Blue")})
    colour = _mix(make, wet, colour, make("Mix", {"Factor": 1.0, "A": images[0], "B": through.outputs["Color"]},
                                          data_type="RGBA", blend_type="MULTIPLY").outputs["Result"])
    rough = _mix(make, wet, rough, _math(make, "MULTIPLY_ADD", split["Green"], 0.35, 0.40))
    bend = _mix(make, _math(make, "MULTIPLY", wet, 0.15), bend, images[2])
    rough = _mix(make, cling, rough, _rgb((0.59, 0.59, 0.59)))
    colour = _mix(make, wick, colour, _tone(make, cloth, (0.23, 0.016, 0.022)))
    rough = _mix(make, wick, rough, _rgb((0.26, 0.26, 0.26)))
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.2,
                                   "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2}, uv_map="UVMap").outputs["Normal"]})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.25, 0.06, 0.05, 1.0)
    return mat


def _sitter(collection, spot, facing, rng, k, watched=None):
    """Someone sitting cross-legged at the kürsü, bowed over it: a hidden body that only the
    quilt shows. spot: the middle of the seat on the floor; watched: the point this one has
    raised and turned the head to. Return the body, nose, head centre and cloth supports."""
    figure = Figure("adam_ciglik" if watched is not None else ("adam_yasli", "kadin_yasli", "adam")[k % 3])
    bow = (0.26, 0.31, 0.50)[k % 3] + rng.uniform(-0.04, 0.04)
    heading = math.atan2(facing.x, -facing.y)  # the body's front, -y, turned to the table
    nod, aside = 0.68, rng.uniform(-0.24, 0.24)
    if watched is not None:
        to = Vector(watched) - spot
        aside = (math.atan2(to.x, -to.y) - heading + math.pi) % (2 * math.pi) - math.pi
        nod = -0.34
        bow = 0.035
    pose = dict(SEATED, spine_02=(0, -math.sin(bow * 0.65), math.cos(bow * 0.65)),
                spine_03=(0, -math.sin(bow), math.cos(bow)), neck_01=(0, -math.sin(bow + 0.14), math.cos(bow + 0.14)))
    # The two elbows do not fall squarely together. Let one take the body's weight.
    pose.update(upperarm_l=(0.38, -0.53, -0.76), upperarm_r=(-0.29, -0.36, -0.88),
                thigh_l=(0.85, -0.62, 0.12), thigh_r=(-0.81, -0.68, 0.03))
    points = figure.pose(pose, {"head": ((math.cos(aside), math.sin(aside), 0.0), nod), "neck_01": ((0, 0, 1), aside)})
    low = points[:, 2].min()
    c, s = math.cos(heading), math.sin(heading)
    world = np.stack([points[:, 0] * c - points[:, 1] * s + spot.x, points[:, 0] * s + points[:, 1] * c + spot.y,
                      points[:, 2] - low + spot.z], axis=1)
    head = world[figure.part(["head"], 0.9)]
    out = np.array((facing.x, facing.y, 0.0))
    if watched is not None:
        out = np.array((math.sin(heading + aside), -math.cos(heading + aside), 0.0))
    nose = world[np.argmin(figure.rest[:, 1] + 10 * ~figure.part(["head"], 0.9))]
    body = bpy.data.objects.new(f"_sit{k}", figure.mesh(f"_sit{k}", world))
    collection.objects.link(body)
    # Feed a little extra length over the skull and between ear and shoulder.
    top = Vector(head[head[:, 2].argmax()])
    supports = [(top, top - facing * 0.115, 0.079)]
    for bone, sign in (("upperarm_l", 1), ("upperarm_r", -1)):
        x, y, z = figure.at(bone)
        shoulder = spot + Vector((x * c - y * s, x * s + y * c, z - low))
        shoulder += UP * 0.088
        pickup = shoulder - facing * 0.11 + UP.cross(facing) * (sign * 0.155)
        supports.append((shoulder, pickup, 0.057))
    middle = nose - out * 0.105 if watched is not None else head.mean(axis=0)
    return body, Vector(nose), Vector(middle), supports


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


def drape(quilt, frames, supports):
    """Settle one sheet over the bodies. Let each contact patch travel as a unit."""
    scene = bpy.context.scene
    held = quilt.vertex_groups.new(name="tut")
    quilt.shape_key_add(name="Basis")
    down = quilt.shape_key_add(name="in")
    for v in quilt.data.vertices:
        for contact, pickup, cap in supports:
            dx, dy = v.co.x - pickup.x, v.co.y - pickup.y
            t = math.hypot(dx, dy) / cap
            if t >= 1.0:
                continue
            held.add([v.index], 1.0 - 0.34 * t**4, "REPLACE")
            down.data[v.index].co = contact + Vector((dx, dy, 0.018 - 0.031 * t**2))
            break
    for frame, value in ((1, 0.0), (min(10, frames), 1.0)):
        down.value = value
        down.keyframe_insert("value", frame=frame)
    cloth = quilt.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    s.quality = 6
    s.mass = 0.62
    s.vertex_group_mass = "tut"
    s.tension_stiffness = s.compression_stiffness = 42.0
    s.shear_stiffness = 16.0
    s.bending_stiffness = 0.24
    s.air_damping = 2.0
    cloth.collision_settings.distance_min = 0.008
    cloth.collision_settings.collision_quality = 4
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


def _turn_back(quilt, ankle, out):
    """The loose corner folded under at the shin; leave the knee covered."""
    bm = bmesh.new()
    bm.from_mesh(quilt.data)
    across = UP.cross(out)
    remove = []
    for v in bm.verts:
        p = v.co - ankle
        across_leg = p.dot(across)
        if p.dot(out) > -0.38 + 0.48 * abs(across_leg) and abs(across_leg) < 0.66 and p.z < 0.25:
            remove.append(v)
    bmesh.ops.delete(bm, geom=remove, context="VERTS")
    bm.to_mesh(quilt.data)
    bm.free()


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
    co[:, 2] = np.where(co[:, 2] > hi[2], np.minimum(co[:, 2], hi[2] + 0.036 + 2.4 * np.maximum(r - 0.22, 0.0)), co[:, 2])
    return co


def dress(quilt, floor_z, faces, size, seed, bodies=(), table=None, watcher=None):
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
            reach, gap = 0.19, 0.018
            loc, _, _, dist = tree.find_nearest(Vector(p), reach)
            if loc is not None and dist > gap:
                pull = (1.0 - _smooth(0.48 * reach, reach, dist)) * (0.73 - 0.37 * close[i]) * (dist - gap) / dist
                pulled[i] = (np.array(loc) - p) * pull
        # Neighbours move together: pulled one by one, the two sides of a fold shrink to a string.
        co = co + ease(pulled, 0.5, 12)
        # Wet batting rests on the shoulders and spread knees even where the
        # coarse simulation has slipped through an elbow or a folded thigh.
        support = np.zeros_like(co)
        for i, p in enumerate(co):
            if close[i] > 0.05 or p[2] < floor_z + 0.025:
                continue
            loc = tree.ray_cast(Vector(p) + UP * 0.22, -UP, 0.45)[0]
            if loc is not None:
                dz = loc.z + 0.037 - p[2]
                support[i, 2] = max(0.0, dz) * _smooth(0.24, 0.13, abs(dz))
        co += ease(support, 0.55, 8)
    # Ease the kinks out: a heavy quilt has no sharp creases.
    co = ease(co, 0.5 - 0.38 * close[:, None], 5)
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

    cling = np.zeros(count, np.float32)
    bleed, wicked = np.ones(count), np.zeros(count)
    for k, (nose, middle) in enumerate(faces):  # wet through, it was sucked onto the face itself
        ahead = (nose - middle) * Vector((1.0, 1.0, 0.0))
        ahead.normalize()
        off = co - np.array(middle)
        front, side = off @ np.array(ahead), np.abs(off @ np.array(UP.cross(ahead)))
        region = (np.linalg.norm(off, axis=1) < 0.50) & (front > -0.12)
        hold = (1.0 - smooth_step(0.060, 0.11, side)) * smooth_step(-0.15, -0.11, off[:, 2]) * (
            1.0 - smooth_step(0.07, 0.15, off[:, 2]))
        back, stuck = np.zeros((count, 1), np.float32), np.zeros(count, np.float32)
        for i in np.flatnonzero((hold > 0.5) & region & (front > 0.0)):
            loc, _, _, dist = tree.ray_cast(Vector(co[i]) + ahead * 0.16, -ahead, 0.60)
            if loc is not None:
                back[i], stuck[i] = dist - 0.166, 1.0
        # Round the face the pull dies away into soft folds; on it the cloth bridges the finest hollows.
        back = spread(back, region, 0.9 * (1.0 - stuck), 160)
        co = co - back * np.array(ahead)
        co = spread(co, region, 0.5 * stuck, 2)
        co = spread(co, region, 0.5 * (1.0 - stuck), 14)
        if k == watcher:
            # Pressure against the posed face, with folds pulled into the open jaw.
            delta = co - np.array(nose)
            x, z = delta @ np.array(UP.cross(ahead)), delta[:, 2]
            reach = smooth_step(-0.114, -0.05, delta @ np.array(ahead))
            radius = np.hypot(x / 0.11, (z + 0.005) / 0.16)
            cling = reach * smooth_step(1.38, 0.62, radius + 0.30 * (fbm(x * 26, z * 24, seed, 3) - 0.5))
            # Batting bridges small hollows but catches at the brow and nose bridge.
            local = region & (front > 0.005)
            co = spread(co, local, 0.63 * cling, 6)
            bridge = np.exp(-((x + 0.002) / 0.015)**2 - ((z - 0.019) / 0.039)**2)
            brow = np.exp(-((z - 0.058 + 3.9 * (abs(x) - 0.028)**2) / 0.012)**2 - (x / 0.065)**4)
            pull = -0.014 * bridge - 0.013 * brow
            bleed -= reach * smooth_step(-0.028, 0.012, z + 0.009 * np.sin(95 * x))
            for sign, depth in ((-1, 0.020), (1, 0.013)):
                pit = np.hypot((x - sign * 0.034) / 0.038, (z - 0.034 - 0.11 * x) / 0.023)
                pull += depth * smooth_step(1.34, 0.05, pit)     # a socket, its rim drawn in
            jaw = np.hypot((x + 0.055 * z) / 0.032, (z + 0.059) / 0.042)
            pull += 0.048 * smooth_step(1.02, 0.27, jaw) - 0.009 * np.exp(-((jaw - 1.08) / 0.28) ** 2)
            pull += 0.002 * np.sin(9 * np.arctan2(z + 0.059, x) + 42 * x) * np.exp(-((jaw - 1.2) / 0.6) ** 2)
            pull -= 0.006 * np.exp(-((x / 0.014) ** 2 + (z / 0.023) ** 2))
            co -= (pull * reach * region)[:, None] * np.array(ahead)
            # Capillary spread follows the two grain directions. The runs fork below the chin.
            grain = fbm(x * 125, z * 29, seed + 11, 3) + fbm(x * 21, z * 162, seed + 12, 3) - 1
            stain = smooth_step(1.92, 0.97, jaw + 0.72 * grain + 3.5 * x)
            for sx, length, width, slope in ((-0.014, 0.35, 0.012, -0.06), (0.018, 0.24, 0.009, 0.07),
                                             (0.031, 0.30, 0.005, 0.11), (-0.031, 0.19, 0.006, -0.08),
                                             (0.006, 0.46, 0.004, 0.03), (-0.022, 0.28, 0.007, -0.04),
                                             (0.042, 0.15, 0.004, 0.14)):
                path = x - sx + slope * z + 0.006 * np.sin(48 * z + sx * 134) + 0.009 * grain
                streak = smooth_step(1.8, 0.24, abs(path) / width) * smooth_step(-length, -length + 0.035, z)
                stain = np.maximum(stain, streak * smooth_step(-0.062, -0.103, z))
            for sx in (-0.011, 0.011):
                nose = np.hypot((x - sx) / 0.009, (z - 0.014) / 0.006)
                stain = np.maximum(stain, 0.85 * smooth_step(1.3, 0.25, nose))
            wicked = stain * smooth_step(-0.035, 0.026, front) * smooth_step(0.42, 0.21, front)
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
    line = FLOOD + 0.066 * (fbm(a * 7.0, b * 7.0, seed + 4, 5) - 0.5)
    drowned = 1.0 - smooth_step(-0.006, 0.006, high - line)
    lump = fbm(co[:, 0] * 9.0 + co[:, 2] * 5.0, co[:, 1] * 9.0 - co[:, 2] * 5.0, seed + 5, 3)
    near = np.zeros(count, np.float32)
    for nose, middle in faces:
        away = np.linalg.norm(co - np.array(nose * 0.6 + middle * 0.4), axis=1)
        near = np.maximum(near, 1.0 - smooth_step(0.12, 0.22, away))
    holds = fbm(a * 3.1, b * 3.1, seed + 7, 4)  # where the mud still holds, where it has fallen off
    mud = drowned * smooth_step(0.40, 0.52, holds + 0.25 * np.clip((line - high) / FLOOD, 0.0, 1.0) - 0.30 * (1.0 - smooth_step(0.0, 0.22, rim)))
    mud *= smooth_step(0.014, 0.044, line - high + 0.025 * (lump - 0.5))
    lift = 0.009 * puff * (1.0 - 0.6 * drowned) * (1.0 - 0.92 * near) + mud * (0.009 + 0.022 * lump) + 0.010 * smooth_step(0.05, 0.012, abs(high - line))
    co = co + normal * lift[:, None]
    co[:, 2] = np.maximum(co[:, 2], floor_z + 0.002)
    if table:
        co = _clear(co, table)
    mesh.vertices.foreach_set("co", co.ravel())

    # Silt above the line: caught in the folds' hollows and settled on what lies level.
    hollow = fbm(co[:, 0] * 6.0 + co[:, 2] * 3.0, co[:, 1] * 6.0, seed + 6, 4)
    level = np.clip((normal[:, 2] - 0.8) / 0.2, 0.0, 1.0)
    silt = np.clip(0.8 * smooth_step(0.48, 0.72, hollow) + 0.2 * level * smooth_step(0.35, 0.6, hollow),
                   0.0, 1.0) * (1.0 - drowned) * (1.0 - 0.85 * near)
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
        if k == watcher:
            canvas.stamp(SPRAY, spot + down * 0.075, (0.21, 0.21), angle, age=0.78, strength=1.55, spread=0.015)
            for shift, length, tilt in ((-0.026, 0.31, -0.16), (0.017, 0.42, 0.07), (0.042, 0.23, 0.18)):
                centre = spot + down * (0.045 + 0.43 * length) + shift * np.array((down[1], -down[0]))
                canvas.stamp(DRIP, centre, (0.16, length), angle + tilt, age=0.79, strength=1.5, spread=0.009)
            continue
        else:
            canvas.stamp(SPRAY, spot, (0.47, 0.46), angle + 0.7 * k, age=0.65, strength=0.85)
        for aside, length, name in ((0.0, 0.45, DRIP), (-0.038, 0.43, RUN), (0.042, 0.34, RUN)):
            canvas.stamp(name, spot + down * 0.42 * length + aside * np.array((down[1], -down[0])), (length, length), angle,
                         flip=aside > 0, age=0.55, strength=1.4)
    lining = 1.0 - smooth_step(0.15, 0.156, rim)
    # Cloth on a cheek is wet, but it is not buried under river mud.
    stained = np.maximum.reduce((drowned, 0.64 * smooth_step(0.055, 0.0, high - line), 0.51 * near - 0.29 * cling))
    for name, values in (("silt", silt), ("dikis", stitched), ("camur", mud), ("islak", np.clip(stained, 0.0, 1.0)),
                         ("astar", lining), ("yuz", cling), ("sizma", bleed), ("emilme", wicked),
                         ("tortu", np.clip(smooth_step(0.045, 0.004, abs(high - line)) * 1.25, 0.0, 1.0))):
        mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set(
            "value", np.ascontiguousarray(values, np.float32))
    mesh.shade_smooth()
    mesh.update()
    thick = quilt.modifiers.new("Kalinlik", "SOLIDIFY")
    thick.thickness = 0.006
    thick.offset = -1.0
    mesh.materials.append(quilt_material(size, canvas.images("Kursu_kan")))
    quilt["claude_scene"] = TAG
    return quilt


def build(parent_collection=None, seed=1, top_centre=(2.6, 2.805, 3.49),
          top_size=(1.04, 1.05), floor_z=2.955, sitters=((-1, 0, 0.29), (0, -1, 0.23),
                                                          (0, 1, -0.40)),
          foot_at=(-1, 0, -0.50), foot_out=0.63, twist=3.42, quilt_size=4.65, frames=45, watcher=0, watched=None,
          name="Kursu", obstacles=(), keep_helpers=False, leg_turn=0.62, flex=1.12):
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
    for old in list(collection.objects):
        if old.get("claude_scene") == TAG and old.name in {name + suffix for suffix in ("_ayak", "_yorgan", "_suruklenme")}:
            mesh = old.data
            bpy.data.objects.remove(old)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)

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
    faces, bodies, supports = [], [], []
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
        seat = Vector((edge.x, edge.y, floor_z)) + n * room
        body, nose, middle, anchors = _sitter(collection, seat, -n, rng, k, watched if k == watcher else None)
        supports.extend(anchors)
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
    the_leg = leg(collection, ankle, out, twist=twist, flex=flex, side=1.0 if off >= 0 else -1.0,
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
    quilt = sheet(collection, lo, hi, start, turn, name + "_yorgan", walls, cell=0.030)
    drape(quilt, frames, supports)
    _turn_back(quilt, ankle, out)
    dress(quilt, floor_z, faces, size, seed, bodies, (c - half - UP * (c.z - floor_z), c + half),
          watcher if watched is not None else None)

    for h in ([] if keep_helpers else helpers):
        mesh = h.data
        bpy.data.objects.remove(h)
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    the_leg.modifiers.remove(the_leg.modifiers["Collision"])
    boards = [o for o in bpy.context.scene.objects if o.name.startswith(("D5_K4_8_Board_", "D5_K4_3_FallenBoard"))
              and o.visible_get() and abs((o.matrix_world @ Vector(o.bound_box[6])).z - floor_z) < 0.25]
    if boards:
        _drag(collection, ankle, out, boards, name + "_suruklenme")
    return [quilt, the_leg]
