"""The road for the browser, first half: the strip in tiles of four metres as raw grids, its two sheets (relief, sky, headlight; mud, prints, wet, water), the land round it, the heights he walks on.
uv run --with numpy --with scipy --with numba python -I -X utf8 yol_yer.py"""
import os
from pathlib import Path
import json, math, time
import numpy as np
from numba import njit, prange
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
S=os.environ["KARASU_CALISMA"]; OUT=S+"/canli/public/yol/"; HAM=S+"/orman/v/"
t0=time.time()
a=math.radians(-43.8); R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]); AT=np.array([-87.3,-100.0]); Z0=-5.62
kiyida=lambda p: (p-AT)@R
z=np.load(S+"/orman/serit.npz"); h=z["h"].astype(np.float32)-Z0; NU,NS=h.shape; D=0.02
C=kiyida(z["C"]); T=z["T"]@R
sc=np.arange(NS)*D/0.06; i0=np.clip(sc.astype(int),0,len(C)-2); f=np.clip(sc-i0,0,1)[:,None]
c=C[i0]*(1-f)+C[i0+1]*f; t=T[i0]*(1-f)+T[i0+1]*f; t/=np.linalg.norm(t,axis=1,keepdims=True)
u=np.linspace(-3,3,NU)
sol=np.c_[-t[:,1],t[:,0]]                                    # left of him, where u grows
X=c[None,:,0]+u[:,None]*sol[None,:,0]; Y=c[None,:,1]+u[:,None]*sol[None,:,1]
su=z["su"].astype(np.float32)-Z0; der=np.where(np.isfinite(su),np.maximum(su-h,0),0).astype(np.float32)
top=np.where(der>0,su,h)                                    # what the light meets: the water or the mud
# the relief as a direction, out of slopes along the strip and across it
gs=np.gradient(h,D,axis=1); gu=np.gradient(h,D,axis=0)
nx=-(gs*t[None,:,0]+gu*sol[None,:,0]); ny=-(gs*t[None,:,1]+gu*sol[None,:,1]); l=np.sqrt(nx*nx+ny*ny+1); nx/=l; ny/=l
# the land
g=np.load(S+"/orman/tam/ZEMIN_orman.npz"); co=g["co"]@g["m"][:3,:3].T+g["m"][:3,3]; q=kiyida(co[:,:2]); land=np.c_[q,co[:,2]-Z0].astype(np.float32); tri=g["tri"]
# how high everything lies, five centimetres a point where the headlight can reach, for shadows
GX,GY,GD=-62.0,-14.0,0.05; gw,gh=int((18-GX)/GD),int((132-GY)/GD)
near=(land[:,0]>GX-6)&(land[:,0]<24)&(land[:,1]>GY-6)&(land[:,1]<138)
lin=LinearNDInterpolator(land[near][:,:2],land[near][:,2])
cx=GX+(np.arange(0,gw,8)+0.5)*GD; cy=GY+(np.arange(0,gh,8)+0.5)*GD
co_=lin(*np.meshgrid(cx,cy)).astype(np.float32); co_=np.where(np.isfinite(co_),co_,np.nanmin(co_))
from scipy.ndimage import zoom
yer=zoom(co_,8,order=1)[:gh,:gw]
if yer.shape!=(gh,gw): yer=np.pad(yer,((0,gh-yer.shape[0]),(0,gw-yer.shape[1])),mode="edge")
gi=((X-GX)/GD).astype(int); gj=((Y-GY)/GD).astype(int); ok=(gi>=0)&(gi<gw)&(gj>=0)&(gj<gh)&(np.abs(u)[:,None]<2.9)
tp=np.zeros((gh,gw)); wt=np.zeros((gh,gw)); np.add.at(tp,(gj[ok],gi[ok]),top[ok]); np.add.at(wt,(gj[ok],gi[ok]),1); yer=np.where(wt>0,tp/np.maximum(wt,1),yer).astype(np.float32)
print("yer",yer.shape,round(time.time()-t0,1),flush=True)
L=np.array([-0.55,-10.5,0.78]); LR=0.07
@njit(parallel=True,fastmath=True)
def gorur(X,Y,H,yer,gx,gy,gd,lx,ly,lz,lr,ymax):
    n,m=H.shape; out=np.ones((n,m),np.float32); gh,gw=yer.shape
    for j in prange(m):
        for i in range(n):
            x=X[i,j]; y=Y[i,j]; zz=H[i,j]+0.003
            if y>ymax or y<ly+1: continue
            dx=lx-x; dy=ly-y; uz=math.sqrt(dx*dx+dy*dy); dz=(lz-zz)/uz; dx/=uz; dy/=uz; a=0.05; v=1.0
            while a<uz-0.5:
                fx=(x+dx*a-gx)/gd-0.5; fy=(y+dy*a-gy)/gd-0.5; i0=int(fx); j0=int(fy)
                if i0<0 or j0<0 or i0>=gw-1 or j0>=gh-1: break
                fx-=i0; fy-=j0; q=(yer[j0,i0]*(1-fx)+yer[j0,i0+1]*fx)*(1-fy)+(yer[j0+1,i0]*(1-fx)+yer[j0+1,i0+1]*fx)*fy
                r=lr*a/uz+0.0015; w=(zz+dz*a+r-q)/(2*r)
                if w<v:
                    v=w
                    if v<=0: v=0.0; break
                a+=min(0.03+a*0.03,0.25)
            out[i,j]=v
    return out
