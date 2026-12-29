"""serpme.py: single dead leaves and twigs lying loose on the wood's floor along the crawl trace and on both verges of the road: each one cut out of the scanned litter's own photograph, curled, leaning, touching the ground with its lowest point."""
import os
import json,sys,numpy as np
from PIL import Image
from scipy.ndimage import label,binary_opening,find_objects,distance_transform_edt
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import agac_ham as H
Y=S+"canli/public/yol/"; N0=S+"canli/public/n/"; H.OUT=Y; N=1024
al=lambda ad: np.asarray(Image.open(N0+f"e_yaprak_{ad}.jpg").convert("RGB")).astype(np.float32)/255
renk,bicim,mat=al("renk"),al("bicim"),al("mat"); M=binary_opening(renk.max(2)>0.09,iterations=2); et,n=label(M); kut=[]
for i,k in enumerate(find_objects(et),1):
    h,w=k[0].stop-k[0].start,k[1].stop-k[1].start; m=et[k]==i; a=int(m.sum())
    if not(2300<a<17000) or min(k[0].start,k[1].start)<3 or max(k[0].stop,k[1].stop)>2045 or h>240 or w>240: continue
    c=renk[k][m]
    if (c.min(1)>0.62).mean()>0.02 or a/(h*w)<0.24: continue
    kut.append((k,i,a/(h*w)))
