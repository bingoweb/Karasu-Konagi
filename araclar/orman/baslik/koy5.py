"""koy5.py: the one bonnet as the photograph itself: its mouth always turns to him, so he only ever sees it from the front: the picture lies on a net that has the bonnet's own depth, cut free of its ground thread by thread; its cord and knot are cut out of the photograph of the ropes."""
import os
import json,sys,numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as nd
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import agac_ham as H
Y=S+"canli/public/yol/"; B_=S+"orman/baslik/"; N=2048; KOK_=np.array([-5.283,47.587,5.259]); TEPE=4.085; yum=lambda x,a,b: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
# 1. the photograph, free of its grey ground
f=np.asarray(Image.open(S+"higgs/c/baslik_on.png").convert("RGB")).astype(np.float32); yy,xx=np.mgrid[0:N,0:N].astype(np.float32)/N; k=np.zeros((N,N),bool); k[:180,:300]=k[:180,1800:]=k[1500:,600:1350]=k[1800:,:330]=k[1000:,1850:]=k[:1000,:200]=True
A_=np.stack([np.ones(N*N),xx.ravel(),yy.ravel(),(xx*yy).ravel()],-1); ks=np.flatnonzero(k.ravel())[::37]; zem=np.stack([(A_@np.linalg.lstsq(A_[ks],f[...,c].ravel()[ks],rcond=None)[0]).reshape(N,N) for c in range(3)],-1)
fark=np.abs(f-zem).max(-1); fy=nd.gaussian_filter(fark,0.7); alt=fy<11; et,n=nd.label(alt); sinir=np.unique(np.r_[et[0],et[-1,:300],et[:,0],et[:,-1]]); dis=np.isin(et,sinir[sinir>0]); uz=nd.distance_transform_edt(~dis); buy=np.bincount(et.ravel()); delik=(buy>25)[et]&alt&~dis&(uz<46); acik=dis|delik; yakin=nd.distance_transform_edt(~acik)
al=np.where(yakin<7,yum(fy,9,24),1.0); al[acik]=np.minimum(al[acik],yum(fy[acik],9,24)); al=np.where(yakin>=7,1,al); et2,n2=nd.label(al>0.3); b2=np.bincount(et2.ravel()); b2[0]=0; al=np.where((et2==b2.argmax())|(nd.binary_dilation(et2==b2.argmax(),iterations=3)),al,0)
r=f/255; r=np.where(al[...,None]>0.05,(r-(1-al[...,None])*zem/255)/np.maximum(al[...,None],0.25),r).clip(0,1); print("dolu",round(float((al>0.5).mean()),3),"dantel deligi",int(delik.sum()))
# 2. its depth, from the solid model made after the same picture
D=np.load(B_+"derin5.npy"); m_=0.245/500; ok=np.isfinite(D); col=lambda c:67+(c-253)*(446-67)/(1790-253); row=lambda q:4+(q-12)*490/2035
i=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); D=nd.median_filter(D[tuple(i)],5); P0=[(268,305),(300,285),(350,264),(400,247),(450,228),(500,212),(540,212),(590,222),(625,246),(640,290),(680,312),(698,355),(733,387),(750,430),(756,490),(748,540),(738,590),(722,628),(690,642),(620,655),(540,663),(460,657),(380,650),(300,640),(245,626),(225,600),(200,560),(186,500),(182,450),(202,400),(232,350)]
cok=Image.new("L",(N,N),0); ImageDraw.Draw(cok).polygon([(x*N/1000,y*N/1000) for x,y in P0],fill=255); cok=np.asarray(cok).astype(np.float32)/255
gri=np.stack([row(np.arange(N)),],0)[0]; G=lambda a,s: nd.map_coordinates(a,np.meshgrid(row(np.arange(0,N,s)),col(np.arange(0,N,s)),indexing="ij"),order=1,mode="nearest"); Db=G(D,2); ic=cok[::2,::2]*(Db>-0.052); ic=nd.binary_opening(ic>0.5,iterations=2).astype(np.float32); print("ic payi",round(float(ic.mean()),3),"ic derinlik",np.percentile(Db[ic>0.5],[5,50,95]).round(3),"disin",np.percentile(Db[(ic<0.5)&(al[::2,::2]>0.5)],[5,50,95]).round(3))
def duzle(w,sg): return nd.gaussian_filter(Db*w,sg)/np.maximum(nd.gaussian_filter(w,sg),1e-4)
gor=(al[::2,::2]>0.4).astype(np.float32); dsy=duzle(gor*(1-ic)+1e-5,7); icy=duzle(ic+1e-5,9); icy=-0.050+(icy+0.050)*0.42; HF=np.where(nd.gaussian_filter(ic,1.2)>0.5,icy,dsy)
# 3. the picture: bleached linen, the hollow swallowed by the dark
kenar=nd.distance_transform_edt(ic>0.5)*2/N; kar=1-(1-0.02)*yum(kenar,-0.01,0.068); kar=np.minimum(kar,np.where(ic>0.5,0.24,1)); kar=nd.gaussian_filter(kar,2.5); kar=np.asarray(Image.fromarray(kar.astype(np.float32)).resize((N,N),Image.BILINEAR)); mavi=nd.binary_opening((r[...,2]>r[...,0]*1.25)&(xx<0.24)&(yy>0.28)&(yy<0.38),iterations=2); mavi=nd.binary_closing(mavi,iterations=12)
L=r.mean(-1,keepdims=True); r2=np.where(mavi[...,None],r*np.array([1.15,1.45,1.75]),(L+(r-L)*0.36)*np.array([0.985,1.0,1.035]))*(kar**(1/2.2))[...,None]
# 4. the ropes: a straight length of it, made endless, and a knot with its two loose ends
R=np.asarray(Image.open(os.environ["KARASU_KAYNAK"] + "/resim_uretim/halatlar.png").convert("RGB")).astype(np.float32)/255; q=2720/700
def kes(a):
    y=a[...,1]-np.maximum(a[...,0],a[...,2]); al_=1-np.clip((y-0.03)/0.16,0,1); c=a.copy(); c[...,1]=np.minimum(c[...,1],c[...,0]*0.55+c[...,2]*0.45+0.02); return c,al_
