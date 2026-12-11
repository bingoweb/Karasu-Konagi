"""Frame 1: measured roof construction before placing the real fallen scans."""
import json
import math
from collections import defaultdict

import bpy
from mathutils import Matrix, Vector

from construction_mesh import link_part
from geometry_parts import curved_tile
from d5 import ortak

FRAME = "01_avlu"
# A structural checkpoint only. No ledger record is declared complete until
# its lost matter, connections and final geometry are in place.
IMPLEMENTED_IDS = ()
ROOF_STAGE = "roof-geometry"


def linear(knots, x):
    x = max(knots[0][0], min(knots[-1][0], x))
    for (a, u), (b, v) in zip(knots, knots[1:]):
        if a <= x <= b:
            return u + (v-u) * (x-a) / (b-a)
    return knots[-1][1]


def clipped(poly, distance):
    """Trim construction members to measured roof planes and existing holes."""
    output = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = distance(a), distance(b)
        if da >= -1e-8:
            output.append(a)
        if (da >= 0) != (db >= 0):
            p = a + (b-a) * (da/(da-db))
            if not output or (p-output[-1]).length > 1e-7:
                output.append(p)
    clean = []
    for p in output:
        if not clean or (p-clean[-1]).length > 1e-7:
            clean.append(p)
    if len(clean) > 1 and (clean[0]-clean[-1]).length < 1e-7:
        clean.pop()
    return clean


def polygon_contains(poly, point):
    # Convex pieces from the measured clay roof; allow the shared boundaries.
    signs = [(b.x-a.x)*(point.y-a.y)-(b.y-a.y)*(point.x-a.x)
             for a,b in zip(poly, poly[1:]+poly[:1])]
    return min(signs) >= -1e-6 or max(signs) <= 1e-6


