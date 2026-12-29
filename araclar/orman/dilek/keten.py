"""keten.py: the strips the crawler has torn from its shroud: eight photographed linen strips cut free of their green ground (sheet dal_keten), laid crumpled, half pressed into the mud, along the trace."""
import os
import json,sys,numpy as np
from PIL import Image
from scipy.ndimage import label,gaussian_filter,distance_transform_edt,binary_dilation
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import agac_ham as H
OUT=S+"canli/public/yol/"; H.OUT=OUT; N=2048
ham=np.asarray(Image.open(os.environ["KARASU_KAYNAK"] + "/resim_uretim/keten_seritler.png").convert("RGB")).astype(np.float32)/255
r,g,b=ham[...,0],ham[...,1],ham[...,2]; al=1-np.clip((g-np.maximum(r,b)-0.03)/0.10,0,1); renk=ham.copy(); renk[...,1]=np.minimum(g,(r*0.6+b*0.4)*1.02)
et,n=label(binary_dilation(al>0.5,iterations=2)); say=np.bincount(et.ravel()); par=[i for i in range(1,n+1) if say[i]>20000]; kut=[]
for i in par:
    y,x=np.where(et==i); kut.append((int(x.min())-3,int(y.min())-3,int(x.max())+4,int(y.max())+4,i))