x0,x1=int(150*q),int(440*q); c,a_=kes(R[int(308*q):int(346*q),x0:x1]); a_[a_<0.1]=0; ys=np.arange(a_.shape[0])[:,None]; w=np.where(a_>0.6,a_,0); et3,_=nd.label(w>0); w=np.where(et3==np.bincount(et3.ravel())[1:].argmax()+1,w,0); or_=nd.gaussian_filter1d((w*ys).sum(0)/np.maximum(w.sum(0),1),12); print("ip kalinligi",round(float(w.sum(0).mean()),1),"px"); YAR=20
def duz(X): v=np.linspace(-YAR,YAR,64); return np.stack([nd.map_coordinates(X,[np.interp(np.arange(X.shape[1]),np.arange(len(or_)),or_)+vv,np.arange(X.shape[1])],order=1,mode="nearest") for vv in v],1)
ip=np.dstack([duz(c[...,j]) for j in range(3)]+[duz(a_)]); g=ip[...,:3].mean(-1); g=g-nd.gaussian_filter(g,(20,0)); pen=60; en=max(range(700,len(ip)-pen-2),key=lambda s:float((g[:pen,16:48]*g[s:s+pen,16:48]).sum())); w_=np.linspace(0,1,pen)[:,None,None]; ip2=ip[:en].copy(); ip2[:pen]=ip[en:en+pen]*(1-w_)+ip[:pen]*w_; print("ip boyu",en,"px")
OLC=5.4; MM=N/0.2508/1000; ipL=en/OLC/1000; ip_h=2000; ip3=np.dstack([np.asarray(Image.fromarray(ip2[...,j].astype(np.float32)).resize((72,ip_h),Image.LANCZOS)) for j in range(4)])
X0,X1,Y0,Y1=int(214*q),int(284*q),int(266*q),int(305*q); c,a_=kes(R[Y0:Y1,X0:X1]); s_=1400/(135*q); od=[(0,215),(250,215),(455,205),(485,235),(470,250),(380,290),(330,315),(240,318),(180,322),(0,335)]; sil=Image.new("L",(X1-X0,Y1-Y0),0); ImageDraw.Draw(sil).polygon([(x/s_-(214-205)*q,y/s_-(266-262)*q) for x,y in od],fill=1); a_=a_*(1-nd.gaussian_filter(np.asarray(sil).astype(np.float32),0.8)); a_[a_<0.12]=0; et4,_=nd.label(a_>0.12); b4=np.bincount(et4.ravel()); b4[0]=0; a_=np.where(et4==b4.argmax(),a_,0)
dg=np.dstack([np.rot90(np.dstack([c,a_])[...,j],1) for j in range(4)]); dg_mm=(dg.shape[1]/OLC/1000,dg.shape[0]/OLC/1000); dh=int(dg.shape[0]*2.2); dw=int(dg.shape[1]*2.2); dg=np.dstack([np.asarray(Image.fromarray(dg[...,j].astype(np.float32)).resize((dw,dh),Image.LANCZOS)) for j in range(4)]).clip(0,1); bag_y=(X1-(258)*q)/(X1-X0); print("dugum",dg.shape,"metre",np.round(dg_mm,4),"merkez",round(bag_y,2))
# 5. one sheet: the bonnet at the left, the rope, the knot
SOL=240; W_=1570; sh=np.zeros((N,N,4),np.float32); sh[:,:W_,:3]=r2[:,SOL:SOL+W_]; sh[:,:W_,3]=al[:,SOL:SOL+W_]; ix=1590; ip_t=lambda a: (a.mean(-1,keepdims=True)*0.62+a*0.38)*np.array([1.06,1.05,1.02]); sh[24:24+ip_h,ix:ix+72,:3]=ip_t(ip3[...,:3]); sh[24:24+ip_h,ix:ix+72,3]=ip3[...,3]; sh[:24,ix:ix+72]=sh[24:25,ix:ix+72]; sh[24+ip_h:,ix:ix+72]=sh[23+ip_h:24+ip_h,ix:ix+72]; kx,ky=1690,60; assert kx+dw<N; sh[ky:ky+dh,kx:kx+dw,:3]=ip_t(dg[...,:3]); sh[ky:ky+dh,kx:kx+dw,3]=dg[...,3]
sh=sh.clip(0,1); bos=sh[...,3]<0.35; i=nd.distance_transform_edt(bos,return_distances=False,return_indices=True); renk=sh[...,:3][tuple(i)]; Lu=renk@np.array([0.3,0.59,0.11],np.float32); Lk=Lu/np.maximum(nd.gaussian_filter(Lu,30),0.04); yuk=(nd.gaussian_filter(Lk,0.9)-nd.gaussian_filter(Lk,16))*0.5; gy,gx=np.gradient(yuk); KAB=4.0
ALT=N//2; dik=np.dstack([-gx,-gy])*KAB; kk=dik.reshape(ALT,2,ALT,2,2).mean((1,3)); BB=np.zeros((ALT,ALT,4),np.float32); BB[...,:2]=np.clip(kk,-0.8,0.8)*0.5+0.5; ms=np.zeros((N,N),bool); ms[:,:W_]=nd.binary_dilation(mavi,iterations=2)[:,SOL:SOL+W_]; BB[...,2]=np.where(ms[::2,::2],0.10,0.95); BB[...,3]=1
for son,X in (("",np.dstack([renk,sh[...,3]])),("_b",BB)): (np.clip(X,0,1)*255+0.5).astype(np.uint8).tofile(Y+f"dal_baslik{son}.bin")
Image.fromarray((np.clip(renk*sh[...,3:]+np.array([0.1,0.35,0.15])*(1-sh[...,3:]),0,1)*255).astype(np.uint8)).resize((1400,1400)).save(S+"ky/levha5.png")
# 6. the net
XK=(col(1003)*m_-0.1225); yk=float(dsy[int(30/2),int(1003/2)]); print("tepe x",round(XK,4),"y",round(yk,3))
def konum(px,py):  # a place of the photograph (its pixels) in the bonnet's own metres
    X=col(px)*m_-0.1225; Z=0.004-row(py)*m_; Yy=nd.map_coordinates(HF,[py/2,px/2],order=1,mode="nearest"); cek=np.exp(-((X-XK)/0.011)**2)*yum(Z,-0.040,-0.002); return np.stack([X+(XK-X)*cek*0.35,Yy,Z+0.015*cek],-1)
