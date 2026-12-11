"""D5: shared measured clay study. Run only in the visible Karasu session.

The immutable K5 plan is the geometry source. Clay materials, furniture reserves
and neutral diagnostic light are temporary: no production look is asserted.
"""
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
for module in ("construction_mesh", "live_view"):
    sys.modules.pop(module, None)
from construction_mesh import link_part
from live_view import LiveView, main_window, restore_model_view

PLAN = json.loads((ROOT / "plan/konak.json").read_text(encoding="utf-8-sig"))
OUT = ROOT / "uretim/D5"
LOG = ROOT / "var/agent/blender-D5-clay.log"
OUT.mkdir(parents=True, exist_ok=True)
LOG.parent.mkdir(parents=True, exist_ok=True)
STATE = bpy.app.driver_namespace
SCENE = None
VIEW = None
MATS = {}
SAVE_PARTS = True
PLACES = {p["id"]: p for p in PLAN["mekanlar"]}
WALLS = {w["id"]: w for w in PLAN["duvarlar"]}
FACES = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def log(text):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(str(text) + "\n")


def material(key, rgb):
    name = "D5_Clay_" + key
    mat = bpy.data.materials.get(name)
    if mat is None or {n.type for n in mat.node_tree.nodes} != {"BSDF_PRINCIPLED", "OUTPUT_MATERIAL"}:
        mat = bpy.data.materials.new(name)
    mat.use_fake_user = True
    mat.diffuse_color = (*rgb, 1)
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.82
    return mat


def mesh(name, verts, faces, key):
    obj = link_part(SCENE, name, verts, faces, MATS[key])
    obj["d5_source_name"] = name
    return obj


def box(name, a, b, key, angle=0):
    lo = tuple(min(a[i], b[i]) for i in range(3))
    hi = tuple(max(a[i], b[i]) for i in range(3))
    if min(hi[i] - lo[i] for i in range(3)) < 1e-6:
        return None
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    d = [(hi[i] - lo[i]) / 2 for i in range(3)]
    verts = [(sx*d[0], sy*d[1], sz*d[2])
             for sz in (-1, 1) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    obj = link_part(SCENE, name, verts, FACES, MATS[key], location=c, rotation=(0,0,angle))
    obj["d5_source_name"] = name
    return obj


def prism(name, poly, bottom, top, key):
    if len(poly) < 3:
        return None
    poly = list(poly)
    area = sum(x*y2-x2*y for (x,y),(x2,y2) in zip(poly, poly[1:]+poly[:1]))
    if abs(area) < 1e-8:
        return None
    if area < 0:
        poly.reverse()
    n = len(poly)
    vertices = [(x,y,z(x,y) if callable(z) else z) for z in (bottom,top) for x,y in poly]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name, vertices, faces, key)


def inside(x, y, polygon):
    return sum((a[1] > y) != (b[1] > y) and
               x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
               for a,b in zip(polygon,polygon[1:]+polygon[:1])) % 2 == 1


def slab(name, poly, bottom, top, key, holes=()):
    # All measured footprints here are rectilinear. Split at every boundary,
    # not with a bounding box that fills the stairwell.
    xs = sorted({p[0] for q in (poly,*holes) for p in q})
    ys = sorted({p[1] for q in (poly,*holes) for p in q})
    for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
        for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
            x,y=(x0+x1)/2,(y0+y1)/2
            if inside(x,y,poly) and not any(inside(x,y,h) for h in holes):
                box(f"{name}_{i}_{j}",(x0,y0,bottom),(x1,y1,top),key)


