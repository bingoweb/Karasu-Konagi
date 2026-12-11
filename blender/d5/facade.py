"""K1-6 facade: prepare measured lime loss from the indexed adobe scan."""
from collections import defaultdict
import json
import math
import struct
import zlib
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

from d5 import ortak


class AdobeSource:
    """Real wall scan in its original source coordinates, including UVs."""
    def __init__(self, scene, log):
        self.scene=scene
        self.parent=ortak.frame_collection(scene,ortak.FRAMES[0])
        self.collection,objects,self.lo,self.hi=ortak.append_scan(
            scene,"pared_interior_adobe",self.parent,log)
        self.obj,=objects
        self.mesh=self.obj.data
        self.inverse=self.obj.matrix_world.inverted()
        self.forward=self.obj.matrix_world
        self.uv=self.mesh.uv_layers.active.data
        self.tree=BVHTree.FromObject(self.obj,bpy.context.evaluated_depsgraph_get())
        self.mat=self.obj.data.materials[0]
        self.image=next(n.image for n in self.mat.node_tree.nodes
                        if n.type=="TEX_IMAGE" and n.image)
        self.mat.use_fake_user=True
        # Determine the source's photographed side from the actual normals.
        sample=self.mesh.polygons
        y=sum((self.forward.to_3x3()@sample[i].normal).normalized().y
              for i in range(0,len(sample),max(1,len(sample)//4000)))
        self.side=1 if y>0 else -1
        self.depth=float(self.hi.y-self.lo.y)
        self.y=self.hi.y+.1 if self.side>0 else self.lo.y-.1
        self.direction=(self.inverse.to_3x3()@Vector((0,-self.side,0))).normalized()
        log(f"ADOBE_SOURCE bounds={tuple(self.lo)} / {tuple(self.hi)} photographed_side={self.side}")

    def close(self):
        if self.obj.name in bpy.data.objects:
            mesh=self.obj.data
            bpy.data.objects.remove(self.obj,do_unlink=True)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)
        if self.collection.name in bpy.data.collections:
            bpy.data.collections.remove(self.collection)

    def hit(self, x, z):
        # x/z fractions of the original wall extent.
        world=Vector((self.lo.x+(self.hi.x-self.lo.x)*x,self.y,
                      self.lo.z+(self.hi.z-self.lo.z)*z))
        p,_,i,_=self.tree.ray_cast(self.inverse@world,self.direction)
        if p is None:
            return None
        face=self.mesh.polygons[i]
        if len(face.vertices)!=3:
            raise RuntimeError("Indexed scan must retain triangular faces")
        vertices=[self.mesh.vertices[k].co for k in face.vertices]
        uv=[Vector((*self.uv[k].uv,0)) for k in face.loop_indices]
        mapped=barycentric_transform(p,*vertices,*uv)
        return (self.forward@p).y*self.side, (mapped.x,mapped.y)


def png_rgb(path, arr):
    """Source inspection only: orthographic projection of measured scan."""
    h,w,_=arr.shape
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    raw=b"".join(b"\0"+row.tobytes() for row in arr)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
                     +chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b""))


def survey_steps(scene, log):
    state=bpy.app.driver_namespace[ortak.JOB]
    source=AdobeSource(scene,log)
    state["undo"].append(source.close)
    # Preserve original 8K asset; use a disposable preview copy of its photo.
    img=bpy.data.images.load(str(Path(bpy.path.abspath(source.image.filepath))),check_existing=False)
    try:
        img.scale(1024,1024)
        pixels=np.empty(1024*1024*4,dtype=np.float32)
        img.pixels.foreach_get(pixels)
        pixels=pixels.reshape(1024,1024,4)
        w,h=520,373
        output=np.zeros((h,w,3),dtype=np.uint8)
        covered=0
        for j in range(h):
            for i in range(w):
                result=source.hit((i+.5)/w,1-(j+.5)/h)
                if result is None:
                    continue
                _,(u,v)=result
                c=np.maximum(0,pixels[min(1023,max(0,int(v*1024))),min(1023,max(0,int(u*1024))),:3])
                output[j,i]=np.clip(np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)*255,0,255)
                covered+=1
            if j%40==0:
                yield f"Kerpiç · Gerçek tarama yüzeyi okunuyor {j}/{h}",None
        path=ortak.ROOT/"var/agent/D5-adobe-survey.png"
        png_rgb(path,output)
        log(f"ADOBE_SURVEY {w}x{h} covered={covered/(w*h):.4f} path={path}")
    finally:
        bpy.data.images.remove(img)
        source.close()
    state["undo"].clear()
    yield "Kerpiç · Gerçek tarama yüzeyi incelenmeye hazır",None


