"""The sofa's sagging sedir and its cushions."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.merdiven import _along  # noqa: E402
from parca.ortak import material, new_object, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

TILE = 4.2
X0, X1, YB, YF = 7.85, 12.15, -0.90, -0.30
POST = 0.068              # the posts' section
CROSS_H, CROSS_D = 0.083, 0.07
DECK_T, DECK_W, DECK_Y0, DECK_Y1 = 0.043, 0.178, -0.877, -0.322
FRONT_H, FRONT_D = 0.09, 0.078
BACK_H, BACK_D = 0.07, 0.05
BOARD_T, BOARD_H = 0.028, 0.26     # the backrest: a sawn board 2.8 cm thick
SEAT = 0.325              # the deck's height over the floor
SAG = -0.03               # how far the deck's middle has come down


def _project(face, uv, origin, grain, across, offset):
    """Keep scale on the arris as well as on the flat."""
    n = face.normal
    u = (grain - n * grain.dot(n)).normalized()
    v = n.cross(u)
    if v.dot(across) < 0:
        v.negate()
    for loop in face.loops:
        delta = loop.vert.co - origin
        loop[uv].uv = (offset[0] + u.dot(delta), offset[1] + v.dot(delta))


class _Group:
    """Dressed boards, with local Z along the grain."""

    def __init__(self, rng):
        self.bm, self.rng = bmesh.new(), rng
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add(self, matrix, width, depth, length, shape=None, step=0.07, wear=0.003,
            bow=0.001, twist_deg=0.25, top_break=0.0):
        rng = self.rng
        part = bmesh.new()
        uv = part.loops.layers.uv.new("UVMap")
        count = max(2, math.ceil(length / step))
        rings = []
        for i in range(count + 1):
            rings.append([part.verts.new((a * width / 2, b * depth / 2, length * i / count))
                          for a, b in ((-1,-1), (1,-1), (1,1), (-1,1))])
        for a, b in zip(rings, rings[1:]):
            for j in range(4):
                part.faces.new((a[j-1], a[j], b[j], b[j-1]))
        part.faces.new(rings[0][::-1])
        part.faces.new(rings[-1])
        if top_break:
            # Split across the width, leaving the long fibres at the break.
            ends = [e for e in part.edges if abs(e.verts[0].co.y-e.verts[1].co.y) > depth * 0.9]
            bmesh.ops.subdivide_edges(part, edges=ends, cuts=8, use_grid_fill=True)
            for v in part.verts:
                if v.co.z > length - 0.001:
                    k = round(9 * (v.co.y / depth + 0.5))
                    v.co.z -= top_break * (0.1 + 0.65 * ((k * 7) % 11) / 10)
        part.normal_update()
        edges = [e for e in part.edges if e.calc_face_angle() > 0.6]
        bevel = min(wear, 0.004, width * 0.22, depth * 0.22)
        bmesh.ops.bevel(part, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        twist = math.radians(rng.uniform(-twist_deg, twist_deg))
        warp = rng.uniform(-bow, bow)
        for vert in part.verts:
            p = vert.co
            t = p.z / length
            p.rotate(Matrix.Rotation(t * twist, 3, "Z"))
            p.y += warp * math.sin(math.pi * t)
            if shape:
                vert.co = shape(p)
        part.normal_update()
        if top_break:
            # Split twisted facets at the torn end before projecting them.
            warped = [f for f in part.faces if any(
                abs((e.verts[0].co - e.verts[1].co).normalized().dot(f.normal)) > 0.25
                for e in f.edges)]
            if warped:
                bmesh.ops.triangulate(part, faces=warped)
                part.normal_update()
        du = rng.random() * TILE
        # Centres of the thirteen horizontal planks.
        dv = (rng.randrange(13) + 1) * TILE / 13
        x, y, z = Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))
        for f in part.faces:
            p = f.calc_center_median()
            if abs(f.normal.z) > 0.85:
                _project(f, uv, p, x, y, (du + p.x, dv + p.y))
            else:
                across = x if abs(f.normal.y) > abs(f.normal.x) else y
                _project(f, uv, p, z, across, (du + p.z, dv + p.dot(across)))
        part.transform(matrix)
        verts = {v: self.bm.verts.new(v.co) for v in part.verts}
        for f in part.faces:
            copy = self.bm.faces.new([verts[v] for v in f.verts])
            for a, b in zip(copy.loops, f.loops):
                a[self.uv].uv = b[uv].uv
        part.free()

    def done(self, name, collection, mat):
        obj = new_object(name, self.bm, collection, sharp_angle=32)
        obj.data.materials.append(mat)
        assert list(obj.data.uv_layers.keys()) == ["UVMap"]
        return obj


def _wood():
    def build(make):
        folder = source() / "materials" / "weathered_brown_planks"
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1/TILE, 1/TILE, 1)}).outputs[0]

        def tex(kind):
            img = scan(next(folder.glob(f"*_{kind}_*.jpg")), kind != "diff")
            return make("TexImage", {"Vector": place}, image=img).outputs["Color"]

        base = make("HueSaturation", {"Color": tex("diff"), "Saturation": 0.63, "Value": 0.83}).outputs[0]
        normal = make("NormalMap", {"Color": tex("nor_gl"), "Strength": 1.15}, uv_map="UVMap").outputs[0]
        bsdf = make("BsdfPrincipled", {"Base Color": base, "Roughness": tex("rough"),
                                       "Normal": normal, "Specular IOR Level": 0.17})
        make("OutputMaterial", {"Surface": bsdf.outputs[0]})
    return material("Parca_Sedir_Tahta", build)


def _ground(objects):
    """The floor's height under a point, from the topmost visible board below it."""
    def z(x, y):
        found = []
        for o in objects:
            inside = o.matrix_world.inverted()
            start = inside @ Vector((x, y, 4.2))
            hit, point, *_ = o.ray_cast(start, (inside.to_3x3() @ Vector((0, 0, -1))).normalized(), distance=1.4)
            if hit:
                found.append((o.matrix_world @ point).z)
        return max(found, default=None)
    return z


