"""ot_ver.py: the meshes of the undergrowth out of the Blender scene, one folder of raw numbers a kind. Runs in Blender with the repository's folder as its last argument; can be run again."""
import bpy,sys,json,os,numpy as np
S=os.environ["KARASU_CALISMA"]; W=sys.argv[-1]; OUT=S+"/orman/ot/"
AILE={"ot":["kuru_ot_obek_%d"%i for i in range(5)]+["kuru_ot_hasir_%d"%i for i in range(4)],"cim":["cim_%d"%i for i in range(6)],"cali":["Plane.041","Plane.001","Plane.029","Plane.036"],"yosun":["yosun_%d"%i for i in range(4)],
 "dalcik":["Aset_tree_branch_S_qjuwd_0%d_LOD0"%i for i in range(6)],"kok":["fgt_01.001","fgt_02_rep.001"],"devrik":["fallen_log_5m_PROXY.002"],"kabukcuk":["bark_debris_04_5m.004","bark_debris_04_5m.005","bark_debris_04_5m"],"ince":["branches_b_dynamesh.001","branches_b_dynamesh.003","branches_b_dynamesh.002"]}
ad={x for v in AILE.values() for x in v}
with bpy.data.libraries.load(W+"/var/kaba/sahne_kiyisiz.blend",link=True) as (a,b): b.meshes=[n for n in a.meshes if n in ad]
J={}
for aile,L in AILE.items():
    for k,name in enumerate(L):
        me=bpy.data.meshes.get(name)
        if me is None: print("OT yok",name); continue
        me.calc_loop_triangles(); n,l,t=len(me.vertices),len(me.loops),len(me.loop_triangles)
        co=np.zeros(3*n,np.float32); uv=np.zeros(2*l,np.float32); no=np.zeros(3*l,np.float32); at=np.zeros(l,np.int32); tri=np.zeros(3*t,np.int32); mi=np.zeros(t,np.int32)
        me.vertices.foreach_get("co",co); me.uv_layers[0].uv.foreach_get("vector",uv); me.corner_normals.foreach_get("vector",no); me.loops.foreach_get("vertex_index",at); me.loop_triangles.foreach_get("loops",tri); me.loop_triangles.foreach_get("material_index",mi)
        kisa=f"{aile}_{k}"; np.savez(OUT+kisa+".npz",co=co.reshape(-1,3)[at],uv=uv.reshape(-1,2),no=no.reshape(-1,3),tri=tri.reshape(-1,3),mi=mi)
        R=[]
        for m in me.materials:
            r={}
            for x in m.node_tree.nodes:
                if x.type=="TEX_IMAGE" and x.image: r[x.image.name]=bpy.path.abspath(x.image.filepath,library=x.image.library) if not x.image.packed_file else "PAKETLI"
                if x.type in("MAPPING",): r["mapping"]=[round(v,3) for v in x.inputs["Scale"].default_value]
            R.append(r)
        J[kisa]={"orgu":name,"resim":R}; c=co.reshape(-1,3); print("OT",kisa,name,t,"boy",np.ptp(c,0).round(2),"uv",uv.reshape(-1,2).min(0).round(2),uv.reshape(-1,2).max(0).round(2),flush=True)
        if k==0: print("OT  ",R)
json.dump(J,open(OUT+"ot.json","w"),indent=1)