# Hand traced from the orthographic projection of the indexed real scan.
# Each contour follows a distinct damaged area, not a random star polygon.
SOURCE_OUTLINES = (
    [(127,69),(132,54),(140,48),(145,39),(157,34),(168,40),(181,42),
     (187,51),(197,59),(194,67),(206,77),(201,86),(208,96),(195,105),
     (184,105),(177,117),(165,114),(159,105),(150,110),(143,101),(133,98),
     (130,86),(125,81)],
    [(226,114),(232,107),(244,106),(249,96),(261,92),(266,80),(281,79),
     (292,86),(287,95),(296,99),(292,113),(282,117),(267,118),(261,125),
     (250,122),(238,124),(230,120)],
    [(302,109),(309,103),(315,104),(317,95),(324,89),(333,90),(336,96),
     (350,95),(356,104),(352,113),(358,119),(351,126),(338,124),(330,125),
     (323,117),(309,122),(302,118)],
    [(179,94),(187,91),(192,98),(200,96),(207,102),(215,103),(218,111),
     (210,120),(203,118),(197,124),(189,119),(184,112),(178,107)],
)


def recalc(obj):
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(obj.data)
    finally:
        bm.free()
    obj.data.update()

def volume(mesh):
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if not all(e.is_manifold for e in bm.edges):
            raise RuntimeError(f"Expected closed layer: {mesh.name}")
        return bm.calc_volume(signed=False)
    finally:
        bm.free()

def difference(obj,cutter,groups):
    before=volume(obj.data)
    group=bpy.data.node_groups.new("D5_Facade_PhysicalLoss","GeometryNodeTree")
    groups.append(group)
    group.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    ip=group.nodes.new("NodeGroupInput")
    op=group.nodes.new("NodeGroupOutput")
    bo=group.nodes.new("GeometryNodeMeshBoolean")
    bo.operation="DIFFERENCE"
    bo.solver="MANIFOLD"
    source=group.nodes.new("GeometryNodeObjectInfo")
    source.transform_space="RELATIVE"
    source.inputs["Object"].default_value=cutter
    source.inputs["As Instance"].default_value=False
    group.links.new(ip.outputs["Geometry"],bo.inputs["Mesh 1"])
    group.links.new(source.outputs["Geometry"],bo.inputs["Mesh 2"])
    group.links.new(bo.outputs["Mesh"],op.inputs["Geometry"])
    modifier=obj.modifiers.new("Traced actual loss","NODES")
    modifier.node_group=group
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    result=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),
                                           preserve_all_data_layers=True,depsgraph=dg)
    after=volume(result)
    if not 1e-7<before-after<before*.15:
        bpy.data.meshes.remove(result)
        raise RuntimeError(f"Unexpected physical loss: {before:.6f} -> {after:.6f}")
    old=obj.data
    props={k:old[k] for k in ("d5_clay_slots","d5_real_slots")}
    obj.modifiers.remove(modifier)
    obj.data=result
    for k,v in props.items():
        result[k]=v
    if old.users==0:
        bpy.data.meshes.remove(old)
    groups.remove(group)
    bpy.data.node_groups.remove(group)
    return before-after