def _sag(x):
    """How far the deck has come down at x: nothing at the ends, 3 cm in the middle."""
    t = min(max((x - X0) / (X1 - X0), 0.0), 1.0)
    return SAG * math.sin(math.pi * t) ** 1.2


def _dip(length, drop):
    """A board broken across: its torn end dips by drop (local X is up, local Z along it)."""
    def shape(p):
        t = min(max(p.z / max(length, 1e-6), 0.0), 1.0)
        p = p.copy()
        p.x -= drop * t * t * (3 - 2 * t)
        return p
    return shape


def _bend(origin_x):
    """A member laid along X follows the deck's sag (local X is up, local Z runs along it)."""
    def shape(p):
        p = p.copy()
        p.x += _sag(origin_x + p.z)
        return p
    return shape


def _ratios(objects):
    """Measure all four sides of each face on the finished timber."""
    worst = []
    for obj in objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        uv = bm.loops.layers.uv["UVMap"]
        for face in bm.faces:
            ratios = [(l[uv].uv - l.link_loop_next[uv].uv).length / l.edge.calc_length()
                      for l in face.loops]
            worst.append((max(abs(r-1) for r in ratios), obj.name, face.index, min(ratios), max(ratios)))
        bm.free()
    for _, name, index, low, high in sorted(worst, reverse=True)[:5]:
        print(f"{name} face {index}: UV/3D {low:.5f}..{high:.5f}")
    assert all(lo >= 0.8 and hi <= 1.25 for _, _, _, lo, hi in worst)


def _gaps(objects, floor_at):
    """The nearest gap from each member to the floor boards or to another member's surface, and
    how far the lowest part of a member reaches below the floor under it."""
    trees = []
    for o in objects:
        mw = o.matrix_world
        verts = [mw @ v.co for v in o.data.vertices]
        trees.append((o, BVHTree.FromPolygons(verts, [p.vertices for p in o.data.polygons]), verts))
    def box(pts):
        return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
    worst, sink = 0.0, -9.9
    for o, tree, verts in trees:
        best = 9.9
        low, high = box(verts)
        for other, other_tree, other_pts in trees:
            if other is o:
                continue
            olow, ohigh = box(other_pts)
            if any(high[i] + 0.08 < olow[i] or ohigh[i] + 0.08 < low[i] for i in range(3)):
                continue          # the two cannot touch
            for p in verts[::4]:
                hit = other_tree.find_nearest(p, 0.2)
                if hit[0] is not None and hit[3] < best:
                    best = hit[3]
        worst = max(worst, 0.0 if best > 0.2 else best)
        if best > 0.005:
            print(f"  {o.name}: {best * 1000:.1f} mm from the nearest member")
        low = min(verts, key=lambda p: p.z)
        under = floor_at(low.x, low.y)
        if under is not None:
            sink = max(sink, under - low.z)
    return worst, sink


