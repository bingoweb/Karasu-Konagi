"""serpme.py: single dead leaves and twigs lying loose on the wood's floor along the crawl trace and on both verges of the road: each one cut out of the scanned litter's own photograph, curled, leaning, touching the ground with its lowest point."""
import os
import json,sys,numpy as np
from PIL import Image
from scipy.ndimage import label,binary_opening,find_objects,distance_transform_edt
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.environ["KARASU_DEPO"] + "/araclar/orman"); import agac_ham as H
Y=S+"canli/public/yol/"; N0=S+"canli/public/n/"; H.OUT=S+"canli/public/mezar/"; N=1024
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
print("LEVHA",len(L)); O=S+"canli/public/mezar/"; r=np.random.default_rng(40)
g=np.load(S+"mezar/ham/toprak.npz"); p=g["p"].astype(float); mz=json.load(open(O+"mezar.json"))["mezarlar"]; MY=np.array([m["yer"][:2] for m in mz]); d=cKDTree(MY).query(p[:,:2])[0]
yakin_=lambda x,y,s: np.exp(-((p[:,0]-x)**2+(p[:,1]-y)**2)/s**2); w=(0.10+np.exp(-(d/4.0)**2)+0.5*yakin_(17.6,156.6,2.3)+0.5*yakin_(20.9,156.6,1.8))*(1-0.93*np.clip(g["taze"],0,1))*(1-0.75*np.clip(g["tuz"],0,1))*(1-0.55*np.clip(g["camur"],0,1))*(g["n"][:,2]>0.72)*(d<24)
alan=np.zeros(len(p)); q=p[g["t"]]; A3=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)/6; [np.add.at(alan,g["t"][:,i],A3) for i in range(3)]; w=w*alan
w=w*(1+2.2*np.exp(-(np.linalg.norm(p[:,:2]-np.array([18.7,155.4]),axis=1)/2.6)**2)); w=w*(0.35+1.3*(np.sin(p[:,0]*1.9+np.sin(p[:,1]*1.1)*2)*np.sin(p[:,1]*2.3+1)*0.5+0.5)**1.5); i=r.choice(len(p),36000,p=w/w.sum()); T=q[r.integers(0,1,36000)]; yer=p[i].copy(); u=r.uniform(-.03,.03,(len(i),2)); n=g["n"][i]; yer[:,:2]+=u; yer[:,2]-=(n[:,0]*u[:,0]+n[:,1]*u[:,1])/n[:,2]
# the graves' own ground is only a strip: beyond its edge the leaves lie on the yard, as far as the house and the garden wall
yk=json.load(open(O+"yuk.json")); YK=np.fromfile(O+"yuk.bin",np.int16).reshape(yk["boy"],yk["en"])/1000; x_=np.vstack([np.c_[r.uniform(-24,26,400000),r.uniform(132,172,400000)],np.c_[r.uniform(15.0,21.0,62000),r.uniform(151.0,159.5,62000)]]); dm=cKDTree(MY).query(x_)[0]; dt=cKDTree(p[::3,:2]).query(x_)[0]
acik_=np.zeros(len(x_),bool)
for m in mz: u_=np.array(m["u"][:2],float); u_/=np.linalg.norm(u_); q_=x_-np.array(m["yer"][:2]); acik_|=(np.abs(q_@u_)<m["boy"]/2+0.25)&(np.abs(q_@np.array([-u_[1],u_[0]]))<m["en"]/2+0.25)
kon=~acik_&(dt>0.10)&(r.uniform(size=len(x_))<0.55*np.exp(-(dm/6.0)**4)*(0.35+0.65*np.sin(x_[:,0]*1.7+np.sin(x_[:,1]*1.3)*2)**2)); x_=x_[kon]; u0=(x_-np.array(yk["kose"][:2]))/yk["adim"]; ic_=(u0[:,0]>1)&(u0[:,1]>1)&(u0[:,0]<yk["en"]-3)&(u0[:,1]<yk["boy"]-3); x_,u0=x_[ic_],u0[ic_]; k0=np.floor(u0).astype(int); fr=u0-k0
kosede=np.stack([YK[k0[:,1]+b,k0[:,0]+a] for a,b in ((0,0),(1,0),(0,1),(1,1))],1); duzgun=np.ptp(kosede,axis=1)<0.05; ag_=np.stack([(1-fr[:,0])*(1-fr[:,1]),fr[:,0]*(1-fr[:,1]),(1-fr[:,0])*fr[:,1],fr[:,0]*fr[:,1]],1); yer=np.vstack([yer,np.c_[x_,(kosede*ag_).sum(1)][duzgun]]); print("DISARIDA",duzgun.sum())
tb=np.load(S+"mezar/ham/taban.npz"); q_=tb["p"].astype(float); q_=q_[(tb["iz"]>0.97)&(q_[:,2]<5.072)]; sec_=[]  # a few have blown in and swim on the water in the print
for k_ in r.permutation(len(q_)):
    if all(np.hypot(*(q_[k_,:2]-q_[j_,:2]))>0.16 for j_ in sec_): sec_.append(k_)
    if len(sec_)>=5: break
