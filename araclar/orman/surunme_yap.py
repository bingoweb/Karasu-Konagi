"""surunme_yap.py: the crawl trace at the 77th metre for the live road: its grid cut into tiles (for serit_ince.mjs) and two sheets laid along the grid:
surunme_a = lean x, y, mud, open sky; surunme_b = water depth / 0.03, litter, height over the untouched ground, how near the road's strip."""
import os
import numpy as np, json, heapq
from scipy.ndimage import gaussian_filter, map_coordinates
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; V=S+"orman/iz_v/"
z=np.load(S+"orman/tam/SURUNME_toprak.npz"); co=z["co"].astype(float)@z["m"][:3,:3].T+z["m"][:3,3]; a=np.deg2rad(-43.8); R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
n=291; g=np.c_[(co[:,:2]-[-87.3,-100])@R,co[:,2]+5.62].reshape(-1,n,3); m=g.shape[0]; camur=z["a_camur"].reshape(m,n).astype(float); yap=z["a_yaprak"].reshape(m,n).astype(float)
# which way the ground faces, from its neighbours along and across
di=np.gradient(g,axis=0); dj=np.gradient(g,axis=1); no=np.cross(di,dj); no/=np.linalg.norm(no,axis=2,keepdims=True); no*=np.sign(no[:,:,2:3]+1e-9)
# across: metres from the middle; the fine part is 1.05 cm wide, along 1.67 cm
u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(g[m//2],axis=0),axis=1))]; u-=u[n//2]; H=g[:,:,2]
# how much of the sky each place sees: the horizon in eight directions, walked in the grid itself
ac=np.zeros((m,n)); I,J=np.mgrid[0:m,0:n].astype(float); du=np.gradient(u)[None,:]
for k in range(8):
    w=k*np.pi/4; tepe=np.zeros((m,n))
    for r in (0.015,0.03,0.055,0.09,0.15,0.24): h=map_coordinates(H,[I+r*np.sin(w)/0.0167,J+r*np.cos(w)/du],order=1,mode="nearest"); tepe=np.maximum(tepe,(h-H-0.002)/r)
    ac+=1-np.sin(np.arctan(np.maximum(tepe,0)))
gok=ac/8
# water that has seeped into the holes: each hollow filled to a third of what it can hold, never deeper than two centimetres
ince=np.abs(u)<1.0; j0,j1=np.flatnonzero(ince)[[0,-1]]; h=H[:,j0:j1+1]; M,N=h.shape; dolu=np.full((M,N),np.inf); q=[]; gor=np.zeros((M,N),bool)
for i in range(M):
    for j in (0,N-1): heapq.heappush(q,(h[i,j],i,j)); dolu[i,j]=h[i,j]; gor[i,j]=True
for j in range(N):
    for i in (0,M-1):
        if not gor[i,j]: heapq.heappush(q,(h[i,j],i,j)); dolu[i,j]=h[i,j]; gor[i,j]=True
while q:
    e,i,j=heapq.heappop(q)
    for a_,b_ in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
        if 0<=a_<M and 0<=b_<N and not gor[a_,b_]: gor[a_,b_]=True; dolu[a_,b_]=max(e,h[a_,b_]); heapq.heappush(q,(dolu[a_,b_],a_,b_))
from scipy.ndimage import label, maximum
kap=dolu-h; et,k=label(kap>1e-4); en=np.r_[0,maximum(kap,et,range(1,k+1))]; der=np.maximum(kap-np.maximum(en[et]*0.55,en[et]-0.02),0)*(en[et]>0.012); su=np.zeros((m,n)); su[:,j0:j1+1]=der*np.clip(camur[:,j0:j1+1]*2,0,1)
print("cukur",k,"su tutan",int((en>0.012).sum()),"su orani iz icinde",round(float((su>0.001)[camur>0.5].mean()),3),"en derin",su.max().round(3),"gok",np.percentile(gok,[1,10,50]).round(2))
b=lambda x: np.clip(np.round(x*255),0,255).astype(np.uint8)
np.stack([b(no[:,:,0]*.5+.5),b(no[:,:,1]*.5+.5),b(camur),b(gok)],-1).tofile(Y+"surunme_a.bin")
taban=gaussian_filter(H,(40,0)); np.stack([b(su/0.03),b(yap),b((H-np.minimum.reduce([H[:,:1],H[:,-1:]]))*2+.5),b(np.ones_like(H))],-1).tofile(Y+"surunme_b.bin")
json.dump({"en":n,"boy":m,"derin":0.03,"u":[round(float(x),4) for x in u]},open(Y+"surunme.json","w"))
# beside the trace its wide outer columns are coarser than the road: where they lay over the ruts they covered them like a slab with a cut edge. There they go under the road's own strip.
from scipy.interpolate import LinearNDInterpolator
yh=json.load(open(Y+"yol_ham.json")); C=np.array(yh["C"],float)[:,:2]; Tt=np.array(yh["T"],float)[:,:2]; Tt/=np.linalg.norm(Tt,axis=1,keepdims=True); Bs=open(Y+"yol_serit.bin","rb").read(); Q=[]
for r in json.load(open(Y+"yol_serit.json")):
    if r["s"][1]<66 or r["s"][0]>92: continue
    e=r["duzeyler"][0]; Q.append(np.frombuffer(Bs,"<u2",e["nokta"]*6,e["yer"]).reshape(-1,6)[:,:3]/65535*np.array(r["boy"])+np.array(r["kose"]))
Q=np.concatenate(Q); serit=LinearNDInterpolator(Q[:,:2],Q[:,2])(g[:,:,0],g[:,:,1]); from scipy.spatial import cKDTree
_,ci=cKDTree(C).query(g[:,:,:2].reshape(-1,2)); dv=g[:,:,:2].reshape(-1,2)-C[ci]; sol=np.abs(Tt[ci,0]*dv[:,1]-Tt[ci,1]*dv[:,0]).reshape(m,n); yum=lambda x,p_,q_: (lambda k_: k_*k_*(3-2*k_))(np.clip((x-p_)/(q_-p_),0,1))
w=yum(np.abs(u)[None,:],1.02,1.30)*yum(sol,3.0,2.6)*np.isfinite(serit); alt=np.where(np.isfinite(serit),np.minimum(g[:,:,2],np.nan_to_num(serit)-0.035),g[:,:,2]); print("yolun altina inen",int((w>0.5).sum()),"nokta | en cok",round(float(((g[:,:,2]-alt)*w).max()),3),"m | dista camur",round(float(camur[:,np.abs(u)>1.02].max()),3))
g[:,:,2]+=(alt-g[:,:,2])*w; np.save(S+"orman/iz_batik.npy",w>0.02)
# tiles of 110 rows, each edge row in both neighbours
L=[]; adim=110
for t,i0 in enumerate(range(0,m-1,adim)):
    i1=min(i0+adim,m-1); s=slice(i0,i1+1); k=i1-i0+1; p=g[s].reshape(-1,3); I_,J_=np.mgrid[i0:i1+1,0:n]; uv=np.stack([(J_+.5)/n,(I_+.5)/m],-1).reshape(-1,2); q=np.arange(k*n).reshape(k,n); A,B,C,D=q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]
    T=np.concatenate([np.stack([A,B,C],-1).reshape(-1,3),np.stack([A,C,D],-1).reshape(-1,3)]); e=np.cross(p[T[:,1]]-p[T[:,0]],p[T[:,2]]-p[T[:,0]])[:,2]; T=np.where((e<0)[:,None],T[:,::-1],T)
    ad=f"z{t:02d}"; p.astype(np.float32).tofile(V+ad+"_p.ham"); no[s].reshape(-1,3).astype(np.float32).tofile(V+ad+"_n.ham"); uv.astype(np.float32).tofile(V+ad+"_uv.ham"); T.astype(np.uint32).tofile(V+ad+"_t.ham"); L.append({"ad":ad,"s":[i0,i1]})
json.dump(L,open(V+"parca.json","w")); print("parca",len(L))
# how the wood's coarse floor lies under it
from scipy.interpolate import LinearNDInterpolator
P=np.fromfile(Y+"toprak_p.bin",np.float32).reshape(-1,3); k=(np.abs(P[:,0]+24)<16)&(np.abs(P[:,1]-62)<9); f=LinearNDInterpolator(P[k,:2],P[k,2]); d=g[::20,::10,2]-f(g[::20,::10,0],g[::20,::10,1]); print("izin zemini kaba zeminden (m) yuksek: yuzdelik",np.nanpercentile(d,[1,10,50,90,99]).round(3),"kenarda",np.nanpercentile(np.r_[g[::20,0,2]-f(g[::20,0,0],g[::20,0,1]),g[::20,-1,2]-f(g[::20,-1,0],g[::20,-1,1])],[5,50,95]).round(3))