def facade_steps(scene, log):
    """Rebuild actual coat thickness and scanned exposures, preserving plan voids."""
    import bmesh
    from construction_mesh import link_part
    from scan_material import scanned_material
    from collections import Counter

    state=bpy.app.driver_namespace[ortak.JOB]
    entry=next(e for e in ortak.ledger()["1"] if e["id"]=="K1-6")
    sites=entry["patches"]
    if len(sites)!=4:
        raise RuntimeError("Expected four measured exterior losses")
    plan=ortak.read_plan()
    targets=ortak.plan_targets(plan)
    catalog={r["id"]:r for r in json.loads(
        (ortak.ROOT/"kaynak/material-index.json").read_text(encoding="utf-8-sig"))}
    textured=bool(scene.get("d5_texture_preview",False))
    previous=scene.get("d5_chain_stage")
    created=[]
    hidden=[]
    temporary=[]
    sources=[]
    groups=[]
    def remove_obj(obj):
        if obj is None or obj.name not in bpy.data.objects:
            return
        mesh=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if mesh.users==0:
            bpy.data.meshes.remove(mesh)
    def undo():
        for obj in reversed(created+temporary):
            try:
                remove_obj(obj)
            except ReferenceError:
                pass
        for group in groups:
            if group.users==0:
                bpy.data.node_groups.remove(group)
        for obj, h, r in hidden:
            obj.hide_set(h)
            obj.hide_render=r
        for source in sources:
            source.close()
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)

    def scan_material(name, ident, bump):
        row=catalog[ident]
        maps={k:ortak.ROOT/v["path"] for k,v in row["maps"].items()
              if k in {"base","roughness","height","bump","normal"}}
        existing=bpy.data.materials.get(name)
        mat=existing or scanned_material(name,maps,bump_distance=bump,
                                         normal="height" not in maps and "bump" not in maps,
                                         preview_limit=2048)
        mat["d5_source_asset"]=ident
        mat["d5_meters"]=list(row["meters"])
        mat.diffuse_color=(.48,.43,.34,1)
        base=next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.label=="base")
        mat.node_tree.nodes.active=base
        return mat,tuple(row["meters"])

    # Two existing photographic materials; no painted fake loss or fired brick.
    lime,lime_m=scan_material("D5_Facade_Lime","plaster_007",.006)
    lime.diffuse_color=(.54,.52,.46,1)
    earth,earth_m=scan_material("D5_Facade_Earth","clay_plaster",.006)
    wood=bpy.data.materials.get("D5_Surface_joinery")
    if wood is None:
        wood,wood_m=scan_material("D5_Facade_Hatil","old_planks_02",.003)
    else:
        wood_m=tuple(wood["d5_meters"])
    grey_earth=bpy.data.materials["D5_Clay_kerpic"]
    grey_wood=bpy.data.materials["D5_Clay_ahsap"]

    # Register original slots for the later neutral geometry study, and a
    # distinct restored surface for these specially mapped meshes.
    def tag(obj, wall, label, material, grey):
        for f in (ortak.FRAMES[0],):
            coll=ortak.frame_collection(scene,f)
            if obj.name not in coll.objects:
                coll.objects.link(obj)
        obj["d5_plan_id"]=wall["id"]
        obj["d5_damage_id"]=entry["id"]
        obj["d5_id"]=f"K1-6:{wall['id']}:{label}"
        obj.data["d5_clay_slots"]=json.dumps({"0":grey.name})
        obj.data["d5_real_slots"]=json.dumps({"0":material.name})
        if not textured:
            obj.data.materials[0]=grey
        created.append(obj)
        return obj
    def difference_layer(obj,cutter):
        return difference(obj,cutter,groups)

    source=AdobeSource(scene,log)
    sources.append(source)
    source.obj.hide_set(True)
    source.obj.hide_render=True
    base_image=next(n for n in source.mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image)
    source.mat.node_tree.nodes.active=base_image
    # Source mesh arrays are read once; only the real triangles within each
    # crop are copied, including their original UVs and scan relief.
    m=source.mesh
    coords=np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get("co",coords)
    coords=coords.reshape(-1,3)
    transform=np.array(source.forward,dtype=np.float64)
    coords=coords@transform[:3,:3].T+transform[:3,3]
    loops=np.empty(len(m.loops),dtype=np.int32)
    m.loops.foreach_get("vertex_index",loops)
    triangles=loops.reshape(-1,3)
    if len(triangles)!=len(m.polygons):
        raise RuntimeError("Indexed source is not triangular")
    uv=np.empty(len(m.loops)*2,dtype=np.float32)
    source.uv.foreach_get("uv",uv)
    uv=uv.reshape(-1,3,2)
    sp=np.empty((len(coords),3),dtype=np.float64)
    sp[:,0]=(coords[:,0]-source.lo.x)/(source.hi.x-source.lo.x)*520
    sp[:,1]=(source.hi.z-coords[:,2])/(source.hi.z-source.lo.z)*373
    sp[:,2]=coords[:,1]*source.side
    # Compute per-triangle 2D bounds once for selection; no whole-wall copy.
    tri_min=np.min(sp[triangles,:2],axis=1)
    tri_max=np.max(sp[triangles,:2],axis=1)
    reports=[]
    by_wall=defaultdict(list)
    for i,site in enumerate(sites):
        by_wall[site["wall_id"]].append((site,SOURCE_OUTLINES[i]))

    def clip(poly, axis, bound, sign):
        out=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            a=(p[axis]-bound)*sign
            b=(q[axis]-bound)*sign
            if a>=-1e-10:
                out.append(p)
            if (a>=0)!=(b>=0):
                out.append(p+(q-p)*(a/(a-b)))
        return out

    for wall_id, losses in by_wall.items():
        wall=targets[wall_id][1]
        a,b=Vector(wall["a"]),Vector(wall["b"])
        U=(b-a).normalized()
        N=Vector((-U.y,U.x))
        side=losses[0][0]["side"]
        N*=side
        half=wall["kalinlik"]/2
        # Outer face d=half. Retain the original exterior plane and the
        # original interior face. 18mm finish, 14mm backing, 150mm hatil.
        coat_inner=half-.032
        bearing_inner=coat_inner-.15
        def point(s,z,d):
            xy=a+U*s+N*d
            return (xy.x,xy.y,z)
        old=[o for o in scene.objects if o.type=="MESH"
             and o.get("d5_plan_id")==wall_id and
             str(o.get("d5_source_name","")).startswith(wall_id+"_")
             and not o.hide_render]
        if not old:
            raise RuntimeError(f"Measured original wall segments missing: {wall_id}")
        rects=[]
        for obj in old:
            if len(obj.data.vertices)!=8:
                raise RuntimeError(f"Expected measured box: {obj.name}")
            pts=[obj.matrix_world@v.co for v in obj.data.vertices]
            s=[(Vector((p.x,p.y))-a).dot(U) for p in pts]
            z=[p.z for p in pts]
            d=[(Vector((p.x,p.y))-a).dot(N) for p in pts]
            if abs(min(d)+half)>.0001 or abs(max(d)-half)>.0001:
                raise RuntimeError(f"Measured wall depth mismatch: {obj.name}")
            rects.append(tuple(round(v,5) for v in (min(s),max(s),min(z),max(z))))
        zlo=min(r[2] for r in rects)
        zhi=max(r[3] for r in rects)
        openings=[o for o in plan["acikliklar"] if o["duvar"]==wall_id and o["tur"]=="pencere"]
        heads=sorted({round(o["esik"]+o["yukseklik"],5) for o in openings})
        bands=[(zlo+.025,zlo+.175),(zhi-.15,zhi)]
        bands.extend((z-.075,z+.075) for z in heads)
        xs=sorted({r[i] for r in rects for i in (0,1)})
        zs=sorted({r[i] for r in rects for i in (2,3)}|
                  {round(v,5) for band in bands for v in band if zlo<v<zhi})
        cells=[]
        for i,(s0,s1) in enumerate(zip(xs,xs[1:])):
            for j,(z0,z1) in enumerate(zip(zs,zs[1:])):
                s,z=(s0+s1)/2,(z0+z1)/2
                if any(r[0]<s<r[1] and r[2]<z<r[3] for r in rects):
                    cells.append((i,j,any(lo<z<hi for lo,hi in bands)))
        expected_area=sum((r[1]-r[0])*(r[3]-r[2]) for r in rects)
        area=sum((xs[i+1]-xs[i])*(zs[j+1]-zs[j]) for i,j,_ in cells)
        if abs(expected_area-area)>1e-4:
            raise RuntimeError(f"Original apertures/area mismatch {wall_id}")
        def grid_volume(label,d0,d1,select,mat,grey,meters,grain=False):
            verts,faces,index,edges=[],[],{},{}
            def vert(i,j,k):
                key=(i,j,k)
                if key not in index:
                    index[key]=len(verts)
                    verts.append(point(xs[i],zs[j],(d0,d1)[k]))
                return index[key]
            for i,j,is_band in cells:
                if not select(is_band):
                    continue
                corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                faces.extend((tuple(vert(*p,0) for p in reversed(corners)),
                              tuple(vert(*p,1) for p in corners)))
                for p,q in zip(corners,corners[1:]+corners[:1]):
                    k=tuple(sorted((p,q)))
                    edges[k]=None if k in edges else (p,q)
            for edge in edges.values():
                if edge is not None:
                    p,q=edge
                    faces.append((vert(*p,0),vert(*q,0),vert(*q,1),vert(*p,1)))
            obj=link_part(scene,"D5_Facade_"+wall_id+"_"+label,verts,faces,mat,
                          scan_meters=meters)
            recalc(obj)
            if grain:
                layer=obj.data.uv_layers.active
                for poly in obj.data.polygons:
                    for li in poly.loop_indices:
                        p=obj.data.vertices[obj.data.loops[li].vertex_index].co
                        s=(Vector((p.x,p.y))-a).dot(U)
                        d=(Vector((p.x,p.y))-a).dot(N)
                        layer.data[li].uv=((p.z+d*.23)/meters[0],s/meters[1])
            tag(obj,wall,label,mat,grey)
            volume(obj.data)
            return obj
        view=state["view"]
        first=losses[0][0]
        s,z=first["offset_m"]
        view.focus_detail(point(s,z,half),Vector((*N,.03)),3.0)
        yield f"Avlu · {wall_id} gerçek 32 mm sıva ve taşıyıcı katmanları",None
        core=grid_volume("core",-half,bearing_inner,lambda _:True,earth,grey_earth,earth_m)
        adobe=grid_volume("adobe",bearing_inner,coat_inner,lambda band:not band,
                          earth,grey_earth,earth_m)
        hatil=grid_volume("hatil",bearing_inner,coat_inner,lambda band:band,
                          wood,grey_wood,wood_m,True)
        back=grid_volume("backing",coat_inner,half-.018,lambda _:True,earth,grey_earth,earth_m)
        finish=grid_volume("lime",half-.018,half,lambda _:True,lime,grey_earth,lime_m)
        for obj in old:
            hidden.append((obj,obj.hide_get(),obj.hide_render))
            obj.hide_set(True)
            obj.hide_render=True
        log(f"FACADE_LAYERS {wall_id} area={area:.5f} original_boxes={len(old)} hatil_bands={bands}")
        for site,outline in losses:
            label=site["label"]
            s0,z0=site["offset_m"]
            width,height=(v/100 for v in site["size_cm"])
            xmin,xmax=min(p[0] for p in outline),max(p[0] for p in outline)
            ymin,ymax=min(p[1] for p in outline),max(p[1] for p in outline)
            def mapped(px,py):
                return (s0+((px-xmin)/(xmax-xmin)-.5)*width,
                        z0+(.5-(py-ymin)/(ymax-ymin))*height)
            ring=[mapped(*p) for p in outline]
            view.focus_detail(point(s0,z0,half),Vector((*N,.08)),1.2)
            yield f"Avlu · {label}: gerçek sıva kırığı açılıyor",None
            def make_cut(factor,low,high):
                poly=[(s0+(s-s0)*factor,z0+(z-z0)*factor) for s,z in ring]
                n=len(poly)
                vs=[point(s,z,d) for d in (low,high) for s,z in poly]
                fs=[tuple(reversed(range(n))),tuple(range(n,n*2))]
                fs.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
                obj=link_part(scene,"D5_Facade_Cutter",vs,fs)
                temporary.append(obj)
                recalc(obj)
                obj.hide_render=True
                obj.hide_set(True)
                return obj
            cut=make_cut(1.,half-.019,half+.02)
            lost_finish=difference_layer(finish,cut)
            temporary.remove(cut)
            remove_obj(cut)
            cut=make_cut(.89,coat_inner-.001,half-.017)
            lost_back=difference_layer(back,cut)
            temporary.remove(cut)
            remove_obj(cut)
            # Real photographed relief behind the hole: crop actual source
            # triangles and their UVs, then fit only the local sample depth.
            # A narrow extra border is concealed by the intact backing.
            ids=np.flatnonzero((tri_max[:,0]>=xmin-2)&(tri_min[:,0]<=xmax+2)&
                               (tri_max[:,1]>=ymin-2)&(tri_min[:,1]<=ymax+2))
            if len(ids)<80:
                raise RuntimeError("Insufficient real scan coverage")
            depths=sp[triangles[ids],2]
            dep_lo,dep_hi=np.percentile(depths,[3,97])
            if dep_hi-dep_lo<1e-6:
                raise RuntimeError("No measured source relief")
            # Rectangular source crop is hidden by the irregular physical
            # opening. Cut it away from the real timber bands.
            limits=[z0-height/2-.012,z0+height/2+.012]
            levels=sorted(set(limits+[v for band in bands for v in band
                                     if limits[0]<v<limits[1]]))
            windows=[(lo,hi) for lo,hi in zip(levels,levels[1:])
                     if not any(a<(lo+hi)/2<b for a,b in bands)]
            verts=[]
            faces=[]
            uv_values=[]
            seen={}
            def index_vertex(p):
                depth=float(np.clip((p[2]-dep_lo)/(dep_hi-dep_lo),0,1))
                # Fit real relief to a 12mm exposed adobe surface. Source
                # units are not verified metric; record anisotropic fit.
                xyz=point(p[0],p[1],coat_inner+.001+depth*.012)
                # Preserve texture seams with independent per-loop UVs.
                k=tuple(round(x,7) for x in xyz)
                if k not in seen:
                    seen[k]=len(verts)
                    verts.append(xyz)
                return seen[k]
            for i in ids:
                pixels=sp[triangles[i]]
                values=[np.array((*mapped(p[0],p[1]),p[2],*t),dtype=float)
                        for p,t in zip(pixels,uv[i])]
                for lo,hi in windows:
                    poly=values
                    for axis,bound,sign in ((0,s0-width/2-.012,1),(0,s0+width/2+.012,-1),
                                            (1,lo,1),(1,hi,-1)):
                        if not poly:
                            break
                        poly=clip(poly,axis,bound,sign)
                    if len(poly)<3:
                        continue
                    for j in range(1,len(poly)-1):
                        ps=[poly[0],poly[j],poly[j+1]]
                        idx=[index_vertex(p) for p in ps]
                        if len(set(idx))<3:
                            continue
                        v=[Vector(verts[k]) for k in idx]
                        normal=(v[1]-v[0]).cross(v[2]-v[0])
                        if normal.length<1e-10:
                            continue
                        if normal.dot(Vector((*N,0)))<0:
                            idx.reverse()
                            ps.reverse()
                        faces.append(tuple(idx))
                        uv_values.extend(tuple(p[3:5]) for p in ps)
            if len(faces)<100:
                raise RuntimeError("No usable crop of photographed adobe")
            mesh=bpy.data.meshes.new("D5_Facade_RealAdobe_"+label)
            mesh.from_pydata(verts,[],faces)
            mesh.update()
            layer=mesh.uv_layers.new(name="ScanUV")
            for j,t in enumerate(uv_values):
                layer.data[j].uv=t
            mesh.materials.append(source.mat)
            for p in mesh.polygons:
                p.use_smooth=True
            obj=bpy.data.objects.new(mesh.name,mesh)
            scene.collection.objects.link(obj)
            tag(obj,wall,label+"-scan",source.mat,grey_earth)
            obj["d5_scan_source"]="pared_interior_adobe"
            obj["d5_source_crop_px"]=[xmin,ymin,xmax,ymax]
            record={"label":label,"wall":wall_id,"size_cm":site["size_cm"],
                    "finish_loss_m3":lost_finish,"backing_loss_m3":lost_back,
                    "source_crop_px":[xmin,ymin,xmax,ymax],"scan_faces":len(faces),
                    "source_depth_fit_m":.012,"hatil_bands":bands}
            reports.append(record)
            log("FACADE_LOSS "+json.dumps(record))
            yield f"Avlu · {label}: gerçek kerpiç ve hatıl görünüyor",None
    source.close()
    sources.clear()
    scene["d5_chain_stage"]="facade-plaster"
    scene["d5_facade_losses"]=json.dumps(reports)
    (ortak.ROOT/"var/agent/D5-facade-losses.json").write_text(
        json.dumps(reports,indent=2)+"\n",encoding="utf-8")
    log("PENDING four debris fans and separate settlement/crack work; no visual acceptance")
    yield "Avlu · Dört gerçek kerpiç açıklığı ve sıva katmanları kayda hazır",None