sec_=[]; YUZEN_=len(sec_); yer=yer if not sec_ else np.vstack([yer,np.c_[q_[sec_,:2],np.full(len(sec_),5.0715)]])
kim=r.choice(len(L),len(yer),p=np.array([0.45 if l["cop"] else 1.0 for l in L])/sum(0.45 if l["cop"] else 1.0 for l in L)); aci=r.uniform(0,6.283,len(yer)); kivrik=np.minimum(r.gamma(1.8,0.10,len(yer)),0.36); yat=np.minimum(np.abs(r.normal(0,0.07,len(yer))),0.16); yon=r.uniform(0,6.283,len(yer)); ol=r.uniform(0.40,0.68,len(yer)); ust_=slice(len(yer)-YUZEN_,None); kivrik[ust_]*=0.5; yat[ust_]=0
# round the first, small graves one stands close: there they lie one on the other, dried and curled up, and have drifted against the feet of the boards
from scipy.interpolate import LinearNDInterpolator
SEKI=os.environ["KARASU_CALISMA"]+"/mezar/ham/seki.npz"
r2=np.random.default_rng(317); ek_=[]; G2=cKDTree(p[:,:2])
for m in mz[:7]:
    u_=np.array(m["u"][:2],float); u_/=np.linalg.norm(u_); v_=np.array([-u_[1],u_[0]]); c_=np.array(m["yer"][:2],float); n1=4600 if m["n"]<4 else 1100; q1=np.vstack([c_+r2.normal(0,1.5,(n1,2)),c_-u_*(m["boy"]/2+0.24)+u_*(r2.choice((-1,1),110)*(0.045+np.abs(r2.normal(0,0.05,110))))[:,None]+v_*r2.normal(0,0.13,110)[:,None]])
    icte=np.zeros(len(q1),bool)
    for o_ in mz[:9]: w_=np.array(o_["u"][:2],float); w_/=np.linalg.norm(w_); f_=q1-np.array(o_["yer"][:2]); tas_=r2.uniform(-0.022,0.03,len(q1)); icte|=(np.abs(f_@w_)<o_["boy"]/2+tas_)&(np.abs(f_@np.array([-w_[1],w_[0]]))<o_["en"]/2+tas_)
    q1=q1[~icte]; d1,j1=G2.query(q1); tut=(d1<0.05)&(g["n"][j1,2]>0.72)&(r2.uniform(size=len(q1))<0.25+0.75*(np.sin(q1[:,0]*2.6+np.sin(q1[:,1]*1.7)*2)*0.5+0.5)); ek_.append(np.c_[q1[tut],p[j1[tut],2]+r2.uniform(0,0.012,int(tut.sum()))])
