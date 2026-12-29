"""The road for the browser, second half: its photographs, where the trees and ferns stand, the map its fog lies by."""
import os
import json, math, shutil, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, grey_closing
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS=None
S=os.environ["KARASU_CALISMA"]; OUT=Path(S+"/canli/public/yol"); N=Path(S+"/canli/public/n"); K=Path(os.environ["KARASU_KAYNAK"])
t0=time.time(); say=lambda *a: print(*a,round(time.time()-t0,1),flush=True)
is_=sys.argv[1].split(",") if len(sys.argv)>1 else ["resim","yer","sis"]
def ac(p,boy,mod):
    im=Image.open(p)
    if im.mode.startswith("I"): a=np.asarray(im).astype(np.float32); a=a/max(a.max(),1)*255; im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    im=im.convert(mod)
    if im.size!=(boy,boy): im=im.resize((boy,boy),Image.LANCZOS)
    return np.asarray(im)[::-1]
def birak(ad,k): np.concatenate([np.ascontiguousarray(x)[None] for x in k]).tofile(OUT/ad); say(ad,len(k),k[0].shape)
if "resim" in is_:
    renk,bicim=[],[]
    for ad,c in (("forest_leaves_04","2k"),("brown_mud_03","4k"),("aerial_mud_1","8k"),("mud_forest","*k")):
        d=K/"materials"/ad; f=lambda k: next(iter(sorted(d.glob(f"{ad}_{k}_{c}.*")))); n=ac(f("nor_gl"),2048,"RGB"); r=ac(f("rough"),2048,"L")
        try: h=ac(f("disp"),2048,"L").astype(np.float32); lo,hi=np.percentile(h,[1,99]); h=np.clip((h-lo)/(hi-lo)*255,0,255).astype(np.uint8)
        except StopIteration: h=np.full((2048,2048),128,np.uint8)
        c_=ac(f("diff"),2048,"RGB"); renk.append(np.dstack([c_,np.full((2048,2048),255,np.uint8)])); bicim.append(np.dstack([n[...,0],n[...,1],h,r])); print(ad,(c_/255.0).mean((0,1)).round(3),"pürüz",(r/255).mean().round(2))
    birak("zemin_renk.bin",renk); birak("zemin_bicim.bin",bicim)
    for tur,kok,hs in (("cam","pine_tree_01","abc"),("goknar","fir_tree_01","ac")):
        d=K/"models"/kok/"textures"; f=lambda k: d/f"{kok}_{k}_2k.png"
        for h in hs: birak(f"govde_{tur}_{h}.bin",[np.dstack([ac(f(f"trunk_{h}_diff"),2048,"RGB"),ac(f(f"trunk_{h}_rough"),2048,"L")])]); birak(f"govde_{tur}_{h}_b.bin",[ac(f(f"trunk_{h}_nor_gl"),1024,"RGBA")])
        birak(f"kabuk_{tur}.bin",[np.dstack([ac(f("bark_diff"),1024,"RGB"),ac(f("bark_rough"),1024,"L")])]); n=ac(f("bark_nor_gl"),1024,"RGBA").copy(); n[...,2]=ac(f("bark_disp"),1024,"L"); birak(f"kabuk_{tur}_b.bin",[n])
        a=ac(f("twig_alpha"),2048,"L"); c=ac(f("twig_diff"),2048,"RGB").astype(np.float32); m=(a>127).astype(np.float32); w=gaussian_filter(m,6)+1e-4; w2=gaussian_filter(m,40)+1e-4
        dol=np.stack([gaussian_filter(c[...,k]*m,6)/w for k in range(3)],-1); dol2=np.stack([gaussian_filter(c[...,k]*m,40)/w2 for k in range(3)],-1); s=np.clip(w/0.02,0,1)[...,None]; dol=dol*s+dol2*(1-s)
        c=np.where(m[...,None]>0,c,dol); birak(f"dal_{tur}.bin",[np.dstack([np.clip(c,0,255).astype(np.uint8),a])]); print("  dal ortalama",(c[m>0]/255).mean(0).round(3),"dolu",m.mean().round(3))
        n=ac(f("twig_nor_gl"),1024,"RGB"); birak(f"dal_{tur}_b.bin",[np.dstack([n[...,:2],ac(f("twig_rough"),1024,"L"),ac(f("twig_mask"),1024,"L")])])
a=math.radians(-43.8); W=np.array([[math.cos(a),-math.sin(a),0,-87.3],[math.sin(a),math.cos(a),0,-100.0],[0,0,1,-5.62],[0,0,0,1]]); I=np.linalg.inv(W)
z=np.load(S+"/orman/v/ara.npz"); C=z["C"]; tr=cKDTree(C)
e=json.load(open(S+"/envanter_orman.json",encoding="utf-8"))
AD={"pine_tree_01_a":"cam_a","pine_tree_01_b":"cam_b","pine_tree_01_c":"cam_c","fir_tree_01_a":"goknar_a","fir_tree_01_b":"goknar_a","fir_tree_01_c":"goknar_c"}
def agaclar():
    out=[]
    for t in e["things"]:
        k=next((v for a_,v in AD.items() if t[2].startswith(a_)),None)
        if t[1]!="MESH" or k is None or t[4]: continue
        m=np.vstack([np.array(t[3],float).reshape(3,4),[0,0,0,1]]); m=I@m; d,i=tr.query(m[:2,3]); out.append((k,m,d,i*0.06))
    return out
