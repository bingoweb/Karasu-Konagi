"""iz_yap.py: the bearers' bare feet in the mud of the road (yol.py's press_feet once more, for the game): a scanned human print, two files beside each rut, all going up to the house, none coming back.
iz_resim.bin 512x256 rgba8: slope along, slope across (thirds, per metre per metre), height (0.25 + z*25), how far inside the print; iz_yer.bin float32: two rows for each of four files, one column for each 0.52 m."""
import os
import json, math, sys, numpy as np
from pathlib import Path
from scipy import ndimage as nd
O=Path(os.environ["KARASU_CALISMA"] + "/canli/public/yol"); K=Path(os.environ["KARASU_KAYNAK"] + "/models/human_track_hatala/iz.npy")
z=np.load(K).astype(np.float64); sat,sut=z.shape  # a millimetre a point; the toes look to +column
kenar=np.minimum.reduce([np.arange(sut)[None,:].repeat(sat,0),np.arange(sut)[None,::-1].repeat(sat,0),np.arange(sat)[:,None].repeat(sut,1),np.arange(sat)[::-1,None].repeat(sut,1)])
son=np.clip(kenar/14,0,1); son=son*son*(3-2*son); z=nd.gaussian_filter(z,0.8)*son
B=np.zeros((180,340)); y0,x0=(180-sat)//2,(340-sut)//2; B[y0:y0+sat,x0:x0+sut]=z
ic=nd.gaussian_filter((nd.gaussian_filter(B,2)<-0.0022).astype(float),2.5)
def boyut(a): return nd.zoom(a,(256/180,512/340),order=1,mode="nearest",grid_mode=True)
gy,gx=np.gradient(B,0.001); R=np.stack([boyut(gx)/3*0.5+0.5,boyut(gy)/3*0.5+0.5,0.25+boyut(B)*25*0.5+0.25,boyut(ic)],-1)
print("egim",np.abs(gx).max().round(2),np.abs(gy).max().round(2),"boy",B.min().round(4),B.max().round(4),"ic pay",ic.mean().round(3))
(np.clip(R,0,1)*255+0.5).astype(np.uint8).tofile(O/"iz_resim.bin")
D=json.load(open(O/"yol_ham.json")); C,T=np.array(D["C"]),np.array(D["T"]); her=D["her"]; en,satir,adim=D["en"],D["satir"],D["adim"]
b=np.fromfile(O/"yol_b.bin",np.uint8).reshape(D["boy"],en,4); c=np.fromfile(O/"yol_c.bin",np.uint8).reshape(D["boy"],en,4)
def oku(a,s,u):  # the two halves of the road lie side by side in the sheet
    j=int(s/adim); kol=0
    if j>=satir: j-=satir; kol=1
    i=int(round((u+3)/adim+1))+kol*304; return a[min(j,D["boy"]-1),min(max(i,0),en-1)]
def salin(s,k): return 0.5*math.sin(s*0.75+k*7.0)+0.35*math.sin(s*0.31+k*3.1+1)+0.25*math.sin(s*1.7+k)
r=np.random.default_rng(52); n=int(D["uzun"]/0.52); Y=np.zeros((8,n,4),np.float32); say=[0]*4; dolu=0
for f,u0 in enumerate((-1.19,-0.46,0.46,1.19)):
    boy=r.uniform(0.92,1.04)
    for i in range(n):
        s=(i+0.5)*0.52+np.clip(r.normal(0,0.035),-0.09,0.09); sol=i%2==f%2; u=u0+(0.075 if sol else -0.075)+r.normal(0,0.022)
        if s<9 or s>D["uzun"]-3 or salin(s,f)<-0.28: continue
        su=max(int(oku(b,s+e,u+g)[3]) for e in (-0.1,0,0.1) for g in (-0.04,0,0.04))
        if su>9: continue
        k=min(int(s/her),len(C)-1); t=T[k]/np.hypot(*T[k]); x,y=C[k]+t*(s-k*her)+np.array([-t[1],t[0]])*u; a=math.atan2(t[1],t[0])+(-0.12 if sol else 0.12)*-1+r.normal(0,0.07)
        derin=r.uniform(1.5,2.4); su_=float(r.uniform(0.35,0.62)) if r.random()<0.4 else 0.0; dolu+=su_>0
        Y[2*f,i]=[x,y,math.cos(a),math.sin(a)]; Y[2*f+1,i]=[boy*(1 if sol else -1),derin,su_,1]; say[f]+=1
Y.tofile(O/"iz_yer.bin"); json.dump({"n":n,"adim":0.52,"boy":[0.34,0.18]},open(O/"iz.json","w")); print("IZ",say,"su dolu",dolu,"boy",round((O/"iz_yer.bin").stat().st_size/1024),"KB")
i=np.argmax([sum(Y[2*f+1,j:j+6,3].sum() for f in range(4)) for j in range(n-6)]); print("en sik",round((i+3)*0.52,1),"m", Y[0:8:2,i+3,:2].round(2).tolist()); say_=[(round((j+0.5)*0.52,1),int(sum(Y[2*f+1,j,3] for f in range(4)))) for j in range(40,130,6)]; print(say_)