def rect(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def wall_part(w, lo, hi, z0, z1, suffix, key=None):
    if hi-lo < 1e-7 or z1-z0 < 1e-7:
        return
    a,b=Vector(w["a"]),Vector(w["b"])
    u=(b-a).normalized()
    c=a+u*(lo+hi)/2
    half=w["kalinlik"]/2
    length=(hi-lo)/2
    box(w["id"]+"_"+suffix,(c.x-length,c.y-half,z0),
        (c.x+length,c.y+half,z1),key or w["tur"],math.atan2(u.y,u.x))


def wall_end(w, endpoint, u):
    # Perpendicular junctions are butt joints, not stacked visible faces.
    choices=[]
    for other in PLAN["duvarlar"]:
        if other["id"]==w["id"] or other["kat"]!=w["kat"]:
            continue
        a,b=Vector(other["a"]),Vector(other["b"])
        direction=(b-a).normalized()
        if abs(direction.dot(u))>1e-6:
            continue
        along=(endpoint-a).dot(direction)
        if (endpoint-a-direction*along).length>1e-6 or not -1e-6<=along<=(b-a).length+1e-6:
            continue
        through=1e-6<along<(b-a).length-1e-6
        priority=(other["kalinlik"],other["id"])>(w["kalinlik"],w["id"])
        choices.append((through,priority,other["kalinlik"]/2))
    if not choices:
        return -w["kalinlik"]/2
    through,priority,half=max(choices)
    return half if through or priority else -half


def wall(w):
    a,b=Vector(w["a"]),Vector(w["b"])
    length=(b-a).length
    u=(b-a).normalized()
    lower=wall_end(w,a,u)
    upper=length-wall_end(w,b,u)
    # A wall head below a floor or earth dam must not duplicate its top face.
    top=w["ust"]
    if any(abs(top-p["doseme"])<1e-6 for p in PLAN["mekanlar"] if p["kat"]=="ust") or any(
        r["tur"]=="duz" and abs(top-r["oturma"])<1e-6 for r in PLAN["catilar"]
    ):
        top-=0.003
    h=w["kalinlik"]/2
    openings=[o for o in PLAN["acikliklar"] if o["duvar"]==w["id"]]
    # The exact K5 opening interval and height are preserved. Only the main
    # entrance gets a low segmental arch in clay; the other arch is refined later.
    xs=sorted({lower,upper,*(v for o in openings for v in
               (o["merkez"]-o["genislik"]/2,o["merkez"]+o["genislik"]/2))})
    for i,(lo,hi) in enumerate(zip(xs,xs[1:])):
        mid=(lo+hi)/2
        cuts=sorted((max(w["alt"],o["esik"]),min(w["ust"],o["esik"]+o["yukseklik"]))
                    for o in openings if abs(mid-o["merkez"])<o["genislik"]/2-1e-8)
        z=w["alt"]
        for j,(low,high) in enumerate(cuts):
            wall_part(w,lo,hi,z,low,f"{i}_{j}")
            z=max(z,high)
        wall_part(w,lo,hi,z,top,f"{i}_top")
    if w["id"]=="GZ-G1":
        o=next(o for o in openings if o["id"]=="A-GIRIS")
        u=(b-a).normalized()
        normal=Vector((-u.y,u.x))
        radius=o["genislik"]/2
        spring=o["esik"]+o["yukseklik"]-0.17
        top=o["esik"]+o["yukseklik"]
        # Curved underside, exact measured maximum head and width.
        for i in range(20):
            l=-radius+2*radius*i/20
            r=-radius+2*radius*(i+1)/20
            coords=[]
            for side in (-h,h):
                for s in (l,r):
                    xy=a+u*(o["merkez"]+s)+normal*side
                    arch=spring+0.17*math.sqrt(max(0,1-(s/radius)**2))
                    coords.append((xy.x,xy.y,arch))
                for s in (r,l):
                    xy=a+u*(o["merkez"]+s)+normal*side
                    coords.append((xy.x,xy.y,top+0.001))
            mesh(f"Entrance_arch_{i}",coords,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                 (1,2,6,5),(2,3,7,6),(3,0,4,7)],"tas")


