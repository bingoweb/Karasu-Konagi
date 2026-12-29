"""dis_toprak.py: the wood's floor ended 86 m from the road while its trees went on: their feet hung in the fog. A wide coarse floor goes on under them, laid through the trees' own feet and the edge of the near floor. Works from the copies in once2220/, so it can be run again."""
import os
import json,numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; O=S+"orman/once2220/"
p=np.fromfile(O+"toprak_p.bin",np.float32).reshape(-1,3); n=np.fromfile(O+"toprak_n.bin",np.float32).reshape(-1,3); t=np.fromfile(O+"toprak_t.bin",np.uint32).reshape(-1,3); print(len(p),len(n),len(t),"n boy",np.linalg.norm(n,axis=1).mean().round(3))
e=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]].astype(np.int64),1); u,k=np.unique(e,axis=0,return_counts=True); kenar=np.unique(u[k==1]); print("kenar nokta",len(kenar))
m=(p[t[:,0]]+p[t[:,1]]+p[t[:,2]])/3; T=cKDTree(m[:,:2]); a,b,c=(p[t[:,i]].astype(float) for i in range(3))
def z(q):
    _,i=T.query(q,k=40); o=np.full(len(q),np.nan)
    for j in range(40):
        g=i[:,j]; A,B,C=a[g,:2],b[g,:2],c[g,:2]; d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1]); d[np.abs(d)<1e-9]=1e-9; r=((q[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(q[:,1]-A[:,1]))/d; v=((B[:,0]-A[:,0])*(q[:,1]-A[:,1])-(q[:,0]-A[:,0])*(B[:,1]-A[:,1]))/d; ic=(r>=-1e-4)&(v>=-1e-4)&(r+v<=1.0001)&np.isnan(o); o[ic]=(a[g,2]*(1-r-v)+b[g,2]*r+c[g,2]*v)[ic]
    return o
AG=np.array([x[:3] for x in json.load(open(Y+"agac.json"))["yerler"]],float); hz=z(AG[:,:2]); dis=np.isnan(hz); K=np.r_[np.c_[AG[dis,:2],AG[dis,2]+0.24],p[kenar][:,:3]].astype(float); KT=cKDTree(K[:,:2]); X=np.arange(-250,156,5.0); YY=np.arange(-40,350,5.0); gx,gy=np.meshgrid(X,YY); q=np.c_[gx.ravel(),gy.ravel()]
d,i=KT.query(q,k=10); w=1/np.maximum(d,0.5)**2.2; h=(K[i,2]*w).sum(1)/w.sum(1); ic=~np.isnan(z(q)); di,_=cKDTree(p[kenar][:,:2]).query(q); h[ic]=z(q[ic])-np.clip(di[ic]*0.12,0.05,1.2); tut=~(ic&(di>11))&~((q[:,1]<2)&(q[:,0]>-80)); G=h.reshape(gx.shape)
hx,hy=np.gradient(G,5.0,axis=1),np.gradient(G,5.0,axis=0); N=np.dstack([-hx,-hy,np.ones_like(G)]); N/=np.linalg.norm(N,axis=2,keepdims=True); no=np.arange(len(q)).reshape(gx.shape); f=np.stack([no[:-1,:-1],no[:-1,1:],no[1:,1:],no[:-1,:-1],no[1:,1:],no[1:,:-1]],-1).reshape(-1,3); f=f[tut[f].all(1)]; kul=np.unique(f); yeni=np.full(len(q),-1); yeni[kul]=np.arange(len(kul)); P=np.r_[p,np.c_[q,h][kul].astype(np.float32)]; NN=np.r_[n,N.reshape(-1,3)[kul].astype(np.float32)]; TT=np.r_[t,(yeni[f]+len(p)).astype(np.uint32)]
P.astype(np.float32).tofile(Y+"toprak_p.bin"); NN.astype(np.float32).tofile(Y+"toprak_n.bin"); TT.astype(np.uint32).tofile(Y+"toprak_t.bin"); s=np.cross(b-a,c-a)[:,2]; print("DIS nokta",len(kul),"ucgen",len(f),"yon",np.sign(s).mean().round(2))
q=AG[dis,:2]; ix=(q[:,0]+250)/5; iy=(q[:,1]+40)/5; j=(ix>=0)&(iy>=0)&(ix<G.shape[1]-1)&(iy<G.shape[0]-1); x0,y0=ix[j].astype(int),iy[j].astype(int); fx,fy=ix[j]-x0,iy[j]-y0; g=(G[y0,x0]*(1-fx)+G[y0,x0+1]*fx)*(1-fy)+(G[y0+1,x0]*(1-fx)+G[y0+1,x0+1]*fx)*fy; print("dis agac kok-toprak",int(j.sum()),"/",int(dis.sum()),np.percentile(AG[dis,2][j]-g,[0,5,50,95,100]).round(2))
np.savez(S+"orman/dis_toprak.npz",G=G)
# bracken goes on over the rise where the near one ended
L=json.load(open(Y+"yerler.json")); eski=L.pop("_uzak2",None)
if eski:
    for ad,x in eski.items(): L[ad]=[v for v in L[ad] if tuple(v[k] for k in (3,7)) not in {tuple(w) for w in x}]
r=np.random.default_rng(5); E=np.array([[v[-9],v[-5]] for ad,l in L.items() if ad.startswith("egrelti_") for v in l]); ET=cKDTree(E); W=json.load(open(Y+"yol_ham.json")); CC=cKDTree(np.array(W["C"])[:,:2]); say={}; kac=0
q=np.c_[r.uniform(-104,-44,9000),r.uniform(4,100,9000)]; dy,_=CC.query(q); de,_=ET.query(q); q=q[(dy>14)&(de>1.3)]; hh=z(q); q=q[~np.isnan(hh)]; hh=hh[~np.isnan(hh)]; al=[]
for x,h_ in zip(q,hh):
    if len(al)>=900: break
    if al and np.min(np.hypot(*(np.array(al)-x).T))<1.25: continue
    al.append(x); ad=f"egrelti_0_{r.integers(0,8)}"; o=float(r.uniform(0.9,1.45)); aa=r.uniform(0,6.283); co,si=np.cos(aa)*o,np.sin(aa)*o; L[ad].append([round(float(v),4) for v in (co,-si,0,x[0],si,co,0,x[1],0,0,o,h_-0.02)]); say.setdefault(ad,[]).append([round(float(x[0]),4),round(float(x[1]),4)])
L["_uzak2"]=say; json.dump(L,open(Y+"yerler.json","w")); print("UZAK2",len(al))