class Roof:
    def __init__(self, scene, log):
        self.scene, self.log = scene, log
        self.entries = {row["id"]:row for row in ortak.ledger()["1"]}
        self.plan = ortak.read_plan()
        self.targets = ortak.plan_targets(self.plan)
        self.ident = self.entries["K1-1"]["yer"]["plan_id"]
        self.roof = self.targets[self.ident][1]
        self.ridge_drop = self.entries["K1-1"]["olcu_cm"]["ridge"]/100
        self.corner_drop = self.entries["K1-1"]["olcu_cm"]["corners"]/100
        self.eave_anchor = ortak.anchor(self.entries["K1-2"], self.plan, self.targets)
        self.x0,self.y0,self.x1,self.y1 = self.roof["dikdortgen"]
        self.e = self.roof["sacak"]
        self.pitch = math.radians(self.roof["egim"])
        self.slope = math.tan(self.pitch)
        self.coll = ortak.frame_collection(scene, FRAME)
        self.old = [o for o in scene.objects if o.get("d5_plan_id")==self.ident
                    and o.get("d5_source_name")]
        if not self.old:
            raise RuntimeError("Measured roof parts missing")
        self.facets = defaultdict(list)
        for obj in self.old:
            for face in obj.data.polygons:
                if face.normal.z < .8:
                    continue
                points = [obj.matrix_world @ obj.data.vertices[i].co for i in face.vertices]
                nx,ny = face.normal.x,face.normal.y
                up = (1,0) if abs(nx)>abs(ny) and nx<0 else (
                    (-1,0) if abs(nx)>abs(ny) else ((0,1) if ny<0 else (0,-1)))
                self.facets[up].append([Vector((v.x,v.y)) for v in points])
        if len(self.facets) != 4:
            raise RuntimeError(f"Expected four roof planes, got {len(self.facets)}")
        self.wood = bpy.data.materials.get("D5_Clay_ahsap")
        self.tile = bpy.data.materials.get("D5_Clay_roof")
        if self.wood is None or self.tile is None:
            raise RuntimeError("Clay materials unavailable")
        self.created = []
        self.nodes = {}
        self.prototypes = {}
        self.counter = defaultdict(int)
        for obj in self.coll.all_objects:
            key, sep, number = str(obj.get("d5_id","")).rpartition(":")
            if sep and number.isdigit():
                self.counter[key] = max(self.counter[key],int(number))
        self.missing = []
        self.slipped = []
        self.tile_count = 0
        self.support_count = 0

    def put(self, obj, key):
        self.counter[key] += 1
        obj["d5_id"] = f"{key}:{self.counter[key]:05}"
        obj["d5_plan_id"] = self.ident
        self.coll.objects.link(obj)
        self.created.append(obj)
        return obj

    def depth(self, x, y):
        return min(x-self.x0,self.x1-x,y-self.y0,self.y1-y)

    def drop(self, x, y):
        # A small set of unequal support settlements; every individual member
        # follows the same physical support elevations. No noise or sine field.
        distances = (x-self.x0, self.x1-x, y-self.y0, self.y1-y)
        side = min(range(4),key=distances.__getitem__)
        tx = (x-self.x0+self.e)/(self.x1-self.x0+2*self.e)
        ty = (y-self.y0+self.e)/(self.y1-self.y0+2*self.e)
        c = self.corner_drop
        if side == 2:
            edge = linear([(0,c),(.15,.012),(.29,.118),(.46,.018),(.59,.084),(.78,.016),(1,c)],tx)
        else:
            edge = linear([(0,c),(.33,.02),(.71,.036),(1,c)],ty if side<2 else tx)
        ridge = linear([(0,c),(.50,self.ridge_drop),(1,c)],tx)
        rise = max(0,min(1,(min(distances)+self.e)/((self.y1-self.y0)/2+self.e)))
        return edge*(1-rise)+ridge*rise

    def deck_z(self,x,y):
        return self.roof["oturma"] + self.slope*self.depth(x,y) + self.roof["kaplama"] - .16 - self.drop(x,y)

    def part(self, poly, top, bottom, key):
        if len(poly)<3:
            return
        area=sum(a.x*b.y-b.x*a.y for a,b in zip(poly,poly[1:]+poly[:1]))
        if abs(area)<1e-7:
            return
        if area<0:
            poly=list(reversed(poly))
        n=len(poly)
        vertices=[(p.x,p.y,self.deck_z(p.x,p.y)+offset)
                  for offset in (bottom,top) for p in poly]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        obj=link_part(self.scene,"D5_Roof_"+key,vertices,faces,self.wood)
        self.put(obj,key)
        self.support_count+=1

    @staticmethod
    def limits(polys, axis):
        values=[p.dot(axis) for poly in polys for p in poly]
        return min(values),max(values)

    def strips(self, polys, axis, pitch, width, top, bottom, key):
        lo,hi=self.limits(polys,axis)
        for i in range(math.ceil((hi-lo)/pitch)):
            lower=lo+i*pitch+(pitch-width)/2
            upper=min(hi,lower+width)
            if upper-lower<.005:
                continue
            for poly in polys:
                part=clipped(poly,lambda p:p.dot(axis)-lower)
                if part:
                    part=clipped(part,lambda p:upper-p.dot(axis))
                    self.part(part,top,bottom,key)
            if i%12==11:
                yield

    def node_group(self, concave, variant):
        key=(concave,variant)
        if key in self.nodes:
            return self.nodes[key]
        # Dimensions: 42 cm traditional taper, with three small hand-made
        # variations. Only intact pieces are authored here; breakage is scanned.
        width=(.164,.172,.158)[variant]
        length=(.420,.409,.431)[variant]
        narrow=(.130,.137,.127)[variant]
        verts,faces=curved_tile(length,width,narrow,.012,.043,segments=12,concave=concave)
        mesh=bpy.data.meshes.new("D5_IntactTile")
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        mesh.materials.append(self.tile)
        obj=bpy.data.objects.new("D5_TilePrototype",mesh)
        self.scene.collection.objects.link(obj)
        self.put(obj,"tile-source")
        obj.hide_set(True)
        obj.hide_render=True
        self.prototypes[key]=obj
        group=bpy.data.node_groups.new("D5_RoofInstances","GeometryNodeTree")
        group.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        group.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        nodes=group.nodes
        inp=nodes.new("NodeGroupInput")
        out=nodes.new("NodeGroupOutput")
        info=nodes.new("GeometryNodeObjectInfo")
        info.transform_space="ORIGINAL"
        info.inputs["Object"].default_value=obj
        info.inputs["As Instance"].default_value=True
        attr=nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type="FLOAT_VECTOR"
        attr.inputs["Name"].default_value="tile_rotation"
        rotation=nodes.new("FunctionNodeEulerToRotation")
        instances=nodes.new("GeometryNodeInstanceOnPoints")
        group.links.new(inp.outputs["Geometry"],instances.inputs["Points"])
        group.links.new(info.outputs["Geometry"],instances.inputs["Instance"])
        group.links.new(attr.outputs["Attribute"],rotation.inputs[0])
        group.links.new(rotation.outputs[0],instances.inputs["Rotation"])
        group.links.new(instances.outputs["Instances"],out.inputs["Geometry"])
        self.nodes[key]=group
        return group

    def instance_batch(self, rows):
        by_kind=defaultdict(list)
        for row in rows:
            by_kind[(row["concave"],row["variant"])].append(row)
        for key,parts in by_kind.items():
            mesh=bpy.data.meshes.new("D5_TilePoints")
            mesh.from_pydata([p["position"] for p in parts],[],[])
            attr=mesh.attributes.new("tile_rotation","FLOAT_VECTOR","POINT")
            attr.data.foreach_set("vector",[v for p in parts for v in p["rotation"]])
            mesh.update()
            obj=bpy.data.objects.new("D5_RoofTileRow",mesh)
            self.scene.collection.objects.link(obj)
            self.put(obj,"tile-row")
            obj["tile_instances"]=len(parts)
            modifier=obj.modifiers.new("Traditional separate tiles","NODES")
            modifier.node_group=self.node_group(*key)
            self.tile_count+=len(parts)

    def tile_row(self, polys, up, along, d, first, lower, upper):
        out=[]
        # Two rows of opposite half-shells, longitudinal overlap 10 cm.
        span=.198
        start=lower+span/2
        basis=Matrix((Vector((along.x,along.y,0)),
                      Vector((up.x*math.cos(self.pitch),up.y*math.cos(self.pitch),math.sin(self.pitch))),
                      Vector((-up.x*math.sin(self.pitch),-up.y*math.sin(self.pitch),math.cos(self.pitch))))).transposed()
        euler=basis.to_euler()
        for i in range(math.ceil((upper-lower)/span)):
            for cover in (False,True):
                t=start+(i+(.5 if cover else 0))*span
                point=along*t+up*d
                # Existing clay facets include measured roof openings. Test the
                # footprint at both ends; never fill the cihannuma aperture.
                sample_start=0.075 if first else .025
                samples=[point+along*side+up*(distance*math.cos(self.pitch))
                         for side in (-.055,.055)
                         for distance in (sample_start,.39)]
                if not all(any(polygon_contains(p,s) for p in polys) for s in samples):
                    continue
                z=self.deck_z(point.x,point.y)+.04+.043+.012+(.008 if cover else 0)
                out.append({"concave":not cover,"variant":(i+int(cover)+int(abs(d)*100))%3,
                            "position":(point.x,point.y,z),"rotation":tuple(euler)})
        return out

    def damage_eave(self, rows):
        # Restrict the ledger's measured loss to the courtyard-facing eave.
        rows.sort(key=lambda r:r["position"][0])
        size=self.entries["K1-2"]["olcu_cm"]
        count=round(len(rows)*size["missing_percent"]/100)
        if count<1:
            raise RuntimeError("Courtyard eave contains no removable tiles")
        max_cluster=size["largest_cluster_count"]
        # The four different loss groups follow two localized support failures
        # and the weakened rafter pair, rather than equal intervals.
        if count != 28 or max_cluster != 8:
            raise RuntimeError("Reassess eave losses if the measured tile layout changes")
        broken_anchor=ortak.anchor(self.entries["K1-4"],self.plan,self.targets)
        centers=(self.eave_anchor.x-4.12,broken_anchor.x+.22,
                 self.eave_anchor.x-.72,self.eave_anchor.x+2.17)
        widths=(5,8,7,8)
        removed=set()
        clusters=[]
        for target,width in zip(centers,widths):
            center=min(range(len(rows)),key=lambda i:abs(rows[i]["position"][0]-target))
            left=max(0,min(len(rows)-width,center-width//2))
            group=set(range(left,left+width))
            if group & removed:
                raise RuntimeError("Adjacent missing tile clusters overlap")
            removed.update(group)
            clusters.append([rows[j]["position"] for j in sorted(group)])
        candidates=[]
        for j in sorted(removed):
            for k in (j-1,j+1):
                if 0<=k<len(rows) and k not in removed and k not in candidates:
                    candidates.append(k)
        # Pick tiles next to different loss edges, not exclusively the first
        # group encountered in a left-to-right iteration.
        slips=[candidates[i] for i in (0,1,3,5,7) if i<len(candidates)][:size["slipped_count"]]
        if len(slips)!=size["slipped_count"]:
            raise RuntimeError("Insufficient retained tiles at damage edges")
        for i,j in enumerate(slips):
            row=rows[j]
            x,y,z=row["position"]
            delta=(.083,.121,.074,.139,.097)[i]
            row["position"]=(x,y-delta,z-self.slope*delta)
            row["rotation"]=(row["rotation"][0]+(.012,-.025,.019,-.011,.026)[i],
                             row["rotation"][1],row["rotation"][2]+(.038,-.025,.021,-.042,.034)[i])
            self.slipped.append(row["position"])
        self.missing=[p for cluster in clusters for p in cluster]
        self.log(f"EAVE_LOSS candidates={len(rows)} missing={len(removed)} clusters={[len(c) for c in clusters]} slipped={len(slips)}")
        # Store actual fall origins for the next K1-3 scan placement, never
        # invent disconnected deposits after the fact.
        data={"ledger":self.entries["K1-2"]["id"],"clusters_m":clusters,
              "removed":len(removed),"slipped_m":self.slipped}
        (ortak.ROOT/"var/agent/D5-roof-loss.json").write_text(
            json.dumps(data,indent=2)+"\n",encoding="utf-8")
        return [r for j,r in enumerate(rows) if j not in removed]

    def steps(self):
        # The old slab is kept intact until the new parts exist. A failed build
        # restores visibility and never overwrites the last saved clean base.
        state=bpy.app.driver_namespace[ortak.JOB]
        def undo():
            for obj in reversed(self.created):
                if bpy.data.objects.get(obj.name) is not None:
                    bpy.data.objects.remove(obj,do_unlink=True)
            for obj in self.old:
                obj.hide_set(False)
                obj.hide_render=False
        state["undo"].append(undo)
        view=state["view"]
        for obj in self.old:
            obj.hide_set(True)
            obj.hide_render=True
        view.focus_detail((self.eave_anchor.x,self.eave_anchor.y+1,6.8),(-.5,-1,.48),10)
        yield "Avlu · Çatı taşıyıcıları ve gerçek tahtalar",None
        for direction,polys in self.facets.items():
            up=Vector(direction)
            along=Vector((up.y,-up.x))
            for _ in self.strips(polys,along,.50,.12,-.045,-.185,"rafter"):
                yield "Avlu · Mertekler tek tek yerleştiriliyor",None
            for _ in self.strips(polys,along,.245,.242,0,-.045,"deck-board"):
                yield "Avlu · Tahta çatı örtüsü döşeniyor",None
            for _ in self.strips(polys,up,.296,.048,.04,0,"batten"):
                yield "Avlu · Kiremit altı çıtaları yerleştiriliyor",None
            low,high=self.limits(polys,up)
            left,right=self.limits(polys,along)
            step=.32*math.cos(self.pitch)
            batch=[]
            for i in range(math.ceil((high-low)/step)):
                rows=self.tile_row(polys,up,along,low+i*step,i==0,left,right)
                if direction==(0,1) and i==0:
                    rows=self.damage_eave(rows)
                batch.extend(rows)
                if i%3==2 or i==math.ceil((high-low)/step)-1:
                    self.instance_batch(batch)
                    batch=[]
                    yield "Avlu · Oluk ve kapak kiremitleri sıralanıyor",None
        bpy.context.view_layer.update()
        count=sum(1 for instance in bpy.context.evaluated_depsgraph_get().object_instances
                  if instance.is_instance and instance.parent is not None
                  and instance.parent.original.get("tile_instances",0))
        if count!=self.tile_count:
            raise RuntimeError(f"Tile instancing count mismatch {count} != {self.tile_count}")
        if len(self.missing)==0 or len(self.slipped)!=self.entries["K1-2"]["olcu_cm"]["slipped_count"]:
            raise RuntimeError("Courtyard eave damage did not materialize")
        self.scene["d5_chain_stage"]=ROOF_STAGE
        self.log(f"ROOF_GEOMETRY support_pieces={self.support_count} intact_tiles={count} "
                 f"ridge_drop_m={self.ridge_drop:.3f} corner_drop_m={self.corner_drop:.3f}")
        self.log("PENDING: scanned debris, damaged rafter ends, hip/ridge cover closure and visual review")
        # Retain hidden measured originals as an explicit rebuild reference;
        # the full clean rebuild recreates them rather than layering duplicates.
        yield "Avlu · Çatı sıraları ve eksik kiremitler kayda hazır",None


def roof_geometry(scene, log):
    yield "Avlu · Tarihi kiremit çatının ölçülü yapımı",FRAME
    yield from Roof(scene,log).steps()


def steps(scene, log):
    yield from roof_geometry(scene, log)
    yield from rafter_scans(scene, log)
    yield from roof_joinery(scene, log)
    yield from adjust_eave(scene, log)
    yield from fallen_wood(scene, log)
    yield from cih_glazing(scene, log)
    yield from cih_sills(scene, log)
    yield from cih_sill_refine(scene, log)
    yield from cih_glass_debris(scene, log)
    yield from cih_sill_debris(scene, log)
    from d5 import facade
    yield from facade.facade_steps(scene,log)
    yield from facade.rim_steps(scene,log)
    from d5 import debris
    yield from debris.steps(scene,log)


def inspect_scans(scene, log):
    """Uncommitted source inspection in the actual courtyard work area."""
    name = "D5_RoofScanPreview"
    if bpy.data.collections.get(name):
        raise RuntimeError("Previous scan inspection still present")
    parent = bpy.data.collections.new(name)
    scene.collection.children.link(parent)
    def undo():
        for obj in tuple(parent.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for child in tuple(parent.children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(parent)
        if "d5_scan_preview" in scene:
            del scene["d5_scan_preview"]
    bpy.app.driver_namespace[ortak.JOB]["undo"].append(undo)
    plan = ortak.read_plan()
    ledger = {r["id"]:r for r in ortak.ledger()["1"]}
    anchor = ortak.anchor(ledger["K1-3"], plan)
    # Temporary display transforms only; production scale is calibrated after
    # seeing the individual tiles and split grain in these real meshes.
    sources = (("roof_rubble_pile_debris", -1.7, 2.0),
               ("broken_spruce_beam", .05, .65),
               ("rotted_wood", 1.4, .95))
    records = []
    for ident, offset, span in sources:
        collection, objects, lo, hi = ortak.append_scan(scene, ident, parent, log)
        scale = span/max(hi-lo)
        base = Vector(((lo.x+hi.x)/2, (lo.y+hi.y)/2, lo.z))
        target = Vector((anchor.x+offset, anchor.y-1.5, anchor.z+.005))
        matrix = Matrix.Translation(target) @ Matrix.Scale(scale,4) @ Matrix.Translation(-base)
        for obj in objects:
            obj.matrix_world = matrix @ obj.matrix_world
            obj["d5_preview_only"] = True
        bpy.context.view_layer.update()
        low, high = ortak.scan_bounds(objects)
        records.append({"id":ident,"collection":collection.name,
                        "objects":[o.name for o in objects],"preview_scale":scale,
                        "source_bounds":[list(lo),list(hi)],
                        "preview_bounds":[list(low),list(high)]})
        yield "Avlu · Gerçek tarama inceleniyor: "+ident,None
    scene["d5_scan_preview"] = True
    bpy.app.driver_namespace[ortak.JOB]["view"].focus_detail(
        (anchor.x-.25,anchor.y-1.5,anchor.z+.35),(.1,-1,.7),6)
    (ortak.ROOT/"var/agent/D5-roof-scan-preview.json").write_text(
        json.dumps(records,indent=2)+"\n",encoding="utf-8")
    log("PREVIEW_ONLY: source meshes inspected in the courtyard; no working file save")
    yield "Avlu · Kırık kiremit ve çürük ahşap taramaları",None


def discard_scan_preview(scene):
    parent = bpy.data.collections.get("D5_RoofScanPreview")
    if parent is not None:
        for obj in tuple(parent.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for child in tuple(parent.children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(parent)
    if "d5_scan_preview" in scene:
        del scene["d5_scan_preview"]


def rafter_scans(scene, log):
    """Replace the two weakened eave terminals by real scanned spruce."""
    discard_scan_preview(scene)
    roof = Roof(scene, log)
    entry = roof.entries["K1-4"]
    anchor = ortak.anchor(entry, roof.plan, roof.targets)
    eave = roof.y0-roof.e
    candidates = []
    for obj in roof.coll.all_objects:
        if not str(obj.get("d5_id","")).startswith("rafter:"):
            continue
        lo, hi = ortak.scan_bounds([obj])
        if abs(lo.y-eave) < .004 and hi.y-lo.y > .55 and hi.x-lo.x < .20:
            candidates.append((abs((lo.x+hi.x)/2-anchor.x),obj,lo,hi))
    candidates.sort(key=lambda row:(row[0],row[1].name))
    count = entry["olcu_cm"]["broken_rafter_count"]
    selected = candidates[:count]
    if len(selected) != count or count != 2:
        raise RuntimeError("Expected the two measured eave rafter terminals")
    created = []
    backups = []
    source_parent = bpy.data.collections.new("D5_RoofSourceWork")
    scene.collection.children.link(source_parent)
    def discard_source():
        for obj in tuple(source_parent.all_objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        for child in tuple(source_parent.children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(source_parent)
    source_alive = [True]
    def undo():
        for obj in reversed(created):
            bpy.data.objects.remove(obj,do_unlink=True)
        for obj, mesh in backups:
            obj.data=mesh
        if source_alive[0]:
            discard_source()
        if "d5_scan_rafter_scale" in scene:
            del scene["d5_scan_rafter_scale"]
        scene["d5_chain_stage"]="roof-geometry"
    bpy.app.driver_namespace[ortak.JOB]["undo"].append(undo)
    view = bpy.app.driver_namespace[ortak.JOB]["view"]
    view.focus_detail((anchor.x,eave+.05,roof.deck_z(anchor.x,eave)-.12),(-.3,-1,-.27),3.2)
    yield "Avlu · Saçak altındaki iki çürük mertek ucu",None
    collection, objects, _, _ = ortak.append_scan(
        scene,"broken_spruce_beam",source_parent,log)
    textured = [o for o in objects if o.data.uv_layers]
    if len(textured)!=1 or len(objects)!=2:
        raise RuntimeError("Unexpected broken spruce source structure")
    src = textured[0]
    # The second UV-less 423-face object has overlapping bounds and is the
    # low-poly proxy. Keep only the high-resolution photographed surface.
    proxy=next(o for o in objects if o!=src)
    if len(proxy.data.polygons)!=423:
        raise RuntimeError("Unexpected spruce proxy")
    for obj in objects:
        obj.hide_set(True)
        obj.hide_render=True
    lo,hi=ortak.scan_bounds([src])
    raw_end=Vector((hi.x,(lo.y+hi.y)/2,(lo.z+hi.z)/2))
    span=hi-lo
    along=Vector((0,math.cos(roof.pitch),math.sin(roof.pitch)))
    cross=Vector((-1,0,0))
    normal=along.cross(cross)
    basis=Matrix((along,cross,normal)).transposed()
    records=[]
    for index,(_,rafter,lower,upper) in enumerate(selected,1):
        x=(lower.x+upper.x)/2
        width=upper.x-lower.x
        scale=min(width/span.y,.140/span.z)
        cut=eave+(.205 if index==1 else .292)
        original=rafter.data
        backups.append((rafter,original))
        rafter.data=original.copy()
        # Shorten the genuine original prism, preserving its measured slope.
        for v in rafter.data.vertices:
            world=rafter.matrix_world@v.co
            if world.y<cut:
                world.z+=roof.deck_z(world.x,cut)-roof.deck_z(world.x,world.y)
                world.y=cut
                v.co=rafter.matrix_world.inverted()@world
        rafter.data.update()
        attachment=Vector((x,cut,roof.deck_z(x,cut)-.115))+along*.022
        rotation=basis@Matrix.Rotation(math.pi if index==2 else 0,3,"X")
        mesh=src.data.copy()
        mesh.transform(src.matrix_world)
        obj=bpy.data.objects.new("D5_ScannedBrokenRafter",mesh)
        roof.coll.objects.link(obj)
        created.append(obj)
        obj.matrix_world=(Matrix.Translation(attachment)@rotation.to_4x4()
                          @Matrix.Scale(scale,4)@Matrix.Translation(-raw_end))
        obj["d5_id"]=f'{entry["id"]}:broken-rafter:{index}'
        obj["d5_plan_id"]=roof.ident
        obj["d5_scan_source"]="broken_spruce_beam"
        obj["d5_source_scale"]=scale
        obj["d5_source_faces"]=len(mesh.polygons)
        bpy.context.view_layer.update()
        end_lo,end_hi=ortak.scan_bounds([obj])
        overlap=end_hi.y-cut
        if not .001<overlap<.080 or end_lo.y<eave-.04:
            raise RuntimeError(f"Incorrect scanned terminal contact: {overlap:.4f}")
        record={"id":obj["d5_id"],"source":"broken_spruce_beam","scale":scale,
                "source_extent":list(span),"target_width_m":width,"cut_y_m":cut,
                "bounds_m":[list(end_lo),list(end_hi)],"contact_overlap_m":overlap,
                "end_recession_m":end_lo.y-eave}
        records.append(record)
        log(f"RAFTER_SCAN {json.dumps(record)}")
        yield f"Avlu · {index}/{count} gerçek kırık mertek ucu yerleştirildi",None
    discard_source()
    source_alive[0]=False
    scene["d5_scan_rafter_scale"]=json.dumps(records)
    scene["d5_chain_stage"]="roof-rafter-scans"
    (ortak.ROOT/"var/agent/D5-rafter-scan-placement.json").write_text(
        json.dumps(records,indent=2)+"\n",encoding="utf-8")
    log("RAFTER_SCAN_CHECK two real broken ends; uniform cross-section calibrated; "
        "fascia loss and fallen timber still pending")
    yield "Avlu · Gerçek lifli kırık uçlar yerinde",None



def roof_joinery(scene, log):
    """Close hips and ridge and build the actual broken eave boards."""
    roof = Roof(scene, log)
    state = bpy.app.driver_namespace[ortak.JOB]
    previous = scene.get("d5_chain_stage")
    def undo():
        for obj in reversed(roof.created):
            bpy.data.objects.remove(obj, do_unlink=True)
        scene["d5_chain_stage"] = previous
    state["undo"].append(undo)
    x0,y0,x1,y1=roof.x0,roof.y0,roof.x1,roof.y1
    e=roof.e
    width=y1-y0
    half=width/2
    middle=(y0+y1)/2
    west=Vector((x0+half,middle))
    east=Vector((x1-half,middle))
    # The roof's actual measured planes, not the clay silhouette, determine
    # which parts of each hip survive the original measured cut-outs.
    def on_roof(p):
        return any(polygon_contains(poly,p) for polys in roof.facets.values() for poly in polys)
    paths=[(Vector((x0-e,y0-e)),west),(Vector((x0-e,y1+e)),west),
           (west,east),(Vector((x1+e,y0-e)),east),(Vector((x1+e,y1+e)),east)]
    state["view"].focus_detail(((x0+x1)/2,middle,roof.roof["oturma"]+1),
                              (-.55,-1,.72),15)
    yield "Avlu · Mahya ve eğik çatı birleşimleri",None
    caps=0
    for line_index,(start,end) in enumerate(paths):
        delta=end-start
        length=delta.length
        direction=delta.normalized()
        transverse=Vector((direction.y,-direction.x))
        pitch=.305
        for i in range(math.ceil(length/pitch)):
            d=i*pitch
            remain=length-d
            if remain<.095:
                continue
            part_length=min(.42,remain)
            a=start+direction*d
            b=start+direction*(d+part_length)
            c=(a+b)*.5
            # Test the middle and ends against the union of measured facets.
            # Leave the cihannuma/harem opening untouched.
            check=[a+direction*.025,b-direction*.025,c]
            if not all(on_roof(p) for p in check):
                continue
            z0=roof.deck_z(a.x,a.y)+.105
            z1=roof.deck_z(b.x,b.y)+.105
            axis=Vector((b.x-a.x,b.y-a.y,z1-z0)).normalized()
            right=Vector((transverse.x,transverse.y,0))
            normal=right.cross(axis).normalized()
            angle=(.004,-.009,.012,-.004)[(i+line_index)%4]
            rotation=Matrix((right,axis,normal)).transposed()@Matrix.Rotation(angle,3,"Y")
            # A wider, hand-shaped cap sits across the two roof slopes.
            # Neither a flat painted stripe nor a second roof is introduced.
            wide=(.315,.328,.302)[(i+line_index)%3]
            narrow=wide-.045
            slant_length=Vector((b.x-a.x,b.y-a.y,z1-z0)).length
            verts,faces=curved_tile(slant_length,wide,narrow,.014,.085,segments=16)
            origin=Vector((a.x,a.y,z0))
            world=[tuple(origin+rotation@Vector(v)) for v in verts]
            obj=link_part(scene,"D5_RoofHipCap",world,faces,roof.tile)
            roof.put(obj,"hip-cap")
            obj["d5_join_line"]=line_index
            caps+=1
            if caps%12==0:
                yield "Avlu · Kavisli mahya kiremitleri tek tek oturtuluyor",None
    log(f"HIP_CAPS count={caps} lines={len(paths)} cover_width_m=0.302..0.328")
    yield "Avlu · Saçak tahtalarının ölçülü yapımı",None
    entry=roof.entries["K1-4"]
    anchor=ortak.anchor(entry,roof.plan,roof.targets)
    loss=entry["olcu_cm"]["board_loss"]/100
    # The break spans the two weakened rafters. Retain the western nail.
    ends=[o for o in roof.coll.all_objects if str(o.get("d5_id","")).startswith(entry["id"]+":broken-rafter:")]
    if len(ends)!=entry["olcu_cm"]["broken_rafter_count"]:
        raise RuntimeError("Fascia requires measured real broken terminals")
    bounds=[ortak.scan_bounds([obj]) for obj in ends]
    center=sum((lo.x+hi.x)*.5 for lo,hi in bounds)/len(bounds)
    left,right=center-loss*.5,center+loss*.5
    if abs(center-anchor.x)>.5:
        raise RuntimeError("Fascia gap and damage anchor disagree")
    eave=y0-e
    state["view"].focus_detail((center,eave,roof.deck_z(center,eave)-.16),
                              (-.4,-1,-.15),4)
    height=.155
    thick=.024
    def board(a,b,d,up,along,key,broken=False):
        if b-a<.025:
            return
        # Each board is a separate, closed wooden part; small end steps follow
        # the measured supporting rafters. No full-wall weathering pattern.
        corners=[(a,0),(b,0),(b,-height),(a,-height)]
        if broken:
            corners=[(a,0),(b,0),(b-.018,-.037),(b-.004,-.064),
                     (b-.045,-.089),(b-.017,-.125),(b-.032,-height),(a,-height)]
        verts=[]
        for offset in (0,thick):
            for s,h in corners:
                p=along*s+up*(d-offset)
                verts.append((p.x,p.y,roof.deck_z(p.x,p.y)-.015+h))
        n=len(corners)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        obj=link_part(scene,"D5_Fascia",verts,faces,roof.wood)
        roof.put(obj,key)
        return obj
    count=0
    for direction,polys in roof.facets.items():
        up=Vector(direction)
        along=Vector((up.y,-up.x))
        d,_=roof.limits(polys,up)
        intervals=[]
        for poly in polys:
            vals=[p.dot(along) for p in poly if abs(p.dot(up)-d)<.0001]
            if len(vals)>1 and max(vals)-min(vals)>.001:
                intervals.append((min(vals),max(vals)))
        merged=[]
        for lo,hi in sorted(intervals):
            if merged and lo<=merged[-1][1]+.0001:
                merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
            else:
                merged.append((lo,hi))
        for lo,hi in merged:
            segments=[(lo,hi)]
            if direction==(0,1) and lo<=left<right<=hi:
                segments=[(lo,left),(right,hi)]
            for start,end in segments:
                s=start
                index=0
                while s<end-.025:
                    pitch=(1.37,1.69,1.21,1.92)[index%4]
                    b=min(end,s+pitch)
                    if board(s+.002,b-.002,d,up,along,"fascia"):
                        count+=1
                    s=b
                    index+=1
                    if count%8==0:
                        yield "Avlu · Ahşap saçak tahtaları tek tek yerleştiriliyor",None
    # Hand-model the one retained plank from the photographic eave reference.
    # Its break is an individual grain-aligned edge, not a repeated mask.
    retained=board(left,right,eave,Vector((0,1)),Vector((1,0)),"hanging-fascia",broken=True)
    if retained is None:
        raise RuntimeError("Hanging board missing")
    nail=Vector((left+.022,eave-.012,roof.deck_z(left+.022,eave)-.033))
    rotation=Matrix.Translation(nail)@Matrix.Rotation(math.radians(32),4,"Y")@Matrix.Translation(-nail)
    retained.matrix_world=rotation@retained.matrix_world
    retained["d5_damage_id"]=entry["id"]
    retained["d5_hinge_world"]=list(nail)
    retained["d5_loss_m"]=loss
    # One surviving square iron pin, represented with physical thickness.
    radius=.0035
    length=.055
    pin_verts=[(nail.x+radius*math.cos(i*math.tau/8),nail.y+t,
                nail.z+radius*math.sin(i*math.tau/8))
               for t in (-.009,length-.009) for i in range(8)]
    pin_faces=[tuple(reversed(range(8))),tuple(range(8,16))]
    pin_faces.extend((i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8))
    pin=link_part(scene,"D5_FasciaRetainedNail",pin_verts,pin_faces,roof.wood)
    roof.put(pin,"fascia-nail")
    bpy.context.view_layer.update()
    lo,hi=ortak.scan_bounds([retained])
    log(f"FASCIA boards={count} lost_span_m={right-left:.3f} retained_angle_deg=32 "
        f"retained_bounds={tuple(lo)}/{tuple(hi)} nail={tuple(nail)}")
    scene["d5_chain_stage"]="roof-joinery"
    log("PENDING: inspect hip contact and fascia, irregularize tile gaps, settle real clay fragments and fallen wood")
    yield "Avlu · Kırık saçak tahtası tek çivide asılı",None



def adjust_eave(scene, log):
    """Replace only the overly regular south-eave first row; retain all joinery."""
    roof=Roof(scene,log)
    state=bpy.app.driver_namespace[ortak.JOB]
    previous=scene.get("d5_chain_stage")
    backups=[]
    loss_path=ortak.ROOT/"var/agent/D5-roof-loss.json"
    old_loss=loss_path.read_text(encoding="utf-8")
    old_records=json.loads(old_loss)
    def undo():
        for obj in reversed(roof.created):
            bpy.data.objects.remove(obj,do_unlink=True)
        for obj,mesh,count in backups:
            obj.data=mesh
            obj["tile_instances"]=count
        loss_path.write_text(old_loss,encoding="utf-8")
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    eave=roof.y0-roof.e
    polys=roof.facets[(0,1)]
    up=Vector((0,1))
    along=Vector((1,0))
    low,_=roof.limits(polys,up)
    left,right=roof.limits(polys,along)
    rows=roof.tile_row(polys,up,along,low,True,left,right)
    expected=len(rows)-old_records["removed"]
    rows=roof.damage_eave(rows)
    if len(rows)!=expected:
        raise RuntimeError("Updated first row changed retained tile count")
    state["view"].focus_detail((roof.eave_anchor.x,eave+.55,roof.deck_z(roof.eave_anchor.x,eave)),
                              (-.5,-1,.6),7)
    yield "Avlu · Eşit aralıklı hasar kümeleri sökülüyor",None
    removed=0
    total_before=sum(int(o.get("tile_instances",0)) for o in scene.objects)
    for obj in tuple(roof.coll.all_objects):
        if not obj.get("tile_instances",0):
            continue
        attr=obj.data.attributes.get("tile_rotation")
        if attr is None:
            continue
        points=[]
        rotations=[]
        n=0
        for vertex,rot in zip(obj.data.vertices,attr.data):
            x,y,z=vertex.co
            ax,ay,az=rot.vector
            # The south first row is the only row with this orientation and
            # its tile origins at the south eave or immediately outside it.
            if y<=eave+.002 and abs(ax-roof.pitch)<.08 and abs(ay)<.08 and abs(az)<.08:
                n+=1
            else:
                points.append(tuple(vertex.co))
                rotations.append(tuple(rot.vector))
        if not n:
            continue
        backups.append((obj,obj.data,int(obj["tile_instances"])))
        mesh=bpy.data.meshes.new("D5_UpdatedRoofRow")
        mesh.from_pydata(points,[],[])
        new_attr=mesh.attributes.new("tile_rotation","FLOAT_VECTOR","POINT")
        if rotations:
            new_attr.data.foreach_set("vector",[v for row in rotations for v in row])
        mesh.update()
        obj.data=mesh
        obj["tile_instances"]=len(points)
        removed+=n
        yield "Avlu · İlk kiremit sırası tekil parçalar halinde ayrılıyor",None
    if removed!=expected:
        raise RuntimeError(f"Unexpected south row count {removed} != {expected}")
    roof.instance_batch(rows)
    bpy.context.view_layer.update()
    total_after=sum(int(o.get("tile_instances",0)) for o in scene.objects)
    evaluated=sum(1 for instance in bpy.context.evaluated_depsgraph_get().object_instances
                  if instance.is_instance and instance.parent is not None
                  and instance.parent.original.get("tile_instances",0))
    if total_after!=total_before or evaluated!=total_after:
        raise RuntimeError(f"Eave instancing mismatch {total_before}/{total_after}/{evaluated}")
    scene["d5_chain_stage"]="roof-eave-adjusted"
    log(f"EAVE_REBUILT old_retained={removed} new_retained={len(rows)} all_tiles={evaluated}")
    yield "Avlu · Hasar kümeleri düzensiz ve taşıyıcı kırıklarıyla ilişkili",None


def fallen_wood(scene, log):
    """Settle two scan-derived chips under their corresponding rafter losses."""
    roof = Roof(scene, log)
    state = bpy.app.driver_namespace[ortak.JOB]
    previous = scene.get("d5_chain_stage")
    record = roof.entries["K1-4"]
    source_record = json.loads(scene["d5_scan_rafter_scale"])
    sources = [o for o in roof.coll.all_objects
               if o.get("d5_scan_source") == "broken_spruce_beam"
               and str(o.get("d5_id", "")).startswith(record["id"] + ":broken-rafter:")]
    if len(sources) != record["olcu_cm"]["broken_rafter_count"] or scene.rigidbody_world:
        raise RuntimeError("Expected two scanned ends and no other physics world")
    sources.sort(key=lambda o: o["d5_id"])
    by_id = {row["id"]: row for row in source_record}
    fall = ortak.anchor(roof.entries["K1-3"], roof.plan, roof.targets)
    initial_frame = scene.frame_current
    original_active = bpy.context.view_layer.objects.active
    original_selection = list(bpy.context.selected_objects)
    active, passive, info = [], [], []

    def select(obj):
        for item in bpy.context.selected_objects:
            item.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

    def clean_physics():
        for obj in active + passive:
            if obj.rigid_body:
                select(obj)
                bpy.ops.rigidbody.object_remove()
        if scene.rigidbody_world:
            bpy.ops.rigidbody.world_remove()
        scene.frame_set(initial_frame)
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        for obj in original_selection:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = original_active

    def undo():
        clean_physics()
        for obj in active:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        scene["d5_chain_stage"] = previous
    state["undo"].append(undo)

    def ground_at(x, y):
        dg = bpy.context.evaluated_depsgraph_get()
        hit, point, normal, _, obj, _ = scene.ray_cast(
            dg, (x, y, fall.z + .35), (0, 0, -1), distance=.7)
        if not hit or normal.z < .85 or abs(point.z-fall.z) > .12:
            raise RuntimeError(f"No measured courtyard support at {x:.3f},{y:.3f}")
        ident = obj.get("d5_plan_id")
        target = roof.targets.get(ident)
        if target is None or target[0] != "mekanlar" or target[1]["kat"] != "dis":
            raise RuntimeError(f"Fall point is not on a measured exterior floor: {obj.name}")
        return point.z, obj.original, ident

    def route_distance(x, y, room):
        point = Vector((x, y))
        best = float("inf")
        for route in roof.plan["rotalar"]:
            last = None
            for item in route["noktalar"]:
                if item.get("m") != room or "p" not in item:
                    last = None
                    continue
                here = Vector(item["p"][:2])
                best = min(best, (point-here).length)
                if last is not None:
                    delta = here-last
                    t = max(0., min(1., (point-last).dot(delta)/max(delta.length_squared, 1e-10)))
                    best = min(best, (point-last-t*delta).length)
                last = here
        return best

    center = sum((ortak.scan_bounds([o])[0].x+ortak.scan_bounds([o])[1].x)*.5
                 for o in sources)/len(sources)
    state["view"].focus_detail((center, fall.y-.32, fall.z+.15), (-.4,-1,.65), 2.2)
    yield "Avlu · Kırılan merteklerin altındaki gerçek döşeme", None
    scene.frame_set(1)
    for i, source in enumerate(sources):
        loss = by_id[source["d5_id"]]
        length = loss["end_recession_m"]
        if not .005 < length < .20:
            raise RuntimeError(f"Invalid measured timber loss {length}")
        lower, upper = ortak.scan_bounds([source])
        x = (lower.x+upper.x)/2 + (-.07 if i == 0 else .10)
        y = fall.y - (.22 if i == 0 else .41)
        base, floor, room = ground_at(x, y)
        if route_distance(x, y, room) < 1.25:
            raise RuntimeError("Fallen timber would obstruct the route")
        raw = source.data
        lo = Vector(tuple(min(v.co[j] for v in raw.vertices) for j in range(3)))
        hi = Vector(tuple(max(v.co[j] for v in raw.vertices) for j in range(3)))
        scale = length/max(hi-lo)
        mesh = raw.copy()
        mesh.transform(Matrix.Scale(scale,4) @ Matrix.Translation(-(lo+hi)/2))
        chip = bpy.data.objects.new("D5_FallenScannedTimber", mesh)
        roof.coll.objects.link(chip)
        active.append(chip)
        chip.rotation_euler = (.19 if i == 0 else -.33, .27, .64 if i == 0 else -1.13)
        chip.location = (x, y, base + .12 + length/2)
        chip["d5_id"] = f'{record["id"]}:fallen-chip:{i+1}'
        chip["d5_damage_id"] = record["id"]
        chip["d5_scan_source"] = "broken_spruce_beam"
        chip["d5_source_scale"] = scale
        chip["d5_loss_origin"] = source["d5_id"]
        if floor not in passive:
            passive.append(floor)
        dims = (hi-lo)*scale
        mass = max(.0001, dims.x*dims.y*dims.z*450*.55)
        info.append({"id":chip["d5_id"], "source_end":source["d5_id"],
                     "source_scale":scale, "chip_max_span_m":length,
                     "estimated_mass_kg":mass, "floor_z_m":base, "room":room})
        yield f"Avlu · {i+1}/{len(sources)} taranmış ahşap kırıntısı düşmeye hazır", None
    for obj in passive + active:
        select(obj)
        bpy.ops.rigidbody.object_add(type="PASSIVE" if obj in passive else "ACTIVE")
        rb = obj.rigid_body
        rb.collision_shape = "MESH" if obj in passive else "CONVEX_HULL"
        rb.use_margin = True
        rb.collision_margin = .0005
        rb.friction = .88
        rb.restitution = .03
        if obj in active:
            rb.mass = info[active.index(obj)]["estimated_mass_kg"]
            rb.linear_damping = .55
            rb.angular_damping = .75
    world = scene.rigidbody_world
    world.point_cache.frame_start = 1
    world.point_cache.frame_end = 60
    world.substeps_per_frame = 24
    world.solver_iterations = 40
    last = {}
    for frame in range(1, 61):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if frame == 55:
            dg = bpy.context.evaluated_depsgraph_get()
            last = {o.name:o.evaluated_get(dg).matrix_world.copy() for o in active}
        if frame % 5 == 0:
            yield f"Avlu · Yerçekimiyle zemin teması {frame}/60", None
    dg = bpy.context.evaluated_depsgraph_get()
    final = {o.name:o.evaluated_get(dg).matrix_world.copy() for o in active}
    for obj, row in zip(active, info):
        matrix = final[obj.name]
        base = row["floor_z_m"]
        min_z = min((matrix@v.co).z for v in obj.data.vertices)
        drift = (matrix.translation-last[obj.name].translation).length
        clearance = route_distance(matrix.translation.x, matrix.translation.y, row["room"])
        if not -.003 <= min_z-base <= .008 or drift > .002 or clearance < 1.25:
            raise RuntimeError(f"Unsettled chip: contact={min_z-base:.5f}, drift={drift:.5f}, clearance={clearance:.3f}")
        row.update(contact_m=min_z-base, last_five_frames_drift_m=drift,
                   route_clearance_m=clearance, position_m=list(matrix.translation))
    clean_physics()
    for obj, row in zip(active, info):
        obj.matrix_world = final[obj.name]
        obj["d5_settled_frame"] = 60
        log("FALLEN_TIMBER " + json.dumps(row))
    (ortak.ROOT/"var/agent/D5-fallen-timber.json").write_text(
        json.dumps(info, indent=2)+"\n", encoding="utf-8")
    scene["d5_chain_stage"] = "roof-fallen-wood"
    log("FALLEN_TIMBER_CHECK 2 scanned chips settled over 60 frames; no lost material deleted; clay fragments pending")
    yield "Avlu · Ahşap kırıntıları zemine oturdu; simülasyon sabitlendi", None


def cih_glazing(scene, log):
    """Shared measured glazing for K1-5, K6-3 and K6-8."""
    state = bpy.app.driver_namespace[ortak.JOB]
    plan = ortak.read_plan()
    entry = next(e for e in ortak.ledger()["1"] if e["id"] == "K1-5")
    wall_id = entry["yer"]["plan_id"]
    targets = ortak.plan_targets(plan)
    wall = targets[wall_id][1]
    windows = sorted((o for o in plan["acikliklar"] if o["duvar"] == wall_id
                      and o["tur"] == "pencere"), key=lambda o:o["merkez"])
    if len(windows) != 7 or entry["olcu_cm"]["intact_center_count"] != 3:
        raise RuntimeError("Unexpected measured window layout")
    a,b = Vector(wall["a"]),Vector(wall["b"])
    u = (b-a).normalized()
    n = Vector((-u.y,u.x))
    room = targets[next(i for i in windows[0]["mekanlar"] if i is not None)][1]
    center = sum((Vector(p) for p in room["cokgen"]),Vector((0,0)))/len(room["cokgen"])
    side = 1 if (center-a).dot(n)>0 else -1
    collections = [ortak.frame_collection(scene,f) for f in (FRAME,ortak.FRAMES[5])]
    wood = bpy.data.materials["D5_Clay_ahsap"]
    iron = bpy.data.materials["D5_Clay_iron"]
    glass = bpy.data.materials.get("D5_Cih_ThinGlass")
    new_glass = glass is None
    if new_glass:
        glass = bpy.data.materials.new("D5_Cih_ThinGlass")
        glass.use_nodes = True
        glass.diffuse_color = (.58,.61,.60,.2)
        nodes = glass.node_tree.nodes
        nodes.clear()
        shader = nodes.new("ShaderNodeBsdfGlass")
        shader.inputs["Color"].default_value = (.94,.96,.94,1)
        shader.inputs["Roughness"].default_value = .08
        shader.inputs["IOR"].default_value = 1.50
        output = nodes.new("ShaderNodeOutputMaterial")
        glass.node_tree.links.new(shader.outputs["BSDF"],output.inputs["Surface"])
    previous = scene.get("d5_chain_stage")
    created,hidden,losses = [],[],[]
    def undo():
        for obj in reversed(created):
            mesh = obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        for obj,h,r in hidden:
            obj.hide_set(h)
            obj.hide_render=r
        if new_glass and glass.users==0:
            bpy.data.materials.remove(glass)
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    def part(o,label,poly,d0,d1,mat=wood):
        poly=list(dict.fromkeys(poly))
        area=sum(x*z2-x2*z for (x,z),(x2,z2) in zip(poly,poly[1:]+poly[:1]))
        if abs(area)<1e-8:
            raise RuntimeError("Degenerate outline "+label)
        if area<0:
            poly.reverse()
        c=a+u*o["merkez"]
        verts=[(*(c+u*s+n*d),z) for d in sorted((d0,d1)) for s,z in poly]
        k=len(poly)
        faces=[tuple(range(k)),tuple(reversed(range(k,2*k)))]
        faces += [(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)]
        obj=link_part(scene,"D5_Cih_"+label,verts,faces,mat)
        created.append(obj)
        for coll in collections:
            coll.objects.link(obj)
        obj["d5_id"]=f'{entry["id"]}:{o["id"]}:{label}'
        obj["d5_plan_id"]=o["id"]
        obj["d5_damage_id"]=entry["id"]
        if mat==glass:
            obj.display_type="WIRE"
        return obj
    def rect(l,r,b,t):
        return [(l,b),(r,b),(r,t),(l,t)]
    # Individual jagged fracture outlines, each drawn from one edge to the
    # opposite edge. Their complementary outlines are saved for settlement.
    traces=[
        [(.12,0),(.19,.24),(.08,.43),(.41,.68),(.29,1)],
        [(.72,0),(.54,.22),(.82,.46),(.62,.71),(.92,1)],
        [(.10,0),(.32,.29),(.17,.48),(.47,.81),(.36,1)],
        [(.83,0),(.65,.24),(.71,.43),(.43,.67),(.77,1)],
        [(.24,0),(.12,.31),(.48,.54),(.19,.78),(.09,1)],
        [(.92,0),(.58,.16),(.73,.39),(.51,.65),(.69,1)],
        [(.15,0),(.37,.24),(.29,.55),(.49,.74),(.20,1)],
        [(.78,0),(.91,.28),(.56,.48),(.73,.69),(.86,1)],
        [(.28,0),(.10,.18),(.33,.37),(.22,.62),(.43,1)],
        [(.65,0),(.82,.23),(.54,.51),(.76,.84),(.93,1)],
        [(.08,0),(.27,.37),(.13,.54),(.38,.83),(.17,1)],
    ]
    damage={0:{0,2,3,5},1:{0,1,4,5},6:{1,3,5}}
    intact=broken=absent=0
    c=(a+b)*.5
    state["view"].focus_detail((c.x,c.y,windows[0]["esik"]+.48),
                               (n.x*side+.13*u.x,n.y*side+.13*u.y,.12),6.8)
    yield "Cihannüma · Aynı yedi pencere iki sahne için hazırlanıyor",None
    for idx,o in enumerate(windows):
        old=[obj for obj in scene.objects if obj.get("d5_plan_id")==o["id"]
             and any(t in obj.get("d5_source_name","") for t in
                     ("_upper_rail","_mullion_lower","_mullion_upper"))]
        if len(old)!=5:
            raise RuntimeError(f"Expected five original sash bars: {o['id']} / {len(old)}")
        for obj in old:
            hidden.append((obj,obj.hide_get(),obj.hide_render))
            obj.hide_set(True)
            obj.hide_render=True
        w,bottom,top=o["genislik"],o["esik"],o["esik"]+o["yukseklik"]
        l,r=-w/2+.078,w/2-.078
        z0,z1=bottom+.078,top-.078
        # Fixed casing remains at the measured aperture; add a stepped bead.
        for j,x in enumerate((-w/2+.014,w/2-.026)):
            part(o,f"casing-{j}",rect(x,x+.012,bottom+.012,top-.012),-.064,.064)
        if idx==5:
            absent+=6
            losses.append({"opening":o["id"],"sash":"absent","missing_panes":6})
            yield "Cihannüma · Doğudan ikinci kanat yok, kasa yerinde",None
            continue
        stile=.028
        for j,(x,y) in enumerate(((l,l+stile),(r-stile,r))):
            part(o,f"stile-{j}",rect(x,y,z0,z1),-.024,.024)
        for j,(x,y) in enumerate(((z0,z0+.029),(z1-.029,z1))):
            part(o,f"rail-{j}",rect(l+stile,r-stile,x,y),-.024,.024)
        left,right,low,high=l+stile,r-stile,z0+.029,z1-.029
        zrail=low+(high-low)*.64
        part(o,"cross-rail",rect(left,right,zrail-.012,zrail+.012),-.020,.020)
        xs=[left,left+(right-left)/3,left+2*(right-left)/3,right]
        for j,x in enumerate(xs[1:-1]):
            part(o,f"mullion-lower-{j}",rect(x-.009,x+.009,low,zrail-.012),-.02,.02)
            part(o,f"mullion-upper-{j}",rect(x-.009,x+.009,zrail+.012,high),-.02,.02)
        for row,(zl,zh) in enumerate(((low,zrail-.012),(zrail+.012,high))):
            for col in range(3):
                pl=xs[col]+(.009 if col else 0)+.0005
                pr=xs[col+1]-(.009 if col<2 else 0)-.0005
                ql,qh=zl+.0005,zh-.0005
                pane=row*3+col
                if pane in damage.get(idx,set()):
                    t=[(pl+(pr-pl)*x,ql+(qh-ql)*y) for x,y in traces[broken]]
                    pleft=[(pl,ql),*t,(pl,qh)]
                    pright=[t[0],(pr,ql),(pr,qh),*reversed(t[1:])]
                    keep,lost=(pleft,pright) if broken%2==0 else (pright,pleft)
                    part(o,f"glass-broken-{pane}",keep,-.00125,.00125,glass)
                    losses.append({"opening":o["id"],"pane":pane,"lost_polygon_local_m":lost,
                                   "thickness_m":.0025})
                    broken+=1
                else:
                    part(o,f"glass-intact-{pane}",rect(pl,pr,ql,qh),-.00125,.00125,glass)
                    intact+=1
                for j,x in enumerate((pl,pr)):
                    part(o,f"bead-{pane}-{j}",rect(x-.0025,x+.0025,ql,qh),
                         side*.002-.003,side*.002+.003)
        # Unequal individual repair boards at the inner face, on solid jambs.
        d=side*.059
        if idx==0:
            cuts=(-w/2+.035,-.075,.088,w/2-.035)
            for j,(x,y) in enumerate(zip(cuts,cuts[1:])):
                part(o,f"repair-vertical-{j}",
                     [(x+.002,bottom+.032+.008*j),(y-.002,bottom+.041-.005*j),
                      (y-.004,top-.041-.009*j),(x+.005,top-.026+.004*j)],d,d+side*.024)
            for j,z in enumerate((bottom+.11,top-.12)):
                part(o,f"batten-{j}",rect(-w/2+.012,w/2-.012,z,z+.047),
                     d+side*.024,d+side*.046)
                for k,x in enumerate((-w/2+.035,w/2-.035)):
                    part(o,f"nail-{j}-{k}",rect(x-.004,x+.004,z+.019,z+.027),
                         d+side*.045,d+side*.050,iron)
        elif idx==6:
            levels=(bottom+.034,bottom+.228,bottom+.452,bottom+.685,top-.034)
            for j,(x,y) in enumerate(zip(levels,levels[1:])):
                slope=(.014,-.011,.019,-.007)[j]
                part(o,f"repair-horizontal-{j}",
                     [(-w/2+.023,x+.003),(w/2-.021,x+slope+.003),
                      (w/2-.026,y+slope-.003),(-w/2+.030,y-.003)],d,d+side*.024)
                for k,xx in enumerate((-w/2+.045,w/2-.045)):
                    zz=(x+y)/2+(slope if k else 0)
                    part(o,f"nail-{j}-{k}",rect(xx-.004,xx+.004,zz-.004,zz+.004),
                         d+side*.023,d+side*.029,iron)
        yield f"Cihannüma · {idx+1}/7 ahşap doğrama ve cam hazır",None
    if (intact,broken,absent)!=(25,11,6):
        raise RuntimeError(f"Glazing count mismatch: {intact}/{broken}/{absent}")
    scene["d5_chain_stage"]="cih-glazing"
    scene["d5_ci_glass_counts"]=[intact,broken,absent]
    (ortak.ROOT/"var/agent/D5-cih-glass-loss.json").write_text(
        json.dumps(losses,indent=2)+"\n",encoding="utf-8")
    log(f"CIH_GLAZING openings=7 objects={len(created)} intact={intact} broken={broken} "
        f"absent={absent} broken_installed_percent={100*broken/(broken+intact):.4f}")
    log("PENDING K6-4 sill and frame deformation; K6-5 settle complementary glass fragments")
    yield "Cihannüma · İki uç tahtalı, bir kanat eksik, üç orta pencere sağlam",None


def cih_sills(scene, log):
    """K6-4: opposite frame tilts and two sagging, supported timber sills."""
    state = bpy.app.driver_namespace[ortak.JOB]
    plan = ortak.read_plan()
    targets = ortak.plan_targets(plan)
    entry = next(e for e in ortak.ledger()["6"] if e["id"] == "K6-4")
    measures = entry["olcu_cm"]
    wall = targets[entry["yer"]["plan_id"]][1]
    windows = sorted((o for o in plan["acikliklar"] if o["duvar"] == wall["id"]
                      and o["tur"] == "pencere"), key=lambda o:o["merkez"])
    if len(windows) != 7 or measures["dropped_count"] != 2:
        raise RuntimeError("Unexpected measured sill layout")
    a,b = Vector(wall["a"]),Vector(wall["b"])
    u=(b-a).normalized()
    n=Vector((-u.y,u.x))
    room=targets[next(i for i in windows[0]["mekanlar"] if i is not None)][1]
    middle=sum((Vector(p) for p in room["cokgen"]),Vector((0,0)))/len(room["cokgen"])
    side=1 if (middle-a).dot(n)>0 else -1
    U,N,Z=Vector((*u,0)),Vector((*n,0)),Vector((0,0,1))
    half=wall["kalinlik"]/2
    drop=measures["sill_drop"]/100
    collections=[ortak.frame_collection(scene,f) for f in (FRAME,ortak.FRAMES[5])]
    wood=bpy.data.materials["D5_Clay_ahsap"]
    scans=sorted((o for o in scene.objects if o.get("d5_scan_source")=="broken_spruce_beam"
                  and str(o.get("d5_id","")).startswith("K1-4:broken-rafter:")),
                 key=lambda o:o["d5_id"])
    if len(scans)!=2:
        raise RuntimeError("Missing indexed split wood scan")
    previous=scene.get("d5_chain_stage")
    created,changed,hidden,records=[],[],[],[]
    def undo():
        for obj in reversed(created):
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)
        for obj,matrix in changed:
            obj.matrix_world=matrix
        for obj,was_hidden,was_render_hidden in hidden:
            obj.hide_set(was_hidden)
            obj.hide_render=was_render_hidden
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    def tag(obj,o,label):
        created.append(obj)
        for coll in collections:
            coll.objects.link(obj)
        obj["d5_id"]=f'{entry["id"]}:{o["id"]}:{label}'
        obj["d5_plan_id"]=o["id"]
        obj["d5_damage_id"]=entry["id"]
        return obj
    def section_mesh(o,label,stations,full):
        c=a+u*o["merkez"]
        base=o["esik"]
        verts=[]
        for s,projection,fall in stations:
            if full:
                # Continuous supported core and cantilevered sill nose.
                profile=[(-half,0),(half,0),(half,.037),
                         (half+projection,.037-fall),(half+projection,.075-fall),
                         (half,.075),(-half,.075)]
            else:
                # Retained nose in a shallow timber rebate at the wall face.
                profile=[(half-.005,.037),(half,.037),
                         (half+projection,.037-fall),(half+projection,.075-fall),
                         (half,.075),(half-.005,.075)]
            for d,h in profile:
                xy=c+u*s+n*(side*d)
                verts.append((xy.x,xy.y,base+h))
        m=len(profile)
        faces=[tuple(reversed(range(m))),tuple(range((len(stations)-1)*m,len(stations)*m))]
        for i in range(len(stations)-1):
            k=i*m
            faces.extend((k+j,k+(j+1)%m,k+m+(j+1)%m,k+m+j) for j in range(m))
        if side<0:
            faces=[tuple(reversed(f)) for f in faces]
        return tag(link_part(scene,"D5_Cih_"+label,verts,faces,wood),o,label)
    for index,idx in enumerate((1,5)):
        o=windows[idx]
        c=a+u*o["merkez"]
        base=o["esik"]
        direction=(N*side+U*(.24 if index==0 else -.24)+Z*.10)
        state["view"].focus_detail((c.x,c.y,base+.22),direction,1.65)
        yield f"Cihannüma · {index+1}/2 denizlik ve kasanın yakın görünümü",None
        members=[obj for obj in scene.objects if obj.get("d5_plan_id")==o["id"]
                 and obj.type=="MESH" and not obj.hide_render]
        sills=[obj for obj in members if obj.get("d5_source_name")==o["id"]+"_sill"]
        if len(sills)!=1:
            raise RuntimeError("Expected one measured bearing sill")
        sill=sills[0]
        angle=(measures["frame_angle_min_deg"]+.65 if index==0
               else -measures["frame_angle_max_deg"])*side
        pivot=Vector((c.x,c.y,base+.075))
        rot=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(angle),4,U)@Matrix.Translation(-pivot)
        for obj in members:
            if obj==sill:
                continue
            changed.append((obj,obj.matrix_world.copy()))
            obj.matrix_world=rot@obj.matrix_world
        bpy.context.view_layer.update()
        max_depth=(o["yukseklik"]-.075)*abs(math.sin(math.radians(angle)))
        if max_depth>.035:
            raise RuntimeError("Excessive movement at the casing head")
        record={"opening":o["id"],"frame_tilt_deg":angle,"head_shift_m":max_depth,
                "frame_pivot_m":list(pivot),"frame_transform":[list(row) for row in rot],
                "sill_nose_drop_m":drop,"members":len(members)-1}
        log(f"CIH_FRAME {o['id']} tilt={angle:.2f} head_shift_m={max_depth:.5f}")
        yield f"Cihannüma · Kasa {abs(angle):.2f} derece eğildi",None
        clear=o["genislik"]/2-.075
        if index==0:
            hidden.append((sill,sill.hide_get(),sill.hide_render))
            sill.hide_set(True)
            sill.hide_render=True
            section_mesh(o,"sagging-sill",
                         [(-clear,.089,drop*.24),(-clear*.37,.084,drop*.51),
                          (clear*.38,.092,drop*.83),(clear,.086,drop)],True)
            record["sill_kind"]="continuous bearing with bowed inner nose"
        else:
            # The core remains supported. The broken projection is a real
            # uniformly scaled split timber scan joined to the retained nose.
            joint=clear*.28
            section_mesh(o,"retained-sill-nose",
                         [(joint,.082,drop),(clear*.66,.084,drop*.81),
                          (clear,.079,drop*.54)],False)
            raw=scans[0].data
            lo=Vector(tuple(min(v.co[j] for v in raw.vertices) for j in range(3)))
            hi=Vector(tuple(max(v.co[j] for v in raw.vertices) for j in range(3)))
            span=hi-lo
            scale=min(.060/span.z,.084/span.y)
            raw_anchor=Vector((hi.x,lo.y if side>0 else hi.y,hi.z))
            world_anchor=Vector((c.x,c.y,base+.075-drop))+U*(joint+.004)+N*(side*(half-.003))
            basis=Matrix((U,N,Z)).transposed().to_4x4()
            mesh=raw.copy()
            obj=tag(bpy.data.objects.new("D5_Cih_ScannedSillEnd",mesh),o,"scanned-sill-end")
            scene.collection.objects.link(obj)
            obj.matrix_world=Matrix.Translation(world_anchor)@basis@Matrix.Scale(scale,4)@Matrix.Translation(-raw_anchor)
            obj["d5_scan_source"]="broken_spruce_beam"
            obj["d5_source_scale"]=scale
            bpy.context.view_layer.update()
            points=[obj.matrix_world@v.co for v in obj.data.vertices]
            local=[((p-Vector((*c,0))).dot(U),(p-Vector((*c,0))).dot(N)*side,p.z)
                   for p in points]
            lo_s=min(p[0] for p in local)
            hi_s=max(p[0] for p in local)
            lo_d=min(p[1] for p in local)
            top=max(p[2] for p in local)
            if abs(hi_s-joint-.004)>.001 or abs(lo_d-half+.003)>.001 or abs(top-(base+.075-drop))>.001:
                raise RuntimeError("Incorrect real scanned sill joint placement")
            record.update(sill_kind="retained bearing, broken inner projection",
                          scan_source="broken_spruce_beam",source_scale=scale,
                          scan_extent_m=list(span*scale),joint_envelope_overlap_m=hi_s-joint,
                          missing_projection_span_m=lo_s+clear)
        records.append(record)
        log("CIH_SILL "+json.dumps(record))
        yield f"Cihannüma · {index+1}/2 denizlik, düşen uç {drop*100:.0f} cm",None
    scene["d5_chain_stage"]="cih-sills"
    scene["d5_ci_sill_warp"]=json.dumps(records)
    (ortak.ROOT/"var/agent/D5-cih-sills.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
    log("CIH_SILLS two supported sills, one real split nose; lost sill matter and glass settlement pending")
    yield "Cihannüma · İki çürümüş denizlik ve eğik kasalar yerinde",None


def cih_sill_refine(scene, log):
    """Replace the rectangular G6 nose and its small attached scan by one scan."""
    state=bpy.app.driver_namespace[ortak.JOB]
    plan=ortak.read_plan()
    targets=ortak.plan_targets(plan)
    entry=next(e for e in ortak.ledger()["6"] if e["id"]=="K6-4")
    wall=targets[entry["yer"]["plan_id"]][1]
    rows=json.loads(scene["d5_ci_sill_warp"])
    opening=targets[rows[1]["opening"]][1]
    ident=opening["id"]
    core=next(o for o in scene.objects if o.get("d5_id")==ident+"_sill")
    block=next(o for o in scene.objects if o.get("d5_id")==f"K6-4:{ident}:retained-sill-nose")
    scan=next(o for o in scene.objects if o.get("d5_id")==f"K6-4:{ident}:scanned-sill-end")
    a,b=Vector(wall["a"]),Vector(wall["b"])
    u=(b-a).normalized()
    n=Vector((-u.y,u.x))
    c=a+u*opening["merkez"]
    room=targets[next(i for i in opening["mekanlar"] if i is not None)][1]
    mid=sum((Vector(p) for p in room["cokgen"]),Vector((0,0)))/len(room["cokgen"])
    if (mid-a).dot(n)<0:
        n=-n
    U,N=Vector((*u,0)),Vector((*n,0))
    origin=Vector((*c,0))
    points=[scan.matrix_world@v.co for v in scan.data.vertices]
    local=[Vector(((p-origin).dot(U),(p-origin).dot(N),p.z)) for p in points]
    lo=Vector(tuple(min(v[j] for v in local) for j in range(3)))
    hi=Vector(tuple(max(v[j] for v in local) for j in range(3)))
    _,block_hi=ortak.scan_bounds([block])
    end=max((block.matrix_world@v.co-origin).dot(U) for v in block.data.vertices)
    half=wall["kalinlik"]/2
    z=opening["esik"]
    drop=entry["olcu_cm"]["sill_drop"]/100
    projection=max((block.matrix_world@v.co-origin).dot(N) for v in block.data.vertices)-half
    # Fit the source along the full retained nose. Its broken grain edge and
    # UVs are untouched; taper downward away from the continuous bearing core.
    target_length=end-lo.x
    depth=projection+.012
    height=.045
    newmesh=scan.data.copy()
    for vert,p in zip(newmesh.vertices,local):
        q=Vector(tuple((p[j]-lo[j])/(hi[j]-lo[j]) for j in range(3)))
        d=half-.012+q.y*depth
        s=lo.x+target_length*q.x
        fall=drop*max(0.,(d-half)/projection)
        vert.co=origin+U*s+N*d+Vector((0,0,z+.075-height*(1-q.z)-fall))
    newmesh.update()
    newobj=bpy.data.objects.new("D5_Cih_ContinuousScannedSillNose",newmesh)
    scene.collection.objects.link(newobj)
    for f in (FRAME,ortak.FRAMES[5]):
        ortak.frame_collection(scene,f).objects.link(newobj)
    created_mats=[]
    old_state=[(o,o.hide_get(),o.hide_render) for o in (block,scan)]
    previous=scene.get("d5_chain_stage")
    def undo():
        bpy.data.objects.remove(newobj,do_unlink=True)
        if newmesh.users==0:
            bpy.data.meshes.remove(newmesh)
        for mat in created_mats:
            if mat.users==0:
                bpy.data.materials.remove(mat)
        for obj,h,r in old_state:
            obj.hide_set(h)
            obj.hide_render=r
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    newobj["d5_id"]=f"K6-4:{ident}:continuous-scanned-nose"
    newobj["d5_plan_id"]=ident
    newobj["d5_damage_id"]=entry["id"]
    newobj["d5_scan_source"]="broken_spruce_beam"
    fit=[target_length/(hi.x-lo.x),depth/(hi.y-lo.y),height/(hi.z-lo.z)]
    newobj["d5_scan_fit_relative"]=fit
    wood=bpy.data.materials["D5_Clay_ahsap"]
    # Match diagnostic grey only; preserve the actual scan shader and UVs.
    for j,mat in enumerate(list(newmesh.materials)):
        if mat is not None:
            clone=mat.copy()
            clone.name="D5_Cih_SillScan_"+str(j)
            clone.diffuse_color=wood.diffuse_color
            clone.use_fake_user=True
            created_mats.append(clone)
            newmesh.materials[j]=clone
    bpy.context.view_layer.update()
    support=sum(1 for v in newmesh.vertices if
                (v.co-origin).dot(N)<half-.001 and
                z+.001<v.co.z<z+.074 and
                abs((v.co-origin).dot(U))<opening["genislik"]/2-.075)
    if support<20:
        raise RuntimeError(f"Insufficient scan embedded in bearing core: {support}")
    state["view"].focus_detail((c.x,c.y+n.y*.06,z+.05),N+U*.28+Vector((0,0,.36)),.85)
    yield "Cihannüma · Gerçek lifli denizlik birleşimi yakından",None
    for obj,h,r in old_state:
        obj.hide_set(True)
        obj.hide_render=True
    record={"opening":ident,"fit_relative_to_old_scan":fit,"retained_span_m":target_length,
            "projection_m":projection,"drop_m":drop,"embedded_vertices":support,
            "scan_vertices":len(newmesh.vertices),"continuous_bearing":core.name}
    scene["d5_chain_stage"]="cih-sill-refined"
    scene["d5_ci_sill_refinement"]=json.dumps(record)
    (ortak.ROOT/"var/agent/D5-cih-sill-refine.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    log("CIH_SILL_REFINEMENT "+json.dumps(record))
    yield "Cihannüma · Yapıştırma görünümü kaldırıldı, kırık lifler tek parça",None


def cih_glass_debris(scene, log):
    """Settle every complementary broken-pane polygon as thin glass shards."""
    import random
    from mathutils.bvhtree import BVHTree
    state=bpy.app.driver_namespace[ortak.JOB]
    plan=ortak.read_plan()
    targets=ortak.plan_targets(plan)
    entry=next(e for e in ortak.ledger()["6"] if e["id"]=="K6-5")
    wall=targets[entry["yer"]["plan_id"]][1]
    rows=json.loads((ortak.ROOT/"var/agent/D5-cih-glass-loss.json").read_text(encoding="utf-8"))
    losses=[row for row in rows if "lost_polygon_local_m" in row]
    if len(losses)!=11 or scene.rigidbody_world:
        raise RuntimeError("Expected eleven lost glass polygons and no active physics world")
    a,b=Vector(wall["a"]),Vector(wall["b"])
    u=(b-a).normalized()
    n=Vector((-u.y,u.x))
    first=targets[losses[0]["opening"]][1]
    room=targets[next(i for i in first["mekanlar"] if i is not None)][1]
    middle=sum((Vector(p) for p in room["cokgen"]),Vector((0,0)))/len(room["cokgen"])
    if (middle-a).dot(n)<0:
        n=-n
    U,N,Z=Vector((*u,0)),Vector((*n,0)),Vector((0,0,1))
    room_id=room["id"]
    floor_z=room["doseme"]
    sill_opening=json.loads(scene["d5_ci_sill_warp"])[0]["opening"]
    sill=next(o for o in scene.objects if o.get("d5_id")==f"K6-4:{sill_opening}:sagging-sill")
    floors=[o for o in scene.objects if o.get("d5_plan_id")==room_id
            and o.get("d5_source_name","").startswith("Floor_") and not o.hide_render]
    if not floors:
        raise RuntimeError("Actual room floor missing")
    passive=floors+[sill]
    trees={}
    for obj in passive:
        trees[obj.name]=BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                           [list(p.vertices) for p in obj.data.polygons])
    def support(x,y,above):
        hits=[(tree.ray_cast(Vector((x,y,above)),-Z,3.0)[0],name) for name,tree in trees.items()]
        good=[(p.z,name) for p,name in hits if p is not None]
        return max(good) if good else (None,None)
    def area(tri):
        return abs((tri[1]-tri[0]).cross(tri[2]-tri[0]).z)/2
    def span(tri):
        return max((tri[i]-tri[(i+1)%3]).length for i in range(3))
    originals=[]
    expected=0.
    for row in losses:
        poly=[Vector((x,z,0)) for x,z in row["lost_polygon_local_m"]]
        expected+=abs(sum(p.x*q.y-q.x*p.y for p,q in zip(poly,poly[1:]+poly[:1])))/2
        scratch=bpy.data.meshes.new("D5_glass_tessellation")
        scratch.from_pydata(poly,[],[tuple(range(len(poly)))])
        scratch.calc_loop_triangles()
        for triangle in scratch.loop_triangles:
            tri=tuple(poly[j].copy() for j in triangle.vertices)
            if area(tri)>1e-10:
                originals.append((row,tri))
        bpy.data.meshes.remove(scratch)
    # Recursively divide long edges, retaining every triangular area.
    def divide(limit):
        pending=list(originals)
        out=[]
        while pending:
            row,tri=pending.pop()
            edges=[(tri[j]-tri[(j+1)%3]).length for j in range(3)]
            j=max(range(3),key=lambda k:edges[k])
            if edges[j]<=limit:
                out.append((row,tri))
                continue
            p,q,t=tri[j],tri[(j+1)%3],tri[(j+2)%3]
            cut=p.lerp(q,.43 if len(pending)%2 else .57)
            pending.extend([(row,(p,cut,t)),(row,(cut,q,t))])
        return out
    limit=.12
    shards=divide(limit)
    while len(shards)>138 and limit<.22:
        limit+=.01
        shards=divide(limit)
    if len(shards)>138:
        raise RuntimeError("Glass fragment budget exceeded")
    # Reserve three small pieces from the actual G2 fractures for the sill.
    # Split only as needed; no material is discarded.
    while sum(row["opening"]==sill_opening and span(t)<.075 for row,t in shards)<3:
        choices=[(span(t),i) for i,(row,t) in enumerate(shards) if row["opening"]==sill_opening and span(t)>=.075]
        if not choices or len(shards)>=145:
            raise RuntimeError("Unable to allocate small sill fragments")
        _,i=min(choices)
        row,t=shards.pop(i)
        j=max(range(3),key=lambda k:(t[k]-t[(k+1)%3]).length)
        p,q,v=t[j],t[(j+1)%3],t[(j+2)%3]
        m=(p+q)/2
        shards.extend([(row,(p,m,v)),(row,(m,q,v))])
    # Place the biggest footprints first; retain original pane provenance.
    shards.sort(key=lambda item:span(item[1]),reverse=True)
    sill_indices=set(sorted((i for i,(row,t) in enumerate(shards)
                            if row["opening"]==sill_opening and span(t)<.075),
                           key=lambda i:area(shards[i][1]),reverse=True)[:3])
    actual=sum(area(t) for row,t in shards)
    if abs(actual-expected)>1e-5 or len(shards)>150:
        raise RuntimeError(f"Lost glass area mismatch {actual} vs {expected}")
    log(f"GLASS_PARTITION polygons={len(losses)} shards={len(shards)} area_m2={actual:.7f} limit_m={limit:.2f}")
    glass=bpy.data.materials["D5_Cih_ThinGlass"]
    coll=ortak.frame_collection(scene,ortak.FRAMES[5])
    rng=random.Random(6425)
    active=[]
    info=[]
    previous=scene.get("d5_chain_stage")
    frame_before=scene.frame_current
    selected=list(bpy.context.selected_objects)
    old_active=bpy.context.view_layer.objects.active
    def select(obj):
        for item in bpy.context.selected_objects:
            item.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
    def clean_physics():
        for obj in active+passive:
            if obj.rigid_body:
                select(obj)
                bpy.ops.rigidbody.object_remove()
        if scene.rigidbody_world:
            bpy.ops.rigidbody.world_remove()
        scene.frame_set(frame_before)
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        for obj in selected:
            obj.select_set(True)
        bpy.context.view_layer.objects.active=old_active
    def undo():
        clean_physics()
        for obj in reversed(active):
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    scene.frame_set(1)
    placed=[]
    def separates(left,right,margin):
        """Actual projected triangle footprints, with clearance."""
        for poly in (left,right):
            for j in range(3):
                edge=poly[(j+1)%3]-poly[j]
                if edge.length<1e-8:
                    continue
                axis=Vector((-edge.y,edge.x)).normalized()
                l=[v.dot(axis) for v in left]
                r=[v.dot(axis) for v in right]
                if max(l)+margin<min(r) or max(r)+margin<min(l):
                    return True
        return False
    room_s=[(Vector(p)-a).dot(u) for p in room["cokgen"]]
    room_d=[(Vector(p)-a).dot(n) for p in room["cokgen"]]
    floor_names={obj.name for obj in floors}
    slots=iter((-.13,-.01,.12))
    c=a+u*targets[sill_opening][1]["merkez"]
    state["view"].focus_detail((c.x,c.y+.35,floor_z+.28),N+U*.18+Z*.65,2.0)
    yield "Cihannüma · Kayıp cam alanları tek tek parçalanıyor",None
    for i,(row,tri) in enumerate(shards):
        o=targets[row["opening"]][1]
        c=a+u*o["merkez"]
        center=sum(tri,Vector((0,0,0)))/3
        points=[p-center for p in tri]
        if (points[1]-points[0]).cross(points[2]-points[0]).z<0:
            points.reverse()
        t=row["thickness_m"]
        verts=[(p.x,p.y,d) for d in (-t/2,t/2) for p in points]
        faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
        obj=link_part(scene,"D5_Cih_GlassShard",verts,faces,glass)
        coll.objects.link(obj)
        active.append(obj)
        radius=max(p.length for p in points)
        on_sill=i in sill_indices
        if on_sill:
            xy=c+u*next(slots)+n*.127
            z,hit=support(*xy,o["esik"]+.2)
            if z is None or hit!=sill.name:
                raise RuntimeError("No actual sill support for glass")
            elevation=z+.025+radius*.12
            tilt=(rng.uniform(-.12,.12),rng.uniform(-.12,.12),rng.uniform(-math.pi,math.pi))
        else:
            # Model the last settling drop, not a ballistic full-height fall.
            # Reserve the real triangle footprint instead of its oversized
            # enclosing disk. Tiny initial pitch/roll keeps projections stable.
            yaw=rng.uniform(-math.pi,math.pi)
            cs,sn=math.cos(yaw),math.sin(yaw)
            footprint=[Vector((cs*p.x-sn*p.y,sn*p.x+cs*p.y)) for p in points]
            for attempt in range(1200):
                spread=.40 if attempt<400 else (.70 if attempt<800 else 1.10)
                s=center.x+rng.uniform(-spread,spread)
                d=rng.uniform(.24,min(max(room_d)-radius-.02,.76+spread*.60))
                absolute_s=o["merkez"]+s
                if not min(room_s)+radius+.015<absolute_s<max(room_s)-radius-.015:
                    continue
                xy=c+u*s+n*d
                z,hit=support(*xy,o["esik"]-.15)
                if z is None or hit not in floor_names:
                    continue
                elevation=z+.045+radius*.50+rng.uniform(.005,.025)
                polygon=[xy+p for p in footprint]
                if all((xy-p).length>radius+rr+.006 or separates(polygon,other,.006)
                       for p,rr,other in placed):
                    break
            else:
                raise RuntimeError(f"Could not allocate safe initial glass placement {i+1}/{len(shards)}")
            placed.append((xy.copy(),radius,polygon))
            tilt=(rng.uniform(-.07,.07),rng.uniform(-.07,.07),yaw)
        obj.location=(*xy,elevation)
        obj.rotation_euler=tilt
        obj["d5_id"]=f'{entry["id"]}:{o["id"]}:{row["pane"]}:{i+1}'
        obj["d5_damage_id"]=entry["id"]
        obj["d5_plan_id"]=o["id"]
        obj["d5_lost_pane"]=row["pane"]
        info.append({"id":obj["d5_id"],"opening":o["id"],"pane":row["pane"],
                     "area_m2":area(tri),"thickness_m":t,
                     "mass_kg":area(tri)*t*2500,"initial_support":hit,
                     "initial_center_m":list(obj.location),"on_sill":on_sill})
        if (i+1)%12==0 or i+1==len(shards):
            yield f"Cihannüma · {i+1}/{len(shards)} gerçek ölçülü cam kırığı",None
    for obj in passive+active:
        select(obj)
        bpy.ops.rigidbody.object_add(type="PASSIVE" if obj in passive else "ACTIVE")
        rb=obj.rigid_body
        # The original floor objects are eight-vertex solid rectangular
        # boxes, so their box colliders match the actual geometry exactly.
        # Keep the non-rectangular sagging sill as the real mesh collider.
        rb.collision_shape="BOX" if obj in floors else ("MESH" if obj in passive else "CONVEX_HULL")
        rb.use_margin=True
        rb.collision_margin=.00035
        rb.friction=.85
        rb.restitution=.04
        if obj in active:
            rb.mass=max(.00001,info[active.index(obj)]["mass_kg"])
            rb.linear_damping=.48
            rb.angular_damping=.72
    world=scene.rigidbody_world
    world.point_cache.frame_start=1
    world.point_cache.frame_end=60
    world.substeps_per_frame=48
    world.solver_iterations=60
    prior={}
    for frame in range(1,61):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if frame==55:
            dg=bpy.context.evaluated_depsgraph_get()
            prior={o.name:o.evaluated_get(dg).matrix_world.copy() for o in active}
        if frame%5==0:
            yield f"Cihannüma · Cam kırıkları yerçekimiyle düşüyor {frame}/60",None
    dg=bpy.context.evaluated_depsgraph_get()
    final={o.name:o.evaluated_get(dg).matrix_world.copy() for o in active}
    counts=defaultdict(int)
    for obj,row in zip(active,info):
        mat=final[obj.name]
        gap=[]
        names=[]
        for v in obj.data.vertices:
            p=mat@v.co
            base,name=support(p.x,p.y,p.z+.15)
            if base is not None:
                gap.append(p.z-base)
                names.append(name)
        drift=(mat.translation-prior[obj.name].translation).length
        contact=min(gap) if gap else float("inf")
        if not -.0035<=contact<=.025 or drift>.005:
            raise RuntimeError(f"Unsettled glass {obj.name} {row['id']}: initial={row['initial_center_m']}, final={list(mat.translation)}, contact={contact:.6f}, drift={drift:.6f}")
        surface=names[gap.index(contact)]
        counts["sill" if surface==sill.name else "floor"]+=1
        row.update(final_center_m=list(mat.translation),contact_m=contact,
                   drift_m=drift,final_support=surface)
    if counts["sill"]<1 or counts["floor"]<1:
        raise RuntimeError(f"Expected glass on both actual surfaces: {dict(counts)}")
    clean_physics()
    for obj in active:
        obj.matrix_world=final[obj.name]
        obj["d5_settled_frame"]=60
    scene["d5_chain_stage"]="cih-glass-debris"
    report={"lost_panes":len(losses),"shards":len(active),"area_m2":actual,
            "lost_area_m2":expected,"mass_kg":sum(r["mass_kg"] for r in info),
            "floor_count":counts["floor"],"sill_count":counts["sill"],
            "max_drift_m":max(r["drift_m"] for r in info),
            "minimum_contact_m":min(r["contact_m"] for r in info),
            "maximum_contact_m":max(r["contact_m"] for r in info),
            "fragments":info}
    (ortak.ROOT/"var/agent/D5-cih-glass-debris.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    log("GLASS_SETTLED "+json.dumps({k:v for k,v in report.items() if k!="fragments"}))
    cih_debris_focus(scene, log)
    yield "Cihannüma · Camlar zemine ve denizliğe oturdu",None


def cih_debris_focus(scene, log):
    """Focus on the saved G2 floor fragment cluster, not the last loop item."""
    state=bpy.app.driver_namespace[ortak.JOB]
    rows=json.loads((ortak.ROOT/"var/agent/D5-cih-glass-debris.json").read_text(encoding="utf-8"))["fragments"]
    ident=json.loads(scene["d5_ci_sill_warp"])[0]["opening"]
    points=[Vector(row["final_center_m"]) for row in rows if row["opening"]==ident
            and row["final_support"].startswith("Floor_")]
    if not points:
        raise RuntimeError("No saved floor cluster for detail view")
    center=sum(points,Vector((0,0,0)))/len(points)
    state["view"].focus_detail(center,Vector((.08,.25,1)),1.45)
    log(f"GLASS_DETAIL center={list(center)} pieces={len(points)}")


def cih_sill_debris(scene, log):
    """K6-4: place real split timber fragments within the missing nose envelope."""
    import random
    from mathutils.bvhtree import BVHTree

    state=bpy.app.driver_namespace[ortak.JOB]
    if scene.rigidbody_world:
        raise RuntimeError("Existing rigid body world")
    plan=ortak.read_plan()
    targets=ortak.plan_targets(plan)
    entry=next(e for e in ortak.ledger()["6"] if e["id"]=="K6-4")
    wall=targets[entry["yer"]["plan_id"]][1]
    damage=json.loads(scene["d5_ci_sill_warp"])[1]
    refinement=json.loads(scene["d5_ci_sill_refinement"])
    opening=targets[damage["opening"]][1]
    room=targets[next(i for i in opening["mekanlar"] if i is not None)][1]
    a,b=Vector(wall["a"]),Vector(wall["b"])
    u=(b-a).normalized()
    n=Vector((-u.y,u.x))
    mid=sum((Vector(p) for p in room["cokgen"]),Vector((0,0)))/len(room["cokgen"])
    if (mid-a).dot(n)<0:
        n=-n
    center=a+u*opening["merkez"]
    missing=damage["missing_projection_span_m"]
    envelope=missing*refinement["projection_m"]*.045
    anchor=center-u*(opening["genislik"]/2-.075-missing/2)
    floor_z=room["doseme"]
    Z=Vector((0,0,1))
    floors=[o for o in scene.objects if o.get("d5_plan_id")==room["id"]
            and o.get("d5_source_name","").startswith("Floor_") and not o.hide_render]
    if not floors or any(len(o.data.vertices)!=8 for o in floors):
        raise RuntimeError("Expected existing measured rectangular floor boxes")
    trees={o.name:BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
              [list(p.vertices) for p in o.data.polygons]) for o in floors}
    def support(xy):
        hits=[(tree.ray_cast(Vector((*xy,floor_z+.4)),-Z,.8)[0],name)
              for name,tree in trees.items()]
        good=[(p.z,name) for p,name in hits if p is not None]
        return max(good) if good else (None,None)
    glass=[o for o in scene.objects if o.get("d5_damage_id")=="K6-5"
           and o.get("d5_settled_frame")==60]
    if len(glass)!=138:
        raise RuntimeError(f"Expected saved glass pieces: {len(glass)}")
    obstacles=[]
    for obj in glass:
        lo,hi=ortak.scan_bounds([obj])
        if lo.z>floor_z+.12:
            continue
        p=(lo+hi)/2
        radius=(Vector((hi.x-lo.x,hi.y-lo.y))).length/2
        obstacles.append((Vector((p.x,p.y)),radius))
    sources=sorted((o for o in scene.objects if o.get("d5_scan_source")=="broken_spruce_beam"
                    and str(o.get("d5_id","")).startswith("K1-4:broken-rafter:")),
                   key=lambda o:o["d5_id"])
    if len(sources)!=2:
        raise RuntimeError("Indexed timber source ends missing")
    active,records=[],[]
    original_frame=scene.frame_current
    selection=list(bpy.context.selected_objects)
    original_active=bpy.context.view_layer.objects.active
    previous=scene.get("d5_chain_stage")
    def select(obj):
        for item in bpy.context.selected_objects:
            item.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
    def cleanup():
        for obj in active+floors:
            if obj.rigid_body:
                select(obj)
                bpy.ops.rigidbody.object_remove()
        if scene.rigidbody_world:
            bpy.ops.rigidbody.world_remove()
        scene.frame_set(original_frame)
        for item in bpy.context.selected_objects:
            item.select_set(False)
        for item in selection:
            item.select_set(True)
        bpy.context.view_layer.objects.active=original_active
    def undo():
        cleanup()
        for obj in reversed(active):
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)
        scene["d5_chain_stage"]=previous
    state["undo"].append(undo)
    rng=random.Random(6406)
    coll=ortak.frame_collection(scene,ortak.FRAMES[5])
    state["view"].focus_detail((*anchor,floor_z+.15),Vector((*n,.8)),1.55)
    yield "Cihannüma · Kırık denizlikten düşen ahşapların gerçek zemini",None
    scene.frame_set(1)
    bounds=[]
    occupied=list(obstacles)
    volumes=0.
    for i,fraction in enumerate((.56,.38,.26,.15)):
        source=sources[i%2]
        raw=source.data
        lo=Vector(tuple(min(v.co[j] for v in raw.vertices) for j in range(3)))
        hi=Vector(tuple(max(v.co[j] for v in raw.vertices) for j in range(3)))
        scale=missing*fraction/max(hi-lo)
        mesh=raw.copy()
        mesh.transform(Matrix.Scale(scale,4)@Matrix.Translation(-(hi+lo)/2))
        dims=(hi-lo)*scale
        radius=max(v.co.length for v in mesh.vertices)
        volume=dims.x*dims.y*dims.z
        volumes+=volume
        if volumes>envelope:
            bpy.data.meshes.remove(mesh)
            raise RuntimeError("Scanned chips exceed missing sill envelope")
        obj=bpy.data.objects.new("D5_Cih_FallenSillWood",mesh)
        coll.objects.link(obj)
        active.append(obj)
        for attempt in range(500):
            s=rng.uniform(-.28,.28)
            d=rng.uniform(.24,.72)
            p=anchor+u*s+n*d
            base,floor=support(p)
            if base is None:
                continue
            if all((p-q).length>radius+r+.014 for q,r in occupied):
                break
        else:
            raise RuntimeError("No free floor placement beside saved glass")
        occupied.append((p.copy(),radius))
        bounds.append(radius)
        obj.location=(*p,base+radius+.05)
        obj.rotation_euler=(rng.uniform(-.16,.16),rng.uniform(-.16,.16),rng.uniform(-math.pi,math.pi))
        obj["d5_id"]=f'K6-4:{opening["id"]}:fallen-wood:{i+1}'
        obj["d5_plan_id"]=opening["id"]
        obj["d5_damage_id"]=entry["id"]
        obj["d5_scan_source"]="broken_spruce_beam"
        obj["d5_source_scale"]=scale
        records.append({"id":obj["d5_id"],"source":source["d5_id"],
                        "scale":scale,"extent_m":list(dims),"envelope_m3":volume,
                        "estimated_mass_kg":volume*.55*450,"initial_support":floor})
        yield f"Cihannüma · {i+1}/4 taranmış lifli ahşap parçası",None
    for obj in floors+active:
        select(obj)
        bpy.ops.rigidbody.object_add(type="PASSIVE" if obj in floors else "ACTIVE")
        rb=obj.rigid_body
        rb.collision_shape="BOX" if obj in floors else "CONVEX_HULL"
        rb.use_margin=True
        rb.collision_margin=.0005
        rb.friction=.88
        rb.restitution=.02
        if obj in active:
            rb.mass=max(.0001,records[active.index(obj)]["estimated_mass_kg"])
            rb.linear_damping=.55
            rb.angular_damping=.75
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
            prior={obj.name:obj.evaluated_get(dg).matrix_world.copy() for obj in active}
        if frame%5==0:
            yield f"Cihannüma · Ahşaplar zeminle temas ediyor {frame}/60",None
    dg=bpy.context.evaluated_depsgraph_get()
    final={obj.name:obj.evaluated_get(dg).matrix_world.copy() for obj in active}
    for i,(obj,row) in enumerate(zip(active,records)):
        mat=final[obj.name]
        vertices=[mat@v.co for v in obj.data.vertices]
        point=min(vertices,key=lambda p:p.z)
        base,floor=support(Vector((point.x,point.y)))
        contact=point.z-base if base is not None else float("inf")
        drift=(mat.translation-prior[obj.name].translation).length
        p=Vector((mat.translation.x,mat.translation.y))
        clearance=min(((p-q).length-bounds[i]-r for q,r in obstacles),default=1.)
        if not -.003<=contact<=.008 or drift>.002 or clearance<.001:
            raise RuntimeError(f"Unsettled or overlapping sill wood {row['id']}: {contact:.6f}/{drift:.6f}/{clearance:.6f}")
        row.update(contact_m=contact,drift_m=drift,glass_envelope_clearance_m=clearance,
                   final_support=floor,position_m=list(mat.translation))
    cleanup()
    for obj in active:
        obj.matrix_world=final[obj.name]
        obj["d5_settled_frame"]=60
    report={"opening":opening["id"],"missing_envelope_m3":envelope,
            "chip_envelope_m3":volumes,"pieces":records}
    (ortak.ROOT/"var/agent/D5-cih-sill-debris.json").write_text(
        json.dumps(report,indent=2)+"\n",encoding="utf-8")
    scene["d5_chain_stage"]="cih-sill-debris"
    log("SILL_DEBRIS "+json.dumps(report))
    focus=sum((mat.translation for mat in final.values()),Vector((0,0,0)))/len(active)
    state["view"].focus_detail(focus,Vector((*n,1.2)),1.25)
    yield "Cihannüma · Ahşap parçaları camlara değmeden zemine oturdu",None


def cih_wood_focus(scene, log):
    """Choose an unobstructed close view from inside the cihannuma."""
    state=bpy.app.driver_namespace[ortak.JOB]
    bpy.context.view_layer.update()
    objects=[o for o in scene.objects if str(o.get("d5_id","")).startswith("K6-4:P-CIH-G6:fallen-wood:")]
    if len(objects)!=4:
        raise RuntimeError("Saved sill fragments not found")
    dg=bpy.context.evaluated_depsgraph_get()
    points=[(sum(ortak.scan_bounds([obj]),Vector((0,0,0)))/2,obj) for obj in objects]
    center=sum((p for p,obj in points),Vector((0,0,0)))/len(points)
    candidates=[]
    for distance in (.52,.70,.90):
        for d in ((.05,.65,.76),(-.4,.65,.65),(.4,.65,.65),(.1,.3,.95)):
            direction=Vector(d).normalized()
            eye=center+direction*distance
            visible=0
            blockers=[]
            for p,obj in points:
                ray=p-eye
                hit,_,_,_,blocker,_=scene.ray_cast(dg,eye,ray.normalized(),distance=ray.length+.015)
                if hit and blocker.original==obj:
                    visible+=1
                elif hit:
                    blockers.append(blocker.name)
            candidates.append((visible,distance,direction,blockers))
    visible,distance,direction,blockers=max(candidates,key=lambda row:(row[0],row[1]))
    log(f"WOOD_DETAIL visible={visible}/4 distance={distance:.2f} blockers={blockers}")
    if visible<3:
        raise RuntimeError("No unobstructed in-room detail angle")
    state["view"].focus_detail(center,direction,distance)

