"""Conservative scan repairs; failed attempts never rewrite the source mesh."""
from collections import Counter
import hashlib
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close_small_holes(obj, max_diameter_m=0.02):
    """Fill only simple small boundaries, retaining source vertices and faces."""
    require(obj.type == "MESH" and obj.mode == "OBJECT", "Object-mode mesh required")
    require(math.isfinite(max_diameter_m) and max_diameter_m > 0, "Invalid hole limit")
    bpy.context.view_layer.update()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    try:
        uv = bm.loops.layers.uv.active
        require(uv is not None, "Missing source UV")
        boundary = {edge for edge in bm.edges if edge.is_boundary}
        if not boundary:
            return []
        original_vertices = Counter(tuple(v.co) for v in bm.verts)

        def key(face):
            return tuple(sorted(tuple(v.co) for v in face.verts))

        original_faces = Counter(key(face) for face in bm.faces)
        repairs = []
        bm.normal_update()
        while boundary:
            seed = next(iter(boundary))
            cluster, pending = {seed}, [seed]
            while pending:
                edge = pending.pop()
                for vertex in edge.verts:
                    for neighbor in vertex.link_edges:
                        if neighbor in boundary and neighbor not in cluster:
                            cluster.add(neighbor)
                            pending.append(neighbor)
            boundary -= cluster
            vertices = {vertex for edge in cluster for vertex in edge.verts}
            require(3 <= len(cluster) <= 8 and len(cluster) == len(vertices), "Not a small simple boundary")
            require(all(sum(v in e.verts for e in cluster) == 2 for v in vertices), "Noncyclic boundary")
            world = [obj.matrix_world @ vertex.co for vertex in vertices]
            diameter = max((a-b).length for a in world for b in world)
            require(diameter <= max_diameter_m, f"Large hole needs custom repair: {diameter:.6f} m")
            anchors = {}
            for edge in cluster:
                old = edge.link_faces[0]
                a,b = edge.verts
                ua = next(loop[uv].uv.copy() for loop in old.loops if loop.vert == a)
                ub = next(loop[uv].uv.copy() for loop in old.loops if loop.vert == b)
                third = next(loop for loop in old.loops if loop.vert not in (a,b))
                anchors[frozenset((a,b))] = (a,b,ua,ub,third[uv].uv.copy(),old.normal.copy(),old.material_index,old.smooth)
            before = set(bm.faces)
            filled = bmesh.ops.holes_fill(bm, edges=list(cluster), sides=len(cluster))["faces"]
            require(bool(filled), "Hole fill failed")
            bmesh.ops.triangulate(bm, faces=filled, quad_method="BEAUTY", ngon_method="BEAUTY")
            new_faces = [face for face in bm.faces if face not in before]
            require(len(new_faces) == len(cluster)-2, "Unexpected triangulation")
            bm.normal_update()
            for face in new_faces:
                candidates = []
                for edge in face.edges:
                    anchor = anchors.get(frozenset(edge.verts))
                    if anchor is None:
                        continue
                    a,b,ua,ub,uc,normal,material,smooth = anchor
                    c = next(v for v in face.verts if v not in (a,b))
                    p,q,du = b.co-a.co,c.co-a.co,ub-ua
                    if p.length < 1e-9 or du.length < 1e-8:
                        continue
                    t = q.dot(p)/p.length_squared
                    h = (q-t*p).length/p.length
                    side = du.x*(uc.y-ua.y)-du.y*(uc.x-ua.x)
                    if abs(side) < 1e-12 or h < 1e-8:
                        continue
                    guess = ua+t*du+(-1 if side>0 else 1)*h*Vector((-du.y,du.x))
                    if not all(0 <= value <= 1 for value in guess):
                        continue
                    candidates.append((face.normal.dot(normal),a,b,c,ua,ub,guess,material,smooth))
                require(bool(candidates), "No continuous source UV chart")
                _,a,b,c,ua,ub,uc,material,smooth = max(candidates,key=lambda item:item[0])
                face.material_index = material
                face.smooth = smooth
                for loop in face.loops:
                    loop[uv].uv = ua if loop.vert == a else ub if loop.vert == b else uc
            repairs.append({"boundary_edges":len(cluster),"added_triangles":len(new_faces),"diameter_m":diameter})
        require(Counter(tuple(v.co) for v in bm.verts) == original_vertices, "Source vertices changed")
        after = Counter(key(face) for face in bm.faces)
        require(all(after[k] >= n for k,n in original_faces.items()), "Source faces removed")
        require(all(edge.is_manifold for edge in bm.edges), "Mesh remains nonmanifold")
        bm.to_mesh(obj.data)
        obj.data.update()
        return repairs
    finally:
        bm.free()


EPS = 1e-12


def signed_areas(uv):
    a = uv[:,1]-uv[:,0]
    b = uv[:,2]-uv[:,0]
    return (a[:,0]*b[:,1]-a[:,1]*b[:,0])/2


def geometry_fingerprint(mesh):
    mesh.calc_loop_triangles()
    vertices = np.empty(len(mesh.vertices)*3,dtype=np.float32)
    triangles = np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
    mesh.vertices.foreach_get("co",vertices)
    mesh.loop_triangles.foreach_get("vertices",triangles)
    return hashlib.sha256(vertices.tobytes()+triangles.tobytes()).hexdigest()