# and to the right of the way in, as far as the lantern reaches
q1=np.array([-17.4,138.1])+r2.normal(0,1,(21000,2))*[2.3,2.0]; icte=np.zeros(len(q1),bool)
for o_ in mz[:9]: w_=np.array(o_["u"][:2],float); w_/=np.linalg.norm(w_); f_=q1-np.array(o_["yer"][:2]); icte|=(np.abs(f_@w_)<o_["boy"]/2+0.02)&(np.abs(f_@np.array([-w_[1],w_[0]]))<o_["en"]/2+0.02)
q1=q1[~icte]; sk=np.load(SEKI)["p"]; sk=sk[(sk[:,2]>6)&(np.hypot(sk[:,0]+17.4,sk[:,1]-138.1)<14)]; yk=p[np.hypot(p[:,0]+17.4,p[:,1]-138.1)<9]; yk=yk[::3]; zem=LinearNDInterpolator(np.vstack([yk[:,:2],sk[:,:2]]),np.r_[yk[:,2],sk[:,2]])(q1); tut=np.isfinite(zem)&(r2.uniform(size=len(q1))<0.40+0.60*(np.sin(q1[:,0]*2.1+np.sin(q1[:,1]*1.5)*2)*0.5+0.5)); ek_.append(np.c_[q1[tut],zem[tut]+r2.uniform(0,0.012,int(tut.sum()))]); print("SAGDA",int(tut.sum()))
q1=np.array([-23.0,138.8])+r2.normal(0,1,(13000,2))*[1.9,1.9]; q1=q1[np.abs(q1[:,0]+23.0)<3.2]; icte=np.zeros(len(q1),bool)
for o_ in mz[:9]: w_=np.array(o_["u"][:2],float); w_/=np.linalg.norm(w_); f_=q1-np.array(o_["yer"][:2]); icte|=(np.abs(f_@w_)<o_["boy"]/2+0.02)&(np.abs(f_@np.array([-w_[1],w_[0]]))<o_["en"]/2+0.02)
q1=q1[~icte]; zem=LinearNDInterpolator(np.vstack([p[::3,:2],sk[:,:2]]),np.r_[p[::3,2],sk[:,2]])(q1); tut=np.isfinite(zem)&(r2.uniform(size=len(q1))<0.40+0.60*(np.sin(q1[:,0]*2.1+np.sin(q1[:,1]*1.5)*2)*0.5+0.5)); ek_.append(np.c_[q1[tut],zem[tut]+r2.uniform(0,0.012,int(tut.sum()))])
for m in mz[:8]:  # and they hang over every brim
    u_=np.array(m["u"][:2],float); u_/=np.linalg.norm(u_); v_=np.array([-u_[1],u_[0]]); a_,b_=m["boy"]/2,m["en"]/2; n5=int(150*(a_+b_)); t5=r2.uniform(-1,1,n5); yan5=r2.uniform(size=n5)<a_/(a_+b_); d5=r2.uniform(-0.028,0.045,n5); s5=r2.choice((-1,1),n5); x5=np.where(yan5,t5*a_,s5*(a_+d5)); y5=np.where(yan5,s5*(b_+d5),t5*b_); q1=np.array(m["yer"][:2])+u_*x5[:,None]+v_*y5[:,None]; d1,j1=G2.query(q1); tut=d1<0.06; ek_.append(np.c_[q1[tut],p[j1[tut],2]+r2.uniform(0.002,0.012,int(tut.sum()))])