far=gorur(X,Y,top.astype(np.float64),yer,GX,GY,GD,L[0],L[1],L[2],LR,128.0)
print("far",far.mean().round(3),[far[:,int(s/D):int((s+10)/D)].mean().round(3) for s in range(10,130,10)],round(time.time()-t0,1),flush=True)
@njit(parallel=True,fastmath=True)
def gokyuzu(H,d):
    n,m=H.shape; out=np.ones((n,m),np.float32); A=[(math.cos(k*math.pi/6),math.sin(k*math.pi/6)) for k in range(12)]; K=(1.0,2.0,3.5,6.0,10.0,17.0,28.0)
    for j in prange(m):
        for i in range(n):
            top=0.0
            for (a,b) in A:
                e=0.0
                for k in K:
                    p=int(round(i+a*k)); q=int(round(j+b*k))
                    if p<0 or q<0 or p>=n or q>=m: break
                    e=max(e,(H[p,q]-H[i,j])/(k*d))
                top+=1-e*e/(1+e*e)
            out[i,j]=top/12
    return out
gok=gokyuzu(top.astype(np.float32),D); print("gok",gok.min().round(2),gok.mean().round(3),round(time.time()-t0,1),flush=True)
# two sheets, the strip folded in two columns
ROW=NS//2; W,HH=608,(ROW+3)//4*4
def yaz(ad,k):
    im=np.zeros((HH,W,4),np.uint8)
    for s in (0,1):
        b=np.stack([v[:,s*ROW:(s+1)*ROW] for v in k],-1).transpose(1,0,2); b=np.clip(np.round(b*255),0,255).astype(np.uint8); b=np.pad(b,((0,HH-ROW),(1,2),(0,0)),mode="edge"); im[:,s*304:s*304+304]=b
    im.tofile(OUT+ad)