J=json.load(open(N0+"esya.json"))["yaprak"]; print("YAPRAK aday",len(kut))
# how large a texel is on the ground: read from the litter's own mesh
d=J["duzeyler"][0]; h=open(N0+"e_yaprak.bin","rb").read(); x=np.frombuffer(h,np.uint16,d["nokta"]*6,d["yer"]).reshape(-1,6); p=np.array(J["kose"])+x[:,:3]/65535*np.array(J["boy"]); uv=x[:,4:]/65535*2048; t=np.frombuffer(h,np.uint16 if d["kisa"] else np.uint32,d["ucgen"]*3,d["yer"]+d["nokta"]*12).reshape(-1,3).astype(int)
e=np.linalg.norm(p[t[:,0]]-p[t[:,1]],axis=1); g=np.linalg.norm(uv[t[:,0]]-uv[t[:,1]],axis=1); ok=g>8; TEK=float(np.median(e[ok]/g[ok])); print("metre/texel",round(TEK,6))
kut.sort(key=lambda q:-(q[0][0].stop-q[0][0].start)); A,B=np.zeros((N,N,4),np.float32),np.zeros((N//2,N//2,4),np.float32); dik=np.full((N,N,3),0.5,np.float32); dik[...,2]=0.8; px=py=6; sira=0; L=[]
for k,i,dol in kut:
    h,w=k[0].stop-k[0].start,k[1].stop-k[1].start
    if px+w+6>N: px,py,sira=6,py+sira+6,0
    if py+h+6>N: break
    m=((et[k]==i)&(renk[k].min(2)<0.56)).astype(np.float32); A[py:py+h,px:px+w,:3]=renk[k]; A[py:py+h,px:px+w,3]=m; dik[py:py+h,px:px+w,:2]=bicim[k][...,:2]; dik[py:py+h,px:px+w,2]=np.clip(mat[k][...,0],0.35,1); L.append(dict(u=[px/N,(px+w)/N],v=[py/N,(py+h)/N],en=w*TEK,boy=h*TEK,cop=dol<0.42 or max(h,w)>2.6*min(h,w))); px+=w+6; sira=max(sira,h)
bos=A[...,3]<0.5; i=distance_transform_edt(bos,return_distances=False,return_indices=True); A[...,:3]=A[...,:3][tuple(i)]; dik=dik[tuple(i)]; k=dik.reshape(N//2,2,N//2,2,3).mean((1,3)); B[...,:3],B[...,3]=k,1
for son,X in (("",A),("_b",B)): (np.clip(X,0,1)*255+0.5).astype(np.uint8).tofile(Y+f"dal_serpme{son}.bin")
Image.fromarray((A[...,:3]*A[...,3:]*255).astype(np.uint8)).save(S+"ky/serpme_levha.png"); print("LEVHA",len(L),"cop",sum(l["cop"] for l in L),"en m",np.percentile([max(l["en"],l["boy"]) for l in L],[5,50,95]).round(3))
q=json.load(open(Y+"yol_yuk.json"))["yuk"]; YH=np.fromfile(Y+"yol_yuk.bin",np.int16)[:q["en"]*q["boy"]].reshape(q["boy"],q["en"])/1000
def yuk(x,y):
    a,b=(x-q["kose"][0])/q["adim"],(y-q["kose"][1])/q["adim"]; i,j=np.clip(a.astype(int),0,q["en"]-2),np.clip(b.astype(int),0,q["boy"]-2); a,b=a-i,b-j; return (YH[j,i]*(1-a)+YH[j,i+1]*a)*(1-b)+(YH[j+1,i]*(1-a)+YH[j+1,i+1]*a)*b
G=np.load(S+"orman/iz_G.npy").astype(float); C=np.load(S+"orman/tam/SURUNME_toprak.npz")["a_camur"].reshape(1496,291); Ag=cKDTree(G[...,:2].reshape(-1,2)); GZ=G[...,2].ravel(); r=np.random.default_rng(411)
W=json.load(open(Y+"yol_ham.json")); her=W["her"]; CC,T=np.array(W["C"]),np.array(W["T"])
# round the trace: thickest a stride from it, few in the wet mud itself
nt=8600; sat=np.where(r.random(nt)<0.4,r.integers(20,330,nt),r.integers(20,900,nt)); sut=np.where(r.random(nt)<0.5,r.normal(145,95,nt),r.uniform(2,288,nt)); sut=np.clip(sut,2,288).astype(int); kal=r.random(nt)>C[sat,sut]*0.86; kal&=(np.abs(sut-145)>58)|(r.random(nt)<0.30); kal&=np.load(S+"orman/iz_el.npy")[sat,sut]<r.uniform(0.15,0.9,nt); yer=[G[sat[kal],sut[kal]]+np.c_[r.uniform(-.02,.02,(kal.sum(),2)),np.zeros(kal.sum())]]
nv=10500; s=r.uniform(4,112,nv); u=r.choice((-1,1),nv)*(1.45+np.abs(r.normal(0,1.5,nv))); i=np.clip((s/her).astype(int),0,len(CC)-1); XY=np.c_[CC[i,0]-T[i,1]*u,CC[i,1]+T[i,0]*u]; dz,ii=Ag.query(XY); XY=XY[dz>0.06]; yer.append(np.c_[XY,yuk(XY[:,0],XY[:,1])]); yer=np.vstack(yer); J=json.load(open(Y+"esya.json"))["iz_bez"]; d=J["duzeyler"][0]; h=open(Y+"e_iz_bez.bin","rb").read(); p=np.array(J["kose"])+np.frombuffer(h,np.uint16,d["nokta"]*6,d["yer"]).reshape(-1,6)[:,:3]/65535*np.array(J["boy"]); da,_=cKDTree(p[:,:2]).query(yer[:,:2]); yer=yer[(da>0.075)|(r.random(len(yer))<0.06)]  # they were torn off tonight: hardly a leaf lies on them yet
print("yaprak",len(yer),"izde",int(kal.sum()))
kim=r.choice(len(L),len(yer),p=np.array([0.45 if l["cop"] else 1.0 for l in L])/sum(0.45 if l["cop"] else 1.0 for l in L)); aci=r.uniform(0,6.283,len(yer)); kivrik=r.gamma(2.0,0.10,len(yer)); yat=np.abs(r.normal(0,0.11,len(yer))); yon=r.uniform(0,6.283,len(yer)); ol=r.uniform(0.40,0.68,len(yer))
def orgu(sec,m):
    a,b=np.meshgrid(np.linspace(-.5,.5,m+1),np.linspace(-.5,.5,m+1)); a,b=a.ravel(),b.ravel(); k=np.arange((m+1)**2).reshape(m+1,m+1); t0=np.stack([k[:-1,:-1],k[:-1,1:],k[1:,1:],k[:-1,:-1],k[1:,1:],k[1:,:-1]],-1).reshape(-1,3); P,Q,U=[],[],[]
    for j in sec:
        l=L[kim[j]]; e,bo=l["en"]*ol[j],l["boy"]*ol[j]; X,Z=a*e,b*bo; kv=0 if l["cop"] else kivrik[j]; w=kv*(np.cos(yon[j])*X+np.sin(yon[j])*Z)**2/max(e,bo)*4+0.10*kv*np.abs(X*2/e)**2*e; c,s_=np.cos(yat[j]*(0.3 if l["cop"] else 1)),np.sin(yat[j]*(0.3 if l["cop"] else 1)); Zz=Z*c-w*s_; w2=Z*s_+w*c; ca,sa=np.cos(aci[j]),np.sin(aci[j]); p=np.c_[X*ca-Zz*sa,X*sa+Zz*ca,w2-w2.min()+0.002]; g_=p.reshape(m+1,m+1,3); d_=np.cross(np.gradient(g_,axis=1),np.gradient(g_,axis=0)).reshape(-1,3); d_/=np.maximum(np.linalg.norm(d_,axis=1,keepdims=True),1e-9); d_*=np.where(d_[:,2:]<0,-1,1); P.append(p+yer[j]); Q.append(d_); U.append(np.c_[l["u"][0]+(a+.5)*(l["u"][1]-l["u"][0]),l["v"][0]+(b+.5)*(l["v"][1]-l["v"][0])])
    n_=(m+1)**2; return np.vstack(P),np.vstack(Q),np.vstack(U),(t0[None]+np.arange(len(sec))[:,None,None]*n_).reshape(-1,3)
Yr=json.load(open(Y+"yerler.json"))
for ad in list(Yr):
    if ad.startswith("serpme_"): del Yr[ad]
kare=np.floor(yer[:,1]/12).astype(int); no=0
for kk in np.unique(kare):
    sec=np.flatnonzero(kare==kk)
    if len(sec)<20: continue
    H.paketle(f"serpme_{no}",[orgu(sec,3),orgu(sec,1)],[0,0.006]); Yr[f"serpme_{no}"]=[[1,0,0,0,0,1,0,0,0,0,1,0]]; no+=1
json.dump(Yr,open(Y+"yerler.json","w")); print("SERPME parca",no)
