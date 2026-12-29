"""The near trees for the browser: the wood as raw things for ince.mjs, the twigs in four finenesses by leaving out whole twigs and making those that stay larger."""
import os
import json, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
S=os.environ["KARASU_CALISMA"]; A=S+"/orman/agac/"; OUT=S+"/canli/public/yol/"; HAM=S+"/orman/agac_ham/"
from pathlib import Path
def paketle(ad,duzeyler,hatalar):
    lo=np.min([d[0].min(0) for d in duzeyler],0); hi=np.max([d[0].max(0) for d in duzeyler],0); boy=np.maximum(hi-lo,1e-6); parca=[]; yer=0; D=[]
    for (p,n,uv,tri),hata in zip(duzeyler,hatalar):
        k=len(p); no=np.zeros((k,6),np.uint16); no[:,:3]=np.round((p-lo)/boy*65535)
        t=np.abs(n).sum(1,keepdims=True); t[t==0]=1; e=n/t; a,b=e[:,0].copy(),e[:,1].copy(); al=e[:,2]<0
        a[al],b[al]=(1-np.abs(e[al,1]))*np.where(e[al,0]>=0,1,-1),(1-np.abs(e[al,0]))*np.where(e[al,1]>=0,1,-1)
        no[:,3]=np.round((a*.5+.5)*255)+256*np.round((b*.5+.5)*255); no[:,4:]=np.round(np.clip(uv,0,1)*65535)
        kisa=k<65536; u=tri.astype(np.uint16 if kisa else np.uint32).tobytes(); pad=(-len(u))%4; parca+=[no.tobytes(),u,b"\0"*pad]
        D.append({"nokta":k,"ucgen":len(tri),"yer":yer,"kisa":bool(kisa),"hata":hata}); yer+=k*12+len(u)+pad
    Path(OUT+f"e_{ad}.bin").write_bytes(b"".join(parca))
    f=Path(OUT+"esya.json"); J=json.loads(f.read_text()) if f.exists() else {}
    J[ad]={"kose":[float(v) for v in lo],"boy":[float(v) for v in boy],"duzeyler":D}; f.write_text(json.dumps(J)); print("PAKET",ad,[(d["nokta"],d["ucgen"],d["hata"]) for d in D],round(yer/1e6,2),"MB",flush=True)
def bilesen(tri,n,co=None):
    if co is not None:  # corners that lie on each other belong together
        _,b=np.unique(np.round(co*1e4).astype(np.int64),axis=0,return_inverse=True); b=b.ravel(); t=b[tri]; m=b.max()+1
    else: t=tri; m=n; b=None
    g=coo_matrix((np.ones(2*len(t)),(np.r_[t[:,0],t[:,1]],np.r_[t[:,1],t[:,2]])),shape=(m,m)); k,et=connected_components(g,directed=False); return et[t[:,0]]
def seyrelt(co,no,uv,tri,oranlar,buyut=0.92,seed=1,capa=None,enbuyuk=9,tut=0):
    """oranlar: what share of the pieces each level keeps; a piece grows about its own foot (the corner nearest to the stem) so that all of them cover as much as before."""
    c=bilesen(tri,len(co),co); ids,ic=np.unique(c,return_inverse=True); ic=ic.ravel(); K=len(ids); r=np.random.default_rng(seed).permutation(K).argsort()/K; alan=np.linalg.norm(np.cross(co[tri[:,1]]-co[tri[:,0]],co[tri[:,2]]-co[tri[:,0]]),axis=1); out=[]
    enaz=np.full((K,3),1e9); encok=np.full((K,3),-1e9); q_=np.repeat(ic,3); np.minimum.at(enaz,q_,co[tri.ravel()]); np.maximum.at(encok,q_,co[tri.ravel()]); uzan=np.linalg.norm(encok-enaz,axis=1); esik_=np.quantile(uzan,1-tut) if tut else 1e9  # the longest pieces, the stems, always stay
    own=np.zeros(len(co),np.int64); own[tri.ravel()]=np.repeat(ic,3)
    foot=np.full(K,1e9); capa_=capa(co) if capa else co[:,2]; order=np.lexsort((capa_,own)); first=np.r_[True,own[order][1:]!=own[order][:-1]]; F=np.zeros((K,3)); F[own[order][first]]=co[order][first]
    for q,cok in zip(oranlar,enbuyuk if isinstance(enbuyuk,(list,tuple)) else [enbuyuk]*len(oranlar)):
        keep=(r<q)|(uzan>=esik_) if q<1 else np.ones(K,bool); t=tri[keep[ic]]; used=np.unique(t); back=np.full(len(co),-1); back[used]=np.arange(len(used)); s=1 if q>=1 else min((1/q)**0.5*buyut,cok)
        p=F[own[used]]+(co[used]-F[own[used]])*s; out.append((p,no[used],uv[used],back[t]))
    print("  parça",K,"üçgen/parça",round(len(tri)/K,1),flush=True); return out