def rim_steps(scene,log):
    """Rebuild only the two plaster coats from actual scan profiles.

    The already fitted photographed adobe crops, timber, apertures, and
    bearing core stay exactly where they were. No global displacement.
    """
    from construction_mesh import link_part
    state=bpy.app.driver_namespace[ortak.JOB]
    entry=next(e for e in ortak.ledger()["1"] if e["id"]=="K1-6")
    sites=entry["patches"]
    targets=ortak.plan_targets(ortak.read_plan())
    textured=bool(scene.get("d5_texture_preview"))
    previous=scene.get("d5_chain_stage")
    old_records=json.loads(scene["d5_facade_losses"])
    saved=[]
    cuts=[]
    groups=[]
    source=None
    def remove_cut(obj):
        data=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if data.users==0:
            bpy.data.meshes.remove(data)
    def undo():
        for obj,mesh in reversed(saved):
            new=obj.data
            obj.data=mesh
            if new.users==0:
                bpy.data.meshes.remove(new)
        for obj in cuts:
            remove_cut(obj)
        for group in groups:
            if group.users==0:
                bpy.data.node_groups.remove(group)
        if source is not None:
            source.close()
        scene["d5_chain_stage"]=previous
        scene["d5_facade_losses"]=json.dumps(old_records)
    state["undo"].append(undo)
    source=AdobeSource(scene,log)
    source.obj.hide_render=True
    source.obj.hide_set(True)
    scanmat=source.mat
    scanmat.use_fake_user=True
    base=next(n for n in scanmat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image)
    scanmat.node_tree.nodes.active=base
    grey=bpy.data.materials["D5_Clay_kerpic"]
    reports=[]
    by_wall=defaultdict(list)
    for site,outline in zip(sites,SOURCE_OUTLINES):
        by_wall[site["wall_id"]].append((site,outline))
    for wall_id,losses in by_wall.items():
        wall=targets[wall_id][1]
        a,b=Vector(wall["a"]),Vector(wall["b"])
        U=(b-a).normalized()
        N=Vector((-U.y,U.x))*losses[0][0]["side"]
        half=wall["kalinlik"]/2
        def point(s,z,d):
            xy=a+U*s+N*d
            return Vector((xy.x,xy.y,z))
        def local(p):
            q=Vector((p.x,p.y))-a
            return q.dot(U),p.z,q.dot(N)
        def part(label):
            found=[o for o in scene.objects if o.get("d5_id")==f"K1-6:{wall_id}:{label}"]
            if len(found)!=1:
                raise RuntimeError(f"Expected one saved layer {wall_id}/{label}")
            return found[0]
        core=part("core")
        coats=[]
        for label,low,high in (("backing",half-.032,half-.018),("lime",half-.018,half)):
            obj=part(label)
            orig=obj.data
            saved.append((obj,orig))
            real=bpy.data.materials[json.loads(orig["d5_real_slots"])["0"]]
            mesh=core.data.copy()
            inv=obj.matrix_world.inverted()
            world=[core.matrix_world@v.co for v in mesh.vertices]
            depths=[local(p)[2] for p in world]
            lo,hi=min(depths),max(depths)
            if abs(lo+half)>1e-4 or abs(hi-(half-.182))>1e-4:
                raise RuntimeError(f"Unexpected bearing core thickness: {wall_id} {lo}/{hi}")
            for v,p,d in zip(mesh.vertices,world,depths):
                new_d=low+(d-lo)/(hi-lo)*(high-low)
                v.co=inv@(p+Vector((*N,0))*(new_d-d))
            mesh.materials.clear()
            mesh.materials.append(real if textured else grey)
            mesh["d5_real_slots"]=json.dumps({"0":real.name})
            mesh["d5_clay_slots"]=json.dumps({"0":grey.name})
            mesh.update()
            obj.data=mesh
            recalc(obj)
            volume(mesh)
            coats.append((obj,low,high,real))
        for site,outline in losses:
            label=site["label"]
            s0,z0=site["offset_m"]
            width,height=(v/100 for v in site["size_cm"])
            xmin,xmax=min(p[0] for p in outline),max(p[0] for p in outline)
            ymin,ymax=min(p[1] for p in outline),max(p[1] for p in outline)
            center=Vector(((xmin+xmax)/2,(ymin+ymax)/2))
            # Densify the photographed trace. Follow the strongest actual
            # relief transition in a narrow search around it, not random noise.
            coarse=[Vector(p) for p in outline]
            smoothed=[]
            for p,q in zip(coarse,coarse[1:]+coarse[:1]):
                smoothed.extend((p.lerp(q,.18),p.lerp(q,.82)))
            raw=[]
            for p,q in zip(smoothed,smoothed[1:]+smoothed[:1]):
                d=q-p
                meters=Vector((d.x*width/(xmax-xmin),d.y*height/(ymax-ymin))).length
                n=max(1,math.ceil(meters/.006))
                raw.extend(p.lerp(q,i/n) for i in range(n))
            values=[]
            for p in raw:
                radial=(p-center).normalized()
                profile=[]
                for t in (-1.2,-.6,0,.6,1.2):
                    v=p+radial*t
                    sample=source.hit(v.x/520,1-v.y/373)
                    if sample is None:
                        raise RuntimeError(f"Source rim ray missed {label}")
                    profile.append(sample[0])
                # Relocate only by sub-pixel scan gradient; keep the trace
                # ordered and within the measured envelope.
                jumps=[abs(y-x) for x,y in zip(profile,profile[1:])]
                index=int(np.argmax(jumps))
                delta=(-.9,-.3,.3,.9)[index]
                values.append((p,radial,delta,profile[2],max(jumps)))
            trace=[]
            for i,(p,radial,delta,h,g) in enumerate(values):
                delta=(values[(i-1)%len(values)][2]+2*delta+
                       values[(i+1)%len(values)][2])/4
                trace.append(p+radial*delta*.75)
            bounds=(min(p.x for p in trace),max(p.x for p in trace),
                    min(p.y for p in trace),max(p.y for p in trace))
            hs=np.array([v[3] for v in values])
            gs=np.array([v[4] for v in values])
            h0,h1=np.percentile(hs,[5,95])
            g0,g1=np.percentile(gs,[5,95])
            if h1-h0<1e-6 or g1-g0<1e-7:
                raise RuntimeError(f"No measured rim relief {label}")
            ring=[Vector((((p.x-bounds[0])/(bounds[1]-bounds[0])-.5)*width,
                          (.5-(p.y-bounds[2])/(bounds[3]-bounds[2]))*height))
                  for p in trace]
            zlevels=(-.034,-.029,-.023,-.018,-.010,-.003,0,.014)
            vertices=[]
            for j,d in enumerate(zlevels):
                for i,p in enumerate(ring):
                    h=float(np.clip((hs[i]-h0)/(h1-h0),0,1))
                    g=float(np.clip((gs[i]-g0)/(g1-g0),0,1))
                    # Thin, intermittent undercut lips and stepped layers;
                    # actual profile controls width and tilt of every chip.
                    shifts=(.003+.005*h,.001+.006*g,-.003+.008*h,
                            -.002+.006*g,-.003+.007*h,.003*g,0.,0.)
                    q=p+p.normalized()*shifts[j]
                    vertices.append(point(s0+q.x,z0+q.y,half+d))
            n=len(ring)
            faces=[tuple(reversed(range(n))),tuple(range((len(zlevels)-1)*n,len(zlevels)*n))]
            for j in range(len(zlevels)-1):
                for i in range(n):
                    k=(i+1)%n
                    x,y=j*n+i,j*n+k
                    p,q=(j+1)*n+i,(j+1)*n+k
                    faces.extend(((x,y,q),(x,q,p)))
            cut=link_part(scene,"D5_RealRimCutter_"+label,vertices,faces)
            cuts.append(cut)
            recalc(cut)
            volume(cut.data)
            cut.hide_render=True
            cut.hide_set(True)
            state["view"].focus_detail(point(s0,z0,half),Vector((*N,.08)),1.15)
            yield f"Avlu · {label}: taramadan {n} kırık kenar örneği",None
            loss={}
            for obj,low,high,real in coats:
                kind="lime" if high==half else "backing"
                loss[kind]=difference(obj,cut,groups)
            cuts.remove(cut)
            remove_cut(cut)
            record=next(dict(row) for row in old_records if row["label"]==label)
            record["finish_loss_m3"]=loss["lime"]
            record["backing_loss_m3"]=loss["backing"]
            record["rim_profile_samples"]=n
            record["rim_source_depth_range_units"]=float(h1-h0)
            record["rim_max_lateral_shift_m"]=.008
            reports.append(record)
            log("RIM_PROFILE "+json.dumps(record))
            yield f"Avlu · {label}: düzensiz ve ince katmanlı sıva kenarı",None
        # Assign the scan's actual photo UV to the fracture surfaces; keep
        # the existing photographic plaster maps at metre scale elsewhere.
        for obj,low,high,real in coats:
            mesh=obj.data
            mesh.materials.clear()
            mesh.materials.append(real if textured else grey)
            mesh.materials.append(scanmat if textured else grey)
            mesh["d5_real_slots"]=json.dumps({"0":real.name,"1":scanmat.name})
            mesh["d5_clay_slots"]=json.dumps({"0":grey.name,"1":grey.name})
            layer=mesh.uv_layers.active or mesh.uv_layers.new(name="MetricUV")
            meters=tuple(real["d5_meters"])
            positions=[obj.matrix_world@v.co for v in mesh.vertices]
            loc=[local(p) for p in positions]
            used=0
            cache={}
            for face in mesh.polygons:
                ls=[loc[i] for i in face.vertices]
                center=(sum(v[0] for v in ls)/len(ls),sum(v[1] for v in ls)/len(ls))
                flat=all(abs(v[2]-low)<1e-5 for v in ls) or all(abs(v[2]-high)<1e-5 for v in ls)
                site_outline=next(((site,outline) for site,outline in losses
                    if abs(center[0]-site["offset_m"][0])<site["size_cm"][0]/200+.013
                    and abs(center[1]-site["offset_m"][1])<site["size_cm"][1]/200+.013),None)
                fractured=site_outline is not None and not flat
                face.material_index=int(fractured)
                used+=int(fractured)
                if fractured:
                    site,outline=site_outline
                    s0,z0=site["offset_m"]
                    w,h=(v/100 for v in site["size_cm"])
                    xmin,xmax=min(p[0] for p in outline),max(p[0] for p in outline)
                    ymin,ymax=min(p[1] for p in outline),max(p[1] for p in outline)
                for li in face.loop_indices:
                    idx=mesh.loops[li].vertex_index
                    s,z,d=loc[idx]
                    if fractured:
                        key=(site["label"],idx)
                        if key not in cache:
                            x=xmin+(s-s0+w/2)/w*(xmax-xmin)
                            y=ymin+(z0+h/2-z)/h*(ymax-ymin)
                            radial=Vector((x-(xmin+xmax)/2,y-(ymin+ymax)/2)).normalized()
                            p=Vector((x,y))-radial*max(0,half-d)/.032*1.2
                            sample=source.hit(p.x/520,1-p.y/373)
                            if sample is None:
                                raise RuntimeError("Missing photographic fracture UV")
                            cache[key]=sample[1]
                        layer.data[li].uv=cache[key]
                    else:
                        p=positions[idx]
                        normal=obj.matrix_world.to_3x3()@face.normal
                        axis=max(range(3),key=lambda j:abs(normal[j]))
                        u,v=((1,2),(0,2),(0,1))[axis]
                        layer.data[li].uv=(p[u]/meters[0],p[v]/meters[1])
            mesh.update()
            if used<100:
                raise RuntimeError(f"No fine fracture surface {obj.name}: {used}")
            log(f"RIM_UV {obj.name} real_scan_faces={used} volume_m3={volume(mesh):.7f}")
            yield f"Avlu · {wall_id}: kırık yüzeylerin gerçek fotoğraf dokuları",None
    source.close()
    source=None
    scene["d5_chain_stage"]="facade-rims"
    scene["d5_facade_losses"]=json.dumps(reports)
    (ortak.ROOT/"var/agent/D5-facade-rims.json").write_text(json.dumps(reports,indent=2)+"\n",encoding="utf-8")
    log("PENDING debris settlement and structural cracks; no final acceptance")
    yield "Avlu · Dört kırık sıva kenarı gerçek kaplamalarıyla hazır",None
