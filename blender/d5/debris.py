"""K1-6: scan-derived plaster fragments, weighted fans, visible settlement."""
import json
import math
import random
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from d5 import ortak, facade


def route_distance(plan, targets, q):
    segments=[]
    for route in plan["rotalar"]:
        prev=None
        for row in route["noktalar"]:
            if row.get("m")!="01" or "p" not in row:
                prev=None
                continue
            p=Vector(row["p"][:2])
            segments.append((p,p))
            if prev is not None:
                segments.append((prev,p))
            prev=p
    for o in plan["acikliklar"]:
        if o["tur"]!="kapi" or "01" not in o.get("mekanlar",[]):
            continue
        w=targets[o["duvar"]][1]
        a,b=Vector(w["a"]),Vector(w["b"])
        p=a+(b-a).normalized()*o["merkez"]
        segments.append((p,p))
    result=100.
    for a,b in segments:
        d=b-a
        t=max(0.,min(1.,(q-a).dot(d)/max(d.length_squared,1e-12)))
        result=min(result,(q-a-t*d).length)
    return result


def discard(obj):
    mesh=obj.data
    bpy.data.objects.remove(obj,do_unlink=True)
    if mesh.users==0:
        bpy.data.meshes.remove(mesh)


def clip_outline(poly,axis,bound,sign):
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        a=(p[axis]-bound)*sign
        b=(q[axis]-bound)*sign
        if a>=0:
            out.append(p.copy())
        if (a>=0)!=(b>=0):
            out.append(p+(q-p)*(a/(a-b)))
    return out


def fragment_mesh(source, rng, index, target_volume, site_index):
    """Actual scanned profile/UV, closed layered fragment; not a claimed exact chip."""
    original=[Vector(p) for p in facade.SOURCE_OUTLINES[(site_index+index)%4]]
    lo=Vector(tuple(min(p[k] for p in original) for k in range(2)))
    hi=Vector(tuple(max(p[k] for p in original) for k in range(2)))
    # Select different surviving portions of the photographed fracture
    # contours. Real scan heights determine the curved faces, not noise.
    poly=original
    for axis in range(2):
        sign=1 if rng.random()<.5 else -1
        cut=lo[axis]+(hi[axis]-lo[axis])*(rng.uniform(.04,.30) if sign>0 else rng.uniform(.70,.96))
        poly=clip_outline(poly,axis,cut,sign)
    if len(poly)<4:
        raise RuntimeError("Photographic contour crop is too small")
    center=sum(poly,Vector((0,0)))/len(poly)
    extent=max((p-center).length for p in poly)*2
    ring=[(p-center)/extent*.10 for p in poly]
    if sum(a.x*b.y-b.x*a.y for a,b in zip(ring,ring[1:]+ring[:1]))<0:
        ring.reverse()
    coords=[Vector((p.x,p.y,0.)) for p in ring]
    tris=[tuple(int(i) for i in tri) for tri in tessellate_polygon([coords])]
    if any(i<0 or i>=len(coords) for tri in tris for i in tri):
        raise RuntimeError("Unexpected tessellation indices")
    if not tris:
        raise RuntimeError("No triangulated real fracture trace")
    for tri in tris:
        coords.append(sum((coords[i] for i in tri),Vector((0,0,0)))/3)
    # Pale exposed coat and ochre backing come from distinct actual
    # photographed areas of the indexed unfired adobe scan.
    pale=Vector((rng.uniform(85,410),rng.uniform(165,310)))
    brown=(lo+hi)/2
    scan_samples=[]
    for p in coords:
        top=source.hit((pale.x+p.x*140)/520,1-(pale.y-p.y*140)/373)
        bottom=source.hit((brown.x+p.x*extent*5)/520,1-(brown.y-p.y*extent*5)/373)
        if top is None or bottom is None:
            raise RuntimeError("Photographed chip surface has no scan sample")
        scan_samples.append((top,bottom))
    heights=[row[0][0] for row in scan_samples]
    low,high=min(heights),max(heights)
    thick=rng.uniform(.012,.023)
    verts=[]
    uvs=[]
    for upper in (False,True):
        for p,(top,bottom) in zip(coords,scan_samples):
            relief=(top[0]-low)/max(high-low,1e-8)
            z=(thick/2+(relief-.5)*.0035) if upper else -thick/2
            verts.append((p.x,p.y,z))
            uvs.append(top[1] if upper else bottom[1])
    count=len(coords)
    n=len(ring)
    faces=[]
    for j,tri in enumerate(tris):
        mid=n+j
        a,b,c=tri
        if (coords[b]-coords[a]).cross(coords[c]-coords[a]).z<0:
            b,c=c,b
        for x,y in ((a,b),(b,c),(c,a)):
            faces.append((y,x,mid))
            faces.append((x+count,y+count,mid+count))
    for j in range(n):
        k=(j+1)%n
        faces.extend(((j,k,k+count),(j,k+count,j+count)))
    mesh=bpy.data.meshes.new("D5_RealPlasterChip")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(source.mat)
    layer=mesh.uv_layers.new(name="ScanUV")
    for face in mesh.polygons:
        for li in face.loop_indices:
            layer.data[li].uv=uvs[mesh.loops[li].vertex_index]
    # Scale only the plan area to approximate a share of the measured loss;
    # the physically plausible coat thickness is unchanged.
    v=facade.volume(mesh)
    factor=math.sqrt(target_volume/max(v,1e-12))
    max_span=max(p.length for p in coords)*2
    factor=min(factor,.20/max_span)
    for vert in mesh.vertices:
        vert.co.x*=factor
        vert.co.y*=factor
    mesh.update()
    return mesh,facade.volume(mesh)


