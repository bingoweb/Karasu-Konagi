"""Shared mesh helpers for Claude's parts: plain bmesh, metres, no materials."""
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