def beam(name,a,b,width,bottom,top,key="ahsap"):
    va,vb=Vector(a),Vector(b)
    c=(va+vb)/2
    n=(vb-va).length/2
    box(name,(c.x-n,c.y-width/2,bottom),(c.x+n,c.y+width/2,top),
        key,math.atan2(vb.y-va.y,vb.x-va.x))


def stair(s):
    u=Vector({"D":(1,0),"B":(-1,0),"K":(0,1),"G":(0,-1)}[s["yon"]])
    start=Vector(s["baslangic"])
    key="tas" if s["tur"]=="hizmet" and (s["alt_mekan"] in {"01","03","07","11"} and s["ust_mekan"]=="01") else "ahsap"
    # Visible treads are set exactly at the K5 measured riser line.
    for i in range(s["riht_sayisi"]-1):
        c=start+u*((i+0.5)*s["basamak"])
        top=s["alt_kot"]+(i+1)*s["riht"]
        low=s["alt_kot"] if key=="tas" else top-0.065
        box(f'{s["id"]}_tread_{i+1:02}',(c.x-s["basamak"]/2,c.y-s["genislik"]/2,low),
            (c.x+s["basamak"]/2,c.y+s["genislik"]/2,top),key,math.atan2(u.y,u.x))
        if key=="ahsap":
            box(f'{s["id"]}_riser_{i+1:02}',(c.x-s["basamak"]/2,c.y-s["genislik"]/2,top-s["riht"]),
                (c.x-s["basamak"]/2+0.035,c.y+s["genislik"]/2,top),key,math.atan2(u.y,u.x))
    if key=="ahsap":
        # Continuous timber stringers carry the treads along the measured run.
        v=Vector((-u.y,u.x))
        run=(s["riht_sayisi"]-1)*s["basamak"]
        def rise(x,y):
            return s["alt_kot"]+s["riht"]+((Vector((x,y))-start).dot(u))*s["riht"]/s["basamak"]
        for side in (-1,1):
            offset=side*(s["genislik"]/2-0.06)
            poly=[tuple(start+u*d+v*(offset+w)) for d,w in
                  ((0,-0.065),(run,-0.065),(run,0.065),(0,0.065))]
            prism(f'{s["id"]}_stringer_{side}',poly,
                  lambda x,y:rise(x,y)-0.27,lambda x,y:rise(x,y)-0.045,"ahsap")


def clip(poly, f):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        fa,fb=f(*a),f(*b)
        if fa>=-1e-8:
            result.append(a)
        if (fa>=0)!=(fb>=0):
            t=fa/(fa-fb)
            q=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
            if not result or math.dist(q,result[-1])>1e-7:
                result.append(q)
    cleaned=[]
    for a in result:
        if not cleaned or math.dist(a,cleaned[-1])>1e-7:
            cleaned.append(a)
    if len(cleaned)>1 and math.dist(cleaned[0],cleaned[-1])<1e-7:
        cleaned.pop()
    return cleaned


def roof(r):
    x0,y0,x1,y1=r["dikdortgen"]
    e=r["sacak"]
    outer=rect(x0-e,y0-e,x1+e,y1+e)
    holes=[rect(*h) for h in r.get("delikler",[])]
    xs=sorted({p[0] for q in [outer,*holes] for p in q})
    ys=sorted({p[1] for q in [outer,*holes] for p in q})
    distances=(lambda x,y:x-x0,lambda x,y:x1-x,
               lambda x,y:y-y0,lambda x,y:y1-y)
    def height(x,y):
        return r["oturma"]+math.tan(math.radians(r["egim"]))*min(f(x,y) for f in distances)
    for i,(xl,xh) in enumerate(zip(xs,xs[1:])):
        for j,(yl,yh) in enumerate(zip(ys,ys[1:])):
            x,y=(xl+xh)/2,(yl+yh)/2
            if not inside(x,y,outer) or any(inside(x,y,h) for h in holes):
                continue
            cell=rect(xl,yl,xh,yh)
            if r["tur"]=="duz":
                prism(f'{r["id"]}_{i}_{j}',cell,r["oturma"]-r["kalinlik"],r["oturma"]+r["kaplama"],"earth")
                continue
            for k,f in enumerate(distances):
                part=cell
                for n,g in enumerate(distances):
                    if n!=k and part:
                        part=clip(part,lambda x,y,f=f,g=g:g(x,y)-f(x,y))
                if len(part)>=3:
                    prism(f'{r["id"]}_{i}_{j}_{k}',part,
                          lambda x,y:height(x,y)-r["kalinlik"],
                          lambda x,y:height(x,y)+r["kaplama"],"roof")