if "yer" in is_:
    A=agaclar(); Y={}; say("ağaç",len(A))
    card=json.loads((N/"agac.json").read_text()); tur=[t["ad"] for t in card["turler"]]; yer=[]
    for k,m,d,s in A:
        if d<175:
            o=np.linalg.norm(m[:3,0]); kk=k if k in tur else None
            if kk: yer.append([*(round(float(v),3) for v in m[:3,3]),round(float(m[0,0]/o),5),round(float(m[1,0]/o),5),round(float(o),4),tur.index(kk)])
        if d<52:
            for p in ("govde","igne"): Y.setdefault(f"{k}_{p}",[]).append([round(float(v),5) for v in m[:3].ravel()])
    card["yerler"]=yer; (OUT/"agac.json").write_text(json.dumps(card)); say("kart",len(yer),"yakın",{k:len(v) for k,v in Y.items()})
    D=json.loads((OUT/"esya.json").read_text()); D0=json.loads((N/"esya.json").read_text()); isik={}
    for t in e["things"]:
        ad=t[2].replace("ezik","") if t[2].startswith("egrelti_ezik") else t[2]
        if t[1]=="MESH" and ad.startswith("egrelti_") and any(c.startswith("YOL") for c in t[5]):
            m=I@np.vstack([np.array(t[3],float).reshape(3,4),[0,0,0,1]]); Y.setdefault(ad,[]).append([round(float(v),5) for v in m[:3].ravel()])
    for ad in list(Y):
        if ad.startswith("egrelti"):
            if ad not in D0: print("yok",ad,len(Y.pop(ad))); continue
            D[ad]=D0[ad]; shutil.copyfile(N/f"e_{ad}.bin",OUT/f"e_{ad}.bin")
    for ad in ("fener","fener_cam","fener_kulp","fener_halka"):
        D[ad]=D0[ad]
        for f in N.glob(f"e_{ad}*"):
            if f.stem[2:].removeprefix(ad) in ("","_renk","_bicim","_mat","_isik"): shutil.copyfile(f,OUT/f.name)
    li=json.loads((N/"isiklar.json").read_text()); isik={k:v for k,v in li.items() if k.startswith("fener")}; Y["fener"]=[]
    (OUT/"esya.json").write_text(json.dumps(D)); (OUT/"yerler.json").write_text(json.dumps(Y)); (OUT/"isiklar.json").write_text(json.dumps(isik)); say("yerler",{k:len(v) for k,v in Y.items()})
    shutil.copyfile(N/"damla.bin",OUT/"damla.bin")
if "sis" in is_:
    X0,Y0,D_,w,h=-140.0,-16.0,0.5,344,416
    gx=X0+(np.arange(w)+.5)*D_; gy=Y0+(np.arange(h)+.5)*D_; GX,GY=np.meshgrid(gx,gy)
    from scipy.interpolate import LinearNDInterpolator
    L=z["land"]; q=LinearNDInterpolator(L[:,:2],L[:,2])(GX,GY); q=np.where(np.isfinite(q),q,np.nanmedian(q)).astype(np.float32)
    ii=((z["X"]-X0)/D_).astype(int); jj=((z["Y"]-Y0)/D_).astype(int); ok=(ii>=0)&(ii<w)&(jj>=0)&(jj<h); s=np.zeros((h,w)); n=np.zeros((h,w)); np.add.at(s,(jj[ok],ii[ok]),z["h"][ok]); np.add.at(n,(jj[ok],ii[ok]),1); q=np.where(n>8,s/np.maximum(n,1),q).astype(np.float32)
    dolu=gaussian_filter(grey_closing(q,size=(13,13)),1.6)
    P=np.array([[m[0,3],m[1,3]] for k,m,d,_ in agaclar() if d<110]); tac=np.zeros((h,w)); i=((P[:,0]-X0)/D_).astype(int); j=((P[:,1]-Y0)/D_).astype(int); ok=(i>=0)&(i<w)&(j>=0)&(j<h); np.add.at(tac,(j[ok],i[ok]),1/(D_*D_)); tac=gaussian_filter(tac,3.2/D_)*math.pi*3.4**2
    acik=np.exp(-0.9*tac); d,_=tr.query(np.c_[GX.ravel(),GY.ravel()]); d=d.reshape(h,w)
    np.dstack([dolu,q,acik,np.minimum(d,60)]).astype(np.float16).tofile(OUT/"yol_yer.bin"); (OUT/"yol_yer.json").write_text(json.dumps({"kose":[X0,Y0],"adim":D_,"en":w,"boy":h}))
    say("sis yeri",dolu.min().round(2),dolu.max().round(2),"açıklık",acik.mean().round(2),acik[d<3].mean().round(2),"çukur",(dolu-q)[d<3].mean().round(3))
