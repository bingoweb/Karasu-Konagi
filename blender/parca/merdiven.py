"""The sofa's attic stair after decades of damp (frame 3), Claude's part (docs/codex/GEOMETRY.md §5).

A narrow service stair: two string boards that have sagged in the middle, treads housed between
them without risers, so the dark shows through, each worn hollow by feet and slipped its own
way; one tread has snapped and its halves hang from the strings. The rail has come off the foot
post and dropped, balusters are missing, snapped, leaning or hang from the rail, and some lie
under the stair. Each member is a hand-dressed timber (kirik_korkuluk.timber) with the
rotten-wood scan along its grain and the dust scan on what faces up.

build() puts the foot at the origin: the stair climbs along +Y, its width is along X, the open
side (the balustrade) is at -X. The treads' tops keep the plan's walking line (plan/konak.json
M-CATI) within 5 cm, the snapped one excepted.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.kirik_korkuluk import timber  # noqa: E402
from parca.ortak import material as scans_material, new_object, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

WOOD, DUST = "old_rotten_wood_vlzhfekn", "brown_mud_dry"


def _fill(make):
    def scans(folder, patterns, tile):
        place = make("Mapping", {"Vector": make("UVMap", uv_map="UVMap").outputs["UV"],
                                 "Scale": (1 / tile, 1 / tile, 1.0)}).outputs["Vector"]
        return [make("TexImage", {"Vector": place}, image=scan(next((source() / "materials" / folder).glob(pattern)), k > 0)).outputs["Color"]
                for k, pattern in enumerate(patterns)]

    colour, rough, bend = scans(WOOD, ("*_BaseColor.jpg", "*_Roughness.jpg", "*_Normal.jpg"), 1.5)
    dirt = scans(DUST, ("*_diff_*.jpg",), 1.1)[0]
    plain = make("HueSaturation", {"Saturation": 0.35, "Value": 1.6, "Color": colour}).outputs["Color"]
    plain = make("Mix", {"Factor": 1.0, "A": plain, "B": (0.80, 0.66, 0.52, 1.0)}, data_type="RGBA", blend_type="MULTIPLY").outputs["Result"]
    normal = make("NormalMap", {"Color": bend, "Strength": 1.3}, uv_map="UVMap").outputs["Normal"]
    up = make("SeparateXYZ", {"Vector": normal}).outputs["Z"]
    lies = make("MapRange", {"Value": up, "From Min": 0.55, "From Max": 0.97, "To Max": 0.55},
                interpolation_type="SMOOTHSTEP").outputs["Result"]
    grey = make("HueSaturation", {"Saturation": 0.55, "Value": 0.8, "Color": dirt}).outputs["Color"]
    bsdf = make("BsdfPrincipled", {
        "Base Color": make("Mix", {"Factor": lies, "A": plain, "B": grey}, data_type="RGBA").outputs["Result"],
        "Roughness": rough, "Specular IOR Level": 0.25, "Normal": normal})
    make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})


def wood():
    """The rotten-wood scan along U (metres), its moss greyed out, dust on what faces up."""
    return scans_material("Parca_Curuk_Ahsap", _fill)


def _torn(wide, length, tail, side):
    """Draws a broken end out to one side, so it ends in long splinters, not square."""
    def shape(p):
        t = max(0.0, min(1.0, (p.z - length + 0.3 * tail) / (1.1 * tail)))
        return Vector((p.x * (1 - 0.82 * t) + side * 0.40 * wide * t, p.y * (1 - 0.55 * t), p.z))
    return shape


class _Group:
    """Members gathered into one object; each is dressed lying along its own grain."""

    def __init__(self, rng):
        self.bm, self.rng = bmesh.new(), rng
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add(self, matrix, width, depth, length, shape=None, **how):
        """A timber (width on X, depth on Y, the grain on +Z) set by matrix. shape: a function
        that bends its points before they are placed."""
        part = bmesh.new()
        timber(part, self.rng, width, depth, length, **how)
        uv = part.loops.layers.uv.new("UVMap")
        du, dv = self.rng.uniform(0, 1.5), self.rng.uniform(0, 1.5)
        bmesh.ops.recalc_face_normals(part, faces=part.faces)
        for face in part.faces:
            n = face.normal
            for loop in face.loops:
                p = loop.vert.co
                if abs(n.z) > 0.8:   # a sawn or torn end: the fibres end on
                    loop[uv].uv = (p.x * 0.4 + du, p.y + dv)
                else:
                    across = p.y + 0.31 if abs(n.x) > abs(n.y) else p.x
                    loop[uv].uv = (p.z + du, across + dv)
        for v in part.verts:
            if shape:
                v.co = shape(v.co)
        part.transform(matrix)
        mesh = bpy.data.meshes.new("gecici")
        part.to_mesh(mesh)
        part.free()
        self.bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)

    def done(self, name, collection, mat):
        obj = new_object(name, self.bm, collection)
        if mat:
            obj.data.materials.append(mat)
        return obj


def _along(a, b, up=Vector((1.0, 0.0, 0.0)), roll=0.0):
    """A frame at a whose +Z points to b and whose X is as close to up as it can be."""
    z = (b - a).normalized()
    x = (up - z * up.dot(z)).normalized()
    frame = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return Matrix.Translation(a) @ frame @ Matrix.Rotation(roll, 4, "Z")


@replaces("merdiven")
def build(parent_collection=None, seed=1, steps=17, rise=0.19722, run=0.24, width=0.75, snapped=(8,),
          sag=0.028, rail_to=10, missing=(1, 5, 6, 12), broken=(3, 9, 14), hanging=(7,), fallen=3,
          ground=None, material=True, name="Merdiven"):
    """The stair; returns [strings, treads, balustrade, fallen balusters]. snapped: the treads
    (from 1) that broke in the middle. rail_to: the tread where the rail ends at its upper post.
    missing, broken, hanging: balusters (from 0, two per tread) that are gone, snapped or held
    only by the rail. ground: the floor's height at (x, y), both from the stair's foot, for what
    has fallen (default: flat). An earlier stair of the same name is replaced."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    mat = wood() if material else None
    slope = rise / run
    half = width / 2
    thick = 0.052          # the string boards
    length_y = steps * run

    def dip(y):
        """How far the whole stair has sunk at y: nothing at its ends."""
        t = max(0.0, min(1.0, y / length_y))
        return -sag * math.sin(math.pi * t) ** 1.2

    # --- The strings: closed boards, the treads' noses 3 cm inside their upper edge.
    strings = _Group(rng)
    for side in (-1, 1):
        foot = Vector((side * (half - thick / 2), -0.05, rise - 0.075 - 0.05 * slope))
        head = Vector((side * (half - thick / 2), length_y + 0.06, rise - 0.075 + (length_y + 0.06) * slope))
        span = (head - foot).length
        frame = _along(foot, head)

        def sink(p, span=span):
            p = p.copy()
            p.y += sag * math.sin(math.pi * max(0.0, min(1.0, p.z / span))) ** 1.2 * 0.8
            return p
        strings.add(frame, thick, 0.30, span, shape=sink, nx=5, ny=13, step=0.07, wear=0.007, bow=0.006, twist_deg=0.8)

    # --- The treads: hollow where feet fell, split, each slipped a little in its housing.
    treads = _Group(rng)
    inner = width - 2 * thick + 0.03

    def hollow(deep, nose):
        def shape(p):
            p = p.copy()
            across = math.exp(-(((p.z - inner / 2) / (0.26 * inner)) ** 2) * 0.5)
            front = max(0.0, min(1.0, (0.10 - p.x) / 0.16))     # -x is the nose
            if p.y > 0:
                p.y -= deep * across * (0.35 + 0.65 * front)
            if p.x < -0.10:
                p.x += nose * across
            return p
        return shape

    for k in range(1, steps + 1):
        y = (k - 0.5) * run
        top = k * rise + dip(y)
        tilt, yaw = rng.gauss(0.0, 0.012), rng.gauss(0.0, 0.010)
        slip = rng.uniform(-0.006, 0.004)
        left = Vector((-inner / 2, y - 0.012, top - 0.0235 + slip))
        frame = _along(left, left + Vector((1.0, yaw, tilt)), up=Vector((0, 1, 0)))
        shape = hollow(0.009 + rng.uniform(0, 0.007), 0.010 + rng.uniform(0, 0.010))
        board = dict(nx=11, ny=5, step=0.035, wear=0.006, bow=0.003, twist_deg=1.2)
        if k in snapped:
            # Both halves still hold in their housings and hang down, torn ends towards each other.
            at = inner * rng.uniform(0.42, 0.55)
            hang = frame @ Matrix.Rotation(0.62, 4, "X")
            treads.add(hang, 0.262, 0.042, at - 0.05, shape=shape, top_break=0.10, **board)
            far = frame @ Matrix.Translation((0, 0, inner)) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Rotation(0.36, 4, "X")
            treads.add(far, 0.262, 0.042, inner - at - 0.04, top_break=0.09, **board)
        else:
            treads.add(frame, 0.262 + rng.uniform(-0.006, 0.006), 0.042 + rng.uniform(-0.003, 0.004), inner, shape=shape, **board)

    # --- The balustrade on the open side.
    rails = _Group(rng)
    line = -half + thick / 2
    over = 0.86

    def edge(y):
        """The string's upper edge at y."""
        return rise - 0.075 + y * slope + 0.15 * math.sqrt(1 + slope * slope) + dip(y)

    foot_y, post_y = -0.02, rail_to * run
    rails.add(_along(Vector((line, foot_y, 0.0)), Vector((line - 0.035, foot_y - 0.03, 1.0))), 0.085, 0.085, edge(0) + over + 0.10,
              nx=7, ny=7, step=0.05, wear=0.010, bow=0.004)
    rails.add(_along(Vector((line, post_y, edge(post_y) - 0.16)), Vector((line - 0.012, post_y, edge(post_y) + 1.0))), 0.08, 0.08,
              over + 0.22, nx=7, ny=7, step=0.05, wear=0.010, bow=0.003)
    # The rail still hangs in the upper post; at the foot it has dropped off its tenon, outwards.
    low = Vector((line - 0.10, foot_y + 0.13, edge(0.13) + over - 0.17))
    high = Vector((line, post_y, edge(post_y) + over))
    span = (high - low).length
    rail = _along(low, high)
    rails.add(rail, 0.062, 0.075, span, nx=7, ny=7, step=0.06, wear=0.013, bow=0.018, twist_deg=3.0, bottom_break=0.05)

    def under_rail(y):
        t = (y - low.y) / (high.y - low.y)
        return low.lerp(high, max(0.0, min(1.0, t))) + Vector((0, 0, -0.03))

    size = 0.036
    for k in range(int((post_y - 0.12) / (run / 2))):
        y = 0.12 + k * run / 2
        if k in missing:
            continue
        base, head = Vector((line, y, edge(y) - 0.03)), under_rail(y)
        head.x += rng.gauss(0.0, 0.006)
        head.y += rng.gauss(0.0, 0.010)
        tall = (head - base).length
        dress = dict(nx=5, ny=5, step=0.05, wear=0.005, bow=0.005, twist_deg=4.0)
        wide = size * rng.uniform(0.92, 1.10)
        if k in broken:
            stub = tall * rng.uniform(0.25, 0.6)
            lean = Vector((rng.uniform(-0.10, 0.02), rng.uniform(-0.08, 0.08), 0))
            rails.add(_along(base, base + Vector((0, 0, 1)) + lean, roll=rng.uniform(-0.2, 0.2)), wide, wide, stub, top_break=0.19,
                      shape=_torn(wide, stub, 0.19, rng.choice((-1, 1))), **dress)
            if rng.random() < 0.6:
                rails.add(_along(head, head - Vector((0, 0, 1)) + 0.5 * lean), wide, wide, tall * 0.22, top_break=0.15,
                          shape=_torn(wide, tall * 0.22, 0.15, rng.choice((-1, 1))), **dress)
        elif k in hanging:
            # One nail still holds it: it hangs straight down beside the string.
            head.x = min(head.x - 0.012, line - thick / 2 - 0.030)
            rails.add(_along(head, head + Vector((-0.01, 0.03, -1.0))), wide, wide, tall * 0.96, top_break=0.06, **dress)
        else:
            rails.add(_along(base, head, roll=rng.gauss(0.0, 0.06)), wide, wide, tall, **dress)

    # --- What fell lies on the floor under the stair, clear of the way down.
    floor = _Group(rng)
    for k in range(fallen):
        long = rng.uniform(0.35, 0.78)
        turn = rng.gauss(0.0, 0.5) + (math.pi if k % 2 else 0.0)
        way = Vector((math.cos(turn), math.sin(turn), 0.0))
        a = Vector((rng.uniform(-0.1, 0.1), 0.85 + 0.46 * k + rng.uniform(-0.17, 0.17), 0.0)) - way * long / 2
        b = a + way * long
        for p in (a, b):
            p.z = (ground(p.x, p.y) if ground else 0.0) + size / 2 + 0.001
        floor.add(_along(a, b, up=Vector((0, 0, 1))), size, size, long, shape=_torn(size, long, 0.16, rng.choice((-1, 1))),
                  nx=5, ny=5, step=0.05, wear=0.005, bow=0.0, twist_deg=0.0, top_break=0.16, bottom_break=0.1 if k % 2 else 0.0)
    return [strings.done(f"{name}_limon", collection, mat), treads.done(f"{name}_basamak", collection, mat),
            rails.done(f"{name}_korkuluk", collection, mat), floor.done(f"{name}_dusen", collection, mat)]


def sofa(collection, seed=1, **options):
    """The stair where the konak has it (M-CATI); delete or hide the old M-CATI_* objects. The
    sofa's floor must be visible: the fallen balusters lie on it."""
    bpy.context.view_layer.update()
    foot = Vector((11.6, 1.5, 3.0))
    boards = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get()
              and ("_Plank_" in o.name or o.name.startswith("Floor_"))]

    def ground(x, y):
        """The highest board under that point; the floor sags there."""
        found = []
        for o in boards:
            inside = o.matrix_world.inverted()
            start = inside @ (foot + Vector((x, y, 0.2)))
            hit, point, *_ = o.ray_cast(start, (inside.to_3x3() @ Vector((0, 0, -1))).normalized(), distance=0.5)
            if hit:
                found.append((o.matrix_world @ point).z - foot.z)
        if not found:
            print(f"Merdiven: no visible floor under ({x:.2f}, {y:.2f}) from the foot, taken as flat")
        return max(found, default=0.0)
    out = build(collection, seed=seed, ground=ground, **options)
    for obj in out:
        obj.location = foot
    return out


if __name__ == "__main__":
    demo = bpy.data.collections.new("Merdiven_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=1)