def opening_joinery(o):
    w=WALLS[o["duvar"]]
    a,b=Vector(w["a"]),Vector(w["b"])
    u=(b-a).normalized()
    v=Vector((-u.y,u.x))
    center=a+u*o["merkez"]
    z=o["esik"]
    h=o["yukseklik"]
    wide=o["genislik"]
    angle=math.atan2(u.y,u.x)
    def bar(name,s,vertical,length,depth,height,offset=0):
        c=center+u*s+v*offset
        return box(o["id"]+"_"+name,(c.x-length/2,c.y-depth/2,vertical),
                   (c.x+length/2,c.y+depth/2,vertical+height),"ahsap",angle)
    if o["tur"] in {"pencere","mazgal","kapi"}:
        thickness=0.075 if o["tur"]!="mazgal" else 0.035
        for side in (-1,1):
            bar("jamb"+str(side),side*(wide/2-thickness/2),z,thickness,0.12,h)
        clear=wide-2*thickness
        bar("head",0,z+h-thickness,clear,0.12,thickness)
        if o["tur"]!="kapi":
            bar("sill",0,z,clear,0.15,thickness)
        if o["tur"]=="pencere" and o.get("kepenk") not in {"kapali","civili"}:
            rail=z+h*2/3
            bar("upper_rail",0,rail,clear,0.07,0.04)
            for side in (-1,1):
                s=side*clear/6
                bar("mullion_lower"+str(side),s,z+thickness,0.032,0.07,rail-z-thickness)
                bar("mullion_upper"+str(side),s,rail+0.04,0.032,0.07,z+h-thickness-rail-0.04)
        if o["tur"]=="mazgal":
            bar("iron",0,z+thickness,0.025,0.045,h-2*thickness)
    # Clay shutter/door slabs are intentionally plain. Leave openings required
    # by the six study cameras unobstructed; use explicit plan shutter state.
    if o.get("kepenk")=="civili":
        # The west lohusa shutter is physically boarded, not a solid placeholder.
        room=next(PLACES[k] for k in o["mekanlar"] if k is not None)
        q=center+v*(w["kalinlik"]/2+0.05)
        interior=1 if inside(q.x,q.y,room["cokgen"]) else -1
        panel=wide-0.156
        for i in range(4):
            part=panel/4
            bar(f"shutter_board_{i}",-panel/2+(i+0.5)*part,z+0.078,
                part-0.004,0.065,h-0.156)
        for i,fraction in enumerate((0.22,0.73)):
            bar(f"nailed_batten_{i}",0,z+h*fraction,panel,0.04,0.085,interior*0.053)
            for j in range(4):
                s=-panel/2+(j+0.5)*panel/4
                c=center+u*s+v*(interior*0.077)
                box(o["id"]+f"_nail_{i}_{j}",(c.x-0.008,c.y-0.004,z+h*fraction+0.032),
                    (c.x+0.008,c.y+0.004,z+h*fraction+0.048),"iron",angle)
    elif o.get("kepenk")=="kapali":
        bar("shut",0,z+0.077,wide-0.154,0.07,h-0.154)
    if o["tur"]=="kapi" and o["id"] not in {"A-AVLU","K-BAS","K-LOH","K-CIH"}:
        if o["id"]=="A-GIRIS":
            # Hand's-width gap stays open; the other leaf closes the entrance.
            bar("leaf_left",-wide/4,z+0.035,wide/2-0.05,0.06,h-0.09)
            bar("leaf_right",wide/4+0.045,z+0.035,wide/2-0.13,0.06,h-0.09)
        else:
            bar("leaf",0,z+0.035,wide-0.07,0.06,h-0.09)


