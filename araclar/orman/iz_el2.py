"""iz_el2.py: the crawl trace as a body leaves it: a trough smeared along the way it came, slumped and puddled, and beside it the hands: no two alike, some have pulled long, some only stabbed in, some slid. Reads once2250/, so it can be run again."""
import os
import numpy as np
from scipy.ndimage import gaussian_filter
S=os.environ["KARASU_CALISMA"] + "/orman/"; z=dict(np.load(S+"once2250/SURUNME_toprak.npz")); G=np.load(S+"once2250/iz_G.npy").astype(float); M,N,_=G.shape; r=np.random.default_rng(2)
c=z["a_camur"].reshape(M,N).astype(float); yp=z["a_yaprak"].reshape(M,N).astype(float); H=G[...,2].copy(); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[M//2,:,:2],axis=0),axis=1))]; u-=u[N//2]; s=np.arange(M)*0.0167; U,SS=np.meshgrid(u,s)
gur=lambda a,b: (lambda x: x/x.std())(gaussian_filter(r.normal(0,1,(M,N)),(a,b)))
ic=np.abs(u)<0.55; taban=gaussian_filter(H,(3,3)); kenar=(taban[:,[60]]+taban[:,[-60]])*0.5; d=np.clip(kenar-taban-0.03,0,None)*ic; mid=gaussian_filter((d*u).sum(1)/np.maximum(d.sum(1),1e-4),30); V=U-mid[:,None]; var=gaussian_filter((d.max(1)>0.02).astype(float),20)[:,None]
yan_=lambda k: (lambda x: x/x.std())(gaussian_filter(r.normal(0,1,M),k))[:,None]
sol,sag=0.25+0.035*yan_(16)+0.02*yan_(5),0.25+0.035*yan_(16)+0.02*yan_(5); gen=np.where(V<0,sol,sag)
w=np.clip((gen-np.abs(V))/0.09,0,1); w=w*w*(3-2*w)*var; duz=gaussian_filter(H,(16,1.6)); H=H*(1-0.72*w)+(duz+0.0024*gur(8,1.0)+0.0022*gur(20,1.6)+0.0065*gur(9,5))*0.72*w
sa=0.5; k=0
while sa<s[-1]-0.5:  # the bank has slid in here and there; between, water stands where a knee has pressed
    y=r.choice((-1,1)); H+=r.uniform(0.012,0.028)*np.exp(-((SS-sa)/r.uniform(0.06,0.13))**2-((V-y*r.uniform(0.15,0.24))/r.uniform(0.05,0.08))**2)*(0.8+0.2*gur(2,1.5))*var
    H-=r.uniform(0.014,0.024)*np.exp(-((SS-sa-r.uniform(0.3,0.5))/r.uniform(0.08,0.15))**2-((V-r.uniform(-0.08,0.08))/r.uniform(0.05,0.09))**2)*var; sa+=r.uniform(0.6,1.15)
YOK=np.array([(-18.55,63.25,0.55),(-18.7,62.55,0.45)]+[(x,y,0.42) for x,y in ((-14.20,63.42),(-14.62,64.02),(-15.35,63.18),(-16.05,64.35),(-17.05,62.95),(-17.75,63.35),(-19.9,62.2),(-21.9,62.5),(-24.6,60.6))])
el=np.zeros((M,N)); k=0; s0=0.30; ne={"cek":0,"batir":0,"kay":0}; tirtik=gur(3,1.6)
# where the visitor bends over the trace four hands lie open to him; the others come as they come
ZOR=[(4.30,0.60,"cek",0.12),(5.30,0.50,"batir",0.15),(2.95,0.60,"cek",0.25)]; sira=[(a,np.sign(b),b,t_,e) for a,b,t_,e in ZOR]
while s0<s[-1]-1.0:
    sira.append((s0,-1 if k%2 else 1,None,None,None)); k+=1; s0+=r.uniform(0.26,0.62)
for s0,yan,zor,tur_,ac_ in sira:
    i0=int(s0/0.0167); tur=tur_ or r.choice(("cek","batir","kay"),p=(0.5,0.3,0.2)); orta=zor if zor is not None else yan*r.uniform(0.33,0.52)+mid[i0]; j0=int(np.argmin(np.abs(u-orta))); p=G[min(i0+8,M-1),j0,:2]
    if zor is not None or var[min(i0+12,M-1),0]>0.4 and not any(abs(s0-a)<0.55 and b*yan>0 for a,b,_,_ in ZOR) and (np.hypot(*(YOK[:,:2]-p).T)>YOK[:,2]).all():
        ne[tur]+=1; ac=yan*(ac_ if ac_ is not None else r.uniform(-0.45,0.30)); A=(SS-s0)*np.cos(ac)-(U-orta)*np.sin(ac); B=((SS-s0)*np.sin(ac)+(U-orta)*np.cos(ac))*yan
        boy={"cek":r.uniform(0.26,0.44),"batir":r.uniform(0.07,0.13),"kay":r.uniform(0.40,0.62)}[tur]; tepe={"cek":1.0,"batir":1.25,"kay":0.6}[tur]; kac=4 if tur!="kay" else  r.integers(2,4); ara=np.cumsum(np.r_[0,r.uniform(0.033,0.054,3)]); ara-=ara.mean(); uc=np.array([0.030,0.0,0.007,0.034])+r.normal(0,0.010,4); kiv=r.uniform(-0.09,0.09); yak=r.uniform(-0.25,0.35)
        parmak=[(ara[q],uc[q],r.uniform(0.45,1.0) if tur!="batir" else r.uniform(0.7,1.1),r.uniform(0.75,1.15)*tepe*(1.30 if zor is not None else 1.1),r.uniform(0.0095,0.0130)*(1.12 if zor is not None else 1)) for q in r.permutation(4)[:kac]]
        if tur!="kay" and r.random()<0.6: parmak.append((-0.115,r.uniform(0.10,0.18) if tur=="cek" else 0.07,r.uniform(0.25,0.5),0.8*tepe,0.0115))
        # leaves and crumbs are swept off where it has worked
        if tur!="kay":
            yama=np.exp(-((B+0.01)/0.115)**4)*np.clip((A+0.05)/0.07,0,1)*np.clip((boy*0.95+0.06-A)/0.12,0,1); yama=np.clip(yama*(0.95+0.30*gur(3,2.2))-0.12,0,1); H=H*(1-0.6*yama)+gaussian_filter(H,(7,2.6))*0.6*yama; el=np.maximum(el,(0.95 if zor is not None else 0.75)*yama)
        for yer,ileri,pay,der,ince in parmak:
            L=boy*pay; t=(A-ileri)/L; T=np.clip(t,0,1); x=B-yer*(1-yak*T)-kiv*A*A/0.3+0.0028*np.sin(A*r.uniform(25,45)+r.uniform(0,6)); prof=np.clip(t/0.09,0,1)*np.clip(1-T,0,1)**r.uniform(0.35,0.9)*((t>0)&(t<1)); prof*=np.clip(0.85+0.16*tirtik,0.35,1.3); D=0.030*der
            H-=D*prof*np.exp(-(x/(ince*(0.75+0.35*prof)))**2); H+=0.26*D*prof*np.exp(-((x-1.9*ince)/(0.9*ince))**2)*r.uniform(0.3,1.4)+0.26*D*prof*np.exp(-((x+1.9*ince)/(0.9*ince))**2)*r.uniform(0.2,1.1)
            H+=0.38*D*np.exp(-((A-ileri-L-0.004)/0.016)**2-(x/(1.4*ince))**2); el=np.maximum(el,np.clip(prof*1.3,0,1)*np.exp(-(x/(2.4*ince))**2))
        if tur!="kay":  # the heel of the hand has pressed and skidded
            a=np.exp(-((A-0.085-boy*0.25)/(0.045+boy*0.15))**2-(B/0.045)**2); H-=0.010*a*(1+0.3*tirtik); el=np.maximum(el,np.clip(a*1.2+0.22*tirtik*a,0,0.9))
print("eller",ne,"degisen cm",np.percentile((H-G[...,2])[ic[None].repeat(M,0)]*100,[0,5,50,95,100]).round(1))
m3=np.linalg.inv(z["m"][:3,:3]); co=z["co"].astype(float); co+=np.c_[np.zeros((M*N,2)),(H-G[...,2]).ravel()]@m3.T; z["co"]=co.astype(np.float32); z["a_camur"]=np.maximum(np.maximum(c,el*0.92),0.94*w).astype(z["a_camur"].dtype).ravel(); z["a_yaprak"]=(yp*(1-0.9*el)).astype(z["a_yaprak"].dtype).ravel()
np.savez(S+"tam/SURUNME_toprak.npz",**z); G[...,2]=H; np.save(S+"iz_G.npy",G.astype(np.float32)); np.save(S+"iz_el.npy",el.astype(np.float32))