kut.sort(); print("SERIT",len(kut),[(k[2]-k[0],k[3]-k[1]) for k in kut]); pay=10; ol=min((N-pay*(len(kut)+1))/sum(k[2]-k[0] for k in kut),(N-2*pay)/max(k[3]-k[1] for k in kut))
A,B,dik=np.zeros((N,N,4),np.float32),np.zeros((N//2,N//2,4),np.float32),np.zeros((N,N,2),np.float32); J=[]; x=pay
for x0,y0,x1,y1,i in kut:
    a=al[y0:y1,x0:x1]*(et[y0:y1,x0:x1]==i); c=renk[y0:y1,x0:x1]; w,h=int((x1-x0)*ol),int((y1-y0)*ol); L=np.dstack([c**2.2*np.maximum(a,1e-4)[...,None],a]); kk=np.dstack([np.asarray(Image.fromarray(L[...,q]).resize((w,h),Image.LANCZOS)) for q in range(4)]); a2=np.clip(kk[...,3],0,1); c2=np.clip(kk[...,:3]/np.maximum(kk[...,3:],1e-3),0,1)
    # it has lain in the mud: soaked in from its torn edges, trodden in here and there
    em=distance_transform_edt(np.pad(a2>0.5,1))[1:-1,1:-1]*((x1-x0)/1300*0.80/w); rk=np.random.default_rng(900+i); gr=gaussian_filter(rk.normal(0,1,a2.shape),0.012/((x1-x0)/1300*0.80/w)); gr/=gr.std(); gi=gaussian_filter(rk.normal(0,1,a2.shape),1.2); gi/=gi.std(); cm=np.clip(np.exp(-em/0.006)*(0.9+0.45*gr)+np.clip(gr-0.9,0,1)*0.8+0.08*gi+0.04,0,1)[...,None]; c2=c2*(1-cm)+(c2*0.35+np.array([0.050,0.036,0.024]))*0.62*cm
    A[pay:pay+h,x:x+w,:3],A[pay:pay+h,x:x+w,3]=c2,a2; l=np.where(a2>0.4,c2@np.array([0.3,0.59,0.11],np.float32),np.nan); l=np.where(np.isnan(l),np.nanmedian(l),l)**(1/2.2); yk=gaussian_filter(l,0.8)-gaussian_filter(l,16); gy,gx=np.gradient(yk); dik[pay:pay+h,x:x+w]=np.dstack([-gx,-gy])*6; J.append(dict(u=[x/N,(x+w)/N],v=[pay/N,(pay+h)/N],en=(x1-x0)/1300*0.80,boy=(y1-y0)/1300*0.80)); x+=w+pay
bos=A[...,3]<0.3; i=distance_transform_edt(bos,return_distances=False,return_indices=True); A[...,:3]=A[...,:3][tuple(i)]**(1/2.2); k=dik.reshape(N//2,2,N//2,2,2).mean((1,3)); B[...,:2],B[...,2],B[...,3]=np.clip(k,-0.8,0.8)*0.5+0.5,0.72,1
for son,X in (("",A),("_b",B)): (np.clip(X,0,1)*255+0.5).astype(np.uint8).tofile(OUT+f"dal_keten{son}.bin")
Image.fromarray((np.clip(A[...,:3]*A[...,3:]+0.25*(1-A[...,3:]),0,1)*255).astype(np.uint8)).resize((1024,1024)).save(S+"ky/keten_levha.png")
G=np.load(S+"orman/iz_G.npy").astype(float)
# (x, y, turn, strip, how much it is drawn together)
YER=[(-14.05,63.20,2.95,3,0.12),(-14.62,64.02,2.2,6,0.25),(-15.35,63.18,0.5,4,0.2),(-16.05,64.35,2.9,1,0.2),(-17.05,62.95,1.2,2,0.25),(-17.75,63.35,2.6,5,0.2),(-19.9,62.2,0.3,7,0.2),(-21.9,62.5,1.9,0,0.3),(-24.6,60.6,2.4,1,0.3)]
Ag=cKDTree(G[...,:2].reshape(-1,2))
def kur(nu,nv):
    P,Q,U,T,n=[],[],[],[],0; rg=np.random.default_rng(77)
    for px,py,don,ki,buz in YER:
        j=J[ki]; en,bo=j["en"],j["boy"]; f=rg.uniform(0,6.28,8); u,v=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1))
        t=np.linspace(0,1,241); yon=0.42*np.sin(3.4*t+f[0])+0.22*np.sin(8.3*t+f[1]); lx=np.r_[0,np.cumsum(np.cos(yon[:-1]))]/240; ly=np.r_[0,np.cumsum(np.sin(yon[:-1]))]/240; vv=v[:,0]; ox,oy,an=np.interp(vv,t,lx),np.interp(vv,t,ly),np.interp(vv,t,yon)
        dar=1-buz*(0.45+0.55*np.sin(5.2*vv+f[2])**2); a=(u-0.5)*en*dar[:,None]; bx=(ox-0.5)[:,None]*bo-a*np.sin(an)[:,None]; by=(oy-oy.mean())[:,None]*bo+a*np.cos(an)[:,None]
        sat=int(Ag.query((px,py))[1])//G.shape[1]; c0=(px,py); w=don; X=c0[0]+bx*np.cos(w)-by*np.sin(w); Y=c0[1]+bx*np.sin(w)+by*np.cos(w)
        K=G[max(sat-80,0):sat+80,40:251].reshape(-1,3); d,i=cKDTree(K[:,:2]).query(np.c_[X.ravel(),Y.ravel()],k=6); q=1/np.maximum(d,2e-3); z=((K[i,2]*q).sum(1)/q.sum(1)).reshape(X.shape)
        kiv=buz*0.022*np.maximum(0,np.sin(2*np.pi*(2.6*u+0.5*np.sin(5*v+f[3]))+f[4]))**1.5+0.0065*np.maximum(0,np.sin(2*np.pi*(3.1*v+0.5*u)+f[5]))**2+0.007*np.exp(-((u*(1-u)*4)/0.25)**2)*np.maximum(0,np.sin(7*v+f[6]))
        p=np.dstack([X,Y,z+0.0025+kiv*0.85-0.013*np.maximum(0,np.sin(3.3*v+1.7*u+f[7])-0.45)]); dn=np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)); dn/=np.maximum(np.linalg.norm(dn,axis=2,keepdims=True),1e-9); dn*=np.where(dn[...,2:]<0,-1,1)
        m=np.arange((nu+1)*(nv+1)).reshape(nv+1,nu+1); P.append(p.reshape(-1,3)); Q.append(dn.reshape(-1,3)); U.append(np.dstack([j["u"][0]+u*(j["u"][1]-j["u"][0]),j["v"][0]+v*(j["v"][1]-j["v"][0])]).reshape(-1,2)); T.append(np.stack([m[:-1,:-1],m[1:,1:],m[:-1,1:],m[:-1,:-1],m[1:,:-1],m[1:,1:]],-1).reshape(-1,3)+n); n+=p.shape[0]*p.shape[1]
    return np.vstack(P),np.vstack(Q),np.vstack(U),np.vstack(T)
H.paketle("iz_bez",[kur(16,80),kur(8,32),kur(3,10)],[0,0.002,0.008]); L=json.load(open(OUT+"yerler.json")); L["iz_bez"]=[[1,0,0,0,0,1,0,0,0,0,1,0]]
# the ferns that stood right before the eye where the visitor bends over the trace, and kept his lantern's light from the ground
YOK=[(-14.32,63.08),(-14.43,62.96),(-14.38,62.65),(-14.47,62.69),(-14.65,62.72),(-14.63,62.64),(-13.26,62.62),(-13.54,62.71),(-13.12,62.79),(-13.53,62.56),(-13.29,62.54)]; c=0
for ad in list(L):
    if ad.startswith("egrelti_"):
        kal=[m for m in L[ad] if not any(np.hypot(float([v for v in m if not isinstance(v,str)][3])-a,float([v for v in m if not isinstance(v,str)][7])-b)<0.03 for a,b in YOK)]; c+=len(L[ad])-len(kal); L[ad]=kal
json.dump(L,open(OUT+"yerler.json","w")); print("EGRELTI cikan",c)