def camera(name, point, target):
    data=bpy.data.cameras.new("D5_"+name)
    data.sensor_fit="VERTICAL"
    data.sensor_height=24.0
    data.lens=20.8
    data.clip_start=0.03
    data.clip_end=350
    obj=bpy.data.objects.new("D5_"+name,data)
    SCENE.collection.objects.link(obj)
    obj["d5_source_name"]="D5_"+name
    obj.location=point
    direction=Vector((target[0]-point[0],target[1]-point[1],0))
    obj.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    return obj


def cameras():
    # The immutable K5b sight-line definition owns the exterior eye and heading.
    sight=next(g for g in PLAN["gorusler"] if g["id"]=="G1")
    gate=next(o for o in PLAN["acikliklar"] if o["id"]==sight["aciklik"])
    wall=WALLS[gate["duvar"]]
    a,b=Vector(wall["a"]),Vector(wall["b"])
    u=(b-a).normalized()
    inside_normal=Vector((-u.y,u.x))
    threshold=a+u*gate["merkez"]+inside_normal*(wall["kalinlik"]/2+0.002)
    heading=math.radians(sight["yon"])
    eye=(threshold.x,threshold.y,gate["esik"]+sight["goz"])
    return [
        camera("01_avlu",eye,(eye[0]+math.sin(heading),eye[1]+math.cos(heading))),
        camera("02_taslik",(9.5,3.85,1.62),(12.1,6.8)),
        camera("03_sofa",(8.52,7.15,4.62),(10,-1)),
        camera("04_basoda",(4.02,5.40,4.62),(2.25,2.6)),
        camera("05_lohusa",(14.35,-6.10,4.62),(14.95,-9.4)),
        camera("06_cihannuma",(15.4,5.25,8.82),(15.4,2.15)),
    ]


def look(center=(6,-1,3),distance=35,direction=(0.8,-1,0.65),cam=None):
    win=main_window()
    if cam is not None:
        SCENE.camera=cam
    for area in win.screen.areas:
        if area.type!="VIEW_3D":
            continue
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.type="SOLID"
        space.shading.color_type="MATERIAL"
        space.shading.show_shadows=True
        space.shading.show_cavity=True
        region=space.region_3d
        if cam is None:
            region.view_location=Vector(center)
            region.view_distance=distance
            region.view_rotation=Vector(direction).to_track_quat("Z","Y")
            region.view_perspective="ORTHO"
        else:
            region.view_perspective="CAMERA"
            region.view_camera_zoom=0
        area.tag_redraw()


def save():
    if SAVE_PARTS:
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"konak-kareler.blend"))


