"""Measured roof seam and continuous lakeside geometry for D5."""
from collections import Counter
import json
import math

import bpy
from mathutils import Vector
from construction_mesh import link_part
from scan_material import scanned_material
from d5 import ortak


def steps(scene, log):
    state = bpy.app.driver_namespace[ortak.JOB]
    if not scene.get("d5_ground_contact") or scene.get("d5_shore_contact"):
        raise RuntimeError("Expected the saved ground-support checkpoint")
    plan = ortak.read_plan()
    roofs = {r["id"]: r for r in plan["catilar"]}
    a, b = roofs["C-SAMAN"], roofs["C-TANDIR"]
    seam = a["dikdortgen"][2]
    if abs(seam-b["dikdortgen"][0]) > 1e-6:
        raise RuntimeError("Adjacent earth roofs no longer share a boundary")
    water_plan = next(t for t in plan["arazi"] if t["tur"] == "gol")
    level = float(water_plan["kot"])
    if abs(level+2.6) > 1e-6:
        raise RuntimeError("Lake datum changed")
    view = state["view"]
    created = []
    old_roofs = []
    hidden = []
    old_materials = []
    new_materials = []

    def undo():
        for obj, coords, uvs in old_roofs:
            for v, co in zip(obj.data.vertices, coords):
                v.co = co
            obj.data.update()
            for layer, values in uvs:
                for item, uv in zip(layer.data, values):
                    item.uv = uv
        for obj, viewport, render in hidden:
            obj.hide_viewport = viewport
            obj.hide_render = render
        for obj in reversed(created):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        for mat in reversed(new_materials):
            if mat.users <= int(mat.use_fake_user):
                bpy.data.materials.remove(mat)
        scene.pop("d5_shore_contact", None)
    state["undo"].append(undo)

    view.focus_detail((seam,-13.7,.45),Vector((-.3,-1.,.3)),4.2)
    yield "Tandır evi ve samanlık · Üst üste binen dam saçakları ayrılıyor",None
    counts = Counter()
    for obj in list(scene.objects):
        source = obj.get("d5_source_name",obj.name)
        family = next((i for i in ("C-SAMAN","C-TANDIR") if source.startswith(i+"_")),None)
        if obj.type != "MESH" or not family:
            continue
        mesh = obj.data
        if mesh.users != 1:
            raise RuntimeError("Shared roof mesh requires a separate edit")
        coords = [v.co.copy() for v in mesh.vertices]
        new = []
        inv = obj.matrix_world.inverted()
        for v in mesh.vertices:
            p = obj.matrix_world@v.co
            p.x = min(p.x,seam) if family=="C-SAMAN" else max(p.x,seam)
            new.append(inv@p)
        if all((p-q).length < 1e-7 for p,q in zip(coords,new)):
            continue
        uvs = [(layer,[uv.uv.copy() for uv in layer.data]) for layer in mesh.uv_layers]
        old_roofs.append((obj,coords,uvs))
        for v,p in zip(mesh.vertices,new):
            v.co = p
        mesh.update()
        mat = mesh.materials[0]
        for layer in mesh.uv_layers:
            meters = tuple(mat.get("d5_meters",(1.,1.))) if layer.name=="D5_SurfaceUV" else (1.,1.)
            for poly in mesh.polygons:
                n = obj.matrix_world.to_3x3()@poly.normal
                axis = max(range(3),key=lambda i:abs(n[i]))
                u,v = ((1,2),(0,2),(0,1))[axis]
                for li in poly.loop_indices:
                    p = obj.matrix_world@mesh.vertices[mesh.loops[li].vertex_index].co
                    layer.data[li].uv=(p[u]/meters[0],p[v]/meters[1])
        counts[family]+=1
    if counts != {"C-SAMAN":3,"C-TANDIR":3}:
        raise RuntimeError(f"Unexpected roof seam coverage: {counts}")
    bpy.context.view_layer.update()
    log(f"ROOF_SEAM x={seam:.3f} removed_overlap_m={a['sacak']+b['sacak']:.3f} adjusted={dict(counts)} roof heights and openings retained")
    yield "Toprak damlar · Birleşim ayrıldı, delikler ve kotlar korundu",None

    # One closed lake body. Retain the surveyed polygon exactly in its
    # bounding region; extend only beyond the study's outer boundaries.
    old = [obj for obj in scene.objects if obj.get("d5_source_name",obj.name) in ("T-GOL","Lake_continuation")]
    if len(old)!=2 or any(obj.hide_render for obj in old):
        raise RuntimeError("Expected two original visible lake prisms")
    xs = [-1000.,-16.,1.,32.,1000.]
    ys = [-1000.,-40.,-18.8,-16.3]
    verts = []
    index = {}
    top_faces = []
    def vertex(x,y):
        key=(x,y)
        if key not in index:
            index[key]=len(verts)
            verts.append((x,y,level))
        return index[key]
    for x0,x1 in zip(xs,xs[1:]):
        for y0,y1 in zip(ys,ys[1:]):
            if x1<=1. and y1>-18.8:
                continue
            top_faces.append(tuple(vertex(x,y) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))))
    n=len(verts)
    faces=list(top_faces)+[tuple(i+n for i in reversed(f)) for f in top_faces]
    edges=Counter(tuple(sorted((a,b))) for f in top_faces for a,b in zip(f,f[1:]+f[:1]))
    for f in top_faces:
        for a,b in zip(f,f[1:]+f[:1]):
            if edges[tuple(sorted((a,b)))]==1:
                faces.append((b,a,a+n,b+n))
    depth=3.
    verts += [(x,y,level-depth) for x,y,z in verts]
    mat=bpy.data.materials.new("D5_LakePhysical")
    new_materials.append(mat)
    mat.use_fake_user=True
    mat.diffuse_color=(.13,.23,.24,1.)
    tree=mat.node_tree
    nodes,links=tree.nodes,tree.links
    shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    out=next(n for n in nodes if n.type=="OUTPUT_MATERIAL")
    shader.inputs["Base Color"].default_value=(.68,.80,.79,1.)
    shader.inputs["IOR"].default_value=1.333
    shader.inputs["Transmission Weight"].default_value=1.
    shader.inputs["Roughness"].default_value=.075
    geo=nodes.new("ShaderNodeNewGeometry")
    mapping=nodes.new("ShaderNodeVectorMath")
    mapping.operation="MULTIPLY"
    mapping.inputs[1].default_value=(.65,2.4,1.)
    links.new(geo.outputs["Position"],mapping.inputs[0])
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=3.5
    noise.inputs["Detail"].default_value=2.
    links.new(mapping.outputs["Vector"],noise.inputs["Vector"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.22
    bump.inputs["Distance"].default_value=.018
    links.new(noise.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    absorb=nodes.new("ShaderNodeVolumeAbsorption")
    absorb.inputs["Color"].default_value=(.52,.72,.68,1.)
    absorb.inputs["Density"].default_value=.18
    links.new(absorb.outputs["Volume"],out.inputs["Volume"])

    def add(name, vertices, faces, material, meters=(1.,1.), clay=None):
        obj=link_part(scene,name,vertices,faces,material,scan_meters=meters)
        created.append(obj)
        obj["d5_source_name"]=name
        obj["d5_id"]=name
        obj.data.uv_layers.active.name="D5_SurfaceUV"
        obj.data.uv_layers.active.active_render=True
        if clay:
            obj.data["d5_clay_slots"]=json.dumps({"0":clay})
            obj.data["d5_real_slots"]=json.dumps({"0":material.name})
        return obj

    lake=add("D5_LakeContinuous",verts,faces,mat,clay="D5_Clay_lake")
    lake["d5_water_level_m"]=level
    for obj in old:
        hidden.append((obj,obj.hide_viewport,obj.hide_render))
        obj.hide_viewport=True
        obj.hide_render=True
    earth=bpy.data.materials["D5_Surface_earth"]
    add("D5_LakeBed",[(x,y,z-.01) for x,y,z in verts[n:]],top_faces,earth,tuple(earth["d5_meters"]),clay="D5_Clay_earth")
    log(f"LAKE single closed body level={level:.3f} depth={depth:.2f} IOR=1.333 faces={len(faces)}; surveyed shoreline vertices retained, far extension illustrative")
    view.focus_detail((16.,-17.,-2.0),Vector((-.7,-1.,.35)),16.)
    yield "Keban Gölü · Kesintisiz su yüzeyi, kırılma ve soğurma",None

    # The existing CC0 pebble scan supplies measured surface relief, not a
    # procedural imitation of the local stone. Use only already indexed files.
    catalog={r["id"]:r for r in json.loads((ortak.ROOT/"kaynak/material-index.json").read_text(encoding="utf-8-sig"))}
    row=catalog["river_small_rocks"]
    if row["license"]!="CC0":
        raise RuntimeError("Invalid shore material licence")
    paths={key:ortak.ROOT/row["maps"][key]["path"] for key in ("base","roughness","height")}
    if any(not p.is_file() for p in paths.values()):
        raise RuntimeError("Indexed shore scans missing")
    shore=scanned_material("D5_ShorePebbles",paths,bump_distance=.012,preview_limit=2048)
    new_materials.append(shore)
    shore["d5_source_asset"]=row["id"]
    shore["d5_meters"]=row["meters"]
    shore.diffuse_color=(.31,.28,.22,1.)
    shore.node_tree.nodes.active=next(n for n in shore.node_tree.nodes if n.type=="TEX_IMAGE" and n.label=="base")
    import numpy as np
    img=bpy.data.images.load(str(paths["height"]),check_existing=False)
    img.colorspace_settings.name="Non-Color"
    img.scale(512,512)
    pixels=np.empty(512*512*4,dtype=np.float32)
    img.pixels.foreach_get(pixels)
    heights=pixels.reshape((512,512,4))[:,:,0].copy()
    bpy.data.images.remove(img)
    meters=tuple(row["meters"])
    def relief(x,y):
        return (float(heights[int(y/meters[1]*512)%512,int(x/meters[0]*512)%512])-.5)*.035
    road=next(t for t in plan["arazi"] if t["id"]=="T-YOL-4")["cokgen"]
    def inside(x,y,poly):
        return sum((a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
                   for a,b in zip(poly,poly[1:]+poly[:1]))%2==1
    def grid(name,xs,ys,height,material):
        vertices=[(x,y,height(x,y)) for x in xs for y in ys]
        stride=len(ys)
        faces=[(i*stride+j,(i+1)*stride+j,(i+1)*stride+j+1,i*stride+j+1)
               for i in range(len(xs)-1) for j in range(len(ys)-1)]
        obj=add(name,vertices,faces,material,tuple(material.get("d5_meters",(1.,1.))),clay="D5_Clay_earth")
        for p in obj.data.polygons:
            p.use_smooth=True
        return len(vertices)
    # Submerged rough toe beneath the exact measured coastline. The sunken
    # road is not covered by the pebbles.
    def near_height(x,y):
        distance=-16.3-y
        z=level-.005-.38*distance+relief(x,y)
        z=min(z,level-.002)
        if inside(x,y,road):
            z=min(z,-2.86)
        return z
    count=grid("D5_ShoreSubmergedToe",[1.+31*i/310 for i in range(311)],
               [-18.8+2.5*j/30 for j in range(31)],near_height,shore)
    yield "Kıyı · Gerçek taranmış çakıl ve su altı taş eteği",None
    # Outside the measured x=32 boundary, extend the bank with a natural
    # descending profile. Do not change any plan terrain or walking route.
    east_x=[32.,33.,34.,36.,40.,45.,52.,63.,80.,100.,130.,180.,260.,400.,650.,1000.]
    east_y=[-23.,-21.,-19.5,-18.8,-18.,-17.2,-16.3,-15.,-13.,-10.,-6.,0.,6.,12.,24.,50.,100.]
    def east_height(x,y):
        t=min(1.,(x-32.)/15.)
        shore_y=-18.0-1.1*t*math.sin((x-32.)*.075)-.8*t
        if y<-16.3 or x>32.:
            z=level+max(-1.4,min(2.,(y-shore_y)*1.15))
        else:
            z=-.6
        z += t*(.13*math.sin(x*.23+y*.19)+relief(x,y))
        if y>=-16.3 and x==32.:
            z=-.6
        return z
    far_count=grid("D5_ShoreEastContinuation",east_x,east_y,east_height,shore)
    log(f"SHORE source={row['id']} CC0 metric={meters} submerged_vertices={count} east_vertices={far_count}; far bank outside measured plan; near relief <=35mm; not historic survey")
    scene["d5_shore_contact"]=True
    bpy.context.view_layer.update()
    view.focus_detail((12.,-14.3,-.1),Vector((-.5,-1.,.45)),21.)
    yield "Avlu · Doğal kıyı ve birleşen taş temel, gerçek yüzeyler",None
    ortak.capture_viewport(log,"D5-shore-contact.png")


def refine_steps(scene, log):
    """Close the unsurveyed east bank and match its first section to the plan."""
    state=bpy.app.driver_namespace[ortak.JOB]
    if not scene.get("d5_shore_contact") or scene.get("d5_shore_refined"):
        raise RuntimeError("Expected the saved shore-contact checkpoint")
    old=next(o for o in scene.objects if o.get("d5_source_name")=="D5_ShoreEastContinuation")
    mat=old.data.materials[0]
    if old.hide_render or len(old.data.vertices)!=272:
        raise RuntimeError("Unexpected original east bank")
    level=float(bpy.data.objects["D5_LakeContinuous"]["d5_water_level_m"])
    view=state["view"]
    view.focus_detail((32.,-16.3,-1.3),Vector((-.7,-1.,.3)),12.)
    yield "Doğu kıyısı · Yamaç kesiti kapatılıyor ve araziye oturtuluyor",None
    pts=[old.matrix_world@v.co for v in old.data.vertices]
    vertices=[]
    for p in pts:
        x,y,z=p
        # The original surveyed cliff ends at y=-16.3. Keep its first
        # column exact; introduce the gentler bank progressively to the east.
        t=min(1.,max(0.,(x-32.)/12.))
        if y < -16.3:
            z=(1.-t)*min(level-.03,level+(y+16.3)*.4)+t*z
        elif x==32.:
            z=-.6
        vertices.append((x,y,z))
    n=len(vertices)
    top_faces=[tuple(p.vertices) for p in old.data.polygons]
    edges=Counter(tuple(sorted((a,b))) for f in top_faces for a,b in zip(f,f[1:]+f[:1]))
    faces=list(top_faces)+[tuple(i+n for i in reversed(f)) for f in top_faces]
    for f in top_faces:
        for a,b in zip(f,f[1:]+f[:1]):
            if edges[tuple(sorted((a,b)))]==1:
                faces.append((b,a,a+n,b+n))
    vertices += [(x,y,level-2.95) for x,y,z in vertices]
    obj=link_part(scene,"D5_ShoreEastSolid",vertices,faces,mat,scan_meters=tuple(mat["d5_meters"]))
    def undo():
        old.hide_viewport=False
        old.hide_render=False
        mesh=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
        scene.pop("d5_shore_refined",None)
    state["undo"].append(undo)
    obj["d5_source_name"]="D5_ShoreEastSolid"
    obj["d5_id"]="D5_ShoreEastSolid"
    obj.data.uv_layers.active.name="D5_SurfaceUV"
    obj.data.uv_layers.active.active_render=True
    obj.data["d5_clay_slots"]=json.dumps({"0":"D5_Clay_earth"})
    obj.data["d5_real_slots"]=json.dumps({"0":mat.name})
    for p in obj.data.polygons:
        p.use_smooth=p.index<len(top_faces)
    old.hide_viewport=True
    old.hide_render=True
    scene["d5_shore_refined"]=True
    bpy.context.view_layer.update()
    log(f"EAST_BANK solid vertices={len(vertices)} faces={len(faces)} first section x=32, exact y=-16.3/z=-.6; blend 12m outside measured plan")
    yield "Doğu kıyısı · Açık yüzey yerine kapalı, suya inen zemin",None
    ortak.capture_viewport(log,"D5-east-bank-solid.png")
