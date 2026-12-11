"""K2-5: model the hall post around its retained bearing using scanned decay."""
import json
import math

import bpy
from mathutils import Vector

from d5 import hall_silt, ortak


def scan_relief(scene, log):
    """Sample a real all-wood photogrammetry fragment, not its texture alone."""
    parent = bpy.data.collections.new("D5_HallRotSourceTemporary")
    scene.collection.children.link(parent)
    try:
        coll, objects, lo, hi = ortak.append_scan(scene, "rotted_wood", parent, log)
        if len(objects) != 1 or not objects[0].data.uv_layers:
            raise RuntimeError("Expected the indexed photographed rotted wood fragment")
        source = objects[0]
        source.hide_render = True
        source.hide_set(True)
        # Project the measured mesh relief onto a 48 x 48 grid. Sampling is
        # intentionally normalized; the source has no verified physical scale.
        extent = hi-lo
        count = 48
        bins = {}
        for vertex in source.data.vertices:
            p = source.matrix_world @ vertex.co - lo
            ix = min(count-1, max(0, int(p.x/extent.x*count)))
            iy = min(count-1, max(0, int(p.y/extent.y*count)))
            bins[ix,iy] = max(bins.get((ix,iy),0.), p.z/extent.z)
        if len(bins) < count*count//4:
            raise RuntimeError("Insufficient source projection coverage")
        values = sorted(bins.values())
        low, high = values[len(values)//10], values[9*len(values)//10]
        if high-low < .05:
            raise RuntimeError("Scan relief lacks variation")
        def sample(u, v):
            x,y = min(count-1,max(0,int(u*count))), min(count-1,max(0,int(v*count)))
            value = bins.get((x,y))
            if value is None:
                near = min(bins, key=lambda k:(k[0]-x)**2+(k[1]-y)**2)
                value = bins[near]
            return max(0., min(1., (high-value)/(high-low)))
        log(f"POST_RELIEF source=rotted_wood bins={len(bins)} scan_faces={len(source.data.polygons)} normalized_depth_range={high-low:.5f}")
        return sample
    finally:
        # The scan supplies the grain-loss envelope only. Its whole shape
        # must not be left in the hall or replace a structural member.
        for obj in tuple(parent.all_objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        for child in tuple(parent.children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(parent)


def post_steps(scene, log):
    if not scene.get("d5_hall_silt") or scene.get("d5_hall_post"):
        raise RuntimeError("Expected the saved hall sediment checkpoint, without duplicate post work")
    state = bpy.app.driver_namespace[ortak.JOB]
    plan = ortak.read_plan()
    entry = next(e for e in ortak.ledger()["2"] if e["id"] == "K2-5")
    ident = entry["yer"]["plan_id"]
    post = next(p for p in plan["direkler"] if p["id"] == ident)
    targets = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
               and o.get("d5_source_name", o.name) == ident]
    if len(targets) != 1:
        raise RuntimeError(f"Expected one visible measured hall post, found {len(targets)}")
    obj = targets[0]
    lo, hi = ortak.scan_bounds([obj])
    center = Vector(post["merkez"])
    half = float(post["boyut"])/2
    if max(abs(lo.x-center.x+half),abs(hi.x-center.x-half),
           abs(lo.y-center.y+half),abs(hi.y-center.y-half),abs(lo.z),abs(hi.z-2.55)) > .004:
        raise RuntimeError(f"Unexpected measured post envelope {tuple(lo)} {tuple(hi)}")
    if len(obj.data.materials) != 1 or not obj.data.materials[0].get("d5_source_asset"):
        raise RuntimeError("The indexed photographic wood surface is required")
    mat = obj.data.materials[0]
    bearing = min(b["alt"] for b in plan["kirisler"] if b["kat"] == "zemin"
                  and (Vector(b["a"])-center).length < .001 or b["kat"] == "zemin"
                  and (Vector(b["b"])-center).length < .001)
    beams = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
             and o.get("d5_source_name",o.name) in ("B1","B2")]
    if len(beams) != 2 or any(abs(ortak.scan_bounds([b])[0].z-bearing)>.004 for b in beams):
        raise RuntimeError("Measured upper bearing is not present")
    floors = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
              and o.get("d5_source_name",o.name).startswith("Floor_07")]
    if not floors:
        raise RuntimeError("Measured stone floor is required")
    segments = hall_silt.route_segments(plan)
    angle = float(entry["olcu_cm"]["angle_deg"])
    loss = float(entry["olcu_cm"]["foot_loss"])/100
    shift = math.tan(math.radians(angle))*bearing
    square = [Vector((x,y))*half for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    # Select the lean away from the walking line, preserving its old reserve.
    baseline = hall_silt.clearance(center,segments)-half*math.sqrt(2)
    choices = [Vector((math.cos(i*math.pi/8), math.sin(i*math.pi/8))) for i in range(16)]
    direction = max(choices, key=lambda v:hall_silt.clearance(center+v*shift,segments))
    if hall_silt.clearance(center+direction*shift,segments)-half*math.sqrt(2) < baseline:
        raise RuntimeError("No permitted direction for the two-degree lean")
    state["view"].focus_detail((*center,.36),Vector((-1,-.8,.3)),2.1)
    yield "Taşlık · Direğin taş döşemeye oturan ayağı ve gerçek çürüme taraması",None
    sample = scan_relief(scene,log)
    # Four independent scan crops run along the grain. Erosion tapers up
    # from the repeatedly wet foot and never cuts the load-bearing core away.
    n = 16
    perimeter = [square[i].lerp(square[(i+1)%4],j/n) for i in range(4) for j in range(n)]
    heights = sorted({0.,.008,.016,.026,.04,.055,.075,.10,.13,.17,.21,.26,.32,.40,.50,
                      *[i*.05 for i in range(11,52)], bearing,hi.z})
    heights = [z for z in heights if lo.z<=z<=hi.z]
    points = []
    displacements = []
    minimum = float("inf")
    for z in heights:
        displacement = direction*math.tan(math.radians(angle))*max(0.,bearing-z)
        # Above the damp foot, real scan relief remains much shallower.
        envelope = max(0.,1-z/.50)**1.25
        for i,p in enumerate(perimeter):
            face, j = divmod(i,n)
            u = ((j/n)*.62+.10+face*.17)%1.
            v = (.13+z/.50*.51+face*.11)%1.
            grain = sample(u,v)
            cut = loss*envelope*(.36+.64*grain) + .002*(1-envelope)*grain
            cut = min(loss,cut)
            q = p*(1.-cut/half)
            xy = center+displacement+q
            zz = z
            if z == 0.:
                zz = hall_silt.floor_at(xy,floors)-.001
            points.append((*xy,zz))
            displacements.append(cut)
            minimum = min(minimum,hall_silt.clearance(xy,segments))
    if minimum < baseline-.002 or max(displacements) > loss+1e-6:
        raise RuntimeError(f"Post would alter route reserve or foot loss: {minimum:.4f}")
    count = len(perimeter)
    faces=[]
    for i in range(len(heights)-1):
        a,b=i*count,(i+1)*count
        for j in range(count):
            k=(j+1)%count
            faces.append((a+j,a+k,b+k,b+j))
    faces.append(tuple(reversed(range(count))))
    start=(len(heights)-1)*count
    faces.append(tuple(range(start,start+count)))
    original=obj.data
    mesh=bpy.data.meshes.new("D5_HallPost_ScanRelief")
    inverse=obj.matrix_world.inverted()
    mesh.from_pydata([inverse@Vector(p) for p in points],[],faces)
    if mesh.validate(verbose=False):
        bpy.data.meshes.remove(mesh)
        raise RuntimeError("Invalid post relief topology")
    mesh.update()
    mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name="D5_SurfaceUV")
    sx,sy=mat["d5_meters"]
    # Vertical grain, independently offset for each face; metric, not scaled
    # to the entire height. Shared world-height flood group remains intact.
    for poly in mesh.polygons:
        face=(poly.index%count)//n
        for li in poly.loop_indices:
            k=mesh.loops[li].vertex_index
            j=k%count
            z=points[k][2]
            across=(j-face*n) % count
            if across>n:
                across=0
            layer.data[li].uv=(across/n*(2*half)/sx+face*.19,z/sy+.27)
    layer.active_render=True
    def undo():
        obj.data=original
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
        scene.pop("d5_hall_post",None)
    state["undo"].append(undo)
    obj.data=mesh
    bpy.context.view_layer.update()
    # The post head remains inside the original bearing envelope; at least
    # 17 cm of full supporting core remains at even the worst foot section.
    core=2*(half-max(displacements))
    if core < .17-.00001:
        raise RuntimeError("Insufficient retained timber core")
    data={"id":ident,"scan_source":"rotted_wood","angle_deg":angle,
          "base_shift_m":shift,"direction":list(direction),"max_erosion_m":max(displacements),
          "minimum_core_m":core,"bearing_z":bearing,"floor_overlap_m":.001,
          "route_reserve_before_m":baseline,"route_clearance_after_m":minimum,
          "vertices":len(points),"faces":len(faces)}
    scene["d5_hall_post"]=json.dumps(data)
    log("HALL_POST "+json.dumps(data))
    yield "Taşlık · Direğin çürümüş lifleri, eğimi ve kiriş bağlantısı",None