yaz("yol_a.bin",[nx*0.5+0.5,ny*0.5+0.5,far,gok]); yaz("yol_b.bin",[z["camur"],z["iz"],z["islak"],np.clip(der/0.12,0,1)])
yaz("yol_c.bin",[z["kenar"],np.where(der>0,1.0,0.0),np.clip((h-gaussian_filter(h,12))/0.2+0.5,0,1),np.ones_like(h)])
Path(os.environ["KARASU_CALISMA"] + "/orman/yol_c_kare.bin").unlink(missing_ok=True)  # maske_yumusat.py must take its clean copy anew
# tiles: four metres along, all six across
PAR=200; parca=[]; ham=[]
for k in range((NS-1)//PAR):
    s=np.arange(k*PAR,min((k+1)*PAR,NS-1)+1)
    if s[-1]>=2*ROW: s=s[s<2*ROW]
    x,y,zz=X[:,s],Y[:,s],h[:,s]; col=(k*PAR)//ROW
    # a tile that crosses from one column of the sheet into the other is cut there
    for a_,b_ in ([(s[0],s[-1])] if s[-1]//ROW==s[0]//ROW or s[-1]==ROW else [(s[0],ROW-1),(ROW-1,s[-1])]):
        ss=np.arange(a_,b_+1); kol=min((a_+1)//ROW,1) if a_==ROW-1 else a_//ROW
        x,y,zz=X[:,ss],Y[:,ss],top[:,ss]; n,m=x.shape
        uu=(kol*304+1.5+np.arange(NU))[:,None]/W*np.ones((1,m)); vv=((ss-kol*ROW)+0.5)[None,:]/HH*np.ones((n,1))
        idx=np.arange(n*m).reshape(n,m); A,B_,C_,E=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]
        T_=np.concatenate([np.stack([A,E,B_],-1).reshape(-1,3),np.stack([B_,E,C_],-1).reshape(-1,3)])
        P=np.stack([x,y,zz],-1).reshape(-1,3).astype(np.float32); d=np.cross(P[T_[0,1]]-P[T_[0,0]],P[T_[0,2]]-P[T_[0,0]])[2]
        if d<0: T_=T_[:,[0,2,1]]
        N=np.stack([nx[:,ss],ny[:,ss]],-1).reshape(-1,2)
        ad=f"y{len(parca):02d}"; P.tofile(HAM+ad+"_p.ham"); np.stack([uu,vv],-1).reshape(-1,2).astype(np.float32).tofile(HAM+ad+"_uv.ham"); T_.astype(np.uint32).tofile(HAM+ad+"_t.ham"); np.c_[N,np.sqrt(np.maximum(1-(N**2).sum(1),0))].astype(np.float32).tofile(HAM+ad+"_n.ham")
        parca.append({"ad":ad,"n":n,"m":m,"s":[float(ss[0]*D),float(ss[-1]*D)]})
json.dump(parca,open(HAM+"parca.json","w"))
# the land within ninety metres of the road, in tiles of thirty metres
yol=C[::50]; from scipy.spatial import cKDTree
dd,_=cKDTree(yol).query(land[:,:2]); al=(dd[tri]<85).all(1); tr=tri[al]; v=land[tr]; dn=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); tr=np.where((dn[:,2]<0)[:,None],tr[:,[0,2,1]],tr)
fn=np.cross(land[tr[:,1]]-land[tr[:,0]],land[tr[:,2]]-land[tr[:,0]]); vn=np.zeros_like(land); [np.add.at(vn,tr[:,k],fn) for k in range(3)]; vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9)
used=np.unique(tr); back=np.full(len(land),-1); back[used]=np.arange(len(used))
land[used].astype(np.float32).tofile(OUT+"toprak_p.bin"); vn[used].astype(np.float32).tofile(OUT+"toprak_n.bin"); back[tr].astype(np.uint32).tofile(OUT+"toprak_t.bin")
np.savez(HAM+"ara.npz",yer=yer,land=land[used],ltri=back[tr],C=C,T=T,X=X[::2,::2].astype(np.float32),Y=Y[::2,::2].astype(np.float32),h=h[::2,::2])
json.dump({"en":W,"boy":HH,"satir":ROW,"adim":D,"yari":3.0,"derin":0.12,"uzun":float((NS-1)*D),"C":np.round(C[::10],3).tolist(),"T":np.round(T[::10],4).tolist(),"her":0.6,"toprak":[len(used),len(tr)]},open(OUT+"yol_ham.json","w"))
print("YOL",len(parca),"toprak",len(used),len(tr),round(time.time()-t0,1))
