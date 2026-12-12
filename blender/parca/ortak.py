"""Shared helpers for Claude's parts: plain bmesh in metres, scan materials, clean rebuilds."""
import functools
import inspect
import math
import random

import bmesh
import bpy
from mathutils import Vector


def new_object(name, bm, collection, sharp_angle=35.0):
    """Turns a bmesh into a smooth-by-angle object in the collection and frees the bmesh."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def frames(points):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    tangents = []
    for i in range(len(points)):
        a = points[max(i - 1, 0)]
        b = points[min(i + 1, len(points) - 1)]
        tangents.append((b - a).normalized())
    up = Vector((0.0, 0.0, 1.0))
    normal = tangents[0].cross(up)
    if normal.length < 1e-6:
        normal = tangents[0].cross(Vector((1.0, 0.0, 0.0)))
    normal.normalize()
    result = []
    for tangent in tangents:
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        result.append((tangent, normal, tangent.cross(normal).normalized()))
    return result


def tube(bm, points, radii, sides, rng, wobble=0.12, cap_base=True):
    """Quad-ring tube along points; the last ring closes to a tip vertex, the base gets a flat cap."""
    rings = []
    twist = rng.uniform(0, math.tau)
    for point, radius, (_, normal, binormal) in zip(points[:-1], radii[:-1], frames(points)[:-1]):
        ring = []
        squash = 1.0 + rng.uniform(-wobble, wobble)
        for k in range(sides):
            angle = twist + math.tau * k / sides
            r = radius * (1.0 + rng.uniform(-wobble, wobble) * 0.5)
            offset = normal * (math.cos(angle) * r * squash) + binormal * (math.sin(angle) * r / squash)
            ring.append(bm.verts.new(point + offset))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    tip = bm.verts.new(points[-1])
    last = rings[-1]
    for k in range(sides):
        bm.faces.new((last[k], last[(k + 1) % sides], tip))
    if cap_base:
        bm.faces.new(list(reversed(rings[0])))
    return rings


def seeded(seed):
    return random.Random(seed)


def material(name, fill):
    """The material of that name; made once by fill(make), where make(kind, {input: value or
    socket}, **properties) adds a shader node. A failed fill (a scan is missing) leaves nothing."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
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
    try:
        fill(make)
    except BaseException:
        bpy.data.materials.remove(mat)
        raise
    return mat


def scan(path, data=False):
    """The photograph at that path, loaded once; data: not a colour map."""
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return image


def own(block, name):
    """Marks a material or image as made for that one part, so it goes when the part is replaced."""
    block["claude_name"] = name
    return block


def replaces(part):
    """For a builder with a name argument: what its last call with the same name left (found by its
    mark, whatever it is called now) goes once the new one stands. A call that fails removes its
    own pieces and leaves the earlier ones as they were. A copy carries the mark and goes too:
    delete its claude_name to keep it."""
    kinds = ("objects", "meshes", "hair_curves", "materials", "images")

    def blocks():
        return [b for kind in kinds for b in getattr(bpy.data, kind)]

    def wrap(build):
        signature = inspect.signature(build)

        @functools.wraps(build)
        def again(*args, **options):
            call = signature.bind(*args, **options)
            call.apply_defaults()
            name = call.arguments["name"]
            old = [o for o in bpy.data.objects if o.get("claude_part") == part and o.get("claude_name") == name]
            old += {o.data.session_uid: o.data for o in old if o.data}.values()
            old += [b for b in (*bpy.data.materials, *bpy.data.images) if b.get("claude_name") == name and b.get("claude_part", part) == part]
            names = [b.name for b in old]
            for b in old:
                b.name = "Eski_parca"   # the new pieces take the names
            before = {b.session_uid for b in blocks()}
            try:
                made = build(*args, **options)
            except BaseException:
                bpy.data.batch_remove([b for b in blocks() if b.session_uid not in before])
                for b, was in zip(old, names):
                    b.name = was
                raise
            for b in blocks():
                if b.session_uid not in before and (isinstance(b, bpy.types.Object) or b.get("claude_name") == name):
                    b["claude_part"], b["claude_name"] = part, name
            things = [b for b in old if isinstance(b, bpy.types.Object)]
            rest = [b for b in old if not isinstance(b, bpy.types.Object)]
            bpy.data.batch_remove(things)
            for b in rest:   # data, then materials, then images: each frees the next
                if not b.users:
                    bpy.data.batch_remove([b])
            return made
        return again
    return wrap
