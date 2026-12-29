"""The undergrowth for the browser: one sheet a family (colour and what is cut out; relief and roughness), its meshes in finenesses, where each stands."""
import os
import json,sys,numpy as np
from pathlib import Path
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import agac_ham as H
O=S+"/orman/ot/"; OUT=S+"/canli/public/yol/"; J=json.load(open(O+"ot.json"))
def oku(ad): return np.load(O+"R_"+ad+".npy").astype(np.float32)/255
def kucult(a,h,w): f,g=a.shape[0]//h,a.shape[1]//w; return a[:h*f,:w*g].reshape(h,f,w,g,-1).mean((1,3))
def buyut(a,n): return a if a.shape[0]>=n else np.repeat(np.repeat(a,n//a.shape[0],0),n//a.shape[1],1)
def levha(ad,parca,n):
    """parca: per part (colour, alpha or None, normal or None, roughness or None); parts lie side by side."""
    w=n//len(parca); A=[]; B=[]
    for renk,al,nor,pur in parca:
        c=buyut(renk[...,:3],n); a=buyut(al[...,:1],n) if al is not None else np.ones((*c.shape[:2],1),np.float32)
        lin=c**2.2; q=kucult(np.concatenate([lin*np.maximum(a,1e-4),a],2),n,w); a2=q[...,3]; c2=q[...,:3]/np.maximum(a2[...,None],1e-4)
        if al is not None: bos=a2<0.25; i=distance_transform_edt(bos,return_distances=False,return_indices=True); c2=c2[tuple(i)]
        A.append(np.dstack([np.clip(c2,0,1)**(1/2.2),a2])); m=n//2
        no=kucult(buyut(nor,m),m,w//2)[...,:2] if nor is not None else np.full((m,w//2,2),0.5,np.float32); pu=kucult(buyut(pur,m),m,w//2)[...,:1] if pur is not None else np.full((m,w//2,1),0.7,np.float32); B.append(np.dstack([no,pu,np.ones((m,w//2,1))]))
    for son,X in (("",np.hstack(A)),("_b",np.hstack(B))): (np.clip(X,0,1)*255+.5).astype(np.uint8).tofile(OUT+f"dal_{ad}{son}.bin"); print("LEVHA",ad+son,X.shape)
saman=lambda c,k=0.18:np.dstack([(c[...,:3]@np.array([.3,.59,.11],np.float32))[...,None]*(1-k)*np.array([1.12,0.98,0.72],np.float32)+c[...,:3]*k])
kir=lambda a:a[...,1:2]
F2,F6="Foliage002_2K-JPG_","Foliage006_2K-JPG_"
if "resim" in sys.argv or len(sys.argv)==1:
    if "cimle" not in sys.argv: levha("ot",[(saman(oku(F2+"Color.jpg")),oku(F2+"Opacity.jpg"),None,None),(saman(oku(F6+"Color.jpg")),oku(F6+"Opacity.jpg"),None,None)],2048)
    bd=oku("grass_bermuda_01_diff"); levha("cim",[(saman(bd,0.45),np.clip((bd[...,:3].max(2,keepdims=True)-0.03)/0.10,0,1),oku("grass_bermuda_01_nor_gl"),kir(oku("grass_bermuda_01_rough")))],1024)
    levha("cali",[(oku("shrub_02_diff"),None,oku("shrub_02_nor_gl"),kir(oku("shrub_02_rough")))],2048)
    levha("yosun",[(oku("moss_01_diff.png"),oku("moss_01_alpha.png"),oku("moss_01_nor_gl.png"),oku("moss_01_rough.png"))],1024)
    levha("dalcik",[(oku("Dead_Branches_qjuwd_High_4K_BaseColor.jpg"),None,oku("Dead_Branches_qjuwd_High_4K_Normal.jpg"),oku("Dead_Branches_qjuwd_High_4K_Roughness.jpg"))],1024)
    levha("kok",[(oku(f"pine_roots_{k}_diff"),None,oku(f"pine_roots_{k}_nor_gl"),kir(oku(f"pine_roots_{k}_rough"))) for k in "ab"],2048)
    for ad,r,n in (("devrik","dead_tree_trunk_02",2048),("kabukcuk","bark_debris_01",1024),("ince","dry_branches_medium_01",1024)): levha(ad,[(oku(r+"_diff.png"),None,oku(r+"_nor_gl.png"),oku(r+"_rough.png"))],n)
KAC={"ot":2,"kok":2}; YAPRAK={"ot":[1,0.5,0.24,0.10],"cim":[1,0.42,0.17,0.06],"cali":[1,0.55,0.28,0.12],"yosun":[0.75,0.28,0.10,0.04]}; KATI={"dalcik":[1,0.35,0.12],"ince":[1,0.35,0.12],"kok":[0.16,0.05,0.012],"devrik":[0.20,0.06,0.015],"kabukcuk":[0.12,0.035,0.009]}
if "orgu" in sys.argv or len(sys.argv)==1:
    YALNIZ=[x for x in sys.argv[1:] if x in YAPRAK]
    T=[]
    for ad,q in J.items():
        aile,k=ad.rsplit("_",1)
        if YALNIZ and aile not in YALNIZ: continue
        z=np.load(O+ad+".npz"); co,no,uv,tri,mi=(z[x] for x in ("co","no","uv","tri","mi")); uv=np.clip(uv,0,1).copy(); n=KAC.get(aile,1)
        if n>1:
            hangi=np.zeros(len(co),int); hangi[tri.ravel()]=np.repeat(mi,3) if aile=="ot" else int(k); uv[:,0]=(uv[:,0]+hangi)/n
        if aile in YAPRAK:
            L=H.seyrelt(co,no,uv,tri,YAPRAK[aile],capa=lambda c:c[:,2],enbuyuk=1.3 if aile=='ot' else 1.1 if aile=='cali' else 1.5,tut=0.08 if aile=='cali' else 0); L=[H.tekle(*l)[:4] for l in L]; H.paketle(ad,L,[0.0,0.003,0.007,0.014])
        else:
            co,no,uv,tri=H.tekle(co,no,uv,tri)[:4]; d=Path(O+"ham/"+ad); d.mkdir(parents=True,exist_ok=True); co.astype(np.float32).tofile(d/"nokta.ham"); no.astype(np.float32).tofile(d/"dik.ham"); uv.astype(np.float32).tofile(d/"uv.ham"); tri.astype(np.uint32).tofile(d/"ucgen.ham"); r=KATI[aile]; T.append({"ad":ad,"ilk":r[0],"duzey":[r[1],r[2]]})
    json.dump(T,open(O+"tarif.json","w"))
if "yer" in sys.argv or len(sys.argv)==1:
    a=np.radians(-43.8); I=np.eye(4); I[:2,:2]=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]).T; I[:3,3]=I[:3,:3]@-np.array([-87.3,-100,0]); I[2,3]=5.62
    C=np.load(S+"/orman/v/ara.npz")["C"]; tr=cKDTree(C); hangi={q["orgu"]:ad for ad,q in J.items()}; Y=json.load(open(OUT+"yerler.json")); 
    for ad in J: Y[ad]=[]
    UZ={"ot":14,"cim":12,"cali":26,"yosun":9,"dalcik":8,"ince":10,"kok":9,"devrik":45,"kabukcuk":7}; say={}
    for name,m in [(t[1],t[2]) for t in json.load(open(S+"/orman/tam/otlar.json"))]+[(t[2],t[3]) for t in json.load(open(S+"/envanter_orman.json"))["things"] if t[1]=="MESH" and any(x.startswith("YOL_taban") for x in t[5])]:
        ad=hangi.get(name)
        if not ad: continue
        M=I@np.vstack([np.array(m,float).reshape(-1)[:12].reshape(3,4),[0,0,0,1]]); d,i=tr.query(M[:2,3]); aile=ad.rsplit("_",1)[0]
        if d<UZ[aile] and not (aile=='ot' and d<0.6): Y[ad].append([round(float(v),5) for v in M[:3].ravel()]); say.setdefault(aile,[]).append([d,M[2,3]-0])
    json.dump(Y,open(OUT+"yerler.json","w")); print("YER",{k:(len(v),np.round(np.percentile([x[0] for x in v],[5,50]),1).tolist()) for k,v in say.items()})