def build(report=log):
    # Ground and shoreline are the plan's measured surfaces, with its stated
    # sloping road legs. Distant landscape and weather come after clay.
    for t in PLAN["arazi"]:
        poly=t["cokgen"]
        z=t["kot"]
        if t["tur"]=="gol":
            prism(t["id"],poly,z-0.10,z,"lake")
            box("Lake_continuation",(-80,-120,z-0.12),(150,-40,z),"lake")
        elif t["id"]=="T-YOL-2":
            f=lambda x,y:0.4+(y+11)*2.8/5.3
            prism(t["id"],poly,lambda x,y:f(x,y)-0.22,f,"road")
        elif t["id"]=="T-YOL-3":
            f=lambda x,y:-2.4-0.2*(x+12)/18
            prism(t["id"],poly,lambda x,y:f(x,y)-0.20,f,"road")
        else:
            prism(t["id"],poly,z-0.30,z,"road" if t["tur"]=="yol" else "earth")
        yield "Arazi ve eski köy yolu"
    for place in PLAN["mekanlar"]:
        if place.get("icinde") and place["id"]!="24":
            continue
        if place["id"]=="26":
            continue
        z=place["doseme"]
        holes=[h["cokgen"] for h in PLAN["bosluklar"] if h["kat"]==place["kat"]]
        # The exterior approach steps descend through the courtyard lip.
        if place["id"]=="01":
            holes += [rect(9.35,0,10.65,0.30),rect(4.30,-11.0,5.70,-10.70)]
        if place["id"]=="23":
            # The cihannuma has a distinct elevated deck.
            pass
        key="earth" if place["kat"] in {"dis","zemin","tavan"} else "ahsap"
        slab("Floor_"+place["id"],place["cokgen"],z-0.20,z,key,holes)
        yield "Döşeme: "+place["ad"]
    for f in PLAN["dolgular"]:
        slab(f["id"],f["cokgen"],0.0,2.80,"earth")
        yield "Yamaca gömülü temel"
    save()
    for w in PLAN["duvarlar"]:
        wall(w)
        yield "Duvar ve açıklık: "+w["id"]
    save()
    for s in PLAN["merdivenler"]:
        stair(s)
        yield "Merdiven: "+s["ad"]
    for b in PLAN["kirisler"]:
        beam(b["id"],b["a"],b["b"],b["genislik"],b["alt"],
             2.55 if b["kat"]=="zemin" else 6.10)
        yield "Ahşap taşıyıcı kiriş"
    for p in PLAN["direkler"]:
        x,y=p["merkez"]
        d=p["boyut"]/2
        lo,hi=(0,2.55) if p["kat"]=="zemin" else (3,6.1)
        box(p["id"],(x-d,y-d,lo),(x+d,y+d,hi),"ahsap")
        yield "Ahşap direk"
    for o in PLAN["acikliklar"]:
        opening_joinery(o)
        yield "Doğrama: "+o["id"]
    # Ceiling underside matches every room's own ceiling elevation; holes
    # are inherited from the floor above. The upper floors remain distinct.
    for place in PLAN["mekanlar"]:
        z=place["tavan"]
        if not place["ic"] or not isinstance(z,(int,float)):
            continue
        upper={"zemin":"ust","ust":"tavan"}.get(place["kat"])
        holes=[h["cokgen"] for h in PLAN["bosluklar"] if h["kat"]==upper]
        underside=z-0.003 if abs(z-5.8)<1e-6 else z
        slab("Ceiling_"+place["id"],place["cokgen"],underside,z+0.12,"ahsap",holes)
        yield "Tavan: "+place["ad"]
    for r in PLAN["catilar"]:
        roof(r)
        yield "Çatı: "+r["id"]
    for p in PLAN["sahnisin"]["payandalar"]:
        x=p["x"]
        z=p["ust"]
        # Solid rectangular clay brace, rising from the masonry to the console.
        a=Vector((x,-0.02,z-1.12)); b=Vector((x,-1.07,z-0.12))
        c=(a+b)/2; length=(b-a).length
        obj=box("Console_brace",(c.x-0.12,c.y-0.12,c.z-length/2),
                (c.x+0.12,c.y+0.12,c.z+length/2),"ahsap")
        obj.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
        yield "Şahnişinin ağır ahşap payandası"
    save()
    for f in PLAN["esyalar"]:
        if f["mekan"] not in {"12","13","17","24"}:
            continue
        z=PLACES[f["mekan"]]["doseme"]
        prism("Reserve_"+f["id"],f["cokgen"],z,z+f["yukseklik"],"reserve")
        yield "Yer tutucu: "+f["ad"]
    cams=cameras()
    for cam in cams:
        look(cam=cam)
        report(f"CAMERA:{cam.name} {tuple(cam.location)} lens={cam.data.lens} sensor={cam.data.sensor_height} fit={cam.data.sensor_fit}")
        yield "Göz hizası: "+cam.name.replace("D5_","")
    SCENE.camera=cams[0]
    look(cam=cams[0])
    save()