def orgu(ad):
    g=np.arange(0,N+1,ad); g=np.minimum(g,N-1); gx_=g[(g>=SOL)&(g<SOL+W_)]; PX,PY=np.meshgrid(gx_,g); p=konum(PX.ravel().astype(float),PY.ravel().astype(float)); sp=min(ad,8); hf=nd.gaussian_filter(HF,1.5); e=4.0; o_=konum(PX.ravel()+e,PY.ravel()+0.0)-konum(PX.ravel()-e,PY.ravel()+0.0); d_=konum(PX.ravel()+0.0,PY.ravel()+e)-konum(PX.ravel()+0.0,PY.ravel()-e); no=np.cross(d_,o_); no/=np.maximum(np.linalg.norm(no,axis=1,keepdims=True),1e-12); no*=np.where(no[:,1:2]>0,-1,1)
    uv=np.stack([(PX.ravel()-SOL+0.5)/N,(PY.ravel()+0.5)/N],-1); n_x=len(gx_); q_=np.arange(len(p)).reshape(-1,n_x); amax=nd.maximum_filter(al,size=ad+3); C=np.minimum(PY[:-1,:-1]+ad//2,N-1),np.minimum(PX[:-1,:-1]+ad//2,N-1); var=(amax[C]>0.25).ravel(); a,b,c_,d2=(z.ravel()[var] for z in (q_[:-1,:-1],q_[:-1,1:],q_[1:,1:],q_[1:,:-1])); t=np.r_[np.c_[a,d2,c_],np.c_[a,c_,b]]
    return p,no,uv,t
def serit(alt,ust,yari,u0,u1,v0,v1,bolme,sis=0.0):
    """A flat piece that bulges toward him, from a place below to a place above."""
    n1=bolme+1; w=np.linspace(0,1,n1); P_=[];Nn=[];U=[]
    for k_,j in enumerate((-1,-0.5,0,0.5,1)): P_.append(alt+(ust-alt)*w[:,None]+np.array([yari*j,-sis*(1-j*j),0])); nn=np.array([0.85*j,-1,0]); Nn.append(np.tile(nn/np.linalg.norm(nn),(n1,1))); U.append(np.c_[np.full(n1,u0+(u1-u0)*(j+1)/2),v1+(v0-v1)*w])
    i_=np.arange(bolme); t=np.concatenate([np.r_[np.c_[a*n1+i_,(a+1)*n1+i_,(a+1)*n1+i_+1],np.c_[a*n1+i_,(a+1)*n1+i_+1,a*n1+i_+1]] for a in range(4)]); return np.vstack(P_),np.vstack(Nn),np.vstack(U),t
def topla(L_):
    b=0; o=[[],[],[],[]]
    for p,n_,u,t in L_: o[0].append(p); o[1].append(n_); o[2].append(u); o[3].append(t+b); b+=len(p)
    return [np.concatenate(x) for x in o]
Ds,Os=[],[]; zt=float(konum(np.array([1003.0]),np.array([20.0]))[0,2]); boyD=dg_mm[1]; kz=zt+0.002; dy=yk-0.006  # the knot sits on the gathered peak, its loose ends hang down over it
ust_=KOK_[2]-TEPE
for ad,bl in ((8,3),(16,2),(36,1),(80,1)):
    L_=[orgu(ad)]; alt_z=kz-(1-bag_y)*0-boyD*(1-0)*(bag_y*0+ (1-bag_y)) ; dug_ust=alt_z+boyD
    L_.append(serit(np.array([XK,dy,alt_z]),np.array([XK,dy,dug_ust]),dg_mm[0]/2,kx/N,(kx+dw)/N,ky/N,(ky+dh)/N,4 if ad<30 else 1,0.004)); z=dug_ust-0.004; tp=np.array([0,0,ust_]); al_=np.array([XK,dy,0.0])
    while z<ust_-1e-4:
        z2=min(z+ipL,ust_); g1,g2=[al_*(1-(zz-dug_ust)/(ust_-dug_ust))*np.array([1,1,0])+np.array([0,0,zz]) for zz in (z,z2)]; L_.append(serit(g1,g2,YAR/OLC/1000,(ix+0.5)/N,(ix+71.5)/N,(24+ip_h*(1-(z2-z)/ipL))/N,(24+ip_h)/N,bl,0.002)); z=z2
    p,n_,u,t=topla(L_); p=p.copy(); p[:,2]+=TEPE-KOK_[2]; Ds.append((p+KOK_,n_,u,t)); Os.append(np.tile(np.r_[KOK_,-np.pi/2].astype(np.float32),(len(p),1)))
H.OUT=Y; H.paketle("dilek_baslik",Ds,[0,0.0008,0.003,0.012]); Path(Y+"e_dilek_baslik_orta.bin").write_bytes(np.concatenate(Os).tobytes()); print("orta",sum(len(o) for o in Os)*16,"dugum z",round(kz,4))