r3=np.random.default_rng(334)
for m in mz[:6]:  # the wind has heaped them against the foot of each board: highest at the wood, thinning out within a hand's breadth
    u_=np.array(m["u"][:2],float); u_/=np.linalg.norm(u_); v_=np.array([-u_[1],u_[0]]); n6=260; d6=r3.gamma(1.4,0.035,n6); y6=np.clip(r3.normal(0,0.10,n6),-0.2,0.2); q1=np.array(m["yer"][:2],float)-u_*(m["boy"]/2+0.24)+u_*(r3.choice((-1,1),n6,p=(0.3,0.7))*(0.02+d6))[:,None]+v_*y6[:,None]; d1,j1=G2.query(q1); tut=d1<0.06; ek_.append(np.c_[q1[tut],p[j1[tut],2]+(r3.uniform(0.1,1,n6)*0.055*np.exp(-d6/0.06))[tut]])
ek_=np.vstack(ek_); uz_=np.full(len(ek_),9.0)
for m in mz[:14]: w_=np.array(m["u"][:2],float); w_/=np.linalg.norm(w_); f_=ek_[:,:2]-np.array(m["yer"][:2]); uz_=np.minimum(uz_,np.hypot(np.maximum(np.abs(f_@w_)-m["boy"]/2,0),np.maximum(np.abs(f_@np.array([-w_[1],w_[0]]))-m["en"]/2,0)))
# bare trodden earth round the graves, a leaf here and there
dal_=np.sin(ek_[:,0]*5.3+1.7*np.sin(ek_[:,1]*3.9))*np.sin(ek_[:,1]*6.1+1.3*np.sin(ek_[:,0]*4.7))*0.5+0.5; ek_=ek_[r3.uniform(size=len(ek_))<0.09+0.91*np.clip((uz_-0.22-0.45*dal_)/0.45,0,1)*np.maximum(0.35+0.65*dal_,np.clip((uz_-0.6)/0.5,0,1))]; n2=len(ek_); pay_=np.array([0.3 if l["cop"] else 1.0 for l in L]); yer=np.vstack([yer,ek_]); kim=np.r_[kim,r2.choice(len(L),n2,p=pay_/pay_.sum())]; aci=np.r_[aci,r2.uniform(0,6.283,n2)]; kivrik=np.r_[kivrik,np.minimum(0.06+r2.gamma(1.8,0.06,n2),0.27)]; yat=np.r_[yat,np.minimum(np.abs(r2.normal(0,0.075,n2)),0.17)]; yon=np.r_[yon,r2.uniform(0,6.283,n2)]; ol=np.r_[ol,r2.uniform(0.40,0.70,n2)]; print("YAKINDA",n2); onde_=yer[:,0]<-10; kivrik[onde_]=np.minimum(kivrik[onde_],0.20)
# those that fell into the graves float on the black water, flat, and the wind has pushed them to one side
r9=np.random.default_rng(911); yuz_=[]; bul_={m["n"]:m for m in mz}
for n_,x_,y_,z_,*_r in json.load(open(O+"su.json"))["su"]:
    m=bul_[int(n_)]; u_=np.array(m["u"][:2],float); u_/=np.linalg.norm(u_); v_=np.array([-u_[1],u_[0]]); a_,b_=m["boy"]/2-0.035,m["en"]/2-0.035; hedef=int(24*4*a_*b_); var=[]
    for s_,q_ in zip(r9.uniform(-1,1,(900,2)),r9.uniform(size=900)):
        if len(var)>=hedef: break
        if q_>0.10+0.90*np.clip(0.5+0.45*s_[0]+0.35*s_[1]+0.35*np.sin(s_[0]*5+n_)*np.sin(s_[1]*4+n_*2),0,1)**2: continue
        c_=np.array([x_,y_])+u_*s_[0]*a_+v_*s_[1]*b_
        if all(np.hypot(*(c_-d_))>0.075 for d_ in var): var.append(c_)
    if var: yuz_.append(np.c_[np.array(var),np.full(len(var),z_-0.001)])