def weighted_candidates(scene, proto, anchor, u, n, width, depth, seed):
    """The original weighted GN scatter/realize method, retaining real meshes."""
    rng=random.Random(seed)
    verts=[(* (anchor+n*.54),.40)]
    weights=[1.]
    sides=24
    for i in range(sides):
        t=math.tau*i/sides
        pos=anchor+u*(math.cos(t)*width*.5*rng.uniform(.88,1.0))+n*(.54+math.sin(t)*depth*.5)
        verts.append((*pos,.40))
        weights.append(.10 if math.sin(t)>.25 else .28)
    mesh=bpy.data.meshes.new("D5_DebrisFanMask")
    mesh.from_pydata(verts,[],[(0,i+1,(i+1)%sides+1) for i in range(sides)])
    attr=mesh.attributes.new("decay_debris_weight","FLOAT","POINT")
    for item,w in zip(attr.data,weights):
        item.value=w
    host=bpy.data.objects.new("D5_DebrisFanScatter",mesh)
    scene.collection.objects.link(host)
    host.hide_render=True
    group=bpy.data.node_groups.new("D5_WeightedPlasterFan","GeometryNodeTree")
    result=None
    try:
        group.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        group.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        entry=group.nodes.new("NodeGroupInput")
        out=group.nodes.new("NodeGroupOutput")
        attr=group.nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type="FLOAT"
        attr.inputs["Name"].default_value="decay_debris_weight"
        mul=group.nodes.new("ShaderNodeMath")
        mul.operation="MULTIPLY"
        mul.inputs[1].default_value=2000.
        points=group.nodes.new("GeometryNodeDistributePointsOnFaces")
        points.distribute_method="RANDOM"
        points.inputs["Seed"].default_value=seed
        obj=group.nodes.new("GeometryNodeObjectInfo")
        obj.transform_space="ORIGINAL"
        obj.inputs["Object"].default_value=proto
        obj.inputs["As Instance"].default_value=False
        instance=group.nodes.new("GeometryNodeInstanceOnPoints")
        realize=group.nodes.new("GeometryNodeRealizeInstances")
        links=group.links
        links.new(entry.outputs["Geometry"],points.inputs["Mesh"])
        links.new(attr.outputs["Attribute"],mul.inputs[0])
        links.new(mul.outputs[0],points.inputs["Density"])
        links.new(points.outputs["Points"],instance.inputs["Points"])
        links.new(obj.outputs["Geometry"],instance.inputs["Instance"])
        links.new(instance.outputs["Instances"],realize.inputs["Geometry"])
        links.new(realize.outputs["Geometry"],out.inputs["Geometry"])
        mod=host.modifiers.new("Real scanned fragments","NODES")
        mod.node_group=group
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        result=bpy.data.meshes.new_from_object(host.evaluated_get(dg),depsgraph=dg)
        # Realized instances have independent connected vertex islands.
        edges=defaultdict(list)
        for edge in result.edges:
            a,b=edge.vertices
            edges[a].append(b)
            edges[b].append(a)
        seen=set()
        centers=[]
        for i in range(len(result.vertices)):
            if i in seen:
                continue
            stack=[i]
            seen.add(i)
            island=[]
            while stack:
                j=stack.pop()
                island.append(j)
                for k in edges[j]:
                    if k not in seen:
                        seen.add(k)
                        stack.append(k)
            p=sum((result.vertices[j].co for j in island),Vector((0,0,0)))/len(island)
            centers.append(Vector((p.x,p.y)))
        rng.shuffle(centers)
        return centers
    finally:
        if result is not None:
            bpy.data.meshes.remove(result)
        discard(host)
        bpy.data.node_groups.remove(group)


