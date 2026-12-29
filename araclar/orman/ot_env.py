"""ot_env.py: which grasses, shrubs, twigs and roots stand in the Blender scene, and how many of each. Runs in Blender with the repository's folder as its last argument; only reads."""
import os
import bpy,sys,json,collections
S=os.environ["KARASU_CALISMA"]; W=sys.argv[-1]
O=json.load(open(S+"/orman/tam/otlar.json")); c=collections.Counter(t[1] for t in O)
T=json.load(open(S+"/envanter_orman.json"))["things"]
for t in T:
    if t[1]=="MESH" and any(x.startswith("YOL_taban") for x in t[5]) and not t[2].startswith("egrelti"): c["T:"+t[2]]+=1
ad={k.removeprefix("T:") for k in c}
with bpy.data.libraries.load(W+"/var/kaba/sahne_kiyisiz.blend",link=True) as (a,b): b.meshes=[n for n in a.meshes if n in ad]
top=0
for me in sorted(bpy.data.meshes,key=lambda m:-(c[m.name]+c["T:"+m.name])):
    im=set(); al=False
    for m in me.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=="TEX_IMAGE" and n.image: im.add(n.image.name)
                if n.type=="BSDF_PRINCIPLED" and n.inputs["Alpha"].links: al=True
    co=me.bounds if hasattr(me,"bounds") else None
    print("OT",c[me.name],c["T:"+me.name],me.name,len(me.polygons),"mal",len(me.materials),"alfa" if al else "",sorted(x[:34] for x in im)[:6])