def fail():
    log(traceback.format_exc())
    if VIEW:
        VIEW.update("D5 · Kütle çalışması durdu")
    STATE.pop("karasu_d5_build",None)
    log("EXIT:1")


def tick():
    try:
        message=next(STATE["karasu_d5_build"])
        VIEW.update("D5 · "+message)
        log(message)
        return 0.24
    except StopIteration:
        STATE.pop("karasu_d5_build",None)
        log(f"SAVED:{OUT/'konak-kareler.blend'} meshes={sum(o.type=='MESH' for o in SCENE.objects)} cameras={sum(o.type=='CAMERA' for o in SCENE.objects)}")
        VIEW.update("D5 · Ölçülü gri kütle · dış görünüş")
        log("EXIT:0")
    except Exception:
        fail()
    return None


def prepare_scene(*, save_parts):
    """Create the measured base in the owned window; no independent timer."""
    global SCENE, SAVE_PARTS
    SAVE_PARTS = save_parts
    old=bpy.data.scenes.get("D5_MeasuredClay")
    SCENE=bpy.data.scenes.new("D5_MeasuredClay_new")
    SCENE.blendermcp_port=9877
    SCENE.blendermcp_auto_start_server=False
    SCENE["karasu_project_root"]=str(ROOT)
    SCENE["plan_source"]="plan/konak.json"
    SCENE["study_stage"]="grey geometry; not final materials or light"
    main_window().scene=SCENE
    if old:
        # Discard only objects exclusive to the previous D5 scene.
        for obj in tuple(old.objects):
            if len(obj.users_scene)==1:
                bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(old)
    SCENE.name="D5_MeasuredClay"
    SCENE.unit_settings.system="METRIC"
    SCENE.unit_settings.length_unit="METERS"
    SCENE.render.resolution_x=1920
    SCENE.render.resolution_y=1080
    SCENE.render.resolution_percentage=100
    MATS.clear()
    for key,rgb in {"tas":(.33,.32,.30),"istinat":(.31,.30,.28),
                    "avlu":(.35,.34,.32),"kerpic":(.61,.59,.54),
                    "bolme":(.53,.52,.49),"ahsap":(.25,.24,.22),
                    "earth":(.32,.31,.28),"roof":(.31,.29,.27),
                    "road":(.43,.42,.39),"lake":(.31,.34,.36),
                    "reserve":(.47,.46,.43),"iron":(.10,.10,.10)}.items():
        MATS[key]=material(key,rgb)
    look()
    return SCENE


def rebuild_steps(report):
    """The unified D5 chain owns the timer, log and completed-base save."""
    prepare_scene(save_parts=False)
    for message in build(report):
        yield "D5 · " + message, None


def start():
    global VIEW
    try:
        if bpy.app.background or bpy.context.scene.blendermcp_port!=9877:
            raise RuntimeError("Visible owned session required")
        if any(bpy.app.is_job_running(job) for job in ("RENDER","OBJECT_BAKE")):
            raise RuntimeError("Another heavy job is running")
        if not restore_model_view():
            return 0.4
        if STATE.get("karasu_d5_build") is not None:
            raise RuntimeError("D5 build already running")
        LOG.write_text("D5 measured clay build\n",encoding="utf-8")
        VIEW=LiveView()
        prepare_scene(save_parts=True)
        STATE["karasu_d5_build"]=build()
        bpy.app.timers.register(tick,first_interval=0.25)
    except Exception:
        fail()
    return None


if __name__=="__main__":
    bpy.app.timers.register(start,first_interval=0.2)
    print("D5 live measured clay build queued")
