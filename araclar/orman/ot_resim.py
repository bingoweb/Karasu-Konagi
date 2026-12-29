"""ot_resim.py: the photographs those meshes wear, out of the Blender scene. Runs in Blender with the repository's folder as its last argument, after ot_ver.py; can be run again."""
import os
import bpy,sys,json,numpy as np
S=os.environ["KARASU_CALISMA"]; W=sys.argv[-1]; OUT=S+"/orman/ot/"; J=json.load(open(OUT+"ot.json"))
want={n for v in J.values() for r in v["resim"] for n in r if n!="mapping"}
with bpy.data.libraries.load(W+"/var/kaba/sahne_kiyisiz.blend",link=True) as (a,b): b.images=[n for n in a.images if n in want]
for im in bpy.data.images:
    if im.name not in want or any(x in im.name.lower() for x in("displac",)): continue
    w,h=im.size
    if not w: print("RESIM bos",im.name); continue
    p=np.empty(w*h*4,np.float32); im.pixels.foreach_get(p); p=p.reshape(h,w,4); f=w//1024 if w>1024 else 1
    if w>2048: f=w//2048
    else: f=1
    if f>1: p=p[:h//f*f,:w//f*f].reshape(h//f,f,w//f,f,4).mean((1,3))
    np.save(OUT+"R_"+im.name.replace("/","_")+".npy",(np.clip(p,0,1)*255+.5).astype(np.uint8)); print("RESIM",im.name,(w,h),im.colorspace_settings.name,"alfa",p[...,3].min().round(2),p[...,:3].mean((0,1)).round(3),flush=True)