def tekle(co,no,uv,tri,ek=None):
    key=np.column_stack([np.round(co*1e5).astype(np.int64),np.round(uv*65535).astype(np.int64),np.round(no*60).astype(np.int64)]); _,f,b=np.unique(key,axis=0,return_index=True,return_inverse=True); return co[f],no[f],uv[f],b.ravel()[tri],f
if __name__=="__main__":
    T=[]
    for ad in ("cam_a","cam_b","cam_c","goknar_a","goknar_c"):
        z=np.load(A+ad+"_govde.npz"); co,no,uv,w,tri,gv=(z[k] for k in ("co","no","uv","w","tri","govde"))
        sapta=np.zeros(len(co),bool); sapta[tri[gv].ravel()]=True; zz=co[sapta,2]; ww=w[sapta]
        lo=np.percentile(zz[(ww>0.05)],3) if (ww>0.05).any() else 0; hi=np.percentile(zz[ww<0.95],99.5); print(ad,"kabuğa geçiş",lo.round(2),hi.round(2))
        kab=~sapta|(w>0.985); uv2=np.where(kab[:,None],0,uv-np.floor(uv)).astype(np.float32)
        # a triangle whose corners lie on both sides of a seam of the wrapped picture would show the whole of it: there it is bark already
        co,no,uv2,tri,_=tekle(co,no,uv2,tri); al=np.linalg.norm(np.cross(co[tri[:,1]]-co[tri[:,0]],co[tri[:,2]]-co[tri[:,0]]),axis=1)>1e-9; tri=tri[al]
        d=Path(HAM+ad+"_govde"); d.mkdir(parents=True,exist_ok=True); co.astype(np.float32).tofile(d/"nokta.ham"); no.astype(np.float32).tofile(d/"dik.ham"); uv2.astype(np.float32).tofile(d/"uv.ham"); tri.astype(np.uint32).tofile(d/"ucgen.ham"); T.append({"ad":ad+"_govde","ilk":0.5 if len(tri)>40000 else 0.7,"duzey":[7000,2200,600]}); print("  gövde",len(co),len(tri))
        z=np.load(A+ad+"_igne.npz"); co,no,uv,tri=(z[k] for k in ("co","no","uv","tri")); uv=np.clip(uv,0,1); r0=np.hypot(co[:,0],co[:,1])
        q=[1,0.62,0.30,0.10] if len(tri)<60000 else [0.16,0.085,0.04,0.014]; ilk=1 if len(tri)<60000 else (1/0.16)**0.5*0.92
        L=seyrelt(co,no,uv,tri,q,capa=lambda c:np.hypot(c[:,0],c[:,1])+0.0*c[:,2],enbuyuk=[min(ilk,1.5),min(ilk*1.2,1.8),min(ilk*1.6,2.3),4]); L=[tekle(*l)[:4] for l in L]; paketle(ad+"_igne",L,[0.0,0.0018,0.0040,0.0075])
    json.dump(T,open(HAM+"tarif.json","w"))