def _hide_reserve():
    """The old plain box under the windows; a second call finds nothing to hide."""
    hidden = 0
    for o in bpy.context.scene.objects:
        if o.name.startswith("Reserve_S-SEDIR-SAH"):
            o.hide_render = o.hide_viewport = True
            hidden += 1
    return hidden


def _finish_seat(obj):
    """Join the cord ends and keep the cover crop as a corner attribute."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    ends = sorted({v for e in bm.edges if e.is_boundary for v in e.verts}, key=lambda v:v.index)
    if len(ends) == 10:
        a, b = ends[:5], ends[5:]
        turn = min(range(5), key=lambda j: sum((a[i].co-b[(i+j)%5].co).length for i in range(5)))
        bmesh.ops.weld_verts(bm, targetmap={b[(i+turn)%5]:a[i] for i in range(5)})
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    crop = [(l.uv.x, l.uv.y, 0) for l in mesh.uv_layers["Yuz"].data]
    mesh.uv_layers.remove(mesh.uv_layers["Yuz"])
    attr = mesh.attributes.new("CoverCrop","FLOAT_VECTOR","CORNER")
    attr.data.foreach_set("vector", [value for uv in crop for value in uv])
    base = mesh.materials[0]
    name = "Parca_Sedir_" + base.name
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = base.copy()
        mat.name = name
        tree = mat.node_tree
        for node in list(tree.nodes):
            if node.type == "UVMAP" and node.uv_map == "Yuz":
                lookup = tree.nodes.new("ShaderNodeAttribute")
                lookup.attribute_name = "CoverCrop"
                for link in list(node.outputs["UV"].links):
                    tree.links.new(lookup.outputs["Vector"],link.to_socket)
                tree.nodes.remove(node)
    mesh.materials[0] = mat


@replaces("sofa_sedir")
def sofa(collection, seed=1, name="Sofa_Sedir"):
    """The sedir in the sofa's south bay; returns its members. An earlier call's are replaced.
    The sofa's floor boards must be visible: every member measures the floor under itself."""
    bpy.context.view_layer.update()
    rng = seeded(seed)
    mat = _wood()
    boards = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get()
              and (o.name == "Doseme_sofa" or "Sofa_Zemin" in o.name or "_Plank_" in o.name or o.name.startswith("Floor_"))]
    z_floor = _ground(boards)

    def floor_at(x, y):
        got = z_floor(x, y)
        if got is None:
            print(f"{name}: no floor under ({x:.2f}, {y:.2f}), taken as 2.95")
        return 2.95 if got is None else got

    def rest(x, y, half_x, half_y):
        """The highest floor under a foot, so nothing sinks into a rising board."""
        pts = [floor_at(x + half_x * i, y + half_y * j) for i in (-0.6, 0.0, 0.6) for j in (-0.6, 0.0, 0.6)]
        return max(pts) - 0.001

    # The deck's height: the floor's middle over the footprint, then the sag on top of it.
    samples = sorted(floor_at(X0 + (X1 - X0) * i / 6, -0.6) for i in range(7))
    z0 = 0.5 * (samples[len(samples) // 2 - 1] + samples[len(samples) // 2])
    top = z0 + SEAT

    def deck_bottom(x):
        return top + _sag(x) - DECK_T

    xs = [X0 + 0.05, X0 + 1.42, X0 + 2.83, X1 - 0.05]

    # --- The frame: four posts (front pair under the front rail, back pair under a cross rail),
    # a cross rail over each pair, a front rail and a back rail under the deck's edges.
    posts = _Group(rng)
    for x in xs:
        for y, under in ((-0.865, CROSS_H), (-0.361, FRONT_H)):
            low = rest(x, y, POST / 2, POST / 2)
            tall = top + _sag(x) - under - low
            posts.add(_along(Vector((x, y, low)), Vector((x + rng.gauss(0, 0.004), y, low + tall))),
                      POST, POST, tall, step=0.05, wear=0.005, bow=0.002, twist_deg=1.0)

    rails = _Group(rng)
    for x in xs:
        span = DECK_Y1 - (-0.88)
        start = Vector((x, -0.88, deck_bottom(x) - CROSS_H / 2))
        rails.add(_along(start, start + Vector((0, span, 0)), up=Vector((1, 0, 0))),
                  CROSS_D, CROSS_H, span, step=0.05, wear=0.005, bow=0.0015)
    span = X1 - X0 - 0.06
    a = Vector((X0 + 0.03, -0.361, deck_bottom(X0 + 0.03) - FRONT_H / 2))
    rails.add(_along(a, a + Vector((span, 0, 0)), up=Vector((0, 0, 1))),
              FRONT_H, FRONT_D, span, shape=_bend(X0 + 0.03), step=0.06, wear=0.006, bow=0.0)
    a = Vector((X0 + 0.03, -0.872, deck_bottom(X0 + 0.03) - BACK_H / 2))
    rails.add(_along(a, a + Vector((span, 0, 0)), up=Vector((0, 0, 1))),
              BACK_H, BACK_D, span, shape=_bend(X0 + 0.03), step=0.06, wear=0.005, bow=0.0)

    # Deck boards run across the depth.
    deck = _Group(rng)
    count = 23
    pitch = (X1 - X0 - 0.07 - DECK_W) / (count - 1)
    break_at = rng.randrange(8, 15)
    for k in range(count):
        x = X0 + 0.035 + DECK_W / 2 + k * pitch
        z = top + _sag(x) - DECK_T / 2
        dress = dict(step=0.055, wear=0.004, bow=0.0008, twist_deg=0.8)
        if k == break_at:
            # Torn in two: both ends still rest on their rails, the break has dropped inwards.
            cut = DECK_Y0 + 0.30 + rng.uniform(-0.04, 0.04)
            front = DECK_Y1 - cut
            deck.add(_along(Vector((x, DECK_Y1, z)), Vector((x, cut, z)), up=Vector((0, 0, 1))),
                     DECK_T, DECK_W, front, shape=_dip(front, rng.uniform(0.008, 0.016)),
                     top_break=0.05, **dress)
            back = cut - 0.014 - DECK_Y0
            deck.add(_along(Vector((x, DECK_Y0, z - 0.006)), Vector((x, DECK_Y0 + back, z - 0.006)),
                            up=Vector((0, 0, 1))),
                     DECK_T, DECK_W, back, shape=_dip(back, rng.uniform(0.014, 0.024)),
                     top_break=0.05, **dress)
            continue
        deck.add(_along(Vector((x, DECK_Y0, z)), Vector((x, DECK_Y1, z)), up=Vector((0, 0, 1))),
                 DECK_T, DECK_W, DECK_Y1 - DECK_Y0, **dress)

    # --- A plinth set back 3.5 cm under the front skirt: the bench stands on something solid.
    floor_mid = floor_at(0.5 * (X0 + X1), -0.276)
    a = Vector((X0 + 0.05, -0.276, floor_mid + 0.045))
    rails.add(_along(a, a + Vector((span - 0.04, 0, 0)), up=Vector((0, 0, 1))),
              0.09, 0.030, span - 0.04, step=0.08, wear=0.004, bow=0.001, twist_deg=0.4)

    # --- The backrest: one sawn board 2.8 cm thick with eased edges, its grain along the span,
    # standing on the deck's back edge.
    back = _Group(rng)
    a = Vector((X0 + 0.03, -0.877 + BOARD_T / 2, top + _sag(X0 + 0.03) + BOARD_H / 2))
    back.add(_along(a, a + Vector((span, 0, 0)), up=Vector((0, 0, 1))),
             BOARD_H, BOARD_T, span, step=0.09, wear=0.006, bow=0.003,
             twist_deg=0.8, shape=_bend(X0 + 0.03))

    # --- The front: upright boards, worn round, 12 to 24 cm wide, a pair of gaps between.
    panel = _Group(rng)
    x = X0 + 0.006
    widths = []
    while True:
        left = X1 - 0.006 - x
        if left < 0.12:
            break
        w = rng.uniform(0.12, 0.24)
        if left - w < 0.12:            # no sliver against the end
            w = left if left <= 0.24 else (left - 0.004) / 2
        widths.append((x, w))
        x += w + rng.uniform(0.002, 0.008)
    gone, hanging = rng.sample(range(1, len(widths) - 1), 2)
    for k, (x, w) in enumerate(widths):
        if k == gone:
            continue
        low = rest(x + w / 2, -0.311, w / 2, BOARD_T / 2)
        top_at = deck_bottom(x + w / 2) - FRONT_H
        tall = top_at - low
        if tall < 0.05:
            continue
        if k == hanging:
            # One nail at its head: swung out from the rail, its foot a breath off the floor.
            angle = math.radians(rng.uniform(8.0, 12.0))
            way = Vector((rng.gauss(0, 0.02), math.sin(angle), -math.cos(angle)))
            head = Vector((x + w / 2, -0.333, top_at))
            panel.add(_along(head, head + way * (tall - 0.003), up=Vector((1, 0, 0))),
                      w, BOARD_T, tall - 0.003, step=0.05, wear=0.006, bow=0.003)
        else:
            lean = Vector((rng.gauss(0, 0.002), rng.gauss(0, 0.0015), 0))
            panel.add(_along(Vector((x + w / 2, -0.311, low)), Vector((x + w / 2, -0.311, low + tall)) + lean,
                             up=Vector((1, 0, 0))),
                      w, BOARD_T, tall, step=0.05, wear=0.006, bow=0.0025, twist_deg=0.8)

    made = [posts.done(f"{name}_direk", collection, mat), rails.done(f"{name}_kiris", collection, mat),
            deck.done(f"{name}_kuskandi", collection, mat), back.done(f"{name}_sirt", collection, mat),
            panel.done(f"{name}_on", collection, mat)]

    # --- Three old seat cushions, as the başoda lays them: two flat where they were left, the
    # third slid half over the front edge and hanging to the floor. Its own middle 1.1 m is bare.
    from parca.minder import _box, cushion
    ground = _box((X0, YB - 0.2, z0 - 0.05), (X1, YF + 0.4, z0))
    hard = [made[2].data, ground]
    seats, zc = [], None
    for tag, xc, kind, puff, turn, yc, tilt in (
            ("bati", 8.55, "dokuma", 86, 179, -0.60, 0.0),
            ("dogu", 10.75, "bordo", 92, 181, -0.60, 0.0),
            ("kayan", 11.55, "dokuma", 78, 176, -0.25, 24.0)):
        zc = top + _sag(xc)
        matrix = Matrix.Translation((xc, yc, zc + 0.07)) @ Euler((math.radians(tilt), 0.0, math.radians(turn))).to_matrix().to_4x4()
        extra = [made[4].data] if tag == "kayan" else []
        obj = cushion(collection, f"{name}_{tag}", 1.10, 0.55, matrix, hard + extra, puff=puff, kind=kind,
                      blunt=0.17, sag=0.09 if tag != "kayan" else 0.0, turn=len(seats), steps=48 if tag != "kayan" else 70)
        _finish_seat(obj)
        seats.append(obj)
        hard.append(obj.data)
    for mesh in (ground,):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    floors = [(o.matrix_world @ v.co).z for o in seats for v in o.data.vertices]
    front = max((o.matrix_world @ v.co).y for o in seats for v in o.data.vertices)
    print(f"{name}: cushions {len(seats)}, lowest at {min(floors) - z0:.3f} m over the floor, "
          f"the hanging one reaching y {front:.3f}, bare stretch 1.10 m between the first two")

    # --- Checks: nothing floats, nothing sinks, the sag is the deck's own.
    gap, sink = _gaps(made, floor_at)
    highest = max((o.matrix_world @ v.co).z for o in made for v in o.data.vertices)
    print(f"{name}: {len(widths) - 1} front boards ({min(w for _, w in widths) * 100:.0f}-"
          f"{max(w for _, w in widths) * 100:.0f} cm), 1 missing, 1 hanging, one deck board broken in two")
    print(f"{name}: middle of the deck {_sag(0.5 * (X0 + X1)) * 1000:.0f} mm lower, highest member "
          f"{highest - z0:.3f} m over the floor, nearest gap between members {gap * 1000:.1f} mm, "
          f"deepest below the floor {sink * 1000:.1f} mm")
    _ratios(made)
    print(f"{name}: old reserve box hidden: {_hide_reserve()}")
    return made + seats


if __name__ == "__main__":
    demo = bpy.data.collections.new("Sedir_ornek")
    bpy.context.scene.collection.children.link(demo)
    sofa(demo)