def steps(scene,log):
    state=bpy.app.driver_namespace[ortak.JOB]
    if scene.rigidbody_world:
        raise RuntimeError("Another rigid body world exists")
    previous=scene.get("d5_chain_stage")
    plan=ortak.read_plan()
    targets=ortak.plan_targets(plan)
    entry=next(e for e in ortak.ledger()["1"] if e["id"]=="K1-6")
    losses={r["label"]:r for r in json.loads(scene["d5_facade_losses"])}
    floors=[o for o in scene.objects if o.get("d5_source_name","").startswith("Floor_01")
            and not o.hide_render and o.type=="MESH" and len(o.data.vertices)==8]
    if not floors:
        raise RuntimeError("Actual courtyard floor missing")
    active=[]
    made=[]
    passive=[]
    source=None
    original_frame=scene.frame_current
    original_selection=list(bpy.context.selected_objects)
    original_active=bpy.context.view_layer.objects.active
    def select(obj):
        for item in bpy.context.selected_objects:
            item.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
    def clear_world():
        for obj in active+passive:
            if obj.rigid_body:
                select(obj)
                bpy.ops.rigidbody.object_remove()
        if scene.rigidbody_world:
            bpy.ops.rigidbody.world_remove()
        scene.frame_set(original_frame)
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        for obj in original_selection:
            obj.select_set(True)
        bpy.context.view_layer.objects.active=original_active
    def undo():
        clear_world()
        for obj in reversed(made):
            discard(obj)
        if source is not None:
            source.close()
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    source=facade.AdobeSource(scene,log)
    source.obj.hide_set(True)
    source.obj.hide_render=True
    scanmat=source.mat
    scanmat.use_fake_user=True
    scanmat.node_tree.nodes.active=next(n for n in scanmat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image)
    grey=bpy.data.materials["D5_Clay_kerpic"]
    coll=ortak.frame_collection(scene,ortak.FRAMES[0])
    reports=[]
    occupied=[]
    floor_names={o.name for o in floors}
    Z=Vector((0,0,1))
    def support(p,z):
        dg=bpy.context.evaluated_depsgraph_get()
        hit,loc,normal,_,obj,_=scene.ray_cast(dg,Vector((*p,z+.16)),-Z,distance=.30)
        if hit and obj.original.name in floor_names and normal.z>.9 and abs(loc.z-z)<.015:
            return loc.z,obj.original
        return None,None
    for index,site in enumerate(entry["patches"]):
        label=site["label"]
        rng=random.Random(site["seed"]+1400)
        wall=targets[site["wall_id"]][1]
        a,b=Vector(wall["a"]),Vector(wall["b"])
        u=(b-a).normalized()
        n=Vector((-u.y,u.x))*site["side"]
        anchor=a+u*site["offset_m"][0]+n*(wall["kalinlik"]/2)
        z=site["debris_floor_z"]
        view=state["view"]
        view.focus_detail((*(anchor+n*.52),z+.12),Vector((*n,.9)),2.15)
        yield f"Avlu · {index+1}/4: sıva döküntülerinin gerçek zemini",None
        loss=losses[label]["finish_loss_m3"]+losses[label]["backing_loss_m3"]
        count=(22,13,17,12)[index]
        weights=[(1-i/(count+2))**1.5+.08 for i in range(count)]
        weights=[w/sum(weights)*loss*.68 for w in weights]
        # Use a real representative chip as the instanced GN geometry.
        mesh,_=fragment_mesh(source,rng,index,.00009,index)
        proto=bpy.data.objects.new("D5_FanSourcePrototype",mesh)
        scene.collection.objects.link(proto)
        proto.hide_set(True)
        proto.hide_render=True
        try:
            candidates=weighted_candidates(scene,proto,anchor,u,n,(1.72,1.30,1.56,1.12)[index],.90,site["seed"])
        finally:
            discard(proto)
        scene.frame_set(1)
        local=[]
        info=[]
        for j,target in enumerate(weights):
            mesh,vol=fragment_mesh(source,rng,j,target,index)
            radius=max(Vector((v.co.x,v.co.y)).length for v in mesh.vertices)
            depth=max(abs(v.co.z) for v in mesh.vertices)
            accepted=None
            for p in candidates:
                if all((p-q).length>radius+r+.005 for q,r in occupied):
                    # Keep every chip on the actual visible stone floor and
                    # away from the wall and any obstruction in its footprint.
                    if (p-anchor).dot(n)<radius+.12:
                        continue
                    base,floor=support(p,z)
                    if base is None:
                        continue
                    if any(support(p+v*radius,z)[0] is None for v in
                           (u,-u,n,-n)):
                        continue
                    if route_distance(plan,targets,p)<1.0+radius and 2*depth+radius*.08>.028:
                        continue
                    accepted=(p,base,floor)
                    break
            if accepted is None:
                bpy.data.meshes.remove(mesh)
                raise RuntimeError(f"Not enough unobstructed fan positions {label} {j+1}/{count}")
            p,base,floor=accepted
            candidates.remove(p)
            occupied.append((p.copy(),radius))
            obj=bpy.data.objects.new("D5_FallenPlaster_"+label,mesh)
            coll.objects.link(obj)
            made.append(obj)
            active.append(obj)
            local.append(obj)
            if floor not in passive:
                passive.append(floor)
            mesh["d5_real_slots"]=json.dumps({"0":scanmat.name})
            mesh["d5_clay_slots"]=json.dumps({"0":grey.name})
            if not scene.get("d5_texture_preview"):
                mesh.materials[0]=grey
            obj.location=(*p,base+depth+.025+rng.uniform(0,.025))
            obj.rotation_euler=(rng.uniform(-.06,.06),rng.uniform(-.06,.06),rng.uniform(-math.pi,math.pi))
            obj["d5_id"]=f"K1-6:{label}:debris:{j+1:02d}"
            obj["d5_damage_id"]="K1-6"
            obj["d5_plan_id"]=wall["id"]
            obj["d5_scan_source"]="pared_interior_adobe"
            obj["d5_source_loss"]=label
            info.append({"id":obj["d5_id"],"volume_m3":vol,"radius_m":radius})
            if (j+1)%2==0 or j+1==count:
                yield f"Avlu · {index+1}/4: gerçek sıva parçaları {j+1}/{count}",None
        for obj in passive+active:
            select(obj)
            bpy.ops.rigidbody.object_add(type="PASSIVE" if obj in passive else "ACTIVE")
            rb=obj.rigid_body
            rb.collision_shape="BOX" if obj in passive else "CONVEX_HULL"
            rb.use_margin=True
            rb.collision_margin=.00045
            rb.friction=.90
            rb.restitution=.03
            if obj in active:
                rb.mass=max(.001,info[active.index(obj)]["volume_m3"]*1500)
                rb.linear_damping=.6
                rb.angular_damping=.8
        world=scene.rigidbody_world
        world.point_cache.frame_start=1
        world.point_cache.frame_end=60
        world.substeps_per_frame=36
        world.solver_iterations=50
        prior={}
        for frame in range(1,61):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            if frame==55:
                dg=bpy.context.evaluated_depsgraph_get()
                prior={o.name:o.evaluated_get(dg).matrix_world.copy() for o in local}
            if frame%3==0:
                yield f"Avlu · {index+1}/4: yerçekimi {frame}/60",None
        dg=bpy.context.evaluated_depsgraph_get()
        final={o.name:o.evaluated_get(dg).matrix_world.copy() for o in local}
        for obj,row in zip(local,info):
            mat=final[obj.name]
            pts=[mat@v.co for v in obj.data.vertices]
            lo,hi=min(p.z for p in pts),max(p.z for p in pts)
            drift=(mat.translation-prior[obj.name].translation).length
            route=min(route_distance(plan,targets,Vector((p.x,p.y))) for p in pts)
            if not -.003<=lo-z<=.006 or drift>.003 or (route<1. and hi-z>.03):
                raise RuntimeError(f"Unsettled/path fragment {row['id']} contact={lo-z:.5f} drift={drift:.5f} route={route:.3f} height={hi-z:.5f}")
            row.update(contact_m=lo-z,drift_m=drift,height_m=hi-z,route_distance_m=route,
                       final_center_m=list(mat.translation))
        clear_world()
        for obj in local:
            obj.matrix_world=final[obj.name]
            obj["d5_settled_frame"]=60
        report={"label":label,"loss_volume_m3":loss,"represented_volume_m3":sum(r["volume_m3"] for r in info),
                "count":len(local),"scan_source":"pared_interior_adobe","fragments":info}
        reports.append(report)
        log("FACADE_DEBRIS "+json.dumps({k:v for k,v in report.items() if k!="fragments"}))
        active.clear()
        passive.clear()
        yield f"Avlu · {index+1}/4: {len(local)} parça zemine oturdu",None
    source.close()
    source=None
    scene["d5_chain_stage"]="facade-debris"
    scene["d5_facade_debris"]=json.dumps(reports)
    (ortak.ROOT/"var/agent/D5-facade-debris.json").write_text(json.dumps(reports,indent=2)+"\n",encoding="utf-8")
    log(f"FACADE_DEBRIS_DONE {len(made)} scanned profile fragments; residual fines and runoff pending")
    yield "Avlu · Dört sıva döküntüsü gerçek dokularıyla yerinde",None