yuz_=np.vstack(yuz_); n9=len(yuz_); yer=np.vstack([yer,yuz_]); but_=np.array([0.0 if l["cop"] or min(l["en"],l["boy"])<0.55*max(l["en"],l["boy"]) or l["en"]*l["boy"]<np.median([q["en"]*q["boy"] for q in L if not q["cop"]]) else 1.0 for l in L]); print("BUTUN",int(but_.sum()),len(L)); kim=np.r_[kim,r9.choice(len(L),n9,p=but_/but_.sum())]; aci=np.r_[aci,r9.uniform(0,6.283,n9)]; kivrik=np.r_[kivrik,r9.uniform(0.03,0.11,n9)]; yat=np.r_[yat,np.zeros(n9)]; yon=np.r_[yon,r9.uniform(0,6.283,n9)]; ol=np.r_[ol,r9.uniform(0.38,0.62,n9)]; print("SUDA",n9)
def orgu(sec,m):
    a,b=np.meshgrid(np.linspace(-.5,.5,m+1),np.linspace(-.5,.5,m+1)); a,b=a.ravel(),b.ravel(); k=np.arange((m+1)**2).reshape(m+1,m+1); t0=np.stack([k[:-1,:-1],k[:-1,1:],k[1:,1:],k[:-1,:-1],k[1:,1:],k[1:,:-1]],-1).reshape(-1,3); P,Q,U=[],[],[]
    for j in sec:
        l=L[kim[j]]; e,bo=l["en"]*ol[j],l["boy"]*ol[j]; X,Z=a*e,b*bo; kv=0 if l["cop"] else kivrik[j]; w=kv*(np.cos(yon[j])*X+np.sin(yon[j])*Z)**2/max(e,bo)*4+0.10*kv*np.abs(X*2/e)**2*e; c,s_=np.cos(yat[j]*(0.3 if l["cop"] else 1)),np.sin(yat[j]*(0.3 if l["cop"] else 1)); Zz=Z*c-w*s_; w2=Z*s_+w*c; ca,sa=np.cos(aci[j]),np.sin(aci[j]); p=np.c_[X*ca-Zz*sa,X*sa+Zz*ca,w2-w2.min()+0.002]; g_=p.reshape(m+1,m+1,3); d_=np.cross(np.gradient(g_,axis=1),np.gradient(g_,axis=0)).reshape(-1,3); d_/=np.maximum(np.linalg.norm(d_,axis=1,keepdims=True),1e-9); d_*=np.where(d_[:,2:]<0,-1,1); P.append(p+yer[j]); Q.append(d_); U.append(np.c_[l["u"][0]+(a+.5)*(l["u"][1]-l["u"][0]),l["v"][0]+(b+.5)*(l["v"][1]-l["v"][0])])
    n_=(m+1)**2; return np.vstack(P),np.vstack(Q),np.vstack(U),(t0[None]+np.arange(len(sec))[:,None,None]*n_).reshape(-1,3)
Yr=json.load(open(O+"yerler.json"))
for ad in list(Yr):
    if ad.startswith("serpme_"): del Yr[ad]
import shutil
for n_ in ("dal_serpme.bin","dal_serpme_b.bin"): shutil.copyfile(Y+n_,O+n_)
kare=np.floor(yer[:,0]/8).astype(int)*1000+np.floor(yer[:,1]/8).astype(int); no=0
for kk in np.unique(kare):
    sec=np.flatnonzero(kare==kk)
    if len(sec)<60 or no>39: continue
    H.paketle(f"serpme_{no}",[orgu(sec,3),orgu(sec,1)],[0,0.006]); Yr[f"serpme_{no}"]=[[1,0,0,0,0,1,0,0,0,0,1,0]]; no+=1
json.dump([{"en":float(l["en"]),"boy":float(l["boy"]),"cop":bool(l["cop"]),"u":[float(q) for q in l["u"]],"v":[float(q) for q in l["v"]]} for l in L],open(S+"mezar/yaprak_kutu.json","w"))  # where each leaf lies in the sheet
json.dump(Yr,open(O+"yerler.json","w")); print("SERPME parca",no,"yaprak",len(yer),"eklenen",n2)