def repair_collapsed_uv(mesh, resolution=4096):
    """Try sub-two-texel UV repairs; ambiguous islands remain untouched."""
    require(resolution > 0, "Invalid texture resolution")
    mesh.calc_loop_triangles()
    require(mesh.uv_layers.active is not None, "Missing source UV layer")
    layer = mesh.uv_layers.active.uv
    n = len(mesh.loop_triangles)
    raw = np.empty(len(mesh.loops)*2,dtype=np.float32)
    layer.foreach_get("vector",raw)
    original = raw.reshape(-1,2).copy()
    coords = original.astype(np.float64)
    vertices = np.empty(n*3,dtype=np.int32)
    loops = np.empty(n*3,dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices",vertices)
    mesh.loop_triangles.foreach_get("loops",loops)
    vertices,loops = vertices.reshape(-1,3),loops.reshape(-1,3)
    physical_area = np.array([tri.area for tri in mesh.loop_triangles],dtype=np.float64)
    original_areas = signed_areas(coords[loops])
    require(np.isfinite(coords).all(), "Nonfinite source UV")
    bad = np.flatnonzero(np.abs(original_areas)<EPS)
    before = geometry_fingerprint(mesh)
    repairs = []
    for fi in bad:
        face = vertices[fi]
        uv = coords[loops[fi]]
        areas = signed_areas(coords[loops])
        if abs(areas[fi]) >= EPS:
            continue
        adjacent = np.flatnonzero((np.isin(vertices,face).sum(axis=1)==2)&(np.abs(areas)>=EPS)&(physical_area>0))
        require(len(adjacent)>=2, f"Insufficient valid adjacent triangles: {fi}")
        signs = np.sign(areas[adjacent])
        require(np.all(signs==signs[0]), f"Ambiguous adjacent winding: {fi}")
        sign = float(signs[0])
        target = float(np.median(np.abs(areas[adjacent])/physical_area[adjacent])*physical_area[fi])
        require(target>EPS, "Degenerate source triangle")
        best = None
        for corner,vi in enumerate(face):
            match = (vertices==vi)&np.all(np.abs(coords[loops]-uv[corner])<=1e-8,axis=2)
            affected = np.flatnonzero(match.any(axis=1))
            affected_loops = np.unique(loops[match])
            base = coords[loops[affected]].copy()
            prev = areas[affected]
            local = int(np.flatnonzero(affected==fi)[0])
            neighbors = affected!=fi
            if not np.all(np.abs(prev[neighbors])>=EPS):
                continue
            for dx in np.arange(-16,17)*0.000025:
                for dy in np.arange(-16,17)*0.000025:
                    delta = np.array([dx,dy])
                    if np.linalg.norm(delta)*resolution>2:
                        continue
                    new = base.copy()
                    new[match[affected]] += delta
                    new = new.astype(np.float32).astype(np.float64)
                    if np.any(new<0) or np.any(new>1):
                        continue
                    updated = signed_areas(new)
                    area = updated[local]*sign
                    if not 0.35*target<=area<=2.5*target:
                        continue
                    p,q = prev[neighbors],updated[neighbors]
                    if not np.all(p*q>0):
                        continue
                    ratios = np.abs(q/p)
                    if not np.all((ratios>=0.65)&(ratios<=1.5)):
                        continue
                    score = float(np.sum(np.abs(np.log(ratios)))+0.5*abs(math.log(area/target))+100*np.linalg.norm(delta))
                    if best is None or score<best[0]:
                        best = (score,affected_loops.copy(),delta.copy(),float(area))
        require(best is not None, f"No topology-preserving UV repair: {fi}")
        _,chosen,delta,new_area = best
        old_coords = coords[chosen].copy()
        coords[chosen] = (coords[chosen]+delta).astype(np.float32)
        px = float(np.linalg.norm(coords[chosen]-old_coords,axis=1).max()*resolution)
        repairs.append({"face":int(fi),"new_uv_area":new_area,"max_displacement_pixels":px})
    final = signed_areas(coords[loops])
    valid = np.abs(original_areas)>=EPS
    require(np.isfinite(final).all() and np.all(np.abs(final)>=EPS), "Collapsed UV remains")
    require(np.all(original_areas[valid]*final[valid]>0), "UV repair inverted neighboring faces")
    ratios = np.abs(final[valid]/original_areas[valid])
    require(np.all((ratios>=0.65)&(ratios<=1.5)), "UV repair distorts neighbors")
    require(np.all(np.linalg.norm(coords-original,axis=1)*resolution <= 2.001), "Cumulative displacement exceeds two texels")
    layer.foreach_set("vector",np.ascontiguousarray(coords,dtype=np.float32).reshape(-1))
    mesh.update()
    after = geometry_fingerprint(mesh)
    if before != after:
        layer.foreach_set("vector",original.reshape(-1))
        mesh.update()
        raise RuntimeError("UV repair changed geometry")
    for repair in repairs:
        repair["geometry_sha256"] = after
    return repairs
